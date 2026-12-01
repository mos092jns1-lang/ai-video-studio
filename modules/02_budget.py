#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
02_budget.py — حاسبة ميزانية المشاهد (قبل كتابة أي سكربت — القاعدة صفر)
تحسب إجمالي الثواني المتاحة اليوم في مواقع التوليد المجانية، وتحدد عدد المشاهد
المسموح به حسب نوع اليوم في الجدول المتناوب:
    --type short  : يوم شورتس (2 شورتس × حتى 45 ثانية + نصف الحلقة الطويلة القادمة)
    --type long   : يوم فيديو طويل (باقي الحلقة 150ث + شورتسي الغد 90ث)
    --type single : هدف واحد فقط (افتراضي: الحلقة الطويلة 300ث)

الاستخدام:
    python modules/02_budget.py --type short
    python modules/02_budget.py --type long
    python modules/02_budget.py --target 240
"""

import argparse
import json
import math
from pathlib import Path

import yaml


def load_config():
    root = Path(__file__).resolve().parent.parent
    cfg = yaml.safe_load((root / "config.yaml").read_text(encoding="utf-8"))
    return root, cfg


def compute_sites(b):
    """يعيد قائمة المواقع وإجمالي الثواني والمقاطع المتاحة اليوم."""
    acc = b.get("accounts_per_site", 1)
    sites = []
    total_seconds = 0
    total_clips = 0

    snap = b["sites"]["snapgen"]
    s_clips = snap["free_clips_per_day"] * acc
    s_sec = s_clips * snap["clip_seconds"]
    sites.append({"site": "snapgen", "clip_seconds": snap["clip_seconds"],
                  "clips": s_clips, "seconds": s_sec})
    total_seconds += s_sec
    total_clips += s_clips

    flow = b["sites"]["flow"]
    f_clips = flow["free_clips_per_day"] * acc
    f_sec = f_clips * flow["clip_seconds"]
    sites.append({"site": "flow", "clip_seconds": flow["clip_seconds"],
                  "clips": f_clips, "seconds": f_sec})
    total_seconds += f_sec
    total_clips += f_clips

    vids = b["sites"]["vids"]
    v_sec = vids["extra_seconds_per_day"] * acc
    v_clips = math.floor(v_sec / vids["clip_seconds"])
    sites.append({"site": "vids", "clip_seconds": vids["clip_seconds"],
                  "clips": v_clips, "seconds": v_sec})
    total_seconds += v_sec  # رصيد Vids يضاف كثوانٍ إضافية صافية
    return sites, total_seconds, total_clips


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--type", choices=["short", "long", "single"], default=None,
                    help="نوع اليوم في الجدول المتناوب (short / long / single)")
    ap.add_argument("--target", type=int, default=None,
                    help="مدة الهدف بالثواني (يتجاوز النوع — للاستخدام الخاص)")
    args = ap.parse_args()

    root, cfg = load_config()
    b = cfg["budget"]
    scene_len = cfg["video"]["scene_duration_seconds"]

    sites, total_seconds, total_clips = compute_sites(b)

    # تحديد الهدف حسب نوع اليوم
    day_type = args.type or "long"
    cycle = b.get("cycle", {})
    if args.target:
        target = args.target
        day_type = "single"
    elif day_type == "short":
        shorts_sec = cycle.get("shorts_seconds_per_shorts_day", 90)
        long_half = cycle.get("long_split_per_day", 150)
        target = shorts_sec + long_half
    elif day_type == "long":
        long_half = cycle.get("long_split_per_day", 150)
        target = long_half + cycle.get("shorts_seconds_per_shorts_day", 90)
    else:
        target = cfg["video"]["long_duration_seconds"]

    scenes_allowed = math.floor(total_seconds / scene_len)
    feasible_duration = scenes_allowed * scene_len
    target_scenes = math.ceil(target / scene_len)

    plan = {
        "day_type": day_type,
        "target_duration_seconds": target,
        "scene_duration_seconds": scene_len,
        "sites": sites,
        "total_available_seconds_per_day": total_seconds,
        "total_clips_per_day": total_clips,
        "max_scenes_per_day": scenes_allowed,
        "feasible_duration_per_day": feasible_duration,
        "target_scenes_needed": target_scenes,
        "days_needed_for_target": math.ceil(target / max(total_seconds, 1)),
    }

    # التوصية وتوزيع المشاهد على المواقع بالترتيب (SnapGen ثم Flow ثم Vids)
    if feasible_duration >= target:
        plan["recommendation"] = (
            "المتاح اليوم (%d ثانية) يكفي هدف اليوم (%d ثانية). اكتب سكربتاً بعدد "
            "مشاهد لا يتجاوز %d مشهداً — لا أكثر." % (feasible_duration, target, target_scenes)
        )
        remaining = target_scenes
    else:
        reduced_scenes = scenes_allowed
        plan["recommendation"] = (
            "المتاح اليوم (%d ثانية) أقل من هدف اليوم (%d ثانية). القاعدة: قلّص الهدف "
            "إلى %d مشهداً (%d ثانية) — لا تكتب مشاهد إضافية على أمل رصيد لاحق."
            % (feasible_duration, target, reduced_scenes, feasible_duration)
        )
        plan["reduced_target_scenes"] = reduced_scenes
        plan["reduced_target_seconds"] = feasible_duration
        remaining = reduced_scenes

    dist = []
    for s in sites:
        take = min(remaining, s["clips"])
        dist.append({"site": s["site"], "scenes": take,
                     "clip_seconds": s["clip_seconds"]})
        remaining -= take
    plan["scene_distribution"] = dist

    print("=" * 62)
    print("خطة ميزانية اليوم — قبل كتابة أي سكربت  (نوع اليوم: %s)" %
          {"short": "شورتس", "long": "طويل", "single": "هدف واحد"}[day_type])
    print("=" * 62)
    for s in sites:
        print("  %-8s : %2d مقطعاً × %d ثانية = %3d ثانية" %
              (s["site"], s["clips"], s["clip_seconds"], s["seconds"]))
    print("-" * 62)
    print("إجمالي الثواني المتاحة اليوم: %d" % total_seconds)
    print("أقصى عدد مشاهد اليوم (%d ثانية للمشهد): %d" % (scene_len, scenes_allowed))
    print("المشاهد المطلوبة لهدف اليوم (%d ثانية): %d" % (target, target_scenes))
    print("\nالتوصية:", plan["recommendation"])
    print("\nتوزيع المشاهد على المواقع:")
    for d in dist:
        print("  %-8s : %d مشهداً" % (d["site"], d["scenes"]))

    out = root / "data" / "scene_budget.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nحُفظ في:", str(out))


if __name__ == "__main__":
    main()
