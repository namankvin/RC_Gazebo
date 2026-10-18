import cv2
import numpy as np
from pathlib import Path

TRACK_DIR = Path(__file__).resolve().parent

# Load existing files
image = cv2.imread(str(TRACK_DIR / "track_reference.png"))
mask = cv2.imread(
    str(TRACK_DIR / "track_mask.png"),
    cv2.IMREAD_GRAYSCALE
)

centerline = np.load(TRACK_DIR / "dense_centerline.npy")
cumulative = np.load(TRACK_DIR / "cumulative_distance.npy")
lap_length = float(np.load(TRACK_DIR / "lap_length.npy"))

if image is None or mask is None:
    raise FileNotFoundError("Track image or mask missing")

if len(centerline) != len(cumulative):
    raise ValueError("Centerline and distance arrays differ")

selected_point = None
nearest_point = None
progress = 0.0
status = "Click anywhere on the track"

def mouse_callback(event, x, y, flags, param):
    global selected_point, nearest_point, progress, status

    if event != cv2.EVENT_LBUTTONDOWN:
        return

    selected_point = (x, y)

    if mask[y, x] == 0:
        status = "OFF TRACK"
        nearest_point = None
        progress = 0.0
        print(f"({x}, {y}) -> OFF TRACK")
        return

    status = "ON TRACK"

    # Find nearest centerline point
    distances = np.linalg.norm(
        centerline - np.array([x, y]),
        axis=1
    )

    nearest_index = np.argmin(distances)
    nearest_point = tuple(
        centerline[nearest_index].astype(int)
    )

    # Calculate progress percentage
    progress = (
        cumulative[nearest_index] / lap_length
    ) * 100

    print(
        f"Position: ({x}, {y}) | "
        f"Nearest: {nearest_point} | "
        f"Progress: {progress:.2f}%"
    )

cv2.namedWindow("Track Progress Test")
cv2.setMouseCallback(
    "Track Progress Test",
    mouse_callback
)

while True:
    display = image.copy()

    # Draw centerline
    pts = centerline.astype(np.int32)
    cv2.polylines(
        display,
        [pts],
        True,
        (0, 0, 255),
        2
    )

    if selected_point is not None:
        cv2.circle(
            display, selected_point, 6,
            (255, 0, 0), -1
        )

    if nearest_point is not None:
        cv2.circle(
            display, nearest_point, 6,
            (0, 255, 255), -1
        )

        cv2.line(
            display,
            selected_point,
            nearest_point,
            (0, 255, 255),
            1
        )

    cv2.putText(
        display,
        f"{status} | Progress: {progress:.2f}%",
        (20, 35),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 255, 0),
        2
    )

    cv2.imshow("Track Progress Test", display)

    if cv2.waitKey(20) & 0xFF == ord("q"):
        break

cv2.destroyAllWindows()