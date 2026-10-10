"""Validated, atomic camera calibration storage. No race logic lives here."""
from copy import deepcopy
import json
import os
from pathlib import Path
import tempfile
from .coordinate_mapper import CoordinateMapper


class CalibrationStore:
    def __init__(self, path, fallback):
        self.path = Path(path)
        self.saved = self.path.exists()
        self.value = json.loads(self.path.read_text()) if self.saved else deepcopy(fallback)
        CoordinateMapper(self.value)

    def save(self, value):
        CoordinateMapper(value)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', dir=self.path.parent, delete=False) as stream:
                temporary = stream.name
                json.dump(value, stream, indent=2, allow_nan=False)
                stream.write('\n')
            os.replace(temporary, self.path)
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)
        self.value, self.saved = deepcopy(value), True
