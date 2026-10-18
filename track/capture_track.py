
import cv2
import numpy as np
import os

# Change this to the working OV9281 camera index
CAMERA_INDEX = 1

# Output image size
OUTPUT_SIZE = 1000

# ArUco dictionary
dictionary = cv2.aruco.getPredefinedDictionary(
    cv2.aruco.DICT_4X4_50
)

detector_params = cv2.aruco.DetectorParameters()
detector = cv2.aruco.ArucoDetector(
    dictionary, detector_params
)

# Create output folder
os.makedirs("track", exist_ok=True)

cap = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)

if not cap.isOpened():
    raise RuntimeError("Camera could not be opened")

print("Press S to save corrected track image")
print("Press Q to quit")

while True:
    ret, frame = cap.read()

    if not ret:
        print("Failed to capture frame")
        break

    corners, ids, rejected = detector.detectMarkers(frame)

    display = frame.copy()

    if ids is not None:
        cv2.aruco.drawDetectedMarkers(
            display, corners, ids
        )

        detected = {}

        for marker_corners, marker_id in zip(
            corners, ids.flatten()
        ):
            points = marker_corners[0]

            center = np.mean(points, axis=0)

            detected[int(marker_id)] = center

            x, y = center.astype(int)

            cv2.circle(
                display, (x, y), 5,
                (0, 255, 0), -1
            )

            cv2.putText(
                display,
                f"ID {marker_id}: ({x},{y})",
                (x + 10, y - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 255, 0),
                2
            )

        required_ids = [0, 1, 2, 3]

        if all(i in detected for i in required_ids):

            # Marker center positions
            src_points = np.float32([
                detected[0],  # Top-left
                detected[1],  # Top-right
                detected[2],  # Bottom-right
                detected[3]   # Bottom-left
            ])

            dst_points = np.float32([
                [0, 0],
                [OUTPUT_SIZE - 1, 0],
                [OUTPUT_SIZE - 1, OUTPUT_SIZE - 1],
                [0, OUTPUT_SIZE - 1]
            ])

            matrix = cv2.getPerspectiveTransform(
                src_points, dst_points
            )

            corrected = cv2.warpPerspective(
                frame,
                matrix,
                (OUTPUT_SIZE, OUTPUT_SIZE)
            )

            cv2.imshow(
                "Corrected Track",
                corrected
            )

            if cv2.waitKey(1) & 0xFF == ord('s'):

                cv2.imwrite(
                    "track/track_reference.png",
                    corrected
                )

                np.save(
                    "track/perspective_matrix.npy",
                    matrix
                )

                print("Track reference saved!")
                print("Perspective matrix saved!")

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

    cv2.imshow("OV9281 Live Feed", display)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
