Upload ServoSerial/ServoSerial.ino to the ADEEPT UNO/R3-compatible board.
Close Arduino Serial Monitor before running Python.
Install: python -m pip install pyserial
List ports: python -m serial.tools.list_ports
Run: python sweep_relative.py --port COM5 --servo 1 --zero 90
Linux example: python3 sweep_relative.py --port /dev/ttyACM0 --servo 1 --zero 90

Relative offsets: 0 -> +30 -> -30 -> 0 (one cycle).
Absolute commands with zero=90: 90 -> 120 -> 60 -> 90.
Set --zero to the KNOWN commanded angle of the starting pose.
The Arduino cannot determine the existing physical angle. Opening serial may
reset the board. First attachment can move abruptly if --zero is incorrect.
Only the selected servo is attached; other joints are not actively held by
this sketch. Support the arm and test one unloaded/disconnected servo first.
Use appropriate servo power and a common ground; do not power five servos
from the Arduino USB/5V output.
Pins: servo 1=9, 2=6, 3=5, 4=3, 5=11, 6=10 (A6).
Servo 5 has a 35..90 command range in the supplied ADEEPT example. A full
60-degree (+/-30) sweep cannot fit that range; this script rejects it.
Software bounds are not calibrated mechanical or collision-safe bounds.
ACKs confirm requested setpoints, NOT measured joint angles.
Ctrl+C/serial loss leaves the last setpoint active; no automatic return.
This is a bench serial test, with no MoveIt collision checking.

Python syntax checked; hardware operation has not been tested here.
