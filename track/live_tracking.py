import cv2
import numpy as np
from pathlib import Path

# ---------------- CONFIGURATION ----------------

TRACK_DIR = Path(__file__).resolve().parent

CAMERA_INDEX = 1  # Use your working OV9281 index
CAR_IDS = [6, 5]

# Colors are BGR in OpenCV
CAR_COLORS = {
    6: (255, 0, 0),    # Blue
    5: (0, 255, 255)   # Yellow
}

# ---------------- LOAD TRACK DATA ----------------

reference = cv2.imread(
    str(TRACK_DIR / "track_reference.png")
)

mask = cv2.imread(
    str(TRACK_DIR / "track_mask.png"),
    cv2.IMREAD_GRAYSCALE
)

matrix = np.load(
    TRACK_DIR / "perspective_matrix.npy"
)

centerline = np.load(
    TRACK_DIR / "dense_centerline.npy"
)

cumulative = np.load(
    TRACK_DIR / "cumulative_distance.npy"
)

lap_length = float(
    np.load(TRACK_DIR / "lap_length.npy")
)

if reference is None or mask is None:
    raise FileNotFoundError("Track image or mask missing")

if reference.shape[:2] != mask.shape:
    raise ValueError("Track image and mask sizes differ")

if len(centerline) != len(cumulative):
    raise ValueError("Centerline data lengths differ")

if lap_length <= 0:
    raise ValueError("Invalid lap length")

height, width = mask.shape

# ---------------- ARUCO DETECTOR ----------------

dictionary = cv2.aruco.getPredefinedDictionary(
    cv2.aruco.DICT_4X4_50
)

parameters = cv2.aruco.DetectorParameters()

detector = cv2.aruco.ArucoDetector(
    dictionary,
    parameters
)

# ---------------- CAMERA ----------------

cap = cv2.VideoCapture(
    CAMERA_INDEX,
    cv2.CAP_DSHOW
)

if not cap.isOpened():
    raise RuntimeError("Cannot open OV9281 camera")

# ---------------- MAIN LOOP ----------------

print("Live tracking started")
print("Tracking ArUco IDs:", CAR_IDS)
print("Press Q to quit")

while True:

    ret, frame = cap.read()

    if not ret:
        print("Camera frame failed")
        break

    # Detect all visible ArUco markers
    corners, ids, rejected = detector.detectMarkers(frame)

    camera_display = frame.copy()
    track_display = reference.copy()

    # Draw centerline on track
    cv2.polylines(
        track_display,
        [centerline.astype(np.int32)],
        True,
        (0, 0, 255),
        2
    )

    detected_cars = set()

    if ids is not None:

        cv2.aruco.drawDetectedMarkers(
            camera_display,
            corners,
            ids
        )

        for marker_corners, marker_id in zip(
            corners, ids.flatten()
        ):

            marker_id = int(marker_id)

            # Ignore corner calibration markers
            if marker_id not in CAR_IDS:
                continue

            detected_cars.add(marker_id)

            # Find marker center in camera image
            points = marker_corners[0]
            center = np.mean(points, axis=0)

            raw_x, raw_y = center

            # Transform camera coordinates
            # into reference track coordinates
            source_point = np.array(
                [[[raw_x, raw_y]]],
                dtype=np.float32
            )

            transformed = cv2.perspectiveTransform(
                source_point,
                matrix
            )

            x, y = transformed[0][0]

            # Round to nearest image pixel
            px = int(round(float(x)))
            py = int(round(float(y)))

            color = CAR_COLORS[marker_id]

            # Draw ID on raw camera feed
            cv2.putText(
                camera_display,
                f"Car {marker_id}",
                (int(raw_x), int(raw_y) - 15),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                color,
                2
            )

            # Check if transformed position
            # is inside reference image
            if not (0 <= px < width and 0 <= py < height):
                print(f"Car {marker_id}: OUTSIDE IMAGE")
                continue

            # Check track mask
            on_track = mask[py, px] == 255

            if on_track:

                # Find nearest centerline point
                distances = np.linalg.norm(
                    centerline - np.array([x, y]),
                    axis=1
                )

                nearest_index = int(
                    np.argmin(distances)
                )

                progress = (
                    cumulative[nearest_index]
                    / lap_length
                ) * 100

                status = "ON TRACK"

                # Mark nearest centerline point
                nearest = tuple(
                    np.round(
                        centerline[nearest_index]
                    ).astype(int)
                )

                cv2.circle(
                    track_display,
                    nearest,
                    4,
                    (0, 0, 255),
                    -1
                )

                cv2.line(
                    track_display,
                    (px, py),
                    nearest,
                    color,
                    1
                )

            else:
                progress = None
                status = "OFF TRACK"

            # Draw car position on reference image
            cv2.circle(
                track_display,
                (px, py),
                7,
                color,
                -1
            )

            label = (
                f"Car {marker_id}: {progress:.1f}%"
                if progress is not None
                else f"Car {marker_id}: OFF TRACK"
            )

            cv2.putText(
                track_display,
                label,
                (px + 12, py - 12),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                2
            )

            print(
                f"Car {marker_id} | "
                f"Position: ({px}, {py}) | "
                f"{status} | "
                f"Progress: "
                f"{progress:.2f}%"
                if progress is not None
                else
                f"Car {marker_id} | "
                f"Position: ({px}, {py}) | "
                f"{status}"
            )

    # Show missing car status
    for car_id in CAR_IDS:
        if car_id not in detected_cars:
            cv2.putText(
                track_display,
                f"Car {car_id}: NOT DETECTED",
                (20, 40 + car_id * 25),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                CAR_COLORS[car_id],
                2
            )

    cv2.imshow(
        "OV9281 Camera",
        camera_display
    )

    cv2.imshow(
        "Live Track Mapping",
        track_display
    )

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()