/**
 * wifi_link.cpp — see wifi_link.h.
 *
 * Three modes (config.h):
 *   LINK_MODE_AT = 1        ESP with factory AT firmware. The UNO runs the WiFi
 *                           access point and a tiny HTTP server through AT
 *                           commands:  GET /          -> web app (gzip)
 *                                      GET /c?<lines> -> commands in, status out
 *   LINK_USE_SOFTSERIAL = 1 ESP bridge on D2/D3 (fallback)
 *   otherwise               ESP bridge (firmware/esp_bridge) on D0/D1
 */
#include "wifi_link.h"
#include "config.h"
#include "protocol.h"

#if LINK_MODE_AT
#include "webapp_uno.h"
#elif LINK_USE_SOFTSERIAL
#include <SoftwareSerial.h>
#endif

namespace {
void (*idleHook)() = nullptr;
inline void idle() { if (idleHook) idleHook(); }
} // namespace

void Link::setIdleHook(void (*hook)()) { idleHook = hook; }

#if LINK_MODE_AT
// =============================================================================
// AT mode
// =============================================================================
namespace {

// ---- robot -> app: collected until the next HTTP poll ----------------------
char statusLine[72] = "";     // latest "ST;..." line (only the newest matters)
char events[112];             // other lines (EV:, PO:, ERR:, BOOT:) since last poll
uint8_t evLen = 0;
char cur[72];                 // line being assembled
uint8_t curLen = 0;
bool curTooLong = false;

void finishLine() {
  cur[curLen] = '\0';
  if (!curTooLong && curLen > 0 && cur[0] != '#') {   // '#' = help text: skip
    if (strncmp(cur, "ST;", 3) == 0) {
      memcpy(statusLine, cur, curLen + 1);
    } else {
      if ((size_t)evLen + curLen + 1 >= sizeof(events)) evLen = 0; // full: drop old events
      memcpy(events + evLen, cur, curLen);
      evLen += curLen;
      events[evLen++] = '\n';
    }
  }
  curLen = 0;
  curTooLong = false;
}

class Outbox : public Print {
public:
  size_t write(uint8_t c) override {
    if (c == '\n') { finishLine(); return 1; }
    if (c == '\r') return 1;
    if (curLen < sizeof(cur) - 1) cur[curLen++] = (char)c;
    else curTooLong = true;
    return 1;
  }
};
Outbox outbox;

// ---- app -> robot: command lines from the last request ---------------------
constexpr uint8_t INBOX_LINES = 4;
char inbox[INBOX_LINES][MAX_LINE_LEN + 1];
uint8_t inHead = 0, inCount = 0;
char lineOut[MAX_LINE_LEN + 1];

void pushLine(const char* s, uint8_t n) {
  if (n == 0 || n > MAX_LINE_LEN || inCount >= INBOX_LINES) return;
  char* dst = inbox[(inHead + inCount) % INBOX_LINES];
  memcpy(dst, s, n);
  dst[n] = '\0';
  inCount++;
}

// ---- talking to the ESP -----------------------------------------------------
bool espOk = false;
uint32_t lastSetupTry = 0;

void feed(char ch); // HTTP request parser (below)

/**
 * Reads ESP output until `text` appears (true), "ERROR" appears (false, e.g.
 * "link is not valid" for a connection the phone already closed) or timeout.
 * Every byte also goes to the request parser, so a request that arrives while
 * a reply is being sent is kept instead of lost. Keeps the robot alive.
 */
bool waitFor(const char* text, uint16_t timeoutMs) {
  static const char ERR[] = "ERROR";
  const uint32_t start = millis();
  uint8_t matched = 0, errMatched = 0;
  while (millis() - start < timeoutMs) {
    idle();
    while (Serial.available()) {
      const char ch = (char)Serial.read();
      feed(ch);
      if (ch == text[matched]) matched++;
      else matched = (ch == text[0]) ? 1 : 0;
      if (text[matched] == '\0') return true;
      if (ch == ERR[errMatched]) errMatched++;
      else errMatched = (ch == ERR[0]) ? 1 : 0;
      if (ERR[errMatched] == '\0') return false;
    }
  }
  return false;
}

bool sendAT(const __FlashStringHelper* cmd, uint16_t timeoutMs) {
  Serial.println(cmd);
  return waitFor("OK", timeoutMs);
}

bool startAccessPoint() {
  bool ok = false;
  for (uint8_t attempt = 0; attempt < 3 && !ok; attempt++) {
    Serial.println(F("AT+RST"));
    waitFor("ready", 4000);
    ok = sendAT(F("ATE0"), 1000);                 // echo off
  }
  if (!ok) return false;
  ok &= sendAT(F("AT+CWMODE=2"), 1000);           // access point
  Serial.print(F("AT+CWSAP=\"" AP_SSID "\",\"" AP_PASSWORD "\","));
  Serial.print(AP_CHANNEL);
  Serial.println(F(",3"));                         // 3 = WPA2
  ok &= waitFor("OK", 5000);
  ok &= sendAT(F("AT+CIPMUX=1"), 1000);           // several connections
  ok &= sendAT(F("AT+CIPSERVER=1,80"), 1000);     // HTTP on port 80
  sendAT(F("AT+CIPSTO=10"), 1000);                // drop idle connections after 10 s
  return ok;
}

/** One AT+CIPSEND: `flashLen` bytes from PROGMEM, then `ram` (may be null). */
bool sendChunk(uint8_t id, const uint8_t* flashP, uint16_t flashLen, const char* ram, uint16_t ramLen) {
  Serial.print(F("AT+CIPSEND="));
  Serial.print(id);
  Serial.print(',');
  Serial.println(flashLen + ramLen);
  if (!waitFor(">", 1000)) return false;
  for (uint16_t i = 0; i < flashLen; i++) Serial.write(pgm_read_byte(flashP + i));
  for (uint16_t i = 0; i < ramLen; i++) Serial.write((uint8_t)ram[i]);
  return waitFor("SEND OK", 3000);
}

void closeConn(uint8_t id) {
  Serial.print(F("AT+CIPCLOSE="));
  Serial.println(id);
  waitFor("OK", 500);
}

const char HDR_PAGE[] PROGMEM =
  "HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\n"
  "Content-Encoding: gzip\r\nCache-Control: no-cache\r\nConnection: close\r\nContent-Length: ";
const char HDR_TEXT[] PROGMEM =
  "HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nCache-Control: no-store\r\n"
  "Connection: close\r\nContent-Length: ";
const char HDR_404[] PROGMEM =
  "HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n";

void servePage(uint8_t id) {
  char len[12];
  ultoa(WEBAPP_UNO_GZ_LEN, len, 10);
  strcat(len, "\r\n\r\n");
  if (!sendChunk(id, (const uint8_t*)HDR_PAGE, strlen_P(HDR_PAGE), len, strlen(len))) return;
  const uint8_t* p = WEBAPP_UNO_GZ;
  uint32_t left = WEBAPP_UNO_GZ_LEN;
  while (left > 0) {
    const uint16_t n = left > AT_PAGE_CHUNK ? AT_PAGE_CHUNK : (uint16_t)left;
    if (!sendChunk(id, p, n, nullptr, 0)) return;
    p += n;
    left -= n;
  }
}

int hexVal(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'a' && c <= 'f') return c - 'a' + 10;
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  return -1;
}

/** "/c?D%3AF%3BS%3A70%0AP%3A12" -> lines "D:F;S:70" and "P:12" into the inbox. */
void takeCommands(const char* q) {
  char line[MAX_LINE_LEN + 1];
  uint8_t n = 0;
  for (;;) {
    char c = *q++;
    if (c == '%' && hexVal(q[0]) >= 0 && hexVal(q[1]) >= 0) {
      c = (char)(hexVal(q[0]) * 16 + hexVal(q[1]));
      q += 2;
    } else if (c == '+') {
      c = ' ';
    }
    if (c == '\0' || c == '\n' || c == '&') {
      pushLine(line, n);
      n = 0;
      if (c == '\0' || c == '&') break;
    } else if (c != '\r' && n < MAX_LINE_LEN) {
      line[n++] = c;
    }
  }
}

/** Answer for /c: queued events + the latest status line. */
void serveStatus(uint8_t id) {
  // "<Content-Length>\r\n\r\n" + events + status line, sent after HDR_TEXT
  char all[8 + sizeof(events) + sizeof(statusLine) + 1];
  const uint8_t sl = strlen(statusLine);
  const uint16_t bodyLen = evLen + sl + 1;
  ultoa(bodyLen, all, 10);
  strcat(all, "\r\n\r\n");
  uint16_t n = strlen(all);
  memcpy(all + n, events, evLen);
  n += evLen;
  evLen = 0;
  memcpy(all + n, statusLine, sl);
  n += sl;
  all[n++] = '\n';
  sendChunk(id, (const uint8_t*)HDR_TEXT, strlen_P(HDR_TEXT), all, n);
}

int8_t replyId = -1; // /c request whose answer waits until its commands ran

void handleRequest(uint8_t id, const char* path) {
  if (strncmp(path, "/c?", 3) == 0) {
    // Commands first, answer later: readLine() hands the lines to the robot
    // and only sends the reply once they are executed (saves ~0.1 s per press).
    takeCommands(path + 3);
    replyId = (int8_t)id;
    return;
  } else if (strcmp(path, "/") == 0 || strcmp(path, "/index.html") == 0) {
    servePage(id);
  } else {
    sendChunk(id, (const uint8_t*)HDR_404, strlen_P(HDR_404), nullptr, 0);
  }
  closeConn(id);
}

// ---- parser for "+IPD,<id>,<len>:GET <path> HTTP/1.1..." ------------------
enum class Rx : uint8_t { Idle, Id, Len, Method, Path, Drain };
Rx rx = Rx::Idle;
uint8_t rxMatched = 0, rxId = 0;
uint16_t rxLeft = 0;
char path[100];
uint8_t pathLen = 0;
bool requestReady = false;
uint32_t lastByteMs = 0;        // last byte from the ESP
uint32_t lastReplyDoneMs = 0;   // last /c answer closed

void feed(char ch) {
  lastByteMs = millis();
  static const char IPD[] = "+IPD,";
  static const char GET[] = "GET ";
  switch (rx) {
    case Rx::Idle:
      if (ch == IPD[rxMatched]) {
        if (++rxMatched == 5) { rx = Rx::Id; rxMatched = 0; rxId = 0; }
      } else {
        rxMatched = (ch == '+') ? 1 : 0;
      }
      break;
    case Rx::Id:
      if (ch >= '0' && ch <= '9') rxId = ch - '0';
      else if (ch == ',') { rx = Rx::Len; rxLeft = 0; }
      else rx = Rx::Idle;
      break;
    case Rx::Len:
      if (ch >= '0' && ch <= '9') rxLeft = rxLeft * 10 + (ch - '0');
      else if (ch == ':') { rx = Rx::Method; rxMatched = 0; pathLen = 0; }
      else rx = Rx::Idle;
      break;
    case Rx::Method:
      rxLeft--;
      if (ch == GET[rxMatched]) { if (++rxMatched == 4) rx = Rx::Path; }
      else rx = Rx::Drain;                     // not a GET: ignore the request
      break;
    case Rx::Path:
      rxLeft--;
      if (ch == ' ' || ch == '\r' || ch == '\n') {
        path[pathLen] = '\0';
        requestReady = true;
        rx = Rx::Drain;
      } else if (pathLen < sizeof(path) - 1) {
        path[pathLen++] = ch;
      }
      break;
    case Rx::Drain:
      rxLeft--;
      break;
  }
  if ((rx == Rx::Method || rx == Rx::Path || rx == Rx::Drain) && rxLeft == 0) {
    if (rx == Rx::Path) { path[pathLen] = '\0'; requestReady = true; }
    rx = Rx::Idle;
    rxMatched = 0;
  }
}

} // namespace

void Link::begin() {
  Serial.begin(LINK_BAUD);
  delay(1500);                 // let the ESP boot
  espOk = startAccessPoint();
  lastSetupTry = millis();
}

char* Link::readLine() {
  if (!espOk && millis() - lastSetupTry > 15000) { // ESP did not answer: retry
    lastSetupTry = millis();
    espOk = startAccessPoint();
  }
  if (inCount == 0) {
    if (replyId >= 0) {                            // commands of the last /c are done
      const uint8_t id = (uint8_t)replyId;
      replyId = -1;
      serveStatus(id);
      closeConn(id);
      lastReplyDoneMs = millis();                  // phone is quiet for a moment now
    }
    // Lost bytes (UART overflow) must not leave the parser stuck mid-request.
    if (rx != Rx::Idle && !Serial.available() && millis() - lastByteMs > 30) {
      rx = Rx::Idle;
      rxMatched = 0;
    }
    while (Serial.available() && !(requestReady && rx == Rx::Idle)) feed((char)Serial.read());
    if (requestReady && rx == Rx::Idle) {          // whole request received
      requestReady = false;
      handleRequest(rxId, path);                   // may already queue the next request
    }
  }
  if (inCount == 0) return nullptr;
  memcpy(lineOut, inbox[inHead], MAX_LINE_LEN + 1);
  inHead = (inHead + 1) % INBOX_LINES;
  inCount--;
  return lineOut;
}

Print& Link::out() { return outbox; }

bool Link::quiet() {
  if (Serial.available() || rx != Rx::Idle || requestReady || replyId >= 0) return false;
  const uint32_t now = millis();
  return (now - lastReplyDoneMs < 20) || (now - lastByteMs > 300);
}

#else
// =============================================================================
// ESP bridge modes (firmware/esp_bridge forwards text lines)
// =============================================================================
namespace {
LineReader espReader;

#if LINK_USE_SOFTSERIAL
SoftwareSerial espSerial(PIN_SOFT_RX, PIN_SOFT_TX);
LineReader usbReader;

/** Writes every byte to the ESP and to the USB Serial Monitor. */
class TeePrint : public Print {
public:
  size_t write(uint8_t c) override {
    espSerial.write(c);
    Serial.write(c);
    return 1;
  }
};
TeePrint tee;
#endif
} // namespace

void Link::begin() {
#if LINK_USE_SOFTSERIAL
  Serial.begin(USB_DEBUG_BAUD);
  espSerial.begin(LINK_BAUD);
#else
  Serial.begin(LINK_BAUD);
#endif
}

bool Link::quiet() { return true; }

char* Link::readLine() {
#if LINK_USE_SOFTSERIAL
  if (char* line = espReader.poll(espSerial)) return line;
  return usbReader.poll(Serial);
#else
  return espReader.poll(Serial);
#endif
}

Print& Link::out() {
#if LINK_USE_SOFTSERIAL
  return tee;
#else
  return Serial;
#endif
}
#endif
