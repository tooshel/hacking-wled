# Hacking WLED: live AI light shows

Call out a vibe, an AI turns it into a working LED pattern in seconds, then everyone hacks on it. Started for the
GDG Phoenix meetup at HeatSync Labs (Dec 17, 2026), but it works with any WLED light and any AI that can run commands
(Gemini CLI, Claude Code, Codex, ...).

## What you need

- A WLED light on the same Wi-Fi as your laptop. No light? Watch, write prompts, and drive the shared one.
- Python 3.8+ (no packages to install).
- An AI coding agent. This repo has instructions for it in `AGENTS.md` (Gemini CLI reads `GEMINI.md`, Claude Code
  reads `CLAUDE.md`; both just point to `AGENTS.md`).

## Start

```
git clone <this repo> && cd hacking-wled
python wled.py find                 # find WLEDs on your network
copy .env.example .env              # (cp on Mac/Linux) then set WLED_IP to your light
python wled.py set looks/thunderstorm.json
python animate.py lava_lamp
```

Then start your agent in this folder (`gemini`) and say something like:

> Read AGENTS.md, check out my light, then make it look like a thunderstorm at midnight.

## What's here

| | |
|---|---|
| `wled.py` | Find lights; list effects (with what each slider does), palettes, presets; show a look; save it |
| `looks/*.json` | Looks built from WLED's 200+ effects. Effects and palettes by name. `wled.py set looks/x.json` |
| `animate.py` + `animations/*.py` | Your own code draws every pixel, ~40 frames a second, over UDP. `def frame(t, n)` |
| `AGENTS.md` | Everything the AI needs: the API, the two ways to make a vibe, and what not to touch |

## Ideas to hack on

- Vibes: "sunrise over the desert", "the ocean at Rocky Point", "Monday morning", "a server room on fire".
- Sound: `python wled.py effects --sound` (needs a light with a microphone). Clap, talk, play music.
- Split the strip into segments that do different things (`looks/two-halves.json`).
- An animation that reacts to something live: the weather, a GitHub repo's stars, a build going red.
- Save the best ones as presets, then put them on a button (a WLED preset like `{"ps":"30~39~"}` on a push button
  steps through 30-39). Careful: on WLED's button 0, a 5-second hold opens the setup network and a 10-second hold is
  a factory reset (Wi-Fi, settings and presets gone). Keep a copy of `cfg.json` and `presets.json`.

## Taking a light to a meetup

WLED remembers up to 3 Wi-Fi networks (Config → WiFi Setup). Add your phone's hotspot and the venue's Wi-Fi at home,
before you leave. If it finds none of them it opens its own network (`WLED-AP`, address 4.3.2.1), but then your laptop
has no internet for the AI. Venue Wi-Fi often blocks devices from talking to each other; a phone hotspot is the safe
bet.
