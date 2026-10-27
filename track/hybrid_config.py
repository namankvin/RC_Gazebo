import cv2, numpy as np
from pathlib import Path
P=Path(__file__).resolve().parent
CAMERA_INDEX=0; CAM_W=1920; CAM_H=1080
W=1800; H=1000; PX_PER_M=100/0.3048
# Example ONLY: overwrite with measured centres in metres (x,y)
TAG_XY={0:(0.,0.),1:(18*.3048,0.),2:(0.,10*.3048),
        3:(18*.3048,10*.3048),4:(0.,20*.3048),5:(18*.3048,20*.3048)}
# Physical markers: TL=0, TR=1, BR=2, BL=3
HALVES = {
    'right': [0, 1, 2, 3],
    'left':  [4, 0, 3, 5]
}

# Note: 'right/left' labels are arbitrary; example halves split along Y.
CAR_CONFIGS={
 'Car 1 Red':[(np.array([0,120,50]),np.array([10,255,255])),
              (np.array([168,120,50]),np.array([179,255,255]))],
 'Car 2 Blue':[(np.array([100,120,50]),np.array([128,255,255]))],
 'Car 3 Green':[(np.array([42,100,50]),np.array([82,255,255]))]}
COLORS={'Car 1 Red':(0,0,255),'Car 2 Blue':(255,0,0),'Car 3 Green':(0,255,0)}
def camera():
 cap=cv2.VideoCapture(CAMERA_INDEX,cv2.CAP_DSHOW)
 if not cap.isOpened(): raise RuntimeError('Webcam unavailable')
 cap.set(cv2.CAP_PROP_FOURCC,cv2.VideoWriter_fourcc(*'MJPG'))
 cap.set(cv2.CAP_PROP_FRAME_WIDTH,CAM_W);cap.set(cv2.CAP_PROP_FRAME_HEIGHT,CAM_H)
 cap.set(cv2.CAP_PROP_FPS,30)
 cap.set(cv2.CAP_PROP_AUTO_WB,0);cap.set(cv2.CAP_PROP_WB_TEMPERATURE,5500)
 cap.set(cv2.CAP_PROP_BRIGHTNESS,100)
 return cap
def detector():
 params=cv2.aruco.DetectorParameters()
 params.cornerRefinementMethod=cv2.aruco.CORNER_REFINE_SUBPIX
 return cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50),params)
def xy_to_pixel(x,y):return np.array([x*PX_PER_M,y*PX_PER_M],dtype=np.float32)
def pixel_to_xy(px,py):return (float(px / PX_PER_M), float(py / PX_PER_M))
def make_H(frame, ids_needed):
    corners, ids, _ = detector().detectMarkers(frame)
    if ids is None:
        return None

    found = {int(i): c[0].mean(axis=0) for c, i in zip(corners, ids.flatten())}
    if not all(i in found for i in ids_needed):
        return None

    # Source points in live camera frame (TL, TR, BR, BL)
    src = np.float32([found[i] for i in ids_needed])

    # Determine split position along the width axis (X)
    half_W = W / 2.0

    # If the tag set belongs to the left half:
    if ids_needed == HALVES['left']:
        dst = np.float32([
            [0, 0],            # Top-Left of Left half
            [half_W - 1, 0],   # Top-Right of Left half (center seam)
            [half_W - 1, H-1], # Bottom-Right of Left half (center seam)
            [0, H - 1]         # Bottom-Left of Left half
        ])
    # If the tag set belongs to the right half:
    else:
        dst = np.float32([
            [half_W, 0],       # Top-Left of Right half (center seam)
            [W - 1, 0],        # Top-Right of Right half
            [W - 1, H - 1],    # Bottom-Right of Right half
            [half_W, H - 1]    # Bottom-Left of Right half (center seam)
        ])

    return cv2.getPerspectiveTransform(src, dst)

def load_progress():
 line=np.load(P/'dense_centerline.npy');cum=np.load(P/'cumulative_distance.npy')
 length=float(np.load(P/'lap_length.npy'))
 mask=cv2.imread(str(P/'track_mask.png'),0)
 if mask is None:raise FileNotFoundError('track_mask.png')
 return line,cum,length,mask
def progress_at(x,y,line,cum,length,mask):
 ix,iy=round(x),round(y)
 if not (0<=ix<mask.shape[1] and 0<=iy<mask.shape[0]):return None
 if mask[iy,ix]!=255:return None
 idx=int(np.argmin(np.sum((line-np.array([x,y]))**2,axis=1)))
 return float(cum[idx]/length*100)
