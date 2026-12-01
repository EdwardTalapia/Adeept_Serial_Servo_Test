#include <Servo.h>
#include <stdio.h>

Servo servos[6];
const byte pins[6] = {9, 6, 5, 3, 11, 10};  // servo 6 (A6) on D10
// Library command limits, NOT verified mechanical limits of your arm.
const int lower[6] = {0, 0, 0, 0, 0, 0};
const int upper[6] = {180, 180, 180, 180, 180, 180};
char line[32];
byte used = 0;
bool overflow = false;

void processLine() {
  if (!strcmp(line, "PING")) {
    Serial.println("READY");
    return;
  }
  int id, angle;
  char extra;
  // Example: S1,120 followed by newline.
  if (sscanf(line, "S%d,%d%c", &id, &angle, &extra) != 2 ||
      id < 1 || id > 6) {
    Serial.println("ERR format");
    return;
  }
  byte i = id - 1;
  if (angle < lower[i] || angle > upper[i]) {
    Serial.println("ERR range");
    return;
  }
  // Only attach the selected servo. No automatic startup centering.
  servos[i].write(angle);
  if (!servos[i].attached()) servos[i].attach(pins[i]);
  Serial.print("OK "); Serial.print(id);
  Serial.print(' '); Serial.println(angle);
}

void setup() {
  Serial.begin(115200);
  Serial.println("READY");
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\r') continue;
    if (c == '\n') {
      line[used] = '\0';
      if (overflow) Serial.println("ERR length");
      else if (used) processLine();
      used = 0;
      overflow = false;
    } else if (used < sizeof(line) - 1 && !overflow) {
      line[used++] = c;
    } else overflow = true;
  }
  // Without new commands, attached servos hold the last requested position.
}
