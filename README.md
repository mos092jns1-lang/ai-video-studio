# ai-video-studio — استوديو الحركة الكاملة ونشر يوتيوب الآلي

نظام متكامل ومجاني بالكامل لإنتاج **فيديوهات بحركة حقيقية كاملة (Full Motion)** بالذكاء
الاصطناعي والبرمجة — لا صور ثابتة مجمّعة أبداً — ثم نشرها على يوتيوب **بجدول متناوب**
عبر YouTube Data API الرسمية، بلهجة مصرية وتوقيتات كلمات من محرك الصوت نفسه.

> **القاعدة الجديدة:** كل حلقة تُرندر بمحرك حركة حقيقي يُختار تلقائياً حسب نوعها.
> الدليل المعماري الكامل وتنفيذ دليل الـ50 أداة: **FULLMOTION.md**

## محركات الحركة الأربعة (+ الخامس للمقدمات)

| المحرك | لماذا | التشغيل |
|---|---|---|
| **fullmotion-2d** (افتراضي) | ستيك مان/وايت بورد/تايبوغرافي عربي — بدون GPU | `python fullmotion/scene_<ep>.py` |
| **manim** | شروحات وإحصاءات بدقة | `manim -qh ...` |
| **blender** | كرتون 3D وكاميرات مدارية | `blender -b -P blender/pyramid_scene.py` |
| **comfyui-colab** | لقطات واقعية (Wan 2.2 / LTX-Video) | `colab/generate_realistic_colab.py` على Colab T4 |
| **remotion** | مقدمات وشعارات | `npx remotion render ...` |

القرار تلقائي: `python router.py data/episodes/ep01_week1.json`

## الجدول المتناوب الرسمي (توقيت القاهرة)

| اليوم | ما يُنشر | الأوقات |
|---|---|---|
| أ | شورتس × 2 عمودي (حتى 60ث) | 13:00 ثم 20:30 |
| ب | حلقة طويلة ~5 دقائق | 18:00 |
| ج | شورتس × 2 | 13:00 ثم 20:30 |
| ... | يتكرر | |

خطة الأسبوع الأول الجاهزة (11 حلقة: 8 شورتس + 3 طويلة، بمواضيع وأوقات نشر):
`data/episodes/ep01_week1.json` — أول حلقة فيها (EP01-S01) **منتهية فعلياً**.

## هيكل المشروع

```
ai_video_studio/
├── fullmotion/                 # المحرك الافتراضي: حركة 2D حقيقية إطاراً بإطار
│   ├── engine.py               # كاميرا/جزيئات/كاريوكي/كتابة يدوية/رندر 30fps
│   ├── stickman.py             # هيكل عظمي كامل + مزامنة فم ورمش
│   ├── audio_vo.py             # صوت مصري (edge-tts) بتوقيتات كلمات + موسيقى حجاز مولدة
│   ├── scene_ep01_s01.py       # أول شورت منتج (نمط قابل للنسخ لأي حلقة جديدة)
│   └── manim_demo.py           # اختبار Manim العربي (رندر ناجح)
├── blender/pyramid_scene.py    # مشهد 3D: هرم + كاميرا مدارية (محلي/Colab)
├── colab/generate_realistic_colab.py  # Wan 2.2 / LTX-Video على Colab مجاناً
├── skills/                     # ملفات مهارات المحركات الخمسة (متى/كيف لكل محرك)
├── router.py                   # اختيار المحرك تلقائياً لكل حلقة
├── data/episodes/ep01_week1.json     # خطة الأسبوع الأول المتناوبة
├── FULLMOTION.md               # الدليل المعماري: تنفيذ دليل الـ50 أداة
├── config.yaml / BRANDING.md / OPERATING_PROTOCOL.md / CONTENT_STRATEGY.md
├── modules/
│   ├── 01_analyze_channel.py   # فحص القناة وتقرير الأداء بعد النشر
│   ├── 02_budget.py            # حاسبة المشاهد
│   ├── 03_oauth_setup.py       # ربط القناة بالـ API — مرة واحدة
│   ├── 04_merge_scenes.py      # دمج مقاطع Colab/الوحدات ومونتاجها
│   ├── 05_thumbnail.py         # الصور المصغرة العربية
│   ├── 06_seo_pack.py          # العنوان/الوصف/الفصول/الوسوم
│   ├── 07_upload_youtube.py     # الرفع والجدولة (شورت بفتحتين / طويل publishAt)
│   └── 08_produce_short.py     # (مسار قديم — صور ثابتة — احتياطي فقط)
├── prompts/  scenes/  assets/  output/  tools/
```

## التثبيت

```bash
pip install -r requirements.txt        # + ffmpeg
# المحرك الافتراضي يعمل فوراً؛ Manim: pip install manim
# Blender: ثبّته من blender.org (أو Colab GPU)؛ الواقعي: Colab فقط
```

## الإعداد — ثلاث خطوات مرة واحدة

### 1) القناة (يدوية — يوتيوب لا يسمح بإنشائها عبر API)
الاسم الرسمي «خيال» `@KhayalAI` — كل الهوية في **BRANDING.md**.

### 2) ربط الـ API (OAuth)
```bash
python modules/03_oauth_setup.py   # يفتح نافذة موافقة Google ويحفظ token.json محلياً
```
(يفترض تفعيل YouTube Data API v3 وإضافة بريد القناة في Test users — التفاصيل أدناه.)

### 3) الخطوط
Almarai + Amiri موجودة في `assets/fonts/` — يعمل المحرك بها مباشرة.

## الاستخدام اليومي

```bash
# وشوف حلقة اليوم وأمر تشغيلها:
python router.py data/episodes/ep01_week1.json

# إنتاج شورت ستيك مان (المسار الأساسي):
cd fullmotion
cp scene_ep01_s01.py scene_s02.py   # عدّل LINES والمشاهد
python audio_vo.py                  # صوت مصري + توقيتات كلمات + موسيقى
python scene_s02.py                  # رندر الحركة الكاملة 1080×1920
cd ..
python modules/06_seo_pack.py --ep s02
python modules/05_thumbnail.py --ep s02 --vertical
python modules/07_upload_youtube.py --ep s02 --type short   # أو بجدولة publishAt

# حلقة 3D: blender -b -P blender/pyramid_scene.py ثم الدمج مع mix.m4a
# مشاهد واقعية: colab/generate_realistic_colab.py على Colab ثم modules/04_merge_scenes.py
# تقرير الأداء: YT_API_KEY="..." python modules/01_analyze_channel.py --handle "@KhayalAI"
```

## رفع الحزمة إلى GitHub

المستودع: https://github.com/mos092jns1-lang/ai-video-studio

> تنبيه أمان حاسم: `client_secret.json` و`token.json` لا يُرفعان للمستودع ولا يُشاركان مع
> أحد (مغطيان بـ.gitignore). لو تسرب الـ Secret يوماً في أي مكان — دوّره فوراً من
> Google Cloud Console (OAuth Client → Rotate). التحقق الرسمي (بريك الـ100 مستخدم)
> يُطلب من Google عندما تكبر القناة.

## المبدأ الذهبي (القاعدة صفر) — للفروع الواقعية عبر مواقع التوليد

قبل أي سكربت مشاهد واقعية على مواقع التوليد المجانية: شغّل `modules/02_budget.py`
(240 ثانية/يوم ≈ 16 مشهداً). المحركات المحلية (fullmotion/blender/manim) **بلا حدود**.
