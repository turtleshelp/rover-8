/**
 * protocol.h — text line protocol between app and robot (docs/PROTOCOL.md).
 *
 * One message per line, ASCII, terminated by '\n' ('\r' is ignored), max 48
 * chars. Fields are "KEY:VALUE" separated by ';'. Case-insensitive.
 *
 *   App -> robot                     Robot -> app
 *   D:F;S:70   drive (D-pad)         ST;L:..;R:..;D:..;O:..;V:..;A:..;F:..  status 5 Hz
 *   J:x,y;S:80 joystick              EV:<name>      event (ESTOP, FAILSAFE, ...)
 *   T:l,r      raw tank (test)       RD:<deg>,<cm>  scan point
 *   S:60       speed only            PO:<n>         ping reply
 *   HB         heartbeat             ERR:<code>     rejected message
 *   E / R      E-stop / release      BOOT:<id>,<ver> after reset
 *   SV:<deg>   look at angle         #...           human-readable debug text
 *   SC:1|0     scan on/off
 *   P:<n>      ping
 *   FS:<ms>    failsafe timeout (Serial Monitor tests only; ESP blocks it)
 *   ?          help
 */
#pragma once
#include <Arduino.h>
#include "drive.h"

constexpr uint8_t MAX_LINE_LEN = 48;

enum class CmdType : uint8_t {
  Drive,       // D:<dir>[;S:<speed>]
  Joystick,    // J:<x>,<y>[;S:<speed>]
  Tank,        // T:<left>,<right>
  Speed,       // S:<speed> on its own
  Heartbeat,   // HB
  EStop,       // E
  Reset,       // R
  Servo,       // SV:<deg>
  Scan,        // SC:<0|1>
  Ping,        // P:<n>
  SetFailsafe, // FS:<ms>
  Help,        // ?
};

struct Command {
  CmdType type = CmdType::Heartbeat;
  DriveDir dir = DriveDir::Stop;
  int16_t a = 0, b = 0;  // J: x,y | T: left,right | SV: deg | SC: on | FS: ms
  int16_t speed = -1;    // 0..100, -1 = not given
  uint32_t ping = 0;
};

/** Assembles bytes from a Stream into lines; drops over-long or binary lines. */
class LineReader {
public:
  /** Returns a complete line (valid until the next poll) or nullptr. */
  char* poll(Stream& in);

private:
  char buf_[MAX_LINE_LEN + 1];
  uint8_t len_ = 0;
  bool discard_ = false;
};

/** Parse (and modify) one line. Returns nullptr on success, else an error code. */
const char* parseCommand(char* line, Command& out);

struct Status {
  float left, right;   // actual motor speeds, signed %
  const char* dir;     // active command: S F B L R FL FR BL BR, J, T
  int16_t distCm;      // last ultrasonic reading, -1 = none
  uint16_t battMv;     // 0 = not measured
  uint8_t servoDeg;
  uint8_t flags;       // Safety::Flag bits
};

void writeStatus(Print& out, const Status& s);
