/**
 * motors.cpp — see motors.h.
 */
#include "motors.h"
#include "config.h"

static inline int8_t signOf(float v) { return (v > 0.0f) - (v < 0.0f); }

// ----------------------------------------------------------------------------
// Motor
// ----------------------------------------------------------------------------
void Motor::begin(uint8_t pinPwm, uint8_t pinA, uint8_t pinB, bool inverted, float trim) {
  pwm_ = pinPwm;
  a_ = pinA;
  b_ = pinB;
  inverted_ = inverted;
  trim_ = trim;
  pinMode(pwm_, OUTPUT);
  pinMode(a_, OUTPUT);
  pinMode(b_, OUTPUT);
  coast();
}

void Motor::coast() {
  analogWrite(pwm_, 0);
  digitalWrite(a_, LOW);
  digitalWrite(b_, LOW);
}

void Motor::drive(float percent) {
  percent = constrain(percent, -100.0f, 100.0f);
  if (inverted_) percent = -percent;

  const float mag = fabs(percent);
  if (mag < 0.5f) {
    coast();
    return;
  }

  // 1..100 % -> MIN..MAX PWM, then per-side trim for straight driving.
  float duty = (MOTOR_MIN_PWM + (MOTOR_MAX_PWM - MOTOR_MIN_PWM) * (mag / 100.0f)) * trim_;
  duty = constrain(duty, 0.0f, 255.0f);

  // L298N truth table: IN_A=1, IN_B=0 -> forward; IN_A=0, IN_B=1 -> reverse.
  digitalWrite(a_, percent > 0 ? HIGH : LOW);
  digitalWrite(b_, percent > 0 ? LOW : HIGH);
  analogWrite(pwm_, (uint8_t)(duty + 0.5f));
}

// ----------------------------------------------------------------------------
// DriveTrain
// ----------------------------------------------------------------------------
void DriveTrain::begin() {
#if defined(__AVR_ATmega328P__)
  // D3/D11 PWM comes from Timer2, which the Arduino core runs in phase-correct
  // mode (~490 Hz), while D5/D6 (Timer0) run fast PWM (~980 Hz). Switch Timer2
  // to fast PWM (same prescaler 64) so both motors get ~980 Hz.
  if (PIN_LEFT_PWM == 11 || PIN_LEFT_PWM == 3 || PIN_RIGHT_PWM == 11 || PIN_RIGHT_PWM == 3) {
    TCCR2A |= _BV(WGM21) | _BV(WGM20);
  }
#endif
  left_.motor.begin(PIN_LEFT_PWM, PIN_LEFT_IN1, PIN_LEFT_IN2, LEFT_MOTOR_INVERTED, LEFT_TRIM);
  right_.motor.begin(PIN_RIGHT_PWM, PIN_RIGHT_IN3, PIN_RIGHT_IN4, RIGHT_MOTOR_INVERTED, RIGHT_TRIM);
  lastMs_ = millis();
}

void DriveTrain::setTarget(float leftPct, float rightPct) {
  left_.target = constrain(leftPct, -100.0f, 100.0f);
  right_.target = constrain(rightPct, -100.0f, 100.0f);
}

void DriveTrain::update(uint32_t nowMs) {
  float dt = (nowMs - lastMs_) / 1000.0f;
  lastMs_ = nowMs;
  if (dt > 0.1f) dt = 0.1f; // never jump more than 100 ms worth of ramp at once

  // Staggered start: both sides about to leave standstill -> hold the right one
  // for START_STAGGER_MS so the battery sees two smaller current steps.
  if (START_STAGGER_MS > 0 && left_.actual == 0.0f && right_.actual == 0.0f &&
      left_.target != 0.0f && right_.target != 0.0f) {
    rightHoldUntilMs_ = nowMs + START_STAGGER_MS;
  }
  ramp(left_, dt, nowMs);
  if ((int32_t)(rightHoldUntilMs_ - nowMs) > 0 && right_.actual == 0.0f) {
    right_.motor.coast();       // still waiting: stays at 0
  } else {
    ramp(right_, dt, nowMs);
  }
}

void DriveTrain::emergencyStop(uint32_t nowMs) {
  Channel* chs[2] = {&left_, &right_};
  for (Channel* ch : chs) {
    ch->target = 0.0f;
    ch->actual = 0.0f;
    ch->zeroAtMs = nowMs; // reversal dwell still applies after an E-stop
    ch->motor.coast();
  }
}

/**
 * Ramp one channel towards its target.
 *  1. If the target has the opposite sign of the current speed, the goal is 0
 *     first (decelerate, never flip direction under load).
 *  2. At 0, wait REVERSE_DWELL_MS before starting in the new direction so the
 *     gear backlash settles.
 *  3. Speeding up uses ACCEL, slowing down uses DECEL.
 */
void DriveTrain::ramp(Channel& ch, float dtS, uint32_t nowMs) {
  const float target = ch.target;
  const int8_t targetSign = signOf(target);
  float act = ch.actual;

  const bool reversing = (act != 0.0f && targetSign != 0 && targetSign != signOf(act));
  float goal = reversing ? 0.0f : target;

  const bool dwelling = (act == 0.0f && targetSign != 0 && ch.lastSign != 0 &&
                         targetSign != ch.lastSign &&
                         (nowMs - ch.zeroAtMs) < REVERSE_DWELL_MS);
  if (dwelling) goal = 0.0f;

  const float rate = (fabs(goal) > fabs(act)) ? ACCEL_PCT_PER_S : DECEL_PCT_PER_S;
  const float step = rate * dtS;
  const float diff = goal - act;
  if (fabs(diff) <= step) {
    act = goal;
  } else {
    act += (diff > 0.0f) ? step : -step;
  }

  if (act != 0.0f) {
    if (ch.actual == 0.0f) ch.kickUntilMs = nowMs + START_KICK_MS; // starting from standstill
    ch.lastSign = signOf(act);
  } else if (ch.actual != 0.0f) {
    ch.zeroAtMs = nowMs; // just arrived at zero
  }
  ch.actual = act;

  // Start-up kick: a short burst of START_KICK_PCT breaks static friction, so a
  // stiffer side does not lag behind the ramp. The ramp value itself is kept.
  float out = act;
  if (act != 0.0f && (int32_t)(ch.kickUntilMs - nowMs) > 0 && fabs(act) < START_KICK_PCT) {
    out = signOf(act) * START_KICK_PCT;
  }
  ch.motor.drive(out);
}
