"""
track/test_esp_serial.py - Interactive No-OpenCV Simulator & Desk ESP32 Monitor
===============================================================================
Run this to test your Desk ESP32 and Car ESPs completely without camera or OpenCV!

Features:
  1. Auto-detects Desk ESP COM port at 115200 baud.
  2. Automatically STOPS BROADCASTING and FREEZES simulation whenever ESP data arrives.
  3. Displays complete before-and-after data (Car ID, old power-up, new power-up = 0, HEX packet).
  4. Press [Space] to resume broadcasting and race movement.

Interactive Controls:
  [1]     -> Trigger Car 1 (Red) USES power-up (stops broadcast to show data)
  [2]     -> Trigger Car 2 (Blue) USES power-up (stops broadcast to show data)
  [3]     -> Trigger Car 3 (Orange) USES power-up (stops broadcast to show data)
  [Space] -> Resume / Pause broadcasting & race movement
  [P]     -> Re-roll random power-ups for ALL cars immediately
  [O]     -> Trigger an Overtake (swaps race leader)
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
    parser = argparse.ArgumentParser(description="SmashKart Interactive Power-Up & Leaderboard Simulator")
    parser.add_argument("--port", type=str, default="auto", help="COM port (e.g. COM3, auto, or none)")
    parser.add_argument("--baud", type=int, default=115200, help="Baud rate (default: 115200)")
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
    # Stagger initial positions so Car 2 leads Car 1, and Car 1 leads Car 3
    cars[2].progress = 55.0
    cars[1].progress = 35.0
    cars[3].progress = 15.0

    mgr = PowerUpManager()
    # Pre-load cars with power-ups initially so user can test the reset right away!
    mgr.cars[2]["powerup"] = 4  # Car 2 (1st place)
    mgr.cars[1]["powerup"] = 2  # Car 1 (2nd place)
    mgr.cars[3]["powerup"] = 1  # Car 3 (3rd place)

    is_paused = False
    paused_event_data = None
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
                        is_paused = True
                        paused_event_data = ev
                elif key == '2':
                    ev = mgr.use_powerup(2, source="KEYBOARD-2")
                    if ev:
                        is_paused = True
                        paused_event_data = ev
                elif key == '3':
                    ev = mgr.use_powerup(3, source="KEYBOARD-3")
                    if ev:
                        is_paused = True
                        paused_event_data = ev
                elif key == 'p':
                    # Roll random powerups for all cars
                    for cid in [1, 2, 3]:
                        mgr.cars[cid]["powerup"] = random.randint(1, 4)
                    mgr._log(">> [KEY P] Rolled new power-ups for all 3 cars!")
                elif key == 'o':
                    # Swap speeds to simulate overtaking
                    cars[1].speed, cars[2].speed = cars[2].speed, cars[1].speed
                    mgr._log(">> [OVERTAKE] Speed boost triggered! Race order shifting.")
                elif key == ' ':
                    is_paused = not is_paused
                    if not is_paused:
                        paused_event_data = None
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
                    # IMMEDIATELY STOP BROADCASTING & FREEZE SIMULATION WHEN ESP SENDS DATA!
                    is_paused = True
                    paused_event_data = events[-1]

            # 5. Advance car movement ONLY IF NOT PAUSED
            if not is_paused:
                for c in cars.values():
                    c.advance(dt)
                    mgr.update_progress(c.car_id, c.lap, c.progress)

            # 6. Leaderboard Ranking: Car 2 is ALWAYS 1st (P1), Car 1 is ALWAYS 2nd (P2), Car 3 is 3rd (P3)
            sorted_cars = [cars[2], cars[1], cars[3]]
            p1_car = 2
            p2_car = 1
            p3_car = 3

            # 7. Build current 9-byte packet
            packet, (p1_pow, p2_pow, p3_pow) = mgr.build_packet(p1_car, p2_car, p3_car)

            # --- CRITICAL TEST RULE: STOP BROADCASTING WHEN PAUSED ON ESP DATA ---
            if not is_paused and ser and ser.is_open:
                try:
                    ser.write(packet)
                    packets_sent += 1
                except Exception as e:
                    port_status = f"SERIAL ERROR: {e}"

            # 8. Render clean in-place console dashboard every 120 ms
            if now - last_render_time >= 0.12:
                last_render_time = now

                broadcast_status = "STOPPED (Paused on ESP Data)" if is_paused else "ACTIVE (30 Hz)"

                dashboard = []
                dashboard.append("=" * 80)
                dashboard.append("      SMASHKART ESP-NOW POWER-UP & LEADERBOARD MONITOR (NO-OPENCV)    ")
                dashboard.append("=" * 80)
                dashboard.append(f" USB Port : {port_status:<26} | Broadcast : {broadcast_status:<24} | TX Pkts: {packets_sent}")
                dashboard.append(" Controls : [Space] Resume/Pause | [P] Re-roll Pow | [1/2/3] Test Use | [Q] Quit")
                dashboard.append("-" * 80)

                # =========================================================================
                # FROZEN DATA CARD: SHOWN WHEN SIMULATION & BROADCAST STOP ON ESP DATA
                # =========================================================================
                if is_paused and paused_event_data:
                    cid = paused_event_data["car_id"]
                    old_p = paused_event_data["old_pow"]
                    new_p = paused_event_data["new_pow"]
                    raw_msg = paused_event_data["raw"]
                    src = paused_event_data["source"]
                    ts = paused_event_data["ts"]
                    had_p = paused_event_data["had_powerup"]

                    hex_bytes = " ".join(f"0x{b:02X}" for b in packet)

                    dashboard.append(">> " + "=" * 74 + " <<")
                    dashboard.append(f">>   [BROADCAST STOPPED] INCOMING ESP RADIO DATA RECEIVED AT {ts}!   <<")
                    dashboard.append(">> " + "=" * 74 + " <<")
                    dashboard.append(f"  Source Device         : {src}")
                    dashboard.append(f"  Raw Signal Decoded    : '{raw_msg}'")
                    dashboard.append(f"  Attacking Car         : Car {cid} ({cars[cid].name.strip()})")

                    hit_cid = paused_event_data.get("hit_car_id")
                    pow_used = paused_event_data.get("powerup_id") or paused_event_data.get("old_pow") or 0
                    pow_suffix = f" with Power-Up #{pow_used}" if pow_used > 0 else ""
                    if hit_cid and hit_cid in cars:
                        dashboard.append(f"  Target Car HIT        : Car {hit_cid} ({cars[hit_cid].name.strip()}) -> 💥 HIT CONFIRMED{pow_suffix}!")

                    if had_p:
                        dashboard.append(f"  Power-Up Deployed     : #{old_p} (ACTIVE -> CONSUMED)")
                        dashboard.append(f"  Updated Power-Up Slot : #{new_p} (RESET TO EMPTY / 0)")
                    else:
                        if pow_used > 0:
                            dashboard.append(f"  Power-Up Deployed     : #{pow_used} (Reported by ESP Radio)")
                            dashboard.append(f"  Updated Power-Up Slot : 0 (EMPTY)")
                        else:
                            dashboard.append(f"  Previous Power-Up     : 0 (WAS ALREADY EMPTY)")
                            dashboard.append(f"  Updated Power-Up Slot : 0 (EMPTY)")
                    dashboard.append(f"  Car Track Position    : Lap {cars[cid].lap} @ {cars[cid].progress:.1f}%")
                    dashboard.append(f"  Leaderboard Ranking   : P1: Car {p1_car} | P2: Car {p2_car} | P3: Car {p3_car}")
                    dashboard.append(f"  Latest Packet (HEX)   : {hex_bytes}")
                    dashboard.append(f"  Broadcast State       : COMPLETELY HALTED (No USB packets being sent)")
                    dashboard.append("-" * 80)
                    dashboard.append("  >>> BROADCAST IS STOPPED FOR INSPECTION. Press [SPACE] to resume! <<<")
                    dashboard.append("=" * 80)
                elif is_paused:
                    dashboard.append(">> " + "-" * 74 + " <<")
                    dashboard.append(">>   SIMULATION & BROADCAST PAUSED MANUALLY. Press [SPACE] to resume!   <<")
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
