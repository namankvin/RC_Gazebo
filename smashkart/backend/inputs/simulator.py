import math
from .base_input import TelemetryInput
from ..models.schemas import Position, Telemetry


class SimulatorInput(TelemetryInput):
    def __init__(self, cars, path):
        self.cars, self.path = cars, path
        self.progress = {c['id']: i * 0.007 for i, c in enumerate(cars)}

    def read(self, race_time, dt):
        positions = []
        for i, car in enumerate(self.cars):
            # Repeatable pace waves create genuine gains, losses and overtakes.
            lap_seconds = [24.0, 24.3, 25.2, 25.8][i % 4]
            pace = 1 + 0.16 * math.sin(race_time / 7 + i * 1.7)
            self.progress[car['id']] += dt * pace / lap_seconds
            x, y, heading = self.path.point_at(self.progress[car['id']])
            positions.append(Position(car['id'], x, y, heading))
        return Telemetry(race_time, positions)
