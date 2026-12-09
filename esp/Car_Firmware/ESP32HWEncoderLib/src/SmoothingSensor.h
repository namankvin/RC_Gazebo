#ifndef SMOOTHING_SENSOR_H
#define SMOOTHING_SENSOR_H

#include "Arduino.h"
#include "Sensor.h"
#include "lowpass_filter.h"

class SmoothingSensor : public Sensor
{
  public:
    SmoothingSensor(Sensor& s, float Tf = 0.05f);

    void update() override;
    float getVelocity() override;
    int needsSearch() override;
    bool init() override;

    unsigned int sensor_downsample = 0;
    unsigned int sensor_cnt = 0;

  protected:
    float getSensorAngle() override;

    Sensor& _wrapped;
    LowPassFilter lpf;
};

#endif
