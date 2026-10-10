from collections import OrderedDict
import math
from .lap_detector import LapDetector


class RaceEngine:
    CHECKPOINTS = 40

    def __init__(self, cars, path):
        self.path = path
        self.config = cars
        self.reset()

    def reset(self):
        self.race_time = 0.0
        self.states = {c['id']: dict(c, x=0.0, y=0.0, heading=0.0, progress=0.0,
            lap=0, visible=False, status='NOT_VISIBLE', speed_mps=0.0,
            last_lap_ms=None, best_lap_ms=None, current_lap_ms=0.0, total_time=0.0,
            distance=0.0, lap_start=0.0, last_seen=None, detector=None,
            checkpoints=OrderedDict(), last_update=0.0, timing_valid=False, accepted_xy=None) for c in self.config}

    def update(self, telemetry):
        if telemetry.timestamp < self.race_time:
            return
        self.race_time = telemetry.timestamp
        for car in telemetry.cars:
            if car.id not in self.states or not car.visible or not all(math.isfinite(v) for v in (car.x, car.y)):
                continue
            state = self.states[car.id]
            if not self.path.contains(car.x, car.y):
                state.update(visible=True, status='OFF_TRACK', x=car.x, y=car.y,
                    heading=car.heading, last_seen=telemetry.timestamp, speed_mps=0.0)
                continue
            detector = state['detector']
            elapsed = telemetry.timestamp - state['last_update']
            reacquiring = state['last_seen'] is not None and telemetry.timestamp - state['last_seen'] > 1.0
            # Never bridge a long loss of visibility into invented laps.
            max_delta = min(0.12, max(0.02, elapsed * 8 / self.path.length))
            p, off_track = self.path.project(car.x, car.y,
                detector.progress if detector and not reacquiring else None, max_delta)
            if off_track > 0.55:
                state.update(visible=True, status='REJECTED_JUMP', last_seen=telemetry.timestamp, speed_mps=0.0)
                continue
            old_distance = state['distance']
            old_time = state['last_update']
            if detector is None or reacquiring:
                state['detector'] = detector = LapDetector(p)
                # Re-anchor after signal loss without inventing unobserved finish crossings.
                state['distance'] = math.floor(old_distance) + p if reacquiring else p
                state['lap_start'] = telemetry.timestamp
                state['timing_valid'] = not reacquiring and p <= 0.025
                state['checkpoints'].clear()
                state['checkpoints'][math.floor(state['distance'] * self.CHECKPOINTS)] = telemetry.timestamp
            else:
                previous_progress = detector.progress
                delta, lap = detector.advance(p, self.path.crosses_finish(
                    state['accepted_xy'], (car.x, car.y)))
                new_distance = old_distance + delta
                # Interpolate each checkpoint crossing between consecutive observations.
                for checkpoint in range(math.floor(old_distance * self.CHECKPOINTS + 1e-8) + 1,
                                        math.floor(new_distance * self.CHECKPOINTS + 1e-8) + 1):
                    fraction = (checkpoint / self.CHECKPOINTS - old_distance) / delta
                    crossing_time = old_time + fraction * (telemetry.timestamp - old_time)
                    state['checkpoints'][checkpoint] = crossing_time
                crossed_finish = previous_progress > 0.8 and p < 0.2 and delta > 0
                if crossed_finish:
                    fraction = (1 - previous_progress) / delta
                    crossing_time = old_time + fraction * (telemetry.timestamp - old_time)
                    if lap and state['timing_valid']:
                        lap_ms = (crossing_time - state['lap_start']) * 1000
                        state['last_lap_ms'] = lap_ms
                        state['best_lap_ms'] = min(state['best_lap_ms'] or lap_ms, lap_ms)
                    state['lap_start'] = crossing_time
                    state['timing_valid'] = True
                    if lap:
                        state['lap'] += 1
                state['distance'] = state['lap'] + detector.progress
                if crossed_finish and not lap:
                    state['checkpoints'].clear()
                if elapsed > 0:
                    state['speed_mps'] = delta * self.path.length / elapsed
                while len(state['checkpoints']) > 400:
                    state['checkpoints'].popitem(last=False)
            state.update(x=car.x, y=car.y, heading=car.heading, progress=detector.progress,
                accepted_xy=(car.x, car.y),
                visible=True, status='RACING', last_seen=telemetry.timestamp,
                last_update=telemetry.timestamp, total_time=telemetry.timestamp)
        for state in self.states.values():
            if state['last_seen'] is None or telemetry.timestamp - state['last_seen'] > 1.0:
                state.update(visible=False, status='NOT_VISIBLE', speed_mps=0.0)
            state['current_lap_ms'] = (telemetry.timestamp - state['lap_start']) * 1000

    def gap(self, front, back):
        distance_gap = max(0.0, front['distance'] - back['distance'])
        laps = max(0, math.floor(distance_gap + 1e-8))
        common = front['checkpoints'].keys() & back['checkpoints'].keys()
        if common:
            checkpoint = max(common)
            gap = max(0, back['checkpoints'][checkpoint] - front['checkpoints'][checkpoint]) * 1000
            return gap, laps, False
        reference = max(front['speed_mps'], self.path.length / 25)
        return distance_gap * self.path.length / reference * 1000, laps, True

    def snapshot(self):
        ordered = sorted(self.states.values(), key=lambda s: (-(s['lap'] + s['progress']), s['id']))
        result = []
        for i, state in enumerate(ordered):
            public = {k: v for k, v in state.items() if k not in
                      ('detector', 'checkpoints', 'distance', 'lap_start', 'last_seen', 'last_update', 'timing_valid', 'accepted_xy')}
            leader_gap, laps, estimated = self.gap(ordered[0], state) if i else (0, 0, False)
            ahead_gap, ahead_laps, ahead_estimated = self.gap(ordered[i - 1], state) if i else (0, 0, False)
            public.update(position=i + 1, total_progress=state['lap'] + state['progress'],
                gap_to_leader_ms=leader_gap, gap_laps=laps,
                gap_estimated=estimated, gap_to_ahead_ms=ahead_gap, gap_to_ahead_laps=ahead_laps,
                ahead_gap_estimated=ahead_estimated)
            result.append(public)
        return result
