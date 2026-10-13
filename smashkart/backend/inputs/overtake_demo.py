"""Deterministic motion for observing passes through the native camera pipeline."""
import math
from .base_input import TelemetryInput
from ..models.schemas import Position, Telemetry


class OvertakeDemoInput(TelemetryInput):
    def __init__(self, cars, path):
        self.cars, self.path = cars, path

    def read(self, race_time, dt):
        positions = []
        for i, car in enumerate(self.cars):
            # All cars share the same average pace, but alternate gaining/losing.
            # Absolute race time makes pause/reset and replay deterministic.
            phase = (i + 1) * math.pi / 2
            progress = .08 + i * .035 + race_time / 28 + .075 * (
                math.sin(2 * math.pi * race_time / 24 + phase) - math.sin(phase))
            x, y, _ = self.path.point_at(progress)
            before = self.path.point_at(progress - .0002)
            after = self.path.point_at(progress + .0002)
            dx = (after[0]-before[0]) * self.path.dimensions[0]
            dy = (after[1]-before[1]) * self.path.dimensions[1]
            length = math.hypot(dx, dy)
            lane = -.14 if i % 2 == 0 else .14
            x -= lane * dy / length / self.path.dimensions[0]
            y += lane * dx / length / self.path.dimensions[1]
            positions.append(Position(car['id'], x, y, math.degrees(math.atan2(dy, dx))))
        return Telemetry(race_time, positions)
