from collections import OrderedDict
import math
import os
from .lap_detector import LapDetector


class RaceEngine:
    CHECKPOINTS = 40
    MAX_SPEED_MPS = 8.0
    MAX_PROGRESS_JUMP = 0.12

    def __init__(self, cars, path, max_speed_mps=None, position_tolerance_m=None, tracking_gap_s=None):
        self.path = path
        self.config = cars
        self.max_speed_mps = float(os.getenv('SMASHKART_MAX_SPEED_MPS', self.MAX_SPEED_MPS) if max_speed_mps is None else max_speed_mps)
        self.position_tolerance_m = float(os.getenv('SMASHKART_POSITION_TOLERANCE_M', .03) if position_tolerance_m is None else position_tolerance_m)
        self.tracking_gap_s = float(os.getenv('SMASHKART_TRACKING_GAP_S', 1) if tracking_gap_s is None else tracking_gap_s)
        if any(not math.isfinite(value) or value <= 0 for value in
               (self.max_speed_mps, self.position_tolerance_m, self.tracking_gap_s)):
            raise ValueError('Tracking speed, position tolerance and tracking gap must be positive finite values.')
        self.reset()

    def max_delta(self, elapsed):
        if elapsed <= 0:
            return 0.0
        return min(self.MAX_PROGRESS_JUMP, self.max_speed_mps * elapsed / self.path.length)

    def reset(self):
        self.race_time = 0.0
        self.states = {c['id']: dict(c, x=0.0, y=0.0, heading=0.0, progress=0.0,
            lap=0, visible=False, status='NOT_VISIBLE', speed_mps=0.0,
            last_lap_ms=None, best_lap_ms=None, current_lap_ms=0.0, total_time=0.0,
            distance=0.0, lap_start=0.0, last_seen=None, detector=None,
            checkpoints=OrderedDict(), last_update=0.0, timing_valid=False, accepted_xy=None, recovering=False) for c in self.config}

    def update(self, telemetry):
        if not math.isfinite(telemetry.timestamp) or telemetry.timestamp < self.race_time:
            return
        self.race_time = telemetry.timestamp
        for car in telemetry.cars:
            if car.id not in self.states or not car.visible or not all(math.isfinite(v) for v in (car.x, car.y, car.heading)):
                continue
            state = self.states[car.id]
            detector = state['detector']
            acquired = detector is not None
            elapsed = telemetry.timestamp - state['last_update'] if acquired else 0.0
            if acquired and elapsed <= 0:
                state.update(visible=True, status='DUPLICATE_TIMESTAMP',
                    last_seen=telemetry.timestamp, speed_mps=0.0)
                continue
            # Detection time is distinct from accepted tracking time. Rejected
            # and off-track frames cannot clear recovery or preserve lap credit.
            if acquired and elapsed > self.tracking_gap_s:
                state['recovering'] = True
            if not self.path.contains(car.x, car.y):
                if acquired:
                    state['recovering'] = True
                state.update(visible=True, status='OFF_TRACK', x=car.x, y=car.y,
                    heading=car.heading, last_seen=telemetry.timestamp, speed_mps=0.0)
                continue
            recovering = state['recovering']
            previous = detector.progress if acquired else None
            max_delta = self.max_delta(elapsed) if acquired else self.MAX_PROGRESS_JUMP
            if acquired:
                dx = (car.x - state['accepted_xy'][0]) * self.path.dimensions[0]
                dy = (car.y - state['accepted_xy'][1]) * self.path.dimensions[1]
                if math.hypot(dx, dy) > self.max_speed_mps * elapsed + self.position_tolerance_m:
                    state.update(visible=True, status='REACQUIRING' if recovering else 'REJECTED_JUMP',
                        last_seen=telemetry.timestamp, speed_mps=0.0)
                    continue
            if recovering:
                _, _, ambiguous = self.path.project(car.x, car.y, match_tolerance_m=self.position_tolerance_m)
                if ambiguous:
                    state.update(visible=True, status='AMBIGUOUS', last_seen=telemetry.timestamp, speed_mps=0.0)
                    continue
            p, off_track, ambiguous = self.path.project(car.x, car.y, previous, max_delta,
                match_tolerance_m=self.position_tolerance_m)
            if previous is None and ambiguous:
                state.update(visible=True, status='AMBIGUOUS', x=car.x, y=car.y,
                    heading=car.heading, last_seen=telemetry.timestamp, speed_mps=0.0)
                continue
            if off_track > 0.55:
                state.update(visible=True, status='REACQUIRING' if recovering else 'REJECTED_JUMP',
                    last_seen=telemetry.timestamp, speed_mps=0.0)
                continue
            if previous is not None:
                jump = (p - previous + 0.5) % 1 - 0.5
                if jump < -1e-9 or jump > max_delta + 1e-9:
                    state.update(visible=True, status='REACQUIRING' if recovering else 'REJECTED_JUMP',
                        last_seen=telemetry.timestamp, speed_mps=0.0)
                    continue
            old_distance = state['distance']
            old_time = state['last_update']
            if detector is None or recovering:
                state['detector'] = detector = LapDetector(p, armed=False if recovering else None)
                state['distance'] = state['lap'] + p
                state['lap_start'] = telemetry.timestamp
                state['timing_valid'] = not recovering and p <= .025
                state['recovering'] = False
                state['checkpoints'].clear()
                state['checkpoints'][math.floor(state['distance'] * self.CHECKPOINTS)] = telemetry.timestamp
                state['speed_mps'] = 0.0
            else:
                previous_progress = detector.progress
                finish_crossed = self.path.crosses_finish(state['accepted_xy'], (car.x, car.y))
                delta, lap = detector.advance(p, finish_crossed, max_delta)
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
                    state['timing_valid'] = finish_crossed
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
            if state['last_seen'] is None or telemetry.timestamp - state['last_seen'] > self.tracking_gap_s:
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
                      ('detector', 'checkpoints', 'distance', 'lap_start', 'last_seen', 'last_update', 'timing_valid', 'accepted_xy', 'recovering')}
            leader_gap, laps, estimated = self.gap(ordered[0], state) if i else (0, 0, False)
            ahead_gap, ahead_laps, ahead_estimated = self.gap(ordered[i - 1], state) if i else (0, 0, False)
            public.update(position=i + 1, total_progress=state['lap'] + state['progress'],
                gap_to_leader_ms=leader_gap, gap_laps=laps,
                gap_estimated=estimated, gap_to_ahead_ms=ahead_gap, gap_to_ahead_laps=ahead_laps,
                ahead_gap_estimated=ahead_estimated)
            result.append(public)
        return result
