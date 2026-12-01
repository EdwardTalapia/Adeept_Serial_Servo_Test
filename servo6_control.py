"""Interactive key control for servo 6 (joint A6, Arduino pin D10) over ServoSerial.

  python3 servo6_control.py --port /dev/ttyUSB0 --start 90

Needs ServoSerial.ino with 6 servos (pins 9, 6, 5, 3, 11, 10) and pyserial.
Only servo 6 is attached; the other joints are limp, so SUPPORT THE ARM.
The first command attaches the servo, which then SNAPS to that angle.
There is no position feedback: ACKs confirm setpoints, not measured angles.

Commands (type then Enter):
  + / -       step +1 / -1 deg         +5 / -10   step by N deg
  g 100       go to 100 deg (ramped)
  c           go to center (90 deg, or --start if given)
  l / h       go to the --min / --max soft limit
  p           print current angle and limits
  q           quit (servo holds its last angle)
"""
import argparse
import time

import serial

SERVO_ID = 6
PIN = 10            # must match pins[5] in ServoSerial.ino
FIRMWARE_RANGE = (0, 180)
RAMP_DELAY_S = 0.01  # 1 deg per 20 ms = 50 deg/s


class LinkError(RuntimeError):
    pass


def handshake(port, reset_wait_s=2.0, timeout_s=3.0):
    time.sleep(reset_wait_s)  # opening the port resets an UNO
    port.reset_input_buffer()
    port.write(b"PING\n")
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if port.readline().decode("ascii", errors="replace").strip() == "READY":
            port.reset_input_buffer()
            return
    raise LinkError("no READY from board (wrong port, firmware or baud?)")


def send(port, deg):
    port.write(f"S{SERVO_ID},{deg}\n".encode("ascii"))
    reply = port.readline().decode("ascii", errors="replace").strip()
    if reply != f"OK {SERVO_ID} {deg}":
        hint = " (firmware still 5-servo? re-upload ServoSerial.ino)" \
            if reply == "ERR format" else ""
        raise LinkError(f"S{SERVO_ID},{deg}: expected ACK, got {reply!r}{hint}")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", default="/dev/ttyUSB0", help="COM5 or /dev/ttyUSB0")
    ap.add_argument("--start", type=int, default=None,
                    help="first commanded angle (servo snaps here); asked if omitted")
    ap.add_argument("--min", dest="lo", type=int, default=FIRMWARE_RANGE[0],
                    help="soft lower limit in deg (default 0)")
    ap.add_argument("--max", dest="hi", type=int, default=FIRMWARE_RANGE[1],
                    help="soft upper limit in deg (default 180)")
    args = ap.parse_args()

    lo, hi = args.lo, args.hi
    if not FIRMWARE_RANGE[0] <= lo < hi <= FIRMWARE_RANGE[1]:
        ap.error(f"need {FIRMWARE_RANGE[0]} <= --min < --max <= {FIRMWARE_RANGE[1]}")

    print(__doc__.split("Commands")[1])
    print(f"Joint A6 = servo {SERVO_ID} (pin {PIN}), soft limits {lo}..{hi}")
    start = args.start
    if start is None:
        first = input("First command angle (servo will SNAP here) [90]: ").strip()
        start = int(first) if first else 90
    if not lo <= start <= hi:
        raise SystemExit(f"start {start} outside limits {lo}..{hi}")
    center = args.start if args.start is not None else 90
    center = max(lo, min(hi, center))

    with serial.Serial(args.port, 115200, timeout=0.5, write_timeout=0.5) as port:
        handshake(port)
        send(port, start)
        angle = start

        def go(target):
            nonlocal angle
            if not lo <= target <= hi:
                target = max(lo, min(hi, target))
                print(f"  clamped to limits {lo}..{hi}: going to {target}")
            while angle != target:
                angle += 1 if target > angle else -1
                send(port, angle)
                time.sleep(RAMP_DELAY_S)

        while True:
            try:
                cmd = input(f"[A6 servo {SERVO_ID} @ {angle} deg] > ").strip()
            except EOFError:
                cmd = "q"
            try:
                if cmd in ("+", "-"):
                    go(angle + (1 if cmd == "+" else -1))
                elif cmd[:1] in "+-" and cmd[1:].isdigit():
                    go(angle + int(cmd))
                elif cmd.startswith("g "):
                    go(int(cmd[2:]))
                elif cmd == "c":
                    go(center)
                elif cmd == "l":
                    go(lo)
                elif cmd == "h":
                    go(hi)
                elif cmd == "p":
                    print(f"  angle={angle}, limits={lo}..{hi}, center={center}")
                elif cmd == "q":
                    print("Servo holds its last angle.")
                    return
                elif cmd:
                    print("  unknown command")
            except ValueError as e:
                print(f"  {e}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped; servo holds its last requested position.")
    except (serial.SerialException, LinkError) as e:
        raise SystemExit(f"Serial fault: {e}")
