# Review of Vedant's pushed changes — 11 October 2026

**Historical review: the issues below were subsequently fixed.** See
[COMPLETION.md](../COMPLETION.md) and `completion-python-tests.txt` for the final
implementation and regression results. This document preserves the original audit.

Reviewed commit `b075b13` on GitHub main and fast-forwarded the local checkout.
No implementation fixes were made during this review.

## Verdict

All core modules exist, but the changes are not ready to sign off. Running
`.venv/bin/python -m pytest -q` from `smashkart` produced **29 passed, 2 failed**.
The original end-to-end synthetic-frame test still passes. Duplicate timestamp
rejection and first-fix crossover ambiguity checks also pass.

## 1. Rejected observations can bypass recovery safeguards

`backend/race/race_engine.py:49` decides signal loss using `last_seen`, but
rejected observations update that field at lines 57–64. A rejected recovery frame
therefore makes the next frame appear continuously tracked. It can bypass the
`if lost` branch that suppresses unseen finish crossings and invalidates timing.

Reproduced on the sample circuit:

```python
from backend.main import PATH, CARS
from backend.race.race_engine import RaceEngine
from backend.models.schemas import Position, Telemetry

def observation(t, progress):
    return Telemetry(t, [Position(1, *PATH.point_at(progress)[:2])])

engine = RaceEngine(CARS[:1], PATH)
for i in range(99):
    engine.update(observation(i * .05, i * .01))
engine.update(Telemetry(6, []))
engine.update(observation(7, .5))     # Rejected; status REACQUIRING.
engine.update(observation(7.05, .01)) # Accepted; lap becomes 1.
print(engine.snapshot()[0])
```

The final frame earns a lap and a last-lap time of approximately 6333 ms despite
an unobserved finish crossing after a multi-second loss. Recovery status must
persist across rejected frames until an accepted recovery explicitly re-arms
lap validation. Track last accepted observation separately from last detected
observation, and add regression cases with rejected and off-track recovery frames.

## 2. The impossible-speed test fails because projection hides the jump

`test_impossible_speed_is_rejected` fails. A movement from 10% to 11% progress in
1 ms should be rejected. Instead, constrained projection in `path.py:57–63`
chooses a different nearby segment within the permitted progress interval. The
0.55 m residual tolerance lets this incorrect match pass. The state is RACING
with progress 0.10022667 and reported speed 7.697 m/s, although the actual detected
point moved approximately 0.34 m in 1 ms.

Validate the actual observation displacement and candidate match quality before
accepting progress. Retain continuity for crossover branch selection, but do not
substitute a worse match solely to fit the allowed jump. Add a configurable noise
tolerance appropriate to calibrated camera accuracy; do not restore the old
minimum 2% jump allowance. The existing failing test should pass without weakening
its rejection assertion.

## 3. One reacquisition test has an ambiguous starting fixture

`test_reacquisition_does_not_teleport_leaderboard` fails at its initial leader
assertion, before testing recovery. Car 2 starts at 50% progress; the new ambiguity
detector flags that sample-circuit location AMBIGUOUS and withholds progress.

Use a nonambiguous starting point such as 40%, or initialize the car from an
unambiguous point and move it continuously to 50%. Repeating the same recovery
scenario with car 2 at 40% preserved the leader and kept car 1 at 10% with status
REACQUIRING. This failure is a fixture conflict, not proof that the original
70%-of-a-lap reacquisition teleport still occurs.

## Remaining physical validation

The sample mask still uses an approximate road width. Surveyed physical map,
camera calibration, optics/tag readability and raised crossover behavior require
field verification. Native moving-car Gazebo testing still needs tagged vehicle
models and motion. These are separate from the code defects above.

## Suggested sign-off criteria

1. Fix items 1 and 2; correct the fixture in item 3.
2. Add regression coverage for rejected/off-track frames during recovery and
   subsequent finish crossing, checking both lap count and lap timing.
3. Run the entire test suite successfully, then validate recorded camera footage
   and the surveyed physical setup before claiming physical-race readiness.
