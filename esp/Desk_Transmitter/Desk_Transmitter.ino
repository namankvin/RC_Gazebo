#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>

// Broadcast MAC address
uint8_t broadcastAddress[] = {
  0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF
};

// Six-field telemetry packet (Laptop -> Desk ESP -> Cars & Wheel Base)
typedef struct __attribute__((packed)) {
  uint8_t p1_car;
  uint8_t p2_car;
  uint8_t p3_car;
  uint8_t p1_powerup;
  uint8_t p2_powerup;
  uint8_t p3_powerup;
} struct_message;

struct_message telemetryData;

// --- 22-byte DataPacket from your Wheel Base ESP ---
typedef struct __attribute__((packed)) {
  uint8_t type;               // MSG_POWERUP = 4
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

// Compact 2-byte feedback
typedef struct struct_feedback {
  uint8_t car_id;  // 1, 2, or 3
  uint8_t used;    // 1 = power-up consumed
} struct_feedback;

// --- ESP-NOW Receive Callback: receives signals from Wheel Base & Cars ---
#if defined(ESP_ARDUINO_VERSION_MAJOR) && (ESP_ARDUINO_VERSION_MAJOR >= 3)
void OnDataRecv(const esp_now_recv_info_t *info, const uint8_t *incomingData, int len) {
  const uint8_t *src_mac = info->src_addr;
#else
void OnDataRecv(const uint8_t *mac_addr, const uint8_t *incomingData, int len) {
  const uint8_t *src_mac = mac_addr;
#endif

  // 1. Wheel Base DataPacket (22 bytes)
  if (len == sizeof(DataPacket)) {
    DataPacket pkt;
    memcpy(&pkt, incomingData, sizeof(DataPacket));

    // type 4 = MSG_POWERUP
    if (pkt.type == 4) {
      uint8_t user_car = 1; // Default to Car 1 (Wheel Base 1)
      if (src_mac[5] == 0x04 || src_mac[5] == 0x01) {
        user_car = 1; // Wheel Base 1 / Car 1
      } else if (src_mac[5] == 0x05 || src_mac[5] == 0x02) {
        user_car = 2; // Wheel Base 2 / Car 2
      } else if (src_mac[5] == 0x06 || src_mac[5] == 0x03) {
        user_car = 3; // Wheel Base 3 / Car 3
      }

      uint8_t hit_car = pkt.targetCarID;
      uint8_t pow_id  = pkt.powerupID;

      // Outputs: USE:<attacker>,HIT:<victim>,POW:<powerup_id>
      if (hit_car >= 1 && hit_car <= 3) {
        if (pow_id > 0) {
          Serial.printf("USE:%d,HIT:%d,POW:%d\n", user_car, hit_car, pow_id);
        } else {
          Serial.printf("USE:%d,HIT:%d\n", user_car, hit_car);
        }
      } else {
        if (pow_id > 0) {
          Serial.printf("USE:%d,POW:%d\n", user_car, pow_id);
        } else {
          Serial.printf("USE:%d\n", user_car);
        }
      }
    }
  }
  // 2. Compact 2-byte feedback
  else if (len == sizeof(struct_feedback)) {
    struct_feedback fb;
    memcpy(&fb, incomingData, sizeof(struct_feedback));
    if (fb.used == 1 && fb.car_id >= 1 && fb.car_id <= 3) {
      Serial.printf("USE:%d\n", fb.car_id);
    }
  }
  // 3. Simple 1-byte car_id
  else if (len == 1) {
    uint8_t car_id = incomingData[0];
    if (car_id >= 1 && car_id <= 3) {
      Serial.printf("USE:%d\n", car_id);
    }
  }
}

void setup() {
  // Enable external antenna
  pinMode(3, OUTPUT);
  digitalWrite(3, LOW);

  delay(100);

  pinMode(14, OUTPUT);
  digitalWrite(14, HIGH);
  
  Serial.begin(115200);

  // Configure Wi-Fi
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();

  // Custom MAC address (02:A1:B2:C3:D4:07)
  uint8_t customMAC[] = {
    0x02, 0xA1, 0xB2, 0xC3, 0xD4, 0x07
  };

  if (esp_wifi_set_mac(WIFI_IF_STA, customMAC) == ESP_OK) {
    Serial.println("Custom MAC address set successfully");
  } else {
    Serial.println("Failed to set custom MAC address");
  }

  // Set Wi-Fi Channel 1 (locks same channel as Wheel Base)
  esp_wifi_set_channel(1, WIFI_SECOND_CHAN_NONE);

  // Print MAC address
  Serial.print("ESP32-C6 MAC: ");
  Serial.println(WiFi.macAddress());

  // Initialize ESP-NOW
  if (esp_now_init() != ESP_OK) {
    Serial.println("ESP-NOW initialization failed");
    return;
  }

  // Register receive callback
  esp_now_register_recv_cb(OnDataRecv);

  // Register broadcast peer on Channel 1
  esp_now_peer_info_t peerInfo = {};
  memcpy(peerInfo.peer_addr, broadcastAddress, 6);
  peerInfo.channel = 1;
  peerInfo.encrypt = false;

  if (esp_now_add_peer(&peerInfo) != ESP_OK) {
    Serial.println("Failed to add broadcast peer");
    return;
  }

  Serial.println("ESP-NOW initialized successfully");
  Serial.println("Waiting for laptop packets...");
}

void loop() {
  // Wait for a complete 9-byte USB packet
  if (Serial.available() >= 9) {

    // Find packet header
    if (Serial.read() == 0xAA) {

      if (Serial.read() == 0x55) {

        uint8_t p1_car = Serial.read();
        uint8_t p2_car = Serial.read();
        uint8_t p3_car = Serial.read();

        uint8_t p1_pow = Serial.read();
        uint8_t p2_pow = Serial.read();
        uint8_t p3_pow = Serial.read();

        uint8_t cksum = Serial.read();

        // Calculate checksum
        uint8_t calc_cksum =
          (p1_car + p2_car + p3_car +
           p1_pow + p2_pow + p3_pow) & 0xFF;

        if (cksum == calc_cksum) {

          // Store telemetry
          telemetryData.p1_car = p1_car;
          telemetryData.p2_car = p2_car;
          telemetryData.p3_car = p3_car;

          telemetryData.p1_powerup = p1_pow;
          telemetryData.p2_powerup = p2_pow;
          telemetryData.p3_powerup = p3_pow;

          // Broadcast telemetry to Wheel Base and Cars
          esp_err_t result = esp_now_send(
            broadcastAddress,
            (uint8_t *)&telemetryData,
            sizeof(telemetryData)
          );

          if (result == ESP_OK) {
            Serial.println("Telemetry broadcast submitted");
          } else {
            Serial.printf("Broadcast error: %d\n", result);
          }

        } else {
          Serial.println("Invalid checksum");
        }
      }
    }
  }
}

