/**
 * config.h — every tunable constant of the UNO firmware lives here.
 *
 * Project : ROVER-8, an 8-wheel skid-steer robot with 3D-printed
 *           chassis, gears and wheels
 * Target  : Arduino UNO R3 + L298N + ESP8266 UNO WiFi shield
 *
 * Change values here, never in the modules. Units are in the names
 * (_MS = milliseconds, _CM = centimetres, _PCT = percent, _MV = millivolts).
 */
#pragma once
#include <Arduino.h>

#define FW_VERSION "1.0.0"

// =============================================================================
// 1. Link to the ESP8266
// =============================================================================
// LINK_MODE_AT 1 (team build since 1 Dec 2026): the ESP keeps its FACTORY AT
//   firmware (115200 baud). The UNO sets up the
//   access point with AT commands and serves the web app (app/index.html,
//   gzipped in webapp_uno.h) and the HTTP command endpoint /c?<lines> itself.
//   Serial = ESP, so the Serial Monitor cannot be used for commands.
// LINK_MODE_AT 0: the ESP runs firmware/esp_bridge and forwards lines (needs
//   the ESP to be flashed; see docs/HARDWARE.md).
#ifndef LINK_MODE_AT
#define LINK_MODE_AT 1
#endif
// Access point created by the UNO in AT mode (stored by the ESP).
#define AP_SSID     "Rover8"
#define AP_PASSWORD "cpps2026"   // WPA2, min. 8 characters
constexpr uint8_t  AP_CHANNEL = 11;       // 1, 6 or 11
constexpr uint16_t AT_PAGE_CHUNK = 1024;  // bytes per AT+CIPSEND (ESP max 2048)

// 0 = ESP8266 UNO shield on the hardware UART (D0/D1, shield DIP 1+2 ON). DEFAULT.
//     USB Serial Monitor and ESP share the same port: switch DIP 1+2 OFF to
//     upload sketches or to test with the Serial Monitor (see docs/TEST_PLAN.md).
// 1 = ESP wired to D2/D3 with SoftwareSerial. USB stays free for debugging,
//     but SoftwareSerial blocks interrupts while sending -> use 9600 baud and
//     expect slightly jittery servo/ultrasonic timing. Fallback only.
#ifndef LINK_USE_SOFTSERIAL
#define LINK_USE_SOFTSERIAL 0
#endif

#if LINK_MODE_AT
constexpr uint32_t LINK_BAUD = 115200;     // factory AT firmware speed
constexpr uint16_t STATUS_PERIOD_MS = 200;
#elif LINK_USE_SOFTSERIAL
constexpr uint32_t LINK_BAUD = 9600;       // must equal UNO_BAUD in esp_bridge/config.h
constexpr uint32_t USB_DEBUG_BAUD = 57600; // Serial Monitor speed in this mode
constexpr uint16_t STATUS_PERIOD_MS = 500; // slower: SoftwareSerial TX is blocking
#else
constexpr uint32_t LINK_BAUD = 57600;      // must equal UNO_BAUD in esp_bridge/config.h
constexpr uint16_t STATUS_PERIOD_MS = 200; // status telemetry rate (5 Hz)
#endif
constexpr uint8_t PIN_SOFT_RX = 2;          // only used when LINK_USE_SOFTSERIAL = 1
constexpr uint8_t PIN_SOFT_TX = 3;

// =============================================================================
// 2. Pin mapping (see docs/HARDWARE.md for the wiring diagram)
// =============================================================================
// The L298N header ENA IN1 IN2 IN3 IN4 ENB goes to D11 D10 D9 D8 D7 D6 in
// order: one straight 6-wire ribbon (team wiring, 1 Dec 2026).
// The Servo library uses Timer1 and therefore DISABLES analogWrite() on D9/D10.
// That is fine here: D9/D10 only carry direction signals (no PWM needed).
// Motor PWM is on D11 (Timer2) and D6 (Timer0); motors.cpp sets Timer2 to the
// same ~980 Hz as Timer0 so both sides behave the same at low speed.
// On the team robot L298N channel A (OUT1/OUT2) drives the physical RIGHT side
// and channel B (OUT3/OUT4) the LEFT side (found by spin test, 1 Dec 2026).
// Left/right below mean the robot's sides, seen with the sensor at the front.
constexpr uint8_t PIN_LEFT_PWM  = 6;   // L298N ENB (remove the ENB jumper!)
constexpr uint8_t PIN_LEFT_IN1  = 8;   // L298N IN3
constexpr uint8_t PIN_LEFT_IN2  = 7;   // L298N IN4
constexpr uint8_t PIN_RIGHT_PWM = 11;  // L298N ENA (remove the ENA jumper!)
constexpr uint8_t PIN_RIGHT_IN3 = 10;  // L298N IN1
constexpr uint8_t PIN_RIGHT_IN4 = 9;   // L298N IN2
constexpr uint8_t PIN_SERVO     = 5;   // SG90 signal (orange), optional upgrade
constexpr uint8_t PIN_US_TRIG   = A1;  // HC-SR04 TRIG
constexpr uint8_t PIN_US_ECHO   = A2;  // HC-SR04 ECHO
constexpr uint8_t PIN_BATTERY   = A0;  // battery voltage divider (68k / 10k)
constexpr uint8_t PIN_STATUS_LED = LED_BUILTIN; // D13

static_assert(PIN_LEFT_PWM != 9 && PIN_LEFT_PWM != 10 &&
              PIN_RIGHT_PWM != 9 && PIN_RIGHT_PWM != 10,
              "D9/D10 lose PWM when the Servo library is used");
static_assert((PIN_LEFT_PWM == 3 || PIN_LEFT_PWM == 5 || PIN_LEFT_PWM == 6 || PIN_LEFT_PWM == 11) &&
              (PIN_RIGHT_PWM == 3 || PIN_RIGHT_PWM == 5 || PIN_RIGHT_PWM == 6 || PIN_RIGHT_PWM == 11),
              "ENA/ENB need a PWM pin that the Servo library leaves alone (3, 5, 6, 11)");
static_assert(PIN_SERVO != PIN_LEFT_PWM && PIN_SERVO != PIN_LEFT_IN1 && PIN_SERVO != PIN_LEFT_IN2 &&
              PIN_SERVO != PIN_RIGHT_PWM && PIN_SERVO != PIN_RIGHT_IN3 && PIN_SERVO != PIN_RIGHT_IN4,
              "servo pin collides with a motor pin");

// =============================================================================
// 3. Motors and acceleration ramp (protects the 3D-printed gear trains)
// =============================================================================
// If a side spins the wrong way, flip its INVERTED flag (no rewiring needed).
// Team robot (wheel-top test, 1 Dec 2026): with these pins and LEFT=false /
// RIGHT=true both sides ran backwards on "forward" and spin-left was mirrored,
// so both flags are flipped.
constexpr bool  LEFT_MOTOR_INVERTED  = true;
constexpr bool  RIGHT_MOTOR_INVERTED = false;
// Straight-line trim: reduce the faster side slightly (e.g. 0.95) if the robot drifts.
constexpr float LEFT_TRIM  = 1.00f;
constexpr float RIGHT_TRIM = 1.00f;

// PWM duty range that maps to 1..100 %. Below MOTOR_MIN_PWM the geared motors
// only hum (L298N loses ~2 V), so 1 % already starts at MIN_PWM.
// The L298N drops ~2 V; the yellow "TT" gear motors are rated 3..6 V.
// Team build (Dec 2026): split supply. 4xAA (6 V) -> L298N 12V terminal (motors only);
// 9 V block -> switch -> UNO VIN (UNO, WiFi, sensor; UNO 5V feeds the servo and
// the L298N logic, 5V-EN jumper OUT). The motors only see ~3-3.5 V, so full PWM.
// Pick the line that matches the MOTOR pack:
//   4xAA (6 V)             MIN 130 / MAX 255  <- current setting (team build)
//   6xAA (9 V)             MIN 100 / MAX 210
//   2x18650 Li-ion (8.4 V) MIN 90 / MAX 230
//   8xAA in series (12 V)  MIN 60 / MAX 150   (never above ~160 on 12 V)
constexpr uint8_t MOTOR_MIN_PWM = 130;  // below 130 one side starts late / only hums on 6 V
constexpr uint8_t MOTOR_MAX_PWM = 255;
static_assert(MOTOR_MIN_PWM < MOTOR_MAX_PWM, "MIN must be below MAX");

// Split supply since 11 Dec 2026 (separate motor and UNO batteries): motor current dips no
// longer reach the UNO/WiFi, so the snappy ramp is back (0 -> 100 % in ~0.4 s).
// One shared 9 V battery needs 120 here (slow start) or the WiFi restarts.
constexpr float    ACCEL_PCT_PER_S  = 250.0f;
constexpr float    DECEL_PCT_PER_S  = 400.0f; // normal slow-down: 100 % -> 0 in ~0.25 s
constexpr uint16_t REVERSE_DWELL_MS = 120;    // pause at 0 before reversing (gear backlash)
constexpr uint8_t  CONTROL_PERIOD_MS = 10;    // ramp / control loop period (100 Hz)
// Start-up kick: when a motor starts from standstill it gets START_KICK_PCT for
// START_KICK_MS, then the normal ramp continues. Breaks static friction so a
// stiffer side (team robot: left side, forward only) starts together with the
// other. 0 ms = off. ON with the split supply; set 0 if UNO and motors share one
// battery (the kick is the biggest current spike).
constexpr uint16_t START_KICK_MS  = 200;  // 200 ms: motors on 6 V need a strong push to break static friction
constexpr float    START_KICK_PCT = 100.0f;
// Staggered start: when both motors start from standstill together, the right
// one waits this long, so the two start-up currents do not add up. 0 = off.
constexpr uint16_t START_STAGGER_MS = 0;   // 150 with one shared battery

// =============================================================================
// 4. Kinematics (skid steering)
// =============================================================================
constexpr float   GENTLE_TURN_INNER_RATIO = 0.35f; // FL/FR/BL/BR: inner side speed factor
constexpr float   SPIN_SPEED_FACTOR       = 0.70f; // L/R spin on the spot: speed factor
                                                   // (skid turns load the gears most)
constexpr float   JOY_TURN_GAIN = 0.70f;           // joystick: how strong x steers
constexpr uint8_t JOY_DEADZONE  = 8;               // joystick: |x|,|y| below this = 0
constexpr uint8_t DEFAULT_SPEED_PCT = 50;

// =============================================================================
// 5. Safety
// =============================================================================
// HTTP over AT commands is slower than a WebSocket (~100-250 ms per request),
// so the failsafe allows 1 s there.
constexpr uint16_t LINK_TIMEOUT_MS = LINK_MODE_AT ? 1000 : 500; // failsafe: stop if no valid message
constexpr uint16_t LINK_TIMEOUT_MIN_MS = 100;   // range allowed for the "FS:" bench
constexpr uint16_t LINK_TIMEOUT_MAX_MS = 10000; //   command (Serial Monitor only)

// The HC-SR04 + servo head is an optional upgrade, fitted once the
// 8-wheel drive works. Keep 0 until it is wired: an unconnected ECHO pin floats
// and could fake obstacles. With 0: no servo pulses, no pings, no obstacle or
// "blind" limits, status O:-1 and flag NO_SENSOR (128). Set to 1 after fitting it.
#ifndef SENSOR_HEAD_INSTALLED
#define SENSOR_HEAD_INSTALLED 1   // servo (D5) + HC-SR04 (A1/A2) fitted, 2 Dec 2026
#endif

constexpr bool    OBSTACLE_ENABLED  = SENSOR_HEAD_INSTALLED;
constexpr int16_t OBSTACLE_STOP_CM  = 20;  // forward motion blocked at/below this
constexpr int16_t OBSTACLE_SLOW_CM  = 45;  // forward speed scaled down below this
constexpr int16_t OBSTACLE_HYST_CM  = 5;   // release block only above STOP + HYST
constexpr float   BLIND_FORWARD_MAX_PCT = 30.0f; // forward cap while sensor not looking ahead
constexpr bool    AUTO_CENTER_ON_FORWARD = true; // forward command re-centres the sensor

constexpr bool USE_HW_WATCHDOG = true;     // AVR watchdog resets a hung UNO (1 s)

// =============================================================================
// 6. Sensor head (servo + HC-SR04)
// =============================================================================
constexpr uint8_t  SERVO_CENTER_DEG = 90;  // adjust until the sensor looks straight ahead
constexpr uint8_t  SERVO_MIN_DEG    = 10;
constexpr uint8_t  SERVO_MAX_DEG    = 170;
constexpr uint8_t  SERVO_MS_PER_DEG = 3;   // SG90 ~0.1 s / 60 deg + margin
constexpr uint16_t SERVO_SETTLE_BASE_MS = 60;
constexpr uint16_t SERVO_DETACH_IDLE_MS = 1500; // 0 = keep powered (detach saves
                                                // current + stops jitter)
constexpr uint8_t  SCAN_MIN_DEG  = 30;     // sweep ("look around") range
constexpr uint8_t  SCAN_MAX_DEG  = 150;
constexpr uint8_t  SCAN_STEP_DEG = 15;

constexpr uint16_t US_INTERVAL_MS = 60;    // HC-SR04 needs >= 60 ms between pings
// AT mode: pulseIn() blocks the UNO; the UART buffer (64 B) overflows after ~5 ms of
// ESP data, so the range is capped at ~2 m (12 ms) and the sensor only pings in
// quiet moments (Link::quiet(): right after a reply, or with no phone connected).
constexpr uint32_t US_TIMEOUT_US  = 12000; // ~2 m max range; caps loop blocking
constexpr int16_t  US_MAX_CM      = 200;
constexpr uint8_t  FORWARD_TOLERANCE_DEG = 10; // reading counts as "ahead" within +-10 deg
constexpr uint16_t FORWARD_MAX_AGE_MS    = 400; // pings follow the ~9/s phone polls

static_assert(SCAN_MIN_DEG >= SERVO_MIN_DEG && SCAN_MAX_DEG <= SERVO_MAX_DEG &&
              SCAN_MIN_DEG < SCAN_MAX_DEG, "scan range must be inside servo range");
static_assert(OBSTACLE_SLOW_CM > OBSTACLE_STOP_CM + OBSTACLE_HYST_CM,
              "slow zone must start above the stop distance");

// =============================================================================
// 7. Battery measurement (pack voltage via divider 68k (top) / 10k (bottom) to A0)
// =============================================================================
// The internal 1.1 V ADC reference is used because the UNO's 5 V rail sags on a
// 6 V pack. Max measurable = 1.1 V * 7.8 = 8.58 V (covers 4xAA, 6xAA*, 2x18650).
// (*6xAA fresh = 9.6 V: use 82k/10k and set the ratio to 9.2.)
// No divider fitted? Set this to 0 (or tie A0 to GND). A floating A0 reads
// random voltages and can falsely trigger the "critical" 60 % speed cap.
#define BATTERY_SENSE_ENABLED 0   // team build: no divider fitted (V: reports 0)
constexpr float    BATTERY_DIVIDER_RATIO = (68.0f + 10.0f) / 10.0f;
constexpr float    BATTERY_VREF_MV = 1100.0f; // internal ref is 1.0..1.2 V per chip:
constexpr float    BATTERY_CAL     = 1.000f;  // calibrate: CAL = multimeter / displayed
constexpr uint16_t BATTERY_SAMPLE_MS = 100;
// If you ever fit the divider on the 12 V (8xAA) pack: use 120k/10k (ratio 13,
// max 14.3 V) and LOW 8800 / CRITICAL 8000. A 68k/10k divider saturates at 8.6 V.
// Team build: 4xAA (6 V) -> the 68k/10k divider above fits. Thresholds below are for 4xAA.
// 6xAA (82k/10k, ratio 9.2): LOW 6900, CRITICAL 6300.   2x18650: LOW 6800, CRITICAL 6400.
constexpr uint16_t BATTERY_LOW_MV      = 4600;
constexpr uint16_t BATTERY_CRITICAL_MV = 4200;
constexpr uint16_t BATTERY_HYST_MV     = 150;
constexpr uint16_t BATTERY_ABSENT_MV   = 1000; // below this: divider not fitted / USB only
constexpr float    LOW_BATT_SPEED_LIMIT_PCT = 60.0f; // speed cap when CRITICAL
