import cv2
import numpy as np


class CoordinateMapper:
    def __init__(self, calibration):
        source = np.asarray(calibration['camera_points'], dtype=np.float32)
        target = np.asarray(calibration['track_points'], dtype=np.float32)
        for points, minimum_area in ((source, 1.0), (target, 1e-6)):
            if (points.shape != (4, 2) or not np.isfinite(points).all()
                    or not cv2.isContourConvex(points) or abs(cv2.contourArea(points)) < minimum_area):
                raise ValueError('Calibration needs four finite, distinct, convex points in matching perimeter order.')
        if np.any(target < 0) or np.any(target > 1):
            raise ValueError('Track calibration coordinates must be normalized to 0–1.')
        self.frame_size = calibration.get('frame_size')
        if self.frame_size is not None and (len(self.frame_size) != 2 or any(
                not isinstance(v, int) or isinstance(v, bool) or v <= 0 for v in self.frame_size)):
            raise ValueError('frame_size must contain positive integer width and height.')
        self.camera_matrix = self.distortion = None
        if calibration.get('camera_matrix') is not None:
            self.camera_matrix = np.asarray(calibration['camera_matrix'], dtype=float)
            self.distortion = np.asarray(calibration.get('distortion_coefficients', []), dtype=float)
            if (self.camera_matrix.shape != (3, 3) or not np.isfinite(self.camera_matrix).all()
                    or self.camera_matrix[0, 0] <= 0 or self.camera_matrix[1, 1] <= 0
                    or self.distortion.size not in (4, 5, 8, 12, 14) or not np.isfinite(self.distortion).all()):
                raise ValueError('Invalid camera intrinsics or distortion coefficients.')
        self.matrix = cv2.getPerspectiveTransform(source, target)
        if not np.isfinite(self.matrix).all() or abs(np.linalg.det(self.matrix)) < 1e-12:
            raise ValueError('Calibration is singular.')

    def prepare_frame(self, frame):
        if frame is None or frame.ndim != 3 or frame.shape[2] != 3:
            raise ValueError('Expected a BGR image frame.')
        height, width = frame.shape[:2]
        if self.frame_size and [width, height] != self.frame_size:
            raise ValueError(f'Frame is {width}×{height}; calibration expects {self.frame_size[0]}×{self.frame_size[1]}. Recalibrate at this resolution.')
        if self.camera_matrix is not None:
            return cv2.undistort(frame, self.camera_matrix, self.distortion)
        return frame

    def map_points(self, points):
        return cv2.perspectiveTransform(np.asarray(points, dtype=np.float32).reshape(1, -1, 2), self.matrix)[0]

    def map_detection(self, detection):
        # Transform the edge as well as the centre so heading survives perspective rotation.
        points = self.map_points([[detection['pixel_x'], detection['pixel_y']], *detection['corners'][:2]])
        edge = points[2] - points[1]
        return float(points[0, 0]), float(points[0, 1]), float(np.degrees(np.arctan2(edge[1], edge[0])))
