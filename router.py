#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""الراوتر المعماري — يختار محرك الإنتاج تلقائياً لكل حلقة حسب نوعها،
تنفيذاً للمبدأ المعماري في دليل الحركة الكاملة (لا صور ثابتة أبداً).

الاستخدام:
    python router.py data/episodes/ep01_week1.json            # خطة أسبوع كاملة
    python router.py --type realistic --topic "عاصفة على الأهرامات"
يطبع لكل حلقة: المحرك المختار + أوامر التشغيل الفعلية + خطوات ما بعد الإنتاج."""
import argparse, json, sys, os

ROOT = os.path.dirname(os.path.abspath(__file__))

ENGINES = {
    "remotion-longform": {
        "name": "Remotion Longform (فيديو يومي 5 دقائق 16:9 — صوت ShakirNeural + مشاهد متعددة + SFX)",
        "run": ("cd remotion_studio && python3 generate_voice.py ../data/episodes/<EP>_script.json "
                "&& npx remotion render src/Root.tsx Longform out/<EP>.mp4"),
        "needs": "Node.js + Chrome Headless (ينزل تلقائياً) + edge-tts",
    },
    "fullmotion-2d": {
        "name": "FullMotion 2D (ستيك مان/وايت بورد/تايبوغرافي عربي)",
        "run": "cd fullmotion && python audio_vo.py && python scene_<EP>.py",
        "needs": "بدون GPU — يعمل هنا فوراً",
    },
    "manim": {
        "name": "Manim (شروحات رياضية/إحصائية بدقة)",
        "run": "XDG_DATA_HOME=/home/z/my-project/.cache/xdg manim -qh fullmotion/scene_<EP>.py <Class>",
        "needs": "بدون GPU",
    },
    "blender": {
        "name": "Blender 3D (كرتون 3D بكاميرات وشخصيات)",
        "run": "blender -b -P blender/<scene>.py   # محلياً Cycles-CPU أو Colab GPU",
        "needs": "تثبيت Blender 4.x (أو Colab GPU للسرعة)",
    },
    "comfyui-colab": {
        "name": "ComfyUI/diffusers عبر Colab (Wan 2.2 / LTX-Video)",
        "run": ("Colab: !python colab/generate_realistic_colab.py --engine ltx --scenes prompts.json "
                "ثم ارفع النواتج إلى scenes/ ودمجها بـ modules/04_merge_scenes.py"),
        "needs": "Colab T4 مجاناً (لا GPU محلي)",
    },
    "remotion": {
        "name": "Remotion (مقدمات وشعارات موشن جرافيك)",
        "run": "npx remotion render src/Root.tsx <Comp> out/intro.mp4",
        "needs": "Node.js + Chrome Headless (ينزل تلقائياً)",
    },
}

# قاعدة القرار: نوع الحلقة → المحرك
# تحديث 2026-12-02: كل الحلقات اليومية (5 دقائق) تعمل بمحرك Remotion Longform
TYPE2ENGINE = {
    "longform": "remotion-longform",
    "stickman": "fullmotion-2d",
    "whiteboard": "fullmotion-2d",
    "toon2d": "fullmotion-2d",
    "kinetic_short": "fullmotion-2d",
    "edu_math": "manim",
    "statistics": "manim",
    "cartoon3d": "blender",
    "product3d": "blender",
    "realistic": "comfyui-colab",
    "scifi_drama": "comfyui-colab",
    "brand_intro": "remotion",
}
DEFAULT_BY_FORMAT = {"short": "stickman", "long": "longform"}

POST = [
    "python modules/05_thumbnail.py --ep <EP>",
    "python modules/06_seo_pack.py --ep <EP>",
    "python modules/07_upload_youtube.py --ep <EP> --type long --slot daily",
]

def route(ep):
    etype = ep.get("engine_type") or DEFAULT_BY_FORMAT.get(ep.get("format", "short"), "stickman")
    eng = TYPE2ENGINE.get(etype, "fullmotion-2d")
    return etype, eng

def main():
    ap = argparse.ArgumentParser(description="الراوتر: اختيار محرك الحركة لكل حلقة")
    ap.add_argument("plan", nargs="?", default="")
    ap.add_argument("--type", dest="etype", help="نوع الحلقة: " + ", ".join(TYPE2ENGINE))
    ap.add_argument("--topic", default="")
    a = ap.parse_args()

    if a.etype:
        eng = TYPE2ENGINE.get(a.etype, "fullmotion-2d")
        e = ENGINES[eng]
        print(f"النوع: {a.etype}{' — ' + a.topic if a.topic else ''}")
        print(f"المحرك: {e['name']}\n  التشغيل: {e['run']}\n  المتطلبات: {e['needs']}")
        return

    if not a.plan or not os.path.exists(a.plan):
        ap.error("مرر ملف خطة JSON أو استخدم --type. مثال: python router.py data/episodes/ep01_week1.json")
    plan = json.load(open(a.plan, encoding="utf-8"))
    for ep in plan["episodes"]:
        etype, eng = route(ep)
        e = ENGINES[eng]
        status = ep.get("status", "planned")
        mark = {"done": "منجز", "planned": "مخطط", "producing": "قيد الإنتاج"}.get(status, status)
        print(f"\n[{ep['id']}] {ep['title']}")
        print(f"  النوع: {etype} | المحرك: {e['name']} | الحالة: {mark}")
        if ep.get("publish_at"):
            print(f"  النشر: {ep['publish_at']} (توقيت القاهرة)")
        print(f"  التشغيل: {e['run'].replace('<EP>', ep['id'])}")
        if status != "done":
            for step in POST:
                print(f"  بعده: {step.replace('<EP>', ep['id']).replace('<FMT>', ep.get('format', 'short'))}")

if __name__ == "__main__":
    main()
