#!/usr/bin/env python3
"""animate.py - draw every LED yourself, from Python, about 40 times a second.

  python animate.py thunderstorm         run animations/thunderstorm.py until Ctrl+C
  python animate.py lava_lamp --seconds 30

An animation is a file in animations/ with one function:

    def frame(t, n):          # t = seconds since start, n = number of LEDs
        return [(r, g, b)] * n   # one (r, g, b) per LED, 0-255

This uses WLED's realtime UDP protocol (DRGB, port 21324), so it works with any effect showing.
When you stop, WLED goes back to what it was showing after a couple of seconds.
Needs "Receive UDP realtime" on (WLED: Config -> Sync Interfaces; it is on by default).
"""
import argparse
import importlib.util
import os
import socket
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wled import http, load_env  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    path = os.path.join(HERE, "animations", name if name.endswith(".py") else name + ".py")
    if not os.path.exists(path):
        have = sorted(f[:-3] for f in os.listdir(os.path.join(HERE, "animations")) if f.endswith(".py"))
        sys.exit(f"No animations/{os.path.basename(path)}. Have: {', '.join(have)}")
    spec = importlib.util.spec_from_file_location("anim", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def clamp(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


def main():
    load_env()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name")
    ap.add_argument("--ip", default=os.environ.get("WLED_IP"))
    ap.add_argument("--fps", type=float, default=40)
    ap.add_argument("--seconds", type=float, default=0, help="stop after this long (0 = until Ctrl+C)")
    args = ap.parse_args()
    if not args.ip:
        sys.exit("No light address. Run: python wled.py find   then put WLED_IP=... in .env")

    n = http(args.ip, "/json/info")["leds"]["count"]
    anim = load(args.name)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    start = time.time()
    print(f"{args.name} on {n} LEDs at {args.ip}. Ctrl+C to stop.")
    try:
        while True:
            t = time.time() - start
            if args.seconds and t > args.seconds:
                break
            pixels = list(anim.frame(t, n))[:n]
            pixels += [(0, 0, 0)] * (n - len(pixels))
            packet = bytearray([2, 2])  # 2 = DRGB, then: hand back to WLED 2 s after the last frame
            for r, g, b in pixels:
                packet += bytes((clamp(r), clamp(g), clamp(b)))
            sock.sendto(packet, (args.ip, 21324))
            time.sleep(max(0, 1 / args.fps - (time.time() - start - t)))
    except KeyboardInterrupt:
        pass
    print("Stopped; WLED takes over again in about 2 seconds.")


if __name__ == "__main__":
    main()
