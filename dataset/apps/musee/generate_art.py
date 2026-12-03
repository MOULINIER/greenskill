"""Dessine les illustrations du musée et encode leurs fichiers PNG."""

import math
import random
import struct
import zlib
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PALETTES = {
    'hero': ((14, 33, 99), (238, 143, 68), (112, 157, 241), (35, 60, 127)),
    'feuille': ((20, 64, 59), (207, 220, 130), (130, 194, 151), (50, 93, 79)),
    'soleil': ((83, 34, 37), (254, 167, 89), (226, 121, 112), (116, 56, 61)),
    'onde': ((10, 59, 96), (155, 218, 227), (85, 173, 206), (26, 83, 127)),
    'orbite': ((38, 35, 100), (231, 173, 206), (145, 132, 229), (63, 53, 141)),
}


def chunk(name, data):
    return struct.pack('>I', len(data)) + name + data + struct.pack('>I', zlib.crc32(name + data))


def draw(name, width, height, grain=False):
    background, sphere, orbit, grid = PALETTES[name]
    rng = random.Random(8026)
    angle = -0.39
    sine, cosine = math.sin(angle), math.cos(angle)
    data = bytearray()
    for row in range(height):
        data.append(0)
        y = (row - height / 2) / height
        for column in range(width):
            x = (column - width / 2) / height
            current = background
            radius = math.hypot(x, y)
            xr, yr = x * cosine - y * sine, x * sine + y * cosine
            ring = math.hypot(xr, yr * 2.3)
            if min(abs((x * 10) % 1 - .5), abs((y * 10) % 1 - .5)) < .007:
                current = grid
            if radius < .281:
                shade = max(-40, min(34, 5 * round((-x - y) * 21)))
                if abs((y * 42 + x * 18) % 1 - .5) < .045:
                    shade -= 17
                current = tuple(channel + shade for channel in sphere)
            if (radius > .28 or yr > .04) and (abs(ring - .46) < .004 or abs(ring - .55) < .0025):
                current = orbit
            if math.hypot(x + .47, y + .22) < .023 or math.hypot(x - .49, y - .27) < .012:
                current = orbit
            offset = rng.randint(-13, 13) if grain else 0
            data.extend(min(255, max(0, channel + offset)) for channel in current)
    header = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header) + chunk(b'IDAT', zlib.compress(data, 9)) + chunk(b'IEND', b'')


def main():
    original = ROOT / 'src/public/assets'
    solution = ROOT / 'solution/src/public/assets'
    for folder in (original, solution):
        folder.mkdir(parents=True, exist_ok=True)
    (original / 'hero.png').write_bytes(draw('hero', 960, 720, grain=True))
    (solution / 'hero.png').write_bytes(draw('hero', 960, 720))
    for name in PALETTES.keys() - {'hero'}:
        illustration = draw(name, 900, 540)
        (original / f'{name}.png').write_bytes(illustration)
        (solution / f'{name}.png').write_bytes(illustration)
        (solution / f'{name}-carte.png').write_bytes(draw(name, 400, 240))


if __name__ == '__main__':
    main()
