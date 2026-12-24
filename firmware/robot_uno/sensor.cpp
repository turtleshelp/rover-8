/**
 * sensor.cpp — see sensor.h.
 */
#include "sensor.h"
#include "config.h"
#include "wifi_link.h"
#include <Servo.h>

namespace {

Servo servo;
bool attached = false;
uint8_t curAngle = SERVO_CENTER_DEG;
uint32_t settledAt = 0;   // millis() at which the servo has reached curAngle
uint32_t lastPingMs = 0;
int16_t lastReading = -1;

// Last 3 forward readings for a median filter (rejects single echo glitches).
int16_t fwdBuf[3];
uint8_t fwdCount = 0, fwdIdx = 0;
uint32_t fwdAtMs = 0;

bool scanOn = false;
int8_t scanDir = 1;
Sensor::ScanCallback onPoint = nullptr;

inline bool settled(uint32_t now) { return (int32_t)(now - settledAt) >= 0; }

/** One HC-SR04 measurement. Blocks for at most US_TIMEOUT_US (25 ms). */
int16_t measureCm() {
  digitalWrite(PIN_US_TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(PIN_US_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_US_TRIG, LOW);
  const unsigned long us = pulseIn(PIN_US_ECHO, HIGH, US_TIMEOUT_US);
  if (us == 0) return -1;            // no echo within range
  const long cm = us / 58;           // speed of sound: 58 us per cm (round trip)
  return (cm > US_MAX_CM) ? -1 : (int16_t)cm;
}

void moveServo(uint8_t deg, uint32_t now) {
  deg = constrain(deg, SERVO_MIN_DEG, SERVO_MAX_DEG);
  if (deg == curAngle && attached) return;
  if (!attached) {
    servo.attach(PIN_SERVO);
    attached = true;
  }
  const uint8_t delta = abs((int)deg - (int)curAngle);
  servo.write(deg);
  curAngle = deg;
  settledAt = now + SERVO_SETTLE_BASE_MS + (uint32_t)delta * SERVO_MS_PER_DEG;
  fwdCount = 0; // old forward readings are no longer valid
}

void pushForward(int16_t cm, uint32_t now) {
  fwdBuf[fwdIdx] = cm;
  fwdIdx = (fwdIdx + 1) % 3;
  if (fwdCount < 3) fwdCount++;
  fwdAtMs = now;
}

} // namespace

void Sensor::begin(ScanCallback cb) {
  onPoint = cb;
  if (!installed()) return; // head not fitted: leave A1/A2/servo pin untouched
  pinMode(PIN_US_TRIG, OUTPUT);
  digitalWrite(PIN_US_TRIG, LOW);
  pinMode(PIN_US_ECHO, INPUT);
  servo.attach(PIN_SERVO);
  attached = true;
  servo.write(SERVO_CENTER_DEG);
  curAngle = SERVO_CENTER_DEG;
  settledAt = millis() + 500; // unknown start position: allow a full swing
}

void Sensor::update(uint32_t now) {
  if (!installed()) return;
  if (!settled(now)) return;

  if (scanOn) {
    if (now - lastPingMs < US_INTERVAL_MS) return;
    if (!Link::quiet()) return;             // never block while the ESP is talking
    lastPingMs = now;
    lastReading = measureCm();
    if (onPoint) onPoint(curAngle, lastReading);
    // Next angle, ping-pong between the scan limits.
    int16_t next = (int16_t)curAngle + scanDir * SCAN_STEP_DEG;
    if (next > SCAN_MAX_DEG || next < SCAN_MIN_DEG) {
      scanDir = -scanDir;
      next = (int16_t)curAngle + scanDir * SCAN_STEP_DEG;
    }
    moveServo((uint8_t)next, now);
    return;
  }

  if (now - lastPingMs >= US_INTERVAL_MS && Link::quiet()) {
    lastPingMs = now;
    lastReading = measureCm();
    if (abs((int)curAngle - (int)SERVO_CENTER_DEG) <= FORWARD_TOLERANCE_DEG) {
      pushForward(lastReading, now);
    }
  }

  // Detach an idle servo: no holding current, no jitter, less brown-out risk.
  if (SERVO_DETACH_IDLE_MS > 0 && attached &&
      (int32_t)(now - settledAt) > (int32_t)SERVO_DETACH_IDLE_MS) {
    servo.detach();
    attached = false;
  }
}

void Sensor::lookAt(uint8_t deg) {
  if (!installed()) return;
  scanOn = false;
  moveServo(deg, millis());
}

void Sensor::setScanning(bool on) {
  if (!installed()) return;
  if (on == scanOn) return;
  scanOn = on;
  if (on) {
    scanDir = 1;
    moveServo(SCAN_MIN_DEG, millis());
  } else {
    moveServo(SERVO_CENTER_DEG, millis());
  }
}

bool Sensor::installed() { return SENSOR_HEAD_INSTALLED != 0; }
bool Sensor::scanning() { return scanOn; }
uint8_t Sensor::angle() { return curAngle; }
int16_t Sensor::lastCm() { return lastReading; }

bool Sensor::forward(int16_t& cm, uint32_t now) {
  if (!installed()) return false;
  if (scanOn || fwdCount == 0 || !settled(now)) return false;
  if (abs((int)curAngle - (int)SERVO_CENTER_DEG) > FORWARD_TOLERANCE_DEG) return false;
  if (now - fwdAtMs > FORWARD_MAX_AGE_MS) return false;

  // Median of up to 3 samples; "no echo" (-1) is treated as "very far".
  int16_t v[3];
  for (uint8_t i = 0; i < fwdCount; i++) v[i] = (fwdBuf[i] < 0) ? INT16_MAX : fwdBuf[i];
  int16_t result;
  if (fwdCount == 1) {
    result = v[0];
  } else if (fwdCount == 2) {
    result = min(v[0], v[1]); // conservative: the nearer one
  } else {
    const int16_t a = v[0], b = v[1], c = v[2];
    result = max(min(a, b), min(max(a, b), c));
  }
  cm = (result == INT16_MAX) ? -1 : result;
  return true;
}
