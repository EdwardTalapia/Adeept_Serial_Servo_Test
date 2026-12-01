"""Relative 0 -> +30 -> -30 -> 0 test; no ROS or position feedback."""
import argparse
import time
import serial


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True, help="COM5 or /dev/ttyACM0")
    parser.add_argument("--servo", type=int, choices=range(1, 7), default=1)
    parser.add_argument("--zero", type=int, default=90,
                        help="Known servo command angle at your starting pose")
    parser.add_argument("--amplitude", type=int, default=30)
    args = parser.parse_args()
    low, high = (35, 90) if args.servo == 5 else (0, 180)
    if args.amplitude <= 0 or not (
        low <= args.zero - args.amplitude <= args.zero + args.amplitude <= high
    ):
        parser.error("Sweep exceeds servo range; change zero/amplitude/servo.")

    with serial.Serial(args.port, 115200, timeout=1, write_timeout=1) as board:
        time.sleep(2)  # UNO commonly resets when the serial port opens.
        board.reset_input_buffer()
        board.write(b"PING\n")
        if board.readline().strip() != b"READY":
            raise RuntimeError("No READY response; check firmware and port.")

        def send(offset):
            angle = args.zero + offset
            board.write(f"S{args.servo},{angle}\n".encode("ascii"))
            reply = board.readline().decode("ascii", errors="replace").strip()
            if reply != f"OK {args.servo} {angle}":
                raise RuntimeError(f"Missing/unexpected acknowledgment: {reply!r}")

        offset = 0
        send(offset)  # Must match the known starting pose; does not read position.
        time.sleep(0.5)
        for destination in (args.amplitude, -args.amplitude, 0):
            step = 1 if destination > offset else -1
            for value in range(offset + step, destination + step, step):
                send(value)
            time.sleep(1) # wait for arrival without feedback    
            offset = destination
            print(f"Relative {offset:+d} degrees; servo command {args.zero + offset}")
            time.sleep(0.5)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Stopped sending; servo holds its last requested position.")
    except (serial.SerialException, RuntimeError) as error:
        raise SystemExit(str(error))
