#include <ESP32HWEncoder.h>
#include <SmoothingSensor.h>

// --- Hardware Pin Definitions ---
#define ENCODER_A_PIN 34
#define ENCODER_B_PIN 35
#define ENCODER_I_PIN 25 // The index pin is essential for homing
#define PPR 2048

// --- Homing Configuration ---
const float HOME_TARGET_ANGLE = 3.14159f; // Target angle in radians (PI = 180 degrees)
const float HOMING_SPEED = 2.0f;          // Slow speed for index search (rad/s)
const float ANGLE_TOLERANCE = 0.01f;      // How close we need to be to the target angle (radians)

// --- Object Declarations ---
ESP32HWEncoder encoder(ENCODER_A_PIN, ENCODER_B_PIN, PPR, ENCODER_I_PIN);
SmoothingSensor smoothed_encoder(encoder, 0.05f);

// --- Scheduler Timing Variables ---
unsigned long previousMicrosSensor = 0;
unsigned long previousMicrosFSM = 0;
const long intervalMicrosSensor = 1000;   // 1 kHz
const long intervalMicrosFSM = 10000;      // 100 Hz

// --- Placeholder for your actual motor driver control ---
// This function would take a voltage (-1.0 to 1.0) and apply it to your motor driver.
void setMotorVoltage(float voltage) {
  // Example: if using a DRV8871 style driver
  // float pwm_value = 255 * abs(voltage);
  // if (voltage > 0) { ... set direction pins ... }
  // else { ... set direction pins ... }
  // ledcWrite(0, pwm_value);
}

// --- A Simple PID Controller Class ---
class SimplePID {
public:
  float Kp, Ki, Kd;
  float integral, prev_error;
  unsigned long prev_time;

  SimplePID(float p, float i, float d) : Kp(p), Ki(i), Kd(d), integral(0), prev_error(0), prev_time(0) {}

  float compute(float target, float current) {
    unsigned long current_time = micros();
    float dt = (current_time - prev_time) * 1e-6f;
    prev_time = current_time;

    float error = target - current;
    integral += error * dt;
    float derivative = (error - prev_error) / dt;
    prev_error = error;

    return Kp * error + Ki * integral + Kd * derivative;
  }
};

SimplePID anglePID(5.0, 0.5, 0.1); // Tune these values for your motor


// --- The Main Homing Function ---
void performHomingSequence() {
  Serial.println("Phase 1: Index Search");
  Serial.println("Motor turning slowly to find index pulse...");

  while (encoder.needsSearch()) {
    setMotorVoltage(0.2); // Apply a small, constant voltage
    encoder.update(); // Must update the encoder to check for the index
    delay(1); // Small delay to allow motor to move
  }
  setMotorVoltage(0); // Stop the motor
  Serial.println("Index Found!");

  // Reset PID state after the index search
  anglePID.integral = 0;
  anglePID.prev_error = smoothed_encoder.getAngle();
  anglePID.prev_time = micros();

  Serial.println("\nPhase 2: Move to Target Angle");
  Serial.print("Moving to target: ");
  Serial.println(HOME_TARGET_ANGLE);

  unsigned long timeout_start = millis();
  while (abs(smoothed_encoder.getAngle() - HOME_TARGET_ANGLE) > ANGLE_TOLERANCE) {
    smoothed_encoder.update();
    float current_angle = smoothed_encoder.getAngle();
    float output_voltage = anglePID.compute(HOME_TARGET_ANGLE, current_angle);
    setMotorVoltage(output_voltage);

    // Timeout to prevent getting stuck forever
    if (millis() - timeout_start > 5000) {
      Serial.println("Homing failed: Timed out trying to reach target angle.");
      setMotorVoltage(0);
      return;
    }
  }
  setMotorVoltage(0); // Final stop
  Serial.println("Target Angle Reached.");
}


void setup() {
  Serial.begin(115200);
  Serial.println("\n--- Advanced Homing Example ---");

  if (!encoder.init()) {
    Serial.println("FATAL: Encoder initialization failed.");
    while(1);
  }
  smoothed_encoder.init();

  performHomingSequence();

  Serial.println("\nHoming Complete. Starting normal operation...");
}


void loop() {
  unsigned long currentMicros = micros();

  if (currentMicros - previousMicrosSensor >= intervalMicrosSensor) {
    previousMicrosSensor = currentMicros;
    smoothed_encoder.update();
  }

  if (currentMicros - previousMicrosFSM >= intervalMicrosFSM) {
    previousMicrosFSM = currentMicros;
    float angle = smoothed_encoder.getAngle();
    float velocity = smoothed_encoder.getVelocity();

    Serial.print("Angle: ");
    Serial.print(angle, 4);
    Serial.print("\tVelocity: ");
    Serial.println(velocity, 4);
  }
}