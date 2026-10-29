"""
track/sniff_esp.py - Real-Time Desk ESP & Radio Sniffer / Diagnostic Tool
========================================================================
Use this standalone tool to diagnose and verify data from your ESPs.

Features:
  1. Auto-connects to your Desk ESP USB COM port at 115200 baud.
  2. Sends the 9-byte telemetry broadcast at 30 Hz so the radio network is alive.
  3. Displays every single incoming raw line from the Desk ESP in real-time.
  4. AUTOMATICALLY STOPS BROADCASTING when an ESP power-up code is received!
  5. Press [Space] to resume broadcasting, or [Q] to quit.

Run:
  python track/sniff_esp.py
  (or: python track/sniff_esp.py --port COM3)
"""

import sys
import os
import time
import argparse
from pathlib import Path

# Enable ANSI escape codes on Windows
if os.name == 'nt':
    os.system('')
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Windows non-blocking keyboard input
try:
    import msvcrt
    HAS_MSVCRT = True
except ImportError:
    HAS_MSVCRT = False

try:
    import serial
    import serial.tools.list_ports
except ImportError:
    print("ERROR: pyserial is not installed. Please run: pip install pyserial")
    sys.exit(1)


def auto_detect_com_port():
    try:
        ports = list(serial.tools.list_ports.comports())
        for p in ports:
            desc = (p.description or "").lower()
            hwid = (p.hwid or "").lower()
            if any(k in desc or k in hwid for k in ["ch340", "cp210", "ftdi", "usb serial", "uart", "esp"]):
                return p.device
        if ports:
            return ports[0].device
    except Exception:
        pass
    return None


def main():
    parser = argparse.ArgumentParser(description="SmashKart ESP Real-Time Diagnostic Sniffer")
    parser.add_argument("--port", type=str, default="auto", help="COM port (default: auto)")
    parser.add_argument("--baud", type=int, default=115200, help="Baud rate (default: 115200)")
    args = parser.parse_args()

    port = args.port
    if port == "auto":
        port = auto_detect_com_port()

    if not port:
        print("ERROR: No USB-Serial COM port detected! Please plug in your Desk ESP.")
        sys.exit(1)

    print("=" * 76)
    print("        SMASHKART DESK ESP REAL-TIME TRAFFIC SNIFFER")
    print("=" * 76)
    print(f"Connecting to : {port} @ {args.baud} baud...")

    try:
        ser = serial.Serial(port, args.baud, timeout=0.01)
    except Exception as e:
        print(f"FAILED to open {port}: {e}")
        sys.exit(1)

    print(f"CONNECTED to {port} successfully!")
    print("Listening for incoming data from Desk ESP and Car radio...")
    print("Sending 30 Hz test telemetry packets [P1:Car 2(Pow4), P2:Car 1(Pow2), P3:Car 3(Pow1)]")
    print("Rule: Will AUTOMATICALLY STOP BROADCASTING the moment ESP data arrives.")
    print("Controls: [Space] Resume/Pause | [Q] Quit")
    print("-" * 76)

    # 9-byte packet: Car 2 is 1st (holds Pow 4), Car 1 is 2nd (holds Pow 2), Car 3 is 3rd (holds Pow 1)
    p1_car, p2_car, p3_car = 2, 1, 3
    p1_pow, p2_pow, p3_pow = 4, 2, 1
    cksum = (p1_car + p2_car + p3_car + p1_pow + p2_pow + p3_pow) & 0xFF
    packet = bytes([0xAA, 0x55, p1_car, p2_car, p3_car, p1_pow, p2_pow, p3_pow, cksum])

    last_tx_time = 0
    tx_count = 0
    is_broadcasting = True

    try:
        while True:
            now = time.time()

            # Check keyboard input
            if HAS_MSVCRT and msvcrt.kbhit():
                ch = msvcrt.getch()
                try:
                    key = ch.decode('utf-8').lower()
                except Exception:
                    key = ""

                if key == ' ':
                    is_broadcasting = not is_broadcasting
                    state = "RESUMED (Broadcasting at 30 Hz)" if is_broadcasting else "PAUSED (Broadcasting stopped)"
                    print(f"\n>> [MANUAL] Broadcasting {state}.\n")
                elif key == 'q':
                    print("\nStopping sniffer.")
                    break

            # Transmit 9-byte packet at 30 Hz ONLY WHEN BROADCASTING IS ACTIVE
            if is_broadcasting and (now - last_tx_time >= 0.033):
                last_tx_time = now
                ser.write(packet)
                tx_count += 1

            # Read any incoming serial data from ESP
            if ser.in_waiting > 0:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                if line:
                    ts = time.strftime("%H:%M:%S")

                    if line.startswith("USE:") or "USE:" in line:
                        payload = line.split("USE:")[-1].strip()
                        tokens = [t.strip() for t in payload.split(",") if t.strip()]
                        car_id = None
                        hit_id = None
                        pow_id = None

                        for tok in tokens:
                            if tok.startswith("HIT:"):
                                hit_id = tok[4:].strip()
                            elif tok.startswith("POW:"):
                                pow_id = tok[4:].strip()
                            else:
                                if car_id is None:
                                    car_id = tok

                        # --- AUTOMATICALLY STOP BROADCASTING ---
                        is_broadcasting = False

                        pow_info = f" with Power-Up #{pow_id}" if pow_id else ""

                        print("\n" + "=" * 76)
                        print(f" >>> [{ts}] [CAR RADIO DETECTED] INCOMING CODE FROM ESP: '{line}' <<<")
                        print("=" * 76)
                        print(f"  Attacking Car        : Car {car_id}")
                        if hit_id:
                            print(f"  Target Car HIT       : Car {hit_id} -> 💥 HIT CONFIRMED{pow_info}!")
                        if pow_id:
                            print(f"  Power-Up ID Used     : #{pow_id}")
                        print(f"  Action Taken         : Power-Up for Car {car_id} -> RESET TO 0 (EMPTY)")
                        print(f"  Raw Packet String    : '{line}'")
                        print(f"  Broadcast Status     : STOPPED (0 Hz - No packets being sent)")
                        print("-" * 76)
                        print("  >>> BROADCASTING IS STOPPED. Press [SPACE] to resume, or [Q] to quit. <<<")
                        print("=" * 76 + "\n")

                    elif "Telemetry broadcast" in line:
                        # Print heartbeat if broadcasting
                        if is_broadcasting and tx_count % 30 == 0:
                            print(f"[{ts}] Desk ESP Heartbeat: Telemetry broadcast active ({tx_count} pkts sent)")
                    else:
                        print(f"[{ts}] ESP says: {line}")

            time.sleep(0.005)
    except KeyboardInterrupt:
        print("\nStopping sniffer...")
    finally:
        ser.close()
        print("COM port closed.")


if __name__ == '__main__':
    main()
