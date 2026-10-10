import cv2
from .aruco_detector import ArucoDetector
from .coordinate_mapper import CoordinateMapper
from ..models.schemas import Position, Telemetry


class ImageTracker:
    def __init__(self, cars, calibration):
        self.detector = ArucoDetector()
        self.mapper = CoordinateMapper(calibration)
        self.ids = {c['aruco_id']: c['id'] for c in cars}
        self.detections = []
        self.frame_jpeg = None

    def process(self, frame, timestamp):
        self.detections = self.detector.detect(frame)
        positions = []
        for detection in self.detections:
            if detection['marker_id'] not in self.ids:
                continue
            x, y, heading = self.mapper.map_detection(detection)
            positions.append(Position(self.ids[detection['marker_id']], x, y, heading))
        annotated = self.detector.annotate(frame, self.detections)
        ok, encoded = cv2.imencode('.jpg', annotated, [cv2.IMWRITE_JPEG_QUALITY, 80])
        self.frame_jpeg = encoded.tobytes() if ok else None
        return Telemetry(timestamp, positions)
