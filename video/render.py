#!/usr/bin/env python3
"""NibType-Werbevideo: 1080x1920 @ 60 fps, beat-synchron zu 87,59 BPM.

Rendern:   python3 render.py out.mp4            (alle Frames, 4 Prozesse)
Einzelbild: python3 render.py --still 12.5 x.png
"""
import os, sys, math, subprocess
import numpy as np
import skia
import glyphs
from timeline import *

HERE = os.path.dirname(os.path.abspath(__file__))
INTER = "/usr/share/fonts/opentype/inter/"

# ============================================================================
# Helfer: Easing, Federn, Farben, Paints
# ============================================================================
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
    """Analytische Feder 0 -> 1 mit Overshoot."""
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

def fill(color, a=1.0):
    return skia.Paint(AntiAlias=True, Color=C(color, a))

def stroke(color, w, a=1.0):
    return skia.Paint(AntiAlias=True, Color=C(color, a), Style=skia.Paint.kStroke_Style, StrokeWidth=w,
                      StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)

def lin(p0, p1, cols, pos=None):
    return skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([p0, p1], cols, pos))

def glow(c, x, y, r, color, a):
    sh = skia.GradientShader.MakeRadial((x, y), r, [C(color, a), C(color, 0)])
    c.drawCircle(x, y, r, skia.Paint(Shader=sh))

def rr(c, x, y, w, h, r, paint):
    c.drawRoundRect(skia.Rect.MakeXYWH(x, y, w, h), r, r, paint)

def shadow(c, x, y, w, h, r, blur=24, dy=14, a=.25, color='#0B1B4A'):
    p = skia.Paint(AntiAlias=True, Color=C(color, a))
    p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    c.drawRoundRect(skia.Rect.MakeXYWH(x, y + dy, w, h), r, r, p)

_fonts = {}
def font(w='Bold', size=40, disp=False):
    k = (w, size, disp)
    if k not in _fonts:
        tf = skia.Typeface.MakeFromFile(INTER + ('InterDisplay-' if disp else 'Inter-') + w + '.otf')
        f = skia.Font(tf, size); f.setSubpixel(True); f.setEdging(skia.Font.Edging.kAntiAlias)
        _fonts[k] = f
    return _fonts[k]

def tw(s, size, w='Bold', disp=False):
    return font(w, size, disp).measureText(s)

def txt(c, s, x, y, size, color, w='Bold', al='l', a=1.0, disp=False):
    f = font(w, size, disp); width = f.measureText(s)
    if al == 'c': x -= width / 2
    elif al == 'r': x -= width
    c.drawString(s, x, y, f, fill(color, a))
    return width

def label(c, s, x, y, size, color, a=1.0, sp=1.6):
    for ch in s:
        x += txt(c, ch, x, y, size, color, 'Bold', a=a) + sp

# ============================================================================
# Vektor-Handschrift
# ============================================================================
_G = {}
def G(ch):
    if ch not in _G:
        g = glyphs.get(ch)
        st = [[(p[0], p[1]) for p in s] for s in g['strokes']]
        lens = [sum(math.dist(a, b) for a, b in zip(s[:-1], s[1:])) for s in st]
        _G[ch] = dict(strokes=st, lens=lens, total=sum(lens), adv=g['adv'])
    return _G[ch]

def glyph_path(g, x, y, sz, p, slant=0.0, rot=0.0):
    """Teil-Pfad eines Zeichens (p = 0..1 Zeichenfortschritt). Gibt (Pfad, letzter Punkt)."""
    path = skia.Path(); rem = p * g['total']; last = None
    cr, sr = math.cos(rot), math.sin(rot)
    def tr(q):
        px, py = (q[0] - slant * q[1]) * sz, q[1] * sz
        return (x + px * cr - py * sr, y + px * sr + py * cr)
    for s, L in zip(g['strokes'], g['lens']):
        if rem <= 0: break
        path.moveTo(*tr(s[0])); last = tr(s[0])
        if rem >= L:
            for q in s[1:]: path.lineTo(*tr(q))
            last = tr(s[-1]); rem -= L
        else:
            for a, b in zip(s[:-1], s[1:]):
                d = math.dist(a, b)
                if rem >= d:
                    path.lineTo(*tr(b)); rem -= d; last = tr(b)
                else:
                    f = rem / d if d else 0
                    q = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
                    path.lineTo(*tr(q)); last = tr(q); rem = 0; break
            break
    return path, last

def layout_line(text, x0, y, sz, seed):
    """[(zeichen, x, y, rot, slant)] mit leichter natuerlicher Streuung."""
    rnd = np.random.RandomState(seed); out = []; x = x0
    for ch in text:
        if ch == ' ':
            x += sz * 0.22; continue
        g = G(ch)
        out.append((ch, x, y + rnd.uniform(-2.2, 2.2), rnd.uniform(-0.035, 0.035), 0.06 + rnd.uniform(-.03, .03)))
        x += g['adv'] * sz * 0.97 + rnd.uniform(-1.2, 1.2)
    return out

# Papier-Layout (Koordinaten relativ zur Papier-Oberkante links)
HW_SZ = 66
HW_BASE0, HW_LS = 112, 88
HW_X0 = 46
INK = '#0D40BF'
HW = [layout_line(l, HW_X0, HW_BASE0 + i * HW_LS, HW_SZ, 11 + i) for i, l in enumerate(LINES)]
HW_T = {}   # (zeile, index_im_text) -> Zeitpunkt
for (t_, li, ci, ch) in TYPED:
    HW_T[(li, ci)] = t_
def hw_items():
    """[(ti, ch, x, y, rot, slant, li)] fuer alle nicht-Leerzeichen."""
    res = []
    for li, line in enumerate(LINES):
        k = 0
        for ci, ch in enumerate(line):
            if ch == ' ': continue
            _, x, y, rot, sl = HW[li][k]; k += 1
            res.append((HW_T[(li, ci)], ch, x, y, rot, sl, li))
    return res
HW_ITEMS = hw_items()

def draw_hw(c, ox, oy, t, ink=INK, width=3.4, erase=None, nib=True, tscale=1.0, t_off=0.0):
    """Zeichnet die Handschrift-Zeichen mit Strich-Fortschritt (Morphing aus Tipp-Geisterschrift)."""
    pen = stroke(ink, width)
    for idx, (ti, ch, x, y, rot, sl, li) in enumerate(HW_ITEMS):
        p = ease_io((t - (ti + 0.06)) / 0.34)
        # Geisterschrift (getippte Schrift) die in Handschrift ueberblendet
        ga = 0.55 * (1 - clamp((t - ti) / 0.30)) * (1 if t >= ti else 0)
        if ga > 0.01:
            txt(c, ch, ox + x + 3, oy + y, 40, '#8A94A6', 'Medium', a=ga)
        if p <= 0: continue
        a = 1.0
        if erase is not None:
            te = erase[idx]
            a = 1 - clamp((t - te) / 0.22) if te is not None else 1.0
            if a <= 0: continue
        path, last = glyph_path(G(ch), ox + x, oy + y, HW_SZ, p, sl, rot)
        pen.setAlphaf(a)
        c.drawPath(path, pen)
        if nib and 0 < p < 1 and last:
            glow(c, last[0], last[1], 16, ink, 0.45)
            c.drawCircle(last[0], last[1], 4.2, fill(ink))

# ============================================================================
# Hintergruende
# ============================================================================
def bg_light(c, t):
    c.drawRect(skia.Rect.MakeWH(W, H), lin((0, 0), (0, H), [C('#D3E3FF'), C('#F2F7FF'), C('#E6EEFF')], [0, .45, 1]))
    glow(c, 540 + 280 * math.sin(t * .42), 560 + 120 * math.cos(t * .31), 640, '#6FA2FF', .50)
    glow(c, 190 + 200 * math.sin(t * .27 + 1), 1320 + 150 * math.cos(t * .33), 580, '#B4A3FF', .34)
    glow(c, 920 + 110 * math.cos(t * .35), 1560 + 110 * math.sin(t * .3), 520, '#7FE3FF', .38)

def bg_dark(c, t):
    c.drawRect(skia.Rect.MakeWH(W, H), lin((0, 0), (0, H), [C('#030717'), C('#071238'), C('#0A2A8A')], [0, .55, 1]))
    pl = pulse(t)
    glow(c, 540, 1000, 900 + 50 * pl, '#2F6BFF', .50 + .12 * pl)
    glow(c, 160 + 80 * math.sin(t * .5), 300, 620, '#7A5BFF', .30)
    glow(c, 940, 1650 + 60 * math.cos(t * .4), 560, '#18B6FF', .28)

# ============================================================================
# Kopfzeile (Headline) mit Feder-Animation je Wort
# ============================================================================
DARK, BLUE = '#0B1020', '#2563FF'

def headline(c, t, t0, lines, t1=None, size=100, y0=292, lh=108):
    for li, line in enumerate(lines):
        widths = [tw(s, size, 'ExtraBold', True) for s, _ in line]
        x = 540 - sum(widths) / 2
        for wi, ((s, col), wd) in enumerate(zip(line, widths)):
            d = (li * 2 + wi) * 0.07
            e = spring(t - t0 - d, 250, 22)
            a = clamp((t - t0 - d) / 0.12)
            yo = 0
            if t1 is not None:
                ex = ease_in((t - t1) / 0.28); a *= (1 - ex); yo = -ex * 46
            if a > 0:
                f = font('ExtraBold', size, True)
                p = fill(col, a)
                c.drawString(s, x, y0 + li * lh + (1 - e) * 70 + yo, f, p)
            x += wd

# ============================================================================
# Geraete
# ============================================================================
PHONE = dict(w=580, h=1190, r=96, bz=14, island=True)
IPAD = dict(w=760, h=1060, r=54, bz=17, island=False)

def device(c, spec, cx, cy, sc, rot, screen_fn, t):
    w, h, r, bz = spec['w'], spec['h'], spec['r'], spec['bz']
    c.save(); c.translate(cx, cy); c.rotate(rot); c.scale(sc, sc); c.translate(-w / 2, -h / 2)
    shadow(c, 8, 10, w - 16, h - 16, r, blur=42, dy=40, a=.34)
    rr(c, 0, 0, w, h, r, lin((0, 0), (w, h), [C('#3A3D46'), C('#15161A'), C('#2B2D34')]))
    rr(c, 1.5, 1.5, w - 3, h - 3, r - 1.5, stroke('#6B6F7C', 2.2, .75))
    c.save(); c.translate(bz, bz)
    sw, sh = w - 2 * bz, h - 2 * bz
    c.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeWH(sw, sh), r - bz, r - bz), True)
    screen_fn(c, sw, sh, t)
    # Glas-Reflexion
    c.drawRect(skia.Rect.MakeWH(sw, sh), lin((0, 0), (sw, sh * .6), [C('#FFFFFF', .10), C('#FFFFFF', 0)]))
    c.restore()
    if spec['island']:
        rr(c, w / 2 - 64, bz + 14, 128, 38, 19, fill('#040405'))
    c.restore()

def status_bar(c, w, col='#111111'):
    txt(c, '9:41', 46, 52, 21, col, 'SemiBold')
    rr(c, w - 92, 35, 40, 19, 5.5, stroke(col, 1.6, .45))
    rr(c, w - 89.5, 37.5, 29, 14, 3.5, fill(col))
    for i in range(4):
        rr(c, w - 150 + i * 9, 51 - (6 + i * 3.4), 6, 6 + i * 3.4, 1.6, fill(col))

# ============================================================================
# Tastatur
# ============================================================================
KB_ROWS = ["qwertzuiopü", "asdfghjklöä", "yxcvbnm"]

def key_rects(w, y0):
    """Tasten-Rechtecke: dict zeichen -> (x,y,w,h)."""
    out = {}; gap = 6; m = 5
    kw = (w - 2 * m - 10 * gap) / 11; kh = 54
    for ri, row in enumerate(KB_ROWS):
        n = len(row); total = n * kw + (n - 1) * gap
        if ri == 2: x0 = m + kw * 1.5 + gap
        else: x0 = (w - total) / 2
        for i, ch in enumerate(row):
            out[ch] = (x0 + i * (kw + gap), y0 + 12 + ri * (kh + 11), kw, kh)
    yb = y0 + 12 + 3 * (kh + 11)
    out[' '] = (m + kw * 2.6 + gap * 2, yb, w - 2 * m - kw * 5.2 - gap * 4, kh)
    out['123'] = (m, yb, kw * 2.4, kh)
    out['ret'] = (w - m - kw * 2.4, yb, kw * 2.4, kh)
    return out

def keyboard(c, w, y0, t):
    kh_total = 342
    rr(c, 0, y0, w, kh_total + 80, 0, fill('#D2D5DC'))
    keys = key_rects(w, y0)
    pressed = {}
    for (ti, li, ci, ch) in TYPED:
        if 0 <= t - ti < 0.14:
            k = ch.lower() if ch.lower() in keys else (' ' if ch == ' ' else '123')
            pressed[k] = (ch, t - ti)
    for k, (x, y, kw, kh) in keys.items():
        dn = k in pressed
        rr(c, x, y + 2, kw, kh, 8, fill('#8E929C', .55))
        rr(c, x, y, kw, kh, 8, fill('#A9ADB8' if dn else ('#FFFFFF' if k not in ('123', 'ret') else '#B5B9C4')))
        lab = {'123': '123', 'ret': 'Return', ' ': 'Leerzeichen'}.get(k, k)
        txt(c, lab, x + kw / 2, y + kh / 2 + (8 if len(lab) == 1 else 6), 27 if len(lab) == 1 else 17, '#111', 'Regular', al='c')
    # Shift / Backspace
    x, y, kw, kh = keys['y']
    rr(c, 5, y, kw * 1.5, kh, 8, fill('#B5B9C4')); rr(c, w - 5 - kw * 1.5, y, kw * 1.5, kh, 8, fill('#B5B9C4'))
    # Popup
    for k, (ch, dt) in pressed.items():
        x, y, kw, kh = keys[k]
        s = ease_out(dt / 0.05)
        pw, ph = kw * 1.35, kh * 1.55
        c.save(); c.translate(x + kw / 2, y); c.scale(1, s)
        shadow(c, -pw / 2, -ph - 8, pw, ph, 12, blur=8, dy=4, a=.3, color='#000000')
        rr(c, -pw / 2, -ph - 8, pw, ph, 12, fill('#FFFFFF'))
        txt(c, ch if ch != ' ' else '', 0, -ph / 2 + 12, 42, '#111', 'Regular', al='c')
        c.restore()

# ============================================================================
# Schreib-Bildschirm (iPhone) – Tippen, Handschrift-Morphing, Papier, Export
# ============================================================================
PX, PY, PW = 16, 312, 520

def kb_factor(t):
    if t < T_KB_OUT:
        return clamp(spring(t - T_KB_IN, 230, 27), 0, 1.0)
    return clamp(1 - ease_io((t - T_KB_OUT) / 0.5))

def ctrl_factor(t):
    return ease_out((t - T_KB_OUT - 0.15) / 0.55)

def paper(c, t, ox, oy, pw, ph, grid_a, ink=INK, erase=None, nib=True, ruled_dy=16):
    c.save()
    c.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(ox, oy, pw, ph), 18, 18), True)
    c.drawRect(skia.Rect.MakeXYWH(ox, oy, pw, ph), fill('#FFFFFF'))
    la = 1 - grid_a
    if la > 0:
        y = oy + HW_BASE0 + ruled_dy - HW_LS * 1
        while y < oy + ph:
            if y > oy + 20: c.drawLine(ox + 10, y, ox + pw - 10, y, stroke('#8FA3C8', 1.3, .42 * la))
            y += HW_LS
        c.drawLine(ox + 38, oy, ox + 38, oy + ph, stroke('#F29B9B', 1.6, .8 * la))
    if grid_a > 0:
        st = 30.0; x = ox + 4
        while x < ox + pw:
            c.drawLine(x, oy, x, oy + ph, stroke('#9DB8E8', 1.0, .5 * grid_a)); x += st
        y = oy + 4
        while y < oy + ph:
            c.drawLine(ox, y, ox + pw, y, stroke('#9DB8E8', 1.0, .5 * grid_a)); y += st
    draw_hw(c, ox, oy, t, ink, erase=erase, nib=nib)
    c.restore()

def finger(c, x, y, a, press=0.0):
    glow(c, x, y, 54, '#0B1020', .12 * a)
    c.drawCircle(x, y, 30 - 6 * press, fill('#FFFFFF', .55 * a))
    c.drawCircle(x, y, 30 - 6 * press, stroke('#0B1020', 3, .35 * a))

def screen_write(c, w, h, t):
    c.drawRect(skia.Rect.MakeWH(w, h), fill('#F4F1EA'))
    status_bar(c, w)
    # Kopfzeile
    rr(c, 22, 66, 38, 38, 11, fill('#16161A')); txt(c, 'N', 41, 94, 25, '#FFFFFF', 'BoldItalic', al='c')
    txt(c, 'NibType', 72, 95, 27, '#16161A', 'Bold')
    rr(c, w - 154, 68, 132, 34, 17, fill('#1E40AF')); txt(c, '.goodnotes', w - 88, 91, 16, '#FFF', 'SemiBold', al='c')

    kb = kb_factor(t); ctrl = ctrl_factor(t)
    # Eingabe-Karte
    rr(c, 16, 126, PW, 172, 18, fill('#FFFFFF')); rr(c, 16, 126, PW, 172, 18, stroke('#DFD9CC', 1.3))
    label(c, 'TASTATURTEXT', 34, 154, 12.5, '#68635A')
    rr(c, w - 176, 138, 142, 28, 14, fill('#DCFCE7')); txt(c, 'Eigene Schrift', w - 105, 158, 14, '#15803D', 'SemiBold', al='c')
    lines = [''] * 3; last_t = -9; cur = 0
    for (ti, li, ci, ch) in TYPED:
        if ti <= t: lines[li] += ch; last_t = ti; cur = li
    for i, s in enumerate(lines):
        txt(c, s, 34, 202 + i * 38, 27, '#16161A', 'Medium')
    if t < T_KB_OUT + 0.4 and (t - last_t < 0.25 or int(t * 2.2) % 2 == 0):
        cx = 34 + tw(lines[cur], 27, 'Medium') + 2
        rr(c, cx, 180 + cur * 38, 3, 30, 1.5, fill('#2563FF'))

    # Papier
    grid_a = ease_io((t - T_GRID_TAP) / 0.45)
    ph = 490 + 60 * ctrl
    shadow(c, PX, PY, PW, ph, 18, blur=14, dy=8, a=.14)
    paper(c, t, PX, PY, PW, ph, grid_a)

    # Tastatur
    if kb > 0.001:
        y0 = h - 342 * kb + 0
        keyboard(c, w, y0, t)
    # Steuerung
    if ctrl > 0.001:
        oy = (1 - ctrl) * 320
        py = 880 + oy
        rr(c, 16, py, PW, 142, 18, fill('#FFFFFF')); rr(c, 16, py, PW, 142, 18, stroke('#DFD9CC', 1.3))
        label(c, 'LINIERUNG', 34, py + 30, 12.5, '#68635A')
        chips = [('Liniert', 34), ('Kariert', 152), ('Punktiert', 270)]
        for name, cx in chips:
            on = (name == 'Kariert') == (grid_a > .5)
            cw = 106
            rr(c, cx, py + 42, cw, 38, 19, fill('#1E40AF' if on else '#F4F1EA'))
            txt(c, name, cx + cw / 2, py + 67, 16, '#FFF' if on else '#16161A', 'SemiBold', al='c')
        label(c, 'TINTE', 34, py + 108, 12.5, '#68635A')
        for i, col in enumerate(['#0D40BF', '#16161A', '#B91C1C', '#15803D']):
            c.drawCircle(118 + i * 40, py + 104, 12.5, fill(col))
        c.drawCircle(118, py + 104, 17, stroke('#16161A', 2))
        # Export-Button
        by = 1036 + oy
        exp_p = ease_out(1 - abs(t - T_EXPORT_TAP - 0.05) / 0.12) if abs(t - T_EXPORT_TAP - .05) < .12 else 0
        bw = PW - 20 * exp_p
        rr(c, 16 + 10 * exp_p, by, bw, 68, 34, lin((0, by), (0, by + 68), [C('#2E5BFF'), C('#1E40AF')]))
        txt(c, 'Nach GoodNotes exportieren', w / 2, by + 43, 22, '#FFF', 'Bold', al='c')
    # Home-Indikator
    rr(c, w / 2 - 74, h - 18, 148, 6, 3, fill('#16161A', .85 if kb < .5 else 0.0))

    # Finger-Tipp auf "Kariert"
    ft = t - (T_GRID_TAP - 0.55)
    if 0 < ft < 1.0:
        a = clamp(ft / 0.2) * (1 - clamp((ft - .75) / .25))
        x = lerp(380, 205, ease_out(ft / 0.5)); y = lerp(1160, 880 + 61 + (1 - ctrl_factor(t)) * 320, ease_out(ft / 0.5))
        finger(c, x, y, a, press=1.0 if 0.5 < ft < 0.62 else 0)
    # Finger-Tipp auf Export
    fe = t - (T_EXPORT_TAP - 0.5)
    if t > S3 - 0.2 and 0 < fe < 0.95:
        a = clamp(fe / 0.2) * (1 - clamp((fe - .7) / .25))
        finger(c, lerp(430, 276, ease_out(fe / .5)), lerp(1180, 1070, ease_out(fe / .5)), a, press=1.0 if .5 < fe < .62 else 0)

    # Export-Sheet
    if t > T_SHEET_IN - 0.05:
        screen_export(c, w, h, t)
    if t > T_NB - 0.05:
        screen_notebook(c, w, h, t)

def screen_export(c, w, h, t):
    e = spring(t - T_SHEET_IN, 200, 24)
    done = t >= T_PROG1
    gone = ease_in((t - T_NB) / 0.25)
    sy = h - 372 * e + gone * 400
    c.drawRect(skia.Rect.MakeWH(w, h), fill('#0B1020', .32 * clamp(e) * (1 - gone)))
    rr(c, 10, sy, w - 20, 410, 34, fill('#FFFFFF'))
    rr(c, w / 2 - 36, sy + 12, 72, 5, 2.5, fill('#C9CCD6'))
    # Datei-Icon
    rr(c, 36, sy + 46, 84, 100, 18, lin((0, sy + 46), (0, sy + 146), [C('#3B6BFF'), C('#1E40AF')]))
    txt(c, '.gn', 78, sy + 108, 30, '#FFF', 'ExtraBold', al='c')
    txt(c, 'NibType_Notiz.goodnotes', 138, sy + 84, 25, '#16161A', 'Bold')
    txt(c, 'Echte Vektor-Striche · Schema v24 · lokal', 138, sy + 118, 16, '#68635A', 'Medium')
    # Fortschritt
    pg = ease_io((t - T_PROG0) / (T_PROG1 - T_PROG0))
    rr(c, 36, sy + 178, w - 72, 12, 6, fill('#E7E9F0'))
    rr(c, 36, sy + 178, max(12, (w - 72) * pg), 12, 6, fill('#15803D' if done else '#2563FF'))
    txt(c, 'Fertig – nichts wurde hochgeladen' if done else 'Wird im Browser erstellt …', 36, sy + 226, 18,
        '#15803D' if done else '#68635A', 'SemiBold')
    bp = spring(t - T_PROG1, 260, 18) if done else 0
    rr(c, 36, sy + 260, w - 72, 74 * (0.6 + 0.4 * min(bp, 1.1)), 37, fill('#15803D' if done else '#C9D6FF'))
    txt(c, '✓ Fertig' if False else ('In GoodNotes öffnen' if done else 'Bitte warten …'), w / 2, sy + 306, 22,
        '#FFFFFF' if done else '#5A6FB0', 'Bold', al='c')

# ---------------------------------------------------------------------------
# Notizbuch (generisch, ohne fremdes Branding) + schrittweises Radieren
# ---------------------------------------------------------------------------
NBX, NBY = 18, 186
def eraser_pos(te):
    """Radierer-Position (Notizbuch-Koordinaten) zur Zeit te seit Radier-Start."""
    y2 = NBY + HW_BASE0 + 2 * HW_LS - 22; y1 = NBY + HW_BASE0 + 1 * HW_LS - 22
    if te < 0.35:   # einfliegen
        u = ease_out(te / .35); return (lerp(500, 360, u), lerp(y2 + 130, y2, u))
    if te < 1.25:   # Zeile 3 von rechts nach links
        u = (te - .35) / .9; return (lerp(360, NBX + 20, ease_io(u)), y2 + 8 * math.sin(u * 18))
    if te < 1.5:    # hoch
        u = ease_io((te - 1.25) / .25); return (lerp(NBX + 20, NBX + 40, u), lerp(y2, y1, u))
    if te < 2.35:   # Zeile 2 von links nach rechts
        u = (te - 1.5) / .85; return (lerp(NBX + 40, 400, ease_io(u)), y1 + 8 * math.sin(u * 18))
    u = ease_in((te - 2.35) / .4); return (lerp(400, 640, u), y1 - u * 50)

def _erase_times():
    pts = []
    for (ti, ch, x, y, rot, sl, li) in HW_ITEMS:
        g = G(ch); P = []
        for s in g['strokes']:
            for q in s: P.append((NBX + x + q[0] * HW_SZ, NBY + y + q[1] * HW_SZ))
        pts.append(np.array(P))
    ts = np.arange(0, 2.8, 1 / 120.0)
    path = np.array([eraser_pos(t_) for t_ in ts])
    out = []
    for P, (ti, ch, x, y, rot, sl, li) in zip(pts, HW_ITEMS):
        if li == 0 or len(P) == 0:
            out.append(None); continue
        d = np.hypot(path[:, None, 0] - P[None, :, 0], path[:, None, 1] - P[None, :, 1]).min(axis=1)
        hit = np.nonzero(d < 34)[0]
        out.append(T_ERASE0 + ts[hit[0]] if len(hit) else None)
    return out
ERASE_T = _erase_times()

def eraser_icon(c, x, y, rot=-0.35):
    c.save(); c.translate(x, y); c.rotate(math.degrees(rot))
    shadow(c, -38, -24, 76, 48, 14, blur=10, dy=8, a=.35, color='#000')
    rr(c, -38, -24, 76, 48, 14, fill('#F472B6'))
    rr(c, -38, -24, 30, 48, 14, fill('#FFFFFF')); rr(c, -22, -24, 14, 48, 0, fill('#FFFFFF'))
    rr(c, -38, -24, 76, 48, 14, stroke('#BE185D', 2, .55))
    c.restore()

def screen_notebook(c, w, h, t):
    u = ease_out((t - T_NB) / 0.45)
    c.save()
    c.translate(w / 2, h / 2); c.scale(lerp(.9, 1, u), lerp(.9, 1, u)); c.translate(-w / 2, -h / 2)
    c.saveLayerAlpha(None, int(255 * u))
    c.drawRect(skia.Rect.MakeWH(w, h), fill('#E9E9EF'))
    status_bar(c, w)
    # Werkzeugleiste (Titel oben, Werkzeuge darunter)
    rr(c, 0, 58, w, 100, 0, fill('#F8F8FB')); c.drawLine(0, 158, w, 158, stroke('#D5D6DE', 1.2))
    txt(c, '‹', 26, 100, 38, '#2563FF', 'Regular'); txt(c, 'NibType_Notiz', w / 2, 92, 21, '#16161A', 'SemiBold', al='c')
    er_on = t > T_ERASE0 - 0.25
    tools = ['pen', 'high', 'eraser', 'lasso']
    for i, tl in enumerate(tools):
        cx = w / 2 - 105 + i * 70
        on = (tl == 'eraser') == er_on
        if on: rr(c, cx - 26, 106, 52, 42, 12, fill('#DCE6FF'))
        if tl == 'pen':
            rr(c, cx - 5, 112, 10, 30, 3, fill('#16161A' if not er_on else '#8A8D99'))
        elif tl == 'high':
            rr(c, cx - 8, 116, 16, 24, 3, fill('#FBBF24', 1 if not er_on else .6))
        elif tl == 'eraser':
            rr(c, cx - 14, 120, 28, 20, 6, fill('#F472B6' if er_on else '#9CA0AE'))
        else:
            c.drawOval(skia.Rect.MakeXYWH(cx - 14, 118, 28, 24), stroke('#8A8D99', 2.4))
    # Seite
    pw = w - 2 * NBX; ph = 880
    shadow(c, NBX, NBY, pw, ph, 6, blur=14, dy=6, a=.2, color='#000')
    c.save(); c.clipRect(skia.Rect.MakeXYWH(NBX, NBY, pw, ph))
    c.drawRect(skia.Rect.MakeXYWH(NBX, NBY, pw, ph), fill('#FFFFFF'))
    x = NBX + 4
    while x < NBX + pw:
        c.drawLine(x, NBY, x, NBY + ph, stroke('#9DB8E8', 1.0, .5)); x += 30
    y = NBY + 4
    while y < NBY + ph:
        c.drawLine(NBX, y, NBX + pw, y, stroke('#9DB8E8', 1.0, .5)); y += 30
    draw_hw(c, NBX, NBY, t, erase=ERASE_T, nib=False)
    c.restore()
    # Radierer
    if t > T_ERASE0 - 0.2:
        ex, ey = eraser_pos(max(0, t - T_ERASE0))
        eraser_icon(c, ex, ey)
    # Hinweis-Chip
    rr(c, w / 2 - 148, h - 78, 296, 44, 22, fill('#16161A', .88))
    txt(c, 'Echte Vektor-Striche · radierbar', w / 2, h - 49, 17, '#FFFFFF', 'SemiBold', al='c')
    c.restore(); c.restore()

# ============================================================================
# iPad-Bildschirm: Vorlage ausfuellen -> Scan -> Vektorisieren
# ============================================================================
CHARSET = [ch for ch in __import__('json').load(open(os.path.join(HERE, 'assets', 'strokes.json')))['charset']]
TW, TH = 1654, 2339
K0 = 0.40
GX, GY, GW, GH, COLS, ROWS, HDR = 120, 240, 1414, 1950, 9, 10, 34
MARK = [(80, 80), (1574, 80), (1574, 2259), (80, 2259)]

def _cell_variation():
    rnd = np.random.RandomState(5)
    return [(rnd.uniform(-.05, .05), rnd.uniform(-.03, .03), rnd.uniform(-.05, .05)) for _ in CHARSET]
CELLV = _cell_variation()

# Lupe: echte Daten aus der Vektorisierung eines Zeichens
def _scan_images(ch='g'):
    from skimage.morphology import binary_dilation, disk
    from skimage.filters import gaussian
    img, sk = glyphs.scan_demo(ch)
    ys, xs = np.nonzero(img); pad = 10
    y0, y1, x0, x1 = ys.min() - pad, ys.max() + pad, xs.min() - pad, xs.max() + pad
    crop = img[y0:y1, x0:x1].astype(float); skc = sk[y0:y1, x0:x1]
    soft = gaussian(crop, 1.4)
    rng = np.random.RandomState(2)
    soft = np.clip(soft + rng.normal(0, .08, soft.shape) * (soft > .02), 0, 1)
    raw = np.zeros(crop.shape + (4,), np.uint8); raw[..., 0] = 203; raw[..., 1] = 213; raw[..., 2] = 225
    raw[..., 3] = (soft * 255).astype(np.uint8)
    dk = binary_dilation(skc, disk(2))
    sko = np.zeros(crop.shape + (4,), np.uint8); sko[..., 0] = 34; sko[..., 1] = 211; sko[..., 2] = 238
    sko[..., 3] = (dk * 255).astype(np.uint8)
    mk = lambda a: skia.Image.fromarray(np.ascontiguousarray(a), colorType=skia.kRGBA_8888_ColorType,
                                         alphaType=skia.kUnpremul_AlphaType)
    g = glyphs.get(ch)
    vec = [[((q[0] * glyphs.R + glyphs.PAD - x0), (q[1] * glyphs.R + glyphs.BASE - y0)) for q in s] for s in g['strokes']]
    return mk(raw), mk(sko), vec, crop.shape
_SCAN = None
def scan_images():
    global _SCAN
    if _SCAN is None: _SCAN = _scan_images('g')
    return _SCAN

def cell_geom(idx):
    col, row = idx % COLS, idx // COLS
    cw, chh = GW / COLS, GH / ROWS
    return GX + col * cw, GY + row * chh, cw, chh, row, col

def pencil(c, x, y, a=1.0):
    c.save(); c.translate(x, y); c.rotate(32)
    shadow(c, -8, -230, 16, 224, 8, blur=7, dy=10, a=.3, color='#000')
    rr(c, -8, -230, 16, 214, 6, lin((-8, 0), (8, 0), [C('#F4F5F8'), C('#FFFFFF'), C('#D5D8E0')]))
    p = skia.Path(); p.moveTo(-8, -16); p.lineTo(8, -16); p.lineTo(0, 4); p.close()
    c.drawPath(p, fill('#2A2D36'))
    rr(c, -8, -200, 16, 9, 3, fill('#BFC3CE'))
    c.restore()

def screen_tpl(c, w, h, t):
    c.drawRect(skia.Rect.MakeWH(w, h), lin((0, 0), (0, h), [C('#ECEDF2'), C('#DADCE5')]))
    status_bar(c, w, '#111')
    txt(c, 'NibType_Vorlage.png', w / 2, 90, 18, '#4B4F5C', 'SemiBold', al='c')
    shr = ease_io((t - T_SHRINK) / 0.55)
    f = lerp(1.0, 0.70, shr)
    c.save(); c.translate(w / 2, 112); c.scale(f, f); c.translate(-w / 2, -112)
    x0 = (w - TW * K0) / 2; y0 = 112
    S = lambda tx, ty: (x0 + tx * K0, y0 + ty * K0)
    shadow(c, x0, y0, TW * K0, TH * K0, 6, blur=18, dy=8, a=.28, color='#000')
    rr(c, x0, y0, TW * K0, TH * K0, 4, fill('#FFFFFF'))
    # Marker
    for (mx, my) in MARK:
        sx, sy = S(mx, my)
        c.drawRect(skia.Rect.MakeXYWH(sx - 9.6, sy - 9.6, 19.2, 19.2), fill('#000'))
        c.drawRect(skia.Rect.MakeXYWH(sx - 5.6, sy - 5.6, 11.2, 11.2), fill('#FFF'))
        c.drawRect(skia.Rect.MakeXYWH(sx - 2.4, sy - 2.4, 4.8, 4.8), fill('#000'))
    sx, sy = S(140, 118); txt(c, 'NibType — Handschrift-Vorlage', sx, sy, 16, '#16161A', 'Bold')
    # Scan-Linie in Blatt-Koordinaten
    sc_u = clamp((t - T_SCAN0) / (T_SCAN1 - T_SCAN0))
    scan_y = (sc_u * TH) if t >= T_SCAN0 else -9999
    done_cnt = 0
    for idx, ch in enumerate(CHARSET):
        cx, cy, cw, chh, row, col = cell_geom(idx)
        sx, sy = S(cx, cy)
        wcell, hcell = cw * K0, chh * K0
        c.drawRect(skia.Rect.MakeXYWH(sx, sy, wcell, HDR * K0), fill('#F1F5F9'))
        txt(c, ch, sx + wcell / 2, sy + HDR * K0 - 3.2, 10, '#334155', 'Bold', al='c')
        c.drawRect(skia.Rect.MakeXYWH(sx, sy, wcell, hcell), stroke('#CBD5E1', 1.0))
        by = sy + HDR * K0 + (chh - HDR) * K0 * 0.75
        c.drawLine(sx + 3, by, sx + wcell - 3, by, stroke('#93C5FD', 0.9))
        ts = FILL0 + row * ROW_DT + col * 0.022
        p = ease_io((t - ts) / 0.16)
        scanned = (cy + chh / 2) < scan_y
        if scanned: done_cnt += 1
        if scanned:
            fa = 1 - clamp(((scan_y - (cy + chh / 2)) / TH) / 0.12)
            c.drawRect(skia.Rect.MakeXYWH(sx, sy, wcell, hcell), fill('#22D3EE', .20 * fa))
        if p > 0:
            dx, dy, ds = CELLV[idx]
            sz = hcell * 0.52
            path, last = glyph_path(G(ch), sx + wcell * (0.2 + dx), by + dy * hcell, sz * (1 + ds), p)
            c.drawPath(path, stroke(INK if not scanned else '#1E40AF', 1.9, 1.0 if not scanned else .5))
            if scanned:
                path2, _ = glyph_path(G(ch), sx + wcell * (0.2 + dx), by + dy * hcell, sz * (1 + ds), 1.0)
                c.drawPath(path2, stroke('#22D3EE', 1.0, .95))
                for s_ in G(ch)['strokes']:
                    for q in s_[::7]:
                        c.drawCircle(sx + wcell * (0.2 + dx) + q[0] * sz * (1 + ds), by + dy * hcell + q[1] * sz * (1 + ds), 1.2, fill('#FFFFFF'))
    # Scan-Balken
    if T_SCAN0 <= t <= T_SCAN1 + 0.05:
        sx, sy = S(0, scan_y)
        c.drawRect(skia.Rect.MakeXYWH(x0, sy - 46, TW * K0, 46), lin((0, sy - 46), (0, sy), [C('#22D3EE', 0), C('#22D3EE', .55)]))
        c.drawLine(x0, sy, x0 + TW * K0, sy, stroke('#A5F3FC', 3.2))
    # Eck-Klammern
    if t >= T_BRACKET:
        e = spring(t - T_BRACKET, 230, 20); fade = 1 - clamp((t - T_SCAN1) / 0.4)
        for i, (mx, my) in enumerate(MARK):
            sx, sy = S(mx, my)
            dxs, dys = (-1 if i in (0, 3) else 1), (-1 if i in (0, 1) else 1)
            o = (1 - e) * 46 + 20; L = 22
            p = skia.Path()
            p.moveTo(sx + dxs * o, sy + dys * (o - L)); p.lineTo(sx + dxs * o, sy + dys * o); p.lineTo(sx + dxs * (o - L), sy + dys * o)
            c.drawPath(p, stroke('#22D3EE', 4.2, fade))
    c.restore()
    # Stift (Zeitraffer)
    if FILL0 - 0.1 <= t <= T_FILL_END + 0.25:
        r_ = int(clamp((t - FILL0) / ROW_DT, 0, 9.999)); u = clamp((t - FILL0 - r_ * ROW_DT) / ROW_DT)
        cx, cy, cw, chh, row, col = cell_geom(r_ * COLS)
        px, py = S(cx + cw * (0.3 + 8 * u), cy + HDR + (chh - HDR) * 0.65)
        a = clamp((t - FILL0 + 0.1) / 0.15) * (1 - clamp((t - T_FILL_END) / 0.25))
        c.save(); c.saveLayerAlpha(None, int(255 * a)); pencil(c, px, py); c.restore(); c.restore()
        rr(c, 26, h - 70, 150, 36, 18, fill('#16161A', .85)); txt(c, 'Zeitraffer ×8', 101, h - 46, 15, '#FFF', 'SemiBold', al='c')
    # Lupe / Scan-Karte
    if t >= T_SHRINK:
        e = spring(t - T_SHRINK, 190, 23)
        cy0 = h - 292 * e + 20
        shadow(c, 24, cy0, w - 48, 262, 28, blur=24, dy=12, a=.4, color='#000')
        rr(c, 24, cy0, w - 48, 262, 28, fill('#0B1226'))
        rr(c, 24, cy0, w - 48, 262, 28, stroke('#22D3EE', 1.6, .55))
        raw, sk, vec, shp = scan_images()
        ph_, pw_ = shp
        sc = 150 / max(ph_, pw_)
        panels = [('Foto', T_SHRINK + .15), ('Skelett', T_SCAN0 + .2), ('Vektor', T_SCAN0 + .75)]
        pxs = [48, 48 + 215, 48 + 430]
        for (name, ts_), px in zip(panels, pxs):
            a = ease_out((t - ts_) / 0.3)
            rr(c, px, cy0 + 22, 190, 172, 16, fill('#111B3A', a))
            txt(c, name, px + 95, cy0 + 212, 15, '#7DD3FC', 'Bold', al='c', a=a)
            if a <= 0: continue
            ox_, oy_ = px + 95 - pw_ * sc / 2, cy0 + 30 + (150 - ph_ * sc) / 2
            dst = skia.Rect.MakeXYWH(ox_, oy_, pw_ * sc, ph_ * sc)
            src = skia.Rect.MakeWH(pw_, ph_)
            pp = skia.Paint(AntiAlias=True); pp.setAlphaf(a)
            if name == 'Foto':
                c.drawImageRect(raw, src, dst, skia.SamplingOptions(skia.FilterMode.kLinear), pp)
            elif name == 'Skelett':
                c.drawImageRect(raw, src, dst, skia.SamplingOptions(skia.FilterMode.kLinear), pp)
                c.drawImageRect(sk, src, dst, skia.SamplingOptions(skia.FilterMode.kNearest), pp)
            else:
                path = skia.Path()
                for s_ in vec:
                    path.moveTo(ox_ + s_[0][0] * sc, oy_ + s_[0][1] * sc)
                    for q in s_[1:]: path.lineTo(ox_ + q[0] * sc, oy_ + q[1] * sc)
                c.drawPath(path, stroke('#FFFFFF', 3.4, a))
                for s_ in vec:
                    for q in s_[::6]: c.drawCircle(ox_ + q[0] * sc, oy_ + q[1] * sc, 3.2, fill('#22D3EE', a))
        for ax in (pxs[1] - 22, pxs[2] - 22):
            txt(c, '→', ax, cy0 + 118, 30, '#38BDF8', 'Bold', al='c')
        # Zaehler + Balken
        cnt = min(len(CHARSET), done_cnt) if t < T_SCAN_DONE else len(CHARSET)
        bx = 48; bw = w - 96
        rr(c, bx, cy0 + 232, bw, 9, 4.5, fill('#1E2A55'))
        rr(c, bx, cy0 + 232, max(9, bw * cnt / len(CHARSET)), 9, 4.5, fill('#22D3EE' if cnt < len(CHARSET) else '#34D399'))
        if t >= T_BRACKET:
            msg = ('✓ 4 Eck-Marker erkannt' if t < T_SCAN0 else
                   (f'Vektorisiere … {cnt} / {len(CHARSET)} Zeichen' if t < T_SCAN_DONE else f'✓ {len(CHARSET)} Zeichen vektorisiert – lokal im Browser'))
            col = '#34D399' if (t >= T_SCAN_DONE or t < T_SCAN0) else '#E0F2FE'
            # Status-Pille ueber dem Blatt
            pa = ease_out((t - T_BRACKET) / .25)
            pw2 = tw(msg, 19, 'Bold') + 44
            rr(c, w / 2 - pw2 / 2, cy0 - 56, pw2, 40, 20, fill('#0B1226', .92 * pa))
            txt(c, msg, w / 2, cy0 - 29, 19, col, 'Bold', al='c', a=pa)

# ============================================================================
# Hook (dunkel) und CTA (dunkel)
# ============================================================================
def hook(c, t):
    bg_dark(c, t)
    lead = B(5) - t
    sc = 1 + 0.05 * ease_in(1 - lead / 1.0) if lead < 1.0 else 1
    c.save(); c.translate(540, 960); c.scale(sc, sc); c.translate(-540, -960)
    # "Tippen." – getippt
    word = 'Tippen.'
    n = int(clamp((t - 0.25) / 0.075 + 0.0, 0, len(word)))
    f = font('ExtraBold', 170, True)
    full = f.measureText(word)
    shown = word[:n]
    x = 540 - full / 2
    a = clamp((t - .2) / .1)
    c.drawString(shown, x, 800, f, fill('#FFFFFF', a))
    if t < 2.0 or int(t * 2.2) % 2 == 0:
        cx = x + f.measureText(shown) + 8
        rr(c, cx, 680, 10, 140, 5, fill('#3B82F6', a))
    # Mittelzeile
    a2 = ease_out((t - B(2)) / 0.4)
    if a2 > 0:
        txt(c, '… und es sieht aus wie', 540, 975 + (1 - a2) * 30, 66, '#FFFFFF', 'SemiBold', al='c', a=.82 * a2, disp=True)
    # Handschrift per Strichen schreiben
    for li, (word_, sz, y, t0, t1) in enumerate([('deine', 240, 1290, 1.85, 2.65), ('Handschrift.', 196, 1540, 2.50, 3.40)]):
        L = 0; items = []; x_ = 0
        for ch in word_:
            g = G(ch); items.append((ch, x_)); x_ += g['adv'] * sz * 0.97
        total = x_; x0 = 540 - total / 2
        prog = clamp((t - t0) / (t1 - t0)) * len(items)
        for k, (ch, xo) in enumerate(items):
            p = clamp(prog - k)
            if p <= 0: continue
            path, last = glyph_path(G(ch), x0 + xo, y, sz, p, 0.06)
            gp = skia.Paint(AntiAlias=True, Color=C('#60A5FA', .55), Style=skia.Paint.kStroke_Style, StrokeWidth=20,
                            StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
            gp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14))
            c.drawPath(path, gp)
            c.drawPath(path, stroke('#A9CBFF', 10))
            if 0 < p < 1 and last: c.drawCircle(last[0], last[1], 9, fill('#FFFFFF'))
    c.restore()

def logo(c, cx, cy, s, t):
    c.save(); c.translate(cx, cy); c.scale(s, s)
    shadow(c, -80, -80, 160, 160, 42, blur=22, dy=14, a=.5, color='#000')
    rr(c, -80, -80, 160, 160, 42, lin((0, -80), (0, 80), [C('#FFFFFF'), C('#DCE6FF')]))
    txt(c, 'N', 0, 36, 112, '#16161A', 'ExtraBoldItalic', al='c', disp=True)
    c.restore()

CARDS = [
    ('#34D399', '100 % Free & Open Source', 'Kostenlos · Code auf GitHub · kein Abo'),
    ('#22D3EE', '100 % Client-Side', 'Alles läuft lokal in deinem Browser · keine API-Keys'),
    ('#60A5FA', 'Pro-Tipp: Vorlage am iPad ausfüllen', 'Mit dem Apple Pencil – oder ausdrucken & fotografieren'),
    ('#FBBF24', 'Noch in Arbeit (WIP)', 'Wird laufend verbessert · Feedback willkommen'),
]

def cta(c, t):
    tl = t - S4
    # Logo + Titel
    e = spring(tl - 0.05, 150, 15)
    logo(c, 540, 262, (0.5 + 0.5 * e) * (1 + .025 * pulse(t)), t)
    a = clamp((tl - .12) / .25)
    txt(c, 'NibType', 540, 502 + (1 - ease_out(tl / .5)) * 30, 124, '#FFFFFF', 'ExtraBold', al='c', a=a, disp=True)
    txt(c, 'Tastatur → deine Handschrift', 540, 574, 40, '#BFD4FF', 'Medium', al='c', a=a)
    for i, ((col, title, sub), t0) in enumerate(zip(CARDS, T_CARDS)):
        e = spring(t - t0, 210, 17)
        if e <= 0.001: continue
        y = 650 + i * 154
        c.save(); c.translate(540, y + 64); s = lerp(.86, 1, min(e, 1.2)); c.scale(s, s); c.translate(-540, -(y + 64))
        c.saveLayerAlpha(None, int(255 * clamp(e * 1.4)))
        shadow(c, 90, y + (1 - min(e, 1)) * 40, 900, 128, 28, blur=22, dy=12, a=.35, color='#000')
        yy = y + (1 - min(e, 1)) * 40
        rr(c, 90, yy, 900, 128, 28, fill('#0E1838'))
        rr(c, 90, yy, 900, 128, 28, stroke(col, 2.2, .55 + .35 * pulse(t, 5)))
        rr(c, 112, yy + 26, 9, 76, 4.5, fill(col))
        txt(c, title, 146, yy + 62, 42, '#FFFFFF', 'Bold')
        txt(c, sub, 146, yy + 102, 26, '#AFC1EA', 'Medium')
        c.restore(); c.restore()
    # URL-Pillen
    e1 = spring(t - T_URL1, 200, 15)
    if e1 > 0.001:
        label1 = 'pillepalle900.github.io/nibtype'
        size = 46; wd = tw(label1, size, 'Bold') + 76
        c.save(); c.translate(540, 1360); c.scale(lerp(.8, 1, min(e1, 1.15)), lerp(.8, 1, min(e1, 1.15)))
        c.saveLayerAlpha(None, int(255 * clamp(e1 * 1.5)))
        glow(c, 0, 0, wd * .8, '#2F6BFF', .35 + .25 * pulse(t))
        rr(c, -wd / 2, -48, wd, 96, 48, lin((0, -48), (0, 48), [C('#3B7BFF'), C('#1D4ED8')]))
        txt(c, label1, 0, 15, size, '#FFFFFF', 'Bold', al='c')
        c.restore(); c.restore()
    e2 = spring(t - T_URL2, 200, 15)
    if e2 > 0.001:
        label2 = 'github.com/Pillepalle900/nibtype'
        size = 38; wd = tw(label2, size, 'SemiBold') + 64
        c.save(); c.translate(540, 1482); c.scale(lerp(.8, 1, min(e2, 1.15)), lerp(.8, 1, min(e2, 1.15)))
        c.saveLayerAlpha(None, int(255 * clamp(e2 * 1.5)))
        rr(c, -wd / 2, -40, wd, 80, 40, fill('#FFFFFF', .10)); rr(c, -wd / 2, -40, wd, 80, 40, stroke('#BFD4FF', 2, .7))
        txt(c, label2, 0, 13, size, '#FFFFFF', 'SemiBold', al='c')
        c.restore(); c.restore()
    txt(c, 'Inoffizielles Open-Source-Tool · keine Verbindung zu GoodNotes', 540, 1590, 24, '#8FA3D6', 'Medium', al='c', a=clamp((t - T_URL2) / .6))

HEADS = [
    (B(5) + 0.15, B(10) + 0.05, [[('Einfach', DARK)], [('tippen.', BLUE)]]),
    (B(10) + 0.10, B(15) - 0.05, [[('Schrift entsteht', DARK)], [('live.', BLUE)]]),
    (B(15) + 0.10, B(20) + 0.05, [[('Vorlage', DARK)], [('ausfüllen.', BLUE)]]),
    (B(20) + 0.10, B(25) - 0.05, [[('Browser macht', DARK)], [('Vektoren.', BLUE)]]),
    (B(25) + 0.10, B(29) + 0.05, [[('Direkt nach', DARK)], [('GoodNotes.', BLUE)]]),
    (B(29) + 0.10, S4 - 0.25, [[('Echte Striche.', DARK)], [('Radierbar.', BLUE)]]),
]

# ============================================================================
# Haupt-Frame
# ============================================================================
SURF = None

def device_state(t):
    """(phone, ipad) -> je (cx, cy, sc, rot) oder None."""
    ph = ip = None
    bump = 1 + 0.010 * pulse(t, 9)
    # iPhone Szene 1
    if B(5) + 0.1 <= t < B(15) + 0.1:
        e = spring(t - (B(5) + 0.25), 125, 15)
        u = ease_in((t - (B(15) - 0.28)) / 0.46)
        ph = (540 - u * 920, 1080 + (1 - e) * 950 - 0, (0.88 + 0.12 * min(e, 1.1)) * bump, (1 - e) * 5 - u * 9)
    # iPad Szene 2
    if T_IPAD_IN - 0.05 <= t < B(25):
        e = spring(t - T_IPAD_IN, 135, 17)
        u = ease_in((t - (B(25) - 0.30)) / 0.40)
        ip = (540 + (1 - e) * 950 + u * 920, 1090, 0.98 * bump, (1 - e) * 8 + u * 8)
    # iPhone Szene 3
    if B(25) - 0.12 <= t < S4 + 0.2:
        e = spring(t - (B(25) - 0.1), 140, 17)
        u = ease_in((t - (S4 - 0.45)) / 0.4)
        ph = (540 - (1 - e) * 920, 1080 + u * 160, (1 - 0.18 * u) * bump, -(1 - e) * 8)
    return ph, ip

def render(t):
    global SURF
    if SURF is None:
        SURF = skia.Surface(W, H)
    c = SURF.getCanvas()
    c.restoreToCount(1)          # Sicherheitsnetz: nie Zustand in den naechsten Frame mitnehmen
    c.clear(skia.ColorBLACK)

    in_hook = t < B(5)
    if in_hook:
        hook(c, t)
    else:
        # dunkel -> hell per Iris am Drop
        if t < B(5) + 0.7:
            hook(c, B(5) - 0.001)
        r = ease_out((t - B(5)) / 0.6) * 1700
        path = skia.Path(); path.addCircle(540, 960, r)
        c.save(); c.clipPath(path, skia.ClipOp.kIntersect, True)
        bg_light(c, t); c.restore()

    if t >= B(5):
        # Kopfzeilen (sequenziell: Austritt 0.3 s vor Ende, naechste startet danach)
        for (h0, h1, lines) in HEADS:
            if h0 <= t < h1:
                headline(c, t, h0, lines, t1=h1 - 0.30)

        # Pro-Tipp-Badge (Szene 2)
        if T_PROTIP <= t < B(25) - 0.1:
            e = spring(t - T_PROTIP, 210, 16)
            ex = ease_in((t - (B(25) - 0.45)) / .3)
            bw = 760
            c.save(); c.translate(540, 462); s = lerp(.7, 1, min(e, 1.1)); c.scale(s, s)
            c.saveLayerAlpha(None, int(255 * clamp(e * 1.5) * (1 - ex)))
            shadow(c, -bw / 2, -40, bw, 80, 40, blur=16, dy=10, a=.3, color='#7C4A00')
            rr(c, -bw / 2, -40, bw, 80, 40, lin((0, -40), (0, 40), [C('#FFD66B'), C('#FFB020')]))
            c.drawCircle(-bw / 2 + 44, 0, 21, fill('#FFFFFF', .85))
            txt(c, '★', -bw / 2 + 44, 12, 30, '#E58A00', 'Bold', al='c')
            txt(c, 'Pro-Tipp: Vorlage direkt am iPad ausfüllen', -bw / 2 + 82, 12, 30, '#3A2500', 'Bold')
            c.restore(); c.restore()

        ph, ip = device_state(t)
        if ip: device(c, IPAD, *ip, screen_tpl, t)
        if ph: device(c, PHONE, *ph, screen_write, t)

    # CTA (dunkle Iris)
    if t >= S4 - 0.6:
        r = ease_in_out_r((t - (S4 - 0.6)) / 0.62) * 1750
        path = skia.Path(); path.addCircle(540, 960, r)
        c.save(); c.clipPath(path, skia.ClipOp.kIntersect, True)
        bg_dark(c, t)
        if t >= S4 - 0.1: cta(c, t)
        c.restore()
    # Drop-Flash
    fl = 1 - clamp((t - B(5)) / 0.28)
    if t >= B(5) and fl > 0:
        c.drawRect(skia.Rect.MakeWH(W, H), fill('#FFFFFF', .85 * fl))
    # Fade am Ende
    fo = clamp((t - (DUR - 0.45)) / 0.45)
    if fo > 0: c.drawRect(skia.Rect.MakeWH(W, H), fill('#000000', fo))
    return SURF

def ease_in_out_r(x):
    return ease_io(x)

def frame_bytes(i):
    s = render(i / FPS)
    return s.makeImageSnapshot().toarray(colorType=skia.kBGRA_8888_ColorType).tobytes()

def _init():
    glyphs.get('a'); scan_images()

if __name__ == '__main__':
    if len(sys.argv) >= 4 and sys.argv[1] == '--still':
        _init()
        t = float(sys.argv[2]); render(t).makeImageSnapshot().save(sys.argv[3], skia.kPNG)
        sys.exit()
    out = sys.argv[1] if len(sys.argv) > 1 else 'build/video_silent.mp4'
    from multiprocessing import Pool
    n = int(round(DUR * FPS))
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}',
                           '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17',
                           '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    with Pool(4, initializer=_init) as pool:
        for k, b in enumerate(pool.imap(frame_bytes, range(n), chunksize=6)):
            ff.stdin.write(b)
            if k % 120 == 0: print(f'frame {k}/{n}', flush=True)
    ff.stdin.close(); ff.wait()
    print('fertig', out)
