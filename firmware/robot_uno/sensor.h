/**
 * sensor.h — sensor head: HC-SR04 ultrasonic sensor mounted on an SG90 servo.
 *
 * Non-blocking: call Sensor::update() every loop. It pings the HC-SR04 every
 * US_INTERVAL_MS (once the servo has settled) and, in scan mode, sweeps the
 * servo between SCAN_MIN_DEG and SCAN_MAX_DEG, reporting one point per step
 * through the scan callback.
 *
 * Only readings taken while the sensor looks straight ahead (and the servo
 * has settled) are used for obstacle blocking — see Sensor::forward().
 */
#pragma once
#include <Arduino.h>

namespace Sensor {

/** Called for every scan point: angle in degrees, distance in cm (-1 = no echo). */
typedef void (*ScanCallback)(uint8_t angleDeg, int16_t cm);

void begin(ScanCallback onScanPoint);
void update(uint32_t nowMs);

/** Point the sensor to an angle (manual "look"). Cancels scan mode. */
void lookAt(uint8_t deg);
/** Start/stop sweeping. Stopping re-centres the sensor. */
void setScanning(bool on);

/** False when SENSOR_HEAD_INSTALLED = 0 (optional upgrade not fitted yet). */
bool installed();

bool scanning();
uint8_t angle();
/** Most recent reading at any angle, cm (-1 = no echo / nothing in range). */
int16_t lastCm();

/**
 * Forward distance for obstacle logic. Returns false while the reading is not
 * trustworthy (scanning, looking sideways, servo moving, reading too old).
 * cm = -1 means "no echo" = nothing within ~4 m.
 */
bool forward(int16_t& cm, uint32_t nowMs);

} // namespace Sensor
