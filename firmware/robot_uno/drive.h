/**
 * drive.h — skid-steer kinematics: converts app commands into left/right
 * motor speeds (signed %). Pure functions, no hardware access.
 *
 *   Command | Left motor            | Right motor
 *   --------+-----------------------+----------------------
 *   F       | +s                    | +s
 *   B       | -s                    | -s
 *   L (spin)| -s*SPIN               | +s*SPIN      (turn on the spot)
 *   R (spin)| +s*SPIN               | -s*SPIN
 *   FL      | +s*INNER              | +s           (gentle curve left)
 *   FR      | +s                    | +s*INNER
 *   BL      | -s*INNER              | -s
 *   BR      | -s                    | -s*INNER
 *   S       | 0                     | 0
 */
#pragma once
#include <Arduino.h>

enum class DriveDir : uint8_t {
  Stop, Forward, Backward, SpinLeft, SpinRight,
  ForwardLeft, ForwardRight, BackwardLeft, BackwardRight
};

struct WheelSpeeds {
  float left;
  float right;
};

/** Discrete direction (D-pad) + speed 0..100 % -> wheel speeds. */
WheelSpeeds mixDirection(DriveDir dir, uint8_t speedPct);

/** Joystick x (right +), y (forward +) in -100..100, scaled by maxSpeedPct. */
WheelSpeeds mixJoystick(int16_t x, int16_t y, uint8_t maxSpeedPct);

/** "F", "FL", ... -> DriveDir. Returns false for unknown codes. */
bool parseDirection(const char* code, DriveDir& out);

/** DriveDir -> "F", "FL", ... (for status messages). */
const char* directionCode(DriveDir dir);

inline bool isZero(const WheelSpeeds& w) { return w.left == 0.0f && w.right == 0.0f; }
