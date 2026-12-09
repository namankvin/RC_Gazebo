# Car Firmware & Custom Force-Feedback Steering (`ESP32HWEncoderLib`)

This folder contains the standalone ESP32 hardware quadrature encoder library used for **custom force-feedback steering** in SmashKarts.

## Contents

- `ESP32HWEncoderLib/` — Standalone extraction of SimpleFOC's `ESP32HWEncoder` using the ESP32 hardware PCNT (Pulse Counter) peripheral for high-rate quadrature angle and velocity tracking without pulling in the full SimpleFOC library dependency.
  - Supports quadrature and step/dir modes with 16-bit hardware PCNT overflow tracking and optional index-pin homing (`AdvancedHomingExample`, `BasicUsage`).
  - Used with the custom force-feedback steering wheel base (`../Wheel_base_1.ino`) and car nodes (`../Car_1.ino`, `../Car_2.ino`).
