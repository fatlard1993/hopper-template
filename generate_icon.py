#!/usr/bin/env python3
"""Generate Hopper Template's mod menu icon: a hopper made into a filter. On
the light grey of a container screen, the hopper's five slots run across the
top: iron, gold and redstone each kept as a sample, and the two unused slots
shut, a barrier in each so nothing can go in. Under them sits the hopper
itself, seen three-quarter from above the way a Minecraft inventory block is
drawn.

The hopper is vanilla's hopper model, element by element, every face a vanilla
texture at 3x, sheared to the view, never resampled or smoothed, and lit top,
left and right like the game's own block icons. The slots are vanilla's slot
sprite stretched the way the game stretches a GUI sprite, the items and the
barrier vanilla item sprites at 1:1, and the panel vanilla's container colours.

Pure stdlib PNG reader and writer (zlib + struct) so it runs without Pillow,
the same script generated art approach as the rest of the suite.
Deterministic: re-running produces identical bytes. Source pixels are read
straight out of the vanilla Minecraft jar.

Usage: python3 generate_icon.py [path/to/minecraft.jar]
"""

import glob
import os
import struct
import sys
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "src/main/resources/assets/hopper-template/icon.png")

_JAR = None


def minecraft_version():
    """The version this mod targets, so the icon is cut from the same jar the
    mod is built against rather than whatever happens to be cached."""
    path = os.path.join(HERE, "gradle.properties")
    if not os.path.exists(path):
        return None
    for line in open(path):
        key, sep, value = line.partition("=")
        if sep and key.strip() == "minecraft_version":
            return value.strip()
    return None


def find_jar():
    """Loom caches the remapped Minecraft jars after a build; that is where the
    vanilla art comes from. Override with an argument or $MINECRAFT_JAR."""
    global _JAR
    if _JAR:
        return _JAR
    if len(sys.argv) > 1:
        _JAR = sys.argv[1]
        return _JAR
    if os.environ.get("MINECRAFT_JAR"):
        _JAR = os.environ["MINECRAFT_JAR"]
        return _JAR
    cache = os.path.expanduser("~/.gradle/caches/fabric-loom")
    names = ("minecraft-merged.jar", "minecraft-client.jar")
    found = []
    version = minecraft_version()
    if version:
        for name in names:
            found += glob.glob(os.path.join(cache, version, name))
    if not found:
        for name in names:
            found += glob.glob(os.path.join(cache, "*", name))
    if not found:
        sys.exit("no cached Minecraft jar found: build the mod once, "
                 "or pass a jar path as the first argument")
    _JAR = max(found, key=os.path.getmtime)
    return _JAR


def vanilla(name):
    """Read assets/minecraft/textures/<name> out of the vanilla jar."""
    with zipfile.ZipFile(find_jar()) as jar:
        return decode_png(jar.read("assets/minecraft/textures/" + name))


def decode_png(data):
    """Minimal PNG reader: no interlacing, every colour type and bit depth
    vanilla actually ships. Returns rows of RGBA tuples."""
    pos = 8
    idat = b""
    width = height = depth = ctype = None
    palette = trns = None
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        tag = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            width, height, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
            assert interlace == 0, "interlaced PNG not supported"
        elif tag == b"PLTE":
            palette = body
        elif tag == b"tRNS":
            trns = body
        elif tag == b"IDAT":
            idat += body
        elif tag == b"IEND":
            break

    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    stride = (width * channels * depth + 7) // 8
    step = max(1, (channels * depth) // 8)
    raw = zlib.decompress(idat)
    out = bytearray(stride * height)
    prev = bytearray(stride)
    p = 0
    for y in range(height):
        filt = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if filt == 1:
            for i in range(step, stride):
                line[i] = (line[i] + line[i - step]) & 0xFF
        elif filt == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif filt == 3:
            for i in range(stride):
                a = line[i - step] if i >= step else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif filt == 4:
            for i in range(stride):
                a = line[i - step] if i >= step else 0
                b = prev[i]
                c = prev[i - step] if i >= step else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        out[y * stride:(y + 1) * stride] = line
        prev = line

    pixels = []
    if depth < 8:
        per = 8 // depth
        mask = (1 << depth) - 1
        for y in range(height):
            base = y * stride
            row = []
            for x in range(width):
                i = x * channels
                value = (out[base + i // per] >> (8 - depth * (i % per + 1))) & mask
                if ctype == 3:
                    r, g, b = palette[value * 3:value * 3 + 3]
                    a = trns[value] if trns and value < len(trns) else 255
                    row.append((r, g, b, a))
                else:
                    v = value * 255 // mask
                    row.append((v, v, v, 255))
            pixels.append(row)
        return pixels

    for y in range(height):
        base = y * stride
        row = []
        for x in range(width):
            i = base + x * channels
            if ctype == 6:
                row.append(tuple(out[i:i + 4]))
            elif ctype == 2:
                row.append((out[i], out[i + 1], out[i + 2], 255))
            elif ctype == 4:
                row.append((out[i], out[i], out[i], out[i + 1]))
            elif ctype == 0:
                key = trns and out[i] == struct.unpack(">H", trns[:2])[0]
                row.append((out[i], out[i], out[i], 0 if key else 255))
            else:
                r, g, b = palette[out[i] * 3:out[i] * 3 + 3]
                a = trns[out[i]] if trns and out[i] < len(trns) else 255
                row.append((r, g, b, a))
        pixels.append(row)
    return pixels


def write_png(path, pixels):
    """pixels: rows of RGBA tuples."""
    height = len(pixels)
    width = len(pixels[0])
    raw = b"".join(b"\x00" + b"".join(bytes(px) for px in row) for row in pixels)

    def chunk(tag, body):
        c = tag + body
        return struct.pack(">I", len(body)) + c + struct.pack(">I", zlib.crc32(c))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    print("wrote %s (%dx%d)" % (path, width, height))


def shade(px, factor):
    return (min(255, int(px[0] * factor)), min(255, int(px[1] * factor)),
            min(255, int(px[2] * factor)), px[3])



def tint(px, colour):
    return (px[0] * colour[0] // 255, px[1] * colour[1] // 255,
            px[2] * colour[2] // 255, px[3])



SIZE = 128
SKY = (0x8E, 0xB4, 0xEC, 0xFF)
RIM = (0x16, 0x17, 0x1C, 0xFF)
TOP, LEFT, RIGHT = 1.0, 0.82, 0.6


def shade(px, factor):
    return (min(255, int(px[0] * factor)), min(255, int(px[1] * factor)),
            min(255, int(px[2] * factor)), px[3])


def tint(px, colour):
    return (px[0] * colour[0] // 255, px[1] * colour[1] // 255,
            px[2] * colour[2] // 255, px[3])


def over(base, top):
    """Lay top over base where top is opaque (vanilla's overlays are 0 or 255)."""
    return [[t if t[3] else b for b, t in zip(rb, rt)] for rb, rt in zip(base, top)]


class Canvas:
    """A 128px square drawn in the isometric view of a Minecraft inventory
    block: x runs down to the right, z down to the left, y up. One texture
    pixel covers K screen units, so every face is a vanilla texture at a
    whole-number scale, sheared to the view but never resampled; a depth
    buffer sorts what hides what."""

    def __init__(self, ox, oy, k, ground=SKY):
        self.ox, self.oy, self.k = ox, oy, k
        self.px = [[ground] * SIZE for _ in range(SIZE)]
        self.depth = [[None] * SIZE for _ in range(SIZE)]

    def put(self, sx, sy, d, colour):
        if 0 <= sx < SIZE and 0 <= sy < SIZE and colour[3]:
            if self.depth[sy][sx] is None or d >= self.depth[sy][sx]:
                self.depth[sy][sx] = d
                self.px[sy][sx] = colour

    def box(self, x0, y0, z0, w, h, d, left, right=None, top=None):
        """A solid box in texture pixels from (x0, y0, z0), w along x, h up,
        d along z. left is the texture of the face toward +z, right toward +x;
        a face's texture is read from its top-left corner."""
        k = self.k
        right = right or left
        top = top or left
        x0, y0, z0 = x0 * k, y0 * k, z0 * k
        x1, y1, z1 = x0 + w * k, y0 + h * k, z0 + d * k
        xs = [x - z for x in (x0, x1) for z in (z0, z1)]
        ys = [(x + z) / 2 - y for x in (x0, x1) for z in (z0, z1) for y in (y0, y1)]
        for sy in range(int(min(ys)) + self.oy - 1, int(max(ys)) + self.oy + 2):
            for sx in range(int(min(xs)) + self.ox - 1, int(max(xs)) + self.ox + 1):
                X = sx - self.ox + 0.5
                Y = sy - self.oy + 0.5
                s = 2 * (Y + y1)
                x, z = (s + X) / 2, (s - X) / 2
                if top and x0 <= x < x1 and z0 <= z < z1:
                    self.face(sx, sy, x + y1 + z, top, (x - x0) // k, (z - z0) // k, TOP)
                    continue
                z = x1 - X
                y = (x1 + z) / 2 - Y
                if z0 <= z < z1 and y0 <= y < y1:
                    self.face(sx, sy, x1 + y + z, right, (z1 - z) // k, (y1 - y) // k, RIGHT)
                    continue
                x = X + z1
                y = (x + z1) / 2 - Y
                if x0 <= x < x1 and y0 <= y < y1:
                    self.face(sx, sy, x + y + z1, left, (x - x0) // k, (y1 - y) // k, LEFT)

    def face(self, sx, sy, d, tex, u, v, light):
        u, v = int(u), int(v)
        self.put(sx, sy, d, shade(tex[v % len(tex)][u % len(tex[0])], light))

    def sprite(self, cx, y0, cz, tex, scale=None, light=1.0):
        """A flat sprite standing on the plane x + z = cx + cz, which this view
        shows face on: a crossed plant's front quad, or an item in the air.
        (cx, y0, cz) is the middle of its bottom edge, in texture pixels."""
        k = scale or self.k
        X0, Z0, Y0 = cx * self.k, cz * self.k, y0 * self.k
        w, h = len(tex[0]), len(tex)
        bx = int(X0 - Z0) + self.ox - w * k // 2
        by = int((X0 + Z0) / 2 - Y0) + self.oy - h * k
        for v in range(h):
            for u in range(w):
                c = tex[v][u]
                if not c[3]:
                    continue
                for dy in range(k):
                    for dx in range(k):
                        self.put(bx + u * k + dx, by + v * k + dy, X0 + Z0 + Y0 + 1, shade(c, light))

    def rimmed(self, rim=RIM):
        out = [row[:] for row in self.px]
        for y in range(SIZE):
            for x in range(SIZE):
                if self.depth[y][x] is not None:
                    continue
                if any(0 <= y + dy < SIZE and 0 <= x + dx < SIZE
                       and self.depth[y + dy][x + dx] is not None
                       for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                    out[y][x] = rim
        return out


PANEL = (0xC6, 0xC6, 0xC6, 0xFF)
BLACK = (0x00, 0x00, 0x00, 0xFF)
WHITE = (0xFF, 0xFF, 0xFF, 0xFF)
EDGE = (0x55, 0x55, 0x55, 0xFF)


def textures():
    t = {n: vanilla("block/%s.png" % n) for n in ("hopper_outside", "hopper_inside", "hopper_top")}
    for n in ("iron_ingot", "gold_ingot", "redstone", "barrier"):
        t[n] = vanilla("item/%s.png" % n)
    t["slot"] = vanilla("gui/sprites/container/slot.png")
    return t


def hopper(c, t, x, y, z):
    """Vanilla's hopper model, element by element."""
    side, inside, top = t["hopper_outside"], t["hopper_inside"], t["hopper_top"]

    def el(x0, y0, z0, x1, y1, z1, up):
        rows = side[16 - y1:16 - y0]
        c.box(x + x0, y + y0, z + z0, x1 - x0, y1 - y0, z1 - z0,
              [r[x0:x1] for r in rows], [r[16 - z1:16 - z0] for r in rows], up)

    el(0, 10, 0, 16, 11, 16, inside)
    el(0, 11, 0, 2, 16, 16, top)
    el(14, 11, 0, 16, 16, 16, top)
    el(2, 11, 0, 14, 16, 2, top)
    el(2, 11, 14, 14, 16, 16, top)
    el(4, 4, 4, 12, 10, 12, inside)
    el(6, 0, 6, 10, 4, 10, inside)


def stretch(c, x, y, w, h, sprite):
    """Nine-slice an 18px GUI sprite to w x h: its 1px edges kept, the middle
    repeated, the way the game draws a GUI sprite larger than itself."""
    n = len(sprite)
    for j in range(h):
        v = 0 if j == 0 else (n - 1 if j == h - 1 else 1 + (j - 1) % (n - 2))
        for i in range(w):
            u = 0 if i == 0 else (n - 1 if i == w - 1 else 1 + (i - 1) % (n - 2))
            c.put(x + i, y + j, 1e9, sprite[v][u])


def panel(c, x, y, w, h):
    """Vanilla's container background: black outline, white top-left bevel,
    grey bottom-right, the light grey field."""
    for j in range(h):
        for i in range(w):
            if i == 0 or j == 0 or i == w - 1 or j == h - 1:
                col = BLACK
            elif i <= 2 and j <= 2 or (i <= 2 or j <= 2) and i < w - 3 and j < h - 3:
                col = WHITE
            elif i >= w - 3 or j >= h - 3:
                col = EDGE
            else:
                col = PANEL
            c.put(x + i, y + j, 1e9, col)


def blit(c, x, y, tex, k=1):
    for v, row in enumerate(tex):
        for u, p in enumerate(row):
            if p[3]:
                for dy in range(k):
                    for dx in range(k):
                        c.put(x + u * k + dx, y + v * k + dy, 2e9, p)


SAMPLES = ("iron_ingot", "gold_ingot", "redstone", None, None)


def build_icon():
    t = textures()
    c = Canvas(64, 86, 3, PANEL)
    panel(c, 0, 0, SIZE, SIZE)
    c.depth = [[None] * SIZE for _ in range(SIZE)]
    hopper(c, t, 0, 0, 0)
    c.px = c.rimmed(EDGE)
    # the five slots across the top, drawn the size the panel can hold:
    # three keep a sample, the two not in use are shut
    s = 24
    x0 = (SIZE - 5 * s) // 2
    for i, item in enumerate(SAMPLES):
        x = x0 + i * s
        stretch(c, x, 6, s, s, t["slot"])
        blit(c, x + 4, 10, t[item or "barrier"])
    return c.px


if __name__ == "__main__":
    write_png(OUT, build_icon())
