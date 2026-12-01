#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
08_produce_short.py — الإنتاج المحلي الكامل للشورتس بدون أي خطوة يدوية
====================================================================
يحوّل ملف بيانات الشورت (data/episodes/sXX.json) إلى فيديو نهائي جاهز للرفع:

  1) صورة سينمائية لكل مشهد بالذكاء الاصطناعي (z-ai CLI — 768×1344 عمودي)
  2) تعليق صوتي بالعامية المصرية عبر edge-tts (ar-EG-ShakirNeural افتراضياً)
     — استدعاء داخل العملية + تثبيت تلقائي للحزمة عند غيابها (مناعة ضد إعادة تهيئة البيئة)
  3) تركيب إطار 1080×1920 بهوية القناة: خط Tajawal، تسمية توضيحية ذهبية،
     تدرجات وتعتيم وحدة سينمائية وحبيبات فيلم وشريط الهوية السماوي
  4) موسيقى توتر مولّدة محلياً (درون + نبضات قلب) إن لم توجد موسيقى
  5) حركة كاميرا Ken Burns (زوم داخل/خارج متناوب) ومونتاج نهائي H.264

الاستخدام:
    python modules/08_produce_short.py --ep s01
    python modules/08_produce_short.py --ep s02 --skip-images   # إعادة استخدام الصور
    python modules/08_produce_short.py --ep s01 --skip-vo      # بدون تعليق صوتي
    python modules/08_produce_short.py --bgm-only               # توليد الموسيقى فقط

المخرجات:
    output/<ep>_short_final.mp4        الفيديو النهائي 1080×1920
    assets/ep_imgs/<ep>/bg_XX.png      صور المشاهد الخام
    assets/ep_imgs/<ep>/still_XX.png    إطارات مركبة (للمصغرات)
    assets/music/bgm_dark.wav + bg.mp3  موسيقى الخلفية
"""

import argparse
import json
import math
import subprocess
import sys
import time
import wave
from pathlib import Path

import numpy as np
from PIL import (Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont,
                 features)

try:
    import yaml
except ImportError:
    sys.exit("ثبّت المتطلبات: pip install PyYAML")

try:
    from moviepy import (AudioFileClip, CompositeAudioClip, CompositeVideoClip,
                         ImageClip, afx, concatenate_videoclips)
except ImportError:
    sys.exit("ثبّت المتطلبات: pip install moviepy")

ROOT = Path(__file__).resolve().parent.parent
W, H = 1080, 1920                     # مقاس الشورت العمودي
IMG_SIZE = "768x1344"                  # مقاس توليد الصور (مضاعف 32)

# هوية القناة (BRANDING.md)
GOLD = (255, 199, 74)                 # #FFC74A
CYAN = (108, 222, 235)                # #6CDEEB
WHITE = (245, 245, 250)               # #F5F5FA
NAVY_TOP = (26, 14, 60)               # #1A0E3C
NAVY_BOTTOM = (13, 18, 48)            # #0D1230

FONT_DIR = ROOT / "assets" / "fonts"
FONT_FILES = ["Tajawal-ExtraBold.ttf", "Tajawal-Bold.ttf"]
FONT_URL = ("https://raw.githubusercontent.com/google/fonts/main/"
            "ofl/tajawal/%s")

if features.check("raqm"):
    AR_KW = {"direction": "rtl", "language": "ar"}
else:
    AR_KW = {}
    import arabic_reshaper
    from bidi.algorithm import get_display


def shape_ar(text):
    """إعداد النص العربي للعرض (raqm أولاً وإلا reshaper+bidi)."""
    if features.check("raqm"):
        return text
    return get_display(arabic_reshaper.reshape(text))


def ensure_fonts():
    """تنزيل خط الهوية إن لم يكن موجوداً."""
    FONT_DIR.mkdir(parents=True, exist_ok=True)
    ok = all((FONT_DIR / f).exists() for f in FONT_FILES)
    if ok:
        return
    print("تنزيل خط الهوية Tajawal (مرة واحدة)…")
    for f in FONT_FILES:
        dest = FONT_DIR / f
        if dest.exists():
            continue
        try:
            subprocess.run(
                ["curl", "-sL", "--max-time", "60", "-o", str(dest),
                 FONT_URL % f], check=True, timeout=90)
        except Exception as e:  # noqa: BLE001
            print("تعذر تنزيل الخط:", e)
    if not (FONT_DIR / FONT_FILES[0]).exists():
        sys.exit("خط الهوية مفقود — نزّل Tajawal يدوياً إلى assets/fonts/")


def run_cmd(cmd, timeout=240):
    """تشغيل أمر خارجي وإرجاع (نجاح, مخرجات)."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode == 0, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired:
        return False, "انتهت المهلة"


def ffprobe_duration(path):
    ok, out = run_cmd(["ffprobe", "-v", "error", "-show_entries",
                       "format=duration", "-of", "csv=p=0", str(path)], 30)
    try:
        return float(out.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return 0.0


def gen_ai_image(prompt, out_path, retries=2):
    """توليد صورة المشهد — ترجع True عند النجاح."""
    if out_path.exists():
        return True
    for attempt in range(1, retries + 1):
        ok, log = run_cmd(["z-ai", "image", "-p", prompt,
                           "-o", str(out_path), "-s", IMG_SIZE])
        if ok and out_path.exists():
            try:
                im = Image.open(out_path)
                im.verify()
                return True
            except Exception:  # noqa: BLE001
                pass
        print("  محاولة %d فشلت للمشهد (%s)" %
              (attempt, out_path.name))
        time.sleep(2)
    return False


def _ensure_edge_tts():
    """التأكد من توفر حزمة edge-tts وتثبيتها تلقائياً إن غابت (مناعة ضد إعادة تهيئة البيئة)."""
    try:
        import edge_tts  # noqa: F401
        return True
    except ImportError:
        pass
    print("  تثبيت edge-tts تلقائياً (مرة واحدة)…")
    ok, log = run_cmd([sys.executable, "-m", "pip", "install",
                       "-q", "edge-tts"], 300)
    if not ok:
        print("  فشل تثبيت edge-tts:", log.strip()[-200:])
        return False
    try:
        import edge_tts  # noqa: F401
        return True
    except ImportError:
        return False


def _tts_save(text, voice, rate, out_path):
    """توليد الصوت داخل العملية نفسها (بدون الاعتماد على مسار edge-tts التنفيذي)."""
    import asyncio
    import edge_tts

    async def _run():
        com = edge_tts.Communicate(text, voice, rate=rate)
        await com.save(str(out_path))

    asyncio.run(_run())


def gen_vo(text, voice, rate, out_path, retries=2):
    """توليد التعليق الصوتي المصري — ترجع المدة بالثواني أو 0."""
    if out_path.exists():
        d = ffprobe_duration(out_path)
        return d if d > 0.3 else 0.0
    if not _ensure_edge_tts():
        print("  ! حزمة edge-tts غير متاحة — سيتواصل الإنتاج بدون تعليق صوتي")
        return 0.0
    for attempt in range(1, retries + 1):
        try:
            _tts_save(text, voice, rate, out_path)
            d = ffprobe_duration(out_path)
            if d > 0.3:
                return d
        except Exception as e:  # noqa: BLE001
            print("    سجل edge-tts:", str(e)[:160])
        time.sleep(2)
    return 0.0


# ---------------------------------------------------------------- الموسيقى
def make_bgm(path_wav, seconds=60, sr=44100):
    """موسيقى توتر مولّدة محلياً: درون منخفض + نبضات قلب بطيئة (رويالتي فري)."""
    t = np.arange(int(sr * seconds)) / sr
    drone = (0.40 * np.sin(2 * np.pi * 55 * t)
             + 0.26 * np.sin(2 * np.pi * 82.41 * t)
             + 0.16 * np.sin(2 * np.pi * 110 * t)
             + 0.08 * np.sin(2 * np.pi * 164.81 * t))
    drone *= 0.72 + 0.28 * np.sin(2 * np.pi * 0.12 * t + 0.6)

    beat = np.zeros_like(t)
    period = 1.35
    for k in range(int(seconds / period)):
        i0 = int(k * period * sr)
        dur = int(0.28 * sr)
        if i0 + dur >= len(beat):
            break
        tt = np.arange(dur) / sr
        env = np.exp(-tt / 0.10)
        freq = 62.0 * np.exp(-tt / 0.05) + 38.0
        beat[i0:i0 + dur] += 0.38 * env * np.sin(2 * np.pi * np.cumsum(freq) / sr)

    audio = drone + beat
    audio = audio / (np.max(np.abs(audio)) + 1e-9) * 0.82

    # عرض ستيريو خفيف (تأخير هااس)
    delay = int(0.014 * sr)
    left = audio
    right = np.concatenate([np.zeros(delay), audio[:-delay]])
    stereo = np.stack([left, right], axis=1)
    pcm = (np.clip(stereo, -1, 1) * 32767).astype(np.int16)

    path_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path_wav), "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(sr)
        f.writeframes(pcm.tobytes())

    # نسخة mp3 لوحدة الدمج 04 (للحلقات الطويلة)
    mp3 = path_wav.with_suffix(".mp3")
    run_cmd(["ffmpeg", "-y", "-v", "error", "-i", str(path_wav),
             "-b:a", "192k", str(mp3)], 120)
    print("موسيقى التوتر جاهزة:", path_wav.name, "+", mp3.name)


# ---------------------------------------------------------------- التركيب
def find_font(size):
    for f in FONT_FILES:
        p = FONT_DIR / f
        if p.exists():
            return ImageFont.truetype(str(p), size)
    raise SystemExit("خط الهوية مفقود — شغّل ensure_fonts")


def fit_cover(img, w, h):
    ratio = max(w / img.width, h / img.height)
    nw, nh = int(img.width * ratio + 0.5), int(img.height * ratio + 0.5)
    img = img.resize((nw, nh), Image.LANCZOS)
    left = (nw - w) // 2
    top = (nh - h) // 2
    return img.crop((left, top, left + w, top + h))


def vertical_gradient(w, h, top_rgba, bottom_rgba):
    grad = Image.new("RGBA", (1, h))
    px = grad.load()
    for y in range(h):
        t = y / max(1, h - 1)
        px[0, y] = tuple(int(c0 + (c1 - c0) * t)
                         for c0, c1 in zip(top_rgba, bottom_rgba))
    return grad.resize((w, h))


def add_vignette(img, strength=0.55):
    w, h = img.size
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = w / 2, h / 2
    d = np.sqrt(((xx - cx) / (w / 2)) ** 2 + ((yy - cy) / (h / 2)) ** 2)
    alpha = np.clip((d - 0.55) / 0.85, 0, 1) * strength * 255
    mask = Image.fromarray(np.uint8(np.clip(alpha, 0, 255)))
    black = Image.new("RGB", (w, h), (5, 3, 16))
    return Image.composite(black, img, mask)


def add_grain(img, amount=7):
    arr = np.asarray(img).astype(np.int16)
    noise = np.random.default_rng(7).integers(
        -amount, amount + 1, arr.shape[:2])[..., None]
    return Image.fromarray(np.clip(arr + noise, 0, 255).astype(np.uint8))


def wrap_caption(text, font, draw, max_width):
    """تقسيم التسمية إلى أسطر تتناسب مع العرض (مع الحفاظ على فواصل \n)."""
    lines = []
    for para in text.split("\n"):
        para = para.strip()
        if not para:
            continue
        cur = ""
        for word in para.split():
            cand = (cur + " " + word).strip()
            if draw.textlength(shape_ar(cand), font=font, **AR_KW) <= max_width:
                cur = cand
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    return lines


def draw_caption(img, caption, y_block_center=1400):
    """تسمية توضيحية ذهبية عريضة بحدود سوداء وظل ناعم."""
    d = ImageDraw.Draw(img)
    size = 92
    max_w = int(W * 0.86)
    while size >= 56:
        font = find_font(size)
        lines = wrap_caption(caption, font, d, max_w)
        if len(lines) <= 3 and all(
                d.textlength(shape_ar(l), font=font, **AR_KW) <= max_w
                for l in lines):
            break
        size -= 6
    font = find_font(size)
    lines = wrap_caption(caption, font, d, max_w)

    line_h = int(size * 1.32)
    block_h = line_h * len(lines)
    y = y_block_center - block_h // 2

    for line in lines:
        txt = shape_ar(line)
        tw = d.textlength(txt, font=font, **AR_KW)
        x = (W - tw) / 2
        # ظل ناعم ثم حدود سوداء ثم النص الذهبي
        shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ds = ImageDraw.Draw(shadow)
        ds.text((x, y + 7), txt, font=font, fill=(0, 0, 0, 190), **AR_KW)
        shadow = shadow.filter(ImageFilter.GaussianBlur(6))
        img.paste(Image.alpha_composite(img.convert("RGBA"),
                                        shadow).convert("RGB"), (0, 0))
        d = ImageDraw.Draw(img)
        d.text((x, y), txt, font=font, fill=GOLD + (255,),
               stroke_width=7, stroke_fill=(8, 8, 16, 255), **AR_KW)
        y += line_h


def compose_frame(bg_img, caption):
    """تركيب الإطار النهائي 1080×1920 بهوية القناة."""
    img = fit_cover(bg_img, W, H).convert("RGB")
    img = img.filter(ImageFilter.SHARPEN)
    img = ImageEnhance.Color(img).enhance(1.06)
    img = ImageEnhance.Contrast(img).enhance(1.06)
    img = ImageEnhance.Brightness(img).enhance(0.97)

    # تعتيم علوي خفيف وسفلي قوي لوضوح النص (طبقات كاملة المقاس)
    full_top = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    full_top.paste(vertical_gradient(W, 340, (8, 6, 24, 130), (8, 6, 24, 0)), (0, 0))
    full_bottom = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    full_bottom.paste(vertical_gradient(W, 700, (6, 5, 18, 0), (6, 5, 18, 225)), (0, H - 700))
    img = Image.alpha_composite(img.convert("RGBA"), full_top)
    img = Image.alpha_composite(img, full_bottom)

    img = add_vignette(img.convert("RGB"), 0.5)
    img = add_grain(img, 6)

    draw_caption(img, caption)

    # شريط الهوية السماوي أسفل الإطار
    d = ImageDraw.Draw(img)
    d.rectangle([0, H - 12, W, H], fill=CYAN)
    return img


def brand_card(caption):
    """كارت الختام بهوية القناة (بديل صورة الذكاء الاصطناعي)."""
    img = vertical_gradient(W, H, NAVY_TOP + (255,), NAVY_BOTTOM + (255,))
    # توهج ذهبي مركزي خفيف
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow)
    dg.ellipse([W * 0.18, H * 0.30, W * 0.82, H * 0.56],
               fill=(255, 199, 74, 26))
    glow = glow.filter(ImageFilter.GaussianBlur(60))
    img = Image.alpha_composite(img, glow)

    d = ImageDraw.Draw(img)
    # اسم القناة
    f_big = find_font(170)
    name = shape_ar("خيال")
    tw = d.textlength(name, font=f_big, **AR_KW)
    d.text(((W - tw) / 2, H * 0.335), name, font=f_big,
           fill=GOLD + (255,), stroke_width=2,
           stroke_fill=(120, 84, 20, 255), **AR_KW)
    # الاسم اللاتيني
    f_lat = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)
    lat = "K  H  A  Y  A  L     A  I"
    tw = d.textlength(lat, font=f_lat)
    d.text(((W - tw) / 2, H * 0.335 + 210), lat, font=f_lat, fill=CYAN)

    img = add_grain(img.convert("RGB"), 5)
    draw_caption(img, caption, y_block_center=int(H * 0.60))
    d = ImageDraw.Draw(img)
    d.rectangle([0, H - 12, W, H], fill=CYAN)
    return img


# ---------------------------------------------------------------- الإنتاج
def build_clip(frame_path, duration, motion):
    """مشهد ثابت + حركة Ken Burns (زوم داخل/خارج)."""
    base = ImageClip(str(frame_path)).with_duration(duration)

    if motion == "in":
        def factor(t, d=duration):
            return 1.0 + 0.11 * (t / d)
    else:
        def factor(t, d=duration):
            return 1.11 - 0.11 * (t / d)

    zoomed = base.resized(factor)
    return CompositeVideoClip(
        [zoomed.with_position("center")], size=(W, H)).with_duration(duration)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", required=True, help="رمز الشورت مثل s01")
    ap.add_argument("--skip-images", action="store_true",
                    help="إعادة استخدام صور المشاهد الموجودة")
    ap.add_argument("--skip-vo", action="store_true",
                    help="إنتاج بدون تعليق صوتي (نص + موسيقى فقط)")
    ap.add_argument("--bgm-only", action="store_true",
                    help="توليد موسيقى التوتر فقط ثم الخروج")
    ap.add_argument("--bgm-volume", type=float, default=0.17,
                    help="مستوى موسيقى الخلفية (افتراضي 0.17)")
    args = ap.parse_args()

    ensure_fonts()

    bgm_wav = ROOT / "assets" / "music" / "bgm_dark.wav"
    if args.bgm_only:
        make_bgm(bgm_wav)
        return
    if not bgm_wav.exists():
        make_bgm(bgm_wav)

    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    fps = cfg.get("video", {}).get("fps", 30)

    src = ROOT / "data" / "episodes" / ("%s.json" % args.ep)
    if not src.exists():
        sys.exit("ملف بيانات الشورت غير موجود: %s" % src)
    ep = json.loads(src.read_text(encoding="utf-8"))

    voice = ep.get("voice", "ar-EG-ShakirNeural")
    rate = ep.get("voice_rate", "-4%")
    style = ep.get("style_tokens", "")
    work = ROOT / "assets" / "ep_imgs" / args.ep
    work.mkdir(parents=True, exist_ok=True)

    scenes = ep.get("scenes", [])
    if not scenes:
        sys.exit("لا توجد مشاهد في %s" % src)
    print("الشورت: %s | المشاهد: %d | الصوت: %s" %
          (ep.get("title_hint", args.ep), len(scenes), voice))

    # 1) توليد الأصول: صور + تعليق صوتي
    infos = []
    for sc in scenes:
        sid = sc.get("id", len(infos) + 1)
        bg_path = work / ("bg_%02d.png" % sid)
        vo_path = work / ("vo_%02d.mp3" % sid)

        if sc.get("card") == "brand":
            bg_ok = False  # كارت هوية محلي — لا يحتاج صورة
        elif args.skip_images and bg_path.exists():
            bg_ok = True
        else:
            prompt = "%s, %s" % (sc["bg_prompt"], style)
            bg_ok = gen_ai_image(prompt, bg_path)
            print("  [صورة %02d] %s" % (sid, "جاهزة" if bg_ok else "فشلت — سيُستخدم كارت الهوية"))

        vo_dur = 0.0
        if not args.skip_vo and sc.get("vo"):
            print("  [صوت %02d] %s" % (sid, sc["vo"][:36]))
            vo_dur = gen_vo(sc["vo"], voice, rate, vo_path)
            if vo_dur == 0.0:
                print("  ! تعذّر توليد الصوت للمشهد %02d — سيستمر بدون تعليق" % sid)

        infos.append({"scene": sc, "bg": bg_path if bg_ok else None,
                      "vo": vo_path if vo_dur > 0 else None,
                      "vo_dur": vo_dur})

    # 2) مدد المشاهد
    for it in infos:
        lead, tail = 0.30, 0.40
        if it["vo_dur"] > 0:
            it["dur"] = max(2.6, it["vo_dur"] + lead + tail)
        else:
            it["dur"] = 3.8
    total = sum(it["dur"] for it in infos)
    print("\nمدد المشاهد: " +
          " | ".join("%.1f" % it["dur"] for it in infos))
    print("المدة الكلية: %.1f ثانية (الحد 45)" % total)
    if total > 45:
        print("تنبيه: المدة تجاوزت 45 ثانية — راجع نصوص التعليق أو قصّ لاحقاً")

    # 3) تركيب الإطارات
    print("\nتركيب الإطارات 1080×1920…")
    for it in infos:
        sc = it["scene"]
        sid = sc.get("id")
        still = work / ("still_%02d.png" % sid)
        if still.exists():
            continue
        if sc.get("card") == "brand":
            frame = brand_card(sc["caption"])
        elif it["bg"] is not None:
            frame = compose_frame(Image.open(it["bg"]), sc["caption"])
        else:
            # بديل عند فشل التوليد: خلفية هوية داكنة
            frame = brand_card(sc["caption"])
        frame.save(still, "PNG")
        print("  إطار %02d جاهز" % sid)

    # 4) حركة الكاميرا + التجميع
    print("\nالمونتاج (حركة كاميرا + صوت + موسيقى)…")
    clips, audios, t_cursor = [], [], 0.0
    for i, it in enumerate(infos):
        sc = it["scene"]
        motion = sc.get("motion", "in" if i % 2 == 0 else "out")
        clips.append(build_clip(str(work / ("still_%02d.png" %
                                            sc.get("id"))), it["dur"], motion))
        if it["vo"] is not None:
            vo = AudioFileClip(str(it["vo"]))
            audios.append(vo.with_start(t_cursor + 0.30))
        t_cursor += it["dur"]

    final = concatenate_videoclips(clips, method="chain")

    bgm = (AudioFileClip(str(bgm_wav))
           .with_effects([afx.AudioLoop(duration=final.duration)])
           .with_effects([afx.MultiplyVolume(args.bgm_volume)])
           .with_effects([afx.AudioFadeIn(1.2), afx.AudioFadeOut(2.5)]))
    audios.append(bgm)
    final = final.with_audio(CompositeAudioClip(audios))

    out = ROOT / "output" / ("%s_short_final.mp4" % args.ep)
    out.parent.mkdir(parents=True, exist_ok=True)
    print("التصدير إلى:", out.name)
    final.write_videofile(
        str(out), codec="libx264", audio_codec="aac", fps=fps,
        preset="medium", threads=4, logger=None,
        ffmpeg_params=["-movflags", "+faststart"])

    print("\nاكتمل: %s | %.1f ثانية | %d مشهد" %
          (out.name, total, len(infos)))
    print("المصغرة المقترحة: assets/ep_imgs/%s/still_04.png" % args.ep)


if __name__ == "__main__":
    main()
