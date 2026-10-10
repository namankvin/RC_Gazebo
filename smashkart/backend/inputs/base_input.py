from abc import ABC, abstractmethod
from ..models.schemas import Telemetry


class TelemetryInput(ABC):
    error: str | None = None
    connected = True
    frame_jpeg: bytes | None = None
    detections: list = []

    @abstractmethod
    def read(self, race_time: float, dt: float) -> Telemetry: ...

    def close(self):
        pass
