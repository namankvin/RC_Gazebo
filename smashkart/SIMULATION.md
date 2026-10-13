# Run and watch the simulation

From a terminal on this Mac:

```sh
cd ~/RC_Gazebo/smashkart
./scripts/run_simulation.sh
```

Leave that terminal running. The launcher builds the website, starts its server
and a native Gazebo world, loads virtual-camera calibration, waits for four
detected tags, starts the race, and opens the browser's Camera view:

**http://127.0.0.1:8000/?view=camera**

No manual calibration import or second terminal is needed. The launcher chooses
native Node 22+ from PATH or your NVM installations, avoiding the Rosetta/ARM
Rollup mismatch encountered earlier. It uses a separate transport partition and
generated calibration profile, preserving saved input calibration profiles.

The default **overtakes** scenario starts the cars closer together, with
alternating pace cycles and two lateral offsets limited by local mask clearance. Cars pass beside each other,
the timing tower reorders from camera-tracked progress, and **Recent overtakes**
shows messages such as “K03 passed K04”. Watch for position changes in the first
20 seconds. The pattern repeats, and Reset → Start race replays it.

To use the previous widely spaced scenario instead:

```sh
./scripts/run_simulation.sh --gui --scenario steady
```

## What you should see

1. **GAZEBO CONNECTED**, a running clock, and four black/white tags moving over
   the rendered track in **Camera**. Green boxes show OpenCV detections.
2. **Track map** shows accepted positions. Click a car or timing row to inspect
   its speed, progress, lap and timing.
3. After approximately 60 seconds, every car should have a validated lap and a
   last/best lap time. Tags may briefly hide one another; tracking handles missing
   observations and reacquisition without inventing positions.
4. **Pause** stops race time and scripted motion; **Resume race** continues.
   **Reset** clears the race and puts it in Ready; click **Start race** to repeat.
5. Expand **Track map, mask & checkpoints** to inspect the fixed map, binary
   mask, red centerline, finish/checkpoints and downloadable coordinates.

Data flows from Gazebo camera pixels through ArUco detection, calibration, mask
validation, centerline projection/jump checks, ordered checkpoints and directed
finish crossing to the live leaderboard. Motion-generator coordinates are not
used as race observations.

## Optional 3D Gazebo window

```sh
./scripts/run_simulation.sh --gui
```

The optional native window shows the same world in 3D. Closing it leaves the
website running. To open it later from another terminal with the default launcher:

```sh
cd ~/RC_Gazebo
GZ_PARTITION=smashkart-watch-8000 ./scripts/run_gui.sh
```

## Stop or change the port

Press **Ctrl+C in the launcher terminal** to stop its website, pose driver and
Gazebo world. Closing the browser tab does not stop simulation.
If port 8000 is occupied, stop the other server or use:

```sh
./scripts/run_simulation.sh --port 8010
```

Then open http://127.0.0.1:8010/?view=camera. The partition becomes
`smashkart-watch-8010`. Use `--no-open` to suppress automatic browser opening.
The demo runs for up to 24 hours per launch.

Diagnostics are under `verification/`: `simulation-backend.log`,
`simulation-world.log`, `simulation-gui.log` and `gazebo-race.log`.
Startup failures produce a nonzero exit and clean up services started by the
launcher. Do not run another world on its transport partition.

## Repeat the verification

With the launcher running, use another terminal:

```sh
cd ~/RC_Gazebo/smashkart
.venv/bin/python -m pytest -q
cd frontend
npm run test:simulation
npm run test:overtakes
```

Use native Node/npm (`nvm use 24` on this Mac) if your shell selects Rosetta Node.
For another port, prefix the browser test with
`DEMO_URL=http://127.0.0.1:8010`. The test controls/resets the running race;
let it finish before using the controls yourself. It verifies moving detections,
all four validated laps and positive timing, ranking, pause/resume and reset/restart.
Reports and screenshots are saved under `verification/simulation-*`.
The overtakes test separately checks multiple nearby passes, a lead change,
different leaderboard orders, the pass messages and their clearing on Reset.
Run it against the default overtakes scenario; its evidence is `verification/overtakes-*`.

Requires the existing Python environment, frontend npm dependencies, Gazebo Sim 8
and matching Python `gz.transport13` / `gz.msgs10` bindings. See
[README.md](README.md) for fresh-clone setup. Without Gazebo,
`./scripts/run_demo.sh` still offers the deterministic Simulation input and
the Synthetic camera (ArUco) input.

This verifies camera/race software with scripted kinematic tag boards. Wheel
dynamics, collisions and autonomous driving are outside this demo. Virtual
calibration assumes a known tag plane; physical camera calibration, road width
and real bridge height effects still require field testing.
The overtakes camera uses 1600×1280 frames to keep the smaller passing tags
readable. This does not change the sample track mask or race-validation thresholds.

The interactive driver's latest camera snapshot and any completed run report
stay in ignored `data/generated/gazebo-race/`, so running the demo does not
modify checked-in verification evidence.

The active circuit is **Track 2 SK** (22 × 18 ft), with a 0.52 m virtual tag
plane above the new bridge. Smaller tags allow passes on its narrower road.
See [TRACK_UPDATE.md](TRACK_UPDATE.md) for import provenance and rebuilding.

The generated demo uses a distant 40 m, narrow-angle virtual sensor to reduce
visual parallax between the raised tag plane and the road. The static world
and physical setup guidance retain the original 12 ft camera. This demo camera
is a visualization choice, not a recommended physical installation height.
