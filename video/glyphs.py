"""Vektor-Handschrift fuer das Werbevideo.

Entspricht dem Scan-Pfad der App: Zeichen rastern -> Binarisieren -> Skelett
(Zhang-Suen-aequivalent, skimage) -> Pfade verfolgen -> RDP/Glaettung.
Ergebnis sind echte Monoline-Striche (wie der .goodnotes-Export sie speichert),
die Schritt fuer Schritt gezeichnet UND radiert werden koennen.

Als Stand-in fuer 'deine Handschrift' dient die OFL-Schrift Caveat.
"""
import json, os, math
import numpy as np
import skia
from skimage.morphology import skeletonize

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "assets", "fonts", "Caveat.ttf")
CACHE = os.path.join(HERE, "build", "glyph_cache.json")

R = 260          # Raster-Schriftgroesse (px)
PAD = 70
BASE = 230       # Baseline im Raster


def _raster(ch, size=R):
    surf = skia.Surface(int(size * 1.6) + 2 * PAD, int(size * 1.7))
    c = surf.getCanvas()
    c.clear(skia.ColorWHITE)
    tf = skia.Typeface.MakeFromFile(FONT)
    f = skia.Font(tf, size)
    f.setEmbolden(True)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    p = skia.Paint(AntiAlias=True, Color=skia.ColorBLACK)
    c.drawString(ch, PAD, BASE, f, p)
    adv = f.measureText(ch) / size
    img = surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
    return (img[:, :, 0] < 128), adv


def _neighbors(sk, y, x):
    h, w = sk.shape
    out = []
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy == 0 and dx == 0:
                continue
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and sk[ny, nx]:
                out.append((ny, nx))
    return out


def _rdp(pts, eps):
    if len(pts) < 3:
        return pts
    a = np.array(pts[0]); b = np.array(pts[-1])
    ab = b - a
    L = np.hypot(*ab)
    best, bi = 0, 0
    for i in range(1, len(pts) - 1):
        p = np.array(pts[i])
        d = abs(ab[0] * (p[1] - a[1]) - ab[1] * (p[0] - a[0])) / L if L > 1e-6 else np.hypot(*(p - a))
        if d > best:
            best, bi = d, i
    if best > eps:
        return _rdp(pts[:bi + 1], eps)[:-1] + _rdp(pts[bi:], eps)
    return [pts[0], pts[-1]]


def _trace(sk):
    """Skelett -> Liste von Polylinien (Pixel). Zuerst von Endpunkten, dann Schleifen."""
    sk = sk.copy()
    visited = np.zeros_like(sk, dtype=bool)
    strokes = []

    def walk(y, x):
        path = [(x, y)]
        visited[y, x] = True
        while True:
            nb = [n for n in _neighbors(sk, y, x) if not visited[n]]
            if not nb:
                break
            # bevorzuge 4er-Nachbarn (gerader Verlauf)
            nb.sort(key=lambda n: abs(n[0] - y) + abs(n[1] - x))
            y, x = nb[0]
            visited[y, x] = True
            path.append((x, y))
        return path

    ys, xs = np.nonzero(sk)
    ends = [(y, x) for y, x in zip(ys, xs) if len(_neighbors(sk, y, x)) == 1]
    # Start oben-links bevorzugt (Schreibrichtung)
    ends.sort(key=lambda p: (p[1] * 0.6 + p[0]))
    for y, x in ends:
        if not visited[y, x]:
            p = walk(y, x)
            if len(p) >= 2:
                strokes.append(p)
    ys, xs = np.nonzero(sk & ~visited)
    for y, x in sorted(zip(ys, xs), key=lambda p: (p[1], p[0])):
        if not visited[y, x]:
            p = walk(y, x)
            if len(p) >= 2:
                strokes.append(p)
    return strokes


def _smooth(pts, it=2):
    for _ in range(it):
        if len(pts) < 3:
            break
        new = [pts[0]]
        for a, b in zip(pts[:-1], pts[1:]):
            new.append((0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]))
            new.append((0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]))
        new.append(pts[-1])
        pts = new
    return pts


def build_glyph(ch):
    img, adv = _raster(ch)
    ink = int(img.sum())
    if ink < 30:
        return {"strokes": [], "adv": adv, "raw": None}
    sk = skeletonize(img)
    strokes = _trace(sk)
    out = []
    for s in strokes:
        s = _rdp(s, 1.6)
        # kurze Spriesse (<7px) verwerfen, ausser Punkte/Kommata
        length = sum(math.dist(a, b) for a, b in zip(s[:-1], s[1:]))
        if length < 7 and len(strokes) > 1:
            continue
        s = _smooth(s, 2)
        out.append([[(x - PAD) / R, (y - BASE) / R] for x, y in s])
    return {"strokes": out, "adv": adv, "raw": None}


_cache = None


def get(ch):
    global _cache
    if _cache is None:
        _cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    if ch not in _cache:
        _cache[ch] = build_glyph(ch)
    return _cache[ch]


def save():
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    json.dump(_cache, open(CACHE, "w"))


def scan_demo(ch):
    """Rohdaten fuer die Lupe: (Binaerbild, Skelett, Vektor) eines Zeichens."""
    img, adv = _raster(ch)
    sk = skeletonize(img)
    return img, sk


if __name__ == "__main__":
    import sys
    chars = json.load(open(os.path.join(HERE, "assets", "strokes.json")))["charset"]
    extra = "Hallo Welt!Das ist meine Handschrift.NibTypeFreeOpenSource"
    for ch in sorted(set(chars) | set(extra)):
        if ch.strip():
            get(ch)
    save()
    print("glyphs:", len(_cache))
