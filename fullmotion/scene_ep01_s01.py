# -*- coding: utf-8 -*-
"""EP01-S01 — أول فيديو Shorts بحركة كاملة حقيقية: أسرار الأهرامات (لهجة مصرية).
7 مشاهد: هوك تايبوغرافي + كذبة تاريخية + أيقونات + كتابة حجرية + الهرم المنحني
+ عداد 3800 + دعوة اشتراك — كل إطار يُرسم برمجياً متزامناً مع الصوت.
التشغيل:  python scene_ep01_s01.py  → output/ep01_s01/final.mp4"""
import json, math, os, subprocess
from PIL import Image, ImageDraw
from engine import (W, H, SS, Cam, ar, ease_out, ease_in_out, ease_out_back, remap, clamp,
                    tween, line, poly, ell, parc, ptext, text_len, srect, Renderer, make_bg,
                    draw_stars, Particles, partial_path, pen, karaoke, pop_word,
                    counter_text, icon_pop, shake_at)
from stickman import Stickman, mouth_at, blink_at

HERE = os.path.dirname(os.path.abspath(__file__))
OUTD = os.path.abspath(os.path.join(HERE, "..", "output", "ep01_s01"))
FPS = 30

meta = json.load(open(os.path.join(OUTD, "timeline.json"), encoding="utf-8"))
L, SCHED, TOTAL = meta["lines"], meta["sched"], meta["total"]
N = int(round(TOTAL * FPS))

sm_point = Stickman(color=(42, 36, 58), scale=1.0)
sm_talk = Stickman(color=(42, 36, 58), scale=1.02)
sm_shock = Stickman(color=(42, 36, 58), scale=1.0)
sm_worker = Stickman(color=(52, 40, 60), scale=0.92)
sm_wave = Stickman(color=(42, 36, 58), scale=1.02)

def wt(ln): return [(w["t"], w["t"] + w["d"]) for w in ln["words"]]
def wtime(ln, pref, default=None):
    for w in ln["words"]:
        if w["w"].startswith(pref): return w["t"]
    return default
def punch_at(t, t0, amp=0.15, dur=0.9):
    u = t - t0
    if u < 0 or u > dur: return 0.0
    return amp * math.exp(-u * 4.5) * min(1.0, u * 10)
def sec_len(i): return (SCHED[i + 1] - SCHED[i]) if i < len(SCHED) - 1 else (TOTAL - SCHED[-1])

T_BEND = (wtime(L[4], "بنوا", 0.9) or 0.9) + 3.6 * 0.25
T_CLICK = wtime(L[6], "دلوقتي", 3.0) or 3.0

# ---------------- عناصر مرسومة ----------------
def draw_pyramid(d, cam, cx, base_y, h, u, lw=9):
    """هرم بنِسَب الجيزة يرتفع من الأرض بحركة ناعمة + وجه مضاء + طبقات حجرية."""
    hh = h * ease_out(u)
    if hh < 6: return
    hw = hh / 1.27
    apex, bl, br = (cx, base_y - hh), (cx - hw, base_y), (cx + hw, base_y)
    poly(d, cam, [apex, br, bl], fill=(194, 126, 70))
    poly(d, cam, [apex, br, (cx, base_y)], fill=(228, 160, 96))
    line(d, cam, bl, apex, lw, (117, 70, 38)); line(d, cam, apex, br, lw, (117, 70, 38))
    nl = max(2, int(hh / 66))
    for i in range(1, nl):
        y = base_y - hh * i / nl; k = 1 - i / nl
        line(d, cam, (cx - hw * k, y), (cx + hw * k, y), max(2, int(lw * 0.3)), (139, 86, 48))

# هندسة الهرم المنحني (زاوية 54 ثم 43 — مثل الأصلي في دهشور)
BL, BR = (150, 1650), (930, 1650)
BLN, BRN, APEX = (298, 1447), (782, 1447), (540, 1221)
def bent_edges(y):
    if y >= 1447:
        k = (y - 1447) / 203.0
        return 298 - 148 * k, 782 + 148 * k
    k = (y - 1221) / 226.0
    return 540 - 242 * k, 540 + 242 * k
def snake(y0=1618, y1=1256, step=46):
    pts, y, left = [], y0, True
    while y >= y1:
        xl, xr = bent_edges(y)
        pts.append((xl if left else xr, y)); pts.append((xr if left else xl, y))
        left = not left; y -= step
    return pts

# ---------------- المشاهد ----------------
def sec0(d, img, cam, tl, ln, t):
    draw_pyramid(d, cam, 540, 1660, 560, remap(tl, 0.35, 2.7), 10)
    pop_word(img, d, 540, 330, ar("استنى!"), "display", 54, tl, wtime(ln, "استنى", 0.1), (255, 199, 62))
    pop_word(img, d, 540, 450, ar("كل اللي تعرفه"), "display", 76, tl, wtime(ln, "كل", 0.5), (255, 244, 225))
    pop_word(img, d, 540, 560, ar("عن الأهرامات"), "display", 76, tl, wtime(ln, "الأهرامات", 1.6), (255, 244, 225))
    t_g = wtime(ln, "غلط", 3.4)
    pop_word(img, d, 540, 750, ar("غلط!"), "display", 175, tl, t_g, (255, 199, 62))
    if tl >= t_g + 0.1:
        sm_shock.draw(d, cam, (300, 1480), tl, pose="shocked", facing=1, scared=True,
                      mouth=0.62, blink=blink_at(tl, 3.1, 0.9), ground=1630)

def sec1(d, img, cam, tl, ln, t):
    t_abd = wtime(ln, "عبيد", 1.3)
    t_x = (wtime(ln, "مش", 1.1) or 1.1) + 0.18
    pop_word(img, d, 540, 740, ar("عبيد"), "display", 150, tl, t_abd, (255, 244, 225))
    tip = partial_path(d, cam, [(365, 640), (715, 840)], remap(tl, t_x, t_x + 0.30), (226, 58, 58), 26)
    pen(d, tip, cam)
    tip = partial_path(d, cam, [(715, 640), (365, 840)], remap(tl, t_x + 0.18, t_x + 0.48), (226, 58, 58), 26)
    pen(d, tip, cam)
    pop_word(img, d, 540, 1010, ar("كذبة تاريخية!"), "display", 84, tl, t_x + 0.58, (255, 199, 62))
    sm_point.draw(d, cam, (250, 1450), tl, pose="point", facing=1,
                  mouth=mouth_at(tl, wt(ln)), blink=blink_at(tl), ground=1600)

def sec2(d, img, cam, tl, ln, t):
    pop_word(img, d, 540, 430, ar("عمال مأجورين"), "display", 76, tl, wtime(ln, "عمال", 0.2), (255, 244, 225))
    icon_pop(d, cam, "bread", (250, 800), 78, tl, wtime(ln, "أكل", 2.0), "أكل")
    icon_pop(d, cam, "house", (540, 800), 84, tl, wtime(ln, "سكن", 3.0), "سكن")
    icon_pop(d, cam, "med", (830, 800), 82, tl, wtime(ln, "طب", 4.0), "طب")
    sm_talk.draw(d, cam, (540, 1430), tl, pose="talk", facing=1,
                 mouth=mouth_at(tl, wt(ln)), blink=blink_at(tl, 3.1, 1.2), ground=1580)
    sm_worker.draw(d, cam, (170, 1500), tl, pose="carry", facing=1, nemes=True, block=True, ground=1650)

def sec3(d, img, cam, tl, ln, t):
    rrect_fill = (199, 151, 97)
    from engine import rrect
    rrect(d, cam, (540, 880), 720, 430, 22, fill=rrect_fill, outline=(120, 82, 48), ow=7)
    line(d, cam, (250, 760), (830, 760), 4, (172, 126, 76))
    line(d, cam, (250, 1000), (830, 1000), 4, (172, 126, 76))
    # نقوش زخرفية
    for k in range(5):
        x = 330 + k * 105
        ell(d, cam, (x, 710), 13, outline=(150, 104, 56), w=4)
        line(d, cam, (x - 10, 722), (x + 10, 722), 4, (150, 104, 56))
    t_g = (wtime(ln, "بيسموا", 1.3) or 1.3) - 0.15
    s = ar("أصدقاء خوفو")
    tw = text_len(d, s, "display", 104)
    ptext(d, 540, 895, s, "display", 104, (250, 240, 214))
    u = remap(tl, t_g, t_g + 1.4)
    if u < 1:  # كشف من اليمين لليسار — باقي النص مغطى بلون الحجر
        srect(d, 540 - tw / 2 - 10, 895 - 76, tw * (1 - u) + 10, 152, rrect_fill)
        if u > 0: pen(d, ((540 + tw / 2 - tw * u) * SS, 918 * SS), cam)
    pop_word(img, d, 540, 1180, ar("مكتوبة على الحجارة!"), "bold", 48, tl, wtime(ln, "خوفو", 2.0) + 0.2, (255, 199, 62))
    sm_point.draw(d, cam, (185, 1445), tl, pose="point", facing=1,
                  mouth=mouth_at(tl, wt(ln)), blink=blink_at(tl, 3.1, 0.7), ground=1595)

def sec4(d, img, cam, tl, ln, t):
    t0o = wtime(ln, "بنوا", 0.9)
    od = 3.6
    u = remap(tl, t0o, t0o + od)
    t_b = (wtime(ln, "هيقع", 2.6) or 2.6)
    tip = partial_path(d, cam, [BR, BRN, APEX, BLN, BL], u, (255, 214, 120), 10)
    pen(d, tip, cam)
    uz = remap(tl, t0o + od * 0.5, t0o + od + 0.5)
    partial_path(d, cam, snake(), uz, (222, 170, 90), 4)
    pop_word(img, d, 900, 1575, ar("54°"), "display", 52, tl, t0o + od * 0.14, (255, 244, 225))
    pop_word(img, d, 762, 1318, ar("43°"), "display", 52, tl, t0o + od * 0.60, (255, 244, 225))
    if abs(tl - T_BEND) < 0.9:
        k = 1 - abs(tl - T_BEND) / 0.9
        ell(d, cam, (782, 1447), 34 + 26 * (1 - k), outline=(226, 58, 58), w=int(8 * k) + 2)
    pop_word(img, d, 540, 1000, ar("خافوا يقع!"), "display", 80, tl, t_b - 0.1, (226, 58, 58))
    pop_word(img, d, 540, 620, ar("الهرم المنحني"), "display", 92, tl, wtime(ln, "المنحني", 6.5), (255, 199, 62))
    if tl >= t_b:
        sm_shock.draw(d, cam, (205, 1460), tl, pose="shocked", facing=1, scared=True,
                      mouth=0.62, blink=blink_at(tl, 3.1, 0.9), ground=1610)

def sec5(d, img, cam, tl, ln, t):
    draw_pyramid(d, cam, 540, 1500, 330, remap(tl, 0.3, 2.4), 8)
    t_c = wtime(ln, "3800", 3.6)
    t_h = wtime(ln, "أطول", 1.4)
    for x, w in ((700, "أطول"), (558, "مبنى"), (448, "في"), (312, "العالم")):
        pop_word(img, d, x, 420, ar(w), "display", 66, tl, t_h + (0.12 if w == "العالم" else 0), (255, 244, 225))
    counter_text(d, 540, 810, tl, t_c, t_c + 1.5, 3800)
    pop_word(img, d, 540, 955, ar("سنة"), "display", 72, tl, t_c + 1.35, (255, 199, 62))
    icon_pop(d, cam, "crown", (540, 1120), 46, tl, t_c + 1.55)
    sm_talk.draw(d, cam, (860, 1490), tl, pose="talk", facing=-1,
                 mouth=mouth_at(tl, wt(ln)), blink=blink_at(tl, 3.1, 2.0), ground=1640)

def sec6(d, img, cam, tl, ln, t):
    t_sub = wtime(ln, "اشترك", 2.2)
    e = ease_out_back(remap(tl, t_sub, t_sub + 0.42))
    if e > 0.03:
        k = e * (1 + 0.028 * math.sin(tl * 6.2))
        bw, bh = max(8, 470 * k), max(8, 150 * k)
        srect(d, 540 - bw / 2, 900 - bh / 2, bw, bh, (230, 33, 23), radius=max(1, int(30 * k)))
        ptext(d, 585, 905, ar("اشترك"), "bold", max(6, int(74 * k)), (255, 255, 255))
        bx, by = 385 * SS, 905 * SS
        r = max(1, 26 * k * SS)
        d.ellipse([bx - r, by - r * 1.15, bx + r, by + r * 0.5], fill=(255, 255, 255))
        d.rectangle([bx - r, by - r * 0.1, bx + r, by + r * 0.5], fill=(255, 255, 255))
        d.ellipse([bx - r * 0.2, by + r * 0.5, bx + r * 0.2, by + r * 0.85], fill=(255, 255, 255))
        d.line([bx, by - r * 1.15, bx, by - r * 1.45], fill=(255, 255, 255), width=max(1, int(4 * k * SS)))
    u = (tl - T_CLICK) / 0.55
    if 0 <= u <= 1:
        r = 20 + 320 * ease_out(u); wd = max(2, int(9 * (1 - u) * SS))
        d.ellipse([(540 - r) * SS, (930 - r) * SS, (540 + r) * SS, (930 + r) * SS],
                  outline=(255, 255, 255), width=wd)
    pop_word(img, d, 540, 400, ar("عشان الجاي"), "display", 70, tl, wtime(ln, "عشان", 4.4), (255, 244, 225))
    pop_word(img, d, 540, 510, ar("أغرب بكتير!"), "display", 88, tl, wtime(ln, "أغرب", 5.2), (255, 199, 62))
    sm_wave.draw(d, cam, (800, 1430), tl, pose="wave", facing=1,
                 mouth=mouth_at(tl, wt(ln)), blink=blink_at(tl, 3.1, 0.3), ground=1575)

SECS = [sec0, sec1, sec2, sec3, sec4, sec5, sec6]

def cam_for(i, tl, t):
    c = Cam(540, 960, 1.0, math.sin(t * 0.9) * 2.0, math.cos(t * 1.13) * 1.7)
    if i == 0:
        c.z = tween(tl, [(0, 0.97, ease_out), (1.2, 1.035), (sec_len(0), 1.12)])
        c.cx = tween(tl, [(0, 540), (sec_len(0), 565)]); c.cy = 950
        c.z += punch_at(tl, wtime(L[0], "غلط", 3.4), 0.14)
    elif i == 1:
        c.z = 1.05 + punch_at(tl, (wtime(L[1], "مش", 1.1) or 1.1) + 0.18, 0.10); c.cy = 990
    elif i == 2:
        c.z = tween(tl, [(0, 1.0), (sec_len(2), 1.06)]); c.cy = 980
    elif i == 3:
        c.z = tween(tl, [(0, 1.0), (sec_len(3), 1.17)]); c.cx, c.cy = 540, 950
    elif i == 4:
        c.z = tween(tl, [(0, 1.09), (sec_len(4) * 0.55, 1.01), (sec_len(4), 0.95)]) + punch_at(tl, T_BEND, 0.12)
        c.cx, c.cy = 540, tween(tl, [(0, 1180), (sec_len(4), 1360)])
        dx, dy = shake_at(tl, T_BEND, 13, 0.55); c.dx += dx; c.dy += dy
    elif i == 5:
        c.z = tween(tl, [(0, 0.98), (sec_len(5), 1.07)]); c.cy = 950
    else:
        c.z = 1.03 + punch_at(tl, T_CLICK, 0.09)
        dx, dy = shake_at(tl, T_CLICK, 8, 0.4); c.dx += dx; c.dy += dy
    return c

def main():
    bg, stars = make_bg()
    white = Image.new("RGB", (W * SS, H * SS), (255, 250, 240))
    sand = Particles(46, (0, W), (300, 1480), [(255, 214, 150), (240, 190, 120), (255, 235, 190)])
    confetti = Particles(120, (40, W - 40), (-380, -30),
                         [(255, 199, 62), (226, 58, 58), (76, 175, 140), (255, 244, 225), (120, 150, 255)],
                         mode="confetti")
    vno = os.path.join(OUTD, "video_noaudio.mp4")
    rnd = Renderer(W, H, FPS, vno)
    for f in range(N):
        t = f / FPS
        i = 0
        for j in range(len(SCHED)):
            if t >= SCHED[j]: i = j
        tl = t - SCHED[i]
        img = bg.copy(); d = ImageDraw.Draw(img)
        cam = cam_for(i, tl, t)
        draw_stars(d, stars, t, cam)
        SECS[i](d, img, cam, tl, L[i], t)
        if i > 0:
            karaoke(d, 1745, [w["w"] for w in L[i]["words"]], wt(L[i]), tl, "bold", 44)
        if i == 6:
            confetti.step(1 / FPS); confetti.draw(d, cam)
        sand.step(1 / FPS); sand.draw(d, cam)
        srect(d, 0, 0, W * t / TOTAL, 6, (255, 199, 62))
        if tl < 0.12:
            img = Image.blend(white, img, ease_out(tl / 0.12))
        rnd.frame(img)
    n = rnd.close()
    final = os.path.join(OUTD, "final.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vno, "-i", os.path.join(OUTD, "mix.m4a"),
                    "-map", "0:v", "-map", "1:a", "-c", "copy", "-shortest", final], check=True)
    print(f"frames={n}  total={TOTAL:.2f}s  ->  {final}")

if __name__ == "__main__":
    main()
