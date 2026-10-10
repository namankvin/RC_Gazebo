import threading
import time
import cv2
import numpy as np
from .base_input import TelemetryInput
from ..models.schemas import Telemetry
from ..tracking.tracker import ImageTracker


class GazeboInput(TelemetryInput):
    def __init__(self, cars, calibration, topic='/overhead_camera/image'):
        self.topic = topic
        self.tracker = ImageTracker(cars, calibration)
        self.connected = False
        self.error = 'Waiting for Gazebo overhead camera. Start ../scripts/run_server.sh.'
        self.node = None
        self._lock = threading.Lock()
        self._frame = None
        self._received_at = 0.0
        self._sequence = 0
        self._processed = -1
        try:
            from gz.transport13 import Node, SubscribeOptions
            from gz.msgs10.image_pb2 import Image
            self.node = Node()
            options = SubscribeOptions()
            options.msgs_per_sec = 20
            if not self.node.subscribe(Image, topic, self._receive, options):
                self.error = f'Could not subscribe to {topic}.'
        except (ImportError, RuntimeError) as exc:
            self.error = f'Gazebo transport unavailable: {exc}. Use matching Gazebo/Python bindings; simulation remains available.'

    def _receive(self, msg):
        try:
            from gz.msgs10.image_pb2 import RGB_INT8, BGR_INT8, RGBA_INT8, BGRA_INT8
            channels = 4 if msg.pixel_format_type in (RGBA_INT8, BGRA_INT8) else 3
            if msg.pixel_format_type not in (RGB_INT8, BGR_INT8, RGBA_INT8, BGRA_INT8):
                raise ValueError(f'Unsupported Gazebo pixel format {msg.pixel_format_type}')
            row = np.frombuffer(msg.data, dtype=np.uint8).reshape(msg.height, msg.step)
            frame = row[:, :msg.width * channels].reshape(msg.height, msg.width, channels).copy()
            conversion = {RGB_INT8: cv2.COLOR_RGB2BGR, RGBA_INT8: cv2.COLOR_RGBA2BGR, BGRA_INT8: cv2.COLOR_BGRA2BGR}
            if msg.pixel_format_type in conversion:
                frame = cv2.cvtColor(frame, conversion[msg.pixel_format_type])
            with self._lock:
                self._frame, self._received_at = frame, time.monotonic()
                self._sequence += 1
        except Exception as exc:
            self.error = f'Invalid Gazebo image: {exc}'

    def read(self, race_time, dt):
        with self._lock:
            frame, received, sequence = self._frame, self._received_at, self._sequence
        self.connected = frame is not None and time.monotonic() - received < 2
        if not self.connected:
            self.error = 'No recent Gazebo frames. Start the Gazebo server in the same GZ_PARTITION.'
            self.frame_jpeg = None
            return Telemetry(race_time)
        self.error = None
        if sequence == self._processed:
            self.error = self.tracker.diagnostics.get('calibration_error')
            return Telemetry(race_time)
        self._processed = sequence
        result = self.tracker.process(frame, race_time)
        self.error = self.tracker.diagnostics.get('calibration_error')
        self.frame_jpeg, self.detections = self.tracker.frame_jpeg, self.tracker.detections
        return result

    def close(self):
        if self.node is not None:
            self.node.unsubscribe(self.topic)
        self.node = None
