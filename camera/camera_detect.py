
import cv2

found = []

for index in range(5):
    cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)

    if cap.isOpened():
        ret, frame = cap.read()

        if ret and frame is not None:
            height, width = frame.shape[:2]
            print(f"Camera {index}: {width}x{height}")
            found.append(index)

    cap.release()

print("Available camera indices:", found)
