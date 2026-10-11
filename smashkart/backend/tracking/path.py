import math
import numpy as np
from pathlib import Path
import json
from .track_assets import TrackAssets, finish_gate, crosses_gate


class TrackPath:
    def __init__(self, config):
        self.assets = None
        self.asset_manifest = None
        if config.get('assets_dir'):
            directory = Path(__file__).resolve().parents[1] / 'config' / config['assets_dir']
            self.assets = TrackAssets(directory, config['dimensions_m'])
            self.asset_manifest = json.loads((directory / 'manifest.json').read_text())
            if (self.asset_manifest['dimensions_m'] != config['dimensions_m'] or
                    self.asset_manifest['image_size'] != [self.assets.width, self.assets.height]):
                raise ValueError('Track dimensions or mask resolution changed. Rebuild the fixed track assets.')
            config = dict(config, centreline=[[p['x'], p['y']] for p in self.asset_manifest['centreline']])
        self.points = np.asarray(config['centreline'], dtype=float)
        self.dimensions = np.asarray(config['dimensions_m'], dtype=float)
        if (self.points.ndim != 2 or self.points.shape[1] != 2 or len(self.points) < 3
                or not np.isfinite(self.points).all() or np.any(self.points < 0) or np.any(self.points > 1)
                or self.dimensions.shape != (2,) or not np.isfinite(self.dimensions).all()
                or np.any(self.dimensions <= 0)):
            raise ValueError('Use at least three finite normalized route points and two positive track dimensions.')
        self.starts = self.points
        self.vectors = np.roll(self.points, -1, axis=0) - self.points
        self.metric_vectors = self.vectors * self.dimensions
        self.lengths = np.linalg.norm(self.metric_vectors, axis=1)
        if np.any(self.lengths < 1e-8):
            raise ValueError('Remove duplicate route points, including a repeated closing point.')
        self.length = float(self.lengths.sum())
        self.cumulative = np.concatenate(([0.0], np.cumsum(self.lengths))) / self.length
        self.finish_line = self.asset_manifest['finish_line'] if self.asset_manifest else finish_gate(self.points, self.dimensions)

    def contains(self, x, y):
        return self.assets.contains(x, y) if self.assets else self.project(x, y)[1] <= .55

    def crosses_finish(self, previous, current):
        return crosses_gate(previous, current, self.finish_line, self.dimensions)

    def point_at(self, progress):
        p = progress % 1
        i = min(int(np.searchsorted(self.cumulative, p, side='right') - 1), len(self.points) - 1)
        f = (p - self.cumulative[i]) / (self.cumulative[i + 1] - self.cumulative[i])
        point = self.starts[i] + f * self.vectors[i]
        heading = math.degrees(math.atan2(self.vectors[i, 1], self.vectors[i, 0]))
        return float(point[0]), float(point[1]), heading

    def project(self, x, y, previous=None, max_delta=0.12, match_tolerance_m=0.03):
        offset = (np.array([x, y]) - self.starts) * self.dimensions
        f = np.clip(np.sum(offset * self.metric_vectors, axis=1) / self.lengths ** 2, 0, 1)
        projected = self.starts + f[:, None] * self.vectors
        distances = np.linalg.norm((projected - [x, y]) * self.dimensions, axis=1)
        progress = self.cumulative[:-1] + f * (self.cumulative[1:] - self.cumulative[:-1])
        if previous is not None:
            delta = (progress - previous + 0.5) % 1 - 0.5
            # Continuity disambiguates the two branches at the elevated crossover.
            # Continuity may select an equally plausible crossover branch, but
            # must never turn an impossible observation into a worse valid match.
            valid = ((delta >= -1e-9) & (delta <= max_delta + 1e-9)
                     & (distances <= distances.min() + match_tolerance_m))
            distances = np.where(valid, distances, np.inf)
            i = int(np.argmin(distances))
            return float(progress[i] % 1), float(distances[i]), False
        i = int(np.argmin(distances))
        return float(progress[i] % 1), float(distances[i]), self._ambiguous_branches(progress, distances, i, margin_m=match_tolerance_m)

    def _ambiguous_branches(self, progress, distances, nearest, spread=0.15, margin_m=0.35):
        """True when another, far-apart route branch is almost as close as the nearest."""
        min_d = float(distances[nearest])
        if min_d > 0.55:
            return False
        close = distances <= min(0.55, min_d + margin_m)
        if not np.any(close):
            return False
        nearest_progress = progress[nearest]
        wrapped = (progress[close] - nearest_progress + 0.5) % 1 - 0.5
        return bool(np.any(np.abs(wrapped) > spread))
