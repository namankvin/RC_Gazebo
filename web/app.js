/**
 * SMASHKARTS LIVE FULL-TRACK RACING RADAR & LEADERBOARD
 * High-performance 60 FPS Real-Time Telemetry & Dynamic Calibration Sync
 */

// Track Geometry loaded and updated dynamically from track/track_geometry.json
let TRACK_DATA = {
  road_path: "",
  centerline_path: "",
  finish_line: { x: 1446.0, y: 841.0 }
};

// Initial Definitions for the 3 Competitor Cars
const CAR_DEFS = {
  "Car 1 Red": { id: 1, name: "Car 1 Red", short: "RED", color: "#EF4444", glow: "rgba(239,68,68,0.7)" },
  "Car 2 Blue": { id: 2, name: "Car 2 Blue", short: "BLU", color: "#3B82F6", glow: "rgba(59,130,246,0.7)" },
  "Car 3 Orange": { id: 3, name: "Car 3 Orange", short: "ORN", color: "#FF7300", glow: "rgba(255,115,0,0.7)" },
  "Car 3 Green": { id: 3, name: "Car 3 Orange", short: "ORN", color: "#FF7300", glow: "rgba(255,115,0,0.7)" }
};

class LiveRaceRadarApp {
  constructor() {
    this.ws = null;
    this.packetCount = 0;
    this.fpsCount = 0;
    this.fpsLastTime = performance.now();
    this.sessionStartTime = Date.now();
    this.selectedCar = "Car 1 Red";

    this.showCenterline = true;
    this.showRedPoints = true;
    this.showTags = true;
    this.showTrails = true;
    this.demoMode = false;
    this.demoAnimFrame = null;
    this.lastHighlightedIdx = null;

    this.lastGeometryJSON = "";
    this.centerlinePoints = [];

    // Active car states with interpolation buffers
    this.cars = {};
    for (const [name, def] of Object.entries(CAR_DEFS)) {
      this.cars[name] = {
        ...def,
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

    // Session Clock Timer
    setInterval(this.updateSessionClock.bind(this), 100);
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

    // 1. Local temporal window search (smooth continuous forward progress)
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

    // 2. Global search: find absolute nearest point across entire circuit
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
      telemetryCarBadge: document.getElementById("telemetry-car-badge"),
      gSpeed: document.getElementById("g-speed"),
      gSpeedKmh: document.getElementById("g-speed-kmh"),
      gHeading: document.getElementById("g-heading"),
      gHeadingRad: document.getElementById("g-heading-rad"),
      gOmega: document.getElementById("g-omega"),
      gCoordsM: document.getElementById("g-coords-m"),
      gCoordsPx: document.getElementById("g-coords-px"),
      liveRoad: document.getElementById("live-road"),
      centerlineLive: document.getElementById("track-centerline"),
      centerlinePointsLayer: document.getElementById("centerline-points-layer"),
      finishLineGroup: document.getElementById("finish-line-group"),
      trackSyncBadge: document.getElementById("track-sync-badge")
    };
  }

  initSVGPaths() {
    if (this.dom.liveRoad && TRACK_DATA.road_path) {
      this.dom.liveRoad.setAttribute("d", TRACK_DATA.road_path);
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
        if (!this.showTrails && this.dom.trailsLayer) {
          this.dom.trailsLayer.innerHTML = "";
        }
      });
    }
  }

  // ================= WEBSOCKET & TELEMETRY =================
  connectWebSocket(url) {
    if (this.demoMode) this.toggleDemoMode();
    if (this.ws) {
      try { this.ws.close(); } catch (e) {}
    }

    let wsUrl = url;
    if (wsUrl.startsWith("http://")) wsUrl = "ws://" + wsUrl.substring(7);
    if (wsUrl.startsWith("https://")) wsUrl = "wss://" + wsUrl.substring(8);
    if (!wsUrl.startsWith("ws://") && !wsUrl.startsWith("wss://")) {
      wsUrl = "ws://" + wsUrl;
    }

    this.updateWSStatus("CONNECTING...", "connecting");

    try {
      this.ws = new WebSocket(wsUrl);

      this.ws.onopen = () => {
        this.updateWSStatus("WS CONNECTED (0ms)", "live");
        this.loadLiveGeometry(true);
      };

      this.ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          this.handleTelemetryData(data);
        } catch (err) {
          console.warn("JSON parse error:", err);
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
    if (newLap > car.lap) {
      const now = Date.now();
      const lapTime = (now - car.lapStartTime) / 1000;
      if (!car.bestLapTime || lapTime < car.bestLapTime) {
        car.bestLapTime = lapTime;
      }
      car.lapStartTime = now;
      car.lap = newLap;
    }
    car.progress = Math.min(100.0, Math.max(0.0, Number(pkt.progress || 0.0)));

    if (pkt.x_px != null && pkt.y_px != null) {
      const rawX = Number(pkt.x_px);
      const rawY = Number(pkt.y_px);
      const snapped = this.snapToCenterline(rawX, rawY, car.centerlineIdx);

      car.target_x = Math.max(20, Math.min(1780, snapped.x));
      car.target_y = Math.max(20, Math.min(980, snapped.y));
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
            <rect x="-18" y="-15" width="13" height="5.5" rx="1.8" fill="#18181B" stroke="#27272A" stroke-width="0.8"/>
            <rect x="-15" y="-13.8" width="7" height="3" rx="0.5" fill="#94A3B8"/>
            <!-- Rear Right Tire -->
            <rect x="-18" y="9.5" width="13" height="5.5" rx="1.8" fill="#18181B" stroke="#27272A" stroke-width="0.8"/>
            <rect x="-15" y="10.8" width="7" height="3" rx="0.5" fill="#94A3B8"/>

            <!-- Front Splitter Wing -->
            <rect x="14" y="-13" width="3.5" height="26" rx="1" fill="#090D16" stroke="#334155" stroke-width="0.8"/>

            <!-- Sculpted Body Shell -->
            <path d="M 20,0 L 14,-4.5 L 5,-6.5 L -8,-7.5 L -18,-6.5 L -18,6.5 L -8,7.5 L 5,6.5 L 14,4.5 Z" fill="${car.color}" stroke="#FFFFFF" stroke-width="1.3"/>
            <path d="M 19,0 L 13,-1.2 L -17,-1.5 L -17,1.5 L 13,1.2 Z" fill="#FFFFFF" opacity="0.45"/>

            <!-- Cockpit & Driver Helmet -->
            <ellipse cx="-2" cy="0" rx="7" ry="4" fill="#050811" stroke="#334155" stroke-width="1"/>
            <circle cx="-1.5" cy="0" r="3.2" fill="#FFFFFF" stroke="#0F172A" stroke-width="0.8"/>
            <path d="M -0.5,-2 L 1.6,-1.2 L 1.6,1.2 L -0.5,2 Z" fill="#0284C7"/>

            <!-- Car Number -->
            <circle cx="9.5" cy="0" r="3.6" fill="#090D16" stroke="#FFFFFF" stroke-width="0.8"/>
            <text x="9.5" y="2.7" font-family="'JetBrains Mono', monospace" font-size="7" font-weight="900" text-anchor="middle" fill="#FFFFFF">${car.id}</text>

            <!-- Rear High-Downforce Wing -->
            <rect x="-23" y="-13.5" width="4.5" height="27" rx="1" fill="#090D16" stroke="${car.color}" stroke-width="1.2"/>
            <circle cx="16" cy="-2.8" r="1.3" fill="#FFFFFF"/>
            <circle cx="16" cy="2.8" r="1.3" fill="#FFFFFF"/>
          </g>

          <!-- Car Label Tag -->
          ${this.showTags ? `
            <g transform="translate(24, -22)">
              <rect x="0" y="-12" width="108" height="25" rx="5" fill="#09101C" stroke="${car.color}" stroke-width="1.4" opacity="0.95"/>
              <text x="7" y="2" font-family="'Chakra Petch', sans-serif" font-size="9.5" font-weight="700" fill="#FFFFFF">${car.name}</text>
              <text x="7" y="11" font-family="'JetBrains Mono', monospace" font-size="7.5" font-weight="600" fill="#00E5FF">${car.speed.toFixed(1)}m/s • ${car.progress.toFixed(0)}%</text>
            </g>
          ` : ""}
        </g>
      `;
    }

    if (this.dom.trailsLayer) this.dom.trailsLayer.innerHTML = trailsHTML;
    if (this.dom.carsLayer) this.dom.carsLayer.innerHTML = carsHTML;
  }

  // ================= LEADERBOARD UI =================
  updateLeaderboardUI() {
    const sorted = Object.values(this.cars).sort((a, b) => {
      if (b.lap !== a.lap) return b.lap - a.lap;
      return b.progress - a.progress;
    });

    const leader = sorted[0];
    if (this.dom.leaderLapCount) {
      this.dom.leaderLapCount.textContent = `L${leader ? leader.lap : 1}`;
    }

    const activeCount = sorted.filter((c) => c.status !== "NOT_DETECTED" || this.demoMode).length;
    if (this.dom.activeKartsCount) {
      this.dom.activeKartsCount.textContent = `${activeCount} / 3`;
    }

    let html = "";
    sorted.forEach((car, index) => {
      const pos = index + 1;
      const rankClass = pos === 1 ? "gold" : pos === 2 ? "silver" : "bronze";
      const cardRankClass = pos === 1 ? "p1" : pos === 2 ? "p2" : "p3";

      let statusClass = "visible";
      let statusLabel = "RACING";
      if (car.status === "NOT_DETECTED" && !this.demoMode) {
        statusClass = "not-detected";
        statusLabel = "STANDBY";
      }

      let gapStr = "LEADER";
      if (pos > 1) {
        if (leader.lap > car.lap) {
          const diffLaps = leader.lap - car.lap;
          gapStr = `+${diffLaps} LAP${diffLaps > 1 ? "S" : ""}`;
        } else {
          const diffProgress = leader.progress - car.progress;
          const approxGapSec = (diffProgress * 0.18).toFixed(1);
          gapStr = `+${approxGapSec}s`;
        }
      }

      html += `
        <div class="kart-card ${cardRankClass} ${this.selectedCar === car.name ? 'selected' : ''}" onclick="window.app.selectCar('${car.name}')">
          <div class="kart-card-header">
            <div class="kart-identity">
              <span class="rank-badge ${rankClass}">P${pos}</span>
              <div class="kart-name-wrap">
                <span class="kart-name">
                  <span class="kart-color-dot" style="background: ${car.color}; box-shadow: 0 0 8px ${car.glow};"></span>
                  ${car.name}
                </span>
              </div>
            </div>
            <span class="kart-status-badge ${statusClass}">${statusLabel}</span>
          </div>

          <div class="kart-progress-bar-wrap">
            <div class="kart-progress-bar" style="width: ${car.progress.toFixed(1)}%; background: linear-gradient(90deg, ${car.color}, #00E5FF);"></div>
          </div>

          <div class="kart-metrics-row">
            <div class="metric-cell">
              <span class="label">LAP</span>
              <span class="val">#${car.lap}</span>
            </div>
            <div class="metric-cell">
              <span class="label">PROG</span>
              <span class="val">${car.progress.toFixed(0)}%</span>
            </div>
            <div class="metric-cell">
              <span class="label">SPEED</span>
              <span class="val">${car.speed.toFixed(1)} <small>m/s</small></span>
            </div>
            <div class="metric-cell">
              <span class="label">GAP</span>
              <span class="val" style="color: ${pos === 1 ? '#FACC15' : '#94A3B8'}">${gapStr}</span>
            </div>
          </div>
        </div>
      `;
    });

    if (this.dom.leaderboardContainer) {
      this.dom.leaderboardContainer.innerHTML = html;
    }
  }

  selectCar(name) {
    if (this.cars[name]) {
      this.selectedCar = name;
      if (this.dom.telemetryCarBadge) {
        this.dom.telemetryCarBadge.textContent = name.toUpperCase();
        this.dom.telemetryCarBadge.style.borderColor = this.cars[name].color;
        this.dom.telemetryCarBadge.style.color = this.cars[name].color;
      }
    }
  }

  updateDeepGauges() {
    const car = this.cars[this.selectedCar] || Object.values(this.cars)[0];
    if (!car) return;

    if (this.dom.gSpeed) this.dom.gSpeed.innerHTML = `${car.speed.toFixed(2)} <small>m/s</small>`;
    if (this.dom.gSpeedKmh) this.dom.gSpeedKmh.textContent = `${(car.speed * 3.6).toFixed(1)} km/h`;

    const deg = Math.round((car.theta * 180) / Math.PI);
    if (this.dom.gHeading) this.dom.gHeading.textContent = `${deg}°`;
    if (this.dom.gHeadingRad) this.dom.gHeadingRad.textContent = `${car.theta.toFixed(2)} rad`;

    if (this.dom.gOmega) this.dom.gOmega.innerHTML = `${car.omega.toFixed(2)} <small>rad/s</small>`;
    if (this.dom.gCoordsM) this.dom.gCoordsM.innerHTML = `${car.x_m.toFixed(2)}, ${car.y_m.toFixed(2)} <small>m</small>`;
    if (this.dom.gCoordsPx) this.dom.gCoordsPx.textContent = `${Math.round(car.x_px)}px, ${Math.round(car.y_px)}px`;
  }

  updateSessionClock() {
    const elapsedMs = Date.now() - this.sessionStartTime;
    const m = Math.floor(elapsedMs / 60000);
    const s = Math.floor((elapsedMs % 60000) / 1000);
    const ms = Math.floor((elapsedMs % 1000) / 100);
    if (this.dom.raceClock) {
      this.dom.raceClock.textContent = `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}.${ms}`;
    }
  }

  // ================= DEMO / SIMULATION MODE =================
  toggleDemoMode() {
    this.demoMode = !this.demoMode;
    if (this.dom.btnDemoToggle) this.dom.btnDemoToggle.classList.toggle("active", this.demoMode);
    if (this.dom.demoBtnLabel) this.dom.demoBtnLabel.textContent = this.demoMode ? "STOP SIMULATION" : "SIMULATE RACE";

    if (this.demoMode) {
      this.updateWSStatus("DEMO SIMULATION ACTIVE", "live");
      this.initDemoSimulation();
    } else {
      this.updateWSStatus("DISCONNECTED", "disconnected");
    }
  }

  initDemoSimulation() {
    const waypoints = (this.centerlinePoints && this.centerlinePoints.length >= 6)
      ? this.centerlinePoints
      : [[400, 500], [900, 300], [1400, 500], [900, 700]];

    const W = waypoints.length;
    const simCars = [
      { name: "Car 1 Red", speedBase: 1.8, progIndex: 0, lap: 1 },
      { name: "Car 2 Blue", speedBase: 1.65, progIndex: Math.floor(W * 0.2), lap: 1 },
      { name: "Car 3 Orange", speedBase: 1.72, progIndex: Math.floor(W * 0.45), lap: 1 }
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

      this.packetCount += 3;
      this.fpsCount += 3;
      setTimeout(runSimStep, 33);
    };

    runSimStep();
  }
}

// Global bootstrap on DOM ready
document.addEventListener("DOMContentLoaded", () => {
  window.app = new LiveRaceRadarApp();
});
