/**
 * esp_flash_relay.ino — use the UNO as a USB <-> ESP8266 relay to flash the
 * WiFi shield's ESP when the direct way (UNO RESET -> GND, caps swapped) fails
 * because the PC's TX signal reaches the ESP too weak through the UNO's 1 k
 * resistor and the shield's level shifter.
 *
 * Wiring (shield jumper block, rows ESP_TX / DIGITAL / ESP_RX):
 *   column 2: TOP + MIDDLE     -> ESP TX  goes to UNO D2 (SoftwareSerial RX)
 *   column 3: MIDDLE + BOTTOM  -> ESP RX  comes from UNO D3 (SoftwareSerial TX)
 *   columns 0 and 1: NO caps (USB serial stays free)
 *   ESP in flash mode: J1 IO0 -> GND, press NRST.
 *
 * Then flash with esptool at RELAY_BAUD (e.g. --baud 38400).
 * Afterwards re-upload firmware/robot_uno (this sketch replaces it).
 */
#include <SoftwareSerial.h>

static const long RELAY_BAUD = 38400;   // same on both sides; esptool --baud 38400
SoftwareSerial esp(2, 3);               // RX = D2 (from ESP TX), TX = D3 (to ESP RX)

void setup() {
  // Motor driver inputs low, so nothing moves while the relay runs.
  const uint8_t motorPins[] = {11, 10, 9, 8, 7, 6};
  for (uint8_t p : motorPins) { pinMode(p, OUTPUT); digitalWrite(p, LOW); }
  Serial.begin(RELAY_BAUD);
  esp.begin(RELAY_BAUD);
}

void loop() {
  // PC -> ESP (esptool commands)
  while (Serial.available()) esp.write((uint8_t)Serial.read());
  // ESP -> PC (responses)
  while (esp.available()) Serial.write((uint8_t)esp.read());
}
