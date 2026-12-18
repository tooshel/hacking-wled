"""Thunderstorm at midnight: dark rain-blue that drifts, with lightning that flickers and fades."""
import math
import random

_flash = {"until": 0.0, "next": 1.0, "center": 0, "width": 10}


def frame(t, n):
    # background: deep blue, slowly rolling like clouds
    px = []
    for i in range(n):
        cloud = 0.5 + 0.5 * math.sin(i * 0.35 + t * 0.7) * math.sin(i * 0.11 - t * 0.3)
        px.append([4, 6, 18 + 30 * cloud])

    # start a new strike now and then
    if t > _flash["next"]:
        _flash.update(until=t + random.uniform(0.15, 0.5), next=t + random.uniform(1.5, 5),
                      center=random.randrange(n), width=random.randint(n // 6, n // 2))
    if t < _flash["until"] and random.random() < 0.7:  # flicker inside the strike
        for i in range(n):
            d = abs(i - _flash["center"])
            if d < _flash["width"]:
                k = 1 - d / _flash["width"]
                px[i] = [px[i][0] + 230 * k, px[i][1] + 230 * k, px[i][2] + 255 * k]
    return [tuple(p) for p in px]
