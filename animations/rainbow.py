"""The smallest possible example: a rainbow that slides along the strip. Copy this to start a new one."""
import colorsys


def frame(t, n):
    return [tuple(255 * c for c in colorsys.hsv_to_rgb((i / n + t * 0.2) % 1, 1, 1)) for i in range(n)]
