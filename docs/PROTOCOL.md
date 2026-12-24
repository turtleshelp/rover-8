# Command protocol (app ⇄ robot)

## Design choices

* **Plain-text lines**, ASCII, terminated by `\n` (`\r` ignored), ≤ 48 characters, case-insensitive.
  The format is human-readable, so you can type commands in the Arduino Serial Monitor or a TCP
  terminal. Parsing it takes a few hundred bytes of the UNO's 2 KB RAM, where a JSON library would use far more.
* Fields are `KEY:VALUE`, separated by `;`. Example: `D:F;S:70`.
* **The same protocol runs on every hop.** The ESP8266 forwards lines unchanged in both directions, so
  phone, TCP tool and USB Serial Monitor are interchangeable.

> **Two link modes.** This page describes the full protocol as the optional ESP bridge firmware serves it. In the
> default **AT mode** the UNO serves the app itself: the app sends the same lines as HTTP polls
> (`GET /c?<lines>`, about 9 per second), each answer carries the newest `ST` line and events, and the failsafe is
> **1 s** instead of 500 ms. WebSocket, port 2323 and `/cmd` exist only in bridge mode.

## Transport: TCP (WebSocket), not UDP

| | TCP / WebSocket ✅ | UDP |
|---|---|---|
| Delivery | guaranteed, in order | packets may be lost or reordered |
| A lost **STOP** / **E** | impossible (retransmitted) | possible → robot keeps driving until failsafe |
| Browser support | WebSocket built into every phone browser | **not available in browsers** |
| Latency | ~10–40 ms round trip in AP mode (Nagle disabled) | slightly lower |
| Detects dead link | slowly (needs heartbeat) | never (needs heartbeat) |

TCP's weak point, a half-open connection that looks alive, is covered by the **application
heartbeat plus the 500 ms failsafe on the UNO**. The WebSocket also runs over TCP (an HTTP upgrade,
then framed TCP), so the system meets the "TCP/UDP" requirement. A **raw TCP server on port 2323** is
also available and speaks exactly the same lines (handy for tests with apps like
*Serial WiFi Terminal* or `ncat 192.168.4.1 2323`).

| Endpoint | Port | Used by |
|---|---|---|
| HTTP | 80 | serves the web app |
| WebSocket | 81 | web app |
| raw TCP | 2323 | test tools, other apps (one client) |
| HTTP API | 80 (`/cmd`, `/status`) | MIT App Inventor "Rover-8" app (Web component) |

## HTTP API for MIT App Inventor

App Inventor's **Web** component can only make HTTP requests (no WebSocket, no raw TCP without an
extension), so the ESP also accepts commands over plain HTTP on port 80:

| Request | Effect |
|---|---|
| `GET http://192.168.4.1/cmd?c=D%3AF%3BS%3A70` | forwards `D:F;S:70` (encode with `Web.UriEncode`) |
| `GET http://192.168.4.1/status` | reads only |

Response (`text/plain`), one item per line: `ROLE:DRIVER|VIEWER|FREE`, then the newest `ST;...`
line, then any `ERR:...` for this request. The same driver rules apply (the phone is identified by
its IP). **Send the current command every 100–200 ms** with a Clock (TimerInterval 150) – that is the
heartbeat. If the app stops, the UNO stops the motors after 500 ms and the ESP frees the driver
seat after 1.5 s. Buttons: TouchDown → set the direction, TouchUp → `D:S`.

The App Inventor app can alternatively show the web app in a **WebViewer** (URL
`http://192.168.4.1`), which needs no blocks at all.

## App → robot

| Message | Meaning | Example |
|---|---|---|
| `D:<dir>[;S:<0-100>]` | D-pad drive. dir = `S` stop, `F` fwd, `B` back, `L`/`R` turn on the spot, `FL`/`FR` gentle curve fwd, `BL`/`BR` gentle curve back | `D:FL;S:60` |
| `J:<x>,<y>[;S:<0-100>]` | Joystick, x = right +, y = forward +, −100…100. S = max speed | `J:30,80;S:70` |
| `T:<l>,<r>` | Raw motor speeds −100…100 (bench test, no mixing) | `T:50,-50` |
| `S:<0-100>` | Change speed only | `S:40` |
| `HB` | Heartbeat (keeps failsafe alive, changes nothing) | `HB` |
| `E` | **Emergency stop** (latched, immediate) | `E` |
| `R` | Release E-stop (robot then waits for a stop command) | `R` |
| `SV:<0-180>` | Point sensor (90 = ahead, 180 = left) | `SV:150` |
| `SC:<1/0>` | Start / stop look-around sweep | `SC:1` |
| `P:<n>` | Ping, robot answers `PO:<n>` (round-trip time) | `P:17` |
| `FS:<100-10000>` | Failsafe timeout, ms (**Serial Monitor only**, ESP blocks it) | `FS:3000` |
| `?` | Help text | `?` |

The app sends its current drive command **every 100 ms** (10 Hz), even when nothing is pressed
(`D:S;S:50`). This doubles as the heartbeat. `HB` exists for clients without a continuous command.

## Robot → app

| Message | Meaning |
|---|---|
| `ST;L:<l>;R:<r>;D:<cmd>;O:<cm>;V:<mV>;A:<deg>;F:<flags>` | Status, 5 Hz. L/R = actual (ramped) motor %, D = active command (`S F B L R FL FR BL BR J T`), O = distance cm (−1 = no echo / > 4 m), V = battery mV (0 = not measured), A = sensor angle, F = flags |
| `EV:<name>` | Event: `ESTOP`, `ESTOP_RELEASED`, `FAILSAFE`, `LINK_OK`, `OBSTACLE`, `OBSTACLE_CLEAR`, `SCAN_ON`, `SCAN_OFF` |
| `RD:<deg>,<cm>` | One point of a scan sweep |
| `PO:<n>` | Ping reply |
| `ERR:<code>` | Rejected line: `UNKNOWN`, `BAD_DIR`, `BAD_SPEED`, `BAD_JOY`, `BAD_TANK`, `BAD_ANGLE`, `BAD_SCAN`, `BAD_PING`, `BAD_FS`, `TWO_COMMANDS`, `EMPTY`, `NO_SENSOR` (SV/SC while the sensor head is not installed); from ESP: `FORBIDDEN`, `TOO_LONG`, `BINARY`, `BUSY` |
| `BOOT:CPPS-UNO,<ver>` | UNO has (re)started |
| `#...` | Human-readable text (help) |

From the ESP8266 (to one client only):

| Message | Meaning |
|---|---|
| `HELLO:CPPS-ESP,<ver>;IP:<ip>` | sent on connect |
| `ROLE:DRIVER` / `ROLE:VIEWER` | Only the driver can steer. Viewers see everything and may send `E`. When the driver leaves, the next client to send a **neutral** line (`D:S`, `J:0,0`, `HB`) becomes driver, so a viewer holding a button cannot start the robot by accident |

### Status flags (`F`)

| Bit | Value | Name | Meaning |
|---|---|---|---|
| 0 | 1 | ESTOP | emergency stop latched |
| 1 | 2 | LINK_LOST | failsafe: no valid message for 500 ms |
| 2 | 4 | OBSTACLE | obstacle ≤ 20 cm ahead (forward blocked) |
| 3 | 8 | SLOWED | forward speed reduced (slow zone or sensor not looking ahead) |
| 4 | 16 | BATT_LOW | battery below warning level |
| 5 | 32 | SCANNING | sensor sweep active |
| 6 | 64 | WAIT_NEUTRAL | robot waits for a stop command before it moves again |
| 7 | 128 | NO_SENSOR | sensor head not installed (`SENSOR_HEAD_INSTALLED 0`): no obstacle stop, `O:-1` |

## Example session

```
→ (phone connects)
← HELLO:CPPS-ESP,1.0.0;IP:192.168.4.1
← ROLE:DRIVER
→ D:S;S:50                       (every 100 ms)
← EV:LINK_OK
← ST;L:0;R:0;D:S;O:134;V:5870;A:90;F:0
→ D:F;S:70                       (finger on ▲)
← ST;L:42;R:42;D:F;O:120;V:5610;A:90;F:0      (ramping up)
← ST;L:21;R:21;D:F;O:38;V:5650;A:90;F:8       (slow zone)
← EV:OBSTACLE
← ST;L:0;R:0;D:F;O:19;V:5800;A:90;F:4         (blocked, can still turn/reverse)
→ D:L;S:70                       (spin left away from the wall)
→ E                              (STOP pressed)
← EV:ESTOP
← ST;L:0;R:0;D:S;O:19;V:5850;A:90;F:5         (ESTOP + OBSTACLE)
→ R                              (release: two taps in the app)
← EV:ESTOP_RELEASED
← ST;L:0;R:0;D:S;O:19;V:5850;A:90;F:68        (OBSTACLE + WAIT_NEUTRAL until a stop arrives)
```

## Safety timing chain

```
app sends every 100 ms ──► ESP forwards ──► UNO: no valid line for 500 ms → motors off (FAILSAFE)
WebSocket ping 1 s, 2 missed pongs → ESP drops client → sends D:S at once
driver disconnects → ESP sends D:S immediately
page hidden / phone locked → app sends D:S, then stops sending → failsafe
UNO hangs → AVR watchdog resets it after 1 s → motors off at boot, waits for stop command
```
