# ROVER-8 tutorial video – narration script

**Voice:** Microsoft neural "Andrew" (en-US-AndrewNeural), about 150 words per minute.
**Captions:** the same text, shown at the bottom of the frame.
**Code PiP:** a small code window in the top-right corner while the line is spoken. It shows the real firmware from `firmware/robot_uno/` and highlights the quoted lines.

Spoken text is written the way it should be *said* (for example "E-N-A", "five volts"). The captions use the normal spelling (ENA, 5 V).

| Chapter | Target length |
|---|---|
| 0 Intro | 0:20 |
| 1 Design | 1:00 |
| 2 3D printing | 1:00 |
| 3 Assembly | 1:45 |
| 4 Wiring | 4:30 |
| 5 Software | 1:00 |
| 6 Outro | 0:15 |
| **Total** | **≈ 9:50** |

---

## 0 Intro
**On screen:** the finished robot turns slowly on the table, then the title "ROVER-8 – build it yourself".

> This is ROVER-8, an eight-wheel robot you can drive from your phone. We designed it in SolidWorks, 3D printed every structural part, and wired it from parts you can buy anywhere. In this video we'll go through every step, so you can build one yourself.

## 1 Design
**On screen:** the model rotates, then the three modules separate: tub, gear covers, electronics plate (`animate_design.py`). Each move starts on the sentence that names it.

### 1.1 Three modules
> The robot is built from three modules that each come off on their own. At the bottom is the tub, which holds the two motors and the battery drawer. On the sides are the gear covers with the gear trains for the eight wheels. On top sits the electronics plate, which carries the Arduino, the motor driver, the servo and the ultrasonic sensor.

### 1.2 Joints
> Almost nothing is screwed together. The plate sits on four pins with small snap caps. The gear covers are held by wedge keys pushed in from inside the tub. The only screws are the two that hold each motor.

### 1.3 Own CAD
> Every part, including models of the electronics, was drawn by us in SolidWorks, so every hole and every fit could be checked before printing.

## 2 3D printing
**On screen:** a self-made printer model (no brand look) prints the parts layer by layer (`animate_printing.py`): tub, then gears, then a left and a right wheel. Each print starts on the sentence that names it.

### 2.1 PLA parts
> All parts were printed on a Prusa MK4 with a 0.4 millimetre nozzle. The rigid parts are PLA with twenty-five percent gyroid infill. The tub is the biggest job, at about eight and a half hours, with supports for the holes in the side walls.

### 2.2 Gears and wheels
> The gears are printed with finer 0.12 millimetre layers, so the teeth mesh smoothly. The wheels are flexible TPU for grip. The left and right wheels are mirror images, so the tread arrows point forward on both sides.

## 3 Assembly
**On screen:** the parts fly into place in the build order from `cad/README.md` (`animate_assembly.py`). Each step starts on the sentence that names it.

### 3.1 Drivetrain
> First the two motors go into the tub, each with two M3 screws and nuts. Next come the gears. Then the gear covers: their posts go through the wall, and a wedge key pushed down from inside locks each one tight. Then the eight wheels snap on.

### 3.2 Tub
> The four AA batteries go into the drawer. The drawer slides in from the back and is locked with one cap. The rocker switch clips into the rear wall. The breadboard and the nine-volt block sit on the tub floor, in front of the battery.

### 3.3 Electronics plate
> Now the electronics plate goes on top, held by four pins and caps. The Arduino UNO sits on pegs with caps, and the WiFi shield plugs onto it. The L298N motor driver goes on the rear pegs. At the front, the servo drops into its cut-out, and its horn carries the sensor bracket. The ultrasonic sensor clips onto the bracket with small pin caps. The bracket is what lets the robot look left and right.

## 4 Wiring
**On screen:** the existing wiring animation (`animate_wiring.py`), slowed so each wire lasts as long as its sentence.

### 4.0 Before the first wire
**On screen:** the three L298N jumper caps lift off.
**Code PiP:** `config.h` lines 71–76.

> Before any wires go in, pull the three jumpers off the L298N. The E-N-A and E-N-B jumpers would tie both speed inputs to five volts, so the motors could only ever run at full speed. We want the Arduino to control the speed. The third jumper, five-volt enable, switches on the driver's own regulator. That needs more than six volts, so with a six-volt pack the driver gets its five volts from the Arduino instead.

### 4.1 Wires 1–6: the ribbon cable
**Code PiP:** `config.h` lines 71–76, then 83–88.

> Six wires run from the Arduino to the driver's logic header, in order: D11 to E-N-A, D10 to IN1, D9 to IN2, D8 to IN3, D7 to IN4, and D6 to E-N-B.
>
> The IN pins set each side's direction. E-N-A and E-N-B set the speed with a PWM signal, so they need pins that can do PWM. We use D11 and D6, because the servo library takes over the timer behind pins nine and ten. Pins nine and ten only carry direction signals, so they don't need PWM.

**Code PiP:** `motors.cpp` lines 44–47.

> In the code, one IN pin high and the other low means forward. Swapping them means reverse, and the PWM value on E-N sets the speed.

### 4.2 Wires 7–10: motors
**Code PiP:** `config.h` lines 100–101.

> The right motor's red and black leads go into OUT1 and OUT2, and the left motor's into OUT3 and OUT4. The stripped ends go straight into the screw terminals, so tighten them firmly. If one side spins the wrong way, you don't have to rewire it: just flip that side's INVERTED setting in the config file.

### 4.3 Wires 11–13: two batteries
**Code PiP:** `config.h` lines 121–124.

> The robot uses two batteries. The four AA cells only feed the motors: their red lead goes straight to the twelve-volt terminal of the driver. The nine-volt block runs the Arduino, the WiFi and the sensor. Its red lead goes through the rocker switch to the Arduino's V-in pin.
>
> Keeping them apart matters. When the motors start, they pull a lot of current and the battery voltage dips. With one shared battery, that dip would reset the Arduino and drop the WiFi. The motor pack doesn't need its own switch: without the Arduino's five volts, the driver's logic is off and the motors stay still.

### 4.4 Wires 14–16: the five-volt rail
> The breadboard spreads power. The Arduino's five-volt pin feeds the plus rail on the right side. From there, one wire powers the driver's logic through its five-volt terminal, and another powers the servo.

### 4.5 Wires 17–20: one common ground
> Now the grounds. The minus leads of both batteries, the Arduino ground next to V-in, and the driver's ground all go to the minus rail on the left side of the breadboard. The two ground wires from the plate come down through the cut-out next to the left motor.
>
> This common ground is essential. A signal is only a voltage compared to ground, so the Arduino, the driver and both batteries must share the same zero volts. Without it, the driver can't read the Arduino's signals.

### 4.6 Wires 21–22: servo
**Code PiP:** `config.h` line 77, then `sensor.cpp` lines 42–50.

> The servo's orange signal wire goes to D5, and its brown ground wire to the ground pin on the digital side of the Arduino. Both run under the plate and come up through the cut-out next to the USB port. D5 is a free pin that the motor code doesn't use. The code sends the servo an angle, and detaches it when it's idle, so the servo doesn't jitter or waste current.

### 4.7 Wires 23–26: ultrasonic sensor
**Code PiP:** `config.h` lines 78–79, then `sensor.cpp` lines 30–39.

> Last is the ultrasonic sensor. Its pins point down, so the wires are pushed on from below and run under the sensor bracket. VCC goes to the three-point-three-volt pin, TRIG to A1, ECHO to A2, and GND to the second ground pin on the power side. The analog pins work as normal digital pins here, and they were still free.
>
> To measure, the Arduino sends a ten-microsecond pulse on TRIG. The sensor answers with a pulse on ECHO that lasts as long as the sound takes to come back. Every fifty-eight microseconds of that pulse is one centimetre.

### 4.8 Wrap-up
**On screen:** a slow orbit around the fully wired robot.

> That's all twenty-six wires. Before switching on, check every one against the diagram: polarity first, then the ground rail.

## 5 Software
**On screen:** a self-made laptop with a USB cable to the UNO, the shield's two jumper caps (columns 0 and 1, as in `docs/img/upload_prep_annotated.jpg`) coming off and going back on, then the real Rover-8 app (`app/index.html`, captured by `scripts/app_shots.py`) on a phone, the radar scan, and the robot driving up to an obstacle (`animate_software.py`).
**Code PiP for the last sentence:** `config.h` lines 166–168.

The shield has a jumper block (rows ESP_TX / DIGITAL / ESP_RX, columns 7…0 under header pins D7…D0), not DIP switches (`docs/HARDWARE.md`), so the narration talks about jumper caps.

### 5.1 Upload
> The firmware is uploaded from a laptop over USB, with the Arduino IDE. The WiFi shield shares the Arduino's serial port: the jumper caps on columns zero and one connect the WiFi chip to pins D0 and D1, the same lines the upload uses. So before uploading, pull those two caps off. Upload the sketch, then put both caps back on.

### 5.2 Drive
> When the robot is switched on, it creates its own WiFi network called Rover8, with the password C P P S 2026. Connect your phone and open the robot's web page: that's the Rover-8 app. Hold the arrow to drive. The status panel shows the distance the sensor measures straight ahead. Tap Scan, and the servo sweeps the sensor from side to side. Every echo becomes a dot on the radar, so you can see where the obstacles are. If something gets closer than twenty centimetres in front of the robot, it stops by itself, and the app shows OBSTACLE.

## 6 Outro
**On screen:** the robot drives toward the camera. Fade to the ROVER-8 title card.

> And that's ROVER-8: designed, printed, assembled, wired and programmed, step by step. Now it's your turn to build one. Thanks for watching.

