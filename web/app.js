/**
 * SMASHKARTS LIVE FULL-TRACK RACING RADAR & LEADERBOARD
 * High-performance 60 FPS Real-Time Telemetry, 2-Car Race Control & Championship DB Sync
 */

// Track Geometry loaded and updated dynamically from track/track_geometry.json
let TRACK_DATA = {
  road_path: "",
  centerline_path: "",
  finish_line: { x: 1446.0, y: 841.0 }
};

// Two Competitor Cars Racing Head-to-Head
const CAR_DEFS = {
  "Car 1 Red": { id: 1, name: "Car 1 Red", short: "RED", color: "#EF4444", glow: "rgba(239,68,68,0.7)", defaultPlayer: "Player 1" },
  "Car 2 Blue": { id: 2, name: "Car 2 Blue", short: "BLU", color: "#3B82F6", glow: "rgba(59,130,246,0.7)", defaultPlayer: "Player 2" }
};

class LiveRaceRadarApp {
  constructor() {
    this.ws = null;
    this.packetCount = 0;
    this.fpsCount = 0;
    this.fpsLastTime = performance.now();
    this.selectedCar = "Car 1 Red";

    // Race Control State
    this.raceState = "READY"; // "READY", "RACING", "FINISHED"
    this.targetLaps = 3;
    this.raceStartTime = null;
    this.raceElapsedSec = 0.0;

    this.showCenterline = true;
    this.showRedPoints = true;
    this.showTags = true;
    this.showTrails = true;
    this.demoMode = false;
    this.lastHighlightedIdx = null;

    this.lastGeometryJSON = "";
    this.centerlinePoints = [];

    // Active car states with interpolation buffers & persistent player names
    this.cars = {};
    for (const [name, def] of Object.entries(CAR_DEFS)) {
      const savedName = localStorage.getItem(`smash_driver_${def.id}`) || def.defaultPlayer;
      this.cars[name] = {
        ...def,
        playerName: savedName,
        status: "NOT_DETECTED",
        lap: 0,
        progress: 0.0,
        speed: 0.0,
        theta: 0.0,
        omega: 0.0,
        x_m: 0.0,
        y_m: 0.0,
        x_px: 1446.0,
        y_px: 841.0,
        target_x: 1446.0,
        target_y: 841.0,
        target_theta: 0.0,
        centerlineIdx: 0,
        lastUpdate: Date.now(),
        bestLapTime: null,
        lapStartTime: Date.now(),
        finished: false,
        finishTimeSec: null,
        finishTimeStr: null,
        trail: []
      };
    }

    this.initDOM();
    this.initEventListeners();

    // Initial Geometry Load & Periodic Auto-Sync
    this.loadLiveGeometry(true);
    setInterval(() => this.loadLiveGeometry(false), 2000);

    // Connect WebSocket
    const endpointInput = document.getElementById("endpoint-input");
    this.connectWebSocket(endpointInput ? endpointInput.value : "ws://127.0.0.1:8080");

    // Start 60 FPS Render Loop
    requestAnimationFrame(this.renderLoop.bind(this));

    // Race Clock Timer (100ms updates)
    setInterval(this.updateSessionClock.bind(this), 33);
  }

  formatTimeMs(seconds) {
    if (seconds == null || seconds < 0) return "00:00.000";
    const m = Math.floor(seconds / 60);
    const s = seconds % 60;
    const sInt = Math.floor(s);
    const ms = Math.floor((s - sInt) * 1000);
    return `${String(m).padStart(2, "0")}:${String(sInt).padStart(2, "0")}.${String(ms).padStart(3, "0")}`;
  }

  parseCenterline(pathStr) {
    if (!pathStr) return [];
    const pts = [];
    const re = /[ML]\s*([\d\.\-]+)[\s,]+([\d\.\-]+)/gi;
    let match;
    while ((match = re.exec(pathStr)) !== null) {
      pts.push([parseFloat(match[1]), parseFloat(match[2])]);
    }
    return pts;
  }

  async loadLiveGeometry(force = false) {
    try {
      const res = await fetch('track_geometry.json?t=' + Date.now(), { cache: 'no-store' });
      if (!res.ok) return;

      const text = await res.text();
      if (!force && text === this.lastGeometryJSON) {
        return; // No changes detected
      }

      this.lastGeometryJSON = text;
      const data = JSON.parse(text);

      if (data.road_path) TRACK_DATA.road_path = data.road_path;
      if (data.centerline_path) {
        TRACK_DATA.centerline_path = data.centerline_path;
        this.centerlinePoints = this.parseCenterline(data.centerline_path);
      }
      if (data.finish_line) {
        TRACK_DATA.finish_line = data.finish_line;
      } else if (this.centerlinePoints.length > 0) {
        TRACK_DATA.finish_line = { x: this.centerlinePoints[0][0], y: this.centerlinePoints[0][1] };
      }

      console.log(`[RadarApp] Synchronized Track Calibration: ${this.centerlinePoints.length} points.`);
      this.initSVGPaths();

      const camBg = document.getElementById("camera-bg-image");
      if (camBg && camBg.style.display !== "none") {
        camBg.setAttribute("href", "track_reference.png?t=" + Date.now());
      }

      if (this.dom.trackSyncBadge) {
        this.dom.trackSyncBadge.textContent = `SYNCED • ${this.centerlinePoints.length} PTS`;
        this.dom.trackSyncBadge.style.color = "#00E5FF";
        this.dom.trackSyncBadge.style.borderColor = "#00E5FF";
      }
    } catch (e) {
      console.warn("Could not load track_geometry.json:", e);
    }
  }

  snapToCenterline(x, y, prevIdx = null) {
    if (!this.centerlinePoints || this.centerlinePoints.length < 2) {
      return { x, y, theta: 0, idx: 0 };
    }

    const pts = this.centerlinePoints;
    const N = pts.length;
    let bestIdx = 0;
    let minSq = Infinity;

    // 1. Local temporal window search
    if (prevIdx !== null && prevIdx >= 0) {
      const windowStart = (prevIdx - 15 + N) % N;
      const windowEnd = (prevIdx + 50) % N;
      let i = windowStart;
      while (true) {
        const p = pts[i];
        const dSq = (x - p[0]) * (x - p[0]) + (y - p[1]) * (y - p[1]);
        if (dSq < minSq) {
          minSq = dSq;
          bestIdx = i;
        }
        if (i === windowEnd) break;
        i = (i + 1) % N;
      }

      if (Math.sqrt(minSq) <= 90) {
        const pBest = pts[bestIdx];
        const pNext = pts[(bestIdx + 2) % N];
        const pPrev = pts[(bestIdx - 2 + N) % N];
        const theta = Math.atan2(pNext[1] - pPrev[1], pNext[0] - pPrev[0]);
        return { x: pBest[0], y: pBest[1], theta, idx: bestIdx, dist: Math.sqrt(minSq) };
      }
    }

    // 2. Global search: find absolute nearest point
    minSq = Infinity;
    for (let i = 0; i < N; i++) {
      const p = pts[i];
      const dSq = (x - p[0]) * (x - p[0]) + (y - p[1]) * (y - p[1]);
      if (dSq < minSq) {
        minSq = dSq;
        bestIdx = i;
      }
    }

    const pBest = pts[bestIdx];
    const pNext = pts[(bestIdx + 2) % N];
    const pPrev = pts[(bestIdx - 2 + N) % N];
    const theta = Math.atan2(pNext[1] - pPrev[1], pNext[0] - pPrev[0]);
    return { x: pBest[0], y: pBest[1], theta, idx: bestIdx, dist: Math.sqrt(minSq) };
  }

  initDOM() {
    this.dom = {
      wsIndicator: document.getElementById("ws-indicator"),
      wsStatusText: document.getElementById("ws-status-text"),
      streamFps: document.getElementById("stream-fps"),
      packetCounter: document.getElementById("packet-counter"),
      endpointInput: document.getElementById("endpoint-input"),
      btnConnect: document.getElementById("btn-connect"),
      btnDemoToggle: document.getElementById("btn-demo-toggle"),
      demoBtnLabel: document.getElementById("demo-btn-label"),
      raceClock: document.getElementById("race-clock"),
      activeKartsCount: document.getElementById("active-karts-count"),
      leaderLapCount: document.getElementById("leader-lap-count"),
      leaderboardContainer: document.getElementById("leaderboard-container"),
      carsLayer: document.getElementById("cars-layer"),
      trailsLayer: document.getElementById("motion-trails-layer"),
      liveRoad: document.getElementById("live-road"),
      liveRoadGlow: document.getElementById("live-road-glow"),
      centerlineLive: document.getElementById("track-centerline"),
      centerlinePointsLayer: document.getElementById("centerline-points-layer"),
      finishLineGroup: document.getElementById("finish-line-group"),
      trackSyncBadge: document.getElementById("track-sync-badge"),
      btnStartRace: document.getElementById("btn-start-race"),
      btnResetRace: document.getElementById("btn-reset-race"),
      targetLapsSelect: document.getElementById("target-laps-select"),
      raceStatusTag: document.getElementById("race-status-tag"),

      // Persistent Cards & Driver Inputs
      cardCar1: document.getElementById("card-car-1"),
      cardCar2: document.getElementById("card-car-2"),
      driverInput1: document.getElementById("driver-input-1"),
      driverInput2: document.getElementById("driver-input-2"),
      c1Rank: document.getElementById("c1-rank"),
      c2Rank: document.getElementById("c2-rank"),
      c1StatusWrap: document.getElementById("c1-status-wrap"),
      c2StatusWrap: document.getElementById("c2-status-wrap"),
      c1Bar: document.getElementById("c1-bar"),
      c2Bar: document.getElementById("c2-bar"),
      c1Lap: document.getElementById("c1-lap"),
      c2Lap: document.getElementById("c2-lap"),
      c1Prog: document.getElementById("c1-prog"),
      c2Prog: document.getElementById("c2-prog"),
      c1Speed: document.getElementById("c1-speed"),
      c2Speed: document.getElementById("c2-speed"),
      c1Gap: document.getElementById("c1-gap"),
      c2Gap: document.getElementById("c2-gap"),

      // Dual Telemetry Feeds Elements
      teleColRed: document.querySelector(".car-telemetry-col.col-red"),
      teleColBlue: document.querySelector(".car-telemetry-col.col-blue"),
      c1TeleName: document.getElementById("c1-tele-name"),
      c1TeleSpeed: document.getElementById("c1-tele-speed"),
      c1TeleKmh: document.getElementById("c1-tele-kmh"),
      c1TeleHeading: document.getElementById("c1-tele-heading"),
      c1TeleHeadingRad: document.getElementById("c1-tele-heading-rad"),
      c1TeleOmega: document.getElementById("c1-tele-omega"),
      c1TeleCoordsM: document.getElementById("c1-tele-coords-m"),
      c1TeleCoordsPx: document.getElementById("c1-tele-coords-px"),

      c2TeleName: document.getElementById("c2-tele-name"),
      c2TeleSpeed: document.getElementById("c2-tele-speed"),
      c2TeleKmh: document.getElementById("c2-tele-kmh"),
      c2TeleHeading: document.getElementById("c2-tele-heading"),
      c2TeleHeadingRad: document.getElementById("c2-tele-heading-rad"),
      c2TeleOmega: document.getElementById("c2-tele-omega"),
      c2TeleCoordsM: document.getElementById("c2-tele-coords-m"),
      c2TeleCoordsPx: document.getElementById("c2-tele-coords-px")
    };
  }

  initSVGPaths() {
    if (this.dom.liveRoad && TRACK_DATA.road_path) {
      this.dom.liveRoad.setAttribute("d", TRACK_DATA.road_path);
    }
    if (this.dom.liveRoadGlow && TRACK_DATA.road_path) {
      this.dom.liveRoadGlow.setAttribute("d", TRACK_DATA.road_path);
    }
    if (this.dom.centerlineLive && TRACK_DATA.centerline_path) {
      this.dom.centerlineLive.setAttribute("d", TRACK_DATA.centerline_path);
    }

    // Position Finish Line dynamically based on Waypoint 0
    if (this.dom.finishLineGroup) {
      let fx = 1446.0;
      let fy = 841.0;
      let angleDeg = 0.0;

      if (TRACK_DATA.finish_line && TRACK_DATA.finish_line.x != null) {
        fx = Number(TRACK_DATA.finish_line.x);
        fy = Number(TRACK_DATA.finish_line.y);
      } else if (this.centerlinePoints.length > 0) {
        fx = this.centerlinePoints[0][0];
        fy = this.centerlinePoints[0][1];
      }

      if (this.centerlinePoints.length >= 3) {
        const p0 = this.centerlinePoints[0];
        const p1 = this.centerlinePoints[1];
        const headingRad = Math.atan2(p1[1] - p0[1], p1[0] - p0[0]);
        // Perpendicular line angle
        angleDeg = Math.round(((headingRad + Math.PI / 2) * 180) / Math.PI);
      }

      this.dom.finishLineGroup.setAttribute("transform", `translate(${fx.toFixed(1)}, ${fy.toFixed(1)}) rotate(${angleDeg})`);
    }

    this.renderCenterlinePoints();
  }

  renderCenterlinePoints() {
    if (!this.dom.centerlinePointsLayer || !this.centerlinePoints) return;
    let html = "";
    const pts = this.centerlinePoints;
    const stride = 2; // Render distinct waypoint dots every 2nd point (~14-16px)

    pts.forEach((p, idx) => {
      if (idx !== 0 && idx % stride !== 0) return;
      const isFinish = (idx === 0);
      const r = isFinish ? "6.0" : "3.6";
      const fill = isFinish ? "#10B981" : "#EF4444";
      const stroke = isFinish ? "#FFFFFF" : "#FFFFFF";
      const strokeW = isFinish ? "1.8" : "0.9";
      const title = isFinish 
        ? `Start/Finish Waypoint #0: (${p[0].toFixed(1)}, ${p[1].toFixed(1)})` 
        : `Centerline Waypoint #${idx}: (${p[0].toFixed(1)}, ${p[1].toFixed(1)})`;
      html += `<circle cx="${p[0]}" cy="${p[1]}" r="${r}" fill="${fill}" stroke="${stroke}" stroke-width="${strokeW}" opacity="0.95" class="centerline-dot" id="cp-dot-${idx}"><title>${title}</title></circle>`;
    });

    this.dom.centerlinePointsLayer.innerHTML = html;
  }

  initEventListeners() {
    if (this.dom.btnConnect) {
      this.dom.btnConnect.addEventListener("click", () => {
        this.connectWebSocket(this.dom.endpointInput.value.trim());
      });
    }

    if (this.dom.endpointInput) {
      this.dom.endpointInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
          this.connectWebSocket(this.dom.endpointInput.value.trim());
        }
      });
    }

    if (this.dom.btnDemoToggle) {
      this.dom.btnDemoToggle.addEventListener("click", () => {
        this.toggleDemoMode();
      });
    }

    const btnSync = document.getElementById("btn-sync-track");
    if (btnSync) {
      btnSync.addEventListener("click", () => {
        btnSync.classList.add("active");
        this.loadLiveGeometry(true);
        setTimeout(() => btnSync.classList.remove("active"), 400);
      });
    }

    const btnCamOverlay = document.getElementById("btn-cam-overlay-toggle");
    if (btnCamOverlay) {
      btnCamOverlay.addEventListener("click", (e) => {
        const camBg = document.getElementById("camera-bg-image");
        if (camBg) {
          const isHidden = camBg.style.display === "none" || !camBg.style.display;
          camBg.setAttribute("href", "track_reference.png?t=" + Date.now());
          camBg.style.display = isHidden ? "block" : "none";
          e.target.classList.toggle("active", isHidden);
        }
      });
    }

    const btnCenterline = document.getElementById("btn-centerline-toggle");
    if (btnCenterline) {
      btnCenterline.addEventListener("click", (e) => {
        this.showCenterline = !this.showCenterline;
        e.target.classList.toggle("active", this.showCenterline);
        if (this.dom.centerlineLive) {
          this.dom.centerlineLive.style.display = this.showCenterline ? "block" : "none";
        }
      });
    }

    const btnPoints = document.getElementById("btn-points-toggle");
    if (btnPoints) {
      btnPoints.addEventListener("click", (e) => {
        this.showRedPoints = !this.showRedPoints;
        e.target.classList.toggle("active", this.showRedPoints);
        if (this.dom.centerlinePointsLayer) {
          this.dom.centerlinePointsLayer.style.display = this.showRedPoints ? "block" : "none";
        }
      });
    }

    const btnTags = document.getElementById("btn-tags-toggle");
    if (btnTags) {
      btnTags.addEventListener("click", (e) => {
        this.showTags = !this.showTags;
        e.target.classList.toggle("active", this.showTags);
        const tagsGroup = document.getElementById("aruco-tags-group");
        if (tagsGroup) {
          tagsGroup.style.display = this.showTags ? "block" : "none";
        }
      });
    }

    const btnTrails = document.getElementById("btn-trails-toggle");
    if (btnTrails) {
      btnTrails.addEventListener("click", (e) => {
        this.showTrails = !this.showTrails;
        e.target.classList.toggle("active", this.showTrails);
        if (this.dom.trailsLayer) {
          this.dom.trailsLayer.style.display = this.showTrails ? "block" : "none";
        }
      });
    }

    // Race Control Listeners
    if (this.dom.targetLapsSelect) {
      this.dom.targetLapsSelect.addEventListener("change", (e) => {
        this.targetLaps = parseInt(e.target.value) || 3;
        console.log(`[Race Control] Target laps set to: ${this.targetLaps}`);
        this.updateLeaderboardUI();
      });
    }

    if (this.dom.btnStartRace) {
      this.dom.btnStartRace.addEventListener("click", () => {
        this.handleStartRaceClick();
      });
    }

    if (this.dom.btnResetRace) {
      this.dom.btnResetRace.addEventListener("click", () => {
        this.resetRace();
      });
    }

    // Editable Driver Names Listeners (Permanent inputs, focus never lost)
    if (this.dom.driverInput1) {
      this.dom.driverInput1.value = this.cars["Car 1 Red"].playerName;
      this.dom.driverInput1.addEventListener("input", (e) => {
        this.updateDriverName("Car 1 Red", e.target.value);
      });
    }

    if (this.dom.driverInput2) {
      this.dom.driverInput2.value = this.cars["Car 2 Blue"].playerName;
      this.dom.driverInput2.addEventListener("input", (e) => {
        this.updateDriverName("Car 2 Blue", e.target.value);
      });
    }
  }

  // ================= RACE CONTROL ENGINE =================
  handleStartRaceClick() {
    if (this.raceState === "RACING") {
      // Manual stop
      this.raceState = "FINISHED";
      if (this.dom.raceStatusTag) {
        this.dom.raceStatusTag.textContent = "STOPPED";
        this.dom.raceStatusTag.style.background = "#F59E0B";
      }
      if (this.dom.btnStartRace) {
        this.dom.btnStartRace.textContent = "▶ START RACE";
        this.dom.btnStartRace.classList.remove("racing");
      }
    } else {
      // Start fresh race
      this.startRace();
    }
  }

  startRace() {
    if (this.dom.targetLapsSelect) {
      this.targetLaps = parseInt(this.dom.targetLapsSelect.value) || 3;
    }

    this.raceStartTime = Date.now();
    this.raceState = "RACING";
    this.raceElapsedSec = 0.0;

    // Reset both competitor cars
    for (const car of Object.values(this.cars)) {
      car.lap = 0;
      car.progress = 0.0;
      car.bestLapTime = null;
      car.lapStartTime = this.raceStartTime;
      car.finished = false;
      car.finishTimeSec = null;
      car.finishTimeStr = null;
      car.trail = [];
    }

    if (this.dom.btnStartRace) {
      this.dom.btnStartRace.textContent = "■ STOP RACE";
      this.dom.btnStartRace.classList.add("racing");
    }

    if (this.dom.raceStatusTag) {
      this.dom.raceStatusTag.textContent = "RACING";
      this.dom.raceStatusTag.style.background = "#10B981";
      this.dom.raceStatusTag.style.color = "#000000";
    }

    console.log(`[Race Control] RACE STARTED! Target Laps: ${this.targetLaps}`);
    this.updateLeaderboardUI();
  }

  resetRace() {
    this.raceState = "READY";
    this.raceStartTime = null;
    this.raceElapsedSec = 0.0;

    for (const car of Object.values(this.cars)) {
      car.lap = 0;
      car.progress = 0.0;
      car.bestLapTime = null;
      car.lapStartTime = Date.now();
      car.finished = false;
      car.finishTimeSec = null;
      car.finishTimeStr = null;
      car.trail = [];
    }

    if (this.dom.btnStartRace) {
      this.dom.btnStartRace.textContent = "▶ START RACE";
      this.dom.btnStartRace.classList.remove("racing");
    }

    if (this.dom.raceStatusTag) {
      this.dom.raceStatusTag.textContent = "READY";
      this.dom.raceStatusTag.style.background = "#DC2626";
      this.dom.raceStatusTag.style.color = "#FFFFFF";
    }

    if (this.dom.raceClock) {
      this.dom.raceClock.textContent = "00:00.000";
    }

    console.log("[Race Control] Race reset to READY.");
    this.updateLeaderboardUI();
  }

  updateDriverName(carName, newName) {
    if (this.cars[carName]) {
      const trimmed = newName.trim() || this.cars[carName].defaultPlayer;
      this.cars[carName].playerName = trimmed;
      localStorage.setItem(`smash_driver_${this.cars[carName].id}`, trimmed);
      if (carName === "Car 1 Red" && this.dom.c1TeleName) {
        this.dom.c1TeleName.textContent = trimmed;
      } else if (carName === "Car 2 Blue" && this.dom.c2TeleName) {
        this.dom.c2TeleName.textContent = trimmed;
      }
      console.log(`[Driver Name Updated] ${carName} -> ${trimmed}`);
    }
  }

  async saveRaceRecord(car) {
    try {
      const payload = {
        player_name: car.playerName,
        car_name: car.name,
        car_color: car.color,
        target_laps: this.targetLaps,
        total_time_sec: car.finishTimeSec,
        best_lap_sec: car.bestLapTime
      };

      const res = await fetch('/api/leaderboard', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      console.log(`[Leaderboard API] Saved finish record for ${car.playerName}:`, data);
    } catch (err) {
      console.warn("Could not save race record to API:", err);
    }

    // Check if both 2 competing cars have completed the race
    const competitors = Object.values(this.cars);
    const allFinished = competitors.every(c => c.finished || c.status === "NOT_DETECTED");
    if (allFinished) {
      this.raceState = "FINISHED";
      if (this.dom.raceStatusTag) {
        this.dom.raceStatusTag.textContent = "FINISHED";
        this.dom.raceStatusTag.style.background = "#FACC15";
        this.dom.raceStatusTag.style.color = "#000000";
      }
      if (this.dom.btnStartRace) {
        this.dom.btnStartRace.textContent = "▶ NEW RACE";
        this.dom.btnStartRace.classList.remove("racing");
      }
    }
  }

  updateSessionClock() {
    if (this.raceState === "RACING" && this.raceStartTime) {
      this.raceElapsedSec = (Date.now() - this.raceStartTime) / 1000;
      if (this.dom.raceClock) {
        this.dom.raceClock.textContent = this.formatTimeMs(this.raceElapsedSec);
      }
    }
  }

  connectWebSocket(url) {
    if (this.ws) {
      try { this.ws.close(); } catch (e) {}
    }

    this.updateWSStatus("CONNECTING...", "connecting");

    try {
      this.ws = new WebSocket(url);

      this.ws.onopen = () => {
        this.updateWSStatus("LIVE 60 FPS", "connected");
      };

      this.ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          this.handleTelemetryData(data);
        } catch (e) {
          // ignore non-json
        }
      };

      this.ws.onerror = () => {
        this.updateWSStatus("DISCONNECTED", "disconnected");
      };

      this.ws.onclose = () => {
        this.updateWSStatus("DISCONNECTED", "disconnected");
      };
    } catch (err) {
      this.updateWSStatus("OFFLINE", "disconnected");
    }
  }

  updateWSStatus(text, state) {
    if (this.dom.wsStatusText) this.dom.wsStatusText.textContent = text;
    if (this.dom.wsIndicator) this.dom.wsIndicator.className = "pulse-dot " + (state || "");
  }

  handleTelemetryData(data) {
    this.packetCount++;
    this.fpsCount++;
    if (this.dom.packetCounter) {
      this.dom.packetCounter.textContent = this.packetCount.toLocaleString();
    }

    if (this.demoMode) {
      this.toggleDemoMode();
    }

    if (data.car && this.cars[data.car]) {
      this.applyCarTelemetry(data.car, data);
    } else {
      for (const [key, val] of Object.entries(data)) {
        if (this.cars[key]) {
          this.applyCarTelemetry(key, val);
        }
      }
    }
  }

  applyCarTelemetry(carName, pkt) {
    const car = this.cars[carName];
    if (!car) return;

    car.status = "VISIBLE";
    car.speed = Number(pkt.speed || 0.0);
    car.omega = Number(pkt.omega || 0.0);
    car.x_m = Number(pkt.x_m || 0.0);
    car.y_m = Number(pkt.y_m || 0.0);

    const newLap = Number(pkt.lap || 0);

    // Lap crossing logic
    if (newLap > car.lap && !car.finished) {
      const now = Date.now();
      const lapTime = (now - car.lapStartTime) / 1000;
      if (!car.bestLapTime || lapTime < car.bestLapTime) {
        car.bestLapTime = lapTime;
      }
      car.lapStartTime = now;
      car.lap = newLap;

      // Check if target laps completed
      if (this.raceState === "RACING" && car.lap >= this.targetLaps) {
        car.finished = true;
        car.finishTimeSec = (now - this.raceStartTime) / 1000;
        car.finishTimeStr = this.formatTimeMs(car.finishTimeSec);
        this.saveRaceRecord(car);
      }
    }

    car.progress = Math.min(100.0, Math.max(0.0, Number(pkt.progress || 0.0)));

    if (pkt.x_px != null && pkt.y_px != null) {
      const rawX = Number(pkt.x_px);
      const rawY = Number(pkt.y_px);
      const snapped = this.snapToCenterline(rawX, rawY, car.centerlineIdx);

      car.target_x = Math.max(20, Math.min(1880, snapped.x));
      car.target_y = Math.max(20, Math.min(1080, snapped.y));
      car.target_theta = snapped.theta;
      car.centerlineIdx = snapped.idx;

      if (Math.hypot(car.target_x - car.x_px, car.target_y - car.y_px) > 130) {
        car.x_px = car.target_x;
        car.y_px = car.target_y;
        car.theta = car.target_theta;
        car.trail = [];
      }
    } else if (pkt.theta != null) {
      car.target_theta = Number(pkt.theta);
    }
    car.lastUpdate = Date.now();
  }

  // ================= 60 FPS RENDER LOOP =================
  renderLoop(now) {
    if (now - this.fpsLastTime >= 1000) {
      if (this.dom.streamFps) this.dom.streamFps.textContent = `${this.fpsCount} FPS`;
      this.fpsCount = 0;
      this.fpsLastTime = now;
    }

    const nowMs = Date.now();
    for (const car of Object.values(this.cars)) {
      const timeSinceUpdate = nowMs - car.lastUpdate;

      if (!this.demoMode) {
        if (timeSinceUpdate > 3000 && car.status !== "NOT_DETECTED") {
          car.status = "NOT_DETECTED";
          car.speed = 0.0;
        }
      }

      if (car.status !== "NOT_DETECTED" || this.demoMode) {
        const jumpDist = Math.hypot(car.target_x - car.x_px, car.target_y - car.y_px);
        if (jumpDist > 120) {
          car.x_px = car.target_x;
          car.y_px = car.target_y;
          car.trail = [];
        } else {
          car.x_px += (car.target_x - car.x_px) * 0.35;
          car.y_px += (car.target_y - car.y_px) * 0.35;
        }

        let diff = car.target_theta - car.theta;
        while (diff < -Math.PI) diff += Math.PI * 2;
        while (diff > Math.PI) diff -= Math.PI * 2;
        car.theta += diff * 0.32;

        if (this.showTrails && (car.status === "VISIBLE" || this.demoMode)) {
          car.trail.push({ x: car.x_px, y: car.y_px });
          if (car.trail.length > 22) car.trail.shift();
        }
      }
    }

    // Highlight nearest red dot for selected car
    if (this.dom.centerlinePointsLayer && this.showRedPoints) {
      const activeCar = this.cars[this.selectedCar];
      if (activeCar && activeCar.centerlineIdx !== undefined && activeCar.status !== "NOT_DETECTED") {
        if (this.lastHighlightedIdx !== activeCar.centerlineIdx) {
          if (this.lastHighlightedIdx != null) {
            const prevDot = document.getElementById(`cp-dot-${this.lastHighlightedIdx}`);
            if (prevDot) prevDot.classList.remove("active-nearest");
          }
          const currDot = document.getElementById(`cp-dot-${activeCar.centerlineIdx}`);
          if (currDot) currDot.classList.add("active-nearest");
          this.lastHighlightedIdx = activeCar.centerlineIdx;
        }
      }
    }

    this.renderSVGCars();
    this.updateLeaderboardUI();
    this.updateDeepGauges();

    requestAnimationFrame(this.renderLoop.bind(this));
  }

  renderSVGCars() {
    let carsHTML = "";
    let trailsHTML = "";

    for (const car of Object.values(this.cars)) {
      if (car.status === "NOT_DETECTED" && !this.demoMode) continue;

      const px = Math.round(car.x_px);
      const py = Math.round(car.y_px);
      const rotDeg = Math.round((car.theta * 180) / Math.PI);

      if (this.showTrails && car.trail.length > 1) {
        const pointsStr = car.trail.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");
        trailsHTML += `<polyline points="${pointsStr}" fill="none" stroke="${car.color}" stroke-width="3" stroke-linecap="round" opacity="0.3" stroke-dasharray="4 4"/>`;
      }

      // Formula Racing Car Model
      carsHTML += `
        <g class="kart-marker-group" transform="translate(${px}, ${py})" style="cursor: pointer;" onclick="window.app.selectCar('${car.name}')">
          <g transform="rotate(${rotDeg})" filter="url(#car-shadow)">
            <ellipse cx="-1" cy="0" rx="18" ry="11" fill="${car.color}" opacity="0.38" filter="url(#glow-cyan)"/>
            <polygon points="17,-4 54,-13 54,13 17,4" fill="url(#headlight-beam)" opacity="0.55"/>

            <!-- Front Left Tire -->
            <rect x="7" y="-14" width="10" height="4.5" rx="1.5" fill="#18181B" stroke="#27272A" stroke-width="0.8"/>
            <rect x="9" y="-12.8" width="6" height="2" rx="0.5" fill="#94A3B8"/>
            <!-- Front Right Tire -->
            <rect x="7" y="9.5" width="10" height="4.5" rx="1.5" fill="#18181B" stroke="#27272A" stroke-width="0.8"/>
            <rect x="9" y="10.8" width="6" height="2" rx="0.5" fill="#94A3B8"/>
            <!-- Rear Left Tire -->
            <rect x="-16" y="-15" width="11" height="5.5" rx="1.5" fill="#18181B" stroke="#27272A" stroke-width="0.8"/>
            <rect x="-14" y="-13.8" width="7" height="2.5" rx="0.5" fill="#CBD5E1"/>
            <!-- Rear Right Tire -->
            <rect x="-16" y="9.5" width="11" height="5.5" rx="1.5" fill="#18181B" stroke="#27272A" stroke-width="0.8"/>
            <rect x="-14" y="10.8" width="7" height="2.5" rx="0.5" fill="#CBD5E1"/>

            <!-- Aerodynamic Chassis -->
            <path d="M 18,0 L 11,-4.5 L 4,-6 L -10,-7.5 L -16,-6 L -17,0 L -16,6 L -10,7.5 L 4,6 L 11,4.5 Z" fill="${car.color}" stroke="#FFFFFF" stroke-width="1.2"/>

            <!-- Cockpit Canopy Glass -->
            <path d="M 4,0 L -1,-3 L -7,-3.5 L -11,-2 L -11,2 L -7,3.5 L -1,3 Z" fill="#020617" stroke="#38BDF8" stroke-width="0.8"/>
            <ellipse cx="-4" cy="0" rx="3" ry="1.8" fill="#F8FAFC" opacity="0.9"/>

            <!-- Rear High-Downforce Wing -->
            <rect x="-18" y="-12.5" width="4.5" height="25" rx="1" fill="#090D16" stroke="#475569" stroke-width="0.8"/>
            <!-- Front Nose Splitter -->
            <path d="M 17,-8 L 22,-9 L 22,9 L 17,8 Z" fill="#0F172A" stroke="#334155" stroke-width="0.7"/>

            <!-- Dual Headlights -->
            <circle cx="17" cy="-3.8" r="1.4" fill="#FFFFFF"/>
            <circle cx="17" cy="3.8" r="1.4" fill="#FFFFFF"/>
          </g>

          <!-- Floating Info Tag -->
          <g transform="translate(0, -22)">
            <rect x="-42" y="-9" width="84" height="18" rx="4" fill="#09101E" stroke="${car.color}" stroke-width="1.2" opacity="0.95"/>
            <text x="0" y="3.5" text-anchor="middle" fill="#FFFFFF" font-family="'JetBrains Mono', monospace" font-size="9" font-weight="bold">
              ${car.playerName} • L${car.lap}
            </text>
          </g>
        </g>
      `;
    }

    if (this.dom.trailsLayer) this.dom.trailsLayer.innerHTML = trailsHTML;
    if (this.dom.carsLayer) this.dom.carsLayer.innerHTML = carsHTML;
  }

  // ================= 2-CAR HEAD-TO-HEAD LEADERBOARD UI =================
  updateLeaderboardUI() {
    const car1 = this.cars["Car 1 Red"];
    const car2 = this.cars["Car 2 Blue"];
    if (!car1 || !car2) return;

    // Determine position ranking:
    // 1. Finished cars first (fastest time)
    // 2. Racing cars next (highest lap, then highest progress)
    let p1Car = car1;
    let p2Car = car2;

    if (car1.finished && car2.finished) {
      if (car2.finishTimeSec < car1.finishTimeSec) {
        p1Car = car2;
        p2Car = car1;
      }
    } else if (car2.finished) {
      p1Car = car2;
      p2Car = car1;
    } else if (car1.finished) {
      p1Car = car1;
      p2Car = car2;
    } else {
      if (car2.lap > car1.lap) {
        p1Car = car2;
        p2Car = car1;
      } else if (car2.lap === car1.lap && car2.progress > car1.progress) {
        p1Car = car2;
        p2Car = car1;
      }
    }

    const leader = p1Car;
    const chaser = p2Car;

    // Update target lap header in race control bar
    if (this.dom.leaderLapCount) {
      const maxLap = Math.max(car1.lap, car2.lap);
      this.dom.leaderLapCount.textContent = `Lap ${Math.min(maxLap, this.targetLaps)}/${this.targetLaps}`;
    }

    // Dynamic visual re-ordering without destroying DOM / inputs
    if (this.dom.cardCar1 && this.dom.cardCar2) {
      if (car1 === leader) {
        this.dom.cardCar1.style.order = "1";
        this.dom.cardCar2.style.order = "2";
        this.dom.cardCar1.classList.add("p1");
        this.dom.cardCar1.classList.remove("p2");
        this.dom.cardCar2.classList.add("p2");
        this.dom.cardCar2.classList.remove("p1");
        if (this.dom.c1Rank) { this.dom.c1Rank.textContent = "P1"; this.dom.c1Rank.className = "rank-badge gold"; }
        if (this.dom.c2Rank) { this.dom.c2Rank.textContent = "P2"; this.dom.c2Rank.className = "rank-badge silver"; }
      } else {
        this.dom.cardCar1.style.order = "2";
        this.dom.cardCar2.style.order = "1";
        this.dom.cardCar1.classList.add("p2");
        this.dom.cardCar1.classList.remove("p1");
        this.dom.cardCar2.classList.add("p1");
        this.dom.cardCar2.classList.remove("p2");
        if (this.dom.c1Rank) { this.dom.c1Rank.textContent = "P2"; this.dom.c1Rank.className = "rank-badge silver"; }
        if (this.dom.c2Rank) { this.dom.c2Rank.textContent = "P1"; this.dom.c2Rank.className = "rank-badge gold"; }
      }

      this.dom.cardCar1.classList.toggle("selected", this.selectedCar === "Car 1 Red");
      this.dom.cardCar2.classList.toggle("selected", this.selectedCar === "Car 2 Blue");
    }

    // Update Status Badges (Cleanly updating innerHTML of badge wrapper only)
    const updateBadge = (car, wrapEl) => {
      if (!wrapEl) return;
      if (car.finished) {
        wrapEl.innerHTML = `<span class="finish-pill">🏁 FINISHED: ${car.finishTimeStr}</span>`;
      } else if (this.raceState === "RACING") {
        wrapEl.innerHTML = `<span class="kart-status-badge visible">RACING (LAP ${car.lap + 1}/${this.targetLaps})</span>`;
      } else {
        wrapEl.innerHTML = `<span class="kart-status-badge not-detected">READY</span>`;
      }
    };
    updateBadge(car1, this.dom.c1StatusWrap);
    updateBadge(car2, this.dom.c2StatusWrap);

    // Update Progress Bars
    if (this.dom.c1Bar) this.dom.c1Bar.style.width = `${car1.progress.toFixed(1)}%`;
    if (this.dom.c2Bar) this.dom.c2Bar.style.width = `${car2.progress.toFixed(1)}%`;

    // Update Numerical Metrics
    if (this.dom.c1Lap) this.dom.c1Lap.textContent = `${Math.min(car1.lap, this.targetLaps)} / ${this.targetLaps}`;
    if (this.dom.c2Lap) this.dom.c2Lap.textContent = `${Math.min(car2.lap, this.targetLaps)} / ${this.targetLaps}`;
    if (this.dom.c1Prog) this.dom.c1Prog.textContent = `${car1.progress.toFixed(0)}%`;
    if (this.dom.c2Prog) this.dom.c2Prog.textContent = `${car2.progress.toFixed(0)}%`;
    if (this.dom.c1Speed) this.dom.c1Speed.innerHTML = `${car1.speed.toFixed(1)} <small>m/s</small>`;
    if (this.dom.c2Speed) this.dom.c2Speed.innerHTML = `${car2.speed.toFixed(1)} <small>m/s</small>`;

    // Update Head-to-Head Gap
    let gapStr = "LEADER";
    if (leader.finished && chaser.finished) {
      const diff = (chaser.finishTimeSec - leader.finishTimeSec).toFixed(3);
      gapStr = `+${diff}s`;
    } else if (leader.lap > chaser.lap) {
      const diffLaps = leader.lap - chaser.lap;
      gapStr = `+${diffLaps} LAP${diffLaps > 1 ? "S" : ""}`;
    } else {
      const diffProgress = leader.progress - chaser.progress;
      const approxGapSec = (diffProgress * 0.18).toFixed(1);
      gapStr = `+${Math.max(0, approxGapSec)}s`;
    }

    if (car1 === leader) {
      if (this.dom.c1Gap) { this.dom.c1Gap.textContent = "LEADER"; this.dom.c1Gap.style.color = "#FACC15"; }
      if (this.dom.c2Gap) { this.dom.c2Gap.textContent = gapStr; this.dom.c2Gap.style.color = "#94A3B8"; }
    } else {
      if (this.dom.c2Gap) { this.dom.c2Gap.textContent = "LEADER"; this.dom.c2Gap.style.color = "#FACC15"; }
      if (this.dom.c1Gap) { this.dom.c1Gap.textContent = gapStr; this.dom.c1Gap.style.color = "#94A3B8"; }
    }
  }

  selectCar(name) {
    if (this.cars[name]) {
      this.selectedCar = name;
      if (this.dom.teleColRed) {
        this.dom.teleColRed.classList.toggle("active-tele", name === "Car 1 Red");
      }
      if (this.dom.teleColBlue) {
        this.dom.teleColBlue.classList.toggle("active-tele", name === "Car 2 Blue");
      }
      if (this.dom.cardCar1) {
        this.dom.cardCar1.classList.toggle("selected", name === "Car 1 Red");
      }
      if (this.dom.cardCar2) {
        this.dom.cardCar2.classList.toggle("selected", name === "Car 2 Blue");
      }
    }
  }

  // ================= DUAL LIVE TELEMETRY FEEDS (BOTH CARS) =================
  updateDeepGauges() {
    const c1 = this.cars["Car 1 Red"];
    const c2 = this.cars["Car 2 Blue"];

    // Update Car 1 (Red) Live Telemetry Gauges
    if (c1) {
      if (this.dom.c1TeleName) this.dom.c1TeleName.textContent = c1.playerName;
      if (this.dom.c1TeleSpeed) this.dom.c1TeleSpeed.innerHTML = `${c1.speed.toFixed(2)} <small>m/s</small>`;
      if (this.dom.c1TeleKmh) {
        const kmh = (c1.speed * 3.6).toFixed(1);
        this.dom.c1TeleKmh.textContent = `${kmh} km/h`;
      }
      if (this.dom.c1TeleHeading) {
        const deg = Math.round((c1.theta * 180) / Math.PI);
        this.dom.c1TeleHeading.textContent = `${deg}°`;
      }
      if (this.dom.c1TeleHeadingRad) {
        this.dom.c1TeleHeadingRad.textContent = `${c1.theta.toFixed(2)} rad`;
      }
      if (this.dom.c1TeleOmega) {
        this.dom.c1TeleOmega.innerHTML = `${c1.omega.toFixed(2)} <small>r/s</small>`;
      }
      if (this.dom.c1TeleCoordsM) {
        this.dom.c1TeleCoordsM.innerHTML = `${c1.x_m.toFixed(2)}, ${c1.y_m.toFixed(2)} <small>m</small>`;
      }
      if (this.dom.c1TeleCoordsPx) {
        this.dom.c1TeleCoordsPx.textContent = `${Math.round(c1.x_px)}, ${Math.round(c1.y_px)} px`;
      }
    }

    // Update Car 2 (Blue) Live Telemetry Gauges
    if (c2) {
      if (this.dom.c2TeleName) this.dom.c2TeleName.textContent = c2.playerName;
      if (this.dom.c2TeleSpeed) this.dom.c2TeleSpeed.innerHTML = `${c2.speed.toFixed(2)} <small>m/s</small>`;
      if (this.dom.c2TeleKmh) {
        const kmh = (c2.speed * 3.6).toFixed(1);
        this.dom.c2TeleKmh.textContent = `${kmh} km/h`;
      }
      if (this.dom.c2TeleHeading) {
        const deg = Math.round((c2.theta * 180) / Math.PI);
        this.dom.c2TeleHeading.textContent = `${deg}°`;
      }
      if (this.dom.c2TeleHeadingRad) {
        this.dom.c2TeleHeadingRad.textContent = `${c2.theta.toFixed(2)} rad`;
      }
      if (this.dom.c2TeleOmega) {
        this.dom.c2TeleOmega.innerHTML = `${c2.omega.toFixed(2)} <small>r/s</small>`;
      }
      if (this.dom.c2TeleCoordsM) {
        this.dom.c2TeleCoordsM.innerHTML = `${c2.x_m.toFixed(2)}, ${c2.y_m.toFixed(2)} <small>m</small>`;
      }
      if (this.dom.c2TeleCoordsPx) {
        this.dom.c2TeleCoordsPx.textContent = `${Math.round(c2.x_px)}, ${Math.round(c2.y_px)} px`;
      }
    }
  }

  // ================= DEMO / SIMULATION MODE =================
  toggleDemoMode() {
    this.demoMode = !this.demoMode;
    if (this.dom.btnDemoToggle) this.dom.btnDemoToggle.classList.toggle("active", this.demoMode);
    if (this.dom.demoBtnLabel) this.dom.demoBtnLabel.textContent = this.demoMode ? "STOP SIMULATION" : "SIMULATE RACE";

    if (this.demoMode) {
      this.updateWSStatus("DEMO SIMULATION ACTIVE", "live");
      this.startRace();
      this.initDemoSimulation();
    } else {
      this.updateWSStatus("DISCONNECTED", "disconnected");
      this.resetRace();
    }
  }

  initDemoSimulation() {
    const waypoints = (this.centerlinePoints && this.centerlinePoints.length >= 6)
      ? this.centerlinePoints
      : [[400, 500], [900, 300], [1400, 500], [900, 700]];

    const W = waypoints.length;
    const simCars = [
      { name: "Car 1 Red", speedBase: 1.85, progIndex: 0, lap: 0 },
      { name: "Car 2 Blue", speedBase: 1.75, progIndex: Math.floor(W * 0.15), lap: 0 }
    ];

    const runSimStep = () => {
      if (!this.demoMode) return;

      for (const sim of simCars) {
        sim.progIndex = (sim.progIndex + 0.35 * sim.speedBase) % waypoints.length;
        const i1 = Math.floor(sim.progIndex);
        const i2 = (i1 + 1) % waypoints.length;
        const frac = sim.progIndex - i1;

        const p1 = waypoints[i1];
        const p2 = waypoints[i2];
        const x = p1[0] + (p2[0] - p1[0]) * frac;
        const y = p1[1] + (p2[1] - p1[1]) * frac;
        const theta = Math.atan2(p2[1] - p1[1], p2[0] - p1[0]);

        const progress = (sim.progIndex / waypoints.length) * 100.0;
        if (progress < 2.0 && sim.lastProgress > 95.0) {
          sim.lap++;
        }
        sim.lastProgress = progress;

        this.applyCarTelemetry(sim.name, {
          car: sim.name,
          x_px: x,
          y_px: y,
          x_m: Number((x * 0.3048 / 100).toFixed(2)),
          y_m: Number((y * 0.3048 / 100).toFixed(2)),
          theta: theta,
          speed: sim.speedBase + (Math.sin(sim.progIndex) * 0.3),
          omega: 0.05,
          status: "VISIBLE",
          progress: progress,
          lap: sim.lap
        });
      }

      this.packetCount += 2;
      this.fpsCount += 2;
      setTimeout(runSimStep, 33);
    };

    runSimStep();
  }
}

// Global bootstrap on DOM ready
document.addEventListener("DOMContentLoaded", () => {
  window.app = new LiveRaceRadarApp();
});
