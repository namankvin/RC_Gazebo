import cv2
from .base_input import TelemetryInput
from ..models.schemas import Telemetry
from ..tracking.tracker import ImageTracker


class VideoInput(TelemetryInput):
    def __init__(self, filename, cars, calibration):
        self.capture = cv2.VideoCapture(filename)
        if not self.capture.isOpened():
            self.capture.release()
            raise ValueError(f'Cannot open video: {filename}')
        self.tracker = ImageTracker(cars, calibration)
        self.finished = False
        self.connected = True

    def read(self, race_time, dt):
        if self.finished:
            return Telemetry(race_time)
        # Seek against the race clock; video playback speed follows pause and resume.
        self.capture.set(cv2.CAP_PROP_POS_MSEC, race_time * 1000)
        ok, frame = self.capture.read()
        if not ok:
            self.finished = True
            self.connected = False
            self.error = 'Video ended. Reset to replay.'
            return Telemetry(race_time)
        result = self.tracker.process(frame, race_time)
        self.connected, self.error = True, self.tracker.diagnostics.get('calibration_error')
        self.frame_jpeg, self.detections = self.tracker.frame_jpeg, self.tracker.detections
        return result

    def close(self):
        self.capture.release()
