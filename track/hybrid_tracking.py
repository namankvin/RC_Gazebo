"""
track/hybrid_tracking.py - Live OpenCV Tracking Node (Right Half Live Zone) & ESP32 5-Value UDP Streamer
========================================================================================================
This script runs continuously during race sessions.
It tracks colored car roofs in the Right Half (Live Zone), applies roof parallax correction,
converts pixel coordinates to real-world metric coordinates (x, y), calculates linear speeds (vx, vy),
and computes angular velocity (omega).
It packages these 5 values into a JSON UDP packet and transmits them at ~30 Hz directly to
each car's on-board ESP32 Kalman filter.
"""

import cv2
import json
import socket
import time
import numpy as np
from pathlib import Path
from hybrid_config import (
    P, CAMERA_INDEX, CAM_W, CAM_H, W, H,
    CAR_CONFIGS, COLORS, pixel_to_xy, camera
)

# 1. Load Assets & Homography for Right Half (Live Zone)
ref = cv2.imread(str(P / 'track_reference.png'))
if ref is None:
    raise FileNotFoundError("track_reference.png not found. Run merge_halves.py first.")

# Use H_right.npy if present, fallback to perspective_matrix.npy
H_right_path = P / 'H_right.npy'
if H_right_path.exists():
    Hlive = np.load(H_right_path)
elif (P / 'perspective_matrix.npy').exists():
    Hlive = np.load(P / 'perspective_matrix.npy')
else:
    raise FileNotFoundError("Homography matrix (H_right.npy) not found. Run capture_halves.py or recalibrate_right.py.")

# Load centerline for display overlay if present
centerline_path = P / 'dense_centerline.npy'
if not centerline_path.exists():
    centerline_path = P / 'centerline_points.npy'

line = np.load(centerline_path) if centerline_path.exists() else None

cap = camera()
kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
SEAM_X_PX = int(W // 2)

# >>> TODO: REPLACE THIS <<< Measure exact physical heights on your setup:
ROOF_HEIGHT_M = 0.10      # Physical height of car roof/color patch in metres (e.g. 10 cm = 0.10)
CAMERA_HEIGHT_M = 3.65    # Vertical height from ground floor to camera lens in metres (e.g. 12 ft = 3.65)
PARALLAX = 1.0 - (ROOF_HEIGHT_M / CAMERA_HEIGHT_M)

# >>> TODO: REPLACE THIS <<< Assign static IP addresses (or Wi-Fi DHCP reservations) for each of your 3 cars:
ESP_CAR_IPS = {
    'Car 1 Red': ('192.168.1.101', 4210),   # Replace with Car 1 ESP32 IP
    'Car 2 Blue': ('192.168.1.102', 4210),  # Replace with Car 2 ESP32 IP
    'Car 3 Green': ('192.168.1.103', 4210)  # Replace with Car 3 ESP32 IP
}
udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

# History dictionary to compute vx, vy, and omega (angular velocity) per car
car_history = {}

def normalize_angle(angle):
    while angle > np.pi:
        angle -= 2 * np.pi
    while angle < -np.pi:
        angle += 2 * np.pi
    return angle

def process_and_send_camera_frame(frame):
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    active_cars = {}
    current_time = time.time()

    for name, ranges in CAR_CONFIGS.items():
        binary = np.zeros(hsv.shape[:2], np.uint8)
        for lo, hi in ranges:
            binary |= cv2.inRange(hsv, lo, hi)
        binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
        cs, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cs = [c for c in cs if 800 <= cv2.contourArea(c) <= 9000]
        if not cs:
            continue
        
        m = cv2.moments(max(cs, key=cv2.contourArea))
        if m['m00'] == 0:
            continue
        u = m['m10'] / m['m00']
        v = m['m01'] / m['m00']
        
        # Parallax shift
        u = CAM_W / 2 + (u - CAM_W / 2) * PARALLAX
        v = CAM_H / 2 + (v - CAM_H / 2) * PARALLAX
        
        # Project through homography to full track pixel coords
        pts_in = np.float32([[[u, v]]])
        x_px, y_px = cv2.perspectiveTransform(pts_in, Hlive)[0, 0]
        
        # Live Zone Check (Right half: X >= SEAM_X_PX)
        if x_px >= SEAM_X_PX - 20:
            x_m, y_m = pixel_to_xy(x_px, y_px)
            
            # Compute 5 Values: x, y, vx, vy, omega
            vx, vy, omega = 0.0, 0.0, 0.0
            if name in car_history:
                prev_x, prev_y, prev_theta, prev_t = car_history[name]
                dt = current_time - prev_t
                if dt > 1e-4:
                    vx = (x_m - prev_x) / dt
                    vy = (y_m - prev_y) / dt
                    speed = np.hypot(vx, vy)
                    
                    # Compute heading and angular rate (omega) if car is moving
                    if speed > 0.08:
                        curr_theta = np.arctan2(vy, vx)
                        d_theta = normalize_angle(curr_theta - prev_theta)
                        omega = d_theta / dt
                        car_history[name] = (x_m, y_m, curr_theta, current_time)
                    else:
                        car_history[name] = (x_m, y_m, prev_theta, current_time)
            else:
                car_history[name] = (x_m, y_m, 0.0, current_time)

            active_cars[name] = (x_m, y_m, vx, vy, omega, x_px, y_px)
            
            # Send 5 values packet to ESP32 Kalman Filter via UDP: (x, y, vx, vy, omega)
            if name in ESP_CAR_IPS:
                packet = json.dumps({
                    "car": name,
                    "x": round(x_m, 4),
                    "y": round(y_m, 4),
                    "vx": round(vx, 3),
                    "vy": round(vy, 3),
                    "omega": round(omega, 3),
                    "timestamp": current_time
                }).encode('utf-8')
                try:
                    udp_sock.sendto(packet, ESP_CAR_IPS[name])
                except Exception:
                    pass

    return active_cars

if __name__ == '__main__':
    print("=" * 70)
    print("OpenCV Live Node Active")
    print("Tracking Right Half (Live Zone) -> Sending 5 values (x, y, vx, vy, omega) to ESP32")
    print("Press Q on preview window to quit.")
    print("=" * 70)
    
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        
        cars = process_and_send_camera_frame(frame)
        view = ref.copy()
        if line is not None:
            cv2.polylines(view, [line.astype(np.int32)], True, (0, 0, 255), 2)
        cv2.line(view, (SEAM_X_PX, 0), (SEAM_X_PX, H), (255, 255, 0), 2)
        cv2.putText(view, "DEAD ZONE (ESP32 IMU)", (100, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 165, 255), 2)
        cv2.putText(view, "LIVE ZONE (OpenCV Camera)", (SEAM_X_PX + 100, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        for name, (xm, ym, vx, vy, omega, x_px, y_px) in cars.items():
            color = COLORS.get(name, (255, 255, 255))
            if 0 <= int(x_px) < W and 0 <= int(y_px) < H:
                cv2.circle(view, (int(x_px), int(y_px)), 9, color, -1)
                cv2.putText(view, f"{name}: ({xm:.2f},{ym:.2f})m v=({vx:.1f},{vy:.1f})m/s w={omega:.2f}", 
                            (int(x_px) + 12, int(y_px)), cv2.FONT_HERSHEY_SIMPLEX, 0.38, color, 1)
                            
        cv2.imshow("OpenCV Live Node View", cv2.resize(view, (900, 500)))
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
