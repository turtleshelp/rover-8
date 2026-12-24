# ROVER-8

An eight-wheel Arduino robot you can build yourself: 3D-printed chassis, gears and wheels, driven from your phone over WiFi, with an ultrasonic radar that stops it in front of obstacles.

[![Watch the build video](docs/img/video_thumbnail.jpg)](https://youtu.be/iSHuT3RrFcs)

**▶ [Watch the full build video on YouTube](https://youtu.be/iSHuT3RrFcs)** (7½ minutes: design, printing, assembly, all 26 wires, software)

| The built robot | Inside the tub |
|---|---|
| ![Assembled ROVER-8](docs/img/robot_assembled.jpg) | ![Tub with motors and wheels](docs/img/tub_motors_wheels.jpg) |

## Features

- **Eight driven wheels from two motors.** Each motor drives the four wheels on its side through a printed gear train (module 1.5, ratio 1.5).
- **Phone control with nothing to install.** The robot opens its own WiFi network and serves the app as a web page: D-pad, joystick, speed, STOP, live status and radar.
- **Obstacle stop.** The HC-SR04 slows the robot from 45 cm and blocks forward driving at 20 cm. On a servo, it also sweeps for the radar view.
- **Fails safe.** The motors stop when commands stop arriving, the emergency stop latches, and a watchdog restarts a hung Arduino.
- **Modular, almost screw-free chassis.** Tub, gear covers and electronics plate come off separately. Pins, push-on caps and wedge keys hold them; only the motors use screws.

## Repository

| Folder | Contents |
|---|---|
| [`cad/`](cad/README.md) | SolidWorks assembly and parts with full feature history, build scripts, renders |
| [`printing/`](printing/PRINT_NOTES.md) | STL files and ready-to-slice PrusaSlicer 3MF projects, with times and material |
| [`firmware/`](firmware/README.md) | Arduino UNO firmware, plus an optional ESP8266 bridge firmware |
| `app/` | The phone app, one HTML file. Open it in a browser to try it in demo mode |
| `tools/` | Packs the app into the firmware |
| [`docs/`](docs/HARDWARE.md) | Wiring and pin map, command protocol, test plan, engineering calculations |
| [`video/`](video/README.md) | Narration, subtitles and the Blender scripts behind the video |

## Parts

| Qty | Part |
|---|---|
| 1 | Arduino UNO R3 |
| 1 | ESP8266 WiFi shield for the UNO (ESP-12, factory AT firmware) |
| 1 | L298N motor driver |
| 2 | TT gear motor 1:48, each with an M3 × 30 screw and nut |
| 1 | SG90 servo with horn and an M2 × 8 screw |
| 1 | HC-SR04 ultrasonic sensor |
| 1 | 4 × AA holder with batteries (motors) |
| 1 | 9 V block with clip (Arduino) |
| 1 | KCD11 rocker switch |
| 1 | Small breadboard with + and − rails, jumper wires |
| about 500 g | PLA for the chassis, covers, gears and small parts |
| about 240 g | TPU for the eight wheels |

## Build it

1. **Print** the parts: [printing/PRINT_NOTES.md](printing/PRINT_NOTES.md). The projects are set up for an Original Prusa MK4 with a 0.4 mm nozzle. For other printers, start from the STL files.
2. **Assemble** the modules: [cad/README.md](cad/README.md#assembly-order-each-module-separately).
3. **Wire** it: [docs/HARDWARE.md](docs/HARDWARE.md).
4. **Upload** `firmware/robot_uno` with the Arduino IDE (board *Arduino Uno*, library *Servo*). Take the two shield jumper caps **off** first and put them back afterwards.
5. **Drive:** join the WiFi `Rover8` (password `cpps2026`), then open <http://192.168.4.1>. Test the first time with the wheels off the ground, following [docs/TEST_PLAN.md](docs/TEST_PLAN.md).

The WiFi password is only this project's default and is public. Change `AP_PASSWORD` in `firmware/robot_uno/config.h` before you use the robot around other people.

![The app in demo mode](docs/img/app_screenshot_landscape.png)

## Good to know

- **Weak batteries show first.** The L298N loses about 2 V, so the motors only see 3 to 3.5 V from four AA cells. Use fresh ones.
- **Spinning on the spot is the hardest move** for an eight-wheel skid-steer robot. On grippy floors, turn in curves instead. The numbers are in the [drivetrain calculations](docs/calculations/Drivetrain_Calculations.md).
- **The CAD needs SOLIDWORKS 2026** or newer. The STL files work everywhere.

Built as a team project.
