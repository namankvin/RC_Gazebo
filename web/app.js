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

// Power-Up Inventory Definitions (Matching ESP-NOW Protocol)
const POWERUP_DEFS = {
  0: { id: 0, name: "EMPTY", icon: "⬛", class: "empty", desc: "No power-up" },
  1: { id: 1, name: "GREEN SHELL", icon: "🐢", class: "pow-green", desc: "Straight-line projectile" },
  2: { id: 2, name: "BLUE SHELL", icon: "💎", class: "pow-blue", desc: "Homing leader strike" },
  3: { id: 3, name: "STEERING LOCK", icon: "🔒", class: "pow-lock", desc: "Locks rival steering" },
  4: { id: 4, name: "SHIELD", icon: "🛡️", class: "pow-shield", desc: "Blocks incoming attacks" }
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
        powerup: 0,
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

      // Power-Up UI Elements
      c1PowerupSlot: document.getElementById("c1-powerup-slot"),
      c1PowIcon: document.getElementById("c1-pow-icon"),
      c1PowName: document.getElementById("c1-pow-name"),
      c2PowerupSlot: document.getElementById("c2-powerup-slot"),
      c2PowIcon: document.getElementById("c2-pow-icon"),
      c2PowName: document.getElementById("c2-pow-name"),

      // Map Top HUD Leaderboard Elements
      hudCardP1: document.getElementById("hud-card-p1"),
      hudP1Dot: document.getElementById("hud-p1-dot"),
      hudP1Name: document.getElementById("hud-p1-name"),
      hudP1Sub: document.getElementById("hud-p1-sub"),
      hudP1PowBadge: document.getElementById("hud-p1-pow-badge"),
      hudP1PowIcon: document.getElementById("hud-p1-pow-icon"),
      hudP1PowName: document.getElementById("hud-p1-pow-name"),
      hudP1Gap: document.getElementById("hud-p1-gap"),
      hudP1Speed: document.getElementById("hud-p1-speed"),

      hudCardP2: document.getElementById("hud-card-p2"),
      hudP2Dot: document.getElementById("hud-p2-dot"),
      hudP2Name: document.getElementById("hud-p2-name"),
      hudP2Sub: document.getElementById("hud-p2-sub"),
      hudP2PowBadge: document.getElementById("hud-p2-pow-badge"),
      hudP2PowIcon: document.getElementById("hud-p2-pow-icon"),
      hudP2PowName: document.getElementById("hud-p2-pow-name"),
      hudP2Gap: document.getElementById("hud-p2-gap"),
      hudP2Speed: document.getElementById("hud-p2-speed"),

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
      const r = isFinish ? "8.0" : "4.5";
      const fill = isFinish ? "#00FF66" : "#FF0033";
      const stroke = isFinish ? "#000000" : "#FFFFFF";
      const strokeW = isFinish ? "2.5" : "1.2";
      const title = isFinish 
        ? `Start/Finish Waypoint #0: (${p[0].toFixed(1)}, ${p[1].toFixed(1)})` 
        : `Centerline Waypoint #${idx}: (${p[0].toFixed(1)}, ${p[1].toFixed(1)})`;
      html += `<circle cx="${p[0]}" cy="${p[1]}" r="${r}" fill="${fill}" stroke="${stroke}" stroke-width="${strokeW}" opacity="1.0" class="centerline-dot" id="cp-dot-${idx}"><title>${title}</title></circle>`;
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
      const onDriver1Change = (e) => this.updateDriverName("Car 1 Red", e.target.value);
      this.dom.driverInput1.addEventListener("input", onDriver1Change);
      this.dom.driverInput1.addEventListener("change", onDriver1Change);
      this.dom.driverInput1.addEventListener("blur", onDriver1Change);
    }

    if (this.dom.driverInput2) {
      this.dom.driverInput2.value = this.cars["Car 2 Blue"].playerName;
      const onDriver2Change = (e) => this.updateDriverName("Car 2 Blue", e.target.value);
      this.dom.driverInput2.addEventListener("input", onDriver2Change);
      this.dom.driverInput2.addEventListener("change", onDriver2Change);
      this.dom.driverInput2.addEventListener("blur", onDriver2Change);
    }
  }

  // ================= RACE CONTROL ENGINE =================
  handleStartRaceClick() {
    if (this.raceState === "RACING") {
      // Manual stop: record elapsed race times for any cars that had completed laps
      this.raceState = "FINISHED";
      for (const car of Object.values(this.cars)) {
        if (!car.finished && car.lap > 0 && !car.saved) {
          car.finished = true;
          car.finishTimeSec = this.raceElapsedSec;
          car.finishTimeStr = this.formatTimeMs(car.finishTimeSec);
          this.saveRaceRecord(car);
        }
      }
      if (this.dom.raceStatusTag) {
        this.dom.raceStatusTag.textContent = "STOPPED";
        this.dom.raceStatusTag.style.background = "#F59E0B";
        this.dom.raceStatusTag.style.color = "#000000";
      }
      if (this.dom.btnStartRace) {
        this.dom.btnStartRace.textContent = "▶ NEW RACE";
        this.dom.btnStartRace.classList.remove("racing");
      }
    } else {
      // Start fresh race (clean transition from READY, STOPPED, or FINISHED)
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

    // Reset both competitor cars with baseline raw lap from tracking camera
    for (const car of Object.values(this.cars)) {
      // Establish baseline raw lap so continuous camera tracker lap counts don't jump
      car.baseRawLap = car.lastRawLap !== undefined ? car.lastRawLap : null;
      car.lap = 0;
      car.progress = 0.0;
      car.bestLapTime = null;
      car.lapStartTime = this.raceStartTime;
      car.finished = false;
      car.finishTimeSec = null;
      car.finishTimeStr = null;
      car.saved = false;
      car.powerup = 0;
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

    if (this.dom.raceClock) {
      this.dom.raceClock.textContent = "00:00.000";
    }

    if (this.demoMode) {
      this.initDemoSimulation();
    }

    console.log(`[Race Control] Fresh Heat Started! Target Laps: ${this.targetLaps}`);
    this.updateLeaderboardUI();
  }

  async resetRace() {
    // 1. Before wiping, save any unsaved race progress if cars completed laps or if race was active
    for (const car of Object.values(this.cars)) {
      if (!car.saved && (car.finished || (this.raceElapsedSec > 1.0 && car.lap > 0))) {
        if (!car.finishTimeSec) {
          car.finishTimeSec = this.raceElapsedSec;
          car.finishTimeStr = this.formatTimeMs(car.finishTimeSec);
        }
        await this.saveRaceRecord(car);
      }
    }

    // 2. Reset Race State
    this.raceState = "READY";
    this.raceStartTime = null;
    this.raceElapsedSec = 0.0;

    // 3. Reset all car fields
    for (const car of Object.values(this.cars)) {
      car.lap = 0;
      car.progress = 0.0;
      car.speed = 0.0;
      car.omega = 0.0;
      car.bestLapTime = null;
      car.lapStartTime = null;
      car.finished = false;
      car.finishTimeSec = null;
      car.finishTimeStr = null;
      car.saved = false;
      car.powerup = 0;
      car.trail = [];
      car.baseRawLap = null; // Sync fresh on next race
    }

    // 4. Reset Driver Names back to default Player 1 / Player 2
    this.updateDriverName("Car 1 Red", "Player 1");
    this.updateDriverName("Car 2 Blue", "Player 2");
    if (this.dom.driverInput1) this.dom.driverInput1.value = "Player 1";
    if (this.dom.driverInput2) this.dom.driverInput2.value = "Player 2";
    try {
      localStorage.setItem("smash_driver_1", "Player 1");
      localStorage.setItem("smash_driver_2", "Player 2");
    } catch (e) {}

    if (this.dom.c1TeleName) this.dom.c1TeleName.textContent = "Player 1";
    if (this.dom.c2TeleName) this.dom.c2TeleName.textContent = "Player 2";
    if (this.dom.hudP1Name) this.dom.hudP1Name.textContent = "PLAYER 1";
    if (this.dom.hudP2Name) this.dom.hudP2Name.textContent = "PLAYER 2";

    // 5. Reset UI Controls & Clocks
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

    // 6. Reset simulation if demo mode active
    if (this.demoMode) {
      this.initDemoSimulation();
    }

    console.log("[Race Control] Race reset to READY. All fields and names restored to defaults.");
    this.updateLeaderboardUI();
  }

  updateDriverName(carName, newName) {
    if (this.cars[carName]) {
      const trimmed = (newName || "").trim();
      const finalName = trimmed.length > 0 ? trimmed : this.cars[carName].defaultPlayer;
      this.cars[carName].playerName = finalName;
      try {
        localStorage.setItem(`smash_driver_${this.cars[carName].id}`, finalName);
      } catch (err) {
        console.warn("Could not save driver name to localStorage:", err);
      }
      if (carName === "Car 1 Red" && this.dom.c1TeleName) {
        this.dom.c1TeleName.textContent = finalName;
      } else if (carName === "Car 2 Blue" && this.dom.c2TeleName) {
        this.dom.c2TeleName.textContent = finalName;
      }
      this.updateLeaderboardUI();
      console.log(`[Driver Name Updated] ${carName} -> ${finalName}`);
    }
  }

  async saveRaceRecord(car) {
    if (car.saved) return;
    car.saved = true;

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

    // Check if both competing cars have finished
    const competitors = Object.values(this.cars);
    const allFinished = competitors.every(c => c.finished);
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

    const rawLap = Number(pkt.lap || 0);
    car.lastRawLap = rawLap;

    // Lap counting relative to race start
    if (this.raceState === "RACING") {
      if (car.baseRawLap === null || car.baseRawLap === undefined) {
        car.baseRawLap = rawLap;
      }
      const raceLap = Math.max(0, rawLap - car.baseRawLap);

      // Lap crossing logic
      if (raceLap > car.lap && !car.finished) {
        const now = Date.now();
        const lapTime = (now - car.lapStartTime) / 1000;
        if (!car.bestLapTime || lapTime < car.bestLapTime) {
          car.bestLapTime = lapTime;
        }
        car.lapStartTime = now;
        car.lap = raceLap;

        // Check if target laps completed
        if (car.lap >= this.targetLaps) {
          car.finished = true;
          car.finishTimeSec = (now - this.raceStartTime) / 1000;
          car.finishTimeStr = this.formatTimeMs(car.finishTimeSec);
          this.saveRaceRecord(car);
        }
      }
    } else if (!car.finished) {
      car.lap = 0;
    }

    car.progress = Math.min(100.0, Math.max(0.0, Number(pkt.progress || 0.0)));

    if (pkt.powerup !== undefined) {
      car.powerup = parseInt(pkt.powerup) || 0;
    }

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

    try {
      this.renderSVGCars();
      this.updateLeaderboardUI();
      this.updateDeepGauges();
    } catch (err) {
      console.error("[RenderLoop Error]", err);
    }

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
        // Blazing high-contrast trail
        trailsHTML += `<polyline points="${pointsStr}" fill="none" stroke="${car.color}" stroke-width="6" stroke-linecap="round" opacity="0.85" stroke-dasharray="6 4"/>`;
      }

      // Formula Racing Car Model (High-Visibility Daylight Projector Mode)
      // Car is enlarged with double stroke and beacon rings for instant visibility from 30ft away
      carsHTML += `
        <g class="kart-marker-group" transform="translate(${px}, ${py})" style="cursor: pointer;" onclick="window.app.selectCar('${car.name}')">
          <!-- High-Visibility Daylight Projector Halo Beacon -->
          <circle cx="0" cy="0" r="32" fill="${car.color}" opacity="0.3" filter="url(#car-beacon-glow)"/>
          <circle cx="0" cy="0" r="24" fill="none" stroke="${car.color}" stroke-width="2.5" opacity="0.8" stroke-dasharray="6 4"/>

          <g transform="rotate(${rotDeg})" filter="url(#car-shadow)">
            <!-- Headlight projection beam -->
            <polygon points="18,-6 65,-18 65,18 18,6" fill="${car.color}" opacity="0.45"/>

            <!-- Front Left Tire (Black with white rim) -->
            <rect x="8" y="-16" width="12" height="6" rx="2" fill="#000000" stroke="#FFFFFF" stroke-width="1.2"/>
            <!-- Front Right Tire -->
            <rect x="8" y="10" width="12" height="6" rx="2" fill="#000000" stroke="#FFFFFF" stroke-width="1.2"/>
            <!-- Rear Left Tire -->
            <rect x="-18" y="-17" width="14" height="7" rx="2" fill="#000000" stroke="#FFFFFF" stroke-width="1.2"/>
            <!-- Rear Right Tire -->
            <rect x="-18" y="10" width="14" height="7" rx="2" fill="#000000" stroke="#FFFFFF" stroke-width="1.2"/>

            <!-- Bold Aerodynamic Chassis with Double Stroke (Black & White) for Max Daylight Contrast -->
            <path d="M 22,0 L 14,-6 L 5,-8 L -12,-9.5 L -20,-7.5 L -21,0 L -20,7.5 L -12,9.5 L 5,8 L 14,6 Z" 
                  fill="${car.color}" stroke="#000000" stroke-width="3.5"/>
            <path d="M 20,0 L 13,-5 L 5,-7 L -10,-8.5 L -18,-6.5 L -19,0 L -18,6.5 L -10,8.5 L 5,7 L 13,5 Z" 
                  fill="${car.color}" stroke="#FFFFFF" stroke-width="1.8"/>

            <!-- Cockpit Canopy Glass -->
            <path d="M 5,0 L -2,-4 L -9,-4.5 L -14,-2.5 L -14,2.5 L -9,4.5 L -2,4 Z" fill="#000000" stroke="#FFFFFF" stroke-width="1.5"/>
            <ellipse cx="-5" cy="0" rx="4" ry="2.2" fill="#FFFFFF" opacity="0.95"/>

            <!-- Rear High-Downforce Wing -->
            <rect x="-22" y="-15" width="5.5" height="30" rx="1.5" fill="#000000" stroke="#FFFFFF" stroke-width="1.2"/>
            <!-- Front Nose Splitter -->
            <path d="M 21,-10 L 27,-11 L 27,11 L 21,10 Z" fill="#000000" stroke="#FFFFFF" stroke-width="1"/>

            <!-- Blazing Dual Headlights -->
            <circle cx="21" cy="-4.5" r="2.2" fill="#FFFFFF" stroke="#000000" stroke-width="0.8"/>
            <circle cx="21" cy="4.5" r="2.2" fill="#FFFFFF" stroke="#000000" stroke-width="0.8"/>
          </g>

          <!-- Floating High-Contrast Driver Name Tag -->
          <g transform="translate(0, -28)">
            <rect x="-50" y="-11" width="100" height="22" rx="5" fill="#000000" stroke="${car.color}" stroke-width="2.5"/>
            <text x="0" y="4" text-anchor="middle" fill="#FFFFFF" font-family="'JetBrains Mono', monospace" font-size="11" font-weight="900">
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

    // ----------------------------------------------------
    // 1. Right Sidebar Cards (Fixed Order: Car 1 Red always top, Car 2 Blue always second)
    // Never change position in the sidebar, so driver name inputs stay firmly in place!
    // ----------------------------------------------------
    if (this.dom.cardCar1 && this.dom.cardCar2) {
      this.dom.cardCar1.style.order = "1";
      this.dom.cardCar2.style.order = "2";

      const c1IsLeader = (car1 === leader);
      this.dom.cardCar1.classList.toggle("p1", c1IsLeader);
      this.dom.cardCar1.classList.toggle("p2", !c1IsLeader);
      this.dom.cardCar2.classList.toggle("p1", !c1IsLeader);
      this.dom.cardCar2.classList.toggle("p2", c1IsLeader);

      if (this.dom.c1Rank) {
        this.dom.c1Rank.textContent = c1IsLeader ? "P1" : "P2";
        this.dom.c1Rank.className = `rank-badge ${c1IsLeader ? "gold" : "silver"}`;
      }
      if (this.dom.c2Rank) {
        this.dom.c2Rank.textContent = c1IsLeader ? "P2" : "P1";
        this.dom.c2Rank.className = `rank-badge ${c1IsLeader ? "silver" : "gold"}`;
      }

      this.dom.cardCar1.classList.toggle("selected", this.selectedCar === "Car 1 Red");
      this.dom.cardCar2.classList.toggle("selected", this.selectedCar === "Car 2 Blue");
    }

    // Compute Head-to-Head Gap for HUD and Sidebar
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

    // ----------------------------------------------------
    // 2. High-Visibility Map HUD Leaderboard (Above Map)
    // Box 1 = Always whoever is in Position 1 (Leader)
    // Box 2 = Always whoever is in Position 2 (Chaser)
    // ----------------------------------------------------
    const updateHudBox = (car, gapText, isP1) => {
      const dotEl = isP1 ? this.dom.hudP1Dot : this.dom.hudP2Dot;
      const nameEl = isP1 ? this.dom.hudP1Name : this.dom.hudP2Name;
      const subEl = isP1 ? this.dom.hudP1Sub : this.dom.hudP2Sub;
      const badgeEl = isP1 ? this.dom.hudP1PowBadge : this.dom.hudP2PowBadge;
      const iconEl = isP1 ? this.dom.hudP1PowIcon : this.dom.hudP2PowIcon;
      const powNameEl = isP1 ? this.dom.hudP1PowName : this.dom.hudP2PowName;
      const gapEl = isP1 ? this.dom.hudP1Gap : this.dom.hudP2Gap;
      const speedEl = isP1 ? this.dom.hudP1Speed : this.dom.hudP2Speed;

      if (dotEl) dotEl.style.background = car.color;
      if (nameEl) nameEl.textContent = car.playerName;
      if (subEl) subEl.textContent = `${car.name.toUpperCase()} • LAP ${Math.min(car.lap, this.targetLaps)}/${this.targetLaps}`;
      if (gapEl) {
        gapEl.textContent = gapText;
        gapEl.style.color = isP1 ? "#000000" : "#475569";
        gapEl.style.background = isP1 ? "#FFCC00" : "#F1F5F9";
      }
      if (speedEl) speedEl.textContent = `${car.speed.toFixed(1)} m/s`;

      if (badgeEl && iconEl && powNameEl) {
        const powId = car.powerup || 0;
        const def = POWERUP_DEFS[powId] || POWERUP_DEFS[0];
        iconEl.textContent = def.icon;
        powNameEl.textContent = def.name;
        badgeEl.className = `hud-powerup-badge ${def.class}`;
      }
    };

    updateHudBox(leader, "LEADER", true);
    updateHudBox(chaser, gapStr, false);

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

    // Update Power-Up Inventory Display
    const updatePowerupUI = (car, slotEl, iconEl, nameEl) => {
      if (!slotEl || !iconEl || !nameEl) return;
      const powId = car.powerup || 0;
      const def = POWERUP_DEFS[powId] || POWERUP_DEFS[0];

      iconEl.textContent = def.icon;
      nameEl.textContent = def.name;
      slotEl.className = `powerup-slot ${def.class}`;
      slotEl.title = `${def.name}: ${def.desc}`;
    };
    updatePowerupUI(car1, this.dom.c1PowerupSlot, this.dom.c1PowIcon, this.dom.c1PowName);
    updatePowerupUI(car2, this.dom.c2PowerupSlot, this.dom.c2PowIcon, this.dom.c2PowName);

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

    // Update Sidebar Gap Tags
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
    if (this.demoTimeoutId) {
      clearTimeout(this.demoTimeoutId);
      this.demoTimeoutId = null;
    }
    const waypoints = (this.centerlinePoints && this.centerlinePoints.length >= 6)
      ? this.centerlinePoints
      : [[400, 500], [900, 300], [1400, 500], [900, 700]];

    const W = waypoints.length;
    const simCars = [
      { name: "Car 1 Red", speedBase: 1.85, progIndex: 0, lap: 0, lastProgress: 0.0 },
      { name: "Car 2 Blue", speedBase: 1.75, progIndex: Math.floor(W * 0.15), lap: 0, lastProgress: 0.0 }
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

        let simPowerup = 0;
        if (progress >= 30.0 && progress < 70.0) {
          simPowerup = (sim.name === "Car 1 Red") ? 1 : 2; // Green shell or Blue shell
        } else if (progress >= 70.0) {
          simPowerup = (sim.name === "Car 1 Red") ? 4 : 3; // Shield or Steering lock
        }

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
          lap: sim.lap,
          powerup: simPowerup
        });
      }

      this.packetCount += 2;
      this.fpsCount += 2;
      this.demoTimeoutId = setTimeout(runSimStep, 33);
    };

    runSimStep();
  }
}

// Global bootstrap on DOM ready
document.addEventListener("DOMContentLoaded", () => {
  window.app = new LiveRaceRadarApp();
});
