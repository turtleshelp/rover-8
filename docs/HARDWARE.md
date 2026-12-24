# Hardware and wiring

This is the wiring of the built robot, the same as in the [video](https://youtu.be/iSHuT3RrFcs) (wiring chapter from 2:30).

## Before the first wire

Pull **all three jumper caps** off the L298N:

- **ENA and ENB:** with the caps on, the motors can only run at full speed. The Arduino should control the speed.
- **5V-EN:** switches on the driver's own 5 V regulator, which does not work properly from a 6 V pack. The driver gets its 5 V from the Arduino instead. **Never connect the UNO's 5 V to the L298N 5V terminal while this cap is on.**

## All 26 wires

| # | From | To | Purpose |
|---|---|---|---|
| 1 | UNO D11 | L298N ENA | right motor speed (PWM) |
| 2 | UNO D10 | L298N IN1 | right motor direction |
| 3 | UNO D9 | L298N IN2 | right motor direction |
| 4 | UNO D8 | L298N IN3 | left motor direction |
| 5 | UNO D7 | L298N IN4 | left motor direction |
| 6 | UNO D6 | L298N ENB | left motor speed (PWM) |
| 7 | Right motor red | L298N OUT1 | |
| 8 | Right motor black | L298N OUT2 | |
| 9 | Left motor red | L298N OUT3 | |
| 10 | Left motor black | L298N OUT4 | |
| 11 | 4 × AA **+** | L298N 12V | motor supply, not switched |
| 12 | 9 V block **+** | rocker switch | |
| 13 | rocker switch | UNO VIN | Arduino supply |
| 14 | UNO 5V | breadboard **+** rail | |
| 15 | L298N 5V | breadboard **+** rail | driver logic |
| 16 | Servo red | breadboard **+** rail | |
| 17 | 4 × AA **−** | breadboard **−** rail | common ground |
| 18 | 9 V block **−** | breadboard **−** rail | common ground |
| 19 | UNO GND (next to VIN) | breadboard **−** rail | common ground |
| 20 | L298N GND | breadboard **−** rail | common ground |
| 21 | Servo orange | UNO D5 | servo signal |
| 22 | Servo brown | UNO GND (digital side) | |
| 23 | HC-SR04 VCC | UNO 3.3V | see the note below |
| 24 | HC-SR04 TRIG | UNO A1 | |
| 25 | HC-SR04 ECHO | UNO A2 | |
| 26 | HC-SR04 GND | UNO GND (power side) | |

"Left" and "right" are the robot's own sides, with the sensor at the front.

**HC-SR04 supply:** the module is normally rated for 5 V. Ours works reliably on 3.3 V. If yours reads `-1` all the time, move VCC to the + rail.

## Pictures

| | |
|---|---|
| ![Ribbon](img/wiring_1_ribbon.jpg) | ![Motor outputs](img/wiring_2_motor_outputs.jpg) |
| ![Breadboard](img/wiring_3_breadboard.jpg) | ![UNO power and analog side](img/wiring_4_uno_power_analog.jpg) |
| ![Servo and sensor](img/wiring_5_servo_sensor.jpg) | ![Overview](img/wiring_overview.jpg) |

## Why it is wired this way

- **Two batteries:** starting motors pull a lot of current and the voltage dips. With one shared battery, that dip restarted the Arduino and dropped the WiFi.
- **Only one switch:** without the Arduino's 5 V, the driver's logic is off and the motors stay still. Take the AA cells out for storage, because the pack stays connected.
- **Common ground:** a signal is only a voltage compared to ground. Without the shared − rail, the driver cannot read the Arduino.
- **D11 and D6 for speed:** the Servo library takes over the timer behind D9 and D10, so those two pins lose PWM. They only carry direction signals here. `config.h` checks this when it compiles.

## Free pins

D2, D3, D4, D12, D13 (status LED), A0, A3 to A5. A0 is reserved for an optional battery divider.

## WiFi shield jumper block

![Shield jumper caps](img/shield_jumpers.jpg)

The shield has a block with three rows, **ESP_TX / DIGITAL / ESP_RX**, and columns **7 to 0**. The ESP shares pins D0 and D1 with the USB upload.

| Situation | Column 0 cap | Column 1 cap |
|---|---|---|
| **Driving** | top + middle (ESP TX → D0) | middle + bottom (D1 → ESP RX) |
| **Uploading** | **off** | **off** |

RST resets the UNO, NRST resets the ESP. Some shields have DIP switches instead: usually 1 + 2 ON for driving and OFF for uploading. Check the print on your board.

**The ESP needs no flashing.** It keeps its factory AT firmware. The optional bridge firmware in `firmware/esp_bridge` needs a 3.3 V USB-to-serial adapter; flashing through the UNO did not work on our shield.

## Other batteries

Set the range in `firmware/robot_uno/config.h` to match the **motor** pack:

| Motor pack | `MOTOR_MIN_PWM` | `MOTOR_MAX_PWM` |
|---|---|---|
| 4 × AA (6 V), as built | 130 | 255 |
| 6 × AA (9 V) | 100 | 210 |
| 2 × 18650 (8.4 V) | 90 | 230 |

A 9 V block cannot power the motors: it cannot deliver enough current.

## Optional battery measurement

Not fitted on our robot. Connect 68 kΩ (to motor battery +) and 10 kΩ (to GND) with the midpoint on A0, and set `BATTERY_SENSE_ENABLED 1`. Then set `BATTERY_CAL` = multimeter reading ÷ displayed voltage. Leave it at 0 without the divider, because a floating A0 can fake a low battery.
