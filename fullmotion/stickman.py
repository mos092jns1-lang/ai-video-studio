# -*- coding: utf-8 -*-
"""شخصية ستيك مان بهيكل عظمي كامل — حركة حقيقية: مشي/حمل/إشارة/صدمة/تحية/كلام.
الزوايا: 0 = لأسفل، موجب = للأمام (اتجاه facing). مزامنة فم مع الصوت + رمش عيون."""
import math
from engine import Cam, line, ell, poly, parc, ptext, clamp

def mouth_at(t, wtimes):
    """فتح الفم من توقيتات الكلمات المنطوقة (مزامنة شفاه حقيقية)."""
    for (t0, t1) in wtimes:
        if t0 <= t < t1:
            jitter = 0.5 + 0.5 * math.sin((t - t0) * 6.3)
            return clamp(0.35 + 0.65 * abs(math.sin(t * math.pi * 13)) * jitter, 0.1, 1.0)
    return 0.0

def blink_at(t, period=3.1, offset=0.5):
    ph = (t + offset) % period
    return 1.0 if ph < 0.13 else 0.0

class Stickman:
    def __init__(self, color=(38, 33, 52), skin=(243, 197, 151), lw=13, scale=1.0):
        self.color, self.skin, self.lw, self.scale = color, skin, lw, scale

    def _pose(self, name, t):
        sw = math.sin(t * 1.7) * 0.05
        if name == "idle":
            return dict(ra1=0.14 + sw, ra2=0.06, la1=-0.10 - sw, la2=-0.04,
                        rl1=0.05, rl2=-0.16, ll1=-0.05, ll2=-0.06, lean=0.02, tilt=0.02,
                        bob=math.sin(t * 2.1) * 3)
        if name == "walk":
            ph = t * math.pi * 2 * 1.65
            kb = lambda s: 0.16 + 0.78 * max(0.0, math.sin(s + 2.3))
            return dict(ra1=0.55 * math.sin(ph), ra2=0.55 * math.sin(ph) + 0.18,
                       la1=-0.55 * math.sin(ph), la2=-0.55 * math.sin(ph) - 0.10,
                       rl1=0.62 * math.sin(ph), rl2=0.62 * math.sin(ph) - kb(ph),
                       ll1=-0.62 * math.sin(ph), ll2=-0.62 * math.sin(ph) - kb(ph + math.pi),
                       lean=0.10, tilt=0.03, bob=abs(math.cos(ph)) * 7)
        if name == "carry":
            wob = math.sin(t * 3.0) * 0.04
            return dict(ra1=1.02 + wob, ra2=1.55, la1=1.30 - wob, la2=1.78,
                       rl1=0.10, rl2=-0.14, ll1=-0.12, ll2=-0.20, lean=0.12, tilt=0.05,
                       bob=math.sin(t * 5.2) * 3)
        if name == "point":
            return dict(ra1=1.48 + 0.05 * math.sin(t * 2.6), ra2=1.60, la1=-0.12, la2=-0.05,
                        rl1=0.06, rl2=-0.12, ll1=-0.08, ll2=-0.10, lean=0.05, tilt=0.02,
                        bob=math.sin(t * 2.2) * 2)
        if name == "shocked":
            return dict(ra1=2.55, ra2=3.05, la1=-2.55, la2=-3.05,
                        rl1=0.14, rl2=-0.30, ll1=-0.20, ll2=-0.05, lean=-0.11, tilt=-0.07,
                        bob=0)
        if name == "wave":
            return dict(ra1=2.72, ra2=2.72 + 0.55 * math.sin(t * 7.5), la1=-0.14, la2=-0.06,
                        rl1=0.05, rl2=-0.12, ll1=-0.06, ll2=-0.08, lean=0.02, tilt=0.05,
                        bob=math.sin(t * 3.2) * 2.5)
        if name == "talk":
            return dict(ra1=1.18 + 0.16 * math.sin(t * 3.1), ra2=0.62 + 0.34 * math.sin(t * 3.9 + 1),
                        la1=-0.16, la2=-0.08, rl1=0.05, rl2=-0.12, ll1=-0.06, ll2=-0.08,
                        lean=0.03, tilt=0.02, bob=math.sin(t * 2.4) * 2.5)
        return self._pose("idle", t)

    def draw(self, d, cam: Cam, hip, t, pose="idle", facing=1, mouth=0.0, blink=0.0,
             nemes=False, block=False, ground=None, scared=False):
        s, f = self.scale, facing
        P = self._pose(pose, t)
        hip = (hip[0], hip[1] + P.get("bob", 0) * s)
        lean, tilt = P.get("lean", 0), P.get("tilt", 0)
        lw = self.lw

        # ظل
        gy = (ground if ground is not None else hip[1] + 150 * s)
        ell(d, cam, (hip[0], gy + 14 * s), 78 * s, fill=(94, 62, 40), ry=13 * s)

        def limb(j, l, a1, l2, a2):
            k = (j[0] + math.sin(a1 * f) * l * s, j[1] + math.cos(a1 * f) * l * s)
            e = (k[0] + math.sin(a2 * f) * l2 * s, k[1] + math.cos(a2 * f) * l2 * s)
            return k, e

        neck = (hip[0] + math.sin(lean) * 118 * s * f, hip[1] - math.cos(lean) * 118 * s)
        head = (neck[0] + math.sin(lean + tilt) * 54 * s * f, neck[1] - math.cos(lean + tilt) * 54 * s)
        kneeL, footL = limb(hip, 76, P["ll1"], 72, P["ll2"])
        kneeR, footR = limb(hip, 76, P["rl1"], 72, P["rl2"])

        # النمس الفرعوني (خلف الرأس)
        if nemes:
            poly(d, cam, [(head[0] - 48 * s, head[1] - 26 * s), (head[0] + 48 * s, head[1] - 26 * s),
                          (head[0] + 38 * s, head[1] + 55 * s), (head[0] - 38 * s, head[1] + 55 * s)],
                 fill=(214, 166, 74))
            line(d, cam, (head[0] - 42 * s, head[1] + 8 * s), (head[0] + 42 * s, head[1] + 8 * s), 6 * s, (46, 74, 146))

        # أرجل + جذع
        line(d, cam, hip, kneeL, lw, self.color); line(d, cam, kneeL, footL, lw * 0.9, self.color)
        line(d, cam, hip, kneeR, lw, self.color); line(d, cam, kneeR, footR, lw * 0.9, self.color)
        line(d, cam, hip, neck, lw * 1.15, self.color)

        # ذراع خلفية ثم أمامية
        elbA, handA = limb(neck, 62, P["la1"], 58, P["la2"])
        elbB, handB = limb(neck, 62, P["ra1"], 58, P["ra2"])
        line(d, cam, neck, elbA, lw * 0.95, self.color); line(d, cam, elbA, handA, lw * 0.85, self.color)
        # الكتلة الحجرية التي يحملها
        if block:
            bx, by = (handA[0] + handB[0]) / 2, (handA[1] + handB[1]) / 2
            ang = math.sin(t * 3.0) * 0.05
            hw, hh = 74 * s, 54 * s
            pts = []
            for dx, dy in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)):
                pts.append((bx + dx * math.cos(ang) - dy * math.sin(ang),
                            by + dx * math.sin(ang) + dy * math.cos(ang)))
            poly(d, cam, pts, fill=(198, 152, 98), outline=(120, 82, 48), w=4)
            line(d, cam, pts[0], ((pts[2][0] + pts[3][0]) / 2, (pts[2][1] + pts[3][1]) / 2), 2, (120, 82, 48))
        line(d, cam, neck, elbB, lw * 0.95, self.color); line(d, cam, elbB, handB, lw * 0.85, self.color)
        ell(d, cam, handA, 9 * s, fill=self.skin); ell(d, cam, handB, 9 * s, fill=self.skin)

        # الرأس والوجه
        ell(d, cam, head, 41 * s, fill=self.skin, outline=self.color, w=3)
        ex = 15 * s * f
        e1 = (head[0] + ex * 0.45, head[1] - 7 * s); e2 = (head[0] + ex * 1.15, head[1] - 7 * s)
        er = (7.0 if scared else 4.6) * s
        for e in (e1, e2):
            if blink > 0.6:
                line(d, cam, (e[0] - 5 * s, e[1]), (e[0] + 5 * s, e[1]), 3 * s, (40, 30, 45))
            else:
                ell(d, cam, e, er, fill=(40, 30, 45))
        # حواجب
        brow_up = 14 * s if scared else 9 * s
        line(d, cam, (e1[0] - 6 * s, e1[1] - brow_up), (e1[0] + 6 * s, e1[1] - brow_up + (2 * s if not scared else -2 * s)), 3 * s, (60, 45, 40))
        line(d, cam, (e2[0] - 6 * s, e2[1] - brow_up + (2 * s if not scared else -2 * s)), (e2[0] + 6 * s, e2[1] - brow_up), 3 * s, (60, 45, 40))
        # الفم (مزامنة شفاه)
        mc = (head[0] + 12 * s * f, head[1] + 18 * s)
        if mouth < 0.14:
            parc(d, cam, mc, 14 * s, 20, 160, 3.5 * s, (120, 40, 40))
        else:
            ell(d, cam, mc, (13 + 4 * mouth) * s, fill=(120, 40, 40), ry=(4 + 16 * mouth) * s)
        # عرق الصدمة
        if scared:
            dpy = ((t * 80) % 26)
            ell(d, cam, (head[0] - 50 * s, head[1] - 20 * s + dpy), 6 * s, fill=(120, 190, 235))
