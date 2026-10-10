"""Replaceable boundary owned by Vedant: Telemetry in, dashboard car states out."""
import importlib
import os
from typing import Protocol
from .models.schemas import Telemetry


class RaceProcessor(Protocol):
    def update(self, telemetry: Telemetry) -> None: ...
    def reset(self) -> None: ...
    def snapshot(self) -> list[dict]: ...


def make_race_processor(cars, path) -> RaceProcessor:
    target = os.getenv('SMASHKART_RACE_PROCESSOR', 'backend.race.race_engine:RaceEngine')
    module, separator, name = target.partition(':')
    if not separator:
        raise ValueError('SMASHKART_RACE_PROCESSOR must be module:Class.')
    processor = getattr(importlib.import_module(module), name)(cars, path)
    if not all(callable(getattr(processor, method, None)) for method in ('update', 'reset', 'snapshot')):
        raise ValueError('Race processor must implement update, reset and snapshot.')
    return processor
