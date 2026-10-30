import os
import cv2
import numpy as np
from pathlib import Path

P = Path(__file__).resolve().parent

# Camera configuration (DirectShow with MSMF fallback)
CAMERA_INDEX = int(os.getenv('CAMERA_INDEX', '0'))
CAM_W = 1920
CAM_H = 1080

# Sunlight & Anti-Glare Exposure Override (None = Auto-exposure; -5 to -8 = Bright Sunlight)
CAMERA_EXPOSURE = os.getenv('CAMERA_EXPOSURE', None)

# Track canvas dimensions (1900 x 1100 px, representing 19 ft x 11 ft)
W = 1900
H = 1100
PX_PER_M = 100.0 / 0.3048

# Physical marker coordinates in metres (Origin (0,0) is full-track Top-Left)
# Track width: 19 ft (5.7912 m), Track height: 11 ft (3.3528 m)
TAG_XY = {
    0: (0.0, 0.0),                     # Outer Top-Left Corner
    1: (19.0 * 0.3048, 0.0),           # Outer Top-Right Corner
    2: (19.0 * 0.3048, 11.0 * 0.3048), # Outer Bottom-Right Corner
    3: (0.0, 11.0 * 0.3048)            # Outer Bottom-Left Corner
}

TRACK_TAGS = [0, 1, 2, 3]

# Calibrated robust HSV profiles (Live sampled across all track sectors)
# CAR 1 = Crimson Red, CAR 2 = Royal Blue, CAR 3 = Vibrant Neon Orange
CAR_CONFIGS = {
    'Car 1 Red': [
        # Standard Red (lower hue band wrap-around)
        (np.array([0, 75, 115]), np.array([10, 255, 255])),
        # Standard Red (upper hue band: sampled 172-177, S:114-220, V:180-255)
        (np.array([166, 75, 115]), np.array([179, 255, 255])),
    ],
    'Car 2 Blue': [
        # Royal / Electric Blue (sampled 106-112, S:106-143, V:127-249)
        (np.array([97, 65, 80]), np.array([121, 255, 255])),
    ],
    'Car 3 Orange': [
        # Vibrant Neon Orange (Hue 12-26: completely isolated from Red 0-10 and Green floor)
        (np.array([12, 110, 90]), np.array([26, 255, 255])),
    ]
}

COLORS = {
    'Car 1 Red': (0, 0, 255),
    'Car 2 Blue': (255, 0, 0),
    'Car 3 Orange': (0, 140, 255)
}

def camera(index=None):
    idx = CAMERA_INDEX if index is None else index
    cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
    if not cap.isOpened():
        cap = cv2.VideoCapture(idx, cv2.CAP_MSMF)
    if not cap.isOpened():
        cap = cv2.VideoCapture(idx)
    if not cap.isOpened():
        raise RuntimeError(f'Webcam unavailable at index {idx}. Check USB connection.')
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAM_W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_H)
    cap.set(cv2.CAP_PROP_FPS, 30)
    # Enable hardware automatic white balance for natural true-to-life colors
    cap.set(cv2.CAP_PROP_AUTO_WB, 1)

    # Apply manual anti-sunlight exposure if configured
    if CAMERA_EXPOSURE is not None:
        try:
            exp_val = float(CAMERA_EXPOSURE)
            cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)  # 0.25 = manual mode in DirectShow
            cap.set(cv2.CAP_PROP_EXPOSURE, exp_val)
            print(f"[Camera] Applied anti-sunlight exposure: {exp_val}")
        except Exception as e:
            print(f"[Camera] Warning: could not set manual exposure: {e}")

    return cap

def detector():
    params = cv2.aruco.DetectorParameters()
    params.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
    return cv2.aruco.ArucoDetector(
        cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50),
        params
    )

def xy_to_pixel(x, y):
    return np.array([x * PX_PER_M, y * PX_PER_M], dtype=np.float32)

def pixel_to_xy(px, py):
    return (float(px / PX_PER_M), float(py / PX_PER_M))

def make_H(frame, ids_needed=TRACK_TAGS):
    """Computes perspective homography matrix for the full single track.
    Maps markers [0 (TL), 1 (TR), 2 (BR), 3 (BL)] to canvas coordinates [0..W] x [0..H].
    """
    corners, ids, _ = detector().detectMarkers(frame)
    if ids is None:
        return None

    found = {int(i): c[0].mean(axis=0) for c, i in zip(corners, ids.flatten())}
    if not all(i in found for i in ids_needed):
        return None

    # Source points in live camera frame: TL (0), TR (1), BR (2), BL (3)
    src = np.float32([found[i] for i in ids_needed])

    # Destination points: 4 outer corners of full canvas
    dst = np.float32([
        [0, 0],            # Top-Left: Tag 0
        [W - 1, 0],        # Top-Right: Tag 1
        [W - 1, H - 1],    # Bottom-Right: Tag 2
        [0, H - 1]         # Bottom-Left: Tag 3
    ])

    return cv2.getPerspectiveTransform(src, dst)

def load_progress():
    line = np.load(P / 'dense_centerline.npy')
    cum = np.load(P / 'cumulative_distance.npy')
    length = float(np.load(P / 'lap_length.npy'))
    mask = cv2.imread(str(P / 'track_mask.png'), 0)
    if mask is None:
        raise FileNotFoundError('track_mask.png not found')
    return line, cum, length, mask

def progress_at(x, y, line, cum, length, mask):
    ix, iy = round(x), round(y)
    if not (0 <= ix < mask.shape[1] and 0 <= iy < mask.shape[0]):
        return None
    if mask[iy, ix] != 255:
        return None
    idx = int(np.argmin(np.sum((line - np.array([x, y])) ** 2, axis=1)))
    return float(cum[idx] / length * 100.0)

def load_homography():
    """Load homography matrix for the track.
    Checks perspective_matrix.npy first, then backward-compatible fallback names.
    """
    candidates = [P / 'perspective_matrix.npy', P / 'H_right_live.npy', P / 'H_right.npy']
    for cand in candidates:
        if cand.exists():
            return np.load(cand), cand.name
    raise FileNotFoundError("No homography matrix found (checked perspective_matrix.npy, H_right_live.npy, H_right.npy)")

# Backward-compatible alias
load_right_homography = load_homography

# WebSocket Bridge Endpoint (ws://127.0.0.1:8080)
API_ENDPOINT = os.getenv('API_ENDPOINT', 'ws://127.0.0.1:8080')

# Desk ESP32 Serial Bridge (USB-to-ESP-NOW transmitter)
ESP_SERIAL_PORT = os.getenv('ESP_SERIAL_PORT', 'auto')
ESP_BAUDRATE = int(os.getenv('ESP_BAUDRATE', '115200'))
