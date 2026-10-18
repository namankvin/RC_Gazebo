import cv2
import numpy as np
from pathlib import Path

TRACK_DIR = Path(__file__).resolve().parent

image = cv2.imread(str(TRACK_DIR / "track_reference.png"))

if image is None:
    raise FileNotFoundError("track_reference.png not found")

height, width = image.shape[:2]

# Start with a completely black mask
mask = np.zeros((height, width), dtype=np.uint8)

drawing = False
brush_size = 15

def draw(event, x, y, flags, param):
    global drawing

    if event == cv2.EVENT_LBUTTONDOWN:
        drawing = True

    elif event == cv2.EVENT_LBUTTONUP:
        drawing = False

    if drawing or event == cv2.EVENT_LBUTTONDOWN:
        cv2.circle(
            mask,
            (x, y),
            brush_size,
            255,
            -1
        )

cv2.namedWindow("Draw Track Mask")
cv2.setMouseCallback("Draw Track Mask", draw)

print("LEFT MOUSE: Paint valid track white")
print("S: Save mask")
print("R: Reset mask")
print("Q: Quit")

while True:
    # Overlay the white mask on the reference image
    overlay = image.copy()
    overlay[mask == 255] = (0, 255, 0)

    display = cv2.addWeighted(
        image, 0.6,
        overlay, 0.4,
        0
    )

    cv2.imshow("Draw Track Mask", display)

    key = cv2.waitKey(1) & 0xFF

    if key == ord("s"):
        output = TRACK_DIR / "track_mask.png"
        cv2.imwrite(str(output), mask)
        print(f"Mask saved: {output}")

    elif key == ord("r"):
        mask[:] = 0
        print("Mask reset")

    elif key == ord("q"):
        break

cv2.destroyAllWindows()