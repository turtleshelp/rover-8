/**
 * safety.h — every rule that can override what the app asks for.
 *
 *  - Emergency stop : latched. Motors cut immediately; stays stopped until "R".
 *  - Link failsafe  : no valid message for LINK_TIMEOUT_MS -> immediate stop.
 *  - Re-arm         : after boot, E-stop release or failsafe the robot only
 *                     moves again after it has received a "stop" command once
 *                     (prevents a jump when a held button reconnects).
 *  - Obstacle       : forward motion is scaled down below OBSTACLE_SLOW_CM and
 *                     removed below OBSTACLE_STOP_CM. Only the FORWARD part is
 *                     removed — the robot can still turn away or reverse.
 *  - Blind forward  : if the sensor is not looking ahead, forward speed is capped.
 *  - Battery        : critical voltage caps the speed.
 */
#pragma once
#include <Arduino.h>
#include "drive.h"

namespace Safety {

/** Bits of the "F" field in the status message (see docs/PROTOCOL.md). */
enum Flag : uint8_t {
  FLAG_ESTOP        = 1,   // emergency stop latched
  FLAG_LINK_LOST    = 2,   // failsafe active (no commands)
  FLAG_OBSTACLE     = 4,   // obstacle within stop distance ahead
  FLAG_SLOWED       = 8,   // forward speed reduced (slow zone / blind)
  FLAG_BATT_LOW     = 16,  // battery warning (set in main)
  FLAG_SCANNING     = 32,  // sensor sweep active (set in main)
  FLAG_WAIT_NEUTRAL = 64,  // waiting for a stop command before moving again
  FLAG_NO_SENSOR    = 128, // sensor head not installed (set in main)
};

enum class Event : uint8_t { None, LinkLost, LinkRestored, ObstacleAhead, ObstacleCleared };

/** Call for every VALID message from the app (any command, incl. heartbeat). */
void messageReceived(uint32_t nowMs);
/** Call every loop. Returns LinkLost / LinkRestored on a state change. */
Event checkLink(uint32_t nowMs);

void setLinkTimeout(uint16_t ms);
uint16_t linkTimeout();

void triggerEStop();
void releaseEStop();
bool eStopped();
bool linkLost();

/**
 * Apply all safety limits to the requested speeds.
 * fwdValid/fwdCm come from Sensor::forward(); battCritical from Battery.
 * ev returns ObstacleAhead / ObstacleCleared on a change.
 */
WheelSpeeds limit(WheelSpeeds requested, bool fwdValid, int16_t fwdCm,
                  bool battCritical, Event& ev);

/** Safety-owned status flags (ESTOP, LINK_LOST, OBSTACLE, SLOWED, WAIT_NEUTRAL). */
uint8_t flags();

} // namespace Safety
