"""Dessine icone.png (1024 px) sans dépendance : VP stylisé + flèche de remise à zéro."""
import math
import struct
import sys
import zlib

N = 1024


def melange(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(4))


def rrect(x, y, cx, cy, w, h, r):
    dx = abs(x - cx) - (w / 2 - r)
    dy = abs(y - cy) - (h / 2 - r)
    return math.hypot(max(dx, 0), max(dy, 0)) + min(max(dx, dy), 0) - r


def pixel(x, y):
    c = (0, 0, 0, 0)
    # fond arrondi sombre avec léger dégradé
    d = rrect(x, y, 512, 512, 900, 900, 200)
    if d < 1:
        g = y / N
        fond = (30 + 12 * (1 - g), 36 + 12 * (1 - g), 46 + 14 * (1 - g), 255)
        c = melange(c, fond, min(1, 1 - d))
    # corps du VP
    d = rrect(x, y, 512, 600, 600, 250, 50)
    if d < 1:
        c = melange(c, (226, 230, 236, 255), min(1, 1 - d))
    # optique
    r = math.hypot(x - 380, y - 600)
    if r < 92:
        c = melange(c, (40, 46, 56, 255), min(1, 92 - r))
    if r < 60:
        c = melange(c, (63, 169, 245, 255), min(1, 60 - r))
    # flèche circulaire verte (remise à zéro) en haut à droite
    cx, cy, R, ep = 690, 330, 120, 34
    rr = math.hypot(x - cx, y - cy)
    ang = math.degrees(math.atan2(y - cy, x - cx)) % 360
    if abs(rr - R) < ep / 2 + 1 and not (300 < ang < 350):
        c = melange(c, (46, 204, 113, 255), min(1, ep / 2 + 1 - abs(rr - R)))
    # pointe de flèche
    ax, ay = cx + R * math.cos(math.radians(300)), cy + R * math.sin(math.radians(300))
    p = [(ax - 55, ay - 20), (ax + 45, ay - 35), (ax + 5, ay + 60)]
    if dans_triangle(x, y, p):
        c = (46, 204, 113, 255)
    return c


def dans_triangle(x, y, p):
    def s(a, b, c):
        return (a[0] - c[0]) * (b[1] - c[1]) - (b[0] - c[0]) * (a[1] - c[1])
    q = (x, y)
    d1, d2, d3 = s(q, p[0], p[1]), s(q, p[1], p[2]), s(q, p[2], p[0])
    neg = d1 < 0 or d2 < 0 or d3 < 0
    pos = d1 > 0 or d2 > 0 or d3 > 0
    return not (neg and pos)


def png(chemin):
    lignes = bytearray()
    for y in range(N):
        lignes.append(0)
        for x in range(N):
            lignes += bytes(int(max(0, min(255, v))) for v in pixel(x + .5, y + .5))

    def bloc(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(chemin, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(bloc(b"IHDR", struct.pack(">IIBBBBB", N, N, 8, 6, 0, 0, 0)))
        f.write(bloc(b"IDAT", zlib.compress(bytes(lignes), 9)))
        f.write(bloc(b"IEND", b""))


if __name__ == "__main__":
    png(sys.argv[1] if len(sys.argv) > 1 else "icone.png")
