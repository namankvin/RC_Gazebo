from dataclasses import dataclass, field


@dataclass
class Position:
    id: int
    x: float
    y: float
    heading: float = 0.0
    visible: bool = True


@dataclass
class Telemetry:
    # All inputs use seconds on the race clock, excluding paused time.
    timestamp: float
    cars: list[Position] = field(default_factory=list)

