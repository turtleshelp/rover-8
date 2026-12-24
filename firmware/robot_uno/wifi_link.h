/**
 * wifi_link.h — serial link to the ESP8266 WiFi bridge.
 *
 * The UNO never speaks WiFi itself: the ESP8266 (firmware/esp_bridge) runs the
 * WiFi access point, web app, WebSocket and TCP servers and forwards every
 * text line 1:1 over the UART. To the UNO, a phone and the Arduino Serial
 * Monitor look identical — which is what makes bench testing without WiFi easy.
 *
 * Mode is selected with LINK_USE_SOFTSERIAL in config.h.
 */
#pragma once
#include <Arduino.h>

namespace Link {
void begin();
/** Next complete line from the ESP (or USB in SoftwareSerial mode), else nullptr. */
char* readLine();
/** Output towards the app (and USB in SoftwareSerial mode). */
Print& out();
/**
 * AT mode: called while the UNO waits for the ESP (sending the web page can
 * take ~2 s). Must keep the failsafe and motor ramps running and feed the
 * watchdog. Must not call Link functions itself.
 */
void setIdleHook(void (*hook)());
/**
 * True when a blocking task (ultrasonic ping, up to ~12 ms) will not make the
 * UART buffer overflow: no ESP data pending and none expected right now.
 * Always true outside AT mode.
 */
bool quiet();
} // namespace Link
