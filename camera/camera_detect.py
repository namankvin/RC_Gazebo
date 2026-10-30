import cv2

print("=" * 60)
print("SCANNING FOR ALL CONNECTED CAMERAS (Indices 0 to 9)...")
print("=" * 60)

found = []

for index in range(10):
    # Try DirectShow first, then default backend
    cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
    backend = "DirectShow"
    if not cap.isOpened():
        cap = cv2.VideoCapture(index)
        backend = "Default (MSMF)"

    if cap.isOpened():
        ret, frame = cap.read()
        if ret and frame is not None:
            height, width = frame.shape[:2]
            print(f"  [+] Found Camera Index {index}: {width}x{height} (Backend: {backend})")
            found.append(index)
        cap.release()

print("=" * 60)
print(f"Available Camera Indices: {found}")
print("=" * 60)

if not found:
    print("No cameras detected. Check USB connection or Windows Camera privacy settings.")
elif len(found) == 1:
    print(f"Only ONE camera detected (Index {found[0]}).")
    print("If your external USB camera is plugged in:")
    print("  1. Unplug and replug the USB cable into a different port (prefer USB 3.0).")
    print("  2. Check if another app (Teams, Zoom, Windows Camera app) is using it.")
    print("  3. Check Windows Settings -> Privacy & Security -> Camera (make sure camera access is ON).")
else:
    print(f"Multiple cameras detected! Your front camera is likely Index 0.")
    print(f"Your external USB overhead camera is likely Index {found[1]}.")
    print(f"To test: python camera/camera_test.py {found[1]}")
