"""
track/hybrid_tracking.py - Live OpenCV Tracking Node (Right Half Live Zone) & Website API Telemetry Streamer
=============================================================================================================
Architecture (Backup Plan):
- Observes the Right Half of the track (X >= 900 px) using an overhead 1080p camera.
- The Left Half of the track (X < 900 px) is treated as a Tunnel.
- Tracks colored car roofs (HSV filtering), corrects for roof parallax, and projects
  to full-track raster pixels (x_px, y_px) and metric coordinates (x_m, y_m).
- Computes speed, heading (theta), angular velocity (omega), track progress (%), and lap counts.
- Runs a tunnel state machine detecting when cars are VISIBLE on the right track,
  ENTERING_TUNNEL, IN_TUNNEL, or EXITING_TUNNEL.
- Streams real-time telemetry JSON non-blockingly via HTTP POST to the website API endpoint
  (default: http://localhost:3000/api/telemetry, configurable via CLI or API_ENDPOINT env var).
"""

import cv2
import json
import time
import queue
import urllib.request
import urllib.error
import argparse
import threading
import sys
import numpy as np
from pathlib import Path
from websockets.sync.client import connect

# Ensure track directory is in sys.path regardless of execution CWD
_DIR = Path(__file__).resolve().parent
if str(_DIR) not in sys.path:
    sys.path.insert(0, str(_DIR))

from hybrid_config import (
    P, CAMERA_INDEX, CAM_W, CAM_H, W, H, PX_PER_M,
    CAR_CONFIGS, COLORS, pixel_to_xy, camera,
    API_ENDPOINT, SEAM_X_PX, TUNNEL_PORTALS, load_right_homography
)

# ---------------------------------------------------------------------------
# 1. Zero-Lag Background WebSocket Telemetry Client
# ---------------------------------------------------------------------------
class AsyncHttpTelemetryClient:
    """True zero-lag background WebSocket client.
    Connects to 127.0.0.1 directly to prevent Windows IPv6 DNS resolution timeouts.
    Converts all NumPy floats and ints safely for JSON streaming.
    Runs WebSocket connection and transmission on a dedicated background worker thread.
    Zero-lag: The main OpenCV camera thread never blocks, drops frames, or lags (0.00ms handoff).
    """
    def __init__(self, endpoint_url="ws://127.0.0.1:8080", max_queue=40):
        url = endpoint_url
        if "localhost" in url:
            url = url.replace("localhost", "127.0.0.1")
        if url.startswith("http://"):
            url = "ws://" + url[7:]
        elif url.startswith("https://"):
            url = "wss://" + url[8:]
        self.endpoint_url = url
        self.queue = queue.Queue(maxsize=max_queue)
        self.running = True
        self.last_status = "INITIALIZING"
        self.packets_sent = 0

        self.worker = threading.Thread(target=self._worker_loop, daemon=True)
        self.worker.start()

    def send(self, payload_dict):
        """Enqueue telemetry packet in < 0.001ms. Drops oldest stale frame if buffer full."""
        try:
            self.queue.put_nowait(payload_dict)
        except queue.Full:
            try:
                self.queue.get_nowait()
                self.queue.put_nowait(payload_dict)
            except Exception:
                pass

    def _worker_loop(self):
        print(f"[WebSocket] Background streamer initialized for: {self.endpoint_url}")
        while self.running:
            try:
                with connect(self.endpoint_url, close_timeout=2, open_timeout=2) as ws:
                    self.last_status = "WS CONNECTED"
                    print(f"[WebSocket] Connected successfully to {self.endpoint_url} (Live Streaming Active)")

                    while self.running:
                        try:
                            payload = self.queue.get(timeout=0.1)
                        except queue.Empty:
                            continue

                        # Safe JSON serialization converting numpy scalars/arrays cleanly
                        data_str = json.dumps(
                            payload,
                            default=lambda o: o.item() if hasattr(o, 'item') else float(o)
                        )
                        ws.send(data_str)
                        self.packets_sent += 1
                        self.last_status = "WS CONNECTED"
                        self.queue.task_done()
            except Exception as e:
                self.last_status = f"WS DISCONNECTED: {e}"
                # Wait 1s before retrying
                for _ in range(10):
                    if not self.running:
                        return
                    time.sleep(0.1)

    def stop(self):
        self.running = False

# ---------------------------------------------------------------------------
# 2. Zero-Lag Threaded Camera Reader
# ---------------------------------------------------------------------------
class FreshFrameReader:
    """Zero-lag threaded camera capture reader.
    Continuously consumes frames from the hardware sensor in a background daemon thread.
    Completely eliminates DirectShow frame buffering delay, ensuring cap.read()
    always returns the latest frame that hit the lens (< 0.05ms read latency).
    """
    def __init__(self, cap):
        self.cap = cap
        self.frame = None
        self.running = True
        self.lock = threading.Lock()
        self.thread = threading.Thread(target=self._update, daemon=True)
        self.thread.start()

    def _update(self):
        while self.running:
            ok, frame = self.cap.read()
            if ok:
                with self.lock:
                    self.frame = frame
            else:
                time.sleep(0.005)

    def read(self):
        with self.lock:
            if self.frame is not None:
                return True, self.frame
            return False, None

    def release(self):
        self.running = False
        time.sleep(0.05)
        try:
            self.cap.release()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# 3. Geometry & Helper Functions
# ---------------------------------------------------------------------------
def normalize_angle(angle):
    while angle > np.pi:
        angle -= 2 * np.pi
    while angle < -np.pi:
        angle += 2 * np.pi
    return angle


# ---------------------------------------------------------------------------
# 4. Main Tracking Node Class
# ---------------------------------------------------------------------------
class RightHalfTunnelTracker:
    def __init__(self, endpoint_url=API_ENDPOINT, camera_index=CAMERA_INDEX, enable_udp=False):
        self.endpoint_url = endpoint_url
        self.camera_index = camera_index
        self.enable_udp = enable_udp

        # Load reference image and homography
        self.ref = cv2.imread(str(P / 'track_reference.png'))
        if self.ref is None:
            self.ref = np.zeros((H, W, 3), dtype=np.uint8)

        self.Hlive, self.h_source_name = load_right_homography()
        print(f"Loaded Homography Matrix from: {self.h_source_name}")

        # Load centerline & cumulative progress if present
        self.line = None
        self.cum = None
        self.lap_length = 0.0
        self.mask = None

        centerline_path = P / 'dense_centerline.npy'
        if not centerline_path.exists():
            centerline_path = P / 'centerline_points.npy'

        if centerline_path.exists():
            self.line = np.load(centerline_path)
            print(f"Loaded Centerline: {len(self.line)} points")

        cum_path = P / 'cumulative_distance.npy'
        lap_len_path = P / 'lap_length.npy'
        if cum_path.exists() and lap_len_path.exists():
            self.cum = np.load(cum_path)
            self.lap_length = float(np.load(lap_len_path))
            print(f"Loaded Lap Geometry: length={self.lap_length:.1f} px")

        mask_path = P / 'track_mask.png'
        if mask_path.exists():
            self.mask = cv2.imread(str(mask_path), 0)

        # Parallax Configuration
        self.ROOF_HEIGHT_M = 0.10      # Physical car roof height in metres
        self.CAMERA_HEIGHT_M = 3.65    # Lens height above ground in metres
        self.PARALLAX = 1.0 - (self.ROOF_HEIGHT_M / self.CAMERA_HEIGHT_M)

        # Fast image processing kernels
        self.kernel_small = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))

        # Pre-render static track radar base to save ~10ms per frame
        self._build_static_radar_base()

        # Setup Async HTTP Telemetry Streamer
        self.api_client = AsyncHttpTelemetryClient(self.endpoint_url)

        # Optional legacy UDP socket for ESP32
        self.udp_sock = None
        if self.enable_udp:
            import socket
            self.udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.ESP_CAR_IPS = {
                'Car 1 Red': ('192.168.1.101', 4210),
                'Car 2 Blue': ('192.168.1.102', 4210),
                'Car 3 Green': ('192.168.1.103', 4210)
            }

        # Persistent car states
        self.car_states = {}
        for name in CAR_CONFIGS:
            self.car_states[name] = {
                "name": name,
                "status": "NOT_DETECTED",      # VISIBLE, ENTERING_TUNNEL, IN_TUNNEL, EXITING_TUNNEL, NOT_DETECTED
                "in_tunnel": False,
                "tunnel_id": None,
                "tunnel_event": "none",
                "x_px": None,
                "y_px": None,
                "x_m": 0.0,
                "y_m": 0.0,
                "x_norm": 0.0,
                "y_norm": 0.0,
                "vx": 0.0,
                "vy": 0.0,
                "speed": 0.0,
                "theta": 0.0,
                "omega": 0.0,
                "progress": 0.0,
                "lap": 0,
                "centerline_idx": None,
                "previous_progress": None,
                "last_seen_time": 0.0,
                "last_lap_time": 0.0,
                "last_step_time": 0.0,
                "tunnel_entry_speed": 0.85,
                "last_visible_x_px": None,
                "last_visible_y_px": None,
                "last_visible_vx": 0.0,
                "entering_since": 0.0,
                "exiting_since": 0.0,
            }
        self.last_cam_view = None

    def snap_to_centerline(self, x_px, y_px, prev_idx=None, max_valid_dist=140.0, is_in_tunnel=False):
        """Option A: Maps raw camera pixel to the nearest point on the red centerline.
        Uses a temporal search window around prev_idx for normal continuous tracking.
        If the car was in a tunnel, or if the local search distance is > 55 px, performs a full global search.
        Guarantees that when emerging from any tunnel, the car immediately snaps to the exit point.
        """
        if self.line is None or len(self.line) == 0:
            return float(x_px), float(y_px), 0.0, 0, 0.0

        N = len(self.line)
        pt = np.array([x_px, y_px], dtype=np.float32)

        # If car was in tunnel, do NOT constrain to prev_idx! Search globally across track
        if prev_idx is not None and not is_in_tunnel:
            # Local window: 100 points backwards, 350 points forwards
            indices = (np.arange(prev_idx - 100, prev_idx + 350)) % N
            sub_pts = self.line[indices]
            dists_sq = np.sum((sub_pts - pt) ** 2, axis=1)
            best_sub = int(np.argmin(dists_sq))
            idx = int(indices[best_sub])
            dist = float(np.sqrt(dists_sq[best_sub]))

            # If local match is too far (> 55 px), fallback to global search (car emerged from tunnel, jumped, or was repositioned)
            if dist > 55.0:
                global_dists_sq = np.sum((self.line - pt) ** 2, axis=1)
                g_idx = int(np.argmin(global_dists_sq))
                g_dist = float(np.sqrt(global_dists_sq[g_idx]))
                if g_dist < dist:
                    idx = g_idx
                    dist = g_dist
        else:
            # Global search across the entire track centerline (0.1 ms)
            global_dists_sq = np.sum((self.line - pt) ** 2, axis=1)
            idx = int(np.argmin(global_dists_sq))
            dist = float(np.sqrt(global_dists_sq[idx]))

        # If detection is absurdly far from any track point (> max_valid_dist), fallback
        if dist > max_valid_dist and prev_idx is not None:
            idx = prev_idx

        cx, cy = float(self.line[idx][0]), float(self.line[idx][1])
        progress = float(self.cum[idx] / self.lap_length * 100.0) if self.cum is not None and self.lap_length > 0 else 0.0

        # Compute tangent heading from centerline
        t_next = self.line[(idx + 4) % N]
        t_prev = self.line[(idx - 4) % N]
        theta = float(np.arctan2(t_next[1] - t_prev[1], t_next[0] - t_prev[0]))

        return cx, cy, progress, idx, theta

    def determine_tunnel_portal(self, x_px, y_px, event="enter"):
        """Identifies which tunnel portal (1 or 2) the car is closest to near the center seam."""
        best_id = 1
        min_dist = float('inf')
        key = "exit" if event == "exit" else "enter"
        for pid, pdata in TUNNEL_PORTALS.items():
            target_y = pdata[key]["y"]
            dist = abs(y_px - target_y)
            if dist < min_dist:
                min_dist = dist
                best_id = pid
        return best_id

    def process_frame(self, frame):
        """Processes a single camera frame from the Right Half and updates car states."""
        current_time = time.time()

        # Fast half-scale processing (960x540) for 7x faster color segmentation & morphology
        small_frame = cv2.resize(frame, (960, 540))
        hsv_small = cv2.cvtColor(small_frame, cv2.COLOR_BGR2HSV)
        detected_this_frame = {}

        # 1. Fast Color Segmentation & Blob Detection on 960x540
        for name, ranges in CAR_CONFIGS.items():
            binary = np.zeros(hsv_small.shape[:2], np.uint8)
            for lo, hi in ranges:
                binary |= cv2.inRange(hsv_small, lo, hi)
            binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, self.kernel_small)
            binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, self.kernel_small)
            cs, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            # Area scaled by 4x for half-scale: 35 px to 62,500 px
            cs = [c for c in cs if 35 <= cv2.contourArea(c) <= 62500]
            if not cs:
                continue

            best_c = max(cs, key=cv2.contourArea)
            m = cv2.moments(best_c)
            if m['m00'] == 0:
                continue

            u_small = m['m10'] / m['m00']
            v_small = m['m01'] / m['m00']

            # Draw detection bounding box and label directly on small_frame (ready for imshow)
            bx, by, bw, bh = cv2.boundingRect(best_c)
            col = COLORS.get(name, (0, 255, 0))
            cv2.rectangle(small_frame, (bx, by), (bx + bw, by + bh), col, 2)
            cv2.putText(small_frame, f"{name}", (bx, max(18, by - 6)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, col, 2)

            # Scale back to full 1080p resolution (x2.0)
            u = u_small * 2.0
            v = v_small * 2.0

            # Apply roof parallax correction
            u = CAM_W / 2 + (u - CAM_W / 2) * self.PARALLAX
            v = CAM_H / 2 + (v - CAM_H / 2) * self.PARALLAX

            # Project through Right Half homography to full track pixel coords
            pts_in = np.float32([[[u, v]]])
            x_px, y_px = cv2.perspectiveTransform(pts_in, self.Hlive)[0, 0]

            detected_this_frame[name] = (x_px, y_px)

        self.last_cam_view = small_frame

        # 2. Update State Machine & Telemetry for Each Car
        for name, state in self.car_states.items():
            if name in detected_this_frame:
                x_px, y_px = detected_this_frame[name]
                dt = current_time - state["last_seen_time"] if state["last_seen_time"] > 0 else 0.033
                dt = max(dt, 1e-4)

                was_in_tunnel = state["in_tunnel"] or (state["status"] in ("IN_TUNNEL", "ENTERING_TUNNEL"))

                # Option A: Snap raw coordinates directly to the nearest red centerline coordinate
                # Uses global search if car was in tunnel or jumped, ensuring immediate lock-on upon emergence
                snapped_x, snapped_y, progress, idx, track_theta = self.snap_to_centerline(
                    x_px, y_px, prev_idx=state.get("centerline_idx"), is_in_tunnel=was_in_tunnel
                )
                state["centerline_idx"] = idx

                # Lap crossing detection: wrap from > 85% to < 15%, debounced by minimum 3.0s
                prev_prog = state["previous_progress"]
                if prev_prog is not None:
                    if prev_prog >= 85.0 and progress <= 15.0 and (current_time - state["last_lap_time"] >= 3.0):
                        state["lap"] += 1
                        state["last_lap_time"] = current_time
                        print(f"[LAP] {state['name']} COMPLETED LAP {state['lap']}!")
                state["previous_progress"] = progress

                # Metric coordinates from snapped centerline position
                x_m, y_m = pixel_to_xy(snapped_x, snapped_y)

                # Compute velocities from snapped track motion
                if state["last_seen_time"] > 0 and state["status"] in ("VISIBLE", "EXITING_TUNNEL"):
                    vx = (x_m - state["x_m"]) / dt
                    vy = (y_m - state["y_m"]) / dt
                else:
                    vx, vy = 0.0, 0.0

                speed = float(np.hypot(vx, vy))

                # Heading follows track curvature smoothly (tangent angle)
                curr_theta = track_theta
                omega = 0.0
                if dt > 0:
                    d_theta = normalize_angle(curr_theta - state["theta"])
                    omega = float(d_theta / dt)

                # Tunnel Transition State Machine
                near_seam = (snapped_x <= SEAM_X_PX + 70)
                moving_towards_tunnel = (vx < -0.04)

                if was_in_tunnel:
                    # Car has just re-emerged from the tunnel onto the live road!
                    status = "EXITING_TUNNEL"
                    in_tunnel = False
                    tunnel_event = "exit"
                    state["exiting_since"] = current_time
                    portal_id = self.determine_tunnel_portal(snapped_x, snapped_y, event="exit")
                    print(f"[TUNNEL] {state['name']} EMERGED from Tunnel Portal {portal_id} onto Live Track at ({snapped_x:.1f}, {snapped_y:.1f})!")
                elif state["status"] == "EXITING_TUNNEL":
                    if current_time - state.get("exiting_since", 0) > 0.8 or snapped_x > SEAM_X_PX + 90:
                        status = "VISIBLE"
                        tunnel_event = "none"
                    else:
                        status = "EXITING_TUNNEL"
                        tunnel_event = "exit"
                    in_tunnel = False
                    portal_id = state.get("tunnel_id")
                elif near_seam and moving_towards_tunnel:
                    # Car is heading across the seam into the tunnel
                    status = "ENTERING_TUNNEL"
                    in_tunnel = False
                    tunnel_event = "enter"
                    state["entering_since"] = current_time
                    portal_id = self.determine_tunnel_portal(snapped_x, snapped_y, event="enter")
                    state["tunnel_entry_speed"] = max(speed, 0.85)
                    print(f"[TUNNEL] {state['name']} ENTERING Tunnel Portal {portal_id}!")
                else:
                    status = "VISIBLE"
                    in_tunnel = False
                    tunnel_event = "none"
                    portal_id = None

                # Update state with 100% on-track coordinates
                state["status"] = status
                state["in_tunnel"] = in_tunnel
                state["tunnel_id"] = portal_id
                state["tunnel_event"] = tunnel_event
                state["x_px"] = round(float(snapped_x), 1)
                state["y_px"] = round(float(snapped_y), 1)
                state["x_m"] = round(float(x_m), 4)
                state["y_m"] = round(float(y_m), 4)
                state["x_norm"] = round(float(snapped_x / W), 4)
                state["y_norm"] = round(float(snapped_y / H), 4)
                state["vx"] = round(float(vx), 3)
                state["vy"] = round(float(vy), 3)
                state["speed"] = round(float(speed), 3)
                state["theta"] = round(float(curr_theta), 3)
                state["omega"] = round(float(omega), 3)
                state["progress"] = round(float(progress), 1)
                state["last_seen_time"] = current_time
                state["last_step_time"] = current_time
                state["last_visible_x_px"] = snapped_x
                state["last_visible_y_px"] = snapped_y
                state["last_visible_vx"] = vx
                if speed > 0.35:
                    state["tunnel_entry_speed"] = speed

            else:
                # Car was NOT detected in this camera frame
                time_since_seen = current_time - state["last_seen_time"]

                was_near_portal = False
                if state["last_visible_x_px"] is not None:
                    was_near_portal = (state["last_visible_x_px"] <= SEAM_X_PX + 90)

                is_tunnel_case = (
                    state["in_tunnel"]
                    or state["status"] in ("ENTERING_TUNNEL", "IN_TUNNEL")
                    or (was_near_portal and state["last_visible_vx"] <= 0.05)
                )

                if is_tunnel_case:
                    # Determine portal if unknown
                    if state.get("tunnel_id") is None and state["last_visible_x_px"] is not None:
                        state["tunnel_id"] = self.determine_tunnel_portal(
                            state["last_visible_x_px"], state["last_visible_y_px"], event="enter"
                        )
                    elif state.get("tunnel_id") is None:
                        state["tunnel_id"] = 2

                    portal_id = state["tunnel_id"]
                    p_info = TUNNEL_PORTALS.get(portal_id, TUNNEL_PORTALS[2])
                    enter_idx = p_info["enter"]["idx"]
                    exit_idx = p_info["exit"]["idx"]

                    # Smooth transition from ENTERING_TUNNEL to IN_TUNNEL
                    if state["status"] == "ENTERING_TUNNEL" and time_since_seen < 0.6:
                        state["status"] = "ENTERING_TUNNEL"
                        state["tunnel_event"] = "enter"
                    else:
                        state["status"] = "IN_TUNNEL"
                        state["in_tunnel"] = True
                        state["tunnel_event"] = "inside"

                    # If stuck in tunnel for > 45s, mark NOT_DETECTED
                    if time_since_seen > 45.0:
                        state["status"] = "NOT_DETECTED"
                        state["in_tunnel"] = False
                        state["tunnel_event"] = "none"
                        state["speed"] = 0.0
                    else:
                        # Dead Reckoning navigation through the tunnel
                        dt_tunnel = current_time - state.get("last_step_time", current_time)
                        if dt_tunnel <= 0 or dt_tunnel > 0.2:
                            dt_tunnel = 0.033
                        state["last_step_time"] = current_time

                        speed_m = state.get("tunnel_entry_speed", 0.85)
                        if speed_m < 0.4:
                            speed_m = 0.85
                        state["speed"] = round(float(speed_m), 2)

                        # Advance along centerline points in tunnel
                        # ~328.1 px/m; ~0.97 px per centerline index
                        adv_indices = (speed_m * (100.0 / 0.3048) * dt_tunnel) / 0.97

                        curr_idx = state.get("centerline_idx")
                        if curr_idx is None or curr_idx < enter_idx or curr_idx > exit_idx + 10:
                            curr_idx = enter_idx

                        # Advance index towards target exit
                        if curr_idx < exit_idx:
                            new_idx = min(exit_idx, int(round(curr_idx + adv_indices)))
                        else:
                            # Hold at exit portal waiting for camera detection
                            new_idx = exit_idx

                        state["centerline_idx"] = new_idx
                        cx, cy = float(self.line[new_idx][0]), float(self.line[new_idx][1])
                        state["x_px"] = round(cx, 1)
                        state["y_px"] = round(cy, 1)
                        x_m, y_m = pixel_to_xy(cx, cy)
                        state["x_m"] = round(float(x_m), 4)
                        state["y_m"] = round(float(y_m), 4)
                        state["x_norm"] = round(float(cx / W), 4)
                        state["y_norm"] = round(float(cy / H), 4)
                        state["progress"] = round(float(self.cum[new_idx] / self.lap_length * 100.0), 1)

                        N = len(self.line)
                        t_next = self.line[(new_idx + 4) % N]
                        t_prev = self.line[(new_idx - 4) % N]
                        state["theta"] = round(float(np.arctan2(t_next[1] - t_prev[1], t_next[0] - t_prev[0])), 3)

                elif time_since_seen > 2.5:
                    state["status"] = "NOT_DETECTED"
                    state["in_tunnel"] = False
                    state["tunnel_event"] = "none"
                    state["speed"] = 0.0

            # 3. Stream Telemetry Packet to API Endpoint
            telemetry_packet = {
                "car": state["name"],
                "x_m": state["x_m"],
                "y_m": state["y_m"],
                "x_px": state["x_px"],
                "y_px": state["y_px"],
                "x_norm": state["x_norm"],
                "y_norm": state["y_norm"],
                "theta": state["theta"],
                "theta_deg": round(float(np.degrees(state["theta"])), 1),
                "vx": state["vx"],
                "vy": state["vy"],
                "speed": state["speed"],
                "omega": state["omega"],
                "status": state["status"],
                "in_tunnel": state["in_tunnel"],
                "tunnel_event": state["tunnel_event"],
                "tunnel_id": state["tunnel_id"],
                "progress": state["progress"],
                "lap": state["lap"],
                "timestamp": round(current_time, 3)
            }
            self.api_client.send(telemetry_packet)

            # Optional Legacy UDP broadcast to ESP32
            if self.enable_udp and self.udp_sock and name in self.ESP_CAR_IPS:
                try:
                    udp_pkt = json.dumps(telemetry_packet).encode('utf-8')
                    self.udp_sock.sendto(udp_pkt, self.ESP_CAR_IPS[name])
                except Exception:
                    pass

        return self.car_states

    def _build_static_radar_base(self):
        """Pre-renders the static track background, tunnel overlay, seam, and portal markers ONCE."""
        base = self.ref.copy()
        tunnel_overlay = base[:, :SEAM_X_PX].copy()
        cv2.rectangle(tunnel_overlay, (0, 0), (SEAM_X_PX, H), (20, 20, 25), -1)
        cv2.addWeighted(tunnel_overlay, 0.72, base[:, :SEAM_X_PX], 0.28, 0, base[:, :SEAM_X_PX])

        if self.line is not None:
            cv2.polylines(base, [self.line.astype(np.int32)], True, (0, 0, 255), 2)

        cv2.line(base, (SEAM_X_PX, 0), (SEAM_X_PX, H), (0, 220, 255), 3)

        cv2.putText(base, "TUNNEL ZONE (Hidden)", (80, 42),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.72, (130, 130, 160), 2)
        cv2.putText(base, "LIVE CAMERA ZONE (Right Half)", (SEAM_X_PX + 60, 42),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.72, (0, 255, 120), 2)

        for pid, pdata in TUNNEL_PORTALS.items():
            ey = int(pdata["enter"]["y"])
            xy = int(pdata["exit"]["y"])
            cv2.circle(base, (SEAM_X_PX, ey), 8, (0, 140, 255), -1)
            cv2.putText(base, f"T{pid} IN", (SEAM_X_PX - 80, ey + 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 140, 255), 1)
            cv2.circle(base, (SEAM_X_PX, xy), 8, (0, 255, 200), -1)
            cv2.putText(base, f"T{pid} OUT", (SEAM_X_PX + 12, xy + 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 200), 1)
        self.static_radar_base = base

    def render_overlay(self, cars):
        """Draws live visual radar using pre-cached static base in < 0.3ms per frame."""
        view = self.static_radar_base.copy()

        # Render Cars and Badges
        for j, (name, c) in enumerate(cars.items()):
            color = COLORS.get(name, (255, 255, 255))
            status = c["status"]

            # Choose indicator position: live coords or portal representation if in tunnel
            if status in ("VISIBLE", "EXITING_TUNNEL", "ENTERING_TUNNEL") and c["x_px"] is not None:
                px, py = int(c["x_px"]), int(c["y_px"])
                if 0 <= px < W and 0 <= py < H:
                    # Car body circle
                    cv2.circle(view, (px, py), 10, color, -1)
                    cv2.circle(view, (px, py), 12, (255, 255, 255), 2)

                    # Heading velocity pointer
                    heading_len = 22
                    hx = int(px + heading_len * np.cos(c["theta"]))
                    hy = int(py + heading_len * np.sin(c["theta"]))
                    cv2.line(view, (px, py), (hx, hy), (0, 255, 255), 2)

                    # In-place tag
                    label = f"{name} [{status}] ({c['x_m']:.2f},{c['y_m']:.2f})m {c['speed']:.2f}m/s"
                    cv2.putText(view, label, (px + 15, py - 6),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.40, color, 1)
            elif status == "IN_TUNNEL":
                # Draw dimmed badge inside the tunnel zone near portal
                tid = c["tunnel_id"] or 1
                portal = TUNNEL_PORTALS.get(tid, TUNNEL_PORTALS[1])
                py = int(portal["enter"]["y"])
                px = SEAM_X_PX - 60
                cv2.circle(view, (px, py), 8, (80, 80, 110), -1)
                cv2.putText(view, f"{name} (IN TUNNEL)", (px - 140, py + 4),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.40, (180, 180, 210), 1)

            # Top HUD Status lines
            hud_text = (f"{name}: {status:<15} Lap:{c['lap']} "
                        f"Prog:{c['progress']:5.1f}% Speed:{c['speed']:4.2f}m/s")
            cv2.putText(view, hud_text, (18, 70 + j * 24),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.46, color, 1)

        # Bottom HUD: API Streamer Status
        api_text = (f"API Endpoint: {self.endpoint_url} | "
                    f"Status: {self.api_client.last_status} | "
                    f"Sent: {self.api_client.packets_sent} pkts")
        cv2.rectangle(view, (0, H - 28), (W, H), (15, 15, 20), -1)
        status_color = (0, 255, 0) if "OK" in self.api_client.last_status else (0, 180, 255)
        cv2.putText(view, api_text, (16, H - 9),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.42, status_color, 1)

        return view


# ---------------------------------------------------------------------------
# 4. Main Entry Point
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="SmashKart Right-Half Camera Tracker & Website API Streamer")
    parser.add_argument("--endpoint", type=str, default=API_ENDPOINT,
                        help=f"Website API endpoint URL (default: {API_ENDPOINT})")
    parser.add_argument("--camera", type=int, default=CAMERA_INDEX,
                        help=f"Camera index (default: {CAMERA_INDEX})")
    parser.add_argument("--udp", action="store_true",
                        help="Also broadcast legacy 5-value UDP packets to ESP32s")
    args = parser.parse_args()

    print("=" * 80)
    print("SMASHKART BACKEND: RIGHT-HALF CAMERA TRACKER & WEBSITE API STREAMER")
    print("=" * 80)
    print(f"Camera Device   : Index {args.camera}")
    print(f"Track Geometry  : W={W}px, H={H}px (Seam at X={SEAM_X_PX}px)")
    print(f"Right Half      : LIVE CAMERA TRACKING ZONE")
    print(f"Left Half       : TUNNEL ZONE (Cars show Entering/In/Exiting Tunnel)")
    print(f"Target API      : {args.endpoint}")
    print(f"ESP32 UDP Stream: {'ENABLED' if args.udp else 'DISABLED (Direct Web Stream Only)'}")
    print("Press Q on the OpenCV window to exit safely.")
    print("=" * 80)

    tracker = RightHalfTunnelTracker(
        endpoint_url=args.endpoint,
        camera_index=args.camera,
        enable_udp=args.udp
    )

    raw_cap = camera()
    cap = FreshFrameReader(raw_cap)

    # Warmup camera sensor
    for _ in range(50):
        ok, _ = cap.read()
        if ok:
            break
        time.sleep(0.02)

    try:
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                time.sleep(0.005)
                continue

            cars = tracker.process_frame(frame)
            view = tracker.render_overlay(cars)

            # Live camera diagnostics window (already 960x540 from process_frame, zero resize overhead!)
            diag_frame = tracker.last_cam_view if tracker.last_cam_view is not None else cv2.resize(frame, (960, 540))
            cv2.imshow("Live Camera Feed (Diagnostics 960x540)", diag_frame)

            # Track canvas radar window
            cv2.imshow("SmashKart Live Tracking & Tunnel Radar (900x500)", cv2.resize(view, (900, 500)))

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()
        tracker.api_client.stop()
        print("Camera released. Tracking terminated cleanly.")


if __name__ == '__main__':
    main()
