#include <Arduino.h>
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include <esp_rom_gpio.h>
#include <soc/gpio_sig_map.h>

// ================= UART TO ESP32-S3 SENSE =================
// Pin Connections:
//   XIAO ESP32-C6 Pin D6 (U0TXD / GPIO 16) --> XIAO ESP32-S3 Sense Pin D3 (GPIO 4)
//   XIAO ESP32-C6 GND                      --> XIAO ESP32-S3 Sense GND
#define SENSE_UART_TX 16 // D6
#define SENSE_UART_RX 17 // D7

#define OSD_COLS 53
#define OSD_ROWS 20

// ================= MAC ADDRESSES =================

uint8_t carMAC[] = {
  0x02, 0xA1, 0xB2, 0xC3, 0xD4, 0x01
};

uint8_t wheel1MAC[] = {
  0x02, 0xA1, 0xB2, 0xC3, 0xD4, 0x04
};

uint8_t wheel2MAC[] = {
  0x02, 0xA1, 0xB2, 0xC3, 0xD4, 0x05
};

uint8_t wheel3MAC[] = {
  0x02, 0xA1, 0xB2, 0xC3, 0xD4, 0x06
};

uint8_t cameraMAC[] = {
  0x02, 0xA1, 0xB2, 0xC3, 0xD4, 0x07
};

uint8_t broadcastMAC[] = {
  0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF
};

// ================= MESSAGE TYPES =================

#define MSG_CONTROL   1
#define MSG_TELEMETRY 2
#define MSG_HIT       3
#define MSG_POWERUP   4
#define MSG_LAP       5

// ================= DATA STRUCTURES =================

// Must match Wheel Base 1's DataPacket
typedef struct __attribute__((packed)) {
  uint8_t type;
  float steeringAngle;
  uint8_t throttle;
  uint8_t brake;
  float current;
  float velocity;
  float lateralAcceleration;
  uint8_t targetCarID;
  uint8_t powerupID;
  uint8_t active; // 1 = Driver pressed Deploy/Fire button
} DataPacket;

// Camera leaderboard packet:
// [0] p1_car, [1] p2_car, [2] p3_car
// [3] p1_powerup, [4] p2_powerup, [5] p3_powerup
typedef struct __attribute__((packed)) {
  uint8_t p1_car;
  uint8_t p2_car;
  uint8_t p3_car;
  uint8_t p1_powerup;
  uint8_t p2_powerup;
  uint8_t p3_powerup;
} LeaderboardPacket;

// Compact 2-byte feedback for Desk ESP32 USB Bridge
typedef struct __attribute__((packed)) {
  uint8_t car_id;  // 1, 2, or 3
  uint8_t used;    // 1 = power-up consumed
} struct_feedback;

// Forward declarations
void osdWriteString(uint8_t row, uint8_t col, const char* text);
void osdClearRow(uint8_t row);
void osdClearScreen();
void showOsdMessage(const char* text);
bool addPeer(const uint8_t *mac);
void sendTelemetry();
void sendHitNotification();
void sendPowerupDeployment(uint8_t powerupID, uint8_t targetCar);
void triggerPowerupDeploy(uint8_t forcedPowerupID = 0);
void processSerialCommand(String command);
uint8_t getTargetCarAhead();

// Helper to convert Power-up ID to a name
const char* getPowerUpName(uint8_t id) {
  switch (id) {
    case 1: return "GREEN SHELL";
    case 2: return "BLUE SHELL";
    case 3: return "STEERING LOCK";
    case 4: return "SHIELD";
    default: return "POWER UP";
  }
}

// ================= RECEIVED DATA =================

DataPacket receivedData;
LeaderboardPacket leaderboard;

volatile bool controlReceived = false;
volatile bool leaderboardReceived = false;
volatile bool powerupReceived = false;

uint8_t receivedPowerupID = 0;
uint8_t lastPowerupWheel = 0;

// Power-up Tracking
uint8_t heldPowerup = 0;          // Currently held power-up
uint8_t lastKnownPowerup = 1;     // Remembers last power-up in case slot is cleared by server
bool awaitingServerClear = false; // Prevents immediate 30ms radio race-condition re-arming

// Hit Tracking (Weapons: 1 Green Shell, 2 Blue Shell, 3 Steering Lock)
volatile bool hitReceived = false;
volatile bool hitNotificationPending = false;
uint8_t hitPowerupID = 0;
uint8_t hitSourceWheel = 0;
uint8_t activeHitPowerup = 0;
unsigned long hitEndTime = 0;
int lastCountdownSec = -1;
static uint32_t s_hitSeq = 0;

// Lap Tracking
uint8_t currentLap = 1;
uint8_t totalLaps = 3;
char currentLapText[16] = "LAP 1/3";

// OSD State
char currentOsdText[64] = "MARIO KART READY";
unsigned long deployClearTimer = 0;
unsigned long lastOsdRefreshTime = 0;

// ================= SIMULATED TELEMETRY =================

float simulatedCurrent = 2.5;
float simulatedVelocity = 5.0;
float simulatedLateralAcceleration = 1.0;

// ================= TIMERS =================

unsigned long lastTelemetryTime = 0;
const unsigned long TELEMETRY_INTERVAL = 20;

// ================= SERIAL INPUT =================

String serialInput = "";

// ================= MSP DISPLAYPORT FUNCTIONS FOR S3 SENSE =================

inline void sendMspByte(uint8_t b) {
  size_t w = Serial0.write(b);
  if (w == 0) {
    Serial.println("[ERR] Serial0 write 0 bytes!");
  }
}

void osdWriteString(uint8_t row, uint8_t col, const char* text) {
  uint8_t len = strlen(text);
  if (len == 0) return;

  uint8_t payload_len = 4 + len;
  uint8_t cmd = 182; // MSP_DISPLAYPORT (0xB6)

  // 1. Write String Packet ($M<)
  sendMspByte('$');
  sendMspByte('M');
  sendMspByte('<');
  sendMspByte(payload_len);
  sendMspByte(cmd);

  uint8_t checksum = payload_len ^ cmd;
  sendMspByte((uint8_t)3); checksum ^= 3; // DPSC_WRITE_STRING
  sendMspByte(row);        checksum ^= row;
  sendMspByte(col);        checksum ^= col;
  sendMspByte((uint8_t)0); checksum ^= 0; // standard ASCII

  for (uint8_t i = 0; i < len; i++) {
    sendMspByte(text[i]);
    checksum ^= text[i];
  }
  sendMspByte(checksum);
  Serial0.flush();

  delayMicroseconds(500);

  // 2. Commit / Draw screen (DPSC_DRAW_SCREEN = 4)
  uint8_t draw_len = 1;
  uint8_t draw_checksum = draw_len ^ cmd ^ 4;
  sendMspByte('$');
  sendMspByte('M');
  sendMspByte('<');
  sendMspByte(draw_len);
  sendMspByte(cmd);
  sendMspByte((uint8_t)4);
  sendMspByte(draw_checksum);
  Serial0.flush();
}

void osdClearRow(uint8_t row) {
  char blank[OSD_COLS + 1];
  memset(blank, ' ', OSD_COLS);
  blank[OSD_COLS] = '\0';
  osdWriteString(row, 0, blank);
}

void osdClearScreen() {
  uint8_t cmd = 182;
  uint8_t clear_len = 1;
  uint8_t clear_checksum = clear_len ^ cmd ^ 2;
  Serial0.write('$');
  Serial0.write('M');
  Serial0.write('<');
  Serial0.write(clear_len);
  Serial0.write(cmd);
  Serial0.write((uint8_t)2); // DPSC_CLEAR_SCREEN
  Serial0.write(clear_checksum);
  Serial0.flush();
}

void showOsdMessage(const char* text) {
  snprintf(currentOsdText, sizeof(currentOsdText), "%s", text);
  // Center text on row 14 (lower center)
  int col = max(0, (OSD_COLS - (int)strlen(currentOsdText)) / 2);
  osdClearRow(14);
  osdWriteString(14, col, currentOsdText);
}

void updateLapCounter(uint8_t lap, uint8_t maxLaps = 3) {
  if (lap > 0) currentLap = lap;
  if (maxLaps > 0) totalLaps = maxLaps;
  if (totalLaps > 0) {
    snprintf(currentLapText, sizeof(currentLapText), "LAP %d/%d", currentLap, totalLaps);
  } else {
    snprintf(currentLapText, sizeof(currentLapText), "LAP %d", currentLap);
  }
  // Clear previous top-right area and write new lap text on Row 1
  uint8_t col = max(0, OSD_COLS - (int)strlen(currentLapText) - 2);
  osdClearRow(1);
  osdWriteString(1, col, currentLapText);
  Serial.printf("[C6] Lap updated: %s\n", currentLapText);
}

// Find whichever rival car is ahead of Car 1 on the leaderboard
uint8_t getTargetCarAhead() {
  if (leaderboard.p1_car != 1 && leaderboard.p1_car != 0) return leaderboard.p1_car;
  if (leaderboard.p2_car != 1 && leaderboard.p2_car != 0) return leaderboard.p2_car;
  return 2; // Default target Car 2 (Blue)
}

// ================= CENTRAL POWER-UP DEPLOY FUNCTION =================
// Called whenever steering wheel button is pressed, 'd' is entered, or server confirms deployment
void triggerPowerupDeploy(uint8_t forcedPowerupID) {
  uint8_t firedPowerup = forcedPowerupID;
  if (firedPowerup == 0) {
    firedPowerup = heldPowerup;
  }
  if (firedPowerup == 0) {
    firedPowerup = lastKnownPowerup;
  }
  if (firedPowerup == 0) {
    firedPowerup = 1; // Default to Green Shell (#1)
  }

  lastKnownPowerup = firedPowerup;
  heldPowerup = 0;
  awaitingServerClear = true;
  deployClearTimer = millis() + 3500; // Keep DEPLOYED on FPV OSD for 3.5 seconds

  // Update FPV OSD immediately
  char msg[64];
  if (firedPowerup == 4) {
    snprintf(msg, sizeof(msg), "SHIELD ACTIVATED");
  } else {
    snprintf(msg, sizeof(msg), "POWER UP [%s] DEPLOYED", getPowerUpName(firedPowerup));
  }
  showOsdMessage(msg);

  // Send deployment packet over ESP-NOW to Desk ESP & target car
  uint8_t targetCar = getTargetCarAhead();
  sendPowerupDeployment(firedPowerup, targetCar);

  Serial.printf("\n>>> [C6] *** POWER UP [%s] DEPLOYED! (Target: Car %u) *** <<<\n",
                getPowerUpName(firedPowerup), targetCar);
}

// ================= ESP-NOW RECEIVE CALLBACK =================

#if defined(ESP_ARDUINO_VERSION_MAJOR) && (ESP_ARDUINO_VERSION_MAJOR >= 3)
void onDataReceive(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
  const uint8_t *src_mac = info->src_addr;
#else
void onDataReceive(const uint8_t *mac_addr, const uint8_t *data, int len) {
  const uint8_t *src_mac = mac_addr;
#endif

  // -------------------------------------------------------------------------
  // 1. DATA PACKET (22 bytes) - Control, Power-Up Deploy, Hit, or Lap
  // -------------------------------------------------------------------------
  if (len == sizeof(DataPacket)) {
    DataPacket packet;
    memcpy(&packet, data, sizeof(packet));

    // CHECK FOR DEPLOY TRIGGER:
    // If active == 1 (Deploy button pressed) OR type == MSG_POWERUP (4)
    if (packet.active == 1 || packet.type == MSG_POWERUP) {
      Serial.printf("[C6] Steering Wheel DEPLOY packet received! (type=%u, active=%u, powID=%u)\n",
                    packet.type, packet.active, packet.powerupID);
      uint8_t pId = packet.powerupID > 0 ? packet.powerupID : heldPowerup;
      triggerPowerupDeploy(pId);
      return;
    }

    if (packet.type == MSG_CONTROL) {
      receivedData = packet;
      controlReceived = true;
    }
    else if (packet.type == MSG_HIT) {
      receivedPowerupID = packet.powerupID;
      hitNotificationPending = true;
      if (packet.powerupID >= 1 && packet.powerupID <= 3) {
        hitPowerupID = packet.powerupID;
        hitSourceWheel = packet.targetCarID > 0 ? packet.targetCarID : 2;
        hitReceived = true;
      }
    }
    else if (packet.type == MSG_LAP) {
      uint8_t lap = packet.targetCarID > 0 ? packet.targetCarID : (uint8_t)packet.steeringAngle;
      uint8_t total = packet.powerupID > 0 ? packet.powerupID : 3;
      updateLapCounter(lap, total);
    }
    return;
  }

  // -------------------------------------------------------------------------
  // 2. DATA FROM WHEEL BASE 1 (Our Own Steering Wheel)
  // -------------------------------------------------------------------------
  if (memcmp(src_mac, wheel1MAC, 6) == 0) {
    if (len == sizeof(uint8_t)) {
      // Wheel Base 1 is Car 1's own steering wheel! When it sends a byte, it's deploying!
      Serial.printf("[C6] Wheel Base 1 sent byte: %u -> Triggering DEPLOY!\n", data[0]);
      uint8_t pId = (data[0] >= 1 && data[0] <= 4) ? data[0] : heldPowerup;
      triggerPowerupDeploy(pId);
      return;
    }
  }

  // -------------------------------------------------------------------------
  // 3. RIVAL WHEEL BASES (Wheel 2 or 3 attacking Car 1 with 1 byte)
  // -------------------------------------------------------------------------
  else if ((memcmp(src_mac, wheel2MAC, 6) == 0 || memcmp(src_mac, wheel3MAC, 6) == 0) && len == sizeof(uint8_t)) {
    uint8_t attacker = (memcmp(src_mac, wheel2MAC, 6) == 0) ? 2 : 3;
    receivedPowerupID = data[0];
    lastPowerupWheel = attacker;
    powerupReceived = true;
    hitNotificationPending = true;

    if (data[0] >= 1 && data[0] <= 3) {
      hitPowerupID = data[0];
      hitSourceWheel = attacker;
      hitReceived = true;
    } else if (data[0] == 4) {
      showOsdMessage("SHIELD ACTIVATED");
      deployClearTimer = millis() + 3000;
    }
    return;
  }

  // -------------------------------------------------------------------------
  // 4. DATA FROM CAMERA / DESK ESP32 (Leaderboard & Telemetry: len == 6)
  // -------------------------------------------------------------------------
  else if (len == sizeof(LeaderboardPacket)) {
    memcpy(&leaderboard, data, sizeof(leaderboard));
    leaderboardReceived = true;

    // Determine Car 1's power-up slot:
    uint8_t incomingPowerup = 0;
    int mySlot = 0;

    if (leaderboard.p1_car == 1) {
      incomingPowerup = leaderboard.p1_powerup;
      mySlot = 1;
    } else if (leaderboard.p2_car == 1) {
      incomingPowerup = leaderboard.p2_powerup;
      mySlot = 2;
    } else if (leaderboard.p3_car == 1) {
      incomingPowerup = leaderboard.p3_powerup;
      mySlot = 3;
    } else {
      if (leaderboard.p2_powerup != 0) { incomingPowerup = leaderboard.p2_powerup; mySlot = 2; }
      else if (leaderboard.p1_powerup != 0) { incomingPowerup = leaderboard.p1_powerup; mySlot = 1; }
      else if (leaderboard.p3_powerup != 0) { incomingPowerup = leaderboard.p3_powerup; mySlot = 3; }
      else { incomingPowerup = 0; mySlot = 0; }
    }

    // Server says Car 1 has NO power-up (0)
    if (incomingPowerup == 0) {
      if (awaitingServerClear) {
        awaitingServerClear = false;
        Serial.println("[C6] Server/Desk ESP confirmed slot reset to 0.");
      }
      // If we previously held a power-up and the server now transitioned to 0,
      // it means the steering wheel used it via Desk ESP!
      if (heldPowerup != 0 && deployClearTimer == 0) {
        Serial.printf("[C6] Server power-up transitioned %s -> 0 (Used!) -> Triggering DEPLOYED OSD\n",
                      getPowerUpName(heldPowerup));
        triggerPowerupDeploy(heldPowerup);
      }
    }
    // New power-up assigned from camera/simulator (1 or 3)
    else if (incomingPowerup != heldPowerup && !awaitingServerClear) {
      heldPowerup = incomingPowerup;
      lastKnownPowerup = incomingPowerup;

      // Only display AVAILABLE if we are not currently showing DEPLOYED
      if (deployClearTimer == 0) {
        char msg[64];
        snprintf(msg, sizeof(msg), "POWER UP [%s] AVAILABLE", getPowerUpName(heldPowerup));
        showOsdMessage(msg);
        Serial.printf("\n>>> [C6] CAR 1 RECEIVED POWER-UP: %s (ID: %u) from Slot %d <<<\n",
                      getPowerUpName(heldPowerup), heldPowerup, mySlot);
      }
    }
    return;
  }

  // -------------------------------------------------------------------------
  // 5. DEDICATED 2-BYTE OR 3-BYTE PACKETS
  // -------------------------------------------------------------------------
  else if (len == 2) {
    if (data[0] == MSG_POWERUP) {
      if (data[1] >= 1 && data[1] <= 4 && !awaitingServerClear) {
        heldPowerup = data[1];
        lastKnownPowerup = data[1];
        if (deployClearTimer == 0) {
          char msg[64];
          snprintf(msg, sizeof(msg), "POWER UP [%s] AVAILABLE", getPowerUpName(heldPowerup));
          showOsdMessage(msg);
        }
      } else if (data[1] == 0) {
        if (heldPowerup != 0 && deployClearTimer == 0) {
          triggerPowerupDeploy(heldPowerup);
        }
      }
    } else if (data[0] == MSG_LAP) {
      updateLapCounter(data[1], 3);
    } else if (data[0] == 1 && data[1] >= 1 && data[1] <= 4 && !awaitingServerClear) {
      heldPowerup = data[1];
      lastKnownPowerup = data[1];
      if (deployClearTimer == 0) {
        char msg[64];
        snprintf(msg, sizeof(msg), "POWER UP [%s] AVAILABLE", getPowerUpName(heldPowerup));
        showOsdMessage(msg);
      }
    } else {
      updateLapCounter(data[0], data[1]);
    }
    return;
  }
  else if (len == 3 && data[0] == MSG_LAP) {
    updateLapCounter(data[1], data[2]);
    return;
  }
  else if (len == sizeof(uint8_t)) {
    // Fallback: 1-byte hit from unknown peer
    receivedPowerupID = data[0];
    hitNotificationPending = true;
    if (data[0] >= 1 && data[0] <= 3) {
      hitPowerupID = data[0];
      hitSourceWheel = 0;
      hitReceived = true;
    }
  }
}

// ================= ADD ESP-NOW PEER =================

bool addPeer(const uint8_t *mac) {
  esp_now_peer_info_t peerInfo = {};

  memcpy(peerInfo.peer_addr, mac, 6);
  peerInfo.channel = 1;
  peerInfo.encrypt = false;
  peerInfo.ifidx = WIFI_IF_STA;

  if (esp_now_is_peer_exist(mac)) {
    return true;
  }

  esp_err_t err = esp_now_add_peer(&peerInfo);
  if (err != ESP_OK) {
    Serial.printf("[ERR] Failed to add peer %02X:%02X:%02X:%02X:%02X:%02X (err %d)\n",
                  mac[0], mac[1], mac[2], mac[3], mac[4], mac[5], err);
    return false;
  }
  return true;
}

// ================= SEND TELEMETRY =================

void sendTelemetry() {
  DataPacket packet = {};

  packet.type = MSG_TELEMETRY;
  packet.current = simulatedCurrent;
  packet.velocity = simulatedVelocity;
  packet.lateralAcceleration = simulatedLateralAcceleration;

  esp_err_t result = esp_now_send(
    wheel1MAC,
    (uint8_t *)&packet,
    sizeof(packet)
  );

  if (result != ESP_OK) {
    Serial.print("Telemetry send error: ");
    Serial.println(esp_err_to_name(result));
  }
}

// ================= SEND HIT NOTIFICATION TO CAMERA =================

void sendHitNotification() {
  DataPacket packet = {};
  packet.type = MSG_HIT;
  packet.targetCarID = 1;  // This is Car 1.
  packet.powerupID = receivedPowerupID;
  packet.active = 1;

  esp_now_send(cameraMAC, (uint8_t *)&packet, sizeof(packet));
  esp_now_send(broadcastMAC, (uint8_t *)&packet, sizeof(packet));

  Serial.printf(
    "Hit notification sent to camera | Car: 1 | Power-up ID: %u\n",
    receivedPowerupID
  );
}

// ================= SEND POWER-UP DEPLOYMENT (TO CAMERA & DESK ESP) =================

void sendPowerupDeployment(uint8_t powerupID, uint8_t targetCar) {
  // 1. Send full 22-byte DataPacket with type MSG_POWERUP (4)
  DataPacket packet = {};
  packet.type = MSG_POWERUP;      // 4
  packet.targetCarID = targetCar; // E.g. Car 2 (leading car)
  packet.powerupID = powerupID;   // E.g. 1 (Green Shell) or 3 (Steering Lock)
  packet.active = 1;

  // Send to Desk ESP (cameraMAC) and Broadcast
  esp_now_send(cameraMAC, (uint8_t *)&packet, sizeof(packet));
  esp_now_send(broadcastMAC, (uint8_t *)&packet, sizeof(packet));

  // Also send directly to target rival car (Car 2 or Car 3)
  if (targetCar == 2) {
    esp_now_send(wheel2MAC, (uint8_t *)&packet, sizeof(packet));
  } else if (targetCar == 3) {
    esp_now_send(wheel3MAC, (uint8_t *)&packet, sizeof(packet));
  }

  // 2. Send 2-byte compact feedback {car_id: 1, used: 1} for Desk ESP32 Serial Bridge
  struct_feedback fb = {1, 1};
  esp_now_send(cameraMAC, (uint8_t *)&fb, sizeof(fb));
  esp_now_send(broadcastMAC, (uint8_t *)&fb, sizeof(fb));

  Serial.printf("[C6] Deployed Power-Up #%u -> Fired at Car %u (Notified Camera/Desk ESP)\n",
                powerupID, targetCar);
}

// ================= PROCESS SERIAL COMMAND =================

void processSerialCommand(String command) {
  command.trim();
  String upper = command;
  upper.toUpperCase();

  // Query status: 'p', 'status', 's'
  if (upper == "P" || upper == "STATUS" || upper == "S") {
    Serial.printf("\n[C6] STATUS -> Car 1 Held Power-up: [%s] (ID: %u) | %s\n",
                  getPowerUpName(heldPowerup), heldPowerup, currentLapText);
  }
  // Clear power-up: 'p0', '0'
  else if (upper == "P0" || upper == "P,0" || upper == "0") {
    heldPowerup = 0;
    awaitingServerClear = false;
    deployClearTimer = 0;
    currentOsdText[0] = '\0';
    osdClearRow(14);
    Serial.println("[C6] Power-up CLEARED (heldPowerup = 0)");
  }
  // Test Power-up 1 -> Green Shell
  else if (upper == "P1" || upper == "P,1" || upper == "P 1" || upper == "1") {
    heldPowerup = 1;
    lastKnownPowerup = 1;
    awaitingServerClear = false;
    deployClearTimer = 0;
    char msg[64];
    snprintf(msg, sizeof(msg), "POWER UP [GREEN SHELL] AVAILABLE");
    showOsdMessage(msg);
    Serial.println("\n>>> [C6] CAR 1 RECEIVED POWER-UP: GREEN SHELL (ID: 1) <<<");
  }
  // Test Power-up 2 -> Blue Shell
  else if (upper == "P2" || upper == "P,2" || upper == "P 2" || upper == "2") {
    heldPowerup = 2;
    lastKnownPowerup = 2;
    awaitingServerClear = false;
    deployClearTimer = 0;
    char msg[64];
    snprintf(msg, sizeof(msg), "POWER UP [BLUE SHELL] AVAILABLE");
    showOsdMessage(msg);
    Serial.println("\n>>> [C6] CAR 1 RECEIVED POWER-UP: BLUE SHELL (ID: 2) <<<");
  }
  // Test Power-up 3 -> Steering Lock
  else if (upper == "P3" || upper == "P,3" || upper == "P 3" || upper == "3") {
    heldPowerup = 3;
    lastKnownPowerup = 3;
    awaitingServerClear = false;
    deployClearTimer = 0;
    char msg[64];
    snprintf(msg, sizeof(msg), "POWER UP [STEERING LOCK] AVAILABLE");
    showOsdMessage(msg);
    Serial.println("\n>>> [C6] CAR 1 RECEIVED POWER-UP: STEERING LOCK (ID: 3) <<<");
  }
  // Test Power-up 4 -> Shield
  else if (upper == "P4" || upper == "P,4" || upper == "P 4" || upper == "4") {
    heldPowerup = 4;
    lastKnownPowerup = 4;
    awaitingServerClear = false;
    deployClearTimer = 0;
    char msg[64];
    snprintf(msg, sizeof(msg), "POWER UP [SHIELD] AVAILABLE");
    showOsdMessage(msg);
    Serial.println("\n>>> [C6] CAR 1 RECEIVED POWER-UP: SHIELD (ID: 4) <<<");
  }
  // Test Deploy: 'd', 'D', 'deploy'
  else if (upper == "D" || upper == "DEPLOY") {
    triggerPowerupDeploy();
  }
  // Test Hit: 'h', 'h1', 'h,1', 'hit' -> Simulated Hit (Weapons 1..3)
  else if (upper == "H" || upper == "H1" || upper == "H,1" || upper == "H 1" || upper == "HIT") {
    receivedPowerupID = 1;
    hitPowerupID = 1;
    hitSourceWheel = 2;
    hitReceived = true;
    hitNotificationPending = true;
  }
  else if (upper == "H2" || upper == "H,2" || upper == "H 2") {
    receivedPowerupID = 2;
    hitPowerupID = 2;
    hitSourceWheel = 2;
    hitReceived = true;
    hitNotificationPending = true;
  }
  else if (upper == "H3" || upper == "H,3" || upper == "H 3") {
    receivedPowerupID = 3;
    hitPowerupID = 3;
    hitSourceWheel = 2;
    hitReceived = true;
    hitNotificationPending = true;
  }
  else if (upper == "H4" || upper == "H,4" || upper == "H 4") {
    showOsdMessage("SHIELD ACTIVATED");
    deployClearTimer = millis() + 3000;
    Serial.println("[C6] Shield hit test -> Displaying SHIELD ACTIVATED");
  }
  // Lap counter: 'l,2' or 'l,2,3' or 'lap 2'
  else if (upper.startsWith("L,") || upper.startsWith("L ") || upper.startsWith("LAP")) {
    int c1 = command.indexOf(',');
    if (c1 > 0) {
      int c2 = command.indexOf(',', c1 + 1);
      int lapVal = command.substring(c1 + 1, c2 > 0 ? c2 : command.length()).toInt();
      int totalVal = (c2 > 0) ? command.substring(c2 + 1).toInt() : totalLaps;
      updateLapCounter(lapVal, totalVal);
    } else {
      String sub = command.substring(upper.startsWith("LAP") ? 3 : 1);
      sub.trim();
      int lapVal = sub.toInt();
      if (lapVal > 0) updateLapCounter(lapVal, totalLaps);
    }
  }
  // Custom OSD Message: M,Your text here
  else if (upper.startsWith("M,") || upper.startsWith("M ")) {
    String msg = command.substring(2);
    msg.trim();
    showOsdMessage(msg.c_str());
    Serial.printf("[C6] Pushed custom text to FPV: %s\n", msg.c_str());
  }
  // Clear OSD
  else if (upper == "C" || upper == "CLEAR") {
    currentOsdText[0] = '\0';
    deployClearTimer = 0;
    osdClearRow(14);
    Serial.println("[C6] FPV OSD Cleared.");
  }
  // View telemetry
  else if (upper == "V") {
    Serial.printf("Current: %.2f A\n", simulatedCurrent);
    Serial.printf("Velocity: %.2f m/s\n", simulatedVelocity);
    Serial.printf("Lateral acceleration: %.2f m/s^2\n",
                  simulatedLateralAcceleration);
  }
  else {
    Serial.println("Quick Commands (case insensitive):");
    Serial.println("  p        - View currently held power-up status");
    Serial.println("  p0       - Clear currently held power-up");
    Serial.println("  p1 / p3  - Green Shell / Steering Lock");
    Serial.println("  d        - Deploy held power-up");
    Serial.println("  h1 .. h3 - Test hit by weapon 1..3");
    Serial.println("  l,n,max  - Set lap counter (e.g. L,2,3)");
    Serial.println("  c        - Clear screen");
  }
}

// ================= SETUP =================

void setup() {
  Serial.begin(115200);

  // Initialize Serial0 on GPIO 16 (D6 TX)
  Serial0.begin(115200, SERIAL_8N1, -1, 16);
  // Clone UART0 TX to GPIO 17 (D7) via hardware GPIO matrix
  pinMode(17, OUTPUT);
  esp_rom_gpio_connect_out_signal(17, U0TXD_OUT_IDX, false, false);
  delay(1000);

  Serial.println("\nCar ESP 1 (Red) Starting...");

  WiFi.mode(WIFI_STA);
  WiFi.disconnect();

  esp_err_t macResult = esp_wifi_set_mac(WIFI_IF_STA, carMAC);
  if (macResult != ESP_OK) {
    Serial.print("MAC setting error: ");
    Serial.println(esp_err_to_name(macResult));
  }

  esp_wifi_set_channel(1, WIFI_SECOND_CHAN_NONE);

  Serial.print("Car MAC: ");
  Serial.println(WiFi.macAddress());

  if (esp_now_init() != ESP_OK) {
    Serial.println("ESP-NOW initialization failed!");
    return;
  }

  esp_now_register_recv_cb(onDataReceive);

  addPeer(wheel1MAC);
  addPeer(wheel2MAC);
  addPeer(wheel3MAC);
  addPeer(cameraMAC);
  addPeer(broadcastMAC);

  Serial.println("Listening for ESP-NOW...");
  Serial.println("UART OSD Bridge active on Pin D6 (TX) -> S3 Pin D3 (RX)");

  showOsdMessage("MARIO KART READY");
  updateLapCounter(1, 3);
}

// ================= MAIN LOOP =================

void loop() {

  // Read Serial Monitor commands
  while (Serial.available()) {
    char c = Serial.read();

    if (c == '\n' || c == '\r') {
      if (serialInput.length() > 0) {
        processSerialCommand(serialInput);
        serialInput = "";
      }
    } else {
      serialInput += c;
    }
  }

  // Notify the camera when any wheel base sends a power-up hit ID
  if (hitNotificationPending) {
    hitNotificationPending = false;
    sendHitNotification();
  }

  // EVENT: Car Hit by Power-up! (Weapons 1..3: Green Shell, Blue Shell, Steering Lock)
  if (hitReceived) {
    hitReceived = false;

    if (hitPowerupID >= 1 && hitPowerupID <= 3) {
      activeHitPowerup = hitPowerupID;
      s_hitSeq++;
      hitEndTime = millis() + 3000;
      lastCountdownSec = 3;

      char msg[64];
      snprintf(msg, sizeof(msg), "HIT BY [%s]! #%u [3s]", getPowerUpName(activeHitPowerup), (unsigned)s_hitSeq);
      showOsdMessage(msg);
      deployClearTimer = hitEndTime;

      Serial.printf("[C6] HIT EVENT: Hit by %s (ID: %d) from Source %d (#%u) - 3s countdown started\n",
                    getPowerUpName(activeHitPowerup), activeHitPowerup, hitSourceWheel, (unsigned)s_hitSeq);
    }
  }

  // Live 3-second Hit Countdown update: [3s] -> [2s] -> [1s]
  if (activeHitPowerup > 0 && millis() < hitEndTime) {
    int remSec = (int)((hitEndTime - millis() + 999) / 1000);
    if (remSec != lastCountdownSec && remSec >= 1) {
      lastCountdownSec = remSec;
      char msg[64];
      snprintf(msg, sizeof(msg), "HIT BY [%s]! #%u [%ds]", getPowerUpName(activeHitPowerup), (unsigned)s_hitSeq, remSec);
      showOsdMessage(msg);
    }
  }

  // Clear deployed or hit message after timer expires
  if (deployClearTimer > 0 && millis() > deployClearTimer) {
    deployClearTimer = 0;
    activeHitPowerup = 0;
    lastCountdownSec = -1;

    // If a new power-up was assigned while the deployed message was visible, show it now
    if (heldPowerup != 0) {
      char msg[64];
      snprintf(msg, sizeof(msg), "POWER UP [%s] AVAILABLE", getPowerUpName(heldPowerup));
      showOsdMessage(msg);
    } else {
      currentOsdText[0] = '\0';
      osdClearRow(14);
    }
  }

  // Periodic OSD Refresh (every 800ms) to ensure video receiver always has the text & lap counter
  if (millis() - lastOsdRefreshTime >= 800) {
    lastOsdRefreshTime = millis();
    if (currentOsdText[0] != '\0') {
      int col = max(0, (OSD_COLS - (int)strlen(currentOsdText)) / 2);
      osdWriteString(14, col, currentOsdText);
    }
    // Refresh Top-Right Lap Counter on Row 1
    uint8_t lapCol = max(0, OSD_COLS - (int)strlen(currentLapText) - 2);
    osdWriteString(1, lapCol, currentLapText);
  }

  // Print received control data
  if (controlReceived) {
    controlReceived = false;

    Serial.print("Steering: ");
    Serial.print(receivedData.steeringAngle);
    Serial.print(" | Throttle: ");
    Serial.print(receivedData.throttle);
    Serial.print(" | Brake: ");
    Serial.println(receivedData.brake);
  }

  // Print received power-up ID from Wheel 2/3 (if any)
  if (powerupReceived) {
    powerupReceived = false;

    Serial.print("Power-up from Wheel Base ");
    Serial.print(lastPowerupWheel);
    Serial.print(" | ID: ");
    Serial.println(receivedPowerupID);
  }

  // Print leaderboard and held power-up
  if (leaderboardReceived) {
    leaderboardReceived = false;

    Serial.printf("[C6] Leaderboard: P1[Car %u: %s (%u)], P2[Car %u: %s (%u)], P3[Car %u: %s (%u)] | Car 1 Held: %s (%u)\n",
                  leaderboard.p1_car, getPowerUpName(leaderboard.p1_powerup), leaderboard.p1_powerup,
                  leaderboard.p2_car, getPowerUpName(leaderboard.p2_powerup), leaderboard.p2_powerup,
                  leaderboard.p3_car, getPowerUpName(leaderboard.p3_powerup), leaderboard.p3_powerup,
                  getPowerUpName(heldPowerup), heldPowerup);
  }
}
