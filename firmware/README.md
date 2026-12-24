# Firmware

| Folder | Runs on | Needed? |
|---|---|---|
| `robot_uno/` | Arduino UNO | **yes** |
| `esp_bridge/` | ESP8266 | no, optional alternative (WebSocket instead of HTTP) |

**Default (AT mode, `LINK_MODE_AT 1`):** the ESP8266 keeps its factory AT firmware and works as a WiFi modem. The UNO sets up the access point, serves the packed app and takes commands as HTTP requests (`GET /c?<lines>`, about 9 per second). The UNO also makes every safety decision.

## Upload

1. Install the Arduino IDE and the *Servo* library.
2. Take the two shield jumper caps (columns 0 and 1) **off**.
3. Open `robot_uno/robot_uno.ino`, select *Arduino Uno* and upload.
4. Put the caps back: column 0 top + middle, column 1 middle + bottom. Press **RST**.

`robot_uno/webapp_uno.h` and `esp_bridge/webapp.h` are generated. After changing `app/index.html`, run `python tools/embed_webapp.py` and upload again.

## Modules

| File | Task |
|---|---|
| `config.h` | every setting: pins, speeds, ramps, distances |
| `wifi_link` | WiFi setup and link to the phone |
| `protocol` | command parser and status messages ([PROTOCOL.md](../docs/PROTOCOL.md)) |
| `drive` | skid-steer mixing |
| `safety` | emergency stop, failsafe, obstacle and battery limits |
| `motors` | L298N driver, ramp, pause before reversing |
| `sensor` | HC-SR04 on the servo, radar scan |
| `battery` | optional voltage measurement |

## Main loop

```mermaid
flowchart TD
  START([Power on / reset]) --> SETUP["setup()<br/>motors OFF · UART · servo centre<br/>ADC 1.1 V ref · watchdog 1 s"]
  SETUP --> LOOP
  LOOP["loop() — never blocks > 25 ms"] --> WDT[reset watchdog]
  WDT --> RX{"complete line<br/>received?"}
  RX -- yes --> PARSE{valid?}
  PARSE -- no --> ERR[send ERR:code] --> RX
  PARSE -- yes --> FEED["refresh failsafe timer<br/>execute: drive / E-stop / servo / ping …"] --> RX
  RX -- "no (max 4 per loop)" --> FS{"> 1 s since<br/>last valid line?"}
  FS -- "yes (first time)" --> STOPM["motors OFF immediately<br/>EV:FAILSAFE · wait for neutral"] --> SENS
  FS -- no --> SENS["sensor.update(): ping HC-SR04 every 60 ms<br/>scan step · battery filter"]
  SENS --> TICK{"10 ms<br/>elapsed?"}
  TICK -- yes --> MIX["kinematics: command → L/R target %"]
  MIX --> LIM["safety.limit():<br/>E-stop / failsafe → 0<br/>wait-neutral · obstacle (remove forward part)<br/>blind cap · battery cap"]
  LIM --> RAMP["motors.update(): ramp 250/400 %/s<br/>120 ms pause before reversing → PWM"]
  RAMP --> STAT
  TICK -- no --> STAT{"200 ms<br/>elapsed?"}
  STAT -- yes --> SEND[send ST status] --> LED
  STAT -- no --> LED[update status LED] --> LOOP
```

## Safety concept

| Hazard | Measure | Where |
|---|---|---|
| Connection lost (WiFi, phone locked, out of range) | No valid line for 1 s (AT mode; 500 ms in bridge mode) → motors off | UNO `safety` |
| Driver phone disconnects cleanly | Stop sent immediately | ESP (bridge mode) |
| UNO firmware hangs | AVR watchdog reset (1 s) → motors off at boot | UNO |
| Robot jumps after reconnect / E-stop release | Moves only after a stop command (re-arm) | UNO `safety` |
| Collision ahead | Slow-down from 45 cm, forward blocked at 20 cm; turning/reversing still allowed | UNO `safety` + `sensor` |
| Sensor looking sideways | Forward speed capped at 30 %; forward command re-centres sensor | UNO |
| Gear damage from sudden load | Acceleration ramp, 120 ms pause before reversing, spin turns at 70 % | UNO `motors`, `drive` |
| Second phone interferes | One driver; viewers may only press STOP | ESP (bridge mode) |
| Emergency | Latched E-stop from any connected phone (or Space key) | App → UNO |
| Low battery | Warning flag; speed capped at 60 % when critical | UNO `battery` (needs the optional divider) |

## Settings

| What | File | Constant |
|---|---|---|
| WiFi name / password (AT mode) | robot_uno/config.h | `AP_SSID`, `AP_PASSWORD` |
| WiFi name / password (bridge mode) | esp_bridge/config.h | `AP_SSID`, `AP_PASSWORD` |
| Join existing WiFi instead | esp_bridge/config.h | `WIFI_USE_STATION 1`, `STA_SSID`, `STA_PASSWORD` |
| Max speed / dead-band | robot_uno/config.h | `MOTOR_MAX_PWM`, `MOTOR_MIN_PWM` |
| Ramp (gear protection) | robot_uno/config.h | `ACCEL_PCT_PER_S`, `DECEL_PCT_PER_S`, `REVERSE_DWELL_MS` |
| Turning behaviour | robot_uno/config.h | `GENTLE_TURN_INNER_RATIO`, `SPIN_SPEED_FACTOR` |
| Motor direction / drift | robot_uno/config.h | `*_MOTOR_INVERTED`, `*_TRIM` |
| Sensor head fitted (upgrade) | robot_uno/config.h | `SENSOR_HEAD_INSTALLED` (0 = not fitted) |
| Obstacle distances | robot_uno/config.h | `OBSTACLE_STOP_CM`, `OBSTACLE_SLOW_CM` |
| Failsafe timeout | robot_uno/config.h | `LINK_TIMEOUT_MS` |
| Battery thresholds | robot_uno/config.h | `BATTERY_LOW_MV`, `BATTERY_CRITICAL_MV`, `BATTERY_CAL` |

