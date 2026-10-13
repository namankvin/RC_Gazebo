# Track 2 SK migration — 13 October 2026

The active track throughout the project is now **Track 2 SK**, from the supplied
`track 2 SK.f3d`. At the user's requested footprint it measures **22 × 18 ft**
(6.7056 × 5.4864 m), with a **43.503 m** ordered route and **1,244 centerline points**.

## What changed

- Gazebo's static model now uses 3,258 visible Fusion display triangles, including
  the road, bridge pieces and supports. Its STL is in metres, centered at world
  XY origin and Z-up; SDF scale/pose are identity. Lowest/highest vertices are
  0.020 / 0.407 m above the ground.
- The map and binary mask are a top-down projection of that geometry. Isolated
  support/annotation specks are removed; the connected racing surface is kept.
  Road width follows CAD geometry instead of a uniform-width centerline stroke.
- The centerline is resampled at approximately 3.5 cm spacing. At the bridge,
  the reviewed route connects opposite branches instead of turning onto the
  crossing road. Finish lies on the upper straight, with forward direction left.
  CP1/CP2/CP3, progress distances, coordinate CSV and manifest were regenerated.
- The website uses the CAD map under the route and accepted car positions.
  Checkpoint labels and finish direction follow the new route. The asset viewer
  exposes the new map, mask, red centerline and CSV.
- Native demo tags occupy a known **0.52 m** plane above the new bridge. Its
  generated sensor uses a **40 m distant, narrow-angle virtual camera** to reduce
  height parallax so tags remain visually aligned with the road. Calibration
  uses the actual virtual camera/tag heights. The original static world retains
  its 12 ft camera. Passing tags are smaller, and lateral
  offsets shrink where local mask clearance is narrower. Jump and lap-validation
  thresholds were not relaxed.
- Synthetic camera rendering uses the current road mask. The local generated
  video/calibration/coordinate samples were regenerated for the new route.
- Recovery test timings now account for circuit length: the fixture stays at
  6 m/s instead of exceeding the 8 m/s cap when a longer route is installed.

## Run

```sh
cd ~/RC_Gazebo/smashkart
./scripts/run_simulation.sh --gui
```

Open http://127.0.0.1:8000/?view=camera. Watch camera tags, the timing tower and
Recent overtakes. Reset → Start race replays the scenario. Use
`--scenario steady` for the previous widely spaced motion on the **new track**.
No extra server or manual virtual-calibration import is required.

See [SIMULATION.md](SIMULATION.md) for controls, alternate ports and tests.

## Preserved source and rebuild

`../data/track-v2/` contains the original Fusion archive, its preview, decoded
display triangles, top-down map, ordered coordinates and provenance/SHA-256.
The original archive is unchanged. The previous active track is recoverable
from Git history before this migration.

The archive's visible OGS/Fusion display cache was decoded locally with
[native-cad-viewer's Fusion reader](https://github.com/jfk-solutions/native-cad-viewer),
commit `76fd2ff5b1527518ed7b0a4a2145231803b0ba47`. Its native ASM solid tessellator
reported unsupported faces, so **its partial solid output was not used**. Neither
the thumbnail nor a traced perspective screenshot supplied the 3D geometry.
The reader runtime is not bundled or required to run this project.

To reproduce mesh, map, route, checkpoints and CSV from preserved triangles:

```sh
cd ~/RC_Gazebo/smashkart
PYTHONPATH=. .venv/bin/python scripts/rebuild_track_v2.py
```

This script is specific to the reviewed Track 2 SK bridge topology. It checks
route completeness and mask containment. For another CAD layout, review the
crossing connections rather than reusing them blindly.

For auditing the initial archive decode, `scripts/decode_fusion_track.mjs`
accepts the source archive, the external reader runtime path and an output JSON.
Its `triangles_cm` output is stored losslessly in `display-triangles.npz`.
The installed app and tests need only the checked-in derived assets.

Asset-only rebuild:

```sh
PYTHONPATH=. .venv/bin/python scripts/build_track_assets.py
```

The CAD source map in `track.json` is used automatically. The default 0.35 m
width sets the finish-gate reference width; it does not replace the variable CAD
road mask with a uniform-width mask.

## Verification and remaining physical work

The Python suite checks source SHA, all transformed STL triangles, exact
footprint, bridge/tag clearance, complete centerline containment and the two
visits at the crossing, in addition to tracking safety, calibration and laps.
Browser suites exercise normal simulation, native camera laps and overtakes,
assets, responsive layout, calibration and regenerated footage.
Current evidence is described in `verification/RESULTS.md`.

This is a kinematic camera/race-software demonstration. The road model is
visual-only; wheel physics and collisions are not simulated. CAD fitted to a
chosen footprint is not a measured physical road boundary. Before physical
racing, validate the road/map alignment, actual camera calibration, tag heights
and branch ambiguity at the bridge. A single planar transform does not correct
arbitrary tag-height changes.
