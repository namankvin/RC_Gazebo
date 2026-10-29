/**
 * SMASHKARTS LIVE RACING RADAR & LEADERBOARD
 * High-performance 60 FPS Real-Time Telemetry & Tunnel Monitor
 */

// Track Geometry loaded from track/track_geometry.json
const TRACK_DATA = {
  road_path: "M 1616,184 L 1604,175 L 1594,173 L 1589,174 L 1584,156 L 1578,147 L 1563,135 L 1546,127 L 1534,124 L 1491,121 L 1387,123 L 1366,128 L 1357,126 L 1233,126 L 1225,128 L 1207,128 L 1199,126 L 1156,126 L 1106,131 L 1067,131 L 1043,136 L 1035,141 L 999,143 L 977,156 L 969,166 L 966,173 L 965,191 L 960,203 L 958,221 L 955,229 L 928,270 L 926,283 L 919,303 L 918,319 L 907,325 L 899,333 L 893,344 L 882,357 L 879,364 L 878,371 L 882,385 L 889,393 L 898,398 L 893,406 L 891,416 L 894,438 L 903,448 L 921,462 L 932,483 L 950,502 L 957,517 L 965,526 L 975,542 L 984,561 L 990,580 L 999,596 L 1008,605 L 1013,613 L 1028,625 L 1039,638 L 1049,645 L 1070,655 L 1090,658 L 1103,663 L 1109,663 L 1127,672 L 1139,676 L 1151,677 L 1159,682 L 1181,687 L 1197,695 L 1114,696 L 1110,694 L 1081,690 L 1053,680 L 1039,677 L 1003,660 L 977,656 L 938,636 L 920,635 L 910,637 L 903,641 L 896,649 L 892,663 L 895,674 L 883,685 L 879,699 L 879,731 L 884,761 L 884,777 L 889,787 L 896,793 L 898,803 L 902,810 L 930,830 L 941,834 L 961,835 L 974,840 L 994,844 L 1019,845 L 1034,848 L 1050,848 L 1058,846 L 1066,850 L 1086,852 L 1110,852 L 1134,848 L 1188,848 L 1203,851 L 1246,852 L 1279,857 L 1342,859 L 1350,861 L 1415,865 L 1423,867 L 1501,867 L 1521,862 L 1546,848 L 1553,840 L 1557,830 L 1559,803 L 1559,758 L 1567,735 L 1568,724 L 1574,710 L 1574,693 L 1566,679 L 1578,672 L 1583,667 L 1592,651 L 1596,638 L 1605,630 L 1616,624 L 1625,614 L 1629,600 L 1627,587 L 1623,580 L 1611,571 L 1594,569 L 1574,575 L 1566,565 L 1554,558 L 1538,554 L 1517,544 L 1494,537 L 1464,536 L 1457,537 L 1449,541 L 1417,541 L 1413,539 L 1415,537 L 1433,532 L 1455,520 L 1461,519 L 1473,511 L 1482,501 L 1504,501 L 1523,494 L 1539,484 L 1555,467 L 1564,473 L 1574,475 L 1588,471 L 1598,461 L 1602,447 L 1600,437 L 1591,425 L 1584,421 L 1574,419 L 1567,420 L 1556,425 L 1551,416 L 1537,402 L 1517,394 L 1491,389 L 1481,384 L 1446,382 L 1440,379 L 1410,375 L 1376,375 L 1357,377 L 1309,400 L 1300,406 L 1278,427 L 1269,449 L 1257,441 L 1247,439 L 1237,441 L 1230,445 L 1223,453 L 1219,467 L 1223,481 L 1235,492 L 1215,520 L 1196,537 L 1172,534 L 1157,523 L 1142,517 L 1130,505 L 1107,469 L 1106,454 L 1097,433 L 1097,428 L 1110,399 L 1113,387 L 1129,359 L 1141,346 L 1147,336 L 1158,326 L 1161,320 L 1178,305 L 1197,303 L 1208,297 L 1228,305 L 1242,313 L 1258,314 L 1269,317 L 1301,319 L 1306,322 L 1316,324 L 1353,324 L 1369,319 L 1469,317 L 1526,304 L 1549,291 L 1560,297 L 1567,298 L 1577,296 L 1584,292 L 1591,284 L 1594,277 L 1594,267 L 1606,261 L 1615,249 L 1617,239 L 1616,232 L 1611,223 L 1618,215 L 1622,201 L 1620,191 Z M 1531,182 L 1533,184 L 1533,222 L 1517,244 L 1503,252 L 1473,257 L 1458,262 L 1361,263 L 1354,264 L 1346,268 L 1326,268 L 1318,264 L 1280,262 L 1263,259 L 1236,245 L 1209,241 L 1188,242 L 1175,249 L 1161,251 L 1146,258 L 1117,283 L 1113,291 L 1082,326 L 1063,360 L 1060,359 L 1050,361 L 1038,370 L 1033,380 L 1032,398 L 1028,411 L 1028,429 L 1031,443 L 1047,468 L 1054,490 L 1081,536 L 1104,560 L 1112,566 L 1133,575 L 1142,583 L 1153,588 L 1187,594 L 1214,591 L 1234,581 L 1256,559 L 1283,525 L 1305,506 L 1315,490 L 1324,462 L 1339,448 L 1366,437 L 1376,431 L 1409,431 L 1432,437 L 1462,439 L 1462,441 L 1456,443 L 1448,450 L 1436,467 L 1431,468 L 1421,474 L 1413,475 L 1401,483 L 1390,484 L 1357,495 L 1334,509 L 1310,537 L 1307,544 L 1306,557 L 1310,571 L 1319,581 L 1340,590 L 1361,594 L 1399,594 L 1410,597 L 1473,597 L 1488,594 L 1504,602 L 1521,607 L 1520,618 L 1514,630 L 1514,648 L 1508,657 L 1502,673 L 1499,709 L 1494,724 L 1493,749 L 1483,803 L 1484,810 L 1429,811 L 1421,809 L 1364,806 L 1350,803 L 1281,801 L 1253,796 L 1217,796 L 1184,792 L 1113,793 L 1102,796 L 1073,795 L 1065,797 L 1057,793 L 1037,792 L 1026,789 L 1005,789 L 983,782 L 967,779 L 955,779 L 951,777 L 938,749 L 935,725 L 936,699 L 942,703 L 946,703 L 964,711 L 986,714 L 992,719 L 1008,724 L 1018,730 L 1033,733 L 1053,741 L 1089,747 L 1107,752 L 1201,752 L 1231,747 L 1247,741 L 1256,734 L 1261,727 L 1276,727 L 1286,722 L 1293,714 L 1297,700 L 1295,690 L 1286,678 L 1276,673 L 1269,672 L 1259,674 L 1249,660 L 1225,644 L 1212,640 L 1203,635 L 1180,629 L 1171,624 L 1156,622 L 1127,609 L 1121,609 L 1110,604 L 1090,602 L 1077,595 L 1052,571 L 1040,552 L 1036,537 L 1027,522 L 1027,518 L 1016,501 L 1017,499 L 1026,495 L 1035,483 L 1037,473 L 1036,466 L 1031,456 L 1023,449 L 1009,445 L 995,449 L 986,458 L 977,448 L 965,426 L 953,414 L 947,411 L 941,399 L 929,390 L 931,388 L 937,388 L 944,385 L 952,378 L 956,371 L 959,358 L 972,340 L 974,317 L 981,293 L 1006,257 L 1007,248 L 1013,236 L 1014,222 L 1020,206 L 1021,198 L 1050,196 L 1066,188 L 1072,187 L 1113,187 L 1159,182 L 1193,182 L 1201,184 L 1230,184 L 1238,182 L 1357,182 L 1365,180 L 1376,182 L 1414,178 L 1478,177 L 1519,179 Z",
  centerline_path: "M 1446.0,841.0 L 1413.0,840.0 L 1367.0,834.0 L 1324.0,836.0 L 1271.0,833.0 L 1240.0,833.0 L 1199.0,829.0 L 1163.0,826.0 L 1134.0,824.0 L 1103.0,826.0 L 1070.0,823.0 L 1039.0,821.0 L 993.0,814.0 L 960.0,809.0 L 923.0,800.0 L 906.0,777.0 L 897.0,751.0 L 897.0,729.0 L 897.0,701.0 L 901.0,681.0 L 929.0,670.0 L 957.0,684.0 L 979.0,691.0 L 1001.0,699.0 L 1059.0,724.0 L 1087.0,724.0 L 1123.0,724.0 L 1130.0,727.0 L 1170.0,727.0 L 1211.0,711.0 L 1226.0,704.0 L 1223.0,693.0 L 1214.0,683.0 L 1190.0,679.0 L 1156.0,653.0 L 1139.0,641.0 L 1109.0,631.0 L 1080.0,620.0 L 1054.0,603.0 L 1037.0,581.0 L 1014.0,547.0 L 1000.0,520.0 L 971.0,493.0 L 957.0,463.0 L 936.0,441.0 L 913.0,414.0 L 920.0,366.0 L 937.0,339.0 L 950.0,283.0 L 971.0,256.0 L 984.0,221.0 L 990.0,184.0 L 1016.0,180.0 L 1034.0,180.0 L 1057.0,177.0 L 1107.0,171.0 L 1137.0,174.0 L 1190.0,166.0 L 1213.0,167.0 L 1260.0,157.0 L 1299.0,163.0 L 1326.0,160.0 L 1370.0,160.0 L 1407.0,153.0 L 1449.0,156.0 L 1494.0,154.0 L 1529.0,154.0 L 1543.0,179.0 L 1550.0,206.0 L 1557.0,226.0 L 1556.0,250.0 L 1529.0,269.0 L 1493.0,271.0 L 1473.0,284.0 L 1433.0,287.0 L 1401.0,290.0 L 1366.0,289.0 L 1330.0,290.0 L 1306.0,289.0 L 1279.0,279.0 L 1243.0,276.0 L 1207.0,276.0 L 1169.0,279.0 L 1150.0,299.0 L 1127.0,329.0 L 1097.0,370.0 L 1076.0,397.0 L 1079.0,423.0 L 1079.0,440.0 L 1079.0,456.0 L 1087.0,477.0 L 1101.0,500.0 L 1109.0,510.0 L 1111.0,513.0 L 1114.0,517.0 L 1124.0,527.0 L 1127.0,540.0 L 1140.0,550.0 L 1143.0,550.0 L 1177.0,566.0 L 1193.0,559.0 L 1217.0,544.0 L 1236.0,533.0 L 1251.0,514.0 L 1271.0,491.0 L 1274.0,480.0 L 1301.0,453.0 L 1321.0,444.0 L 1344.0,419.0 L 1373.0,411.0 L 1407.0,410.0 L 1443.0,411.0 L 1461.0,413.0 L 1490.0,427.0 L 1497.0,439.0 L 1493.0,459.0 L 1470.0,470.0 L 1449.0,479.0 L 1427.0,497.0 L 1406.0,503.0 L 1370.0,516.0 L 1356.0,539.0 L 1354.0,556.0 L 1354.0,563.0 L 1381.0,564.0 L 1410.0,564.0 L 1416.0,566.0 L 1450.0,566.0 L 1481.0,570.0 L 1503.0,573.0 L 1527.0,584.0 L 1537.0,597.0 L 1549.0,611.0 L 1543.0,634.0 L 1540.0,657.0 L 1537.0,679.0 L 1531.0,707.0 L 1536.0,730.0 L 1526.0,756.0 L 1526.0,774.0 L 1514.0,804.0 L 1504.0,817.0 L 1489.0,824.0 L 1471.0,840.0 L 1447.0,843.0 L 1444.0,843.0 L 1446.0,841.0 Z"
};

// Initial State of the 3 Competitor Cars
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

    // Active car states with interpolation buffers
    this.cars = {};
    for (const [name, def] of Object.entries(CAR_DEFS)) {
      this.cars[name] = {
        ...def,
        status: "NOT_DETECTED",
        in_tunnel: false,
        lap: 0,
        progress: 0.0,
        speed: 0.0,
        theta: 0.0,
        omega: 0.0,
        x_m: 0.0,
        y_m: 0.0,
        x_px: 1446.0,
        y_px: 841.0,
        // Interpolation targets for liquid 60 FPS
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

    // Parse centerline points from TRACK_DATA and sync with live geometry
    this.centerlinePoints = this.parseCenterline(TRACK_DATA.centerline_path);
    this.loadLiveGeometry();

    this.initDOM();
    this.initSVGPaths();
    this.initEventListeners();
    this.connectWebSocket(document.getElementById("endpoint-input").value);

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

  async loadLiveGeometry() {
    try {
      const res = await fetch('track_geometry.json', { cache: 'no-store' });
      if (res.ok) {
        const data = await res.json();
        let updated = false;
        if (data.road_path) {
          TRACK_DATA.road_path = data.road_path;
          updated = true;
        }
        if (data.centerline_path) {
          TRACK_DATA.centerline_path = data.centerline_path;
          this.centerlinePoints = this.parseCenterline(data.centerline_path);
          updated = true;
          console.log(`[RadarApp] Synced ${this.centerlinePoints.length} centerline points from track_geometry.json`);
        }
        if (updated) {
          this.initSVGPaths();
        }
      }
    } catch (e) {
      // Fallback to bundled TRACK_DATA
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

    // 1. Local temporal window search (smooth continuous forward progress along track)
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
      // If candidate is within reasonable track corridor (<= 90 px), snap directly to this point
      if (Math.sqrt(minSq) <= 90) {
        const dotIdx = (bestIdx % 2 === 0) ? bestIdx : (bestIdx + 1) % N;
        const pBest = pts[dotIdx] || pts[bestIdx];
        const pNext = pts[(dotIdx + 2) % N];
        const pPrev = pts[(dotIdx - 2 + N) % N];
        const theta = Math.atan2(pNext[1] - pPrev[1], pNext[0] - pPrev[0]);
        return { x: pBest[0], y: pBest[1], theta, idx: dotIdx, dist: Math.sqrt(minSq) };
      }
    }

    // 2. Global search: find absolute nearest red point across the entire circuit
    minSq = Infinity;
    for (let i = 0; i < N; i++) {
      const p = pts[i];
      const dSq = (x - p[0]) * (x - p[0]) + (y - p[1]) * (y - p[1]);
      if (dSq < minSq) {
        minSq = dSq;
        bestIdx = i;
      }
    }

    const dotIdx = (bestIdx % 2 === 0) ? bestIdx : (bestIdx + 1) % N;
    const pBest = pts[dotIdx] || pts[bestIdx];
    const pNext = pts[(dotIdx + 2) % N];
    const pPrev = pts[(dotIdx - 2 + N) % N];
    const theta = Math.atan2(pNext[1] - pPrev[1], pNext[0] - pPrev[0]);
    return { x: pBest[0], y: pBest[1], theta, idx: dotIdx, dist: Math.sqrt(minSq) };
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
      tunnelRoad: document.getElementById("tunnel-road"),
      liveRoad: document.getElementById("live-road"),
      centerlineLive: document.getElementById("track-centerline"),
      centerlineGhost: document.getElementById("track-centerline-ghost"),
      centerlinePointsLayer: document.getElementById("centerline-points-layer")
    };
  }

  initSVGPaths() {
    if (this.dom.tunnelRoad) this.dom.tunnelRoad.setAttribute("d", TRACK_DATA.road_path);
    if (this.dom.liveRoad) this.dom.liveRoad.setAttribute("d", TRACK_DATA.road_path);
    if (this.dom.centerlineLive) this.dom.centerlineLive.setAttribute("d", TRACK_DATA.centerline_path);
    if (this.dom.centerlineGhost) this.dom.centerlineGhost.setAttribute("d", TRACK_DATA.centerline_path);
    this.renderCenterlinePoints();
  }

  renderCenterlinePoints() {
    if (!this.dom.centerlinePointsLayer || !this.centerlinePoints) return;
    let html = "";
    const pts = this.centerlinePoints;
    const stride = 2; // Render a distinct red waypoint dot every 2nd point (~14-16px spacing)
    pts.forEach((p, idx) => {
      if (idx !== 0 && idx % stride !== 0) return;
      const isTunnel = p[0] < 860;
      const opacity = isTunnel ? "0.45" : "0.95";
      const isFinish = (idx === 0);
      const r = isFinish ? "5.5" : "3.4";
      const fill = isFinish ? "#10B981" : "#EF4444";
      const title = isFinish 
        ? `Start/Finish Waypoint: (${p[0].toFixed(1)}, ${p[1].toFixed(1)})` 
        : `Red Centerline Point #${idx}: (${p[0].toFixed(1)}, ${p[1].toFixed(1)})`;
      html += `<circle cx="${p[0]}" cy="${p[1]}" r="${r}" fill="${fill}" stroke="#FFFFFF" stroke-width="0.9" opacity="${opacity}" class="centerline-dot" id="cp-dot-${idx}"><title>${title}</title></circle>`;
    });
    this.dom.centerlinePointsLayer.innerHTML = html;
  }

  initEventListeners() {
    this.dom.btnConnect.addEventListener("click", () => {
      this.connectWebSocket(this.dom.endpointInput.value.trim());
    });

    this.dom.endpointInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        this.connectWebSocket(this.dom.endpointInput.value.trim());
      }
    });

    this.dom.btnDemoToggle.addEventListener("click", () => {
      this.toggleDemoMode();
    });

    document.getElementById("btn-centerline-toggle").addEventListener("click", (e) => {
      this.showCenterline = !this.showCenterline;
      e.target.classList.toggle("active", this.showCenterline);
      this.dom.centerlineLive.style.display = this.showCenterline ? "block" : "none";
      this.dom.centerlineGhost.style.display = this.showCenterline ? "block" : "none";
    });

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

    document.getElementById("btn-tags-toggle").addEventListener("click", (e) => {
      this.showTags = !this.showTags;
      e.target.classList.toggle("active", this.showTags);
    });

    document.getElementById("btn-trails-toggle").addEventListener("click", (e) => {
      this.showTrails = !this.showTrails;
      e.target.classList.toggle("active", this.showTrails);
      if (!this.showTrails) this.dom.trailsLayer.innerHTML = "";
    });
  }

  // ================= WEBSOCKET & TELEMETRY =================
  connectWebSocket(url) {
    if (this.demoMode) this.toggleDemoMode(); // stop demo if manually connecting
    if (this.ws) {
      try { this.ws.close(); } catch (e) {}
    }

    // Convert http/https to ws/wss if needed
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
      };

      this.ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          this.handleTelemetryData(data);
        } catch (err) {
          console.warn("JSON parse error on packet:", err);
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
    this.dom.wsStatusText.textContent = text;
    this.dom.wsIndicator.className = "pulse-dot " + (state || "");
  }

  handleTelemetryData(data) {
    this.packetCount++;
    this.fpsCount++;
    this.dom.packetCounter.textContent = this.packetCount.toLocaleString();

    // If live telemetry from hybrid_tracking.py starts arriving, auto-disable simulation
    if (this.demoMode) {
      this.toggleDemoMode();
    }

    // Check if packet is single car or bundle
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

    // Car coordinates are arriving live from OpenCV -> car is VISIBLE on right half!
    const wasInTunnel = car.in_tunnel;
    car.status = "VISIBLE";
    car.in_tunnel = false;
    car.speed = Number(pkt.speed || 0.0);
    car.omega = Number(pkt.omega || 0.0);
    car.x_m = Number(pkt.x_m || 0.0);
    car.y_m = Number(pkt.y_m || 0.0);

    // Lap counting & times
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

    // Coordinates update with snapping to nearest red centerline point
    if (pkt.x_px != null && pkt.y_px != null) {
      const rawX = Number(pkt.x_px);
      const rawY = Number(pkt.y_px);
      const snapped = this.snapToCenterline(rawX, rawY, car.centerlineIdx);

      car.target_x = Math.max(20, Math.min(1780, snapped.x));
      car.target_y = Math.max(20, Math.min(980, snapped.y));
      car.target_theta = snapped.theta;
      car.centerlineIdx = snapped.idx;

      // If car just emerged from tunnel or jumped, immediately snap position to exit point
      if (wasInTunnel || Math.hypot(car.target_x - car.x_px, car.target_y - car.y_px) > 130) {
        car.x_px = car.target_x;
        car.y_px = car.target_y;
        car.theta = car.target_theta;
        car.trail = [];
      }
    } else if (pkt.theta != null) {
      car.target_theta = Number(pkt.theta);
      if (wasInTunnel) {
        car.theta = car.target_theta;
      }
    }
    car.lastUpdate = Date.now();
  }

  // ================= 60 FPS RENDER LOOP =================
  renderLoop(now) {
    // 1. Calculate FPS
    if (now - this.fpsLastTime >= 1000) {
      this.dom.streamFps.textContent = `${this.fpsCount} FPS`;
      this.fpsCount = 0;
      this.fpsLastTime = now;
    }

    // 2. Check timeouts & interpolate car positions (smooth lerp 0.24)
    const nowMs = Date.now();
    for (const car of Object.values(this.cars)) {
      const timeSinceUpdate = nowMs - car.lastUpdate;

      // If car was visible but no coordinates received for > 350ms, car entered unobserved left tunnel!
      if (!this.demoMode) {
        if (car.status === "VISIBLE" && timeSinceUpdate > 350 && timeSinceUpdate < 30000) {
          car.in_tunnel = true;
          car.status = "IN_TUNNEL";
          car.speed = 0.0;
          // Shift marker slightly into the tunnel zone (x < 900) so pulse ping glows in tunnel mesh
          if (car.target_x >= 890) {
            car.target_x = 840;
          }
        } else if (timeSinceUpdate >= 30000 && car.status !== "NOT_DETECTED") {
          car.status = "NOT_DETECTED";
          car.in_tunnel = false;
        }
      }

      if (car.status !== "NOT_DETECTED" || this.demoMode) {
        // If car re-emerged or jumped across distance, snap instantly
        const jumpDist = Math.hypot(car.target_x - car.x_px, car.target_y - car.y_px);
        if (jumpDist > 120) {
          car.x_px = car.target_x;
          car.y_px = car.target_y;
          car.trail = [];
        } else {
          car.x_px += (car.target_x - car.x_px) * 0.35;
          car.y_px += (car.target_y - car.y_px) * 0.35;
        }

        // Angle lerp with wrapping
        let diff = car.target_theta - car.theta;
        while (diff < -Math.PI) diff += Math.PI * 2;
        while (diff > Math.PI) diff -= Math.PI * 2;
        car.theta += diff * 0.32;

        // Trail recording (only when visible on live track)
        if (this.showTrails && ((car.status === "VISIBLE" && !car.in_tunnel) || this.demoMode)) {
          car.trail.push({ x: car.x_px, y: car.y_px });
          if (car.trail.length > 22) car.trail.shift();
        } else if (car.in_tunnel) {
          car.trail = [];
        }
      }
    }

    // Highlight nearest red point for the active car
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

    // 3. Render SVG Markers & Trails
    this.renderSVGCars();

    // 4. Update Leaderboard Rankings
    this.updateLeaderboardUI();

    // 5. Update Telemetry Deep Gauges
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
      const isExiting = car.status === "EXITING_TUNNEL";
      const isInTunnel = !isExiting && (car.status === "IN_TUNNEL" || car.in_tunnel);
      const opacity = isInTunnel ? "0.45" : "1.0";
      const rotDeg = Math.round((car.theta * 180) / Math.PI);

      // Render Motion Trail
      if (this.showTrails && car.trail.length > 1) {
        const pointsStr = car.trail.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");
        trailsHTML += `<polyline points="${pointsStr}" fill="none" stroke="${car.color}" stroke-width="3" stroke-linecap="round" opacity="0.3" stroke-dasharray="4 4"/>`;
      }

      // Render Realistic Formula Racing Car Model
      carsHTML += `
        <g class="kart-marker-group" transform="translate(${px}, ${py})" opacity="${opacity}" style="cursor: pointer;" onclick="window.app.selectCar('${car.name}')">
          <!-- Pulse Radar Ring if in tunnel -->
          ${isInTunnel ? `
            <circle r="30" fill="none" stroke="#C084FC" stroke-width="2" opacity="0.85">
              <animate attributeName="r" values="16;38;16" dur="1.8s" repeatCount="indefinite"/>
              <animate attributeName="opacity" values="0.85;0.1;0.85" dur="1.8s" repeatCount="indefinite"/>
            </circle>
          ` : ""}

          <!-- ================= REALISTIC FORMULA RACING CAR MODEL ================= -->
          <g transform="rotate(${rotDeg})" filter="url(#car-shadow)">
            <!-- 1. Ambient Underglow & Shadow -->
            <ellipse cx="-1" cy="0" rx="18" ry="11" fill="${car.color}" opacity="0.38" filter="url(#glow-cyan)"/>

            <!-- 2. Dual Forward Racing Headlight Beams (Visible on Live Road) -->
            ${!isInTunnel ? `
              <polygon points="17,-4 54,-13 54,13 17,4" fill="url(#headlight-beam)" opacity="0.55"/>
            ` : ""}

            <!-- 3. Four Wide Racing Slick Tires with Rims -->
            <!-- Front Left Tire -->
            <rect x="7" y="-14" width="10" height="4.5" rx="1.5" fill="#18181B" stroke="#27272A" stroke-width="0.8"/>
            <rect x="9" y="-12.8" width="6" height="2" rx="0.5" fill="#94A3B8"/>
            <!-- Front Right Tire -->
            <rect x="7" y="9.5" width="10" height="4.5" rx="1.5" fill="#18181B" stroke="#27272A" stroke-width="0.8"/>
            <rect x="9" y="10.8" width="6" height="2" rx="0.5" fill="#94A3B8"/>
            <!-- Rear Left Tire (Wider) -->
            <rect x="-18" y="-15" width="13" height="5.5" rx="1.8" fill="#18181B" stroke="#27272A" stroke-width="0.8"/>
            <rect x="-15" y="-13.8" width="7" height="3" rx="0.5" fill="#94A3B8"/>
            <!-- Rear Right Tire (Wider) -->
            <rect x="-18" y="9.5" width="13" height="5.5" rx="1.8" fill="#18181B" stroke="#27272A" stroke-width="0.8"/>
            <rect x="-15" y="10.8" width="7" height="3" rx="0.5" fill="#94A3B8"/>

            <!-- 4. Front Aerodynamic Splitter / Carbon Wing -->
            <rect x="14" y="-13" width="3.5" height="26" rx="1" fill="#090D16" stroke="#334155" stroke-width="0.8"/>
            <rect x="16" y="-13.5" width="2" height="3" rx="0.5" fill="#E2E8F0"/>
            <rect x="16" y="10.5" width="2" height="3" rx="0.5" fill="#E2E8F0"/>

            <!-- 5. Sculpted Racing Body Shell (Color Coordinated) -->
            <!-- Under-Tray / Floor -->
            <path d="M -16,-9 L 4,-8 L 8,-5 L 8,5 L 4,8 L -16,9 Z" fill="#090D16"/>
            <!-- Aerodynamic Main Chassis -->
            <path d="M 20,0 L 14,-4.5 L 5,-6.5 L -8,-7.5 L -18,-6.5 L -18,6.5 L -8,7.5 L 5,6.5 L 14,4.5 Z" fill="${car.color}" stroke="#FFFFFF" stroke-width="1.3"/>
            <!-- Sidepod Air-Intakes -->
            <rect x="-7" y="-8.5" width="10" height="2.2" rx="0.8" fill="#090D16"/>
            <rect x="-7" y="6.3" width="10" height="2.2" rx="0.8" fill="#090D16"/>
            <!-- Center Livery Racing Stripe -->
            <path d="M 19,0 L 13,-1.2 L -17,-1.5 L -17,1.5 L 13,1.2 Z" fill="#FFFFFF" opacity="0.45"/>

            <!-- 6. Cockpit & Driver Helmet -->
            <ellipse cx="-2" cy="0" rx="7" ry="4" fill="#050811" stroke="#334155" stroke-width="1"/>
            <!-- Driver Helmet -->
            <circle cx="-1.5" cy="0" r="3.2" fill="#FFFFFF" stroke="#0F172A" stroke-width="0.8"/>
            <!-- Visor facing forward (+X) -->
            <path d="M -0.5,-2 L 1.6,-1.2 L 1.6,1.2 L -0.5,2 Z" fill="#0284C7"/>

            <!-- 7. Car Number Badge (on nose cone) -->
            <circle cx="9.5" cy="0" r="3.6" fill="#090D16" stroke="#FFFFFF" stroke-width="0.8"/>
            <text x="9.5" y="2.7" font-family="'JetBrains Mono', monospace" font-size="7" font-weight="900" text-anchor="middle" fill="#FFFFFF">${car.id}</text>

            <!-- 8. High-Downforce Rear Wing -->
            <!-- Wing Struts -->
            <line x1="-15" y1="-3.5" x2="-22" y2="-3.5" stroke="#475569" stroke-width="1.5"/>
            <line x1="-15" y1="3.5" x2="-22" y2="3.5" stroke="#475569" stroke-width="1.5"/>
            <!-- Wing Main Foil -->
            <rect x="-23" y="-13.5" width="4.5" height="27" rx="1" fill="#090D16" stroke="${car.color}" stroke-width="1.2"/>
            <!-- Endplates -->
            <rect x="-25" y="-14.5" width="6.5" height="2" rx="0.5" fill="#475569"/>
            <rect x="-25" y="12.5" width="6.5" height="2" rx="0.5" fill="#475569"/>

            <!-- 9. Twin High-Intensity LED Headlights -->
            <circle cx="16" cy="-2.8" r="1.3" fill="#FFFFFF"/>
            <circle cx="16" cy="2.8" r="1.3" fill="#FFFFFF"/>
          </g>

          <!-- Car Label Tag -->
          ${this.showTags ? `
            <g transform="translate(24, -22)">
              <rect x="0" y="-12" width="108" height="25" rx="5" fill="#09101C" stroke="${car.color}" stroke-width="1.4" opacity="0.95"/>
              <text x="7" y="2" font-family="'Chakra Petch', sans-serif" font-size="9.5" font-weight="700" fill="#FFFFFF">${car.name}</text>
              <text x="7" y="11" font-family="'JetBrains Mono', monospace" font-size="7.5" font-weight="600" fill="${isInTunnel ? '#C084FC' : (isExiting ? '#FACC15' : '#38BDF8')}">${isInTunnel ? '[IN TUNNEL]' : (isExiting ? '[EXITING TUNNEL ►]' : `${car.speed.toFixed(1)}m/s • ${car.progress.toFixed(0)}%`)}</text>
            </g>
          ` : ""}
        </g>
      `;
    }

    this.dom.trailsLayer.innerHTML = trailsHTML;
    this.dom.carsLayer.innerHTML = carsHTML;
  }

  // ================= LEADERBOARD UI =================
  updateLeaderboardUI() {
    // Sort cars by Lap (descending), then Progress % (descending)
    const sorted = Object.values(this.cars).sort((a, b) => {
      if (b.lap !== a.lap) return b.lap - a.lap;
      return b.progress - a.progress;
    });

    const leader = sorted[0];
    this.dom.leaderLapCount.textContent = `L${leader ? leader.lap : 1}`;

    const activeCount = sorted.filter((c) => c.status !== "NOT_DETECTED" || this.demoMode).length;
    this.dom.activeKartsCount.textContent = `${activeCount} / 3`;

    let html = "";
    sorted.forEach((car, index) => {
      const pos = index + 1;
      const rankClass = pos === 1 ? "gold" : pos === 2 ? "silver" : "bronze";
      const cardRankClass = pos === 1 ? "p1" : pos === 2 ? "p2" : "p3";

      // Status Badge
      let statusClass = "visible";
      let statusLabel = car.status;
      if (car.in_tunnel || (car.x_px && car.x_px < 900)) {
        statusClass = "tunnel";
        statusLabel = "IN TUNNEL";
      } else if (car.status === "ENTERING_TUNNEL") {
        statusClass = "entering";
        statusLabel = "ENTERING";
      } else if (car.status === "EXITING_TUNNEL") {
        statusClass = "exiting";
        statusLabel = "EXITING";
      } else if (car.status === "NOT_DETECTED" && !this.demoMode) {
        statusClass = "not-detected";
        statusLabel = "STANDBY";
      }

      // Gap calculation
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

          <!-- Progress Bar -->
          <div class="kart-progress-bar-wrap">
            <div class="kart-progress-bar" style="width: ${car.progress.toFixed(1)}%; background: linear-gradient(90deg, ${car.color}, #00E5FF);"></div>
          </div>

          <!-- 4-Metrics Cell Grid -->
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

    this.dom.leaderboardContainer.innerHTML = html;
  }

  selectCar(name) {
    if (this.cars[name]) {
      this.selectedCar = name;
      this.dom.telemetryCarBadge.textContent = name.toUpperCase();
      this.dom.telemetryCarBadge.style.borderColor = this.cars[name].color;
      this.dom.telemetryCarBadge.style.color = this.cars[name].color;
    }
  }

  updateDeepGauges() {
    const car = this.cars[this.selectedCar] || Object.values(this.cars)[0];
    if (!car) return;

    this.dom.gSpeed.innerHTML = `${car.speed.toFixed(2)} <small>m/s</small>`;
    this.dom.gSpeedKmh.textContent = `${(car.speed * 3.6).toFixed(1)} km/h`;

    const deg = Math.round((car.theta * 180) / Math.PI);
    this.dom.gHeading.textContent = `${deg}°`;
    this.dom.gHeadingRad.textContent = `${car.theta.toFixed(2)} rad`;

    this.dom.gOmega.innerHTML = `${car.omega.toFixed(2)} <small>rad/s</small>`;
    this.dom.gCoordsM.innerHTML = `${car.x_m.toFixed(2)}, ${car.y_m.toFixed(2)} <small>m</small>`;
    this.dom.gCoordsPx.textContent = `${Math.round(car.x_px)}px, ${Math.round(car.y_px)}px`;
  }

  updateSessionClock() {
    const elapsedMs = Date.now() - this.sessionStartTime;
    const m = Math.floor(elapsedMs / 60000);
    const s = Math.floor((elapsedMs % 60000) / 1000);
    const ms = Math.floor((elapsedMs % 1000) / 100);
    this.dom.raceClock.textContent = `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}.${ms}`;
  }

  // ================= DEMO / SIMULATION MODE =================
  toggleDemoMode() {
    this.demoMode = !this.demoMode;
    this.dom.btnDemoToggle.classList.toggle("active", this.demoMode);
    this.dom.demoBtnLabel.textContent = this.demoMode ? "STOP SIMULATION" : "SIMULATE RACE";

    if (this.demoMode) {
      this.updateWSStatus("DEMO SIMULATION ACTIVE", "live");
      this.initDemoSimulation();
    } else {
      this.updateWSStatus("DISCONNECTED", "disconnected");
    }
  }

  initDemoSimulation() {
    // Traverse the actual loaded centerline red points for 100% path precision
    const waypoints = (this.centerlinePoints && this.centerlinePoints.length >= 10)
      ? this.centerlinePoints
      : [
          [1309, 830], [1200, 830], [1050, 830], [920, 825],
          [870, 780], [855, 740], [870, 710],
          [930, 720], [1050, 760], [1160, 750], [1150, 715], [1020, 650], [960, 595], [925, 520],
          [860, 460], [780, 390], [670, 280], [530, 220], [380, 185], [260, 220], [255, 340], [258, 430],
          [310, 500], [420, 570], [440, 610], [350, 690], [250, 780], [260, 835], [380, 838],
          [540, 770], [680, 690], [800, 625], [860, 500],
          [930, 360], [1030, 206], [1200, 205], [1370, 204], [1480, 220], [1500, 270], [1440, 325],
          [1250, 330], [1140, 312], [1060, 375], [1020, 450], [1050, 550], [1130, 595], [1210, 530],
          [1300, 456], [1410, 465], [1420, 505], [1330, 542], [1295, 585], [1380, 600], [1480, 625],
          [1500, 655], [1470, 750], [1466, 820], [1309, 830]
        ];

    // Car simulation parameters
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

        const inTunnel = x < 900;
        let status = "VISIBLE";
        if (inTunnel) {
          status = "IN_TUNNEL";
        } else if (x >= 900 && x < 960 && p2[0] < p1[0]) {
          status = "ENTERING_TUNNEL";
        } else if (x >= 900 && x < 970 && p2[0] > p1[0]) {
          status = "EXITING_TUNNEL";
        }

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
          status: status,
          in_tunnel: inTunnel,
          progress: progress,
          lap: sim.lap
        });
      }

      this.packetCount += 3;
      this.fpsCount += 3;
      setTimeout(runSimStep, 33); // 30 Hz updates
    };

    runSimStep();
  }
}

// Global bootstrap on DOM ready
document.addEventListener("DOMContentLoaded", () => {
  window.app = new LiveRaceRadarApp();
});
