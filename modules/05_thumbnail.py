#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
05_thumbnail.py — توليد صور مصغرة عربية عالية التباين (1280x720)
- خلفية من صورة إطار الحلقة + تدرج تعتيم سفلي
- عنوان عربي كبير بخط عريض وحدود سوداء للوضوح
- يتطلب خطاً يدعم العربية (يبحث تلقائياً عن DejaVu Sans Bold أو ما يشابهه)

الاستخدام:
    python modules/05_thumbnail.py --ep ep01 --title "النص الكبير" \
        --bg scenes/ep01/still_01.jpg --out output/ep01_thumb1.png
"""

import argparse
from pathlib import Path

try:  # تُستخدمان فقط عند غياب raqm (انظر shape_ar)
    import arabic_reshaper
    from bidi.algorithm import get_display
except ImportError:  # raqm متوفر — لا حاجة إليهما
    arabic_reshaper = None
    get_display = None

from PIL import Image, ImageDraw, ImageFont, ImageFilter, features

_ROOT = Path(__file__).resolve().parent.parent
FONT_CANDIDATES = [
    str(_ROOT / "assets" / "fonts" / "Tajawal-ExtraBold.ttf"),
    str(_ROOT / "assets" / "fonts" / "Tajawal-Bold.ttf"),
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]

# لون شريط الهوية السماوي (#6CDEEB) — BRANDING.md
BRAND_CYAN = (108, 222, 235, 255)


def find_font(size):
    for p in FONT_CANDIDATES:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    raise SystemExit("لم أجد خطاً يدعم العربية — ثبّت DejaVu Sans أو حدد --font")


def shape_ar(text):
    """إعداد النص العربي للعرض الصحيح.
    الأولوية لمحرك raqm (تشكيل OpenType الكامل — الأدق)؛
    وإن لم يتوفر نستخدم reshaper+bidi كحل بديل.
    ملاحظة: عند توفر raqm نمرر النص الخام مع direction=rtl،
    لأن المرور على reshaper أولاً ينتج ترتيباً معكوساً مع بعض الخطوط.
    """
    if features.check("raqm"):
        return text  # النص الخام — يُمرر direction="rtl" عند الرسم
    if arabic_reshaper is None or get_display is None:
        raise SystemExit("لا يوجد raqm ولا arabic_reshaper — ثبّت أحدهما أولاً")
    return get_display(arabic_reshaper.reshape(text))


def text_kwargs():
    """وسائط الرسم المتوافقة مع shape_ar."""
    if features.check("raqm"):
        return {"direction": "rtl", "language": "ar"}
    return {}


def draw_gradient(img, height_ratio=0.55, max_alpha=215):
    """تعتيم متدرج من الأسفل لضمان وضوح النص."""
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    start = int(h * (1 - height_ratio))
    for y in range(start, h):
        t = (y - start) / max(1, h - start)
        alpha = int(max_alpha * (t ** 1.5))
        d.line([(0, y), (w, y)], fill=(0, 0, 0, alpha))
    return Image.alpha_composite(img.convert("RGBA"), overlay)


def fit_cover(img, w, h):
    """قص الصورة لتغطي المقاس المطلوب دون تشويه النسبة."""
    ratio = max(w / img.width, h / img.height)
    nw, nh = int(img.width * ratio + 0.5), int(img.height * ratio + 0.5)
    img = img.resize((nw, nh), Image.LANCZOS)
    left = (nw - w) // 2
    top = (nh - h) // 2
    return img.crop((left, top, left + w, top + h))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", required=True)
    ap.add_argument("--title", required=True, help="نص المصغرة — لا يتجاوز 4 كلمات")
    ap.add_argument("--bg", required=True, help="صورة إطار من الحلقة")
    ap.add_argument("--out", required=True)
    ap.add_argument("--font", default=None, help="مسار خط عربي بديل")
    ap.add_argument("--vertical", action="store_true",
                    help="مصغرة عمودية 1080×1920 للشورتس")
    args = ap.parse_args()

    W, H = (1080, 1920) if args.vertical else (1280, 720)
    base_size = 108 if args.vertical else 96
    bg = Image.open(args.bg).convert("RGB")
    img = fit_cover(bg, W, H)

    # طبقة حدة خفيفة لرفع التباين ثم تدرج سفلي
    img = img.filter(ImageFilter.SHARPEN)
    img = draw_gradient(img)

    d = ImageDraw.Draw(img)
    text = shape_ar(args.title.strip())
    tk = text_kwargs()

    # اختيار حجم الخط بحيث يناسب العرض
    size = base_size
    font = (ImageFont.truetype(args.font, size) if args.font else find_font(size))
    while d.textlength(text, font=font, **tk) > W - 140 and size > 44:
        size -= 6
        font = (ImageFont.truetype(args.font, size) if args.font else find_font(size))

    tw = d.textlength(text, font=font, **tk)
    x = (W - tw) / 2
    y = H - int(H * 0.30)
    d.text((x, y), text, font=font, fill=(255, 255, 255, 255),
           stroke_width=8, stroke_fill=(10, 10, 10, 255), **tk)

    # شريط لون سفلي صغير كلمسة هوية
    d.rectangle([0, H - 14, W, H], fill=BRAND_CYAN)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out, "PNG")
    print("حُفظت المصغرة:", str(out))


if __name__ == "__main__":
    main()
