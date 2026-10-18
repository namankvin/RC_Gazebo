import cv2
import numpy as np
from pathlib import Path

TRACK_DIR = Path(__file__).resolve().parent

CAMERA_INDEX = 1  # Change to your working camera index

# Load original reference image to get its dimensions
reference = cv2.imread(
    str(TRACK_DIR / "track_reference.png")
)

if reference is None:
    raise FileNotFoundError("track_reference.png not found")

height, width = reference.shape[:2]

# ArUco dictionary
dictionary = cv2.aruco.getPredefinedDictionary(
    cv2.aruco.DICT_4X4_50
)

parameters = cv2.aruco.DetectorParameters()
detector = cv2.aruco.ArucoDetector(
    dictionary, parameters
)

cap = cv2.VideoCapture(
    CAMERA_INDEX, cv2.CAP_DSHOW
)

if not cap.isOpened():
    raise RuntimeError("Cannot open camera")

print("Press S to save new perspective matrix")
print("Press Q to quit")

while True:
    ret, frame = cap.read()

    if not ret:
        print("Failed to read camera frame")
        break

    corners, ids, _ = detector.detectMarkers(frame)
    display = frame.copy()

    if ids is not None:
        cv2.aruco.drawDetectedMarkers(
            display, corners, ids
        )

        detected = {}

        for marker_corners, marker_id in zip(
            corners, ids.flatten()
        ):
            marker_id = int(marker_id)

            if marker_id not in [0, 1, 2, 3]:
                continue

            center = np.mean(
                marker_corners[0], axis=0
            )

            detected[marker_id] = center

        if all(i in detected for i in [0, 1, 2, 3]):

            src_points = np.float32([
                detected[0],
                detected[1],
                detected[2],
                detected[3]
            ])

            dst_points = np.float32([
                [0, 0],
                [width - 1, 0],
                [width - 1, height - 1],
                [0, height - 1]
            ])

            matrix = cv2.getPerspectiveTransform(
                src_points, dst_points
            )

            corrected = cv2.warpPerspective(
                frame, matrix, (width, height)
            )

            cv2.imshow(
                "Recalibrated Track Preview",
                corrected
            )

            cv2.putText(
                display,
                "All 4 markers detected - Press S",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2
            )

            key = cv2.waitKey(1) & 0xFF

            if key == ord("s"):
                np.save(
                    TRACK_DIR / "perspective_matrix.npy",
                    matrix
                )

                print("New perspective matrix saved!")
                print("Existing track mask preserved.")
                print("Existing centerline preserved.")

        else:
            cv2.putText(
                display,
                "Waiting for all 4 markers...",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 255),
                2
            )

    cv2.imshow("OV9281 Recalibration", display)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()