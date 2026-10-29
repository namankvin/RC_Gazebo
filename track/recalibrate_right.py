"""
track/recalibrate_right.py - 4-Tag Right-Half Camera Calibration Tool
=====================================================================
Detects the 4 ArUco markers bounding the Right-Half live zone (Tags 0, 1, 2, 3):
  - Tag 0: Top-Left (Center Seam Top)      -> mapped to (900, 0)
  - Tag 1: Top-Right (Outer Top Corner)    -> mapped to (1800, 0)
  - Tag 2: Bottom-Right (Outer Bot Corner) -> mapped to (1800, 1000)
  - Tag 3: Bottom-Left (Center Seam Bot)   -> mapped to (900, 1000)

Saves on pressing 'S':
  1. H_right_live.npy, H_right.npy, perspective_matrix.npy
  2. right_warped.png
  3. Updates track_reference.png (seamlessly blending the new live right half)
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
    RIGHT_HALF_TAGS, camera, detector
)

def make_homography(frame, tags_needed):
    corners, ids, _ = detector().detectMarkers(frame)
    if ids is None:
        return None, {}

    found = {int(i): c[0].mean(axis=0) for c, i in zip(corners, ids.flatten())}
    if not all(i in found for i in tags_needed):
        return None, found

    src = np.float32([found[i] for i in tags_needed])
    half_W = W / 2.0  # 900 px

    # Right half maps to [900 .. 1800] px
    dst = np.float32([
        [half_W, 0],       # Top-Left: Tag 0 (center seam top)
        [W - 1, 0],        # Top-Right: Tag 1
        [W - 1, H - 1],    # Bottom-Right: Tag 2
        [half_W, H - 1]    # Bottom-Left: Tag 3 (center seam bottom)
    ])

    H_matrix = cv2.getPerspectiveTransform(src, dst)
    return H_matrix, found

def update_reference_image(warp_frame):
    ref_path = P / "track_reference.png"
    half_W = int(W // 2)

    if ref_path.exists():
        ref_img = cv2.imread(str(ref_path))
    else:
        ref_img = np.zeros((H, W, 3), dtype=np.uint8)
        # Draw placeholder dark mesh on left tunnel half
        for y in range(0, H, 40):
            cv2.line(ref_img, (0, y), (half_W, y), (30, 35, 45), 1)
        for x in range(0, half_W, 40):
            cv2.line(ref_img, (x, 0), (x, H), (30, 35, 45), 1)
        cv2.putText(ref_img, "TUNNEL SECTION (LEFT HALF)", (120, H // 2),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (120, 130, 160), 2)

    # Ensure shape matches (H, W, 3)
    if ref_img.shape[:2] != (H, W):
        ref_img = cv2.resize(ref_img, (W, H))

    # Overwrite right half with the newly warped live camera capture
    ref_img[:, half_W:] = warp_frame[:, half_W:]

    # Draw vibrant center seam line
    cv2.line(ref_img, (half_W, 0), (half_W, H), (0, 220, 255), 2)

    cv2.imwrite(str(ref_path), ref_img)
    return ref_img

def main():
    parser = argparse.ArgumentParser(description="Calibrate Right-Half 4-ArUco Homography")
    parser.add_argument("--tags", type=str, default="0,1,2,3",
                        help="Comma-separated IDs of 4 markers in order: TL,TR,BR,BL (default: 0,1,2,3)")
    parser.add_argument("--camera", type=int, default=CAMERA_INDEX,
                        help=f"Camera index (default: {CAMERA_INDEX})")
    args = parser.parse_args()

    tags_needed = [int(x.strip()) for x in args.tags.split(",")]
    if len(tags_needed) != 4:
        raise ValueError("Must specify exactly 4 marker IDs (TL, TR, BR, BL)")

    print("=" * 70)
    print("RIGHT-HALF 4-ARUCO CAMERA CALIBRATION")
    print("=" * 70)
    print(f"Target Tags (TL, TR, BR, BL) : {tags_needed}")
    print(f"Camera Index                 : {args.camera}")
    print("Keys:")
    print("  [S] : Save calibration matrices, warp image, and reference")
    print("  [Q] : Quit")
    print("=" * 70)

    cap = cv2.VideoCapture(args.camera, cv2.CAP_DSHOW)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open camera at index {args.camera}")

    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAM_W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_H)
    cap.set(cv2.CAP_PROP_FPS, 30)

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
                half_W = int(W // 2)
                cv2.line(warp, (half_W, 0), (half_W, H), (0, 220, 255), 2)
                cv2.imshow("Right Half Warp Preview (900x500)", cv2.resize(warp, (900, 500)))

            cv2.imshow("Live Camera Feed (Align 4 Tags)", cv2.resize(view, (960, 540)))

            key = cv2.waitKey(1) & 0xFF
            if key == ord('s') and H_matrix is not None:
                # Save all candidate matrices for full backward compatibility
                np.save(P / 'H_right_live.npy', H_matrix)
                np.save(P / 'H_right.npy', H_matrix)
                np.save(P / 'perspective_matrix.npy', H_matrix)

                # Save warped frame
                warp = cv2.warpPerspective(frame, H_matrix, (W, H))
                cv2.imwrite(str(P / 'right_warped.png'), warp)

                # Update composite full track reference
                update_reference_image(warp)

                saved = True
                print("\n" + "=" * 60)
                print(">>> CALIBRATION SAVED SUCCESSFULLY! <<<")
                print(f"Saved: H_right_live.npy, H_right.npy, perspective_matrix.npy")
                print(f"Saved: right_warped.png, track_reference.png")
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
