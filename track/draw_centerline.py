import cv2
import numpy as np
from pathlib import Path

TRACK_DIR = Path(__file__).resolve().parent

image = cv2.imread(str(TRACK_DIR / "track_reference.png"))
mask = cv2.imread(
    str(TRACK_DIR / "track_mask.png"),
    cv2.IMREAD_GRAYSCALE
)

if image is None or mask is None:
    raise FileNotFoundError("Reference image or mask missing")

if image.shape[:2] != mask.shape:
    raise ValueError("Reference image and mask dimensions differ")

points = []

def mouse_callback(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
        if mask[y, x] == 255:
            points.append((x, y))
            print(f"Point added: ({x}, {y})")
        else:
            print("Click inside the white track area")

cv2.namedWindow("Draw Centerline")
cv2.setMouseCallback("Draw Centerline", mouse_callback)

print("Click points along the center of the track")
print("Follow one complete lap in racing direction")
print("U = Undo last point")
print("S = Save")
print("Q = Quit")

while True:
    display = image.copy()

    # Draw track mask as green overlay
    overlay = display.copy()
    overlay[mask == 255] = (0, 255, 0)
    display = cv2.addWeighted(display, 0.8, overlay, 0.2, 0)

    # Draw centerline
    for i, point in enumerate(points):
        cv2.circle(display, point, 4, (0, 0, 255), -1)

        if i > 0:
            cv2.line(
                display,
                points[i - 1],
                points[i],
                (0, 0, 255),
                2
            )

    if len(points) > 2:
        cv2.line(
            display,
            points[-1],
            points[0],
            (0, 0, 255),
            2
        )

    cv2.imshow("Draw Centerline", display)

    key = cv2.waitKey(20) & 0xFF

    if key == ord("u") and points:
        points.pop()
        print("Last point removed")

    elif key == ord("s"):
        if len(points) < 3:
            print("At least 3 points required")
            continue

        # Close loop by repeating first point
        closed_points = np.array(
            points + [points[0]],
            dtype=np.float32
        )

        np.save(
            str(TRACK_DIR / "centerline_points.npy"),
            closed_points
        )

        print("Centerline saved successfully!")

    elif key == ord("q"):
        break

cv2.destroyAllWindows()