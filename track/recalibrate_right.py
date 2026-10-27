import cv2, numpy as np
from hybrid_config import *

cap = camera()
saved = False
print("Align camera to the Right half (tags 0, 1, 2, 3). Press S to save; Q to quit.")

while True:
    ok, frame = cap.read()
    if not ok: break
    hom = make_H(frame, HALVES['right'])
    view = frame.copy()
    corners, ids, _ = detector().detectMarkers(frame)
    if ids is not None:
        cv2.aruco.drawDetectedMarkers(view, corners, ids)
    if hom is not None:
        warp = cv2.warpPerspective(frame, hom, (W, H))
        cv2.imshow('Right Live Warp Preview', cv2.resize(warp, (900, 500)))
    cv2.imshow('Live Camera Feed', cv2.resize(view, (960, 540)))
    key = cv2.waitKey(1) & 0xFF
    if key == ord('s') and hom is not None:
        np.save(P / 'H_right_live.npy', hom)
        saved = True
        print('Saved H_right_live.npy successfully!')
    if key == ord('q'): break

cap.release()
cv2.destroyAllWindows()
if not saved: print('WARNING: No live calibration saved')
