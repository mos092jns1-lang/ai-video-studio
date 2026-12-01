#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
04_merge_scenes.py — الدمج والمونتاج الاحترافي
- يقص أول جزء من كل مقطع تمديد لإزالة الإطار المتجمد المتكرر (افتراضي 0.7 ثانية)
- يوحّد كل المشاهد على 1920x1080 و30fps ثم يدمجها (--vertical للشورتس: 1080x1920)
- يضيف موسيقى خلفية ملكية حرة بمستوى -25 ديسيبل تحت الحوار
- يصدّر MP4 بترميز H.264 مع faststart

الاستخدام:
    python modules/04_merge_scenes.py --ep ep01
    python modules/04_merge_scenes.py --ep s01 --vertical
    python modules/04_merge_scenes.py --ep ep01 --trim 0.5 --music-db -28
"""

import argparse
from pathlib import Path

import yaml

try:
    from moviepy import (AudioFileClip, CompositeAudioClip, VideoFileClip, afx,
                         concatenate_videoclips)
except ImportError:
    raise SystemExit("ثبّت المتطلبات أولاً: pip install moviepy")


def load_config():
    root = Path(__file__).resolve().parent.parent
    return root, yaml.safe_load((root / "config.yaml").read_text(encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", required=True, help="رمز الحلقة مثل ep01")
    ap.add_argument("--trim", type=float, default=0.7,
                    help="الثواني المقصوصة من بداية كل مقطع تمديد (المشهد الأول يبقى كاملاً)")
    ap.add_argument("--music-db", type=float, default=-25.0,
                    help="مستوى الموسيقى بالديسيبل تحت مستوى الحوار (افتراضي -25)")
    ap.add_argument("--music", default=None, help="مسار ملف الموسيقى (افتراضي assets/music/bg.mp3)")
    ap.add_argument("--vertical", action="store_true",
                    help="شورتس عمودي 9:16 — يصدّر إلى output/<ep>_short_final.mp4")
    args = ap.parse_args()

    root, cfg = load_config()
    v = cfg["video"]
    if args.vertical:
        width, height = v["short_width"], v["short_height"]
        out_path = root / "output" / ("%s_short_final.mp4" % args.ep)
    else:
        width, height = v["width"], v["height"]
        out_path = root / "output" / ("%s_final.mp4" % args.ep)
    scenes_dir = root / "scenes" / args.ep

    files = sorted(scenes_dir.glob("scene_*.mp4")) + sorted(scenes_dir.glob("*.mp4"))
    files = list(dict.fromkeys(files))
    if not files:
        raise SystemExit("لا توجد مقاطع في %s — حمّل مشاهد الحلقة أولاً" % scenes_dir)

    print("عدد المقاطع:", len(files))
    clips = []
    for i, f in enumerate(files):
        clip = VideoFileClip(str(f))
        # توحيد المقاس والإطارات قبل الدمج
        if clip.size != [width, height]:
            clip = clip.resized((width, height))
        if clip.fps != v["fps"]:
            clip = clip.with_fps(v["fps"])
        trim = 0.0 if i == 0 else args.trim
        if trim > 0 and clip.duration > trim + 0.5:
            clip = clip.subclipped(trim, clip.duration)
        clips.append(clip)
        print("  %-30s %5.1f ثانية (قصّ %s)" % (f.name, clip.duration, trim))

    final = concatenate_videoclips(clips, method="chain")

    music_path = args.music or (root / "assets" / "music" / "bg.mp3")
    if Path(music_path).exists() and final.audio is not None:
        factor = 10 ** (args.music_db / 20.0)
        print("موسيقى الخلفية: %s بعامل %.4f (%s dB)" % (Path(music_path).name, factor, args.music_db))
        bg = (AudioFileClip(str(music_path))
              .with_effects([afx.AudioLoop(duration=final.duration)])
              .with_effects([afx.MultiplyVolume(factor)])
              .with_effects([afx.AudioFadeIn(1.5), afx.AudioFadeOut(3.0)]))
        final = final.with_audio(CompositeAudioClip([final.audio, bg]))
    elif not Path(music_path).exists():
        print("تنبيه: لا توجد موسيقى في assets/music/bg.mp3 — سيُصدَّر الفيديو بدون خلفية موسيقية")

    print("التصدير إلى:", out_path)
    final.write_videofile(
        str(out_path),
        codec=v["codec"],
        audio_codec="aac",
        fps=v["fps"],
        preset="medium",
        threads=4,
        ffmpeg_params=["-movflags", "+faststart"],
    )
    total = sum(c.duration for c in clips)
    print("اكتمل: %s | المدة بعد القص: %.1f ثانية" % (out_path.name, total))


if __name__ == "__main__":
    main()
