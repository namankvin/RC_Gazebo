import cv2
import sys

# Index 1 is the external USB webcam (Index 0 is built-in laptop camera)
CAMERA_INDEX = int(sys.argv[1]) if len(sys.argv) > 1 else 1

def open_camera(index):
    cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
    if not cap.isOpened(): raise RuntimeError(f"Camera {index} could not open")
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
    cap.set(cv2.CAP_PROP_FPS, 30)
    # Enable hardware automatic white balance (removes green tint)
    cap.set(cv2.CAP_PROP_AUTO_WB, 1)
    return cap

cap = open_camera(CAMERA_INDEX)
print("=" * 60)
print(f"CAMERA TEST RUNNING ON DEVICE INDEX: {CAMERA_INDEX}")
print("Auto White Balance : ENABLED (Normal Natural Color)")
print("Keys:")
print("  [Q] - Quit")
print("  [S] - Open Camera Settings Dialog (adjust color/exposure)")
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
    cv2.putText(preview, f"Camera {CAMERA_INDEX} (1080p@30) | [S] Settings | [W] Auto-WB | [Q] Quit",
                (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 0), 2)
    cv2.imshow("Camera Preview (Natural Color)", preview)

    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break
    elif key == ord('s'):
        # Open Windows camera driver properties dialog
        cap.set(cv2.CAP_PROP_SETTINGS, 1)
    elif key == ord('w'):
        auto_wb = 1 - auto_wb
        cap.set(cv2.CAP_PROP_AUTO_WB, auto_wb)
        state_str = "ENABLED" if auto_wb else "DISABLED"
        print(f"[Camera] Auto White Balance: {state_str}")

cap.release()
cv2.destroyAllWindows()
