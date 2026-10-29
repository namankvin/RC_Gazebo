#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>

// ==================================================
// MAC ADDRESSES
// ==================================================

// Wheel Base 1
uint8_t wheelMAC[] = {
  0x02, 0xA1, 0xB2, 0xC3, 0xD4, 0x04
};

// Car ESP 1 - the car controlled by this wheel base
uint8_t car1MAC[] = {
  0x02, 0xA1, 0xB2, 0xC3, 0xD4, 0x01
};

// Car ESP 2
uint8_t car2MAC[] = {
  0x02, 0xA1, 0xB2, 0xC3, 0xD4, 0x02
};

// Car ESP 3
uint8_t car3MAC[] = {
  0x02, 0xA1, 0xB2, 0xC3, 0xD4, 0x03
};

// Camera ESP
uint8_t cameraMAC[] = {
  0x02, 0xA1, 0xB2, 0xC3, 0xD4, 0x07
};

// ==================================================
// CONFIGURATION
// ==================================================

#define WIFI_CHANNEL 1

#define MSG_CONTROL    1
#define MSG_TELEMETRY  2
#define MSG_HIT        3
#define MSG_POWERUP    4

// This wheel base controls Car 1.
const uint8_t MY_CAR_ID = 1;

// Leaderboard is considered outdated after 5 seconds.
const unsigned long LEADERBOARD_TIMEOUT = 5000;

// ==================================================
// DATA STRUCTURES
// ==================================================

// Must match the DataPacket structure used by the car ESPs.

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

// Must match the six-byte leaderboard broadcast from the camera.

typedef struct __attribute__((packed)) {
  uint8_t p1_car;
  uint8_t p2_car;
  uint8_t p3_car;

  uint8_t p1_powerup;
  uint8_t p2_powerup;
  uint8_t p3_powerup;
} LeaderboardPacket;

// ==================================================
// GLOBAL VARIABLES
// ==================================================

LeaderboardPacket leaderboard = {};

bool leaderboardReceived = false;

unsigned long lastLeaderboardTime = 0;

// Control variables are retained for future use.
float steeringAngle = 0.0;
uint8_t throttle = 0;
uint8_t brake = 0;

// Serial input buffer
char inputBuffer[80];
uint8_t inputIndex = 0;

// ==================================================
// ADD ESP-NOW PEER
// ==================================================

bool addPeer(const uint8_t *mac) {

  if (esp_now_is_peer_exist(mac)) {
    return true;
  }

  esp_now_peer_info_t peerInfo = {};

  memcpy(peerInfo.peer_addr, mac, 6);

  peerInfo.channel = WIFI_CHANNEL;
  peerInfo.encrypt = false;
  peerInfo.ifidx = WIFI_IF_STA;

  esp_err_t result = esp_now_add_peer(&peerInfo);

  if (result == ESP_OK) {
    return true;
  }

  Serial.print("Failed to add peer: ");
  Serial.println(esp_err_to_name(result));

  return false;
}

// ==================================================
// GET MAC ADDRESS FOR A CAR ID
// ==================================================

const uint8_t *getCarMAC(uint8_t carID) {

  if (carID == 1) {
    return car1MAC;
  }

  if (carID == 2) {
    return car2MAC;
  }

  if (carID == 3) {
    return car3MAC;
  }

  return nullptr;
}

// ==================================================
// RECEIVE ESP-NOW DATA
// ==================================================

void onDataReceive(const esp_now_recv_info_t *info,
                   const uint8_t *data,
                   int len) {

  // ----------------------------------------------
  // RECEIVE LEADERBOARD FROM CAMERA
  // ----------------------------------------------

  if (memcmp(info->src_addr, cameraMAC, 6) == 0) {

    if (len != sizeof(LeaderboardPacket)) {
      Serial.println("Invalid leaderboard packet size.");
      return;
    }

    LeaderboardPacket received;

    memcpy(&received, data, sizeof(received));

    // Check that the broadcast contains valid car IDs.
    bool validIDs =
      received.p1_car >= 1 && received.p1_car <= 3 &&
      received.p2_car >= 1 && received.p2_car <= 3 &&
      received.p3_car >= 1 && received.p3_car <= 3;

    // Each car must appear only once.
    bool uniqueIDs =
      received.p1_car != received.p2_car &&
      received.p1_car != received.p3_car &&
      received.p2_car != received.p3_car;

    if (!validIDs || !uniqueIDs) {
      Serial.println("Invalid car IDs in leaderboard.");
      return;
    }

    // Save the latest leaderboard.
    leaderboard = received;

    leaderboardReceived = true;
    lastLeaderboardTime = millis();

    Serial.println();
    Serial.println("===== LEADERBOARD UPDATE =====");

    Serial.printf(
      "P1: Car %u | Power-up ID: %u\n",
      leaderboard.p1_car,
      leaderboard.p1_powerup
    );

    Serial.printf(
      "P2: Car %u | Power-up ID: %u\n",
      leaderboard.p2_car,
      leaderboard.p2_powerup
    );

    Serial.printf(
      "P3: Car %u | Power-up ID: %u\n",
      leaderboard.p3_car,
      leaderboard.p3_powerup
    );

    Serial.println("==============================");
  }
}

// ==================================================
// ACTIVATE POWER-UP AGAINST THE CAR AHEAD
// ==================================================

void activatePowerup() {

  // ----------------------------------------------
  // 1. CHECK WHETHER LEADERBOARD IS AVAILABLE
  // ----------------------------------------------

  if (!leaderboardReceived) {

    Serial.println("Cannot hit: no leaderboard received.");

    return;
  }

  // ----------------------------------------------
  // 2. CHECK WHETHER LEADERBOARD IS UP TO DATE
  // ----------------------------------------------

  if (millis() - lastLeaderboardTime > LEADERBOARD_TIMEOUT) {

    Serial.println("Cannot hit: leaderboard is outdated.");

    return;
  }

  // ----------------------------------------------
  // 3. FIND OUR POSITION
  // ----------------------------------------------

  int myPosition = 0;

  if (leaderboard.p1_car == MY_CAR_ID) {
    myPosition = 1;
  }
  else if (leaderboard.p2_car == MY_CAR_ID) {
    myPosition = 2;
  }
  else if (leaderboard.p3_car == MY_CAR_ID) {
    myPosition = 3;
  }

  if (myPosition == 0) {

    Serial.println("Cannot hit: your car was not found.");

    return;
  }

  Serial.printf("Your car: Car %u | Position: %d\n",
                MY_CAR_ID, myPosition);

  // ----------------------------------------------
  // 4. FIND THE CAR IMMEDIATELY AHEAD
  // ----------------------------------------------

  uint8_t targetCarID = 0;
  uint8_t powerupID = 0;

  if (myPosition == 1) {

    Serial.println("You are in 1st place. No car is ahead!");

    return;
  }

  else if (myPosition == 2) {

    // The car in P1 is immediately ahead.
    targetCarID = leaderboard.p1_car;
  }

  else if (myPosition == 3) {

    // The car in P2 is immediately ahead.
    targetCarID = leaderboard.p2_car;
  }

  // ----------------------------------------------
  // 5. FIND TARGET CAR MAC ADDRESS
  // ----------------------------------------------

  const uint8_t *targetMAC = getCarMAC(targetCarID);

  if (targetMAC == nullptr) {

    Serial.println("Invalid target car MAC address.");

    return;
  }

  Serial.printf("Target car ahead: Car %u\n", targetCarID);

  // ----------------------------------------------
  // 6. SELECT POWER-UP TO DEPLOY
  // ----------------------------------------------

  // The power-up deployed is our own car's power-up:
  uint8_t myPowerup = 0;
  if (myPosition == 1) {
    myPowerup = leaderboard.p1_powerup;
  } else if (myPosition == 2) {
    myPowerup = leaderboard.p2_powerup;
  } else if (myPosition == 3) {
    myPowerup = leaderboard.p3_powerup;
  }

  powerupID = myPowerup;

  // Fallback: if our car slot is 0, use target's powerup so testing never blocks
  if (powerupID == 0) {
    if (myPosition == 2) powerupID = leaderboard.p1_powerup;
    else if (myPosition == 3) powerupID = leaderboard.p2_powerup;
  }

  if (powerupID == 0) {

    Serial.println("Cannot hit: no power-up available to fire!");

    return;
  }

  Serial.printf("Power-up ID selected: %u\n", powerupID);

  // ----------------------------------------------
  // 7. SEND POWER-UP ID TO TARGET CAR
  // ----------------------------------------------

  // The target car receives exactly ONE BYTE:
  // data[0] = power-up ID

  esp_err_t result = esp_now_send(
    targetMAC,
    &powerupID,
    sizeof(powerupID)
  );

  if (result != ESP_OK) {

    Serial.print("Power-up send failed: ");
    Serial.println(esp_err_to_name(result));

    return;
  }

  Serial.printf(
    "Power-up ID %u sent to Car %u.\n",
    powerupID,
    targetCarID
  );

  // ----------------------------------------------
  // 8. NOTIFY CAMERA ESP
  // ----------------------------------------------

  DataPacket cameraPacket = {};

  cameraPacket.type = MSG_POWERUP;
  cameraPacket.targetCarID = targetCarID;
  cameraPacket.powerupID = powerupID;
  cameraPacket.active = 1;

  result = esp_now_send(
    cameraMAC,
    (uint8_t *)&cameraPacket,
    sizeof(cameraPacket)
  );

  if (result != ESP_OK) {

    Serial.print("Camera notification failed: ");
    Serial.println(esp_err_to_name(result));
  }

  else {

    Serial.println("Camera notification queued.");
  }

  Serial.println("Power-up command completed.");
}

// ==================================================
// PROCESS SERIAL COMMANDS
// ==================================================

void processCommand(char *command) {

  // ----------------------------------------------
  // POWER-UP COMMAND
  // Enter H to hit the car immediately ahead.
  // ----------------------------------------------

  if (strcmp(command, "H") == 0) {

    activatePowerup();

    return;
  }

  // ----------------------------------------------
  // OPTIONAL CONTROL COMMAND
  // Format: S,angle,throttle,brake
  // Example: S,15,50,0
  // ----------------------------------------------

  if (command[0] == 'S' && command[1] == ',') {

    char *token = strtok(command, ",");

    // Steering angle
    token = strtok(NULL, ",");

    if (token == NULL) {
      Serial.println("Missing steering angle.");
      return;
    }

    float newAngle = atof(token);

    // Throttle
    token = strtok(NULL, ",");

    if (token == NULL) {
      Serial.println("Missing throttle.");
      return;
    }

    int newThrottle = atoi(token);

    // Brake
    token = strtok(NULL, ",");

    if (token == NULL) {
      Serial.println("Missing brake.");
      return;
    }

    int newBrake = atoi(token);

    if (newThrottle < 0 || newThrottle > 100 ||
        newBrake < 0 || newBrake > 100) {

      Serial.println("Throttle and brake must be 0-100.");

      return;
    }

    steeringAngle = newAngle;
    throttle = newThrottle;
    brake = newBrake;

    Serial.println("Control values updated.");
    Serial.printf("Steering: %.2f\n", steeringAngle);
    Serial.printf("Throttle: %u\n", throttle);
    Serial.printf("Brake: %u\n", brake);

    return;
  }

  // ----------------------------------------------
  // UNKNOWN COMMAND
  // ----------------------------------------------

  Serial.println("Unknown command.");

  Serial.println("Available commands:");
  Serial.println("H");
  Serial.println("S,angle,throttle,brake");
}

// ==================================================
// SETUP
// ==================================================

void setup() {

  Serial.begin(115200);

  delay(1000);

  Serial.println();
  Serial.println("================================");
  Serial.println("Wheel Base 1 Starting...");
  Serial.println("================================");

  // ----------------------------------------------
  // CONFIGURE WI-FI
  // ----------------------------------------------

  WiFi.mode(WIFI_STA);

  WiFi.disconnect();

  // Set the custom MAC address.
  esp_err_t result = esp_wifi_set_mac(
    WIFI_IF_STA,
    wheelMAC
  );

  if (result != ESP_OK) {

    Serial.print("Failed to set MAC: ");
    Serial.println(esp_err_to_name(result));

    return;
  }

  // Set ESP-NOW channel.
  result = esp_wifi_set_channel(
    WIFI_CHANNEL,
    WIFI_SECOND_CHAN_NONE
  );

  if (result != ESP_OK) {

    Serial.print("Failed to set channel: ");
    Serial.println(esp_err_to_name(result));

    return;
  }

  Serial.print("Wheel Base MAC: ");
  Serial.println(WiFi.macAddress());

  // ----------------------------------------------
  // INITIALIZE ESP-NOW
  // ----------------------------------------------

  result = esp_now_init();

  if (result != ESP_OK) {

    Serial.print("ESP-NOW initialization failed: ");
    Serial.println(esp_err_to_name(result));

    return;
  }

  // Register receive callback.
  result = esp_now_register_recv_cb(onDataReceive);

  if (result != ESP_OK) {

    Serial.println("Failed to register receive callback!");

    return;
  }

  // ----------------------------------------------
  // REGISTER PEERS
  // ----------------------------------------------

  bool peersOK =
    addPeer(car1MAC) &&
    addPeer(car2MAC) &&
    addPeer(car3MAC) &&
    addPeer(cameraMAC);

  if (!peersOK) {

    Serial.println("Failed to register one or more peers!");

    return;
  }

  // ----------------------------------------------
  // READY
  // ----------------------------------------------

  Serial.println();
  Serial.println("ESP-NOW initialized successfully.");
  Serial.printf("Wi-Fi channel: %d\n", WIFI_CHANNEL);

  Serial.println();
  Serial.println("Wheel Base 1 controls Car 1.");
  Serial.println("Continuous Car 1 control transmission is disabled.");

  Serial.println();
  Serial.println("Enter H to hit the car immediately ahead.");
  Serial.println("Enter S,angle,throttle,brake to update control values.");

  Serial.println();
  Serial.println("Waiting for camera leaderboard broadcast...");
}

// ==================================================
// MAIN LOOP
// ==================================================

void loop() {

  // ----------------------------------------------
  // READ SERIAL MONITOR
  // ----------------------------------------------

  while (Serial.available() > 0) {

    char c = Serial.read();

    if (c == '\n' || c == '\r') {

      if (inputIndex > 0) {

        inputBuffer[inputIndex] = '\0';

        processCommand(inputBuffer);

        inputIndex = 0;
      }
    }

    else if (inputIndex < sizeof(inputBuffer) - 1) {

      inputBuffer[inputIndex++] = c;
    }

    else {

      inputIndex = 0;

      Serial.println("Input too long.");
    }
  }

  // Car 1 control transmission remains disabled for now.
}