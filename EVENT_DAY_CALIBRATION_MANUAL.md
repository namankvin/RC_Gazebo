# SmashKart Event-Day Complete Physical Calibration & Operations Manual
**Single Track 4-ArUco Vision Setup & Event-Day Execution Guide**

---


python -m venv .venv

python track/test_esp_serial.py

## 1. System Philosophy & Ground Rules

This guide outlines calibrating on a physical track using **4 ArUco markers (`DICT_4X4_50`)** placed at the four outer corners of the track.

### Core Architecture:
- **Full Track Observed by Camera:** A single stationary overhead 1080p camera covers the entire 19 ft × 11 ft track bounding area (1900 × 1100 px canvas, 5.79 m × 3.35 m).
- **4-Corner Homography:** Calibrated via 4 ArUco markers (Tags 0, 1, 2, 3) placed at the outer corners.
- **Zero Hardcoded Track Shapes:** The system is completely parametric. It works with any track layout — ovals, hairpin turns, chicanes, 90° bends, or complex GP circuits.
- **OpenCV Role:** Pure physical sensor. Tracks car roofs (Red, Blue, Orange) in real-time across the entire loop at 60 FPS and streams coordinates to the dashboard and Desk ESP32.
- **Masking Role:** The binary drivable mask (`track_mask.png`) ensures that spectator shoes, colorful clothes, floor tape, or ambient glare outside the track corridor are **100% ignored** by OpenCV.
- **Automatic Web Frontend Sync:** The HTML5 racing dashboard (`web/index.html`, `web/app.js`) polls `track_geometry.json` every 2 seconds. Any recalibration or track layout change is reflected immediately without browser reloads.

---

## 2. Environment Setup & Python Configuration

### Why `ModuleNotFoundError: No module named 'cv2'` Happens:
On Windows, typing `python` often routes to the Windows Store app stub or a system-wide Python that lacks OpenCV. The project includes a dedicated virtual environment (`.venv`) pre-configured with OpenCV 5.0.0, NumPy, WebSockets, PySerial, and python-docx.

### Step-by-Step Environment Activation:

#### Option A: PowerShell Virtual Environment Activation (Recommended)
In your PowerShell terminal at the project root:
```powershell
.\.venv\Scripts\Activate.ps1
```
*(If PowerShell warns about execution policy, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` once, then activate).*

#### Option B: PowerShell Execution Alias (Fast One-Liner)
If script activation is blocked, set the python alias directly in your active terminal:
```powershell
Set-Alias python .\.venv\Scripts\python.exe
```

#### Option C: Command Prompt (`cmd.exe`)
```cmd
.\.venv\Scripts\activate.bat
```

#### Option D: Root Batch Helper (`py.bat`)
A helper batch script `py.bat` is included in the project root:
```powershell
.\py.bat camera\camera_test.py
```

### Verify Your Environment:
Run this quick verification one-liner:
```powershell
python -c "import cv2, numpy, websockets, serial, docx; print('SUCCESS: All libraries loaded correctly! OpenCV version:', cv2.__version__)"
```

---

## 3. Camera Detection & Device Index Selection

Laptops typically assign **Index 0** to the built-in webcam. When you plug in an external USB overhead camera, Windows assigns it **Index 1** (or 2).

### 1. Scan All Connected Cameras:
```powershell
python camera/camera_detect.py
```
- It probes indices 0 through 9 using DirectShow and Media Foundation.
- Identifies which index corresponds to your front webcam and which is your external overhead camera.

### 2. Test Specific Camera Feed:
```powershell
# Test external overhead camera (Index 1):
python camera/camera_test.py 1

# Test front webcam (Index 0):
python camera/camera_test.py 0
```
*(Press `Q` in the preview window to close).*

---

## 4. Step-by-Step Event-Day Execution Sequence

Follow every step in this exact numerical order.

---

### STEP 0: Physical Hardware & Marker Placement

1. **Mount Camera Overhead:**
   - Mount your USB webcam securely above the center of the track (recommended **11 to 14 feet** high, or use a wide-angle 1080p camera).
   - Point the lens straight down so all four outer corners of the track bounding area are visible.
   - Fasten the mount securely to prevent swaying or vibration.

2. **Place 4 ArUco Markers (`DICT_4X4_50`):**
   Fix the 4 physical markers flat on the 4 outer corners of the 19 × 11 ft bounding box:
   - **Tag 0 (Top-Left):** Outer Top-Left Corner (`X = 0 ft, Y = 0 ft`) — Origin.
   - **Tag 1 (Top-Right):** Outer Top-Right Corner (`X = 19 ft, Y = 0 ft`).
   - **Tag 2 (Bottom-Right):** Outer Bottom-Right Corner (`X = 19 ft, Y = 11 ft`).
   - **Tag 3 (Bottom-Left):** Outer Bottom-Left Corner (`X = 0 ft, Y = 11 ft`).

3. **Place Start / Finish Line:**
   - Mark the physical Start / Finish line with white or checkered tape on any straight section of the track.

---

### STEP 1: Verify Camera Connection & Index

```powershell
python camera/camera_test.py 1
```
- If the feed displays your track floor clearly in 1080p, proceed to Step 2.
- If using index 0, run with `python camera/camera_test.py 0`.

---

### STEP 2: 4-ArUco Homography & Track Reference Capture

Align the camera perspective and capture the live physical track image:

```powershell
python track/recalibrate_track.py --camera 1
```

1. Two windows will open:
   - **`Live Camera Feed (Align 4 Tags)`**: Shows the raw camera image with detected ArUco tags.
   - **`Track Warp Preview (900x500)`**: Shows the undistorted, perspective-corrected full road canvas.
2. Ensure all 4 tags are in frame. When all 4 markers are detected, the status banner turns **GREEN**:
   ```text
   ALL 4 TAGS DETECTED: [0, 1, 2, 3] -> READY TO SAVE [PRESS S]
   ```
3. Check the warp preview to verify that track edges are straight and square.
4. Press **`S`** on your keyboard to save:
   - Saves `perspective_matrix.npy`.
   - Generates live `track/track_reference.png` and auto-syncs it to `web/track_reference.png`.
5. Press **`Q`** to close the window.

---

### STEP 3: Paint Drivable Road Mask (`track_mask.png`)

*This step eliminates false detections from spectator shoes, reflections, and non-track objects.*

```powershell
python track/create_mask.py
```

1. An auto-scaled window opens displaying your live `track_reference.png`.
2. **Controls:**
   - **Hold Left Click & Drag:** Paints the drivable surface in a bright green overlay (White `255`).
   - **Hold Right Click & Drag:** Erases any accidental paint outside the road borders (Black `0`).
   - **`+` / `-` Keys:** Increase or decrease brush size.
   - **`R` Key:** Clear the entire mask if you want to start fresh (essential if the track layout changed!).
3. Trace smoothly over the full circuit loop.
4. When finished, press **`S`** to save (`track/track_mask.png`).
5. Press **`Q`** to exit.

> **Automatic Fallback:** If you skip this step, `calculate_progress.py` in Step 4 automatically generates a clean 75px-wide corridor mask along your drawn centerline!

---

### STEP 4: Trace Track Centerline & Generate Progress Geometry

```powershell
python track/draw_centerline.py
```

1. An interactive window opens displaying `track_reference.png`.
2. **Click sequential waypoints along the center of the road:**
   - **CRITICAL RULE:** **Start clicking at the physical START / FINISH line!**
     *(Point #0 becomes 0.0% Lap Progress and positions the finish line banner).*
   - Click sequentially along the center of the track (spacing ~30–50 px apart), following the driving direction.
   - Trace through the entire loop back to the start line.
3. Useful keys while tracing:
   - **`Left Click`**: Add next point.
   - **`M`**: Toggle the green mask overlay on/off (useful to see raw camera floor clearly).
   - **`U`**: Undo last point.
   - **`R`**: Reset and clear all points.
4. When your loop connects back to the start line, press **`S`** to save.
5. **Automatic Processing:** The tool automatically invokes `calculate_progress.py`:
   - Checks mask alignment: If the track layout changed and the old mask no longer covers the new path, it **auto-generates a fresh 75px road corridor mask**!
   - Densifies waypoints into 1px spacing (`dense_centerline.npy`).
   - Computes total lap distance in meters and pixels (`lap_length.npy`).
   - Extracts vectorized SVG road contours (`road_path`).
   - Generates SVG dashed centerline (`centerline_path`).
   - **Immediately updates both `track/track_geometry.json` AND `web/track_geometry.json`!**

---

### STEP 5: Fast HSV Roof Color Calibration (Venue Lighting)

```powershell
python camera/pick_hsv_color.py
```

1. Place **Car 1 (Red)** under the overhead camera on the track.
2. Click directly on the center of the red car roof in the window.
3. Copy the calibrated bounds into `track/hybrid_config.py` under `CAR_CONFIGS`.
4. Repeat for **Car 2 (Blue)** and **Car 3 (Orange)**.
5. Press **`Q`** to exit.

---

### STEP 6: Pre-Race Sanity Check

```powershell
python track/test_progress.py
```

1. Click anywhere on the track:
   - Inside the road: prints `ON TRACK, Progress: XX.XX%`.
   - Outside the road: prints `OFF TRACK`.
2. Verify that clicking at the Start/Finish line gives `Progress: ~0.0%`, and clicking halfway gives `Progress: ~50.0%`.
3. Press **`Q`** to exit.

---

### STEP 7: Launch Web Server & Broadcaster

Open **Terminal 1**:

```powershell
python run_web.py
```

- Serves the HTML5/SVG racing dashboard at: **`http://localhost:3000`** (or `http://localhost:8000`).
- Starts the WebSocket telemetry broadcaster at: **`ws://127.0.0.1:8080`**.

---

### STEP 8: Launch OpenCV Live Tracking & ESP-NOW USB Bridge

Open **Terminal 2**:

```powershell
python track/hybrid_tracking.py
# If using a specific camera index:
# CAMERA_INDEX=1 python track/hybrid_tracking.py
```

1. Two live diagnostic windows will open:
   - **`Live Camera Feed (Diagnostics 960x540)`**: Shows detected cars with bounding boxes and color labels.
   - **`SmashKart Track Radar (900x500)`**: Displays the entire track with cars plotted at their snapped centerline positions, along with the live ESP-NOW Serial status line.
2. Press **`P`** to re-roll power-ups on demand.
3. Press **`Q`** to stop tracking.

---

## 5. Dynamic Track Design Adaptation & Real-Time Web Frontend Sync

Whenever you modify the track design (e.g. from an oval to a chicane circuit, sharp corners, or hairpins):

1. **Zero Frontend Code Edits Needed:**
   The web dashboard (`web/app.js`) automatically polls `track_geometry.json` every 2 seconds with cache-busting.
2. **What Automatically Updates in the Frontend:**
   - **Road Corridor Surface:** Redraws the dark SVG road polygon to match the new track layout.
   - **Red Dashed Centerline:** Redraws the dashed center path.
   - **Red Waypoint Dots:** Re-plots every waypoint dot along the new curve.
   - **Start / Finish Line Auto-Orientation:** Automatically calculates heading angle $\theta = \text{atan2}(\Delta y, \Delta x)$ from Waypoint 0 to Waypoint 1 and tilts the checkered banner perpendicular ($\theta + 90^\circ$).
   - **Kart Telemetry Snapping:** Cars snap cleanly to the new track shape.
3. **`[CAM OVERLAY]` Dashboard Tool:**
   - Click the **`CAM OVERLAY`** button on the dashboard toolbar anytime to project the actual warped camera photo beneath the SVG vector road.
   - Visually confirms 100% pixel-perfect alignment between physical reality and digital telemetry.

---

## 6. Re-Testing & Event-Day Recovery Scenarios

### Scenario A: Track Design / Layout Changed
If physical tiles, road barriers, or curves are rearranged:
```powershell
# 1. Capture new track reference
python track/recalibrate_track.py --camera 1

# 2. Click new centerline starting at the new Finish Line (press 'S')
python track/draw_centerline.py

# (calculate_progress.py auto-generates a matching mask and updates web geometry!)
```

### Scenario B: Camera Mount Bumped or Shifted
If the overhead camera is bumped or tilted during the event:
```powershell
# Quick 10-second re-homography
python track/recalibrate_track.py --camera 1
# Press 'S' to re-lock perspective. No need to re-trace centerline if markers didn't move!
```

### Scenario C: Lighting Changed (Sunlight / Venue Lighting)
If roof color detection drops due to daylight changes:
```powershell
python camera/pick_hsv_color.py
# Click roofs and paste updated HSV bounds into track/hybrid_config.py
```

### Scenario D: Testing Without Camera (Web Simulator Mode)
To demo or test the web dashboard without a camera connected:
1. Open `http://localhost:3000` in your browser.
2. Click the **`▶ SIMULATE RACE`** button on the dashboard header.
3. 3 simulated karts will race around your calibrated track with live lap times, speed, and leaderboard updates.

---

## 7. Quick-Command Cheatsheet

| Stage | Command | Purpose | Key Shortcut |
| :--- | :--- | :--- | :--- |
| **0. Env Activate** | `.\.venv\Scripts\Activate.ps1` | Set up Python 3.12 with OpenCV | - |
| **1. Camera Scan** | `python camera/camera_detect.py` | Detect USB camera indices (0, 1, 2) | - |
| **2. Camera Test** | `python camera/camera_test.py 1` | Verify video feed and 1080p focus | `Q` to quit |
| **3. 4-ArUco Homography** | `python track/recalibrate_track.py --camera 1` | Calibrate 4 outer tags & capture reference | `S` to save, `Q` to quit |
| **4. Paint Track Mask** | `python track/create_mask.py` | Paint drivable road boundary corridor | Left-drag: paint, `R`: reset, `S`: save |
| **5. Trace Centerline** | `python track/draw_centerline.py` | Click road center (start at Finish line!) | Left-click: point, `M`: mask, `S`: save |
| **6. Roof Color Tune** | `python camera/pick_hsv_color.py` | Click car roofs to get venue HSV values | `Q` to quit |
| **7. Pre-Race Test** | `python track/test_progress.py` | Sanity check progress % and lap length | `Q` to quit |
| **8. Web Server** | `python run_web.py` *(Terminal 1)* | Starts dashboard (`:3000`) & WS (`:8080`) | `Ctrl+C` to stop |
| **9. OpenCV Tracking** | `python track/hybrid_tracking.py` *(Terminal 2)* | 60 FPS full tracking & ESP-NOW broadcast | `P`: roll power-up, `Q`: stop |
