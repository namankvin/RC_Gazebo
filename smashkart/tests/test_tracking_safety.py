import math
import numpy as np
import pytest
from backend.main import PATH, CARS
from backend.models.schemas import Position, Telemetry
from backend.race.race_engine import RaceEngine
from backend.race.lap_detector import LapDetector


def observe(t, progress):
    return Telemetry(t, [Position(1, *PATH.point_at(progress)[:2])])


# Keep the fixture at a physical 6 m/s when the circuit length changes.
FRAME_STEP = max(.05, PATH.length*.01/6)


@pytest.mark.parametrize('interruption', ['rejected', 'off_track', 'duplicate'])
def test_recovery_cannot_earn_unseen_finish_or_time(interruption):
    engine = RaceEngine(CARS[:1], PATH)
    for i in range(99):
        engine.update(observe(i * FRAME_STEP, i * .01))
    assert engine.snapshot()[0]['progress'] == pytest.approx(.98)
    last = 98*FRAME_STEP
    recovery_time = last+3.05
    engine.update(Telemetry(last+2, []))
    if interruption == 'rejected':
        engine.update(observe(last+3, .5))
    elif interruption == 'off_track':
        engine.update(Telemetry(last+3, [Position(1, 0, 0)]))
    else:
        engine.update(observe(last, .99))  # Out-of-order packet cannot help recovery.
    engine.update(observe(recovery_time, .01))
    row = engine.snapshot()[0]
    assert row['lap'] == 0
    assert row['progress'] == pytest.approx(.01)
    assert row['last_lap_ms'] is None and row['best_lap_ms'] is None
    # The partial recovered circuit only arms timing; the next full circuit counts.
    for i in range(1, 101):
        engine.update(observe(recovery_time+i*FRAME_STEP, .01+i*.01))
    row = engine.snapshot()[0]
    assert row['lap'] == 0 and row['last_lap_ms'] is None
    for i in range(101, 201):
        engine.update(observe(recovery_time+i*FRAME_STEP, .01+i*.01))
    row = engine.snapshot()[0]
    assert row['lap'] == 1
    assert row['last_lap_ms'] == pytest.approx(FRAME_STEP*100000, abs=1)


def test_off_track_return_near_finish_invalidates_previous_checkpoints():
    engine = RaceEngine(CARS[:1], PATH)
    for i in range(99): engine.update(observe(i*FRAME_STEP, i*.01))
    engine.update(Telemetry(98*FRAME_STEP+.05, [Position(1, 0, 0)]))
    engine.update(observe(98*FRAME_STEP+.25, .01))
    row = engine.snapshot()[0]
    assert row['lap'] == 0 and row['best_lap_ms'] is None


def test_initial_partial_circuit_does_not_earn_lap():
    detector = LapDetector(.18)
    for i in range(1, 83):
        assert not detector.advance((.18+i*.01)%1)[1]
    laps = 0
    for i in range(83, 183): laps += detector.advance((.18+i*.01)%1)[1]
    assert laps == 1


def test_bad_match_cannot_disguise_impossible_observation():
    engine = RaceEngine(CARS[:1], PATH)
    engine.update(observe(0, .1))
    before = engine.snapshot()[0]
    engine.update(observe(.001, .11))
    after = engine.snapshot()[0]
    assert after['status'] == 'REJECTED_JUMP'
    assert (after['x'], after['y'], after['progress']) == (before['x'], before['y'], before['progress'])


def test_geometry_only_projection_cannot_pick_distant_segment_to_fit_limit():
    x, y, _ = PATH.point_at(.11)
    _, residual, _ = PATH.project(x, y, previous=.1, max_delta=.00024)
    assert math.isinf(residual)


@pytest.mark.parametrize('timestamp', [float('nan'), float('inf'), -1])
def test_invalid_packet_time_cannot_corrupt_state(timestamp):
    engine = RaceEngine(CARS[:1], PATH)
    engine.update(observe(0, .1))
    engine.update(observe(timestamp, .2))
    assert engine.race_time == 0
    assert engine.snapshot()[0]['progress'] == pytest.approx(.1)


def test_nonfinite_heading_is_not_forwarded_to_browser():
    engine = RaceEngine(CARS[:1], PATH)
    engine.update(Telemetry(0, [Position(1, *PATH.point_at(.1)[:2], heading=float('nan'))]))
    assert not engine.snapshot()[0]['visible']


@pytest.mark.parametrize('kwargs', [{'max_speed_mps':0}, {'position_tolerance_m':float('nan')}, {'tracking_gap_s':-1}])
def test_invalid_tracking_configuration_is_rejected(kwargs):
    with pytest.raises(ValueError): RaceEngine(CARS, PATH, **kwargs)


def test_crossover_recovery_is_withheld_until_branch_is_clear():
    engine = RaceEngine(CARS[:1], PATH)
    # Locate the genuine crossover by two non-adjacent branches with a tiny gap.
    best = None
    for i, point in enumerate(PATH.points):
        offsets = np.abs((PATH.cumulative[:-1]-PATH.cumulative[i]+.5)%1-.5)
        distances = np.linalg.norm((PATH.points-point)*PATH.dimensions,axis=1)
        distances[offsets<.15] = np.inf
        j = int(np.argmin(distances))
        if best is None or distances[j]<best[0]: best = (distances[j], i, j)
    _, i, j = best
    initial = (PATH.cumulative[i]-.02)%1
    engine.update(observe(0, initial))
    assert engine.snapshot()[0]['status'] == 'RACING'
    engine.update(Telemetry(2, []))
    x, y = (PATH.points[i]+PATH.points[j])/2
    engine.update(Telemetry(2.1,[Position(1,float(x),float(y))]))
    assert engine.snapshot()[0]['status'] == 'AMBIGUOUS'
    assert engine.snapshot()[0]['progress'] == pytest.approx(initial)
