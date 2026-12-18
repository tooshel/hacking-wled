#!/usr/bin/env python3
"""wled.py - talk to a WLED light over the network. Python 3.8+, no packages to install.

  python wled.py find                     find WLEDs on this network
  python wled.py info                     name, version, LED count, microphone
  python wled.py effects [--sound] [--all]  effects: id, name, what the sliders do
  python wled.py palettes                 palette ids and names
  python wled.py state                    what the light shows right now (JSON)
  python wled.py set looks/lava-lamp.json show a look (a file or inline JSON)
  python wled.py set "{\"on\":true,\"bri\":120}"
  python wled.py presets                  list saved presets
  python wled.py preset 12                switch to saved preset 12
  python wled.py save 30 "Lava lamp"      save what is showing as preset 30 (won't overwrite without --force)
  python wled.py on | off

In a look, "fx" and "pal" may be names ("Lightning", "Lava") instead of numbers; wled.py looks them up.

The light's address comes from --ip, the WLED_IP environment variable, or a .env file next to this script.
"""
import argparse
import concurrent.futures
import difflib
import ipaddress
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))


def load_env():
    path = os.path.join(HERE, ".env")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def http(ip, path, body=None, timeout=5, tries=3):
    data = None if body is None else json.dumps(body).encode()
    for attempt in range(tries):
        req = urllib.request.Request(f"http://{ip}{path}", data=data,
                                     headers={"Content-Type": "application/json"} if data else {})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            text = r.read().decode(errors="replace")
        try:
            return json.loads(text or "null")
        except json.JSONDecodeError:
            # small controllers sometimes send a garbled big reply (e.g. /json/fxdata); just ask again
            if attempt == tries - 1 or body is not None:
                raise
            time.sleep(0.5)


# ---------- effects and palettes ----------

DEFAULT_SLIDERS = ["Speed", "Intensity", "Custom 1", "Custom 2", "Custom 3", "Option 1", "Option 2", "Option 3"]
SLIDER_KEYS = ["sx", "ix", "c1", "c2", "c3", "o1", "o2", "o3"]


def effects(ip):
    """Effect list with slider names and flags, from /json/eff and /json/fxdata."""
    names = http(ip, "/json/eff")
    data = http(ip, "/json/fxdata")
    out = []
    for i, name in enumerate(names):
        if name in ("RSVD", "-", ""):
            continue
        parts = (data[i] if i < len(data) else "").split(";")
        sliders = {}
        for k, label in zip(SLIDER_KEYS, parts[0].split(",") if parts[0] else []):
            if label:
                sliders[k] = DEFAULT_SLIDERS[SLIDER_KEYS.index(k)] if label == "!" else label
        flags = parts[3] if len(parts) > 3 else ""
        out.append({
            "id": i, "name": name, "sliders": sliders,
            "uses_palette": len(parts) > 2 and parts[2] != "",
            "colors": parts[1] if len(parts) > 1 else "",
            "dims": "2D" if ("2" in flags and "1" not in flags) else "1D",
            "sound": "volume" if "v" in flags else ("frequency" if "f" in flags else None),
            "defaults": parts[4] if len(parts) > 4 else "",
        })
    return out


def resolve(kind, value, table):
    if not isinstance(value, str) or value.startswith("~") or value == "r":
        return value  # a number, or WLED's own "~" / "r" syntax
    lookup = {n.lower(): i for i, n in table}
    if value.lower() in lookup:
        return lookup[value.lower()]
    close = difflib.get_close_matches(value, [n for _, n in table], n=5, cutoff=0.5)
    sys.exit(f"Unknown {kind} '{value}'. Did you mean: {', '.join(close) or 'nothing close'}? "
             f"Run: python wled.py {'effects' if kind == 'effect' else 'palettes'}")


def resolve_names(ip, look):
    segs = look.get("seg")
    if segs is None:
        return look
    seg_list = segs if isinstance(segs, list) else [segs]
    if any(isinstance(s.get("fx"), str) for s in seg_list):
        fx_table = [(e["id"], e["name"]) for e in effects(ip)]
        for s in seg_list:
            if "fx" in s:
                s["fx"] = resolve("effect", s["fx"], fx_table)
    if any(isinstance(s.get("pal"), str) for s in seg_list):
        pal_table = list(enumerate(http(ip, "/json/pal")))
        for s in seg_list:
            if "pal" in s:
                s["pal"] = resolve("palette", s["pal"], pal_table)
    return look


# ---------- commands ----------

def cmd_find(_ip, _args):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))  # no packet is sent; this just picks the network card in use
        mine = s.getsockname()[0]
    except OSError:
        mine = "4.3.2.2"  # joined a WLED's own Wi-Fi (WLED-AP), which has no internet
    finally:
        s.close()
    net = ipaddress.ip_network(mine + "/24", strict=False)
    print(f"Scanning {net} ...")

    def probe(host):
        try:
            i = http(str(host), "/json/info", timeout=2.5, tries=1)
            return f"{host}\t{i.get('name')}\tWLED {i.get('ver')}\t{i.get('leds', {}).get('count')} LEDs"
        except Exception:
            return None

    with concurrent.futures.ThreadPoolExecutor(64) as ex:
        found = [r for r in ex.map(probe, net.hosts()) if r]
    print("\n".join(found) if found else "No WLED found. Is it on the same Wi-Fi?")
    if found:
        print("\nPut the address in .env as WLED_IP=... (or pass --ip).")


def cmd_info(ip, _args):
    i = http(ip, "/json/info")
    um = i.get("u", {})
    print(json.dumps({
        "name": i.get("name"), "version": i.get("ver"), "chip": i.get("arch"),
        "leds": i.get("leds", {}).get("count"), "max_segments": i.get("leds", {}).get("maxseg"),
        "effects": i.get("fxcount"), "palettes": i.get("palcount"),
        "sound_reactive": "AudioReactive" in um or any("Audio" in k for k in um),
        "wifi_signal": i.get("wifi", {}).get("signal"), "ip": i.get("ip"),
    }, indent=2))


def cmd_effects(ip, args):
    for e in effects(ip):
        if not args.all and e["dims"] == "2D":
            continue
        if args.sound and not e["sound"]:
            continue
        sl = ", ".join(f"{k}={v}" for k, v in e["sliders"].items()) or "no sliders"
        tags = [t for t in (e["sound"] and f"sound:{e['sound']}", e["dims"] == "2D" and "2D only",
                            e["uses_palette"] and "palette") if t]
        print(f"{e['id']:>3}  {e['name']:<22} {sl}  [{', '.join(tags)}]")


def cmd_palettes(ip, _args):
    for i, n in enumerate(http(ip, "/json/pal")):
        print(f"{i:>3}  {n}")


def cmd_state(ip, _args):
    print(json.dumps(http(ip, "/json/state"), indent=2))


def cmd_set(ip, args):
    src = args.look
    look = json.load(open(src, encoding="utf-8")) if os.path.exists(src) else json.loads(src)
    look.pop("_about", None)
    look = resolve_names(ip, look)
    if isinstance(look.get("seg"), dict):
        look["seg"] = [look["seg"]]
    if isinstance(look.get("seg"), list) and not args.keep_segments:
        # A look describes the whole strip: remove segments it doesn't mention, and a lone
        # segment without start/stop covers every LED.
        segs = look["seg"]
        for i, s in enumerate(segs):
            s.setdefault("id", i)
        if len(segs) == 1 and "start" not in segs[0] and "stop" not in segs[0]:
            segs[0].update(start=0, stop=http(ip, "/json/info")["leds"]["count"])
        named = {s["id"] for s in segs}
        for s in http(ip, "/json/state").get("seg", []):
            if s["id"] not in named:
                segs.append({"id": s["id"], "stop": 0})
    r = http(ip, "/json/state", look)
    if isinstance(r, dict) and r.get("error"):
        sys.exit(f"WLED said: {r}")
    print("OK" if r == {"success": True} else json.dumps(r))


def cmd_presets(ip, _args):
    p = http(ip, "/presets.json")
    for k in sorted((k for k in p if k != "0"), key=int):
        print(f"{k:>3}  {p[k].get('n', '')}")


def cmd_preset(ip, args):
    http(ip, "/json/state", {"ps": args.id})
    print("OK")


def cmd_save(ip, args):
    if not 1 <= args.id <= 250:
        sys.exit("Preset ids are 1-250.")
    existing = http(ip, "/presets.json")
    if str(args.id) in existing and not args.force:
        sys.exit(f"Preset {args.id} is already '{existing[str(args.id)].get('n', '')}'. "
                 f"Pick a free id (python wled.py presets) or add --force.")
    http(ip, "/json/state", {"psave": args.id, "n": args.name, "ib": True, "sb": True})
    print(f"Saved as preset {args.id} '{args.name}'")


def main():
    load_env()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ip", default=os.environ.get("WLED_IP"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("find")
    sub.add_parser("info")
    e = sub.add_parser("effects")
    e.add_argument("--sound", action="store_true", help="only sound-reactive effects")
    e.add_argument("--all", action="store_true", help="include 2D-only effects")
    sub.add_parser("palettes")
    sub.add_parser("state")
    s = sub.add_parser("set")
    s.add_argument("look", help="a .json file or inline JSON")
    s.add_argument("--keep-segments", action="store_true",
                   help="only change what the look says; leave other segments alone")
    sub.add_parser("presets")
    p = sub.add_parser("preset")
    p.add_argument("id", type=int)
    sv = sub.add_parser("save")
    sv.add_argument("id", type=int)
    sv.add_argument("name")
    sv.add_argument("--force", action="store_true")
    sub.add_parser("on")
    sub.add_parser("off")
    args = ap.parse_args()

    if args.cmd == "find":
        return cmd_find(None, args)
    if not args.ip:
        sys.exit("No light address. Run: python wled.py find   then put WLED_IP=... in .env")
    if args.cmd in ("on", "off"):
        http(args.ip, "/json/state", {"on": args.cmd == "on"})
        return print("OK")
    try:
        globals()["cmd_" + args.cmd](args.ip, args)
    except (urllib.error.URLError, socket.timeout) as ex:
        sys.exit(f"Can't reach WLED at {args.ip}: {ex}. Same Wi-Fi? Try: python wled.py find")


if __name__ == "__main__":
    main()
