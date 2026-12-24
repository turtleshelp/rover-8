# Test plan and troubleshooting

Work through the stages in order. Each stage only adds one new component, so a failure
always points to what you just added. **Jack the robot up during stages 1–3** (wheels off the
table, e.g. on a box) so it cannot drive away.

Record results in the table at the end.

---

## Stage 0 — Software setup (once)

1. Install **Arduino IDE 2.x**.
2. UNO: *Tools → Board → Arduino AVR Boards → Arduino Uno*. Library: **Servo** (built-in; if missing,
   install it via *Library Manager*).
3. ESP8266: *File → Preferences → Additional boards manager URLs* add
   `https://arduino.esp8266.com/stable/package_esp8266com_index.json`, then install
   **esp8266 by ESP8266 Community** (3.1.x) in the *Boards Manager*.
   Install library **WebSockets by Markus Sattler** (2.x) in the *Library Manager*.
4. Open `firmware/robot_uno/robot_uno.ino` and click **Verify**. It must compile without errors.

## Stage 1 — UNO + motors, no WiFi (Serial Monitor)

> **Default (AT mode) builds:** the serial port belongs to the ESP, so for this stage set `LINK_MODE_AT 0`
> in `config.h`, upload, and set it back to 1 for Stage 3.
> "DIP 1+2 OFF" means both jumper caps (columns 0 and 1) off on shields with a jumper block.

Setup: shield DIP **1+2 OFF**, USB connected, 4×AA motor pack connected (USB alone cannot drive
the motors).

1. Upload `robot_uno.ino`.
2. Open the Serial Monitor: **57600 baud, "Newline"**.
3. Expected: `BOOT:CPPS-UNO,1.0.0`, the help text, then `ST;...` lines 5× per second with `F:194`
   (LINK_LOST 2 + WAIT_NEUTRAL 64 + NO_SENSOR 128 while the sensor is not installed; `F:66` with it). The LED on D13 blinks slowly.
   *The `F:` values in the table below leave out bit 128: while the sensor head is not installed,
   add 128 (e.g. `F:0` reads `F:128`).*
4. Type `FS:5000` → `# failsafe timeout ms: 5000`. Commands now run for 5 s instead of 0.5 s.
   *(Only needed because you are typing by hand. The value resets on reboot and the ESP blocks this command from phones.)*

| # | Send | Expected | ✓ |
|---|---|---|---|
| 1.1 | `D:S` | `F:0` (armed). `EV:LINK_OK` already appeared after the first valid command | |
| 1.2 | `T:40,0` | **left** wheels turn **forward**, smoothly ramping up. If they turn backward, set `LEFT_MOTOR_INVERTED = true` | |
| 1.3 | `T:0,40` | **right** wheels forward (else `RIGHT_MOTOR_INVERTED`) | |
| 1.4 | `T:15,15` | find the lowest % at which both sides turn reliably. If none turns below ~20 %, raise `MOTOR_MIN_PWM` | |
| 1.5 | `D:F;S:100` then `D:B` within 5 s | ramp down, **pause ~0.2 s at 0**, ramp up backwards (no clunk in the gears) | |
| 1.6 | `D:L;S:60` / `D:R;S:60` | sides counter-rotate (turn on the spot) | |
| 1.7 | `D:FL;S:80` | right side fast, left side ~35 % | |
| 1.8 | `D:F;S:50`, then wait 5 s | motors stop by themselves, `EV:FAILSAFE`, `F:66` | |
| 1.9 | `D:S`, `D:F;S:50`, then `E` | instant stop, `EV:ESTOP`, LED blinks fast. `D:F` is now ignored | |
| 1.10 | `R`, then `D:F;S:50` | does **not** move (`F:64` WAIT_NEUTRAL). After `D:S` → `D:F` it moves | |
| 1.11 | `FS:500`, `D:S`, `D:F;S:50` | runs only ~0.5 s (real failsafe value) | |

## Stage 2 — Sensor head upgrade and battery (Serial Monitor)

Do this stage once the HC-SR04 and servo are fitted. First set `SENSOR_HEAD_INSTALLED 1` in
`config.h` and upload again (bit 128 disappears from `F:`). With 0, `SV`/`SC` answer `ERR:NO_SENSOR`.

| # | Action | Expected | ✓ |
|---|---|---|---|
| 2.1 | Hand at 30 cm in front of the sensor | `O:~30` in status | |
| 2.2 | Nothing in front / pointing at the ceiling | `O:-1` or a large value | |
| 2.3 | `SV:90` | sensor looks exactly ahead. If not, adjust `SERVO_CENTER_DEG` | |
| 2.4 | `SV:170` / `SV:10` | looks **left** / **right**. If reversed, mount the horn the other way or swap the convention in the app | |
| 2.5 | `SC:1` | sweep 30–150°, `RD:<deg>,<cm>` lines, `F` has 32 | |
| 2.6 | while scanning: `FS:5000`, `D:S`, `D:F;S:50` | scan stops (`EV:SCAN_OFF`), sensor re-centres, speed capped at 30 % until it settles | |
| 2.7 | `D:F;S:80`, move a box from 60 cm towards the sensor | `F:8` (SLOWED) below 45 cm, motors at 0 and `EV:OBSTACLE` at ≤ 20 cm | |
| 2.8 | box at 15 cm: `D:L;S:60` and `D:B;S:50` | turning and reversing still work | |
| 2.9 | battery divider fitted | `V:` within ±0.1 V of a multimeter after calibration (`BATTERY_CAL`) | |

## Stage 3 — WiFi link

**AT mode (team build):** skip step 1 below, the ESP keeps its factory firmware. Upload `robot_uno`
with the jumper caps off, put them back (column 0 top + middle, column 1 middle + bottom), press RST,
join **Rover8 / cpps2026**, open http://192.168.4.1. Expected: page loads in ~3 s, the light turns
green and **stays** green (tested 1 Dec 2026: 550 replies in 60 s, no restarts). Note: in AT mode the
UART belongs to the ESP, so Stage 1 Serial-Monitor tests need `LINK_MODE_AT 0` (or the caps off and
commands typed at 115200 baud).

**Bridge mode only:**


1. Flash `firmware/esp_bridge/esp_bridge.ino` to the ESP (see *HARDWARE.md*).
   Board *Generic ESP8266 Module* (or *NodeMCU 1.0*), Flash size 4 MB (FS: none or 1 MB).
2. Shield DIP **1+2 ON, 3+4 OFF**, reset both boards.
3. The ESP's blue LED blinks (waiting for a client).

| # | Action | Expected | ✓ |
|---|---|---|---|
| 3.1 | Phone: join WiFi **Rover8** / `cpps2026` | connected. Android may say "no internet" → choose **"stay connected"** | |
| 3.2 | Browser: `http://192.168.4.1` | app loads, pill "Connected", role "Driver", status values update | |
| 3.3 | Status line "WiFi OK · robot silent" | means ESP OK but UNO not talking: check DIP 1+2, baud rates (57600 both) | |
| 3.4 | Latency in the status header | typically 15–60 ms | |
| 3.5 | Second phone opens the app | role "Viewer (STOP only)". Its STOP button stops the robot | |
| 3.6 | Optional raw TCP: `ncat 192.168.4.1 2323` (or a TCP terminal app) | `HELLO`, `ROLE`, `ST` lines; typing `D:S` works if it is the driver | |

## Stage 4 — Full system (robot on the floor)

| # | Test | Expected | ✓ |
|---|---|---|---|
| 4.1 | Drive F/B/L/R/curves with the D-pad at 30 %, 60 %, 100 % | smooth starts/stops, straight line within ~10 cm over 2 m (else trim) | |
| 4.2 | Joystick mode | proportional steering | |
| 4.3 | Drive towards a wall at 80 % | slows from 45 cm, stops ≤ 20 cm without hitting | |
| 4.4 | **Failsafe: switch off the phone's WiFi while driving** | stops within ~0.5 s, `FAILSAFE` shown after reconnect | |
| 4.5 | **Lock the phone / switch app while driving** | stops | |
| 4.6 | **Walk out of WiFi range** | stops | |
| 4.7 | **Pull the ESP's power / reset the ESP while driving** | UNO failsafe stops the robot | |
| 4.8 | STOP button while driving at 100 % | immediate stop. Must be released with two taps | |
| 4.9 | Release a held D-pad button after reconnect | robot does not jump on reconnect (WAIT_NEUTRAL) | |
| 4.10 | 10 min continuous driving | no resets (`BOOT:` in the log = brown-out → see power section) | |
| 4.11 | Look-around: Scan button while standing | radar shows surroundings | |

### Useful measurements

* Round-trip latency (app header) at 1 m / 10 m / 20 m distance.
* Failsafe reaction time: film test 4.4 at 60 fps and count frames from WiFi-off to wheels stopped.
* Stopping distance from 100 % to obstacle-stop.
* Battery voltage at idle vs. driving (voltage sag).

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| UNO upload fails (`avrdude: stk500_getsync`) | ESP connected to D0/D1 | DIP 1+2 **OFF** while uploading |
| Serial Monitor shows garbage | wrong baud | 57600 baud, "Newline" |
| `ERR:UNKNOWN` for everything | line ending missing | Serial Monitor: "Newline" |
| Motors only hum at low speed | PWM too low for geared motor | raise `MOTOR_MIN_PWM` (e.g. 110) |
| Motors very weak overall | 4×AA + L298N drop | see HARDWARE.md power section; fresh batteries; 2×18650 |
| One side runs backwards | motor wired reversed | `LEFT/RIGHT_MOTOR_INVERTED` in config.h |
| Robot drifts to one side | motor/gear differences | reduce the faster side's `*_TRIM` (e.g. 0.93) |
| Robot resets when motors start / servo moves (`BOOT:` appears) | brown-out | better battery, 470 µF cap, separate servo 5 V, common GND |
| Motors stop every 0.5 s in Serial Monitor tests | failsafe working as designed | `FS:5000` for manual tests |
| Robot never moves, `F:64` | WAIT_NEUTRAL | send / release to stop once |
| Robot won't move forward, others work | obstacle block or sensor not centred | check `O:` value and `A:90`; sensor seeing the chassis/floor? tilt it up slightly |
| Distance always `-1` | TRIG/ECHO swapped or no supply on VCC | check A1 = TRIG, A2 = ECHO |
| Distance jumps randomly | soft surfaces / steep angle / motor noise | normal for HC-SR04; median filter handles single spikes |
| Servo jitters | weak supply / Timer1 interference | `SERVO_DETACH_IDLE_MS` > 0 (default), separate servo supply |
| WiFi "Rover8" not visible | caps/DIP wrong, or (bridge mode) ESP not flashed | AT mode: refit both caps, press RST. Bridge mode: flash the bridge, DIP 3+4 OFF, reset |
| Phone connects but page doesn't load | phone uses mobile data | turn mobile data off, or "stay connected" on the no-internet prompt; type `http://` explicitly |
| Page loads, "Not connected" | WebSocket port 81 blocked (rare: VPN / private DNS / browser in data saver) | disable VPN / "Lite mode", try Chrome |
| "WiFi OK · robot silent" | ESP ↔ UNO link | DIP 1+2 ON, same baud in both config.h files, UNO running |
| Role "Viewer" on the only phone | old tab still connected as driver | close other tabs/devices; reload |
| Laggy control | 2.4 GHz congestion | change `AP_CHANNEL` (1/6/11), keep phone close |
| ESP boot garbage in the UNO's Serial Monitor | ESP boot ROM prints at 74880 baud | harmless: the UNO discards non-printable lines |
