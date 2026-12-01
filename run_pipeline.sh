#!/usr/bin/env bash
# run_pipeline.sh — منظّم خطوات يوم العمل (جدول متناوب: شورتس ×2 ثم حلقة طويلة)
# يوم شورتس:  bash run_pipeline.sh s01 short [slot1|slot2]
# يوم طويل:   bash run_pipeline.sh ep01 long
set -e

EP="${1:-ep01}"
DAYTYPE="${2:-long}"
SLOT="${3:-}"

echo "=================================================="
echo "خطوة 1: حساب ميزانية المشاهد لليوم (القاعدة صفر)"
echo "=================================================="
if [ "$DAYTYPE" = "short" ]; then
  python modules/02_budget.py --type short
else
  python modules/02_budget.py --type long
fi

echo
echo ">>> افتح prompts/episode_master_prompt.md (للحلقة) أو chapter prompt للشورتس"
echo ">>> والصقه في ChatGPT بعد تعبئة المتغيرات من data/scene_budget.json"
echo ">>> ولّد صورة الشخصية (prompts/character_prompt.md) والمشاهد على المواقع"
echo ">>> الثلاثة حسب scene_distribution، وحمّل المقاطع إلى scenes/$EP/"
echo ">>>   الحلقة الطويلة: scene_01.mp4 ... scene_20.mp4  (أفقية 16:9)"
echo ">>>   الشورتس:        scene_01.mp4 ... scene_03.mp4   (عمودية 9:16)"
read -rp ">>> عند اكتمال المشاهد اضغط Enter للمتابعة ..."

echo "=================================================="
echo "خطوة 2: الدمج والمونتاج"
echo "=================================================="
if [ "$DAYTYPE" = "short" ]; then
  python modules/04_merge_scenes.py --ep "$EP" --vertical
else
  python modules/04_merge_scenes.py --ep "$EP"
fi

echo "=================================================="
echo "خطوة 3: حزمة SEO"
echo "=================================================="
python modules/06_seo_pack.py --ep "$EP"

echo "=================================================="
echo "خطوة 4: صور مصغرة (للحلقة الطويلة)"
echo "=================================================="
if [ "$DAYTYPE" = "long" ]; then
  echo "شغّل ثلاث مرات مع عناوين مختلفة:"
  echo "  python modules/05_thumbnail.py --ep $EP --title \"...\" --bg scenes/$EP/still_01.jpg --out output/${EP}_thumb1.png"
else
  echo "(الشورتس: يوتيوب يختار إطاراً تلقائياً — يمكن تخطي المصغرات)"
fi

echo "=================================================="
echo "خطوة 5: الرفع والجدولة وفق الجدول المتناوب (توقيت القاهرة)"
echo "=================================================="
if [ "$DAYTYPE" = "short" ]; then
  if [ -z "$SLOT" ]; then SLOT="1"; fi
  python modules/07_upload_youtube.py --ep "$EP" --type short --slot "$SLOT"
else
  python modules/07_upload_youtube.py --ep "$EP" --type long
fi

echo "انتهى — لا تنسَ إفصاح المحتوى الاصطناعي في Studio، وسجّل التحليل بعد ساعة:"
echo "  python modules/01_analyze_channel.py"
