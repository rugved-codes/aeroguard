
/*
 * AeroGuard - Smart Traffic Signal & Crash Emergency Controller
 * Board: Arduino UNO R3
 * Baud Rate: 115200
 *
 * Pinout:
 *   Pin 8  -> Green LED  (via 220-ohm resistor)
 *   Pin 9  -> Yellow LED (via 220-ohm resistor)
 *   Pin 10 -> Red LED    (via 220-ohm resistor)
 *   Pin 11 -> Piezo Buzzer
 *
 * Serial Commands (Single Character):
 *   'G' -> Adaptive Green Wave (Green ON)
 *   'Y' -> Transition Phase (Yellow ON)
 *   'R' -> Stop Phase (Red ON)
 *   'C' -> CRASH EMERGENCY OVERRIDE (Red Strobe + Buzzer Alarm)
 *   'N' -> Normal Reset (Clears alarm, defaults to Red ON)
 */

const int PIN_GREEN  = 8;
const int PIN_YELLOW = 9;
const int PIN_RED    = 10;
const int PIN_BUZZER = 11;

enum SignalState {
  STATE_GREEN,
  STATE_YELLOW,
  STATE_RED,
  STATE_CRASH
};

SignalState currentState = STATE_RED;

// Non-blocking timer variables for Crash Emergency Strobe
unsigned long lastToggleTime = 0;
const unsigned long STROBE_INTERVAL_MS = 160;
bool strobeActive = false;

void setSolidLights(bool greenOn, bool yellowOn, bool redOn) {
  digitalWrite(PIN_GREEN,  greenOn  ? HIGH : LOW);
  digitalWrite(PIN_YELLOW, yellowOn ? HIGH : LOW);
  digitalWrite(PIN_RED,    redOn    ? HIGH : LOW);
  noTone(PIN_BUZZER);
}

void runHardwareSelfTest() {
  // Quick startup sweep so you know every wire is connected properly
  setSolidLights(true, false, false);
  delay(200);
  setSolidLights(false, true, false);
  delay(200);
  setSolidLights(false, false, true);
  tone(PIN_BUZZER, 1200);
  delay(150);
  noTone(PIN_BUZZER);
  delay(150);
}

void applyState(SignalState newState) {
  currentState = newState;

  switch (currentState) {
    case STATE_GREEN:
      setSolidLights(true, false, false);
      Serial.println("ACK:GREEN");
      break;

    case STATE_YELLOW:
      setSolidLights(false, true, false);
      Serial.println("ACK:YELLOW");
      break;

    case STATE_RED:
      setSolidLights(false, false, true);
      Serial.println("ACK:RED");
      break;

    case STATE_CRASH:
      digitalWrite(PIN_GREEN, LOW);
      digitalWrite(PIN_YELLOW, LOW);
      strobeActive = true;
      lastToggleTime = millis();
      digitalWrite(PIN_RED, HIGH);
      tone(PIN_BUZZER, 1000);
      Serial.println("ACK:CRASH");
      break;
  }
}

void setup() {
  pinMode(PIN_GREEN, OUTPUT);
  pinMode(PIN_YELLOW, OUTPUT);
  pinMode(PIN_RED, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);

  Serial.begin(115200);
  while (!Serial) {
    ; // Wait for USB serial connection
  }

  runHardwareSelfTest();
  applyState(STATE_RED);
  Serial.println("AEROGUARD_READY");
}

void loop() {
  // 1. Check for incoming commands from Python AI or Serial Monitor
  if (Serial.available() > 0) {
    char cmd = toupper(Serial.read());

    if (cmd == 'G') {
      applyState(STATE_GREEN);
    } else if (cmd == 'Y') {
      applyState(STATE_YELLOW);
    } else if (cmd == 'R' || cmd == 'N') {
      applyState(STATE_RED);
    } else if (cmd == 'C') {
      applyState(STATE_CRASH);
    }
  }

  // 2. If in Crash Emergency Mode, strobe Red LED + pulse Buzzer non-blockingly
  if (currentState == STATE_CRASH) {
    unsigned long now = millis();
    if (now - lastToggleTime >= STROBE_INTERVAL_MS) {
      lastToggleTime = now;
      strobeActive = !strobeActive;

      if (strobeActive) {
        digitalWrite(PIN_RED, HIGH);
        tone(PIN_BUZZER, 1100);
      } else {
        digitalWrite(PIN_RED, LOW);
        tone(PIN_BUZZER, 750); // Two-tone European/emergency siren effect
      }
    }
  }
}

