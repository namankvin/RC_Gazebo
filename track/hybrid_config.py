import cv2, numpy as np
from pathlib import Path
P=Path(__file__).resolve().parent
CAMERA_INDEX=1; CAM_W=1920; CAM_H=1080
W=1800; H=1000; PX_PER_M=100/0.3048
# Right-Half physical marker coordinates in metres (Origin (0,0) is full-track Top-Left / outer corner of Tunnel)
# Center seam is at x = 9 ft (2.7432 m). Right edge is at x = 18 ft (5.4864 m).
TAG_XY = {
    0: (9.0 * 0.3048, 0.0),           # Center Seam Top
    1: (18.0 * 0.3048, 0.0),          # Right Top Corner
    2: (18.0 * 0.3048, 10.0 * 0.3048),# Right Bottom Corner
    3: (9.0 * 0.3048, 10.0 * 0.3048)  # Center Seam Bottom
}
# Only Right Half is observed by camera (Left Half is enclosed Tunnel)
RIGHT_HALF_TAGS = [0, 1, 2, 3]
HALVES = {'right': RIGHT_HALF_TAGS}

# Calibrated from live camera under normal, flashlight, and shadow lighting
# Calibrated robust HSV profiles (with high-saturation floor-rejection thresholds)
# CAR 1 = Crimson Red, CAR 2 = Royal Blue, CAR 3 = Vibrant Neon Orange
CAR_CONFIGS = {
    'Car 1 Red': [
        # Standard Red (lower hue band)
        (np.array([0, 110, 80]), np.array([10, 255, 255])),
        # Standard Red (upper hue wrap-around band)
        (np.array([168, 110, 80]), np.array([179, 255, 255])),
    ],
    'Car 2 Blue': [
        # Royal / Electric Blue (S >= 110 strictly rejects white road glare)
        (np.array([95, 110, 80]), np.array([125, 255, 255])),
    ],
    'Car 3 Orange': [
        # Vibrant Neon Orange (Hue 12-26: completely isolated from Red 0-10 and Green floor 40-75)
        (np.array([12, 120, 95]), np.array([26, 255, 255])),
    ]
}
COLORS = {'Car 1 Red': (0, 0, 255), 'Car 2 Blue': (255, 0, 0), 'Car 3 Orange': (0, 140, 255)}
def camera():
 cap=cv2.VideoCapture(CAMERA_INDEX,cv2.CAP_DSHOW)
 if not cap.isOpened(): raise RuntimeError('Webcam unavailable')
 cap.set(cv2.CAP_PROP_FOURCC,cv2.VideoWriter_fourcc(*'MJPG'))
 cap.set(cv2.CAP_PROP_FRAME_WIDTH,CAM_W);cap.set(cv2.CAP_PROP_FRAME_HEIGHT,CAM_H)
 cap.set(cv2.CAP_PROP_FPS,30)
 # Enable hardware automatic white balance for natural true-to-life colors
 cap.set(cv2.CAP_PROP_AUTO_WB,1)
 return cap
def detector():
 params=cv2.aruco.DetectorParameters()
 params.cornerRefinementMethod=cv2.aruco.CORNER_REFINE_SUBPIX
 return cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50),params)
def xy_to_pixel(x,y):return np.array([x*PX_PER_M,y*PX_PER_M],dtype=np.float32)
def pixel_to_xy(px,py):return (float(px / PX_PER_M), float(py / PX_PER_M))
def make_H(frame, ids_needed=RIGHT_HALF_TAGS):
    """Computes perspective homography transform matrix for the Right-Half Camera Zone.
    Maps markers [0 (TL), 1 (TR), 2 (BR), 3 (BL)] to canvas coordinates [W/2 .. W].
    """
    corners, ids, _ = detector().detectMarkers(frame)
    if ids is None:
        return None

    found = {int(i): c[0].mean(axis=0) for c, i in zip(corners, ids.flatten())}
    if not all(i in found for i in ids_needed):
        return None

    # Source points in live camera frame (TL: Tag 0, TR: Tag 1, BR: Tag 2, BL: Tag 3)
    src = np.float32([found[i] for i in ids_needed])
    half_W = W / 2.0  # 900 px

    # Right Half maps to [half_W .. W]
    dst = np.float32([
        [half_W, 0],       # Top-Left: Tag 0 (center seam top)
        [W - 1, 0],        # Top-Right: Tag 1
        [W - 1, H - 1],    # Bottom-Right: Tag 2
        [half_W, H - 1]    # Bottom-Left: Tag 3 (center seam bottom)
    ])

    return cv2.getPerspectiveTransform(src, dst)

def load_progress():
 line=np.load(P/'dense_centerline.npy');cum=np.load(P/'cumulative_distance.npy')
 length=float(np.load(P/'lap_length.npy'))
 mask=cv2.imread(str(P/'track_mask.png'),0)
 if mask is None:raise FileNotFoundError('track_mask.png')
 return line,cum,length,mask
def progress_at(x,y,line,cum,length,mask):
 ix,iy=round(x),round(y)
 if not (0<=ix<mask.shape[1] and 0<=iy<mask.shape[0]):return None
 if mask[iy,ix]!=255:return None
 idx=int(np.argmin(np.sum((line-np.array([x,y]))**2,axis=1)))
 return float(cum[idx]/length*100)

import os

# WebSocket Bridge Endpoint (ws://127.0.0.1:8080 / Cloudflare Tunnel)
API_ENDPOINT = os.getenv('API_ENDPOINT', 'ws://127.0.0.1:8080')
SEAM_X_PX = int(W // 2)  # 900 px - Boundary dividing Left Half (Tunnel) and Right Half (Camera)

# Tunnel portal coordinates where track centerline crosses the center seam (x=900)
TUNNEL_PORTALS = {
    1: {
        'name': 'Tunnel Portal 1',
        'enter': {'x': 900.0, 'y': 819.0, 'progress': 7.3, 'idx': 482},
        'exit':  {'x': 900.0, 'y': 706.0, 'progress': 9.9, 'idx': 655},
    },
    2: {
        'name': 'Tunnel Portal 2 (Main Tunnel)',
        'enter': {'x': 900.0, 'y': 482.0, 'progress': 20.4, 'idx': 1353},
        'exit':  {'x': 900.0, 'y': 357.0, 'progress': 58.8, 'idx': 3909},
    }
}

def load_right_homography():
    """Load homography for Right Half live camera zone.
    Prioritizes H_right_live.npy from recalibrate_right.py, then H_right.npy, then perspective_matrix.npy.
    """
    candidates = [P / 'H_right_live.npy', P / 'H_right.npy', P / 'perspective_matrix.npy']
    for cand in candidates:
        if cand.exists():
            return np.load(cand), cand.name
    raise FileNotFoundError("No homography matrix found (checked H_right_live.npy, H_right.npy, perspective_matrix.npy)")

# Desk ESP32 Serial Bridge (USB-to-ESP-NOW transmitter)
ESP_SERIAL_PORT = os.getenv('ESP_SERIAL_PORT', 'auto')
ESP_BAUDRATE = int(os.getenv('ESP_BAUDRATE', '115200'))
