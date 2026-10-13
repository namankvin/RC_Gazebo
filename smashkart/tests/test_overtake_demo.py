from backend.main import CARS, PATH
from backend.inputs.overtake_demo import OvertakeDemoInput
from backend.race.race_engine import RaceEngine


def test_overtake_motion_is_repeatable_mask_valid_and_changes_leader():
    source = OvertakeDemoInput(CARS, PATH)
    engine = RaceEngine(CARS, PATH)
    leaders, orders = set(), set()
    for i in range(1201):
        t = i*.05
        observation = source.read(t, .05)
        assert observation == source.read(t, 0)  # Pause does not move; no hidden integration state.
        assert all(PATH.contains(car.x, car.y) for car in observation.cars)
        engine.update(observation)
        rows = engine.snapshot()
        if 2 < t < 18:  # Before a finish wrap or an initial partial-lap reset.
            leaders.add(rows[0]['id'])
            orders.add(tuple(car['id'] for car in rows))
    assert len(leaders) >= 2
    assert len(orders) >= 3
    assert all(car['lap'] >= 1 and car['last_lap_ms'] > 0 for car in rows)
    assert source.read(0, 0) == OvertakeDemoInput(CARS, PATH).read(0, 0)
