/**
 * battery.cpp — see battery.h.
 */
#include "battery.h"
#include "config.h"

namespace {
bool isLow = false, isCritical = false;

#if BATTERY_SENSE_ENABLED
float filteredMv = 0.0f;
uint32_t lastSampleMs = 0;

float readMv() {
  const float k = BATTERY_VREF_MV * BATTERY_DIVIDER_RATIO * BATTERY_CAL / 1023.0f;
  return analogRead(PIN_BATTERY) * k;
}

/** Threshold with hysteresis: set below `level`, clear above `level + hyst`. */
bool hysteresis(bool state, float mv, uint16_t level) {
  if (state) return mv < (float)(level + BATTERY_HYST_MV);
  return mv < (float)level;
}
#endif
} // namespace

void Battery::begin() {
#if BATTERY_SENSE_ENABLED
  analogReference(INTERNAL);              // 1.1 V band-gap reference
  for (uint8_t i = 0; i < 5; i++) {       // first conversions after switching
    analogRead(PIN_BATTERY);              // the reference are inaccurate
    delay(2);
  }
  filteredMv = readMv();
#endif
}

void Battery::update(uint32_t now) {
#if BATTERY_SENSE_ENABLED
  if (now - lastSampleMs < BATTERY_SAMPLE_MS) return;
  lastSampleMs = now;
  filteredMv = filteredMv * 0.9f + readMv() * 0.1f; // ~1 s time constant

  if (filteredMv < BATTERY_ABSENT_MV) { // running from USB only / no divider
    isLow = isCritical = false;
    return;
  }
  isLow = hysteresis(isLow, filteredMv, BATTERY_LOW_MV);
  isCritical = hysteresis(isCritical, filteredMv, BATTERY_CRITICAL_MV);
#else
  (void)now;
#endif
}

uint16_t Battery::millivolts() {
#if BATTERY_SENSE_ENABLED
  return (filteredMv < BATTERY_ABSENT_MV) ? 0 : (uint16_t)(filteredMv + 0.5f);
#else
  return 0;
#endif
}

bool Battery::low() { return isLow; }
bool Battery::critical() { return isCritical; }
