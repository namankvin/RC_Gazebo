"""
track/powerup_manager.py - SmashKart Lap Checkpoint & Power-Up Manager
=======================================================================
Rules:
1. Every lap has two power-up box checkpoints:
   - Checkpoint 1: at 30% progress
   - Checkpoint 2: at 70% progress
2. At a checkpoint:
   - If the car holds 0 (no power-up): awards a power-up (from allowed_powerups or random 1..4).
   - If the car already holds a power-up (1 to 4): retains the old power-up (no overwrite).
3. When a car uses its power-up:
   - Desk ESP sends notification over USB Serial (e.g. 0xBB <car_id> or USE:<car_id>).
   - Active power-up resets to 0.
4. Broadcasts 9-byte packet to Desk ESP32 at 30 Hz:
   [0xAA, 0x55, P1_car, P2_car, P3_car, P1_pow, P2_pow, P3_pow, Checksum]
   where power-up is 0 when empty, or 1..4 when active.
"""

import time
import struct
import random


class PowerUpManager:
    def __init__(self, allowed_powerups=None):
        # State for Car 1, Car 2, Car 3
        self.cars = {
            1: {"powerup": 0, "lap": 0, "triggered_30": False, "triggered_70": False},
            2: {"powerup": 0, "lap": 0, "triggered_30": False, "triggered_70": False},
            3: {"powerup": 0, "lap": 0, "triggered_30": False, "triggered_70": False},
        }
        # Optional per-car power-up restriction dict, e.g. {1: [1, 3]}
        self.allowed_powerups = allowed_powerups or {}
        self.last_ranking = (1, 2, 3)  # P1, P2, P3 car IDs
        self.recent_events = []
        self.raw_rx_history = []
        self.last_used_alert = ""
        self.last_used_time = 0

    def roll_powerup(self, car_id):
        """Rolls a power-up according to allowed list for this car, or 1..4 by default."""
        if car_id in self.allowed_powerups and self.allowed_powerups[car_id]:
            return random.choice(self.allowed_powerups[car_id])
        return random.randint(1, 4)

    def update_progress(self, car_id, lap, progress):
        """Evaluates checkpoint rules as a car advances around the track."""
        if car_id not in self.cars:
            return

        c = self.cars[car_id]

        # Detect new lap transition
        if lap > c["lap"] or (c["lap"] == lap and progress < 15.0 and (c["triggered_30"] or c["triggered_70"])):
            if lap > c["lap"]:
                c["lap"] = lap
                if c["powerup"] != 0:
                    self._log(f">> [NEW LAP {lap}] Car {car_id} carries over Power-Up #{c['powerup']} from previous lap (retained)")
            # Reset checkpoint triggers for the new lap
            c["triggered_30"] = False
            c["triggered_70"] = False

        # Checkpoint 1: 30% Progress
        if progress >= 30.0 and not c["triggered_30"]:
            c["triggered_30"] = True
            if c["powerup"] == 0:
                c["powerup"] = self.roll_powerup(car_id)
                self._log(f">> [BOX 1 @ 30%] Car {car_id} PICKED UP Power-Up #{c['powerup']} (Lap {lap})")
            else:
                self._log(f">> [BOX 1 @ 30%] Car {car_id} already has Power-Up #{c['powerup']} (kept existing)")

        # Checkpoint 2: 70% Progress
        if progress >= 70.0 and not c["triggered_70"]:
            c["triggered_70"] = True
            if c["powerup"] == 0:
                c["powerup"] = self.roll_powerup(car_id)
                self._log(f">> [BOX 2 @ 70%] Car {car_id} PICKED UP Power-Up #{c['powerup']} (Lap {lap})")
            else:
                self._log(f">> [BOX 2 @ 70%] Car {car_id} already has Power-Up #{c['powerup']} (kept existing)")

    def use_powerup(self, car_id, source="LOCAL", raw="", hit_car_id=None, powerup_id=None):
        """Called when a car consumes/uses its power-up. Resets to 0.
        Optionally records if another car was HIT by this power-up, and which power-up ID was used.
        """
        event_info = None
        if car_id in self.cars:
            old = self.cars[car_id]["powerup"]
            # If powerup_id was passed from ESP, use it; otherwise use slot's old powerup
            actual_pow = powerup_id if (powerup_id is not None and powerup_id > 0) else old
            ts = time.strftime("%H:%M:%S")
            pow_str = f" with Power-Up #{actual_pow}" if actual_pow else ""
            hit_str = f" -> Car {hit_car_id} WAS HIT{pow_str}!" if hit_car_id else ""

            # Consume the power-up in local state
            self.cars[car_id]["powerup"] = 0

            if actual_pow != 0:
                msg = f">> [{source} USED] Car {car_id} activated Power-Up #{actual_pow}!{hit_str} (Slot now 0/EMPTY)"
                self._log(msg)
                if hit_car_id:
                    self.last_used_alert = f"*** [{ts} {source}] Car {car_id} FIRED #{actual_pow} -> Car {hit_car_id} HIT! ***"
                else:
                    self.last_used_alert = f"*** [{ts} {source}] Car {car_id} USED Power-Up #{actual_pow} -> RESET TO 0 (EMPTY) ***"
                self.last_used_time = time.time()
                event_info = {
                    "car_id": car_id,
                    "hit_car_id": hit_car_id,
                    "powerup_id": actual_pow,
                    "old_pow": actual_pow,
                    "new_pow": 0,
                    "source": source,
                    "raw": raw or f"Car {car_id} Use",
                    "ts": ts,
                    "had_powerup": True
                }
            else:
                msg = f"! [{source} TRIGGER] Car {car_id} pressed use{hit_str}, but holds 0 (NO power-up)"
                self._log(msg)
                self.last_used_alert = f"! [{ts} {source}] Car {car_id} triggered, but ALREADY 0 (EMPTY) !"
                self.last_used_time = time.time()
                event_info = {
                    "car_id": car_id,
                    "hit_car_id": hit_car_id,
                    "powerup_id": 0,
                    "old_pow": 0,
                    "new_pow": 0,
                    "source": source,
                    "raw": raw or f"Car {car_id} Trigger",
                    "ts": ts,
                    "had_powerup": False
                }
        return event_info

    def get_powerup(self, car_id):
        """Returns 0 if car has no power-up, or 1..4 if holding one."""
        return self.cars.get(car_id, {}).get("powerup", 0)

    def process_incoming_serial(self, ser):
        """Non-blocking check for incoming 'power-up used' notifications from Desk ESP32.
        Accepts:
          - Binary: [0xBB, <car_id>]
          - ASCII:  'USE:1\n', 'USE:1,HIT:2\n'
          - Records incoming raw lines for debug monitor
        Returns:
          - List of event_info dicts for any received triggers.
        """
        if not ser or not ser.is_open:
            return []

        triggered_events = []
        try:
            while ser.in_waiting > 0:
                b = ser.read(1)
                if not b:
                    break
                if b == b'\xBB':
                    car_b = ser.read(1)
                    if car_b:
                        car_id = car_b[0]
                        if car_id in self.cars:
                            self._record_rx(f"Binary 0xBB -> Car {car_id}")
                            ev = self.use_powerup(car_id, source="RADIO/ESP", raw=f"0xBB 0x0{car_id}")
                            if ev:
                                triggered_events.append(ev)
                elif b == b'U':
                    rest = ser.readline().decode('utf-8', errors='ignore')
                    full_line = "U" + rest.strip()
                    self._record_rx(full_line)
                    if rest.startswith("SE:"):
                        try:
                            payload = rest[3:].strip()
                            # Parse tokens: e.g. "1,HIT:2,POW:4" or "1,HIT:2" or "1"
                            tokens = [t.strip() for t in payload.split(",") if t.strip()]
                            car_id = None
                            hit_id = None
                            pow_id = None

                            for tok in tokens:
                                if tok.startswith("HIT:"):
                                    hit_id = int(tok[4:].strip())
                                elif tok.startswith("POW:"):
                                    pow_id = int(tok[4:].strip())
                                else:
                                    if car_id is None and tok.isdigit():
                                        car_id = int(tok)

                            if car_id is not None:
                                ev = self.use_powerup(
                                    car_id,
                                    source="RADIO/ESP",
                                    raw=full_line,
                                    hit_car_id=hit_id,
                                    powerup_id=pow_id
                                )
                                if ev:
                                    triggered_events.append(ev)
                        except Exception:
                            pass
                elif b in (b'\n', b'\r'):
                    continue
                else:
                    # Read rest of debug line from ESP (e.g. 'Telemetry broadcast submitted')
                    rest = ser.readline().decode('utf-8', errors='ignore')
                    line = (b.decode('utf-8', errors='ignore') + rest).strip()
                    if line:
                        self._record_rx(line)
        except Exception:
            pass

        return triggered_events

    def _record_rx(self, line):
        ts = time.strftime("%H:%M:%S")
        self.raw_rx_history.append(f"[{ts}] {line}")
        if len(self.raw_rx_history) > 6:
            self.raw_rx_history.pop(0)

    def build_packet(self, p1_car, p2_car, p3_car):
        """Packages the 9-byte packet to Desk ESP32."""
        self.last_ranking = (p1_car, p2_car, p3_car)

        p1_pow = self.get_powerup(p1_car)
        p2_pow = self.get_powerup(p2_car)
        p3_pow = self.get_powerup(p3_car)

        checksum = (p1_car + p2_car + p3_car + p1_pow + p2_pow + p3_pow) & 0xFF
        packet = struct.pack(
            "BBBBBBBBB",
            0xAA, 0x55,
            p1_car, p2_car, p3_car,
            p1_pow, p2_pow, p3_pow,
            checksum
        )
        return packet, (p1_pow, p2_pow, p3_pow)

    def _log(self, msg):
        ts = time.strftime("%H:%M:%S")
        entry = f"[{ts}] {msg}"
        self.recent_events.append(entry)
        if len(self.recent_events) > 6:
            self.recent_events.pop(0)
