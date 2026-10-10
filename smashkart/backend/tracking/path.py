import math
import numpy as np


class TrackPath:
    def __init__(self, config):
        self.points = np.asarray(config['centreline'], dtype=float)
        self.dimensions = np.asarray(config['dimensions_m'], dtype=float)
        self.starts = self.points
        self.vectors = np.roll(self.points, -1, axis=0) - self.points
        self.metric_vectors = self.vectors * self.dimensions
        self.lengths = np.linalg.norm(self.metric_vectors, axis=1)
        self.length = float(self.lengths.sum())
        self.cumulative = np.concatenate(([0.0], np.cumsum(self.lengths))) / self.length

    def point_at(self, progress):
        p = progress % 1
        i = min(int(np.searchsorted(self.cumulative, p, side='right') - 1), len(self.points) - 1)
        f = (p - self.cumulative[i]) / (self.cumulative[i + 1] - self.cumulative[i])
        point = self.starts[i] + f * self.vectors[i]
        heading = math.degrees(math.atan2(self.vectors[i, 1], self.vectors[i, 0]))
        return float(point[0]), float(point[1]), heading

    def project(self, x, y, previous=None, max_delta=0.12):
        offset = (np.array([x, y]) - self.starts) * self.dimensions
        f = np.clip(np.sum(offset * self.metric_vectors, axis=1) / self.lengths ** 2, 0, 1)
        projected = self.starts + f[:, None] * self.vectors
        distances = np.linalg.norm((projected - [x, y]) * self.dimensions, axis=1)
        progress = self.cumulative[:-1] + f * (self.cumulative[1:] - self.cumulative[:-1])
        if previous is not None:
            delta = (progress - previous + 0.5) % 1 - 0.5
            # Continuity disambiguates the two branches at the elevated crossover.
            valid = (delta >= -0.025) & (delta <= max_delta)
            distances = np.where(valid, distances + np.abs(delta) * 0.02, np.inf)
        i = int(np.argmin(distances))
        return float(progress[i] % 1), float(distances[i])
