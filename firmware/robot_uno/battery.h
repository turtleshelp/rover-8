/**
 * battery.h — battery pack voltage via a 68k/10k divider on A0.
 *
 * Uses the internal 1.1 V ADC reference (independent of the sagging 5 V rail)
 * and an exponential filter so motor current spikes do not trigger warnings.
 * Set BATTERY_SENSE_ENABLED to 0 in config.h if the divider is not fitted.
 */
#pragma once
#include <Arduino.h>

namespace Battery {
void begin();
void update(uint32_t nowMs);
/** Filtered pack voltage in mV; 0 = not measured / divider not fitted. */
uint16_t millivolts();
/** Warning level reached (with hysteresis). */
bool low();
/** Critical level: firmware limits speed to LOW_BATT_SPEED_LIMIT_PCT. */
bool critical();
} // namespace Battery
