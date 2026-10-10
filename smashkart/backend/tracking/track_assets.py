"""Fixed map assets in the same normalized coordinate system as calibration."""
from pathlib import Path
import cv2
import numpy as np


class TrackAssets:
    def __init__(self, directory, dimensions):
        self.directory = Path(directory)
        self.mask = cv2.imread(str(self.directory / 'mask.png'), cv2.IMREAD_GRAYSCALE)
        if self.mask is None or not set(np.unique(self.mask)).issubset({0, 255}):
            raise ValueError('Track mask must be a readable binary black/white PNG.')
        self.height, self.width = self.mask.shape

    def contains(self, x, y):
        if not np.isfinite([x, y]).all() or not (0 <= x <= 1 and 0 <= y <= 1):
            return False
        return bool(self.mask[round(y * (self.height - 1)), round(x * (self.width - 1))] == 255)


def finish_gate(points, dimensions, width_m=.5):
    points, dimensions = np.asarray(points), np.asarray(dimensions)
    incoming = (points[0] - points[-1]) * dimensions
    outgoing = (points[1] - points[0]) * dimensions
    tangent = incoming / np.linalg.norm(incoming) + outgoing / np.linalg.norm(outgoing)
    if np.linalg.norm(tangent) < 1e-8:
        raise ValueError('The finish must have a well-defined forward tangent, not a reversing cusp.')
    tangent /= np.linalg.norm(tangent)
    normal = np.array([-tangent[1], tangent[0]])
    offset = normal * width_m / 2 / dimensions
    return dict(a=(points[0] - offset).tolist(), b=(points[0] + offset).tolist(),
                forward=tangent.tolist())


def crosses_gate(previous, current, gate, dimensions):
    """Finite segment crossing, negative to positive in the racing direction."""
    scale = np.asarray(dimensions)
    a, b = np.asarray(gate['a']) * scale, np.asarray(gate['b']) * scale
    previous, current = np.asarray(previous) * scale, np.asarray(current) * scale
    centre = (a + b) / 2
    forward = np.asarray(gate['forward'])
    before, after = np.dot(previous - centre, forward), np.dot(current - centre, forward)
    if not (before < -1e-9 and after >= -1e-9 and after > before):
        return False
    intersection = previous + (current - previous) * (-before / (after - before))
    edge = b - a
    fraction = np.dot(intersection - a, edge) / np.dot(edge, edge)
    return bool(0 <= fraction <= 1)
