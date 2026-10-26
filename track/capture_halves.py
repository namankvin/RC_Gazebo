import cv2
import sys
import numpy as np

from hybrid_config import *

# --------------------------------------------------
# 1. Validate arguments
# --------------------------------------------------
side = sys.argv[1].lower() if len(sys.argv) > 1 else ""

if side not in HALVES:
    raise SystemExit("Usage: python capture_halves.py right OR left")

cap = camera()
if cap is None or not cap.isOpened():
    raise SystemExit("ERROR: Could not open camera")

# Create detector once, not on every frame
aruco_detector = detector()

hom = None
saved = False

try:
    while True:
        ok, frame = cap.read()

        if not ok or frame is None:
            print("ERROR: Failed to read camera frame")
            break

        fh, fw = frame.shape[:2]

        # ------------------------------------------
        # 2. Detect markers for visual diagnostics
        # ------------------------------------------
        view = frame.copy()
        corners, ids, _ = aruco_detector.detectMarkers(frame)

        if ids is not None and len(ids):
            cv2.aruco.drawDetectedMarkers(view, corners, ids)

            ids_text = ",".join(map(str, ids.flatten()))
            cv2.putText(
                view, f"IDs: {ids_text}",
                (15, 30), cv2.FONT_HERSHEY_SIMPLEX,
                0.7, (0, 255, 0), 2
            )

        # ------------------------------------------
        # 3. Compute homography until valid
        # ------------------------------------------
        if hom is None:
            candidate = make_H(frame, HALVES[side])

            if candidate is not None:
                candidate = np.asarray(candidate, dtype=np.float64)

                if candidate.shape != (3, 3):
                    print("WARNING: Invalid homography shape:",
                          candidate.shape)
                elif not np.isfinite(candidate).all():
                    print("WARNING: Homography contains NaN/Inf")
                elif abs(np.linalg.det(candidate)) < 1e-12:
                    print("WARNING: Homography is singular")
                else:
                    hom = candidate
                    print(f"\nHomography acquired for {side}")
                    print(hom)
                    print("Camera frame:", fw, "x", fh)
                    print("Output canvas:", W, "x", H)

        # ------------------------------------------
        # 4. Warp and inspect
        # ------------------------------------------
        if hom is not None:
            warped = cv2.warpPerspective(
                frame,
                hom,
                (int(W), int(H)),
                flags=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_CONSTANT,
                borderValue=(0, 0, 0)
            )

            # Percentage of output pixels receiving valid
            # source-image data. Helps diagnose black output.
            source_mask = np.full((fh, fw), 255, dtype=np.uint8)
            valid = cv2.warpPerspective(
                source_mask, hom, (int(W), int(H)),
                flags=cv2.INTER_NEAREST
            )

            coverage = 100.0 * np.count_nonzero(valid) / valid.size

            preview = cv2.resize(
                warped, (900, 500),
                interpolation=cv2.INTER_AREA
            )

            cv2.putText(
                preview, f"Coverage: {coverage:.1f}%",
                (12, 28), cv2.FONT_HERSHEY_SIMPLEX,
                0.7, (0, 255, 0), 2
            )

            cv2.imshow("Global warp preview", preview)
        else:
            # Make it obvious that the transform has not
            # been computed instead of silently showing nothing.
            waiting = np.zeros((400, 600, 3), dtype=np.uint8)
            cv2.putText(
                waiting, "Waiting for valid homography",
                (25, 190), cv2.FONT_HERSHEY_SIMPLEX,
                0.8, (0, 200, 255), 2
            )
            cv2.imshow("Global warp preview", waiting)

        cv2.imshow(
            "Camera",
            cv2.resize(view, (960, 540))
        )

        key = cv2.waitKey(1) & 0xFF

        # ------------------------------------------
        # 5. Save only after a valid transform exists
        # ------------------------------------------
        if key == ord("s"):
            if hom is None:
                print("Cannot save: homography not available")
                continue

            warped = cv2.warpPerspective(
                frame, hom, (int(W), int(H))
            )

            valid = cv2.warpPerspective(
                np.full((fh, fw), 255, dtype=np.uint8),
                hom, (int(W), int(H)),
                flags=cv2.INTER_NEAREST
            )

            np.save(P / f"H_{side}.npy", hom)

            image_ok = cv2.imwrite(
                str(P / f"{side}_warped.png"), warped
            )
            mask_ok = cv2.imwrite(
                str(P / f"{side}_valid.png"), valid
            )

            if image_ok and mask_ok:
                saved = True
                print(f"Saved {side} homography, warp and mask")
                print(f"Valid canvas coverage: "
                      f"{100*np.count_nonzero(valid)/valid.size:.1f}%")
            else:
                print("ERROR: Failed to write one or more images")

        elif key == ord("r"):
            # Recalculate if the camera or markers have moved
            hom = None
            print("Homography reset; recalculating...")

        elif key == ord("q"):
            break

finally:
    cap.release()
    cv2.destroyAllWindows()

if not saved:
    print("WARNING: No capture saved")