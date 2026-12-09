#include "SmoothingSensor.h"
#include "foc_utils.h"
#include "time_utils.h"

SmoothingSensor::SmoothingSensor(Sensor& s, float Tf) : _wrapped(s), lpf(Tf)
{
}

void SmoothingSensor::update() {
  // Update sensor, with optional downsampling of update rate
  if(sensor_cnt++ >= sensor_downsample) {
    sensor_cnt = 0;
    _wrapped.update();
  }

  // Copy state variables from the sensor
  angle_prev = _wrapped.angle_prev;
  angle_prev_ts = _wrapped.angle_prev_ts;
  full_rotations = _wrapped.full_rotations;

  // Perform angle prediction, using low-pass filtered velocity. But don't advance more than
  // pi/3 (equivalent to one step of block commutation) from the last true angle reading.
  float dt = (_micros() - angle_prev_ts) * 1e-6f;
  angle_prev += _constrain(lpf(_wrapped.getVelocity()) * dt, -_PI_3, _PI_3);

  // Handle wraparound of the projected angle
  if (angle_prev < 0) full_rotations -= 1, angle_prev += _2PI;
  else if (angle_prev >= _2PI) full_rotations += 1, angle_prev -= _2PI;
}


float SmoothingSensor::getVelocity() {
  return lpf(_wrapped.getVelocity());
}


int SmoothingSensor::needsSearch() {
  return _wrapped.needsSearch();
}


float SmoothingSensor::getSensorAngle() {
  return _wrapped.getSensorAngle();
}


bool SmoothingSensor::init() {
  _wrapped.init();
  lpf(_wrapped.getVelocity()); // prime the filter
  return true;
}
