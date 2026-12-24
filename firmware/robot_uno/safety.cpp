/**
 * safety.cpp — see safety.h.
 */
#include "safety.h"
#include "config.h"

namespace {
bool estop = false;
bool lost = true;          // no link until the first valid message
bool restoredPending = false;
bool waitNeutral = true;   // must see a stop command after boot
bool obstacle = false;
bool slowed = false;
uint32_t lastRxMs = 0;
uint16_t timeoutMs = LINK_TIMEOUT_MS;

/** Scale both sides equally so that neither exceeds capPct. */
WheelSpeeds capMagnitude(WheelSpeeds w, float capPct) {
  const float m = max(fabs(w.left), fabs(w.right));
  if (m > capPct && m > 0.0f) {
    const float k = capPct / m;
    w.left *= k;
    w.right *= k;
  }
  return w;
}
} // namespace

void Safety::messageReceived(uint32_t now) {
  lastRxMs = now;
  if (lost) {
    lost = false;
    restoredPending = true;
  }
}

Safety::Event Safety::checkLink(uint32_t now) {
  if (restoredPending) {
    restoredPending = false;
    return Event::LinkRestored;
  }
  if (!lost && (now - lastRxMs) > timeoutMs) {
    lost = true;
    waitNeutral = true;
    return Event::LinkLost;
  }
  return Event::None;
}

void Safety::setLinkTimeout(uint16_t ms) {
  timeoutMs = constrain(ms, LINK_TIMEOUT_MIN_MS, LINK_TIMEOUT_MAX_MS);
}
uint16_t Safety::linkTimeout() { return timeoutMs; }

void Safety::triggerEStop() { estop = true; }
void Safety::releaseEStop() {
  estop = false;
  waitNeutral = true;
}
bool Safety::eStopped() { return estop; }
bool Safety::linkLost() { return lost; }

WheelSpeeds Safety::limit(WheelSpeeds req, bool fwdValid, int16_t fwdCm,
                          bool battCritical, Event& ev) {
  ev = Event::None;

  // --- Obstacle state (independent of motion, so the app can show it) -------
  if (OBSTACLE_ENABLED && fwdValid) {
    const bool was = obstacle;
    const int16_t stopCm = OBSTACLE_STOP_CM + (obstacle ? OBSTACLE_HYST_CM : 0);
    obstacle = (fwdCm >= 0 && fwdCm <= stopCm);
    if (obstacle && !was) ev = Event::ObstacleAhead;
    if (!obstacle && was) ev = Event::ObstacleCleared;
  }
  slowed = false;

  // --- Hard stops ------------------------------------------------------------
  if (estop || lost) return {0.0f, 0.0f};
  if (waitNeutral) {
    if (!isZero(req)) return {0.0f, 0.0f};
    waitNeutral = false;
  }

  // --- Obstacle / blind forward limit ----------------------------------------
  // Split the command into a forward part (average of both sides) and a
  // rotation part. Only the forward part is reduced, so turning away from a
  // wall and reversing always stay possible.
  const float fwd = (req.left + req.right) * 0.5f;
  if (OBSTACLE_ENABLED && fwd > 0.0f) {
    float allowed = fwd;
    if (!fwdValid) {
      allowed = min(fwd, BLIND_FORWARD_MAX_PCT);
    } else if (obstacle) {
      allowed = 0.0f;
    } else if (fwdCm >= 0 && fwdCm < OBSTACLE_SLOW_CM) {
      const float k = (float)(fwdCm - OBSTACLE_STOP_CM) /
                      (float)(OBSTACLE_SLOW_CM - OBSTACLE_STOP_CM);
      allowed = fwd * constrain(k, 0.0f, 1.0f);
    }
    if (allowed < fwd) {
      slowed = true;
      req.left += allowed - fwd;
      req.right += allowed - fwd;
    }
  }

  // --- Battery --------------------------------------------------------------
  if (battCritical) req = capMagnitude(req, LOW_BATT_SPEED_LIMIT_PCT);
  return req;
}

uint8_t Safety::flags() {
  uint8_t f = 0;
  if (estop) f |= FLAG_ESTOP;
  if (lost) f |= FLAG_LINK_LOST;
  if (obstacle) f |= FLAG_OBSTACLE;
  if (slowed) f |= FLAG_SLOWED;
  if (waitNeutral) f |= FLAG_WAIT_NEUTRAL;
  return f;
}
