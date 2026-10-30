"""
camera/camera_sunlight_tuner.py - Anti-Glare & Sunlight Exposure Calibrator
==========================================================================
Use this tool when direct sunlight, strong spotlights, or window glare falls 
on the track and washes out the car colors (making them white/invisible).

Features:
- Live trackbars for:
    * Exposure (Lowering exposure cuts glare and brings saturated colors back)
    * Brightness & Contrast
    * Saturation
    * Auto-Exposure toggle
- Press [S] to open the native Windows Camera Driver Property Dialog.
- Press [P] to print python code for hybrid_config.py.
- Press [Q] to quit.
"""

import cv2
import sys
import numpy as np

CAMERA_INDEX = int(sys.argv[1]) if len(sys.argv) > 1 else 0

def nothing(x):
    pass

def main():
    print("=" * 65)
    print("  SMASHKARTS SUNLIGHT & ANTI-GLARE CAMERA TUNER")
    print("=" * 65)
    print(f"Opening Camera Index: {CAMERA_INDEX} via DirectShow...")

    cap = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)
    if not cap.isOpened():
        cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        print(f"Error: Could not open camera {CAMERA_INDEX}")
        return

    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
    cap.set(cv2.CAP_PROP_FPS, 30)

    win_name = "Sunlight Tuner (Press S for Driver Settings, Q to Quit)"
    cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(win_name, 1000, 600)

    # In DirectShow, Exposure is typically logarithmic (-13 to -1, or 0 to 10)
    # We map trackbar 0..10 to exposure -10..0
    cv2.createTrackbar("Exposure (-10 to -1)", win_name, 5, 10, nothing)
    cv2.createTrackbar("Auto Exposure (0=OFF, 1=ON)", win_name, 0, 1, nothing)
    cv2.createTrackbar("Brightness", win_name, 128, 255, nothing)
    cv2.createTrackbar("Contrast", win_name, 128, 255, nothing)
    cv2.createTrackbar("Saturation", win_name, 128, 255, nothing)

    print("\nHOW TO FIX SUNLIGHT GLARE:")
    print("1. Set 'Auto Exposure' trackbar to 0 (OFF).")
    print("2. Lower 'Exposure' slider (try value 3, 4, or 5).")
    print("   Notice how the washed-out white patch disappears and rich colors return!")
    print("3. Press [S] to open Windows Camera Control panel for deep tuning.")
    print("4. Press [P] to print recommended config values.")
    print("5. Press [Q] to exit.\n")

    # Initial apply: disable auto exposure for anti-glare
    cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)
    cap.set(cv2.CAP_PROP_EXPOSURE, -6)

    while True:
        ok, frame = cap.read()
        if not ok:
            break

        # Read trackbars
        exp_slider = cv2.getTrackbarPos("Exposure (-10 to -1)", win_name)
        auto_exp = cv2.getTrackbarPos("Auto Exposure (0=OFF, 1=ON)", win_name)
        brightness = cv2.getTrackbarPos("Brightness", win_name)
        contrast = cv2.getTrackbarPos("Contrast", win_name)
        saturation = cv2.getTrackbarPos("Saturation", win_name)

        # Apply settings
        if auto_exp == 1:
            cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.75)
        else:
            cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25) # Manual
            # Map 0..10 to -11..-1
            exp_val = -(11 - exp_slider)
            cap.set(cv2.CAP_PROP_EXPOSURE, exp_val)

        cap.set(cv2.CAP_PROP_BRIGHTNESS, brightness)
        cap.set(cv2.CAP_PROP_CONTRAST, contrast)
        cap.set(cv2.CAP_PROP_SATURATION, saturation)

        # Current hardware values
        cur_exp = cap.get(cv2.CAP_PROP_EXPOSURE)
        cur_bright = cap.get(cv2.CAP_PROP_BRIGHTNESS)

        # Add HUD overlay
        preview = cv2.resize(frame, (960, 540))
        hsv_preview = cv2.cvtColor(preview, cv2.COLOR_BGR2HSV)

        # Draw a small center color swatch to test saturation
        center_hsv = hsv_preview[270, 480]
        hud_text = f"Exp: {cur_exp:.0f} | Bright: {cur_bright:.0f} | AutoExp: {'ON' if auto_exp else 'OFF'}"
        cv2.putText(preview, hud_text, (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 255), 2)
        cv2.putText(preview, "[S] Native Driver Dialog | [P] Print Config | [Q] Quit", (20, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 2)

        cv2.imshow(win_name, preview)

        key = cv2.waitKey(30) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            print("Opening Windows Camera Properties dialog...")
            cap.set(cv2.CAP_PROP_SETTINGS, 1)
        elif key == ord('p'):
            print("\n--- RECOMMENDED CONFIG SETTINGS ---")
            print(f"cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, {0.75 if auto_exp else 0.25})")
            print(f"cap.set(cv2.CAP_PROP_EXPOSURE, {-(11 - exp_slider)})")
            print(f"cap.set(cv2.CAP_PROP_BRIGHTNESS, {brightness})")
            print(f"cap.set(cv2.CAP_PROP_CONTRAST, {contrast})")
            print(f"cap.set(cv2.CAP_PROP_SATURATION, {saturation})")
            print("-----------------------------------\n")

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()

