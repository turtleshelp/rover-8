/**
 * drive.cpp — see drive.h.
 */
#include "drive.h"
#include "config.h"

namespace {
struct DirEntry {
  const char* code;
  DriveDir dir;
};
const DirEntry DIRS[] = {
  {"S", DriveDir::Stop},          {"F", DriveDir::Forward},
  {"B", DriveDir::Backward},      {"L", DriveDir::SpinLeft},
  {"R", DriveDir::SpinRight},     {"FL", DriveDir::ForwardLeft},
  {"FR", DriveDir::ForwardRight}, {"BL", DriveDir::BackwardLeft},
  {"BR", DriveDir::BackwardRight},
};
} // namespace

WheelSpeeds mixDirection(DriveDir dir, uint8_t speedPct) {
  const float s = min(speedPct, (uint8_t)100);
  const float inner = s * GENTLE_TURN_INNER_RATIO;
  const float spin = s * SPIN_SPEED_FACTOR;
  switch (dir) {
    case DriveDir::Forward:       return {s, s};
    case DriveDir::Backward:      return {-s, -s};
    case DriveDir::SpinLeft:      return {-spin, spin};
    case DriveDir::SpinRight:     return {spin, -spin};
    case DriveDir::ForwardLeft:   return {inner, s};
    case DriveDir::ForwardRight:  return {s, inner};
    case DriveDir::BackwardLeft:  return {-inner, -s};
    case DriveDir::BackwardRight: return {-s, -inner};
    case DriveDir::Stop:
    default:                      return {0.0f, 0.0f};
  }
}

WheelSpeeds mixJoystick(int16_t x, int16_t y, uint8_t maxSpeedPct) {
  if (abs(x) < JOY_DEADZONE) x = 0;
  if (abs(y) < JOY_DEADZONE) y = 0;

  // "Arcade" mixing: y drives both sides, x adds to one side and removes from the other.
  const float fx = constrain(x, -100, 100) / 100.0f * JOY_TURN_GAIN;
  const float fy = constrain(y, -100, 100) / 100.0f;
  float l = fy + fx;
  float r = fy - fx;

  // Keep the ratio if one side would exceed 100 %.
  const float m = max(fabs(l), fabs(r));
  if (m > 1.0f) {
    l /= m;
    r /= m;
  }
  const float scale = min(maxSpeedPct, (uint8_t)100);
  return {l * scale, r * scale};
}

bool parseDirection(const char* code, DriveDir& out) {
  for (const DirEntry& e : DIRS) {
    if (strcmp(code, e.code) == 0) {
      out = e.dir;
      return true;
    }
  }
  return false;
}

const char* directionCode(DriveDir dir) {
  for (const DirEntry& e : DIRS) {
    if (e.dir == dir) return e.code;
  }
  return "?";
}
