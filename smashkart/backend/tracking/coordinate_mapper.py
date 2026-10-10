import cv2
import numpy as np


class CoordinateMapper:
    def __init__(self, calibration):
        source = np.asarray(calibration['camera_points'], dtype=np.float32)
        target = np.asarray(calibration['track_points'], dtype=np.float32)
        if source.shape != (4, 2) or target.shape != (4, 2) or abs(cv2.contourArea(source)) < 1:
            raise ValueError('Calibration needs four non-collinear camera and track points in matching perimeter order.')
        self.matrix = cv2.getPerspectiveTransform(source, target)
        if not np.isfinite(self.matrix).all() or abs(np.linalg.det(self.matrix)) < 1e-12:
            raise ValueError('Calibration is singular.')

    def map_points(self, points):
        return cv2.perspectiveTransform(np.asarray(points, dtype=np.float32).reshape(1, -1, 2), self.matrix)[0]

    def map_detection(self, detection):
        # Transform the edge as well as the centre so heading survives perspective rotation.
        points = self.map_points([[detection['pixel_x'], detection['pixel_y']], *detection['corners'][:2]])
        edge = points[2] - points[1]
        return float(points[0, 0]), float(points[0, 1]), float(np.degrees(np.arctan2(edge[1], edge[0])))
