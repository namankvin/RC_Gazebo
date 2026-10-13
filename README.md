# SmashKart Live Tracker

**Active track: Track 2 SK**, migrated from the new Fusion archive and fitted to
22 × 18 ft. [Track update and rebuild guide](smashkart/TRACK_UPDATE.md).

The race-tracking software lives in **[smashkart/](smashkart/README.md)**. The existing Gazebo track, mesh and world remain in their original locations.

## First-time setup after cloning

Requires Python, Node.js, and npm. Gazebo is optional for simulation mode.
Private repository access must be granted before a collaborator can clone it.

```sh
git clone https://github.com/namankvin/RC_Gazebo.git
cd RC_Gazebo/smashkart
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install -r requirements.lock.txt
cd frontend
npm ci --include=optional
cd ..
./scripts/run_demo.sh
```

Install and launch using the same Node architecture; native Apple Silicon Node
requires arm64 dependencies. The full guide covers Gazebo/Python requirements.

## Run the complete simulation demo

```sh
cd ~/RC_Gazebo/smashkart
./scripts/run_demo.sh
```

Open **http://localhost:8000**, press **Start race**, and use **5×** to show laps quickly. Run the first-time setup above for a fresh clone. The software works without Gazebo running.

The [complete guide](smashkart/README.md) covers installation, separate backend/frontend launch, camera and video sources, calibration, timing logic, deployment, tests, limitations, and a 60-second explanation.

[Camera setup and Vedant integration](smashkart/CAMERA_SETUP.md) covers browser-based
four-point calibration, synthetic ArUco camera footage, raw telemetry, and the
replaceable race-processing interface.

## Gazebo

To watch the moving-tag camera simulation and live leaderboard with one command,
run `./smashkart/scripts/run_simulation.sh`. It opens the calibrated camera view
and starts racing automatically. See the
[simulation walkthrough](smashkart/SIMULATION.md) for controls and verification.

```sh
cd ~/RC_Gazebo
./scripts/run_server.sh
# Another terminal, optional GUI:
./scripts/run_gui.sh
```

Launchers use local transport and the shared `smashkart` partition. Choose **Gazebo camera** in the dashboard and open **Camera** for the actual overhead image. This original world contains the static track.

The [completed workflow](smashkart/COMPLETION.md) includes a separate native
Gazebo demo with four moving ArUco-tagged models, browser calibration and live
race processing. Its motion is scripted; vehicle physics is not simulated.

The footprint is independently verified as **22 × 18 ft**, with the downward camera **12 ft above the ground**. See [Gazebo details](GAZEBO.md) and [verification evidence](smashkart/verification/RESULTS.md).

[Fixed track workflow](smashkart/TRACK_WORKFLOW.md) covers the sample map, binary
mask, red centerline, ordered checkpoints, lap counting and leaderboard output.
