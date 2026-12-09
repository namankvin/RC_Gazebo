#include <ESP32HWEncoder.h>

// Define your encoder pins
#define ENCODER_A_PIN 34
#define ENCODER_B_PIN 35
#define PPR 2048 // Pulses Per Revolution

// Create an encoder instance
ESP32HWEncoder encoder(ENCODER_A_PIN, ENCODER_B_PIN, PPR);

void setup() {
  Serial.begin(115200);
  
  // Initialize the encoder
  encoder.init();

  Serial.println("Encoder Initialized. Rotating the shaft should print angle and velocity values.");
}

void loop() {
  // Update the encoder
  encoder.update();

  // Get the current angle and velocity from the encoder
  float angle = encoder.getAngle();
  float velocity = encoder.getVelocity();

  // Print the angle and velocity to the serial monitor
  Serial.print("Angle: ");
  Serial.print(angle);
  Serial.print("\tVelocity: ");
  Serial.println(velocity);

  delay(100);
}

