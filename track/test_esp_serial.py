"""
track/test_esp_serial.py - Live Power-Up & Leaderboard Broadcaster / Monitor
=============================================================================
Use this to run real live wireless testing with your Desk ESP32 and Cars!

Real Testing Features:
  1. Auto-connects to Desk ESP32 at 115200 baud.
  2. CONTINUOUS BROADCASTING (30 Hz): Does NOT stop or freeze when hits or power-ups occur!
  3. Real-time live HUD: Displays cars, laps, progress, active power-ups, and hit confirmations live.
  4. Supports full game power-ups (1 to 4) for all cars.
  5. Real-time USB Serial packet inspection.

Interactive Controls:
  [1]     -> Trigger Car 1 (Red) USES power-up
  [2]     -> Trigger Car 2 (Blue) USES power-up
  [3]     -> Trigger Car 3 (Orange) USES power-up
  [P]     -> Re-roll power-ups for all cars
  [O]     -> Trigger an overtake to switch leader positions
  [Space] -> Manually Pause / Resume broadcasting
  [Q]     -> Quit
"""

import sys
import os
import time
import argparse
import random
from pathlib import Path

# Enable ANSI escape codes on Windows 10/11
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

# Ensure track directory in sys.path
_DIR = Path(__file__).resolve().parent
if str(_DIR) not in sys.path:
    sys.path.insert(0, str(_DIR))

from powerup_manager import PowerUpManager

try:
    import serial
    import serial.tools.list_ports
    HAS_PYSERIAL = True
except ImportError:
    HAS_PYSERIAL = False


def auto_detect_com_port():
    if not HAS_PYSERIAL:
        return None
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


class SimulatedCar:
    def __init__(self, car_id, name, speed_pct_per_sec):
        self.car_id = car_id
        self.name = name
        self.speed = speed_pct_per_sec  # progress % per second
        self.progress = (car_id - 1) * 15.0  # staggered start
        self.lap = 1

    def advance(self, dt):
        self.progress += self.speed * dt
        if self.progress >= 100.0:
            self.progress -= 100.0
            self.lap += 1


def main():
    parser = argparse.ArgumentParser(description="SmashKart Continuous ESP-NOW Broadcaster & Race Monitor")
    parser.add_argument("--port", type=str, default="auto", help="COM port (e.g. COM3, auto, or none)")
    parser.add_argument("--baud", type=int, default=115200, help="Baud rate (default: 115200)")
    parser.add_argument("--car1-pow", type=str, default="all",
                        choices=["all", "1", "2", "3", "4", "1,3"],
                        help="Car 1 power-up restriction: 'all' (1-4, default), '1', '2', '3', '4', or '1,3'")
    parser.add_argument("--pause-on-hit", action="store_true", default=False,
                        help="Optional: Pause broadcast when ESP data arrives (default: False - runs continuous)")
    args = parser.parse_args()

    # 1. Connect to USB Serial (or run in pure software simulation if not plugged in)
    ser = None
    port_status = "SIMULATION ONLY (No COM Port)"
    if HAS_PYSERIAL and args.port.lower() != "none":
        port = args.port
        if port == "auto":
            port = auto_detect_com_port()

        if port:
            try:
                ser = serial.Serial(port, args.baud, timeout=0.01, write_timeout=0.01)
                port_status = f"CONNECTED ({port} @ {args.baud})"
            except Exception as e:
                port_status = f"FAILED ({port}: {e})"
        else:
            port_status = "STANDBY (No USB-UART plugged in)"

    # 2. Initialize 3 simulated cars (Locked: Car 2 is 1st, Car 1 is 2nd, Car 3 is 3rd)
    cars = {
        2: SimulatedCar(2, "Car 2 Blue  ", speed_pct_per_sec=7.0),
        1: SimulatedCar(1, "Car 1 Red   ", speed_pct_per_sec=7.0),
        3: SimulatedCar(3, "Car 3 Orange", speed_pct_per_sec=7.0),
    }
    cars[2].progress = 55.0
    cars[1].progress = 35.0
    cars[3].progress = 15.0

    # Configure allowed power-ups for real testing
    if args.car1_pow == "1":
        car1_allowed = [1]
    elif args.car1_pow == "2":
        car1_allowed = [2]
    elif args.car1_pow == "3":
        car1_allowed = [3]
    elif args.car1_pow == "4":
        car1_allowed = [4]
    elif args.car1_pow == "1,3":
        car1_allowed = [1, 3]
    else:
        car1_allowed = [1, 2, 3, 4]  # Full real game power-ups

    allowed_map = {1: car1_allowed} if args.car1_pow != "all" else None
    mgr = PowerUpManager(allowed_powerups=allowed_map)

    # Initial load of power-ups for testing
    mgr.cars[2]["powerup"] = 2                         # Car 2 (Blue Shell)
    mgr.cars[1]["powerup"] = random.choice(car1_allowed) # Car 1
    mgr.cars[3]["powerup"] = 1                         # Car 3 (Green Shell)

    is_paused = False
    latest_event_data = None
    latest_event_time = 0
    packets_sent = 0

    last_render_time = time.time()
    last_loop_time = time.time()

    try:
        while True:
            now = time.time()
            dt = now - last_loop_time
            last_loop_time = now

            # 3. Non-blocking keyboard input
            if HAS_MSVCRT and msvcrt.kbhit():
                ch = msvcrt.getch()
                try:
                    key = ch.decode('utf-8').lower()
                except Exception:
                    key = ""

                if key == '1':
                    ev = mgr.use_powerup(1, source="KEYBOARD-1")
                    if ev:
                        latest_event_data = ev
                        latest_event_time = now
                        if args.pause_on_hit:
                            is_paused = True
                elif key == '2':
                    ev = mgr.use_powerup(2, source="KEYBOARD-2")
                    if ev:
                        latest_event_data = ev
                        latest_event_time = now
                        if args.pause_on_hit:
                            is_paused = True
                elif key == '3':
                    ev = mgr.use_powerup(3, source="KEYBOARD-3")
                    if ev:
                        latest_event_data = ev
                        latest_event_time = now
                        if args.pause_on_hit:
                            is_paused = True
                elif key == 'p':
                    # Roll new random powerups (1..4)
                    for cid in [1, 2, 3]:
                        mgr.cars[cid]["powerup"] = mgr.roll_powerup(cid)
                    mgr._log(f">> [KEY P] Re-rolled power-ups! C1:#{mgr.cars[1]['powerup']}, C2:#{mgr.cars[2]['powerup']}, C3:#{mgr.cars[3]['powerup']}")
                elif key == 'o':
                    # Swap speeds to simulate overtaking
                    cars[1].speed, cars[2].speed = cars[2].speed, cars[1].speed
                    mgr._log(">> [OVERTAKE] Speed boost triggered! Race order shifting.")
                elif key == ' ':
                    is_paused = not is_paused
                    if not is_paused:
                        mgr._log(">> Resumed race movement and 30Hz broadcasting.")
                    else:
                        mgr._log(">> Paused manually.")
                elif key == 'q':
                    print("\nExiting simulator.")
                    break

            # 4. Check for incoming signals from Desk ESP (e.g. Car triggered power-up via radio)
            if ser:
                events = mgr.process_incoming_serial(ser)
                if events:
                    latest_event_data = events[-1]
                    latest_event_time = now
                    # IN REAL TESTING: NEVER STOP BROADCASTING ON HITS / DEPLOYS!
                    if args.pause_on_hit:
                        is_paused = True

            # 5. Advance car movement ONLY IF NOT MANUALLY PAUSED
            if not is_paused:
                for c in cars.values():
                    c.advance(dt)
                    mgr.update_progress(c.car_id, c.lap, c.progress)

            # 6. Leaderboard Ranking
            sorted_cars = sorted(cars.values(), key=lambda c: (c.lap * 100.0 + c.progress), reverse=True)
            p1_car = sorted_cars[0].car_id
            p2_car = sorted_cars[1].car_id
            p3_car = sorted_cars[2].car_id

            # 7. Build current 9-byte packet
            packet, (p1_pow, p2_pow, p3_pow) = mgr.build_packet(p1_car, p2_car, p3_car)

            # --- CONTINUOUS 30 Hz BROADCAST ---
            if not is_paused and ser and ser.is_open:
                try:
                    ser.write(packet)
                    packets_sent += 1
                except Exception as e:
                    port_status = f"SERIAL ERROR: {e}"

            # 8. Render clean in-place console dashboard every 120 ms
            if now - last_render_time >= 0.12:
                last_render_time = now

                broadcast_status = "MANUALLY PAUSED" if is_paused else "ACTIVE (30 Hz CONTINUOUS)"

                dashboard = []
                dashboard.append("=" * 80)
                dashboard.append("      SMASHKART LIVE ESP-NOW BROADCASTER & TELEMETRY MONITOR (REAL MODE) ")
                dashboard.append("=" * 80)
                dashboard.append(f" USB Port : {port_status:<26} | Broadcast : {broadcast_status:<26} | TX Pkts: {packets_sent}")
                dashboard.append(" Controls : [Space] Pause/Resume | [P] Re-roll Pow | [1/2/3] Test Use | [Q] Quit")
                dashboard.append("-" * 80)

                # =========================================================================
                # REAL-TIME EVENT BANNER: SHOWN FOR 4 SECONDS WITHOUT STOPPING BROADCAST
                # =========================================================================
                if latest_event_data and (now - latest_event_time < 4.0):
                    cid = latest_event_data["car_id"]
                    raw_msg = latest_event_data["raw"]
                    src = latest_event_data["source"]
                    ts = latest_event_data["ts"]

                    hit_cid = latest_event_data.get("hit_car_id")
                    pow_used = latest_event_data.get("powerup_id") or latest_event_data.get("old_pow") or 0
                    pow_suffix = f" with Power-Up #{pow_used}" if pow_used > 0 else ""

                    dashboard.append(">> " + "=" * 74 + " <<")
                    dashboard.append(f">>   [LIVE EVENT] INCOMING ESP RADIO SIGNAL DECODED AT {ts}!   <<")
                    dashboard.append(">> " + "=" * 74 + " <<")
                    dashboard.append(f"  Source Device         : {src}")
                    dashboard.append(f"  Raw Signal Decoded    : '{raw_msg}'")
                    dashboard.append(f"  Attacking Car         : Car {cid} ({cars[cid].name.strip()})")

                    if hit_cid and hit_cid in cars:
                        dashboard.append(f"  Target Car HIT        : Car {hit_cid} ({cars[hit_cid].name.strip()}) -> 💥 HIT CONFIRMED{pow_suffix}!")

                    if pow_used > 0:
                        dashboard.append(f"  Power-Up Deployed     : #{pow_used} (ACTIVE -> CONSUMED -> RESET TO 0)")
                    dashboard.append(f"  Broadcast State       : CONTINUOUS 30 Hz (RUNNING UNINTERRUPTED)")
                    dashboard.append("-" * 80)
                elif is_paused:
                    dashboard.append(">> " + "-" * 74 + " <<")
                    dashboard.append(">>   BROADCAST PAUSED MANUALLY. Press [SPACE] to resume!   <<")
                    dashboard.append(">> " + "-" * 74 + " <<")
                else:
                    dashboard.append("  [RACE ACTIVE] Broadcasting at 30 Hz... Waiting for Car trigger (or keys 1/2/3)")

                dashboard.append("-" * 80)
                dashboard.append(f"{'POS':<4} {'CAR NAME':<14} {'LAP':<6} {'PROGRESS':<22} {'ACTIVE POWER-UP':<26}")
                dashboard.append("-" * 80)

                for rank_idx, car_obj in enumerate(sorted_cars):
                    pos_str = f"P{rank_idx + 1}"
                    cid = car_obj.car_id
                    pow_num = mgr.get_powerup(cid)
                    if pow_num == 0:
                        pow_str = "0  (EMPTY / No Power-Up)"
                    else:
                        pow_str = f"#{pow_num} (READY - Press {cid} to Use)"

                    # Checkpoint indicator
                    box_str = ""
                    if car_obj.progress >= 70.0:
                        box_str = "[Past 30% & 70%]"
                    elif car_obj.progress >= 30.0:
                        box_str = "[Past 30%]"
                    else:
                        box_str = "[Before 30%]"

                    prog_display = f"{car_obj.progress:5.1f}% {box_str:<16}"
                    dashboard.append(f"{pos_str:<4} {car_obj.name:<14} L{car_obj.lap:<4} {prog_display:<22} {pow_str}")

                dashboard.append("-" * 80)
                dashboard.append(f"CURRENT 9-BYTE PACKET: 0xAA 0x55 | P1:{p1_car} P2:{p2_car} P3:{p3_car} | Pow1:{p1_pow} Pow2:{p2_pow} Pow3:{p3_pow}")
                dashboard.append("-" * 80)

                # LIVE USB SERIAL TRAFFIC (RAW BYTES RECEIVED FROM DESK ESP)
                dashboard.append("LIVE USB-SERIAL FROM DESK ESP (LATEST INCOMING DATA):")
                if mgr.raw_rx_history:
                    for line in mgr.raw_rx_history[-3:]:
                        dashboard.append("  [RX] " + line)
                else:
                    dashboard.append("  [RX] (No incoming lines yet - send data from ESP)")

                dashboard.append("-" * 80)
                if mgr.recent_events:
                    dashboard.append("EVENT HISTORY:")
                    for ev in mgr.recent_events[-3:]:
                        dashboard.append("  " + ev)

                # Clear and rewrite in place using ANSI cursor home
                print("\033[H\033[J" + "\n".join(dashboard))

            time.sleep(0.033)  # ~30 Hz transmission rate
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        if ser:
            ser.close()
            print("Serial port closed.")


if __name__ == "__main__":
    main()
