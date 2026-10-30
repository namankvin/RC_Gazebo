import cv2
import numpy as np
import sys
from pathlib import Path

# Add track directory to sys.path to read hybrid_config
_DIR = Path(__file__).resolve().parent.parent
if str(_DIR / "track") not in sys.path:
    sys.path.insert(0, str(_DIR / "track"))

try:
    from hybrid_config import CAMERA_INDEX as CFG_CAMERA_INDEX
except Exception:
    CFG_CAMERA_INDEX = 1

# Accept camera index as command-line argument, e.g.: python camera/pick_hsv_color.py 1
CAMERA_INDEX = int(sys.argv[1]) if len(sys.argv) > 1 else CFG_CAMERA_INDEX

def open_camera(index):
    # Try DirectShow first, then MSMF, then default backend
    cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
    if not cap.isOpened():
        cap = cv2.VideoCapture(index, cv2.CAP_MSMF)
    if not cap.isOpened():
        cap = cv2.VideoCapture(index)
    if not cap.isOpened():
        raise RuntimeError(
            f"Camera {index} could not open.\n"
            f"Try running with another index: 'python camera/pick_hsv_color.py {0 if index != 0 else 1}'"
        )
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
    cap.set(cv2.CAP_PROP_FPS, 30)
    # Enable hardware automatic white balance for natural true-to-life colors
    cap.set(cv2.CAP_PROP_AUTO_WB, 1)
    return cap

print("=" * 60)
print(f"HSV COLOR PICKER - OPENING CAMERA INDEX: {CAMERA_INDEX}")
print("If this is your laptop front webcam instead of your overhead camera:")
print(f"  Press 'Q' and run: python camera/pick_hsv_color.py {0 if CAMERA_INDEX != 0 else 1}")
print("=" * 60)
print("Instructions:")
print("  1. Click the centre of a matte car roof to sample HSV.")
print("  2. Copy the printed lower/upper np.array values into CAR_CONFIGS in track/hybrid_config.py.")
print("  3. Press 'S' to open Camera Settings (adjust exposure / reduce sunlight glare).")
print("  4. Press 'Q' to exit.")
print("=" * 60)

cap = open_camera(CAMERA_INDEX)
last = None

def click(event, x, y, flags, param):
    global last
    if event == cv2.EVENT_LBUTTONDOWN and last is not None:
        hsv = cv2.cvtColor(last, cv2.COLOR_BGR2HSV)
        sx = min(last.shape[1] - 1, int(x * last.shape[1] / 960))
        sy = min(last.shape[0] - 1, int(y * last.shape[0] / 540))
        h, s, v = [int(z) for z in hsv[sy, sx]]
        if h <= 10 or h >= 168:
            ranges = [(0, max(10, h + 5)), (max(168, h - 5), 179)]
        else:
            ranges = [(max(0, h - 8), min(179, h + 8))]
        lo_s, hi_s = max(0, s - 50), min(255, s + 50)
        lo_v, hi_v = max(0, v - 60), min(255, v + 40)
        print(f"\nClicked HSV at ({sx}, {sy}): [{h}, {s}, {v}]")
        print("Suggested CAR_CONFIGS bounds:")
        for lo_h, hi_h in ranges:
            print(f"  (np.array([{lo_h}, {lo_s}, {lo_v}]), np.array([{hi_h}, {hi_s}, {hi_v}])),")

window_name = f"HSV Picker 960x540 (Camera {CAMERA_INDEX})"
cv2.namedWindow(window_name)
cv2.setMouseCallback(window_name, click)

while True:
    ok, frame = cap.read()
    if not ok:
        break
    last = frame.copy()
    cv2.imshow(window_name, cv2.resize(frame, (960, 540)))
    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break
    elif key == ord('s'):
        cap.set(cv2.CAP_PROP_SETTINGS, 1)

cap.release()
cv2.destroyAllWindows()
