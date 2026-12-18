"""Lava lamp in slow motion: warm blobs that swell, drift and merge on a deep red base."""
import math

BLOBS = [  # (speed, phase, size)
    (0.050, 0.0, 6.0),
    (0.037, 2.1, 4.5),
    (0.023, 4.0, 7.5),
    (0.061, 5.3, 3.5),
]


def frame(t, n):
    px = []
    for i in range(n):
        heat = 0.0
        for speed, phase, size in BLOBS:
            center = (0.5 + 0.45 * math.sin(t * speed * 2 * math.pi + phase)) * (n - 1)
            s = size * (1 + 0.3 * math.sin(t * 0.4 + phase))
            heat += math.exp(-((i - center) / s) ** 2)
        heat = min(heat, 1.4)
        # deep red -> orange -> yellow as the blobs get hotter
        px.append((60 + 195 * min(1, heat), 6 + 150 * max(0, heat - 0.35), 8 * max(0, heat - 1)))
    return px
