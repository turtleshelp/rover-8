/**
 * motors.h — L298N motor channels and the ramped two-motor drive train.
 *
 * Speeds are signed percentages: +100 = full forward, -100 = full reverse,
 * 0 = coast. The DriveTrain never jumps to a new speed; it ramps towards the
 * target (ACCEL/DECEL in config.h) and pauses at zero before reversing so that
 * the 3D-printed gear trains never see a hard direction change.
 */
#pragma once
#include <Arduino.h>

/** One DC motor on one half of an L298N (EN = PWM, IN_A/IN_B = direction). */
class Motor {
public:
  void begin(uint8_t pinPwm, uint8_t pinA, uint8_t pinB, bool inverted, float trim);
  /** -100..+100 %. |percent| < 0.5 coasts. Maps 1..100 % to MIN..MAX PWM. */
  void drive(float percent);
  /** Both inputs LOW, PWM 0: motor spins freely (gentler on gears than braking). */
  void coast();

private:
  uint8_t pwm_ = 0, a_ = 0, b_ = 0;
  bool inverted_ = false;
  float trim_ = 1.0f;
};

/** Left + right motor with acceleration ramps and reversal dwell. */
class DriveTrain {
public:
  void begin();
  /** Set the wanted speeds (signed %). Takes effect gradually in update(). */
  void setTarget(float leftPct, float rightPct);
  /** Call every CONTROL_PERIOD_MS. Moves actual speeds towards the targets. */
  void update(uint32_t nowMs);
  /** Immediate stop without ramp (E-stop / failsafe). */
  void emergencyStop(uint32_t nowMs);

  float left() const { return left_.actual; }
  float right() const { return right_.actual; }
  bool stopped() const { return left_.actual == 0.0f && right_.actual == 0.0f; }

private:
  struct Channel {
    Motor motor;
    float target = 0.0f;   // wanted speed, %
    float actual = 0.0f;   // currently applied speed, %
    int8_t lastSign = 0;   // direction of the last non-zero speed
    uint32_t zeroAtMs = 0; // when the channel last reached 0
    uint32_t kickUntilMs = 0; // start-up kick active until (START_KICK_MS)
  };
  static void ramp(Channel& ch, float dtS, uint32_t nowMs);

  Channel left_, right_;
  uint32_t lastMs_ = 0;
  uint32_t rightHoldUntilMs_ = 0; // staggered start (START_STAGGER_MS)
};
