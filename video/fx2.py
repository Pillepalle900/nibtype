"""Gemeinsame Helfer fuer das V1.1-Video: Easing, Federn, Farben, Fonts, Bilder, 3D-Perspektive."""
import os, math
import numpy as np
import skia
from PIL import Image
from timeline2 import *

HERE = os.path.dirname(os.path.abspath(__file__))
UI = os.path.join(HERE, 'assets', 'ui', 'seq')
FONTS = os.path.join(HERE, 'assets', 'fonts')

# Design-Tokens aus der V1.1-Webseite
BG, SURF, SURF2, SURF3 = '#0B0B0D', '#121215', '#19191E', '#222229'
INK, INK2, MUTED, ACC = '#F3F3F5', '#A1A1AA', '#71717A', '#3B82F6'
POS, NEG = '#4CC38A', '#E5484D'


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def ease_out(x):
    x = clamp(x); return 1 - (1 - x) ** 3


def ease_in(x):
    x = clamp(x); return x ** 3


def ease_io(x):
    x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2


def spring(t, k=190.0, c=19.0):
    if t <= 0: return 0.0
    w0 = math.sqrt(k); z = c / (2 * w0)
    if z < 1:
        wd = w0 * math.sqrt(1 - z * z)
        return 1 - math.exp(-z * w0 * t) * (math.cos(wd * t) + z * w0 / wd * math.sin(wd * t))
    return 1 - math.exp(-w0 * t) * (1 + w0 * t)


def pulse(t, decay=7.0):
    return math.exp(-((t / BEAT) % 1.0) * decay)


def C(h, a=1.0):
    h = h.lstrip('#')
    if len(h) == 3: h = ''.join(ch * 2 for ch in h)
    return skia.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(255 * clamp(a)))


def mix(h1, h2, t):
    a = [int(h1.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)]
    b = [int(h2.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)]
    return '#%02x%02x%02x' % tuple(int(lerp(x, y, clamp(t))) for x, y in zip(a, b))


def fill(color, a=1.0):
    return skia.Paint(AntiAlias=True, Color=C(color, a))


def stroke(color, w, a=1.0, cap=True):
    p = skia.Paint(AntiAlias=True, Color=C(color, a), Style=skia.Paint.kStroke_Style, StrokeWidth=w)
    if cap:
        p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    return p


def lin(p0, p1, cols, pos=None):
    return skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([p0, p1], [C(x) if isinstance(x, str) else x for x in cols], pos))


def glow(c, x, y, r, color, a):
    sh = skia.GradientShader.MakeRadial((x, y), r, [C(color, a), C(color, 0)])
    c.drawCircle(x, y, r, skia.Paint(Shader=sh))


def rr(c, x, y, w, h, r, paint):
    c.drawRoundRect(skia.Rect.MakeXYWH(x, y, w, h), r, r, paint)


def shadow(c, x, y, w, h, r, blur=30, dy=18, a=.5, color='#000000'):
    p = skia.Paint(AntiAlias=True, Color=C(color, a))
    p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    c.drawRoundRect(skia.Rect.MakeXYWH(x, y + dy, w, h), r, r, p)


def glow_rr(c, x, y, w, h, r, color, a=.6, blur=24):
    p = skia.Paint(AntiAlias=True, Color=C(color, a), Style=skia.Paint.kStroke_Style, StrokeWidth=6)
    p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    c.drawRoundRect(skia.Rect.MakeXYWH(x, y, w, h), r, r, p)


# ------------------------------------------------------------------ Fonts --
_fonts = {}
_FILES = {'r': 'InstrumentSans-Regular.ttf', 'm': 'InstrumentSans-Medium.ttf',
          'sb': 'InstrumentSans-SemiBold.ttf', 'b': 'InstrumentSans-Bold.ttf'}
_MONO = '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-%s.ttf'


def font(w='sb', size=40):
    k = (w, size)
    if k not in _fonts:
        path = (_MONO % {'mm': 'Medium', 'mb': 'Bold'}[w]) if w in ('mm', 'mb') else os.path.join(FONTS, _FILES[w])
        f = skia.Font(skia.Typeface.MakeFromFile(path), size)
        f.setSubpixel(True); f.setEdging(skia.Font.Edging.kAntiAlias)
        _fonts[k] = f
    return _fonts[k]


def tw(s, size, w='sb'):
    return font(w, size).measureText(s)


def txt(c, s, x, y, size, color=INK, w='sb', al='l', a=1.0):
    f = font(w, size); width = f.measureText(s)
    if al == 'c': x -= width / 2
    elif al == 'r': x -= width
    c.drawString(s, x, y, f, fill(color, a))
    return width


# ----------------------------------------------------------------- Bilder --
_imgs = {}


def crop_img(name, box=None, out_w=None, ext='png'):
    """Bild laden, zuschneiden, per Lanczos auf out_w skalieren; gecacht."""
    key = (name, box, out_w)
    if key not in _imgs:
        im = Image.open(os.path.join(UI, name + '.' + ext) if not os.path.isabs(name) else name).convert('RGBA')
        if box: im = im.crop(box)
        if out_w:
            h = int(round(im.height * out_w / im.width)); im = im.resize((out_w, h), Image.LANCZOS)
        _imgs[key] = skia.Image.fromarray(np.ascontiguousarray(np.array(im)), colorType=skia.kRGBA_8888_ColorType,
                                          alphaType=skia.kUnpremul_AlphaType)
    return _imgs[key]


def draw_img(c, im, x, y, w, h, a=1.0, src=None):
    p = skia.Paint(AntiAlias=True); p.setAlphaf(clamp(a))
    s = src or skia.Rect.MakeWH(im.width(), im.height())
    c.drawImageRect(im, s, skia.Rect.MakeXYWH(x, y, w, h), skia.SamplingOptions(skia.FilterMode.kLinear), p)


# ------------------------------------------------------------- Perspektive --
def homography(src, dst):
    A, b = [], []
    for (x, y), (u, v) in zip(src, dst):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)
    h = np.linalg.solve(np.array(A, float), np.array(b, float))
    return skia.Matrix.MakeAll(h[0], h[1], h[2], h[3], h[4], h[5], h[6], h[7], 1.0)


def persp_begin(c, cx, cy, w, h, ry=0.0, rx=0.0, rz=0.0, d=2400.0):
    """Lokales Koordinatensystem mit Ursprung in der Rechteckmitte, perspektivisch gekippt."""
    src = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    dst = []
    for x, y in src:
        x, y = x * math.cos(rz) - y * math.sin(rz), x * math.sin(rz) + y * math.cos(rz)
        X = x * math.cos(ry); Z = x * math.sin(ry)
        Y = y * math.cos(rx); Z += y * math.sin(rx)
        f = d / (d + Z)
        dst.append((cx + X * f, cy + Y * f))
    c.save(); c.concat(homography(src, dst))


def deg(x):
    return x * math.pi / 180


def ripple(c, x, y, t, color=INK, r=70):
    """Tipp-Ring: t = Sekunden seit dem Tipp."""
    if t < 0 or t > 0.6: return
    e = ease_out(t / 0.6)
    c.drawCircle(x, y, r * e, stroke(color, 5 * (1 - e) + 1, .8 * (1 - e)))
    c.drawCircle(x, y, 16 * (1 - e * .6), fill(color, .55 * (1 - e)))


def chip(c, cx, cy, s, color=INK, a=1.0, size=30, w='sb', border=None, bg=SURF2, pad=26, h=None, icon=None):
    f = font(w, size); width = f.measureText(s) + pad * 2 + (size + 12 if icon else 0)
    hh = h or size * 2.0
    x = cx - width / 2; y = cy - hh / 2
    c.saveLayerAlpha(None, int(255 * clamp(a)))
    shadow(c, x, y, width, hh, hh / 2, blur=16, dy=8, a=.45)
    rr(c, x, y, width, hh, hh / 2, fill(bg))
    rr(c, x, y, width, hh, hh / 2, stroke(border or 'rgba', 2, .9) if border else stroke('#FFFFFF', 2, .09))
    tx = x + pad
    if icon: icon(c, x + pad + size / 2, cy, size); tx += size + 12
    c.drawString(s, tx, cy + size * .35, f, fill(color))
    c.restore()
    return width


_gh = None


def github(c, cx, cy, size, a=1.0):
    global _gh
    if _gh is None:
        _gh = skia.SVGDOM.MakeFromStream(skia.MemoryStream.MakeCopy(open(os.path.join(HERE, 'assets', 'github.svg'), 'rb').read()))
    c.save(); c.translate(cx - size / 2, cy - size / 2); c.scale(size / 24, size / 24)
    if a < 1: c.saveLayerAlpha(None, int(255 * a))
    _gh.render(c)
    if a < 1: c.restore()
    c.restore()
