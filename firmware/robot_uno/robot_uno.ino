/**
 * robot_uno.ino — main firmware of the 8-wheel skid-steer robot (Arduino UNO R3)
 *
 * ROVER-8: 3D-printed chassis, gears and wheels, WiFi phone control.
 *
 * Architecture (one module per concern, all constants in config.h):
 *   wifi_link  — serial line link to the ESP8266 WiFi bridge
 *   protocol   — parse app commands, format status messages
 *   drive      — skid-steer kinematics (direction / joystick -> L/R speeds)
 *   safety     — E-stop, link failsafe, re-arm, obstacle + battery limits
 *   motors     — L298N driver with acceleration ramp and reversal dwell
 *   sensor     — HC-SR04 on a servo: forward distance and look-around scan
 *   battery    — pack voltage measurement
 *
 * Main loop (never blocks for more than ~25 ms):
 *   1. read + execute commands        4. control tick (100 Hz): mix -> limit -> ramp
 *   2. link failsafe check            5. status message (5 Hz)
 *   3. sensor + battery update        6. status LED
 *
 * The UNO is the safety authority: whatever the phone or the ESP do, the
 * motors stop within LINK_TIMEOUT_MS when valid messages stop arriving.
 */
#include <avr/wdt.h>
#include "config.h"
#include "wifi_link.h"
#include "protocol.h"
#include "drive.h"
#include "safety.h"
#include "motors.h"
#include "sensor.h"
#include "battery.h"

// ----------------------------------------------------------------------------
// State
// ----------------------------------------------------------------------------
enum class Mode : uint8_t { Direction, Joystick, Tank };

/** The most recent motion command. Re-evaluated every control tick. */
struct ActiveCommand {
  Mode mode = Mode::Direction;
  DriveDir dir = DriveDir::Stop;
  int16_t a = 0, b = 0;            // joystick x/y or tank left/right
  uint8_t speed = DEFAULT_SPEED_PCT;
};

static DriveTrain drive;
static ActiveCommand active;
static uint32_t lastControlMs = 0;
static uint32_t lastStatusMs = 0;

// ----------------------------------------------------------------------------
// Output helpers
// ----------------------------------------------------------------------------
static void sendEvent(const __FlashStringHelper* name) {
  Print& out = Link::out();
  out.print(F("EV:"));
  out.print(name);
  out.print('\n');
}

static void onScanPoint(uint8_t angleDeg, int16_t cm) {
  Print& out = Link::out();
  out.print(F("RD:"));
  out.print(angleDeg);
  out.print(',');
  out.print(cm);
  out.print('\n');
}

static void printHelp() {
  Print& o = Link::out();
  o.print(F("# CPPS robot " FW_VERSION " - commands (end with newline):\n"
            "#  D:<S|F|B|L|R|FL|FR|BL|BR>;S:<0-100>  drive\n"
            "#  J:<x>,<y>;S:<0-100>  joystick -100..100\n"
            "#  T:<l>,<r>  raw motor % (test)   S:<0-100>  speed\n"
            "#  HB heartbeat  E e-stop  R release  P:<n> ping\n"
            "#  SV:<0-180> look  SC:1/0 scan  FS:<ms> failsafe timeout\n"));
  o.print(F("# failsafe timeout ms: "));
  o.print(Safety::linkTimeout());
  o.print('\n');
}

static const char* activeLabel() {
  switch (active.mode) {
    case Mode::Joystick: return "J";
    case Mode::Tank:     return "T";
    default:             return directionCode(active.dir);
  }
}

static void stopActive() {
  active.mode = Mode::Direction;
  active.dir = DriveDir::Stop;
  active.a = active.b = 0;
}

static WheelSpeeds requestedSpeeds() {
  switch (active.mode) {
    case Mode::Joystick: return mixJoystick(active.a, active.b, active.speed);
    case Mode::Tank:     return {(float)active.a, (float)active.b};
    default:             return mixDirection(active.dir, active.speed);
  }
}

// ----------------------------------------------------------------------------
// 1. Command execution
// ----------------------------------------------------------------------------
static void handleCommand(const Command& c, uint32_t now) {
  if (c.speed >= 0) active.speed = (uint8_t)c.speed;

  switch (c.type) {
    case CmdType::Drive:
      active.mode = Mode::Direction;
      active.dir = c.dir;
      break;
    case CmdType::Joystick:
      active.mode = Mode::Joystick;
      active.a = c.a;
      active.b = c.b;
      break;
    case CmdType::Tank:
      active.mode = Mode::Tank;
      active.a = c.a;
      active.b = c.b;
      break;
    case CmdType::Speed:
    case CmdType::Heartbeat:
      break; // only refresh the failsafe timer
    case CmdType::EStop:
      Safety::triggerEStop();
      drive.emergencyStop(now);
      stopActive();
      sendEvent(F("ESTOP"));
      break;
    case CmdType::Reset:
      Safety::releaseEStop();
      stopActive();
      sendEvent(F("ESTOP_RELEASED"));
      break;
    case CmdType::Servo:
      if (!Sensor::installed()) {
        Link::out().print(F("ERR:NO_SENSOR\n"));
        break;
      }
      if (Sensor::scanning()) sendEvent(F("SCAN_OFF"));
      Sensor::lookAt((uint8_t)c.a);
      break;
    case CmdType::Scan:
      if (!Sensor::installed()) {
        Link::out().print(F("ERR:NO_SENSOR\n"));
      } else if ((c.a != 0) != Sensor::scanning()) {
        Sensor::setScanning(c.a != 0);
        if (c.a) sendEvent(F("SCAN_ON"));
        else sendEvent(F("SCAN_OFF"));
      }
      break;
    case CmdType::Ping: {
      Print& out = Link::out();
      out.print(F("PO:"));
      out.print(c.ping);
      out.print('\n');
      break;
    }
    case CmdType::SetFailsafe:
      Safety::setLinkTimeout((uint16_t)c.a);
      Link::out().print(F("# failsafe timeout ms: "));
      Link::out().print(Safety::linkTimeout());
      Link::out().print('\n');
      break;
    case CmdType::Help:
      printHelp();
      break;
  }
}

static void readCommands(uint32_t now) {
  // Max 4 lines per loop so a flood of messages cannot starve the control loop.
  for (uint8_t i = 0; i < 4; i++) {
    char* line = Link::readLine();
    if (line == nullptr) return;
    Command cmd;
    const char* err = parseCommand(line, cmd);
    if (err != nullptr) {
      Print& out = Link::out();
      out.print(F("ERR:"));
      out.print(err);
      out.print('\n');
      continue; // invalid messages do NOT keep the failsafe alive
    }
    now = millis(); // readLine() may have blocked (AT mode: serving the page)
    Safety::messageReceived(now);
    handleCommand(cmd, now);
  }
}

// ----------------------------------------------------------------------------
// 2. Failsafe
// ----------------------------------------------------------------------------
static void checkLink(uint32_t now) {
  switch (Safety::checkLink(now)) {
    case Safety::Event::LinkLost:
      drive.emergencyStop(now);
      stopActive();
      sendEvent(F("FAILSAFE"));
      break;
    case Safety::Event::LinkRestored:
      sendEvent(F("LINK_OK"));
      break;
    default:
      break;
  }
}

// ----------------------------------------------------------------------------
// 4. Control tick: command -> kinematics -> safety limits -> ramp -> motors
// ----------------------------------------------------------------------------
static void controlTick(uint32_t now) {
  const WheelSpeeds req = requestedSpeeds();

  // Driving forward needs the sensor looking ahead: stop scanning / re-centre.
  const bool wantsForward = (req.left + req.right) > 0.0f;
  if (AUTO_CENTER_ON_FORWARD && wantsForward && !Safety::eStopped() && !Safety::linkLost()) {
    if (Sensor::scanning()) {
      Sensor::setScanning(false);
      sendEvent(F("SCAN_OFF"));
    } else if (Sensor::angle() != SERVO_CENTER_DEG) {
      Sensor::lookAt(SERVO_CENTER_DEG);
    }
  }

  int16_t fwdCm = -1;
  const bool fwdValid = Sensor::forward(fwdCm, now);
  Safety::Event ev;
  const WheelSpeeds out = Safety::limit(req, fwdValid, fwdCm, Battery::critical(), ev);
  if (ev == Safety::Event::ObstacleAhead) sendEvent(F("OBSTACLE"));
  if (ev == Safety::Event::ObstacleCleared) sendEvent(F("OBSTACLE_CLEAR"));

  drive.setTarget(out.left, out.right);
  drive.update(now);
}

// ----------------------------------------------------------------------------
// 5./6. Status message and LED
// ----------------------------------------------------------------------------
static uint8_t statusFlags() {
  uint8_t f = Safety::flags();
  if (Battery::low()) f |= Safety::FLAG_BATT_LOW;
  if (Sensor::scanning()) f |= Safety::FLAG_SCANNING;
  if (!Sensor::installed()) f |= Safety::FLAG_NO_SENSOR;
  return f;
}

static void sendStatus() {
  Status s;
  s.left = drive.left();
  s.right = drive.right();
  s.dir = activeLabel();
  s.distCm = Sensor::lastCm();
  s.battMv = Battery::millivolts();
  s.servoDeg = Sensor::angle();
  s.flags = statusFlags();
  writeStatus(Link::out(), s);
}

static void updateLed(uint32_t now) {
  bool on;
  if (Safety::eStopped()) on = (now / 100) % 2;      // fast blink: E-stop
  else if (Safety::linkLost()) on = (now / 500) % 2; // slow blink: no link
  else on = true;                                    // solid: connected
  digitalWrite(PIN_STATUS_LED, on ? HIGH : LOW);
}

/** Runs while the AT link waits for the ESP: failsafe, ramps, watchdog. */
static void linkIdle() {
  wdt_reset();
  const uint32_t now = millis();
  checkLink(now);
  if (now - lastControlMs >= CONTROL_PERIOD_MS) {
    lastControlMs = now;
    controlTick(now);
  }
  updateLed(now);
}

// ----------------------------------------------------------------------------
// Arduino entry points
// ----------------------------------------------------------------------------
void setup() {
  wdt_disable();
  drive.begin(); // motors off as early as possible
  pinMode(PIN_STATUS_LED, OUTPUT);
  Link::begin();
  Sensor::begin(onScanPoint);
  Battery::begin();

  Link::out().print(F("BOOT:CPPS-UNO," FW_VERSION "\n"));
  printHelp();
  Link::setIdleHook(linkIdle);

  if (USE_HW_WATCHDOG) wdt_enable(WDTO_1S);
  lastControlMs = lastStatusMs = millis();
}

void loop() {
  wdt_reset();
  uint32_t now = millis();

  readCommands(now);
  now = millis(); // readCommands() may block in AT mode (serving the web page)
  checkLink(now);
  Sensor::update(now);
  Battery::update(now);

  if (now - lastControlMs >= CONTROL_PERIOD_MS) {
    lastControlMs = now;
    controlTick(now);
  }
  if (now - lastStatusMs >= STATUS_PERIOD_MS) {
    lastStatusMs = now;
    sendStatus();
  }
  updateLed(now);
}
