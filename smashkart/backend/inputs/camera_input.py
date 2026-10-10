import cv2
from .base_input import TelemetryInput
from ..models.schemas import Telemetry
from ..tracking.tracker import ImageTracker


class CameraInput(TelemetryInput):
    def __init__(self, device, cars, calibration):
        self.capture = cv2.VideoCapture(device)
        if not self.capture.isOpened():
            self.capture.release()
            raise ValueError(f'Camera {device} unavailable. Check device and macOS camera permission.')
        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        self.tracker = ImageTracker(cars, calibration)

    def read(self, race_time, dt):
        ok, frame = self.capture.read()
        self.connected = bool(ok)
        self.error = None if ok else 'Camera did not return a frame.'
        if not ok:
            return Telemetry(race_time)
        result = self.tracker.process(frame, race_time)
        self.frame_jpeg, self.detections = self.tracker.frame_jpeg, self.tracker.detections
        return result

    def close(self):
        self.capture.release()
