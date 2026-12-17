#!/usr/bin/env python3
"""NibType V1.1 Update-Video: 1080x1920 @ 60 fps, beat-synchron zu 'pyro (slowed)' (103,36 BPM).

  python3 render2.py out.mp4              alle Frames (4 Prozesse)
  python3 render2.py --still 5.1 x.png    Einzelbild
Alle Bildschirminhalte stammen aus der echten V1.1-App (capture*.js, Playwright).
"""
import sys, subprocess
from fx2 import *

PH_W = 500                      # Phone-Bildschirmbreite
PH_H = PH_W * 844 / 390
SW = {}                         # Szenen-Startzeiten
for k, (a, b) in SC.items():
    SW[k] = (B(a), B(b))


def img_phone(name):
    return crop_img(name, None, 760)


# ============================================================ Hintergrund ===
def accent_at(t):
    cur = ACCENT['hook']
    for k in ORDER:
        if t >= B(SC[k][0]) - .1: cur = ACCENT[k]
    return cur


_acc_state = {}


def bg(c, t):
    c.drawRect(skia.Rect.MakeWH(W, H), fill(BG))
    acc = accent_at(t)
    pl = pulse(t)
    glow(c, 540, 380, 900 + 60 * pl, acc, .16 + .07 * pl)
    glow(c, 540, 1750, 800, acc, .08 + .04 * pl)
    # Punktraster
    p = fill('#FFFFFF', .05 + .05 * pl)
    for gy in range(0, H + 60, 64):
        for gx in range(0, W + 60, 64):
            c.drawCircle(gx, gy + ((t * 12) % 64), 1.7, p)


# =============================================================== Titel =====
def head(c, tl, t, tag, lines, sub, acc, t_out, size=116):
    ex = ease_in((tl - t_out) / .22)
    a_all = 1 - ex
    if a_all <= 0: return
    c.save(); c.translate(0, -50 * ex)
    # Tag-Pill
    e = spring(tl + .05, 240, 22)
    if e > 0:
        wv = tw(tag, 26, 'mm') + 44
        c.save(); c.translate(70, 150); c.scale(.85 + .15 * e, .85 + .15 * e)
        c.saveLayerAlpha(None, int(255 * clamp(e * 1.4) * a_all))
        rr(c, 0, -26, wv, 52, 26, fill(acc, .14)); rr(c, 0, -26, wv, 52, 26, stroke(acc, 2, .8))
        txt(c, tag, 22, 9, 26, acc, 'mm')
        c.restore(); c.restore()
    y = 300; n = 0
    for li, words in enumerate(lines):
        total = sum(tw(w, size) for w in words) + .26 * size * (len(words) - 1)
        sz = min(size, size * 950 / total)
        x = 70
        for wi, wd in enumerate(words):
            w_ = tw(wd, sz)
            t0 = -.02 + .085 * n; n += 1
            e = spring(tl - t0, 260, 21)
            if e > 0:
                col = acc if (li == len(lines) - 1 and wi == len(words) - 1) else INK
                c.save(); c.translate(x + w_ / 2, y - sz * .3)
                s_ = lerp(1.5, 1, min(e, 1.08)); c.scale(s_, s_)
                c.saveLayerAlpha(None, int(255 * clamp(e * 2.2) * a_all))
                txt(c, wd, -w_ / 2, sz * .3, sz, col, 'sb')
                c.restore(); c.restore()
            x += w_ + .26 * sz
        y += 124
    e = ease_out((tl - .4) / .35)
    if e > 0:
        ssz = min(36, 940 / tw(sub, 36, 'm') * 36)
        txt(c, sub, 70, y + 8 - 12 * (1 - e), ssz, INK2, 'm', a=e * a_all)
    c.restore()


def progress(c, t):
    idx = {'f1': 0, 'f2': 1, 'f3': 2, 'f4': 3, 'f5': 4, 'f6': 5}
    cur = None
    for k, i in idx.items():
        if B(SC[k][0]) - .05 <= t < B(SC[k][1]) - .05: cur = i
    if cur is None: return
    x = 540 - (5 * 20 + 70) / 2
    for i in range(6):
        wv = 70 if i == cur else 20
        col = ACCENT[list(idx)[i]] if i <= cur else '#3A3A42'
        rr(c, x, 1858, wv, 10, 5, fill(col, 1 if i == cur else .6))
        x += wv + 20


# ============================================================== Phone ======
def phone(c, cx, cy, ry, rx, imgs_alpha, tapfn=None, rz=0.0, scale=1.0, alpha=1.0):
    """imgs_alpha: [(skia.Image, alpha)] – Bildschirminhalte uebereinander."""
    bez = 15
    pw, ph = PH_W + 2 * bez, PH_H + 2 * bez
    persp_begin(c, cx, cy, pw * scale, ph * scale, ry, rx, rz)
    c.scale(scale, scale)
    if alpha < 1: c.saveLayerAlpha(None, int(255 * alpha))
    shadow(c, -pw / 2, -ph / 2, pw, ph, 66, blur=44, dy=34, a=.7)
    rr(c, -pw / 2, -ph / 2, pw, ph, 64, fill('#1D1D23'))
    rr(c, -pw / 2, -ph / 2, pw, ph, 64, stroke('#FFFFFF', 2.5, .16))
    path = skia.Path(); path.addRoundRect(skia.Rect.MakeXYWH(-PH_W / 2, -PH_H / 2, PH_W, PH_H), 50, 50)
    c.save(); c.clipPath(path, skia.ClipOp.kIntersect, True)
    c.drawRect(skia.Rect.MakeXYWH(-PH_W / 2, -PH_H / 2, PH_W, PH_H), fill(BG))
    for im, a in imgs_alpha:
        if a > .003: draw_img(c, im, -PH_W / 2, -PH_H / 2, PH_W, PH_H, a)
    if tapfn: tapfn(c)
    c.restore()
    if alpha < 1: c.restore()
    c.restore()


# ============================================================ Hook (0-4) ===
_logo = None


def logo_icon():
    global _logo
    if _logo is None:
        _logo = crop_img(os.path.join(HERE, '..', 'logo.png'), (52, 50, 222, 142), 680)
    return _logo


def draw_logo(c, cx, cy, wd, a=1.0):
    lg = logo_icon(); h = wd * lg.height() / lg.width()
    draw_img(c, lg, cx - wd / 2, cy - h / 2, wd, h, a)


def scene_hook(c, tl, t):
    b = tl / BEAT
    # Streifen, die zur Mitte ziehen (Spannung bis zum Drop)
    rise = clamp(b / 4)
    rnd = np.random.RandomState(3)
    for i in range(46):
        ang = rnd.uniform(0, 2 * math.pi); sp = rnd.uniform(.6, 1.4); ph = rnd.uniform(0, 1)
        u = (tl * sp * (0.5 + 1.6 * rise) + ph) % 1.0
        r0 = lerp(1300, 140, ease_in(u) ** .6); r1 = r0 + 90 + 240 * rise
        a = (1 - abs(u - .5) * 2) * .30 * (.2 + rise)
        c.drawLine(540 + math.cos(ang) * r0, 960 + math.sin(ang) * r0, 540 + math.cos(ang) * r1, 960 + math.sin(ang) * r1,
                   stroke('#9CC0FF', 2.5, a))
    # Logo
    e = spring(tl - .25, 150, 15)
    sc = lerp(.6, 1, min(e, 1.1)) * (1 + .12 * ease_in(b / 4) ** 2)
    glow(c, 540, 860, 420 * sc, ACC, .35 * clamp(e))
    c.save(); c.translate(540, 860); c.scale(sc, sc)
    draw_logo(c, 0, 0, 560, clamp(e * 1.5))
    c.restore()
    # Wortmarke
    for i, ch in enumerate('NibType'):
        ee = spring(tl - (.65 + .05 * i), 240, 20)
        x0 = 540 - tw('NibType', 120) / 2 + tw('NibType'[:i], 120)
        if ee > 0:
            c.save(); c.translate(0, (1 - ee) * 50)
            txt(c, ch, x0, 1130, 120, INK, 'sb', a=clamp(ee * 1.6)); c.restore()
    # Versions-Zaehler V1.0 -> V1.1 (Odometer)
    ee = ease_out((tl - 1.15) / .3)
    if ee > 0:
        wv = 250
        c.saveLayerAlpha(None, int(255 * ee))
        rr(c, 540 - wv / 2, 1190, wv, 84, 42, fill(ACC, .14)); rr(c, 540 - wv / 2, 1190, wv, 84, 42, stroke(ACC, 2.5, .85))
        roll = ease_io((tl - B(2.6)) / .35)
        path = skia.Path(); path.addRoundRect(skia.Rect.MakeXYWH(540 - wv / 2 + 10, 1196, wv - 20, 72), 30, 30)
        c.save(); c.clipPath(path, skia.ClipOp.kIntersect, True)
        txt(c, 'V1.0', 540, 1250 - roll * 70, 46, INK2, 'mb', al='c', a=1 - roll)
        txt(c, 'V1.1', 540, 1250 + (1 - roll) * 70, 46, INK, 'mb', al='c', a=roll)
        c.restore(); c.restore()
    # Ring-Puls kurz vor dem Drop
    if b > 3.2:
        u = clamp((b - 3.2) / .8)
        c.drawCircle(540, 960, 900 * (1 - u) + 60, stroke('#FFFFFF', 3, .4 * u))


# ================================================ F1 Clean Black (4-8) =====
def scene_f1(c, tl, t):
    b = tl / BEAT; acc = ACCENT['f1']
    head(c, tl, t, '01 · DESIGN', [['Clean', 'Black.']], 'Neues Design · Smartphone, iPad & Desktop', acc, 99)
    e = spring(tl - .08, 120, 17)
    ex = 0.0
    ry = lerp(deg(-42), deg(-11), e) + deg(3) * math.sin(tl * 1.6)
    rx = lerp(deg(14), deg(5), e)
    cy = 1175 + (1 - e) * 820 + ex * 260
    ed, pv = img_phone('c1_editor'), img_phone('c1_preview')
    tap_t = B(1.55)
    sw_ = ease_io((tl - tap_t - .05) / .22)
    tx, ty = .72 * PH_W - PH_W / 2, .111 * PH_H - PH_H / 2

    def tapfn(c):
        ripple(c, tx, ty, tl - tap_t, ACC, 60)
    phone(c, 540, cy, ry, rx, [(ed, 1 - sw_), (pv, sw_)], tapfn)
    # Callouts
    def swatch(c, x, y, s):
        rr(c, x - s * .5, y - s * .5, s, s, 8, fill(BG)); rr(c, x - s * .5, y - s * .5, s, s, 8, stroke('#FFFFFF', 2, .5))
    pops = [(.9, 175, 720, '#0B0B0D', dict(w='mm', icon=swatch, size=28)),
            (1.9, 880, 880, 'Editor | Vorschau', dict(size=30)),
            (2.4, 190, 1290, 'GitHub', dict(size=30, icon=lambda c, x, y, s: github(c, x, y, s * .9))),
            (2.9, 880, 1440, 'Mobile & iPad', dict(size=30))]
    for bb, x, y, s, kw in pops:
        ee = spring(tl - B(bb), 240, 18)
        if ee > 0 and ex < 1:
            c.save(); c.translate(x, y); c.scale(lerp(.6, 1, min(ee, 1.1)), lerp(.6, 1, min(ee, 1.1)))
            chip(c, 0, 0, s, a=clamp(ee * 1.5) * (1 - ex), **kw); c.restore()
    ee = spring(tl - B(3.2), 200, 18)
    if ee > 0 and ex < 1:
        chip(c, 540, 1795, 'NibType V1.1 · Privates, nicht-kommerzielles Open-Source-Projekt', INK2, a=clamp(ee * 1.4) * (1 - ex),
             size=22, w='m', pad=22, h=46)


# ============================================= F2 Glyph-Pools (8-12) =======
POOL_BOX = (96, 573, 1065, 1296)


def scene_f2(c, tl, t):
    b = tl / BEAT; acc = ACCENT['f2']
    head(c, tl, t, '02 · GLYPH-POOLS', [['3', 'Varianten'], ['pro', 'Buchstabe.']], 'Im Tracing-Pad oder per Vorlage · automatisch gemischt',
         acc, 99, size=108)
    ex = 0.0
    cols = ['#4C9AFF', '#A78BFA', '#F59E0B']
    cw, chh = 300, 225
    active = int((b - 1.5) // .66) % 3 if b > 1.5 else -1
    centers = []
    for i in range(3):
        e = spring(tl - (.12 + .13 * i), 180, 17)
        x = 70 + i * (cw + 25) + cw / 2; y = 770
        centers.append((x, y + chh / 2))
        if e <= 0: continue
        c.save(); c.translate(x, y + (1 - e) * 500 + ex * 200)
        c.rotate(lerp(-14 + 14 * i, 0, min(e, 1)) * (1 - ex))
        s = lerp(.5, 1, min(e, 1.12)); c.scale(s, s)
        act = (active == i)
        if act: glow_rr(c, -cw / 2, -chh / 2, cw, chh, 22, cols[i], .9, 22)
        shadow(c, -cw / 2, -chh / 2, cw, chh, 22, blur=20, dy=12, a=.55)
        rr(c, -cw / 2, -chh / 2, cw, chh, 22, fill(SURF2))
        path = skia.Path(); path.addRoundRect(skia.Rect.MakeXYWH(-cw / 2 + 8, -chh / 2 + 8, cw - 16, chh - 16), 16, 16)
        c.save(); c.clipPath(path, skia.ClipOp.kIntersect, True)
        draw_img(c, crop_img(f'c2_pad_v{i + 1}', POOL_BOX, 600), -cw / 2 + 8, -chh / 2 + 8, cw - 16, chh - 16, clamp(e * 2))
        c.restore()
        rr(c, -cw / 2, -chh / 2, cw, chh, 22, stroke(cols[i] if act else '#FFFFFF', 3 if act else 2, 1 if act else .1))
        # Badge
        rr(c, -cw / 2 + 14, chh / 2 - 58, 84, 44, 22, fill(cols[i], .95))
        txt(c, f'V{i + 1}', -cw / 2 + 56, chh / 2 - 26, 28, '#0B0B0D', 'mb', al='c')
        c.restore()
    # Strahlen von den Karten zur Papierflaeche
    pw, ph = 940, 940 * 560 / 1330
    py = 1110
    e = spring(tl - B(1.0), 150, 17)
    for i, (x, y) in enumerate(centers):
        for k in range(5):
            u = (b * .9 + k / 5 + i * .17) % 1.0
            yy = lerp(y + chh / 2 + 10, py - 20, u)
            xx = lerp(x, 540 + (i - 1) * 260, u)
            c.drawCircle(xx, yy, 5, fill(cols[i], .85 * math.sin(math.pi * u) * clamp(e) * (1 - ex)))
    if e > 0:
        c.save(); c.translate(540, py + ph / 2 + (1 - e) * 600 + ex * 260)
        s = lerp(.8, 1, min(e, 1.05)); c.scale(s, s)
        shadow(c, -pw / 2, -ph / 2, pw, ph, 26, blur=40, dy=26, a=.7)
        path = skia.Path(); path.addRoundRect(skia.Rect.MakeXYWH(-pw / 2, -ph / 2, pw, ph), 26, 26)
        c.save(); c.clipPath(path, skia.ClipOp.kIntersect, True)
        draw_img(c, crop_img('h_pool', (150, 215, 1620, 760), 1500), -pw / 2, -ph / 2, pw, ph)
        # Scan-Balken
        sx = -pw / 2 + ((b * .5) % 1.0) * pw
        c.drawRect(skia.Rect.MakeXYWH(sx - 3, -ph / 2, 6, ph), fill(acc, .9))
        c.drawRect(skia.Rect.MakeXYWH(sx - 80, -ph / 2, 80, ph), lin((sx - 80, 0), (sx, 0), [C(acc, 0), C(acc, .28)]))
        c.restore()
        rr(c, -pw / 2, -ph / 2, pw, ph, 26, stroke('#FFFFFF', 2, .12))
        c.restore()
    ee = spring(tl - B(2.2), 220, 18)
    if ee > 0 and ex < 1:
        chip(c, 540, 1590 + ex * 200, 'automatisch gemischt – nie zweimal gleich', INK, a=clamp(ee * 1.4) * (1 - ex), size=30, border=acc)


# ========================================= F3 Imperfektionen (12-16) =======
IMP_BOX = (140, 225, 1870, 735)


def scene_f3(c, tl, t):
    b = tl / BEAT; acc = ACCENT['f3']
    head(c, tl, t, '03 · IMPERFEKTIONEN', [['Natürlich'], ['unperfekt.']], 'Jitter-Stärke · Strichdruck: Aus, Kugelschreiber, Füller',
         acc, 99)
    ex = 0.0
    mode = 0 if b < 2.4 else 1 if b < 3.1 else 2
    names = ['h_imp_off', 'h_imp_ball', 'h_imp_fountain']
    cur = crop_img(names[mode], IMP_BOX, 1500)
    prv = crop_img(names[max(mode - 1, 0)], IMP_BOX, 1500)
    tm = [None, B(2.4), B(3.1)][mode]
    mixv = ease_out((tl - tm) / .25) if tm else 1.0
    pw, ph = 940, 940 * 510 / 1730
    e = spring(tl - .1, 150, 17)
    c.save(); c.translate(540, 690 + ph / 2 + (1 - e) * 500 + ex * 220)
    c.rotate(deg(-2.5) * (1 - ex))
    shadow(c, -pw / 2, -ph / 2, pw, ph, 24, blur=36, dy=22, a=.7)
    path = skia.Path(); path.addRoundRect(skia.Rect.MakeXYWH(-pw / 2, -ph / 2, pw, ph), 24, 24)
    c.save(); c.clipPath(path, skia.ClipOp.kIntersect, True)
    draw_img(c, prv, -pw / 2, -ph / 2, pw, ph)
    draw_img(c, cur, -pw / 2, -ph / 2, pw, ph, mixv if mode else 0)
    c.restore(); rr(c, -pw / 2, -ph / 2, pw, ph, 24, stroke('#FFFFFF', 2, .12)); c.restore()
    # Einstellungs-Panel (nachgebaut im App-Stil)
    py = 690 + ph + 50 + ex * 300
    e2 = spring(tl - .3, 150, 17)
    if e2 > 0:
        c.save(); c.translate(0, (1 - e2) * 700); c.saveLayerAlpha(None, int(255 * (1 - ex)))
        px, pw2, phh = 70, 940, 360
        shadow(c, px, py, pw2, phh, 26, blur=30, dy=18, a=.6)
        rr(c, px, py, pw2, phh, 26, fill(SURF)); rr(c, px, py, pw2, phh, 26, stroke('#FFFFFF', 2, .08))
        txt(c, 'Imperfektionen', px + 40, py + 66, 36, INK, 'sb')
        txt(c, 'Größe, Grundlinie & Druck variieren', px + 40, py + 104, 24, MUTED, 'm')
        on = ease_out((tl - B(.9)) / .15)
        sx, sy = px + pw2 - 130, py + 62
        rr(c, sx, sy - 25, 90, 50, 25, fill(mix('#3A3A42', ACC, on)))
        c.drawCircle(sx + 25 + 40 * on, sy, 19, fill('#FFFFFF'))
        ripple(c, sx + 45, sy, tl - B(.9), ACC, 55)
        # Jitter
        jv = .6 * ease_out((tl - B(1.1)) / .6)
        txt(c, 'Jitter', px + 40, py + 178, 26, INK2, 'm'); txt(c, f'{jv:.1f}', px + 440, py + 178, 26, INK2, 'mm', al='r')
        rr(c, px + 40, py + 198, 400, 8, 4, fill('#2B2B33')); rr(c, px + 40, py + 198, 400 * (jv / 1.0), 8, 4, fill(ACC))
        c.drawCircle(px + 40 + 400 * jv, py + 202, 15, fill('#FFFFFF'))
        # Strichdruck (Segment)
        txt(c, 'Strichdruck', px + 500, py + 178, 26, INK2, 'm')
        labels = ['Aus', 'Kugelschreiber', 'Füller']
        xs = [px + 500, px + 570, px + 800]; ws = [62, 220, 120]
        yy = py + 205
        rr(c, px + 500, yy, 400, 80, 18, fill(SURF3))
        selx = lerp(xs[0], xs[mode], 1) if mode == 0 else xs[mode - 1] + (xs[mode] - xs[mode - 1]) * mixv
        selw = ws[0] if mode == 0 else ws[mode - 1] + (ws[mode] - ws[mode - 1]) * mixv
        rr(c, selx - 12, yy + 8, selw + 24, 64, 14, fill(acc, .95))
        for i, lab in enumerate(labels):
            col = '#0B0B0D' if i == mode else INK2
            txt(c, lab, xs[i] + ws[i] / 2, yy + 52, 25, col, 'sb', al='c')
        c.restore(); c.restore()
    # Lupe
    e3 = spring(tl - B(1.4), 130, 15)
    if e3 > 0 and ex < 1:
        R = 215; cx, cy = 540, 1630 + (1 - e3) * 500 + ex * 300
        glow(c, cx, cy, R * 1.5, acc, .22)
        path = skia.Path(); path.addCircle(cx, cy, R)
        c.save(); c.clipPath(path, skia.ClipOp.kIntersect, True)
        c.drawRect(skia.Rect.MakeXYWH(cx - R, cy - R, 2 * R, 2 * R), fill('#FFFFFF'))
        full = lambda n: crop_img(n, (170, 245, 500, 470), 700)
        fp = full(names[max(mode - 1, 0)]); fc = full(names[mode])
        for im_, a_ in ((fp, 1), (fc, mixv if mode else 0)):
            draw_img(c, im_, cx - .26 * 700, cy - .30 * 700 * im_.height() / im_.width(), 700, 700 * im_.height() / im_.width(), a_)
        c.restore()
        c.drawCircle(cx, cy, R, stroke(acc, 7)); c.drawCircle(cx, cy, R + 11, stroke(acc, 2, .35))
        c.drawLine(cx + R * .7, cy + R * .7, cx + R * 1.2, cy + R * 1.2, stroke(acc, 16))


# ============================================ F4 Vektor-Mathe (16-22) ======
CODE = ['x^2 + \\frac{a}{b} = \\sqrt{y}', 'H_2O  \\alpha + \\pi  \\sum  \\int']


def reveal_clip(c, x, y, w, h, u):
    path = skia.Path(); path.addRect(skia.Rect.MakeXYWH(x, y, w * clamp(u), h))
    c.clipPath(path, skia.ClipOp.kIntersect, True)


def scene_f4(c, tl, t):
    b = tl / BEAT; acc = ACCENT['f4']
    head(c, tl, t, '04 · VEKTOR-MATHEMATIK', [['Echte', 'Mathe-'], ['Schrift.']], 'Brüche · Wurzeln · Hoch/Tief · Griechisch',
         acc, 99, size=108)
    ex = 0.0
    # Code-Karte
    e = spring(tl - .05, 170, 18)
    cx0, cy0, cw, chh = 70, 640, 940, 200
    c.save(); c.translate(0, (1 - e) * -300 - ex * 100); c.saveLayerAlpha(None, int(255 * clamp(e * 2) * (1 - ex)))
    shadow(c, cx0, cy0, cw, chh, 24, blur=26, dy=16, a=.6)
    rr(c, cx0, cy0, cw, chh, 24, fill(SURF)); rr(c, cx0, cy0, cw, chh, 24, stroke('#FFFFFF', 2, .08))
    for i, col in enumerate(['#FF5F57', '#FEBC2E', '#28C840']):
        c.drawCircle(cx0 + 36 + i * 28, cy0 + 34, 8, fill(col, .9))
    txt(c, 'Dokument', cx0 + cw - 40, cy0 + 40, 22, MUTED, 'm', al='r')
    n_total = len(CODE[0]) + len(CODE[1]); nshow = int(clamp((tl - B(.9) + 0.0) / (B(2.6) - B(.9))) * n_total)
    cs = 33
    for li, line in enumerate(CODE):
        k0 = 0 if li == 0 else len(CODE[0])
        s = line[:max(0, nshow - k0)]
        txt(c, s, cx0 + 40, cy0 + 100 + li * 56, cs, '#D4D4D8', 'mm')
        if li == (0 if nshow < len(CODE[0]) else 1) and int(tl * 3.2) % 2 == 0 and nshow < n_total + 3:
            xx = cx0 + 40 + tw(s, cs, 'mm')
            c.drawRect(skia.Rect.MakeXYWH(xx + 2, cy0 + 100 + li * 56 - 30, 4, 38), fill(acc))
    c.restore(); c.restore()
    # Papier-Karten mit Aufdeck-Animation
    def card(y, box, w_, h_, t0, tdur, tag_):
        e = spring(tl - t0 + .1, 160, 17)
        if e <= 0: return
        c.save(); c.translate(540, y + h_ / 2 + (1 - e) * 400 + ex * 300)
        c.saveLayerAlpha(None, int(255 * (1 - ex)))
        shadow(c, -w_ / 2, -h_ / 2, w_, h_, 24, blur=34, dy=20, a=.65)
        path = skia.Path(); path.addRoundRect(skia.Rect.MakeXYWH(-w_ / 2, -h_ / 2, w_, h_), 24, 24)
        c.save(); c.clipPath(path, skia.ClipOp.kIntersect, True)
        c.drawRect(skia.Rect.MakeXYWH(-w_ / 2, -h_ / 2, w_, h_), fill('#FFFFFF'))
        u = ease_io((tl - t0) / tdur)
        c.save(); reveal_clip(c, -w_ / 2, -h_ / 2, w_, h_, u)
        draw_img(c, crop_img('h_math', box, int(w_ * 1.5)), -w_ / 2, -h_ / 2, w_, h_)
        c.restore()
        if 0 < u < 1:
            xx = -w_ / 2 + w_ * u
            glow(c, xx, 0, 150, acc, .5); c.drawRect(skia.Rect.MakeXYWH(xx - 2, -h_ / 2, 4, h_), fill(acc))
        c.restore()
        rr(c, -w_ / 2, -h_ / 2, w_, h_, 24, stroke('#FFFFFF', 2, .12)); c.restore(); c.restore()
    card(880, (560, 500, 1500, 860), 940, 940 * 360 / 940, B(2.3), B(1.3), '')
    card(880 + 360 + 36, (150, 970, 1700, 1300), 940, 940 * 330 / 1550, B(3.6), B(1.3), '')
    # Chips
    items = ['a/b', '√x', 'x²', 'H₂O', 'α', 'π', '∑', '∫']
    for i, s in enumerate(items):
        t0 = B(3.0 + .42 * i)
        ee = spring(tl - t0, 260, 17)
        if ee <= 0 or ex >= 1: continue
        x = 70 + (i % 4) * 245 + 105; y = 1640 + (i // 4) * 96
        c.save(); c.translate(x, y); c.scale(lerp(.4, 1, min(ee, 1.15)), lerp(.4, 1, min(ee, 1.15)))
        chip(c, 0, 0, s, INK, a=clamp(ee * 1.5) * (1 - ex), size=36, w='mm', border=acc, pad=34, h=78)
        c.restore()


# =========================================== F5 Stiftfarben (22-26) ========
INKS = [('Rot', '#B91C1C'), ('Blau', '#0D40BF'), ('Schwarz', '#16161A'), ('Grün', '#15803D'), ('Violett', '#6D28D9')]
COL_BOX = (150, 215, 1300, 990)
_layers = None


def layers():
    global _layers
    if _layers is None:
        _bright = []
        im = np.array(Image.open(os.path.join(UI, 'h_colors.png')).convert('RGB').crop(COL_BOX)).astype(float)
        im = np.array(Image.fromarray(im.astype(np.uint8)).resize((900, int(900 * im.shape[0] / im.shape[1])), Image.LANCZOS)).astype(float)
        mn = im.min(2); alpha = np.clip((205 - mn) / 70, 0, 1)
        v = 255 - im; v /= (np.linalg.norm(v, axis=2, keepdims=True) + 1e-6)
        sims = []
        for _, hx in INKS:
            ic = np.array([int(hx[i:i + 2], 16) for i in (1, 3, 5)], float); iv = 255 - ic; iv /= np.linalg.norm(iv)
            sims.append((v * iv).sum(2))
        cls = np.argmax(np.stack(sims, 0), 0)
        out = []
        for k, (_, hx) in enumerate(INKS):
            rgba = np.zeros(im.shape[:2] + (4,), np.uint8)
            ic = [int(hx[i:i + 2], 16) for i in (1, 3, 5)]
            rgba[..., :3] = ic; rgba[..., 3] = (alpha * (cls == k) * 255).astype(np.uint8)
            out.append(skia.Image.fromarray(np.ascontiguousarray(rgba), colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType))
            br = rgba.copy(); hi = [int(.45 * 255 + .55 * v) for v in ic] if hx != '#16161A' else [225, 225, 230]
            br[..., :3] = hi
            _bright.append(skia.Image.fromarray(np.ascontiguousarray(br), colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType))
        _layers = out + _bright
    return _layers


def scene_f5(c, tl, t):
    b = tl / BEAT; acc = ACCENT['f5']
    head(c, tl, t, '05 · STIFTFARBEN', [['Mehr', 'Farben.'], ['Ein', 'Dokument.']], 'Klick oder Tag [rot]…[/rot] · jede Farbe einzeln im Export',
         acc, 99, size=108)
    ex = 0.0
    LL = layers(); L = LL[:5]; LB = LL[5:]; lw = 720; lh = lw * L[0].height() / L[0].width()
    # Phasen: flach (0-1.2), explodiert (1.2-3.0), zusammen (3.0-4)
    ex_ = ease_io((b - 1.0) / .9) - ease_io((b - 2.9) / .8)
    e = spring(tl - .08, 140, 17)
    cx, cy = 540, 1230 + (1 - e) * 700 + ex * 300
    ry = deg(-18) * ex_ + deg(-5); rx = deg(58) * ex_ + deg(5)
    # Farbtupfer (Stiftfarben als Punkte) vor der Karte
    for i, (nm, hx) in enumerate(INKS):
        ee = spring(tl - (.2 + .1 * i), 300, 16)
        if ee > 0 and ex < 1:
            x = 540 + (i - 2) * 118; y = 655
            c.drawCircle(x, y, 42 * lerp(.3, 1, min(ee, 1.15)), fill(hx if hx != '#16161A' else '#2A2A30'))
            c.drawCircle(x, y, 42 * lerp(.3, 1, min(ee, 1.15)), stroke('#FFFFFF', 3, .55 if (b > 3.2 or int(b * 1.6 + 5) % 5 != i) else 1))
    spacing = 195 * ex_
    for i, (L_, (nm, hx)) in enumerate(zip(L, INKS)):
        col = hx if hx != '#16161A' else '#9A9AA3'
        persp_begin(c, cx, cy + (i - 2) * spacing, lw + 80, lh + 80, ry, rx, 0, d=2000)
        c.saveLayerAlpha(None, int(255 * (1 - ex)))
        if i == 0 or ex_ > .02:
            shadow(c, -lw / 2 - 30, -lh / 2 - 30, lw + 60, lh + 60, 30, blur=40, dy=24, a=.6 * (1 - ex_))
        rr(c, -lw / 2 - 30, -lh / 2 - 30, lw + 60, lh + 60, 30, fill('#FFFFFF', (1.0 if i == 0 else 0.0) * (1 - ex_) + .12 * ex_ * (0 if i == 0 else 1) + (0 if i else .0)))
        if ex_ > .02:
            rr(c, -lw / 2 - 30, -lh / 2 - 30, lw + 60, lh + 60, 30, fill('#1A1A20', .70 * ex_))
            rr(c, -lw / 2 - 30, -lh / 2 - 30, lw + 60, lh + 60, 30, stroke(col, 5, .95 * ex_))
        if i == 0 and ex_ < .98:
            for k in range(1, 9):
                c.drawRect(skia.Rect.MakeXYWH(-lw / 2 - 30, -lh / 2 - 30 + k * (lh + 60) / 9, lw + 60, 2), fill('#9DB4E8', .35 * (1 - ex_)))
        draw_img(c, L_, -lw / 2, -lh / 2, lw, lh, 1.0 - ex_)
        draw_img(c, LB[i], -lw / 2, -lh / 2, lw, lh, ex_)
        if ex_ > .3:
            txt(c, nm, -lw / 2 - 6, lh / 2 + 4, 58, col, 'sb', al='l', a=clamp((ex_ - .3) * 2))
        c.restore(); c.restore()
    # Export-Hinweis
    ee = spring(tl - B(3.0), 200, 17)
    if ee > 0 and ex < 1:
        chip(c, 540, 1790 + (1 - ee) * 60, '.goodnotes: jede Farbe einzeln gespeichert', INK, a=clamp(ee * 1.4) * (1 - ex), size=30, border=acc)


# ================================== F6 PDF-Arbeitsblatt (26-32) ============
FIELDS = [.282, .470, .658, .846]


def scene_f6(c, tl, t):
    b = tl / BEAT; acc = ACCENT['f6']
    head(c, tl, t, '06 · ARBEITSBLÄTTER', [['PDF', 'rein.'], ['Felder', 'setzen.']], 'PDF- & .goodnotes-Vorlagen · fertig als .goodnotes',
         acc, 99, size=108)
    ex = 0.0
    pw = 640; ph = pw * 1852 / 1309
    cy = 760 + ph / 2 + 30
    e = spring(tl - .1, 130, 16)
    fe = ease_in((b - 4.7) / .9)                   # Datei fliegt raus
    c.save(); c.translate(540 - fe * 220, cy + (1 - e) * 900 + ex * 100 - fe * 80)
    c.rotate(deg(-3) * (1 - ex) - fe * deg(3))
    s = (1 - .35 * fe); c.scale(s, s)
    c.saveLayerAlpha(None, int(255 * (1 - ex)))
    shadow(c, -pw / 2, -ph / 2, pw, ph, 18, blur=44, dy=28, a=.75)
    path = skia.Path(); path.addRoundRect(skia.Rect.MakeXYWH(-pw / 2, -ph / 2, pw, ph), 14, 14)
    c.save(); c.clipPath(path, skia.ClipOp.kIntersect, True)
    base = crop_img('h_ws_empty', None, 1000)
    draw_img(c, base, -pw / 2, -ph / 2, pw, ph)
    # Antworten (wischen von links)
    for k in range(4):
        t0 = B(2.8 + .55 * k)
        u = ease_io((tl - t0) / .5)
        if u <= 0: continue
        im = crop_img(f'h_ws_{k + 1}', None, 1000)
        fy = FIELDS[k]; y0 = -ph / 2 + ph * (fy - .06); hh = ph * .12
        c.save(); path2 = skia.Path(); path2.addRect(skia.Rect.MakeXYWH(-pw / 2, y0, pw * u, hh)); c.clipPath(path2, skia.ClipOp.kIntersect, True)
        draw_img(c, im, -pw / 2, -ph / 2, pw, ph); c.restore()
        if u < 1:
            xx = -pw / 2 + pw * u
            glow(c, xx, y0 + hh / 2, 70, acc, .7)
    # Feld-Platzierung (Hervorhebung)
    for k in range(4):
        t0 = B(1.2 + .42 * k)
        ee = spring(tl - t0, 280, 20)
        if ee <= 0: continue
        fy = FIELDS[k]; y0 = -ph / 2 + ph * (fy - .047); hh = ph * .094
        x0 = -pw / 2 + pw * .09; ww = pw * .81
        keep = 1 - clamp((tl - B(2.8 + .55 * k)) / .5) * .9
        a = clamp(ee) * keep
        d = skia.Paint(AntiAlias=True, Color=C(acc, a), Style=skia.Paint.kStroke_Style, StrokeWidth=4)
        d.setPathEffect(skia.DashPathEffect.Make([14, 9], (tl * 40) % 23))
        c.drawRoundRect(skia.Rect.MakeXYWH(x0, y0, ww, hh), 8, 8, d)
        c.drawRect(skia.Rect.MakeXYWH(x0, y0, ww, hh), fill(acc, .12 * a))
        rr(c, x0 + ww - 112, y0 - 22, 104, 34, 17, fill(acc, a))
        txt(c, 'Ziehen', x0 + ww - 60, y0 + 2, 20, '#0B0B0D', 'sb', al='c', a=a)
        ripple(c, x0 + ww * .5, y0 + hh / 2, tl - t0, acc, 52)
    c.restore(); c.restore(); c.restore()
    # "+ Feld auf Seite" Button
    e2 = spring(tl - B(.5), 240, 18)
    if e2 > 0 and ex < 1:
        ox = 0
        c.save(); c.translate(790, 700)
        chip(c, 0, 0, '+ Feld auf Seite', INK, a=clamp(e2 * 1.5) * (1 - ex), size=30, border=acc); c.restore()
        ripple(c, 790, 700, tl - B(.9), acc, 60)
    # .goodnotes-Datei
    if fe > 0:
        u = ease_out((b - 4.6) / 1.1)
        x = lerp(540, 790, u); y = lerp(1180, 1230, u) - 40 * math.sin(math.pi * clamp(b - 4.6) / 1.4)
        c.save(); c.translate(x, y); c.rotate(deg(6) * u); sc = lerp(.3, 1, ease_out(fe * 1.4)); c.scale(sc, sc)
        fw, fh = 330, 420
        glow(c, 0, 0, 380, acc, .35)
        shadow(c, -fw / 2, -fh / 2, fw, fh, 36, blur=36, dy=24, a=.7)
        rr(c, -fw / 2, -fh / 2, fw, fh, 36, lin((0, -fh / 2), (0, fh / 2), ['#1E3A8A', '#0B1B4A']))
        rr(c, -fw / 2, -fh / 2, fw, fh, 36, stroke('#FFFFFF', 3, .25))
        rr(c, -fw / 2 + 36, -fh / 2 + 36, fw - 72, 200, 12, fill('#FFFFFF', .95))
        for i in range(4):
            rr(c, -fw / 2 + 56, -fh / 2 + 70 + i * 38, 150 + (i % 2) * 40, 10, 5, fill('#0D40BF', .8))
        txt(c, '.goodnotes', 0, fh / 2 - 62, 46, '#FFFFFF', 'sb', al='c')
        txt(c, 'Arbeitsblatt', 0, fh / 2 - 26, 26, '#A9B7E8', 'm', al='c')
        c.restore()
        if ex < 1:
            chip(c, 540, 1730, 'fertig exportiert – lokal im Browser', INK, a=clamp((b - 5) * 2) * (1 - ex), size=30, border=acc)


# ============================================================== Recap ======
def scene_recap(c, tl, t):
    b = tl / BEAT
    ex = 0.0
    e0 = spring(tl, 220, 20)
    txt(c, 'Alles neu in', 70, 215 - (1 - e0) * 40, 44, INK2, 'm', a=clamp(e0) * (1 - ex))
    c.save(); c.translate(0, -(1 - e0) * 40)
    txt(c, 'NibType V1.1', 70, 335, 118, INK, 'sb', a=clamp(e0) * (1 - ex)); c.restore()
    tiles = [('01', 'Clean Black', 'c1_editor', (0, 0, 1170, 610), ACCENT['f1']),
             ('02', 'Glyph-Pools', 'c2_pad_v3', POOL_BOX[:2] + (POOL_BOX[2], POOL_BOX[1] + 500), ACCENT['f2']),
             ('03', 'Imperfektionen', 'h_imp_fountain', (180, 240, 1000, 667), ACCENT['f3']),
             ('04', 'Vektor-Mathe', 'h_math', (640, 500, 1640, 1020), ACCENT['f4']),
             ('05', 'Stiftfarben', 'h_colors', (170, 230, 1250, 792), ACCENT['f5']),
             ('06', 'PDF-Import', 'h_ws_empty', (80, 300, 1230, 900), ACCENT['f6'])]
    tw_, th_ = 470, 372
    for i, (num, lab, nm, box, col) in enumerate(tiles):
        t0 = B(.0 + .66 * i) if False else (.12 + B(.5) * i * .9)
        ee = spring(tl - t0, 230, 16)
        if ee <= 0: continue
        x = 70 + (i % 2) * (tw_ + 0) + (i % 2) * 0 + (i % 2) * 0
        x = 70 + (i % 2) * (tw_ + 20) + tw_ / 2; y = 520 + (i // 2) * (th_ + 22) + th_ / 2
        c.save(); c.translate(x, y + ex * 150); s = lerp(.55, 1, min(ee, 1.12)); c.scale(s, s)
        c.rotate(deg(lerp(-6 + 12 * (i % 2), 0, min(ee, 1))))
        c.saveLayerAlpha(None, int(255 * clamp(ee * 1.6) * (1 - ex)))
        hit = pulse(tl - t0, 6) if tl > t0 else 0
        glow_rr(c, -tw_ / 2, -th_ / 2, tw_, th_, 26, col, .8 * hit, 26)
        shadow(c, -tw_ / 2, -th_ / 2, tw_, th_, 26, blur=24, dy=14, a=.6)
        rr(c, -tw_ / 2, -th_ / 2, tw_, th_, 26, fill(SURF2))
        path = skia.Path(); path.addRoundRect(skia.Rect.MakeXYWH(-tw_ / 2 + 10, -th_ / 2 + 10, tw_ - 20, 244), 18, 18)
        c.save(); c.clipPath(path, skia.ClipOp.kIntersect, True)
        c.drawRect(skia.Rect.MakeXYWH(-tw_ / 2, -th_ / 2, tw_, 270), fill('#FFFFFF' if nm.startswith('h_') else BG))
        draw_img(c, crop_img(nm, box, 700), -tw_ / 2 + 10, -th_ / 2 + 10, tw_ - 20, 244)
        c.restore()
        rr(c, -tw_ / 2, -th_ / 2, tw_, th_, 26, stroke(col, 3, .35 + .65 * hit))
        txt(c, num, -tw_ / 2 + 26, th_ / 2 - 36, 30, col, 'mb')
        txt(c, lab, -tw_ / 2 + 84, th_ / 2 - 36, 36, INK, 'sb')
        c.restore(); c.restore()


# ================================================================ CTA ======
def scene_cta(c, tl, t):
    b = tl / BEAT; acc = ACCENT['cta']
    # Partikel
    rnd = np.random.RandomState(11)
    for i in range(60):
        x = rnd.uniform(0, W); y0 = rnd.uniform(0, H); sp = rnd.uniform(10, 40); r = rnd.uniform(1.5, 4.5)
        y = (y0 - tl * sp) % H
        c.drawCircle(x + 20 * math.sin(tl + i), y, r, fill('#9CC0FF', .25))
    e = spring(tl - .05, 150, 15)
    glow(c, 540, 520, 520, acc, .30 * clamp(e))
    c.save(); c.translate(540, 480); c.scale(lerp(.6, 1, min(e, 1.1)), lerp(.6, 1, min(e, 1.1)))
    draw_logo(c, 0, 0, 520, clamp(e * 1.6)); c.restore()
    ee = spring(tl - .3, 200, 18)
    if ee > 0:
        c.save(); c.translate(0, (1 - ee) * 60)
        txt(c, 'NibType', 540 - 90, 820, 130, INK, 'sb', al='c', a=clamp(ee * 1.5))
        wv = 150; rr(c, 540 + tw('NibType', 130) / 2 - 62 + 20 - wv / 2 + 80, 740, wv, 66, 33, fill(acc, .95))
        txt(c, 'V1.1', 540 + tw('NibType', 130) / 2 - 62 + 20 + 80, 786, 36, '#FFFFFF', 'mb', al='c', a=clamp(ee * 1.5))
        c.restore()
    # Pills
    pills = [(B(1.0), '100 % Free & Open Source', POS, 920), (B(2.0), '100 % Client-Side · läuft im Browser', ACC, 1010)]
    for t0, s, col, y in pills:
        e2 = spring(tl - t0, 230, 17)
        if e2 > 0:
            c.save(); c.translate(540, y); c.scale(lerp(.6, 1, min(e2, 1.1)), lerp(.6, 1, min(e2, 1.1)))
            wv = chip(c, 0, 0, s, INK, a=clamp(e2 * 1.6), size=34, border=col, pad=34, h=76,
                      icon=lambda c, x, y, s_: (c.drawCircle(x, y, s_ * .32, fill(col)),))
            c.restore()
    e3 = spring(tl - B(3.2), 200, 18)
    if e3 > 0:
        chip(c, 540, 1100, 'Work in Progress – wird weiter ausgebaut', INK2, a=clamp(e3 * 1.5), size=26, w='m', h=58, pad=26)
    # URLs
    for t0, s, y, big, gh in [(B(4.2), 'pillepalle900.github.io/nibtype', 1270, True, False),
                              (B(5.7), 'github.com/Pillepalle900/nibtype', 1390, False, True)]:
        e4 = spring(tl - t0, 200, 17)
        if e4 <= 0: continue
        c.save(); c.translate(540, y + (1 - e4) * 70); c.scale(lerp(.8, 1, min(e4, 1.05)), lerp(.8, 1, min(e4, 1.05)))
        f = 40 if big else 33
        wv = tw(s, f, 'mm') + 110 + (60 if gh else 0); hh = 104 if big else 88
        c.saveLayerAlpha(None, int(255 * clamp(e4 * 1.6)))
        if big:
            glow_rr(c, -wv / 2, -hh / 2, wv, hh, hh / 2, acc, .8 + .2 * pulse(t), 30)
            rr(c, -wv / 2, -hh / 2, wv, hh, hh / 2, fill(acc))
            txt(c, s, 0, f * .35, f, '#FFFFFF', 'mm', al='c')
        else:
            rr(c, -wv / 2, -hh / 2, wv, hh, hh / 2, fill(SURF2)); rr(c, -wv / 2, -hh / 2, wv, hh, hh / 2, stroke('#FFFFFF', 2, .14))
            github(c, -wv / 2 + 56, 0, 38)
            txt(c, s, 28, f * .35, f, INK, 'mm', al='c')
        c.restore(); c.restore()
    e5 = ease_out((tl - B(7.0)) / .5)
    if e5 > 0:
        txt(c, 'Privates, nicht-kommerzielles Open-Source-Projekt · NibType V1.1', 540, 1660, 27, INK2, 'm', al='c', a=e5)
        txt(c, 'Inoffizielles Tool – keine Verbindung zu GoodNotes.', 540, 1706, 24, MUTED, 'm', al='c', a=e5)
        txt(c, 'Kostenlos. Ohne Konto. Deine Daten bleiben bei dir.', 540, 1560, 32, INK, 'm', al='c', a=e5)


SCENES = dict(hook=scene_hook, f1=scene_f1, f2=scene_f2, f3=scene_f3, f4=scene_f4, f5=scene_f5, f6=scene_f6,
              recap=scene_recap, cta=scene_cta)

# ========================================================= Komposition =====
SURF_A = SURF_B = None


def blur_paint(sx):
    p = skia.Paint()
    if sx > .5: p.setImageFilter(skia.ImageFilters.Blur(sx, 0))
    return p


def compose(c, t):
    bg(c, t)
    TW = .15                       # halbe Dauer der Whip-Pan-Uebergaenge
    names = ORDER
    cur = len(names) - 1
    for i, k in enumerate(names):
        if B(SC[k][0]) <= t < B(SC[k][1]): cur = i
    trans = None
    if cur + 1 < len(names) and cur + 1 >= 2 and t > B(SC[names[cur]][1]) - TW:
        trans = (cur, cur + 1)
    elif cur >= 2 and t < B(SC[names[cur]][0]) + TW:
        trans = (cur - 1, cur)
    if trans:
        o, n = names[trans[0]], names[trans[1]]
        u = clamp((t - (B(SC[o][1]) - TW)) / (2 * TW))
        for name, off, tl_ in ((o, -ease_in(u) * W * 1.05, t - B(SC[o][0])),
                               (n, (1 - ease_out(u)) * W * 1.05, t - B(SC[n][0]) + .10)):
            c.save(); c.translate(off, 0)
            c.saveLayer(None, blur_paint(abs(off) / W * 55))
            SCENES[name](c, tl_, t)
            c.restore(); c.restore()
    else:
        k = names[cur]
        SCENES[k](c, t - B(SC[k][0]), t)
    progress(c, t)
    # Drop-Flash + Ring
    tb = t - B(4)
    if 0 <= tb < .6:
        c.drawRect(skia.Rect.MakeWH(W, H), fill('#FFFFFF', .9 * (1 - clamp(tb / .22)) ** 1.5))
        r = ease_out(tb / .6) * 1500
        c.drawCircle(540, 960, r, stroke('#9CC0FF', 40 * (1 - tb / .6) + 2, .8 * (1 - tb / .6)))
    # Fade am Ende
    fo = clamp((t - (DUR - .5)) / .5)
    if fo > 0: c.drawRect(skia.Rect.MakeWH(W, H), fill('#000000', fo))
    fi = 1 - clamp(t / .25)
    if fi > 0: c.drawRect(skia.Rect.MakeWH(W, H), fill('#000000', fi))


def post(c, img, t):
    """Shake / Zoom-Punch / RGB-Split an den Beats."""
    amp = 0.0; zoom = 0.0
    for bt, s in HITS.items():
        dt = t - B(bt)
        if 0 <= dt < .5:
            amp = max(amp, s * math.exp(-dt * 9))
    if B(4) <= t < B(36):
        zoom = .010 * pulse(t, 8)
    zoom += .05 * amp
    if t < B(4):
        rise = clamp(t / B(4)); zoom += .02 * rise ** 3; amp = max(amp, .22 * rise ** 3)
    sx = amp * 14 * math.sin(t * 95); sy = amp * 10 * math.cos(t * 83)
    split = amp * 7
    c.clear(skia.ColorBLACK)
    c.save(); c.translate(540 + sx, 960 + sy); c.scale(1 + zoom, 1 + zoom); c.translate(-540, -960)
    samp = skia.SamplingOptions(skia.FilterMode.kLinear)
    if split > .8:
        for ch, off in ((0, -split), (1, 0), (2, split)):
            m = [0.0] * 20; m[ch * 5 + ch] = 1.0; m[18] = 1.0
            p = skia.Paint(); p.setColorFilter(skia.ColorFilters.Matrix(m)); p.setBlendMode(skia.BlendMode.kPlus)
            c.save(); c.translate(off, 0); c.drawImage(img, 0, 0, samp, p); c.restore()
    else:
        c.drawImage(img, 0, 0, samp)
    c.restore()
    # Vignette
    sh = skia.GradientShader.MakeRadial((540, 960), 1250, [C('#000000', 0), C('#000000', .45)], [.55, 1])
    c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=sh))


def render(t):
    global SURF_A, SURF_B
    if SURF_A is None:
        SURF_A = skia.Surface(W, H); SURF_B = skia.Surface(W, H)
    c = SURF_A.getCanvas(); c.restoreToCount(1); c.clear(skia.ColorBLACK)
    compose(c, t)
    cb = SURF_B.getCanvas(); cb.restoreToCount(1)
    post(cb, SURF_A.makeImageSnapshot(), t)
    return SURF_B


def frame_bytes(i):
    return render(i / FPS).makeImageSnapshot().toarray(colorType=skia.kBGRA_8888_ColorType).tobytes()


def _init():
    layers()


if __name__ == '__main__':
    if len(sys.argv) >= 4 and sys.argv[1] == '--still':
        t = float(sys.argv[2]); render(t).makeImageSnapshot().save(sys.argv[3], skia.kPNG); sys.exit()
    out = sys.argv[1] if len(sys.argv) > 1 else 'build/video2_silent.mp4'
    from multiprocessing import Pool
    n = int(round(DUR * FPS))
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS),
                           '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p',
                           '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    with Pool(4, initializer=_init) as pool:
        for k, bts in enumerate(pool.imap(frame_bytes, range(n), chunksize=6)):
            ff.stdin.write(bts)
            if k % 120 == 0: print(f'frame {k}/{n}', flush=True)
    ff.stdin.close(); ff.wait()
    print('fertig', out)
