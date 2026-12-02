# -*- coding: utf-8 -*-
"""FullMotion 2D Engine — محرك تحريك إطاراً بإطار (حركة حقيقية كاملة).
كل إطار يُرسم برمجياً: كاميرا متحركة + جزيئات + كتابة يدوية + تايبوغرافي متزامن مع الصوت.
لا صور ثابتة ولا شرائح. ترسم في إحداثيات نهائية (1080x1920) مع Supersampling x2."""
import math, os, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SS = 2          # معامل الحدة (مضاد للتعرج)
W, H = 1080, 1920

# ---------------- Easing ----------------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def remap(t, t0, t1):
    if t1 <= t0: return 1.0
    return clamp((t - t0) / (t1 - t0))
def ease_in(t): return clamp(t) ** 3
def ease_out(t): return 1 - (1 - clamp(t)) ** 3
def ease_in_out(t): t = clamp(t); return t * t * (3 - 2 * t)
def ease_out_back(t):
    c1, c3 = 1.70158, 2.70158; u = clamp(t) - 1
    return 1 + c3 * u ** 3 + c1 * u ** 2
def ease_out_bounce(t):
    t = clamp(t); n1, d1 = 7.5625, 2.75
    if t < 1 / d1: return n1 * t * t
    if t < 2 / d1:
        t -= 1.5 / d1; return n1 * t * t + 0.75
    if t < 2.5 / d1:
        t -= 2.25 / d1; return n1 * t * t + 0.9375
    t -= 2.625 / d1; return n1 * t * t + 0.984375
def tween(t, kfs):
    """kfs: [(t, val, ease_fn?), ...] مرتبة زمنياً — استيفاء قيمة بين المفاتيح."""
    if t <= kfs[0][0]: return kfs[0][1]
    for i in range(len(kfs) - 1):
        t0, v0 = kfs[i][0], kfs[i][1]
        t1, v1 = kfs[i + 1][0], kfs[i + 1][1]
        e = kfs[i + 1][2] if len(kfs[i + 1]) > 2 else ease_in_out
        if t < t1: return v0 + (v1 - v0) * e((t - t0) / (t1 - t0))
    return kfs[-1][1]

# ---------------- العربية ----------------
_AR_MODE = None
def ar(text):
    """نص عربي صحيح للرسم في PIL:
    - مع مكتبة Raqm: النص الخام يُشكَّل ويُعرض تلقائياً (لا تستخدم get_display هنا!).
    - بدون Raqm: reshaper + get_display (المسار التقليدي)."""
    global _AR_MODE, _AR_R, _AR_G
    if _AR_MODE is None:
        from PIL import features
        if features.check("raqm"):
            _AR_MODE = "raqm"
        else:
            import arabic_reshaper
            from bidi.algorithm import get_display
            _AR_R, _AR_G = arabic_reshaper.reshape, get_display
            _AR_MODE = "legacy"
    if _AR_MODE == "raqm":
        return text
    return _AR_G(_AR_R(text))

FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "fonts")
FONT_PATHS = {
    "display": "Almarai-ExtraBold.ttf",
    "bold": "Almarai-Bold.ttf",
    "regular": "Almarai-Regular.ttf",
    "classic": "Amiri-Regular.ttf",
}
_FONTS = {}
def font(name, size):
    key = (name, int(size * SS))
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype(os.path.join(FONT_DIR, FONT_PATHS[name]), int(size * SS))
    return _FONTS[key]

# ---------------- كاميرا ----------------
class Cam:
    """مركز + زوم + اهتزاز. إحداثيات عالمية تُحوَّل لما يشبه إطار 1080x1920."""
    def __init__(self, cx=540.0, cy=960.0, z=1.0, dx=0.0, dy=0.0):
        self.cx, self.cy, self.z, self.dx, self.dy = cx, cy, z, dx, dy
    def pt(self, p):
        x = (p[0] - self.cx) * self.z + 540.0 + self.dx
        y = (p[1] - self.cy) * self.z + 960.0 + self.dy
        return (x * SS, y * SS)
    def s(self, v): return v * self.z * SS

def shake_at(t, t0, mag=14, dur=0.5):
    """اهتزاز كاميرا يبدأ عند t0 ويخفت."""
    u = t - t0
    if u < 0 or u > dur: return 0.0, 0.0
    k = (1 - u / dur) ** 2
    return math.sin(u * 72) * mag * k, math.cos(u * 61) * mag * k * 0.6

# ---------------- أدوات رسم ----------------
def line(d, cam, p1, p2, w, fill):
    d.line([cam.pt(p1), cam.pt(p2)], fill=fill, width=max(1, int(cam.s(w))), joint="curve")

def poly(d, cam, pts, fill=None, outline=None, w=3, close=True):
    P = [cam.pt(p) for p in pts]
    if close: P2 = P + [P[0]]
    else: P2 = P
    if fill: d.polygon(P, fill=fill)
    if outline: d.line(P2, fill=outline, width=max(1, int(cam.s(w))), joint="curve")

def ell(d, cam, c, r, fill=None, outline=None, w=3, ry=None):
    x, y = cam.pt(c); rr = cam.s(r)
    ry = rr if ry is None else cam.s(ry)
    d.ellipse([x - rr, y - ry, x + rr, y + ry], fill=fill,
              outline=outline, width=max(1, int(cam.s(w))) if outline else 0)

def rrect(d, cam, c, w, h, r, fill, outline=None, ow=3):
    x, y = cam.pt(c); ww, hh = cam.s(w), cam.s(h)
    d.rounded_rectangle([x - ww / 2, y - hh / 2, x + ww / 2, y + hh / 2],
                        radius=cam.s(r), fill=fill, outline=outline,
                        width=max(1, int(cam.s(ow))) if outline else 0)

def parc(d, cam, c, r, a0, a1, w, fill):
    x, y = cam.pt(c); rr = cam.s(r)
    d.arc([x - rr, y - rr, x + rr, y + rr], a0, a1, fill=fill, width=max(1, int(cam.s(w))))

def ptext(d, x, y, s, fname, size, fill, anchor="mm"):
    d.text((x * SS, y * SS), s, font=font(fname, size), fill=fill, anchor=anchor)

def text_len(d, s, fname, size):
    return d.textlength(s, font=font(fname, size)) / SS

def srect(d, x, y, w, h, fill, radius=0, outline=None, ow=2):
    """مستطيل بإحداثيات شاشة نهائية (بدون كاميرا)."""
    X, Y, Wd, Hh = x * SS, y * SS, w * SS, h * SS
    if radius > 0:
        d.rounded_rectangle([X, Y, X + Wd, Y + Hh], radius=radius * SS, fill=fill,
                            outline=outline, width=int(ow * SS) if outline else 0)
    else:
        d.rectangle([X, Y, X + Wd, Y + Hh], fill=fill,
                    outline=outline, width=int(ow * SS) if outline else 0)

# ---------------- الرندر ----------------
class Renderer:
    """يبث الإطارات خاماً إلى ffmpeg (بدون ملفات مؤقتة) ويخرج MP4 نقي 30fps."""
    def __init__(self, w, h, fps, out):
        self.w, self.h, self.fps = w, h, fps
        self.proc = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
             "-s", f"{w}x{h}", "-framerate", str(fps), "-i", "-",
             "-vcodec", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
             "-movflags", "+faststart", out], stdin=subprocess.PIPE)
        self.n = 0
    def frame(self, img):
        if SS != 1:
            img = img.resize((self.w, self.h), Image.LANCZOS)
        self.proc.stdin.write(img.tobytes()); self.n += 1
    def close(self):
        self.proc.stdin.close(); self.proc.wait(); return self.n

# ---------------- خلفيات ----------------
def vgrad(w, h, top, bot):
    t = np.array(top, np.float32); b = np.array(bot, np.float32)
    lins = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    ramp = (t[None, :] + (b - t)[None, :] * lins).astype(np.uint8)
    return Image.fromarray(np.broadcast_to(ramp[:, None, :], (h, w, 3)).copy())

def make_bg():
    """غروب صحراوي: تدرج + قمر + أهرامات بعيدة + كثبان."""
    img = Image.new("RGB", (W * SS, H * SS))
    img.paste(vgrad(W * SS, 760 * SS, (20, 20, 52), (99, 46, 96)), (0, 0))
    img.paste(vgrad(W * SS, (H - 760) * SS, (99, 46, 96), (212, 140, 86)), (0, 760 * SS))
    d = ImageDraw.Draw(img)
    # توهج القمر
    glow = Image.new("L", (320 * SS, 320 * SS), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([110 * SS, 110 * SS, 210 * SS, 210 * SS], fill=105)
    glow = glow.filter(ImageFilter.GaussianBlur(42 * SS))
    img.paste((255, 240, 210), (660 * SS, 140 * SS), glow)
    d.ellipse([800 * SS, 260 * SS, 852 * SS, 312 * SS], fill=(255, 248, 230))
    # أهرامات بعيدة
    for cx, bh in ((210, 150), (540, 205), (900, 130)):
        base = 1420
        d.polygon([(cx - bh, base), (cx, base - int(bh * 0.78)), (cx + bh, base)], fill=(62, 40, 82))
    # كثبان
    def dune(ybase, amp, phase, color):
        pts = [(x * SS, (ybase + amp * math.sin(x / 230 + phase)) * SS) for x in range(0, W + 1, 16)]
        pts += [(W * SS, H * SS), (0, H * SS)]
        d.polygon(pts, fill=color)
    dune(1440, 30, 0.0, (222, 158, 102))
    dune(1530, 24, 2.2, (233, 175, 116))
    d.rectangle([0, 1600 * SS, W * SS, H * SS], fill=(240, 193, 133))
    # نجوم
    rnd = random.Random(11)
    stars = [(rnd.uniform(0, W), rnd.uniform(50, 900), rnd.uniform(1.0, 2.6),
              rnd.uniform(0, 6.28), rnd.uniform(0.6, 2.6)) for _ in range(85)]
    return img, stars

def draw_stars(d, stars, t, cam, color=(255, 244, 214)):
    for (x, y, r, ph, fr) in stars:
        a = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * fr + ph))
        rr = max(1, int(cam.s(r * (0.7 + 0.5 * a))))
        px, py = cam.pt((x, y))
        c = tuple(int(v * a) for v in color)
        d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=c)

# ---------------- جزيئات ----------------
class Particles:
    def __init__(self, n, xr, yr, colors, vy=(10, 26), r=(1.5, 3.4), mode="sand"):
        self.mode = mode; self.items = []
        for _ in range(n):
            self.items.append(dict(
                x=random.uniform(*xr), y=random.uniform(*yr),
                vx=random.uniform(-14, 14), vy=random.uniform(*vy) * (1 if mode == "confetti" else random.choice([-1, 1])),
                r=random.uniform(*r), c=random.choice(colors),
                rot=random.uniform(0, 6.28), vr=random.uniform(-5, 5)))
    def step(self, dt):
        for it in self.items:
            it["x"] += it["vx"] * dt; it["y"] += it["vy"] * dt; it["rot"] += it["vr"] * dt
            if self.mode == "sand" and (it["y"] > 1500 or it["y"] < 200):
                it["y"] = random.uniform(400, 1300) if it["vy"] < 0 else random.uniform(250, 900)
                it["x"] = random.uniform(-40, W + 40)
            if self.mode == "confetti":
                it["vy"] += 420 * dt; it["vx"] += math.sin(it["y"] / 40 + it["rot"]) * 30 * dt
                if it["y"] > H + 60:
                    it["y"] = random.uniform(-400, -30); it["x"] = random.uniform(40, W - 40)
                    it["vy"] = random.uniform(80, 240)
    def draw(self, d, cam):
        for it in self.items:
            x, y = cam.pt((it["x"], it["y"])); r = cam.s(it["r"])
            if self.mode == "confetti":
                a = it["rot"]; dx, dy = r * 1.9, r * 0.75
                ca, sa = math.cos(a), math.sin(a)
                pts = [(x + dx * ca - dy * sa, y + dx * sa + dy * ca),
                       (x - dy * sa - dx * ca, y + dy * ca - dx * sa),
                       (x - dx * ca + dy * sa, y - dx * sa - dy * ca),
                       (x + dy * sa + dx * ca, y - dy * ca + dx * sa)]
                d.polygon(pts, fill=it["c"])
            else:
                rr = max(1, int(r))
                d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=it["c"])

# ---------------- كتابة يدوية (وايت بورد) ----------------
def partial_path(d, cam, pts, u, color, lw):
    """يرسم مساراً تدريجياً كأن يداً ترسمه الآن. يرجع موضع القلم أو None."""
    if u <= 0: return None
    pts = [cam.pt(p) for p in pts]
    wd = max(1, int(cam.s(lw)))
    if u >= 1:
        d.line(pts, fill=color, width=wd, joint="curve"); return None
    segs = len(pts) - 1
    fu = u * segs; nfull = int(fu)
    for i in range(nfull):
        d.line([pts[i], pts[i + 1]], fill=color, width=wd, joint="curve")
    k = fu - nfull
    if nfull < segs and k > 0:
        a, b = pts[nfull], pts[nfull + 1]
        tip = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
        d.line([a, tip], fill=color, width=wd, joint="curve")
        return tip
    return None

def pen(d, tip, cam, color_body=(236, 182, 92)):
    if tip is None: return
    x, y = tip; L = cam.s(52)
    d.polygon([(x, y), (x - L * 0.30, y - L * 0.9), (x - L * 0.52, y - L * 0.82)], fill=(60, 50, 70))
    d.polygon([(x - L * 0.30, y - L * 0.9), (x - L * 0.68, y - L * 1.75), (x - L * 0.52, y - L * 0.82)], fill=color_body)

# ---------------- تايبوغرافي متحرك ----------------
def fit_font(d, words, fname, size, gap, maxw):
    s = size
    for _ in range(6):
        f = font(fname, s)
        total = sum(d.textlength(ar(w), font=f) / SS for w in words) + gap * (len(words) - 1)
        if total <= maxw or s <= 22: return s, total
        s -= 5
    return s, total

def karaoke(d, y, words, wtimes, t, fname="bold", size=46,
            base=(255, 244, 225), ghost=(125, 112, 138), hi=(255, 199, 62)):
    """سطر كاريوكي متزامن: تظهر كل كلمة لحظة نطقها وتُضاء كلمة الآن."""
    s, total = fit_font(d, words, fname, size, 12, 980)
    items = []
    x = 540 + total / 2
    for w in words:
        sh = ar(w); tw = d.textlength(sh, font=font(fname, s)) / SS
        items.append((sh, x - tw / 2, tw, w)); x -= tw + 12
    for i, (sh, xc, tw, w) in enumerate(items):
        t0, t1 = wtimes[i] if i < len(wtimes) else (9e9, 9e9)
        if t < t0 - 0.30:
            col = ghost
        else:
            u = remap(t, t0 - 0.30, t0)
            col = tuple(int(g + (b - g) * ease_out(u)) for g, b in zip(ghost, base))
        ptext(d, xc, y, sh, fname, s, col)
        if t0 - 0.02 <= t < t1 + 0.10:
            srect(d, xc - tw / 2, y + s * 0.78, tw, 6, hi, radius=3)

def pop_word(img, d, xc, yc, sh, fname, size, t, t0, color, shadow=(30, 20, 40)):
    """كلمة تقفز بمرونة (scale + fade) — للعناوين الكبيرة."""
    u = remap(t, t0, t0 + 0.38)
    if u <= 0: return
    e = ease_out_back(u)
    f = font(fname, size)
    bb = d.textbbox((0, 0), sh, font=f)
    tw = (bb[2] - bb[0]) / SS + 10; th = (bb[3] - bb[1]) / SS + 10
    pad = 8
    layer = Image.new("RGBA", (int((tw + pad * 2) * SS), int((th + pad * 2) * SS)), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    alpha = int(255 * clamp(u * 1.5))
    ld.text(((-bb[0] + pad) * SS, (-bb[1] + pad) * SS), sh, font=f, fill=shadow + (int(alpha * 0.55),),
            stroke_width=int(3 * SS), stroke_fill=shadow + (int(alpha * 0.55),))
    ld.text(((-bb[0] + pad) * SS, (-bb[1] + pad) * SS), sh, font=f, fill=color + (alpha,))
    sc = 0.55 + 0.45 * e
    nw, nh = max(2, int(layer.width * sc)), max(2, int(layer.height * sc))
    layer = layer.resize((nw, nh), Image.BILINEAR)
    img.paste(layer, (int(xc * SS - nw / 2), int(yc * SS - nh / 2)), layer)

def counter_text(d, x, y, t, t0, t1, vmax, fname="display", size=170, color=(255, 244, 225)):
    u = ease_out(remap(t, t0, t1))
    if t < t0: return 0
    v = int(round(vmax * u))
    s = f"{v:,}"
    ptext(d, x, y, s, fname, size, color)
    return v

def icon_pop(d, cam, kind, c, r, t, t0, label=None):
    """أيقونات منبثقة (بيت/عيش/طبيب/تاج) بحركة ارتدادية + ميلان."""
    u = remap(t, t0, t0 + 0.45)
    if u <= 0: return
    e = ease_out_back(u)
    x, y = cam.pt(c); rr = cam.s(r * e)
    wob = 1.0 + (0.035 * math.sin((t - t0) * 9) if t - t0 < 1.0 else 0.0)
    rr *= wob
    if kind == "house":
        d.polygon([(x - rr, y), (x, y - rr), (x + rr, y)], fill=(214, 106, 74))
        d.rectangle([x - rr * 0.62, y, x + rr * 0.62, y + rr], fill=(238, 205, 154))
        d.rectangle([x - rr * 0.14, y + rr * 0.35, x + rr * 0.14, y + rr], fill=(120, 80, 60))
    elif kind == "bread":
        d.ellipse([x - rr, y - rr * 0.55, x + rr, y + rr * 0.55], fill=(232, 178, 106), outline=(150, 96, 52), width=max(1, int(rr * 0.09)))
        for k in (-0.45, 0, 0.45):
            d.line([x + rr * k, y - rr * 0.38, x + rr * k, y + rr * 0.38], fill=(150, 96, 52), width=max(1, int(rr * 0.07)))
    elif kind == "med":
        d.rounded_rectangle([x - rr, y - rr * 0.8, x + rr, y + rr * 0.8], radius=rr * 0.25, fill=(250, 250, 250))
        d.rounded_rectangle([x - rr * 0.16, y - rr * 0.56, x + rr * 0.16, y + rr * 0.56], radius=int(rr * 0.08), fill=(226, 58, 58))
        d.rounded_rectangle([x - rr * 0.52, y - rr * 0.18, x + rr * 0.52, y + rr * 0.18], radius=int(rr * 0.08), fill=(226, 58, 58))
    elif kind == "crown":
        d.polygon([(x - rr, y + rr * 0.5), (x - rr, y - rr * 0.2), (x - rr * 0.45, y + rr * 0.05),
                   (x, y - rr * 0.62), (x + rr * 0.45, y + rr * 0.05), (x + rr, y - rr * 0.2),
                   (x + rr, y + rr * 0.5)], fill=(247, 200, 76), outline=(140, 96, 30), width=max(1, int(rr * 0.06)))
    if label:
        lx, ly = cam.pt((c[0], c[1] + r + 44))
        ptext(d, lx / SS, ly / SS, ar(label), "bold", 34, (255, 244, 225))
