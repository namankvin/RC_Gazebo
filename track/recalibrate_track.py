"""
track/recalibrate_track.py - 4-ArUco Full-Track Camera Calibration Tool
======================================================================
Detects the 4 ArUco markers at the outer corners of the track (DICT_4X4_50):
  - Tag 0: Outer Top-Left Corner     -> mapped to (0, 0)
  - Tag 1: Outer Top-Right Corner    -> mapped to (1800, 0)
  - Tag 2: Outer Bottom-Right Corner -> mapped to (1800, 1000)
  - Tag 3: Outer Bottom-Left Corner  -> mapped to (0, 1000)

Saves on pressing 'S':
  1. perspective_matrix.npy (and backward-compatible H_right_live.npy, H_right.npy)
  2. track_reference.png (saved to both track/ and web/ for live dashboard sync)
"""

import cv2
import numpy as np
import argparse
import sys
from pathlib import Path

# Ensure track directory is in sys.path
_DIR = Path(__file__).resolve().parent
if str(_DIR) not in sys.path:
    sys.path.insert(0, str(_DIR))

from hybrid_config import (
    P, W, H, CAMERA_INDEX, CAM_W, CAM_H,
    TRACK_TAGS, camera, detector
)

def make_homography(frame, tags_needed):
    corners, ids, _ = detector().detectMarkers(frame)
    if ids is None:
        return None, {}

    found = {int(i): c[0].mean(axis=0) for c, i in zip(corners, ids.flatten())}
    if not all(i in found for i in tags_needed):
        return None, found

    src = np.float32([found[i] for i in tags_needed])

    # Full track maps directly to [0..W-1] x [0..H-1]
    dst = np.float32([
        [0, 0],            # Top-Left: Tag 0
        [W - 1, 0],        # Top-Right: Tag 1
        [W - 1, H - 1],    # Bottom-Right: Tag 2
        [0, H - 1]         # Bottom-Left: Tag 3
    ])

    H_matrix = cv2.getPerspectiveTransform(src, dst)
    return H_matrix, found

def save_calibration(frame, H_matrix):
    # 1. Save homography matrices
    np.save(P / 'perspective_matrix.npy', H_matrix)
    np.save(P / 'H_right_live.npy', H_matrix)
    np.save(P / 'H_right.npy', H_matrix)

    # 2. Warp entire frame to standard canvas (1800 x 1000)
    warped = cv2.warpPerspective(frame, H_matrix, (W, H))

    # 3. Save full track reference image in track/ and sync to web/
    ref_path = P / "track_reference.png"
    cv2.imwrite(str(ref_path), warped)

    web_ref = P.parent / "web" / "track_reference.png"
    if web_ref.parent.exists():
        cv2.imwrite(str(web_ref), warped)
        print("Synced track_reference.png to web/ folder!")

    return warped

def main():
    parser = argparse.ArgumentParser(description="Calibrate Full-Track 4-ArUco Homography")
    parser.add_argument("--tags", type=str, default="0,1,2,3",
                        help="Comma-separated IDs of 4 markers in order: TL,TR,BR,BL (default: 0,1,2,3)")
    parser.add_argument("--camera", type=int, default=CAMERA_INDEX,
                        help=f"Camera index (default: {CAMERA_INDEX})")
    args = parser.parse_args()

    tags_needed = [int(x.strip()) for x in args.tags.split(",")]
    if len(tags_needed) != 4:
        raise ValueError("Must specify exactly 4 marker IDs (TL, TR, BR, BL)")

    print("=" * 70)
    print("FULL-TRACK 4-ARUCO CAMERA CALIBRATION")
    print("=" * 70)
    print(f"Target Tags (TL, TR, BR, BL) : {tags_needed}")
    print(f"Camera Index                 : {args.camera}")
    print(f"Canvas Output Size           : {W} x {H} px")
    print("Keys:")
    print("  [S] : Save calibration matrix and track_reference.png")
    print("  [Q] : Quit")
    print("=" * 70)

    # Try DirectShow first, fallback to default backend
    cap = cv2.VideoCapture(args.camera, cv2.CAP_DSHOW)
    if not cap.isOpened():
        cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open camera at index {args.camera}")

    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAM_W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_H)
    cap.set(cv2.CAP_PROP_FPS, 30)
    cap.set(cv2.CAP_PROP_AUTO_WB, 1)

    saved = False

    try:
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                continue

            view = frame.copy()
            H_matrix, found = make_homography(frame, tags_needed)

            # Draw detected markers on feed
            corners, ids, _ = detector().detectMarkers(frame)
            if ids is not None:
                cv2.aruco.drawDetectedMarkers(view, corners, ids)

            # Status HUD
            missing = [t for t in tags_needed if t not in found]
            if not missing and H_matrix is not None:
                status_text = f"ALL 4 TAGS DETECTED: {tags_needed} -> READY TO SAVE [PRESS S]"
                status_col = (0, 255, 0)
            else:
                status_text = f"MISSING TAGS: {missing} (Found: {list(found.keys())})"
                status_col = (0, 0, 255)

            cv2.putText(view, status_text, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.75, status_col, 2)
            cv2.putText(view, "Press [S] to Save | [Q] to Quit", (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)

            # Warp preview if 4 tags detected
            if H_matrix is not None:
                warp = cv2.warpPerspective(frame, H_matrix, (W, H))
                cv2.imshow("Track Warp Preview (900x500)", cv2.resize(warp, (900, 500)))

            cv2.imshow("Live Camera Feed (Align 4 Tags)", cv2.resize(view, (960, 540)))

            key = cv2.waitKey(1) & 0xFF
            if key == ord('s') and H_matrix is not None:
                save_calibration(frame, H_matrix)
                saved = True
                print("\n" + "=" * 60)
                print(">>> CALIBRATION SAVED SUCCESSFULLY! <<<")
                print("Saved: perspective_matrix.npy")
                print("Saved: track_reference.png (synced to web/ directory)")
                print("=" * 60 + "\n")
                break

            if key == ord('q'):
                break

    finally:
        cap.release()
        cv2.destroyAllWindows()

    if not saved:
        print("WARNING: Exited without saving calibration.")

if __name__ == "__main__":
    main()
