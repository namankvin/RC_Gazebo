#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>

// ================= MAC ADDRESSES =================

uint8_t carMAC[] = {
  0x02, 0xA1, 0xB2, 0xC3, 0xD4, 0x02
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

// ================= MESSAGE TYPES =================

#define MSG_CONTROL   1
#define MSG_TELEMETRY 2
#define MSG_HIT       3
#define MSG_POWERUP   4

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
  uint8_t active;
} DataPacket;

// Camera leaderboard packet
typedef struct __attribute__((packed)) {
  uint8_t p1_car;
  uint8_t p2_car;
  uint8_t p3_car;
  uint8_t p1_powerup;
  uint8_t p2_powerup;
  uint8_t p3_powerup;
} LeaderboardPacket;

// ================= RECEIVED DATA =================

DataPacket receivedData;
LeaderboardPacket leaderboard;

volatile bool controlReceived = false;
volatile bool leaderboardReceived = false;
volatile bool powerupReceived = false;

uint8_t receivedPowerupID = 0;
uint8_t lastPowerupWheel = 0;

// ================= SIMULATED TELEMETRY =================

float simulatedCurrent = 2.5;
float simulatedVelocity = 5.0;
float simulatedLateralAcceleration = 1.0;

// ================= TIMERS =================

unsigned long lastTelemetryTime = 0;
const unsigned long TELEMETRY_INTERVAL = 20;

// ================= SERIAL INPUT =================

String serialInput = "";

// ================= ESP-NOW RECEIVE CALLBACK =================

void onDataReceive(const esp_now_recv_info_t *info,
                   const uint8_t *data, int len) {

  // Wheel Base 2: Control data for Car 2 (22 bytes)
  if (memcmp(info->src_addr, wheel2MAC, 6) == 0 &&
      len == sizeof(DataPacket)) {

    DataPacket packet;
    memcpy(&packet, data, sizeof(packet));

    if (packet.type == MSG_CONTROL) {
      receivedData = packet;
      controlReceived = true;
    }
  }

  // Hit packet (22-byte DataPacket) from Wheel Base 1 or 3
  else if (len == sizeof(DataPacket)) {
    DataPacket packet;
    memcpy(&packet, data, sizeof(packet));

    if (packet.type == MSG_HIT || packet.type == MSG_POWERUP) {
      receivedPowerupID = packet.powerupID;
      if (memcmp(info->src_addr, wheel1MAC, 6) == 0) lastPowerupWheel = 1;
      else if (memcmp(info->src_addr, wheel3MAC, 6) == 0) lastPowerupWheel = 3;
      else lastPowerupWheel = 0;
      powerupReceived = true;
    }
  }

  // Wheel Base 1: Receives a single-byte power-up ID
  else if (memcmp(info->src_addr, wheel1MAC, 6) == 0 &&
           len == sizeof(uint8_t)) {

    receivedPowerupID = data[0];
    lastPowerupWheel = 1;
    powerupReceived = true;
  }

  // Wheel Base 3: Receives a single-byte power-up ID
  else if (memcmp(info->src_addr, wheel3MAC, 6) == 0 &&
           len == sizeof(uint8_t)) {

    receivedPowerupID = data[0];
    lastPowerupWheel = 3;
    powerupReceived = true;
  }

  // Camera ESP: Leaderboard
  else if (memcmp(info->src_addr, cameraMAC, 6) == 0 &&
           len == sizeof(LeaderboardPacket)) {

    memcpy(&leaderboard, data, sizeof(leaderboard));
    leaderboardReceived = true;
  }
}

// ================= ADD ESP-NOW PEER =================

bool addPeer(uint8_t *mac) {
  esp_now_peer_info_t peerInfo = {};

  memcpy(peerInfo.peer_addr, mac, 6);
  peerInfo.channel = 1;
  peerInfo.encrypt = false;
  peerInfo.ifidx = WIFI_IF_STA;

  if (esp_now_is_peer_exist(mac)) {
    return true;
  }

  return esp_now_add_peer(&peerInfo) == ESP_OK;
}

// ================= SEND TELEMETRY =================

void sendTelemetry() {
  DataPacket packet = {};

  packet.type = MSG_TELEMETRY;
  packet.current = simulatedCurrent;
  packet.velocity = simulatedVelocity;
  packet.lateralAcceleration = simulatedLateralAcceleration;

  esp_err_t result = esp_now_send(
    wheel2MAC,
    (uint8_t *)&packet,
    sizeof(packet)
  );

  if (result != ESP_OK) {
    Serial.print("Telemetry send error: ");
    Serial.println(esp_err_to_name(result));
  }
}

// ================= PROCESS SERIAL COMMAND =================

void processSerialCommand(String command) {
  command.trim();

  // Set simulated values: T,current,velocity,acceleration
  if (command.startsWith("T,")) {
    int c1 = command.indexOf(',');
    int c2 = command.indexOf(',', c1 + 1);
    int c3 = command.indexOf(',', c2 + 1);

    if (c1 > 0 && c2 > c1 && c3 > c2) {
      simulatedCurrent =
        command.substring(c1 + 1, c2).toFloat();

      simulatedVelocity =
        command.substring(c2 + 1, c3).toFloat();

      simulatedLateralAcceleration =
        command.substring(c3 + 1).toFloat();

      Serial.println("Telemetry values updated.");
      Serial.printf("Current: %.2f A\n", simulatedCurrent);
      Serial.printf("Velocity: %.2f m/s\n", simulatedVelocity);
      Serial.printf("Lateral acceleration: %.2f m/s^2\n",
                    simulatedLateralAcceleration);
    } else {
      Serial.println("Use: T,current,velocity,acceleration");
    }
  }

  // Display simulated values
  else if (command == "V") {
    Serial.printf("Current: %.2f A\n", simulatedCurrent);
    Serial.printf("Velocity: %.2f m/s\n", simulatedVelocity);
    Serial.printf("Lateral acceleration: %.2f m/s^2\n",
                  simulatedLateralAcceleration);
  }

  else {
    Serial.println("Commands:");
    Serial.println("T,3.2,8.5,2.1");
    Serial.println("V");
  }
}

// ================= SETUP =================

void setup() {
  Serial.begin(115200);
  delay(1000);

  Serial.println("\nCar ESP 2 (Blue) Starting...");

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

  // Register all peers
  addPeer(wheel1MAC);
  addPeer(wheel2MAC);
  addPeer(wheel3MAC);
  addPeer(cameraMAC);

  Serial.println("Listening for:");
  Serial.println("Wheel Base 2: Control packets");
  Serial.println("Wheel Base 1: Power-up ID");
  Serial.println("Wheel Base 3: Power-up ID");
  Serial.println("Camera ESP: Leaderboard");

  Serial.println("\nTelemetry defaults:");
  Serial.println("Current = 2.5 A");
  Serial.println("Velocity = 5.0 m/s");
  Serial.println("Lateral acceleration = 1.0 m/s^2");

  Serial.println("\nCommands:");
  Serial.println("T,current,velocity,acceleration");
  Serial.println("V = View telemetry values");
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

  // Send telemetry every 20 ms
  // Car 1 does not need to send data to Wheel Base 1.
/*  if (millis() - lastTelemetryTime >= TELEMETRY_INTERVAL) {
    lastTelemetryTime = millis();
    sendTelemetry();
  }
*/

  // Print received control data
/*
  if (controlReceived) {
    controlReceived = false;

    Serial.print("Steering: ");
    Serial.print(receivedData.steeringAngle);

    Serial.print(" | Throttle: ");
    Serial.print(receivedData.throttle);

    Serial.print(" | Brake: ");
    Serial.println(receivedData.brake);
  }
*/

  // Print received power-up ID
  if (powerupReceived) {
    powerupReceived = false;

    Serial.print("Power-up received from Wheel Base ");
    Serial.print(lastPowerupWheel);

    Serial.print(" | Power-up ID: ");
    Serial.println(receivedPowerupID);
  }

  // Print leaderboard
  if (leaderboardReceived) {
    leaderboardReceived = false;

    Serial.print("Leaderboard: ");
    Serial.print(leaderboard.p1_car);
    Serial.print(", ");
    Serial.print(leaderboard.p2_car);
    Serial.print(", ");
    Serial.println(leaderboard.p3_car);
  }
}