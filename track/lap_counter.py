import cv2, numpy as np
from pathlib import Path
P=Path(__file__).resolve().parent; CAMERA_INDEX=0
CAM_W,CAM_H=1920,1080
PARALLAX_FACTOR=1.0-(0.394/12.0)
MIN_CAR_AREA_PX=800; MAX_CAR_AREA_PX=9000
CAR_CONFIGS = {
    "Car 1 Red": {
        "ranges": [
            # Standard Red (lower hue band)
            (np.array([0, 50, 70]), np.array([14, 255, 255])),
            # Standard Red (upper hue wrap-around band)
            (np.array([165, 50, 70]), np.array([179, 255, 255])),
            # Measured warm highlight / flashlight / shadow deflection (H=25..29, S=76..78, V=154..217)
            (np.array([15, 20, 85]), np.array([38, 255, 255])),
        ],
        "color": (0, 0, 255),
    },
    "Car 2 Blue": {
        "ranges": [
            # Measured Blue: normal, flashlight, shadow (H=93..97, S=128..139, V=193..255)
            (np.array([82, 65, 110]), np.array([110, 255, 255])),
        ],
        "color": (255, 0, 0),
    },
    "Car 3 Orange": {
        "ranges": [
            # Measured Green: normal, flashlight, shadow (H=57..59, S=106..115, V=169..227)
            (np.array([46, 45, 95]), np.array([72, 255, 255])),
        ],
        "color": (0, 255, 0),
    },
}
def open_camera(index):
    cap=cv2.VideoCapture(index,cv2.CAP_DSHOW)
    if not cap.isOpened(): raise RuntimeError("Camera unavailable")
    cap.set(cv2.CAP_PROP_FOURCC,cv2.VideoWriter_fourcc(*'MJPG'))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,1920); cap.set(cv2.CAP_PROP_FRAME_HEIGHT,1080); cap.set(cv2.CAP_PROP_FPS,30)
    cap.set(cv2.CAP_PROP_AUTO_WB,0); cap.set(cv2.CAP_PROP_WB_TEMPERATURE,5500); cap.set(cv2.CAP_PROP_BRIGHTNESS,100)
    return cap
def detect_blobs(frame,hsv,kernel):
    found=[]
    for name,cfg in CAR_CONFIGS.items():
        combined=np.zeros(hsv.shape[:2],np.uint8)
        for lower,upper in cfg["ranges"]: combined=cv2.bitwise_or(combined,cv2.inRange(hsv,lower,upper))
        combined=cv2.morphologyEx(combined,cv2.MORPH_OPEN,kernel)
        combined=cv2.morphologyEx(combined,cv2.MORPH_CLOSE,kernel)
        contours,_=cv2.findContours(combined,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        valid=[c for c in contours if MIN_CAR_AREA_PX<=cv2.contourArea(c)<=MAX_CAR_AREA_PX]
        if valid:
            c=max(valid,key=cv2.contourArea); m=cv2.moments(c)
            if m["m00"]:
                u=m["m10"]/m["m00"]; v=m["m01"]/m["m00"]
                found.append((name,cfg,(u,v),c))
    return found
ref=cv2.imread(str(P/"track_reference.png")); mask=cv2.imread(str(P/"track_mask.png"),0); H=np.load(P/"perspective_matrix.npy")
line=np.load(P/"dense_centerline.npy"); cum=np.load(P/"cumulative_distance.npy"); length=float(np.load(P/"lap_length.npy"))
if ref is None or mask is None or length<=0: raise ValueError("Missing track assets")
h,w=mask.shape; kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)); cap=open_camera(CAMERA_INDEX)

# 4 Checkpoints: 25%, 50%, 75%, 100%
CHECKPOINTS = [
    {"pct": 25.0, "label": "CP1: 25%", "color": (0, 255, 255)},        # Yellow
    {"pct": 50.0, "label": "CP2: 50%", "color": (0, 165, 255)},        # Orange
    {"pct": 75.0, "label": "CP3: 75%", "color": (255, 0, 255)},        # Magenta
    {"pct": 100.0, "label": "FINISH: 100%", "color": (255, 255, 255)}, # White
]
H_inv = np.linalg.inv(H)
GATE_W = 32.0
cp_overlays = []
N_LINE = len(line)
for cp in CHECKPOINTS:
    target_d = (cp["pct"] % 100.0) / 100.0 * length
    idx = int(np.argmin(np.abs(cum - target_d)))
    center = line[idx]
    t = line[(idx + 10) % N_LINE] - line[(idx - 10) % N_LINE]
    t_len = float(np.hypot(t[0], t[1]))
    norm = np.array([-t[1] / t_len, t[0] / t_len]) if t_len > 0 else np.array([0., 1.])
    p1_tr = center - norm * GATE_W
    p2_tr = center + norm * GATE_W
    pts_tr = np.array([[[center[0], center[1]]], [[p1_tr[0], p1_tr[1]]], [[p2_tr[0], p2_tr[1]]]], dtype=np.float32)
    pts_cam = cv2.perspectiveTransform(pts_tr, H_inv)
    cp_overlays.append({
        "label": cp["label"], "color": cp["color"],
        "c_tr": (int(round(center[0])), int(round(center[1]))),
        "gate_tr": ((int(round(p1_tr[0])), int(round(p1_tr[1]))), (int(round(p2_tr[0])), int(round(p2_tr[1])))),
        "c_cam": (int(round(pts_cam[0, 0, 0])), int(round(pts_cam[0, 0, 1]))),
        "gate_cam": ((int(round(pts_cam[1, 0, 0])), int(round(pts_cam[1, 0, 1]))),
                     (int(round(pts_cam[2, 0, 0])), int(round(pts_cam[2, 0, 1])))),
    })

def draw_checkpoints_cam(img):
    for cp in cp_overlays:
        cv2.line(img, cp["gate_cam"][0], cp["gate_cam"][1], cp["color"], 3)
        cx, cy = cp["c_cam"]
        cv2.circle(img, (cx, cy), 6, (0, 0, 0), -1)
        cv2.circle(img, (cx, cy), 4, cp["color"], -1)
        if 0 <= cx < CAM_W and 0 <= cy < CAM_H:
            cv2.putText(img, cp["label"], (cx + 8, cy - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 3)
            cv2.putText(img, cp["label"], (cx + 8, cy - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.55, cp["color"], 2)

# Pre-render static base track with centerline and checkpoint gates
base_track = ref.copy()
cv2.polylines(base_track, [line.astype(np.int32)], True, (255, 255, 0), 2)
for cp in cp_overlays:
    cv2.line(base_track, cp["gate_tr"][0], cp["gate_tr"][1], cp["color"], 3)
    tx, ty = cp["c_tr"]
    cv2.circle(base_track, (tx, ty), 6, (0, 0, 0), -1)
    cv2.circle(base_track, (tx, ty), 4, cp["color"], -1)
    cv2.putText(base_track, cp["label"], (tx + 8, ty - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 3)
    cv2.putText(base_track, cp["label"], (tx + 8, ty - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.45, cp["color"], 1)

cars = {name: {"laps": 0, "progress": None, "previous": None, "cp": 0, "status": "WAITING"} for name in CAR_CONFIGS}

def update(name, p):
    c = cars[name]; prev = c["previous"]
    if prev is None:
        c["previous"] = c["progress"] = p
        c["status"] = "RACING"
        return
    fwd_delta = (p - prev) % 100.0
    bwd_delta = (prev - p) % 100.0
    if fwd_delta > 25.0 and bwd_delta > 25.0:
        c["status"] = "JUMP REJECTED"
        c["previous"] = p
        return
    if bwd_delta >= 4.0 and bwd_delta <= 25.0:
        c["status"] = "REVERSE"
        c["previous"] = c["progress"] = p
        return
    c["previous"] = c["progress"] = p
    c["status"] = "RACING"

    # Sequential checkpoint tracking across the 4 checkpoints
    if c["cp"] == 0:
        if (prev < 25.0 <= p) or (18.0 <= p <= 35.0):
            c["cp"] = 1
            print(f"{name} Checkpoint 1/4 (25%) cleared")
    elif c["cp"] == 1:
        if (prev < 50.0 <= p) or (43.0 <= p <= 60.0):
            c["cp"] = 2
            print(f"{name} Checkpoint 2/4 (50%) cleared")
    elif c["cp"] == 2:
        if (prev < 75.0 <= p) or (68.0 <= p <= 85.0):
            c["cp"] = 3
            print(f"{name} Checkpoint 3/4 (75%) cleared")

    # Checkpoint 4 (100% / Finish line crossing from >85% to <15%)
    if prev >= 85.0 and p <= 15.0:
        if c["cp"] == 3:
            c["laps"] += 1
            print(f"{name} LAP {c['laps']} (All 4 checkpoints cleared!)")
        else:
            print(f"{name} finish rejected: checkpoints incomplete ({c['cp']}/4 cleared)")
        c["cp"] = 0

while True:
    ok, frame = cap.read()
    if not ok: print("Frame failed"); break
    draw_checkpoints_cam(frame)
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    track = base_track.copy()
    seen = set()
    for name, cfg, (u, v), contour in detect_blobs(frame, hsv, kernel):
        ug = CAM_W / 2 + (u - CAM_W / 2) * PARALLAX_FACTOR
        vg = CAM_H / 2 + (v - CAM_H / 2) * PARALLAX_FACTOR
        x, y = cv2.perspectiveTransform(np.array([[[ug, vg]]], np.float32), H)[0, 0]
        px, py = int(round(x)), int(round(y))
        if not (0 <= px < w and 0 <= py < h):
            cars[name]["status"] = "OUTSIDE IMAGE"; continue
        seen.add(name)
        if mask[py, px] != 255:
            cars[name]["status"] = "OFF TRACK"; continue
        idx = int(np.argmin(np.sum((line - [x, y]) ** 2, axis=1)))
        progress = float(cum[idx] / length * 100)
        update(name, progress)
        cv2.circle(track, (px, py), 8, cfg["color"], -1)
    for j, (name, c) in enumerate(cars.items()):
        status = c["status"] if name in seen else "NOT DETECTED"
        prog = "--" if c["progress"] is None else f"{c['progress']:.1f}%"
        cv2.putText(track, f"{name} Laps:{c['laps']} Progress:{prog} CP:{c['cp']}/4 {status}", (12, 28 + j * 28), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
    cv2.imshow("HSV camera 960x540", cv2.resize(frame, (960, 540)))
    cv2.imshow("Lap counter 1260x700", cv2.resize(track, (1260, 700)))
    if cv2.waitKey(1) & 0xFF == ord('q'): break
cap.release(); cv2.destroyAllWindows()
