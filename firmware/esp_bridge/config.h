/**
 * config.h — settings of the ESP8266 WiFi bridge (runs on the ESP8266 UNO shield).
 */
#pragma once
#include <Arduino.h>

#define BRIDGE_VERSION "1.0.0"

// ---------------------------------------------------------------------------
// WiFi
// ---------------------------------------------------------------------------
// 0 = Access-point mode (DEFAULT): the robot opens its own WiFi network.
//     Works anywhere (lab, exhibition), no router needed. Robot IP 192.168.4.1.
// 1 = Station mode: join an existing WiFi (e.g. a phone hotspot). Falls back
//     to access-point mode if the network is not found within the timeout.
#define WIFI_USE_STATION 0

// Access point. Give every robot its own SSID if several teams share a room.
static const char AP_SSID[]     = "Rover8";     // default network name
static const char AP_PASSWORD[] = "cpps2026";   // WPA2, min. 8 characters
static const uint8_t AP_CHANNEL = 6;            // 1, 6 or 11; change if the room is crowded
static const uint8_t AP_MAX_CLIENTS = 4;

// Station mode
static const char STA_SSID[]     = "your-hotspot";
static const char STA_PASSWORD[] = "your-password";
static const uint32_t STA_CONNECT_TIMEOUT_MS = 15000;
static const char MDNS_NAME[] = "rover8";       // -> http://rover8.local (station mode)

// ---------------------------------------------------------------------------
// Servers
// ---------------------------------------------------------------------------
static const uint16_t HTTP_PORT = 80;    // serves the web app
static const uint16_t WS_PORT   = 81;    // WebSocket (TCP) used by the web app
static const uint16_t TCP_PORT  = 2323;  // raw TCP line protocol (test tools, other apps)
static const uint32_t HTTP_DRIVER_TIMEOUT_MS = 1500; // App Inventor (HTTP) driver silent -> seat freed

// ---------------------------------------------------------------------------
// UART to the UNO
// ---------------------------------------------------------------------------
static const uint32_t UNO_BAUD = 57600;  // must equal LINK_BAUD in robot_uno/config.h
static const size_t   MAX_LINE = 64;

// Status LED (blue LED of the ESP-12 module, GPIO2, active LOW).
// Solid = a driver is connected, blinking = waiting for a phone.
static const int8_t PIN_ESP_LED = 2;     // -1 to disable
