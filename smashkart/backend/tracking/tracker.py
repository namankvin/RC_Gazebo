import cv2
import time
import math
from collections import Counter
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
        self.raw_frame_jpeg = None
        self.diagnostics = {}

    def process(self, frame, timestamp):
        started = time.perf_counter()
        # Keep a usable reference when a camera changes resolution. Forward no
        # coordinates until the operator saves a calibration for the new frame.
        expected = self.mapper.frame_size
        actual = [frame.shape[1], frame.shape[0]]
        if expected and actual != expected:
            ok, raw = cv2.imencode('.jpg', frame)
            self.raw_frame_jpeg = self.frame_jpeg = raw.tobytes() if ok else None
            self.detections = []
            self.diagnostics = dict(frame_size=actual, detected_ids=[], unknown_ids=[],
                duplicate_ids=[], mapped_cars=0, processing_ms=0,
                calibration_error=f'Frame is {actual[0]}×{actual[1]}; calibration expects {expected[0]}×{expected[1]}. Capture a new reference and recalibrate.')
            return Telemetry(timestamp)
        frame = self.mapper.prepare_frame(frame)
        ok, raw = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
        self.raw_frame_jpeg = raw.tobytes() if ok else None
        self.detections = self.detector.detect(frame)
        counts = Counter(d['marker_id'] for d in self.detections)
        positions = []
        for detection in self.detections:
            if detection['marker_id'] not in self.ids or counts[detection['marker_id']] > 1:
                continue
            x, y, heading = self.mapper.map_detection(detection)
            if not all(math.isfinite(v) for v in (x, y, heading)):
                continue
            positions.append(Position(self.ids[detection['marker_id']], x, y, heading))
        annotated = self.detector.annotate(frame, self.detections)
        ok, encoded = cv2.imencode('.jpg', annotated, [cv2.IMWRITE_JPEG_QUALITY, 80])
        self.frame_jpeg = encoded.tobytes() if ok else None
        self.diagnostics = dict(frame_size=[frame.shape[1], frame.shape[0]],
            detected_ids=[d['marker_id'] for d in self.detections],
            unknown_ids=[d['marker_id'] for d in self.detections if d['marker_id'] not in self.ids],
            duplicate_ids=[tag_id for tag_id, count in counts.items() if count > 1],
            mapped_cars=len(positions), processing_ms=round((time.perf_counter() - started) * 1000, 2))
        return Telemetry(timestamp, positions)
