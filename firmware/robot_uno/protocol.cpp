/**
 * protocol.cpp — see protocol.h.
 */
#include "protocol.h"
#include <stdlib.h>
#include <string.h>

// ----------------------------------------------------------------------------
// LineReader
// ----------------------------------------------------------------------------
char* LineReader::poll(Stream& in) {
  while (in.available() > 0) {
    const int c = in.read();
    if (c == '\n' || c == '\r') {
      const bool ok = (len_ > 0) && !discard_;
      buf_[len_] = '\0';
      len_ = 0;
      discard_ = false;
      if (ok) return buf_;
      continue;
    }
    if (discard_) continue;
    // Non-printable bytes (e.g. ESP8266 boot garbage at 74880 baud) or an
    // over-long line: throw the whole line away.
    if (c < 0x20 || c > 0x7E || len_ >= MAX_LINE_LEN) {
      discard_ = true;
      continue;
    }
    buf_[len_++] = (char)c;
  }
  return nullptr;
}

// ----------------------------------------------------------------------------
// Parser helpers
// ----------------------------------------------------------------------------
namespace {
bool parseLong(const char* s, long lo, long hi, long& out) {
  if (s == nullptr || *s == '\0') return false;
  char* end;
  const long v = strtol(s, &end, 10);
  if (*end != '\0' || v < lo || v > hi) return false;
  out = v;
  return true;
}

bool parsePair(char* s, long lo, long hi, int16_t& a, int16_t& b) {
  if (s == nullptr) return false;
  char* comma = strchr(s, ',');
  if (comma == nullptr) return false;
  *comma = '\0';
  long x, y;
  if (!parseLong(s, lo, hi, x) || !parseLong(comma + 1, lo, hi, y)) return false;
  a = (int16_t)x;
  b = (int16_t)y;
  return true;
}
} // namespace

// ----------------------------------------------------------------------------
// parseCommand
// ----------------------------------------------------------------------------
const char* parseCommand(char* line, Command& out) {
  out = Command();
  for (char* p = line; *p; ++p) *p = toupper(*p);

  bool haveType = false;
  char* save = nullptr;
  for (char* tok = strtok_r(line, ";", &save); tok; tok = strtok_r(nullptr, ";", &save)) {
    while (*tok == ' ') ++tok;
    char* val = strchr(tok, ':');
    if (val) *val++ = '\0';

    // S (speed) may accompany D or J, or stand alone.
    if (strcmp(tok, "S") == 0) {
      long v;
      if (!parseLong(val, 0, 100, v)) return "BAD_SPEED";
      out.speed = (int16_t)v;
      continue;
    }
    if (haveType) return "TWO_COMMANDS";
    haveType = true;

    if (strcmp(tok, "D") == 0) {
      if (val == nullptr || !parseDirection(val, out.dir)) return "BAD_DIR";
      out.type = CmdType::Drive;
    } else if (strcmp(tok, "J") == 0) {
      if (!parsePair(val, -100, 100, out.a, out.b)) return "BAD_JOY";
      out.type = CmdType::Joystick;
    } else if (strcmp(tok, "T") == 0) {
      if (!parsePair(val, -100, 100, out.a, out.b)) return "BAD_TANK";
      out.type = CmdType::Tank;
    } else if (strcmp(tok, "HB") == 0) {
      out.type = CmdType::Heartbeat;
    } else if (strcmp(tok, "E") == 0) {
      out.type = CmdType::EStop;
    } else if (strcmp(tok, "R") == 0) {
      out.type = CmdType::Reset;
    } else if (strcmp(tok, "SV") == 0) {
      long v;
      if (!parseLong(val, 0, 180, v)) return "BAD_ANGLE";
      out.a = (int16_t)v;
      out.type = CmdType::Servo;
    } else if (strcmp(tok, "SC") == 0) {
      long v;
      if (!parseLong(val, 0, 1, v)) return "BAD_SCAN";
      out.a = (int16_t)v;
      out.type = CmdType::Scan;
    } else if (strcmp(tok, "P") == 0) {
      long v;
      if (!parseLong(val, 0, 99999999L, v)) return "BAD_PING";
      out.ping = (uint32_t)v;
      out.type = CmdType::Ping;
    } else if (strcmp(tok, "FS") == 0) {
      long v;
      if (!parseLong(val, 100, 10000, v)) return "BAD_FS";
      out.a = (int16_t)v;
      out.type = CmdType::SetFailsafe;
    } else if (strcmp(tok, "?") == 0 || strcmp(tok, "HELP") == 0) {
      out.type = CmdType::Help;
    } else {
      return "UNKNOWN";
    }
  }

  if (!haveType) {
    if (out.speed < 0) return "EMPTY";
    out.type = CmdType::Speed;
  }
  return nullptr;
}

// ----------------------------------------------------------------------------
// Status message
// ----------------------------------------------------------------------------
static int roundToInt(float v) { return (int)(v >= 0.0f ? v + 0.5f : v - 0.5f); }

void writeStatus(Print& out, const Status& s) {
  out.print(F("ST;L:"));
  out.print(roundToInt(s.left));
  out.print(F(";R:"));
  out.print(roundToInt(s.right));
  out.print(F(";D:"));
  out.print(s.dir);
  out.print(F(";O:"));
  out.print(s.distCm);
  out.print(F(";V:"));
  out.print(s.battMv);
  out.print(F(";A:"));
  out.print(s.servoDeg);
  out.print(F(";F:"));
  out.print(s.flags);
  out.print('\n');
}
