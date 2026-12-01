#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
06_seo_pack.py — توليد العنوان والوصف والفصول الزمنية والوسوم
يقرأ بيانات الحلقة من data/episodes/<ep>.json ويكتب حزمة SEO جاهزة للرفع.

صيغة ملف الحلقة:
{
  "series": "اسم المسلسل",
  "ep_number": 1,
  "logline": "سطر وصف الحلقة",
  "hook": "جملة الخطاف",
  "scene_durations": [15, 15, 15, ...],
  "chapter_names": ["البداية", "المفاجأة", "..."],
  "keywords": ["كلمة مفتاحية 1", ...],
  "hashtags": ["قصص", "ذكاء_اصطناعي"]
}

الاستخدام:
    python modules/06_seo_pack.py --ep ep01
"""

import argparse
import json
from pathlib import Path


def fmt_time(seconds):
    m, s = divmod(int(seconds), 60)
    return "%02d:%02d" % (m, s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", required=True)
    args = ap.parse_args()

    root = Path(__file__).resolve().parent.parent
    src = root / "data" / "episodes" / ("%s.json" % args.ep)
    if not src.exists():
        raise SystemExit("غير موجود: %s — أنشئ ملف بيانات الحلقة أولاً" % src)
    ep = json.loads(src.read_text(encoding="utf-8"))

    series = ep.get("series", "السلسلة")
    num = ep.get("ep_number", 1)
    logline = ep.get("logline", "")
    hook = ep.get("hook", "")
    durations = ep.get("scene_durations", [])
    chapters = ep.get("chapter_names", [])
    keywords = ep.get("keywords", [])
    hashtags = ep.get("hashtags", [])
    kind = ep.get("kind", "long")
    title_hint = ep.get("title_hint", "")

    if kind == "short":
        # شورتس: عناوين قصيرة مبنية على الخطاف — بدون «الحلقة رقم»
        t1 = (hook or logline)[:60]
        t2 = ("%s | %s" % (title_hint or series, (hook or logline)[:38]))[:60]
        t3 = ("%s — %s" % ((hook or logline)[:34], series))[:60]
        titles = [t1, t2, t3]
        tags_line = " ".join("#" + h.replace(" ", "_") for h in hashtags)
        description = "\n".join([
            hook or logline,
            "",
            logline,
            "",
            "من مسلسل «%s» — دراما غامضة متولدة بالكامل بالذكاء الاصطناعي بالعامية المصرية." % series,
            "الحلقة الكاملة على القناة… اشترك وشغّل الجرس عشان الخيال ما يقفش.",
            "",
            "كلمات: " + "، ".join(keywords),
            tags_line,
            "#Shorts",
        ]).strip()
    else:
        # 1) ثلاثة عناوين مرشحة (كل منها <= 60 حرفاً)
        t1 = ("%s — الحلقة %d: %s" % (series, num, (logline or "")[:38])).strip()[:60]
        t2 = ("%s | الحلقة %d: %s" % (series, num, (hook or "")[:32])).strip()[:60]
        t3 = ("ماذا حدث في %s؟ الحلقة %d كاملة" % (series, num)).strip()[:60]
        titles = [t1, t2, t3]

    # 2) الفصول الزمنية من مدد المشاهد الفعلية (للحلقات الطويلة فقط)
    if kind == "short":
        chapters_block = ""
    else:
        lines = ["\nالفصول:"]
        t = 0.0
        for i, d in enumerate(durations):
            name = chapters[i] if i < len(chapters) else ("المشهد %d" % (i + 1))
            lines.append("%s — %s" % (fmt_time(t), name))
            t += d
        chapters_block = "\n".join(lines)

    # 3) الوصف الكامل
    if kind == "short":
        base_tags = keywords + [series, title_hint,
                                "شورتس عربية", "Shorts", "دراما قصيرة",
                                "قصص عربية", "ذكاء اصطناعي"]
    else:
        base_tags = keywords + [series, "%s الحلقة %d" % (series, num),
                                "قصص عربية", "ذكاء اصطناعي", "فيديوهات AI"]
    tags_line_all = " ".join("#" + h.replace(" ", "_") for h in hashtags)
    if kind != "short":
        description = "\n".join([
            hook or logline,
            "",
            logline,
            "",
            "في هذه الحلقة نكمل أحداث %s بشخصيات ثابتة وإخراج سينمائي بالذكاء الاصطناعي." % series,
            chapters_block,
            "",
            "اشترك في القناة وفعّل الجرس لتصلك الحلقة الجديدة يومياً الساعة 6 مساءً.",
            "اكتب في التعليقات: ماذا تتوقع أن يحدث في الحلقة القادمة؟",
            "",
            "كلمات: " + "، ".join(keywords),
            tags_line_all,
        ]).strip()

    # 4) الوسوم ضمن حد يوتيوب 500 حرف
    base_tags = list(dict.fromkeys([t for t in base_tags if t and t.strip()]))
    seen, tags = set(), []
    for t in base_tags:
        t = t.strip()
        if t and t not in seen:
            seen.add(t)
            tags.append(t)
    joined = ""
    for t in tags:
        candidate = (joined + "," + t) if joined else t
        if len(candidate) > 480:
            break
        joined = candidate
    tags_str = joined

    seo = {
        "episode": args.ep,
        "kind": kind,
        "titles": titles,
        "final_title": titles[0],
        "description": description,
        "tags_string": tags_str,
        "tags_count_chars": len(tags_str),
        "thumbnail_titles": [((hook or logline)[:14] if kind == "short" else (hook or logline)[:14]), series[:14], "النهاية الصادمة"][:3],
    }

    out = root / "data" / "episodes" / ("%s_seo.json" % args.ep)
    out.write_text(json.dumps(seo, ensure_ascii=False, indent=2), encoding="utf-8")

    print("العناوين المرشحة:")
    for i, t in enumerate(titles, 1):
        print("  %d) [%d حرفاً] %s" % (i, len(t), t))
    print("\nالوصف:\n%s" % description)
    print("\nالوسوم (%d حرفاً ضمن حد 500): %s" % (len(tags_str), tags_str))
    print("\nحُفظ في:", str(out))


if __name__ == "__main__":
    main()
