# SmashKart Live Tracker

The race-tracking software lives in **[smashkart/](smashkart/README.md)**. The existing Gazebo track, mesh and world remain in their original locations.

## Run the complete simulation demo

```sh
cd ~/RC_Gazebo/smashkart
./scripts/run_demo.sh
```

Open **http://localhost:8000**, press **Start race**, and use **5×** to show laps quickly. Dependencies are installed in this checkout. The software works without Gazebo running.

The [complete guide](smashkart/README.md) covers installation, separate backend/frontend launch, camera and video sources, calibration, timing logic, deployment, tests, limitations, and a 60-second explanation.

## Gazebo

```sh
cd ~/RC_Gazebo
./scripts/run_server.sh
# Another terminal, optional GUI:
./scripts/run_gui.sh
```

Launchers use local transport and the shared `smashkart` partition. Choose **Gazebo camera** in the dashboard and open **Camera** for the actual overhead image. The Gazebo world currently contains the static track; moving race cars are provided by simulation mode.

The footprint is independently verified as **22 × 18 ft**, with the downward camera **12 ft above the ground**. See [Gazebo details](GAZEBO.md) and [verification evidence](smashkart/verification/RESULTS.md).
