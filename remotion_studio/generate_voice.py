#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generate_voice.py — توليد التعليق الصوتي المصري (edge-tts) وقياس المدد الدقيقة.

الاستخدام:
    python3 generate_voice.py ../data/episodes/l01_script.json

الناتج:
    public/audio/scene_XX_seg_YY.mp3   (صوت مصري ar-EG-ShakirNeural)
    src/timeline_manifest.json          (الجدول الزمني بالمدة الدقيقة بالمللي ثانية)

القواعد (من prompts/SKILL_LONGFORM_ENGINE.md):
    - فصل display_text عن tts_phonetic_text (التهجئة المصرية المشكّلة)
    - المدة تُقاس فعلياً بعد التوليد (mutagen) وليست تقديراً
    - duration_frames = ceil(audio_duration * fps) + فترة راحة
"""
import asyncio
import json
import os
import sys

import edge_tts
from mutagen.mp3 import MP3

BASE = os.path.dirname(os.path.abspath(__file__))

VOICE = "ar-EG-ShakirNeural"   # الرجالي الحيوي (البديل الهادئ: ar-EG-SalmaNeural)
RATE = "+10%"
PITCH = "+2Hz"
FPS = 30
SEG_GAP_SEC = 0.2              # فترة راحة بين الجمل داخل المشهد
SCENE_GAP_SEC = 0.4            # فترة انتقال بين المشاهد (بديل الوميض الأبيض)


def load_params() -> None:
    """قراءة معاملات الصوت من config.yaml إن وُجد (بدون كسر إن غاب)."""
    global VOICE, RATE, PITCH, FPS
    try:
        import yaml
        cfg_path = os.path.join(BASE, "..", "config.yaml")
        with open(cfg_path, encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        v = cfg.get("voice", {})
        FPS = int(cfg.get("video", {}).get("fps", FPS))
        VOICE = v.get("voice", VOICE)
        RATE = v.get("rate", RATE)
        PITCH = v.get("pitch", PITCH)
    except Exception:
        pass


async def generate_segment_audio(text: str, output_path: str) -> float:
    """توليد مقطع صوتي مصري وإرجاع مدته الفعلية المقاسة بالثواني."""
    communicate = edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH)
    await communicate.save(output_path)
    audio = MP3(output_path)
    return round(float(audio.info.length), 3)


async def process_script(script_json_path: str, output_dir: str = "public/audio") -> None:
    load_params()
    os.makedirs(os.path.join(BASE, output_dir), exist_ok=True)
    with open(script_json_path, encoding="utf-8") as f:
        scenes = json.load(f)

    timeline_manifest = []
    total_time = 0.0

    for scene in scenes:
        scene_time = 0.0
        scene_data = {
            "scene_id": scene["scene_id"],
            "visual_theme": scene.get("visual_theme", "desert_night_pyramids"),
            "camera_motion": scene.get("camera_motion", "slow_zoom_in"),
            "transition_in": scene.get("transition_in", "crossfade"),
            "character_action": scene.get("character_action", "explaining_excited"),
            "scene_offset_frames": int(round(total_time * FPS)),
            "segments": [],
        }
        for idx, seg in enumerate(scene.get("segments", [])):
            file_name = f"scene_{scene['scene_id']:02d}_seg_{idx:02d}.mp3"
            file_path = os.path.join(BASE, output_dir, file_name)
            duration = await generate_segment_audio(seg["tts_phonetic_text"], file_path)
            frames = int(duration * FPS) + int(SEG_GAP_SEC * FPS)  # + فترة راحة
            scene_data["segments"].append({
                "display_text": seg["display_text"],
                "audio_file": f"audio/{file_name}",
                "sfx": seg.get("sfx", "pop.mp3"),
                "visual_element": seg.get("visual_element", "none"),
                "start_sec": round(scene_time, 3),
                "duration_sec": duration,
                "start_frame": int(round(scene_time * FPS)),
                "duration_frames": frames,
            })
            scene_time += duration + SEG_GAP_SEC

        scene_data["scene_duration_frames"] = int(round((scene_time + SCENE_GAP_SEC) * FPS))
        total_time += scene_time + SCENE_GAP_SEC
        timeline_manifest.append(scene_data)

    with open(os.path.join(BASE, "src", "timeline_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(timeline_manifest, f, ensure_ascii=False, indent=2)

    print(f"تم توليد الصوت بالكامل! المدة الإجمالية: {total_time/60:.2f} دقيقة ({total_time:.0f} ثانية)")
    if total_time < 270:
        print("تحذير: المدة أقل من 4.5 دقيقة — أضف مشاهد أو أطل الجمل.")
    elif total_time > 360:
        print("تحذير: المدة أكثر من 6 دقائق — قلّل المشاهد.")


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "../data/episodes/l01_script.json"
    if not os.path.exists(path):
        sys.exit(f"ملف السكربت غير موجود: {path}")
    asyncio.run(process_script(path))
