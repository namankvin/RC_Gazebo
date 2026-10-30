import cv2
import sys

# Pass camera index as argument: python camera/camera_test.py 0 (or 1, 2)
# Defaults to 0 if not specified
CAMERA_INDEX = int(sys.argv[1]) if len(sys.argv) > 1 else 0

def open_camera(index):
    # Try DirectShow first (fast, reliable on Windows)
    cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
    if not cap.isOpened():
        # Fallback to default Media Foundation backend
        cap = cv2.VideoCapture(index)
    if not cap.isOpened():
        raise RuntimeError(f"Camera index {index} could not open. Run 'python camera/camera_detect.py' to see available cameras.")

    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
    cap.set(cv2.CAP_PROP_FPS, 30)
    # Enable hardware automatic white balance
    cap.set(cv2.CAP_PROP_AUTO_WB, 1)
    return cap

cap = open_camera(CAMERA_INDEX)
print("=" * 60)
print(f"CAMERA TEST RUNNING ON DEVICE INDEX: {CAMERA_INDEX}")
print("Auto White Balance : ENABLED")
print("Controls:")
print("  [Q] - Quit")
print("  [S] - Open Windows Camera Properties dialog")
print("  [W] - Toggle Auto White Balance")
print("=" * 60)

auto_wb = 1
while True:
    ok, frame = cap.read()
    if not ok:
        print("Frame read failed")
        break

    # Display HUD text on test preview
    preview = cv2.resize(frame, (960, 540))
    cv2.putText(preview, f"Camera {CAMERA_INDEX} (960x540 Preview) | [S] Settings | [Q] Quit",
                (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 0), 2)
    cv2.imshow("Camera Preview", preview)

    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break
    elif key == ord('s'):
        cap.set(cv2.CAP_PROP_SETTINGS, 1)
    elif key == ord('w'):
        auto_wb = 1 - auto_wb
        cap.set(cv2.CAP_PROP_AUTO_WB, auto_wb)
        print(f"Auto White Balance: {'ENABLED' if auto_wb else 'DISABLED'}")

cap.release()
cv2.destroyAllWindows()
