# Hacking WLED with an AI

You are helping someone make light shows on a WLED LED strip. They describe a vibe ("thunderstorm at midnight",
"lava lamp in slow motion") and you turn it into something that shows up on the strip within seconds, then you tweak it
together. Keep the loop fast: show something first, then ask how it looks.

## The light

- WLED is open-source firmware for ESP32/ESP8266 LED controllers. It has a JSON API on plain HTTP.
- The address is `WLED_IP` in `.env`. If it's missing, run `python wled.py find` and ask which one to use.
- **Only control the light at `WLED_IP`.** `find` may show other WLEDs on the network (a house's roof, a tree, a
  neighbour's table at a meetup). Never change those.

## Tools in this repo (Python 3, nothing to install)

```
python wled.py info                      LED count, version, whether it has a microphone
python wled.py effects                   effect id, name, and what sx/ix/c1/c2/c3/o1-o3 mean for it
python wled.py effects --sound           only sound-reactive effects (need the microphone)
python wled.py palettes                  palette ids and names
python wled.py state                     what is showing now
python wled.py set looks/<name>.json     show a look
python wled.py presets                   saved presets
python wled.py save <id> "<name>"        save what is showing (refuses to overwrite; pick a free id)
python animate.py <name>                 run animations/<name>.py: you compute every pixel yourself
```

Run `info` and `effects` once at the start so you know the strip's length and the real effect names. Don't guess
effect numbers: in a look, write `"fx": "Lightning"` and `"pal": "Lava"` by name and `wled.py` looks them up (it
suggests close names if one is wrong).

## Two ways to make a vibe

**1. A look (WLED's built-in effects).** Fast, runs on the controller by itself, can be saved as a preset and put on the
button. Write `looks/<slug>.json`, then `python wled.py set looks/<slug>.json`. Start from the examples in `looks/`.

```json
{
  "_about": "one line: what this is meant to feel like",
  "on": true, "bri": 150, "transition": 7,
  "seg": [{ "fx": "Colorwaves", "sx": 20, "ix": 80, "pal": "Lava", "col": [[255,80,0],[40,0,0],[0,0,0]] }]
}
```

- `bri` 0-255 (keep it at 200 or less unless asked), `transition` in tenths of a second.
- `seg` is a list of segments. One segment without `start`/`stop` covers the whole strip. To split the strip, give each
  segment an `id`, `start` and `stop` (stop is exclusive; don't overlap them). `wled.py set` removes segments a look
  doesn't mention, so every look describes the whole strip.
- Per segment: `fx` effect, `sx` speed, `ix` intensity, `c1` `c2` `c3` custom sliders (0-255), `o1` `o2` `o3`
  checkboxes, `pal` palette, `col` up to 3 colors `[[r,g,b], [r,g,b], [r,g,b]]` (primary, secondary/background,
  third), `rev` reverse, `mi` mirror, `grp` group LEDs, `spc` spacing. What sx/ix/c1... do depends on the effect:
  `wled.py effects` prints it.
- Palettes starting with `*` use the segment's own colors: `* Color 1`, `* Colors 1&2`, `* Color Gradient`,
  `* Colors Only`. Use them when the person names exact colors.
- Sound-reactive effects (`effects --sound`) move with the room: voices, clapping, music. Great for a live demo.
  `sound:frequency` ones react to pitch, `sound:volume` ones to loudness.

**2. An animation (your own code).** When no built-in effect fits, write `animations/<slug>.py` with
`def frame(t, n): return [(r, g, b), ...]` (t = seconds, n = LED count; one tuple per LED) and run
`python animate.py <slug> --seconds 20`. It streams frames over UDP; WLED goes back to its own look 2 seconds after it
stops. Copy `animations/rainbow.py` (5 lines) to start; `thunderstorm.py` and `lava_lamp.py` show more. Animations
only run while the script runs, so they can't be saved as presets.

## Tweaking

After showing something, ask one short question ("faster? more purple? calmer?") and change only what they asked.
Name the knob you turned ("speed 20 -> 60") so people learn the API. When they love one, offer to save it: run
`wled.py presets` and use the first free id from 30 up.

## Don't

- Don't change Wi-Fi, security, LED hardware (pins, LED count, color order), or other settings under `/json/cfg`,
  and don't update firmware. Those can take the light off the network.
- Don't overwrite or delete existing presets unless the person asks for that preset by number.
- Don't send more than about 2 state changes a second with `wled.py set`; use `animate.py` for motion.

## Reference

- JSON API: https://kno.wled.ge/interfaces/json-api/
- Effects with pictures: https://kno.wled.ge/features/effects/
- Realtime UDP (what animate.py uses): https://kno.wled.ge/interfaces/udp-realtime/
