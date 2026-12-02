# ai-video-studio — استوديو الحركة الكاملة ونشر يوتيوب الآلي

نظام متكامل ومجاني بالكامل لإنتاج **فيديوهات بحركة حقيقية كاملة (Full Motion)** بالذكاء
الاصطناعي والبرمجة — لا صور ثابتة مجمّعة أبداً — ثم نشرها على يوتيوب **بفيديو يومي واحد 4.5–6 دقائق**
عبر YouTube Data API الرسمية، بلهجة مصرية (صوت ar-EG-ShakirNeural) وتوقيتات كلمات من محرك الصوت نفسه.

> **تحديث 2026-12-02:** أُلغي نظام التناوب (شورتس ↔ طويل) نهائياً.
> النظام الحالي: فيديو يومي واحد بمحرك **Remotion Longform** —
> دليل الإنتاج المرجعي الأعلى سلطة: **prompts/SKILL_LONGFORM_ENGINE.md**
> الدليل المعماري الكامل وتنفيذ دليل الـ50 أداة: **FULLMOTION.md**

## محركات الحركة الإضافية (للتنوع عند الحاجة)

| المحرك | لماذا | التشغيل |
|---|---|---|
| **fullmotion-2d** | ستيك مان/وايت بورد/تايبوغرافي عربي — بدون GPU | `python fullmotion/scene_<ep>.py` |
| **manim** | شروحات وإحصاءات بدقة | `manim -qh ...` |
| **blender** | كرتون 3D وكاميرات مدارية | `blender -b -P blender/pyramid_scene.py` |
| **comfyui-colab** | لقطات واقعية (Wan 2.2 / LTX-Video) | `colab/generate_realistic_colab.py` على Colab T4 |
| **remotion** | مقدمات وشعارات | `npx remotion render ...` |

القرار تلقائي: `python router.py data/episodes/ep01_week1.json`

## المحرك الرئيسي: Remotion Longform (فيديو يومي 5 دقائق)

| المكوّن | الدور |
|---|---|
| **edge-tts** (ar-EG-ShakirNeural +10%) | تعليق صوتي مصري + قياس مدة كل جملة بالمللي ثانية |
| **Remotion 4** (1920×1080 @30fps) | رندر 16–20 مشهداً × 15–20ث بفيزياء Spring |
| شخصية SVG متعددة الطبقات | رأس/عيون/فم/ذراعان — مزامنة شفاه مع الصوت الفعلي |
| 8 خلفيات بصرية متغيرة | صحراء ليلية/حائط هيروغليفي/مقبرة/نيل/خريطة نجوم/بردية/بناء/معبد |
| انتقالات سينمائية + SFX | slide/crossfade/zoom (بلا وميض أبيض) + pop/whoosh/ding + موسيقى 0.08 |

المحركات القديمة (fullmotion-2d/manim/blender/colab) تبقى متاحة للتنوع عبر `router.py`.

## جدول النشر الرسمي (توقيت القاهرة) — نظام فيديو يومي واحد

| اليوم | ما يُنشر | الوقت |
|---|---|---|
| كل يوم | حلقة طويلة 4.5–6 دقائق (16:9 أفقي 1080p) | 18:00 |

خطة الأسبوع الأول الجاهزة (7 حلقات يومية 5 دقائق، بمواضيع وأوقات نشر):
`data/episodes/ep01_week1.json` — تشغيل تجريبي مؤكد للمحرك الجديد:
`remotion_studio/example_script.json` → `download/longform_engine_test.mp4`

## هيكل المشروع

```
ai_video_studio/
├── fullmotion/                 # حركة 2D حقيقية إطاراً بإطار (محرك إضافي)
├── remotion_studio/            # المحرك الرئيسي: فيديو يومي 5 دقائق 16:9
│   ├── generate_voice.py        # صوت مصري ShakirNeural + manifest بالمدة الدقيقة
│   ├── make_sfx.py              # توليد المؤثرات الصوتية الخمسة محلياً
│   ├── src/                     # مكونات Remotion (خلفيات/شخصية/عناوين/مشاهد)
│   └── public/sfx|audio|fonts   # الأصول الصوتية والخط العربي
├── blender/pyramid_scene.py    # مشهد 3D (محلي/Colab)
├── colab/generate_realistic_colab.py  # Wan 2.2 / LTX-Video على Colab مجاناً
├── router.py                   # اختيار المحرك تلقائياً لكل حلقة
├── data/episodes/ep01_week1.json     # خطة الأسبوع: 7 حلقات يومية 5 دقائق
├── FULLMOTION.md / config.yaml / BRANDING.md / OPERATING_PROTOCOL.md / CONTENT_STRATEGY.md
└── modules/ (تحليل/ميزانية/OAuth/دمج/مصغرات/SEO/رفع يوتيوب)
```

## التثبيت

```bash
pip install -r requirements.txt        # + ffmpeg
# Remotion Longform (المحرك الرئيسي):
cd remotion_studio && npm install      # Node.js 18+ ثم الرندر يعمل فوراً
python3 make_sfx.py                    # توليد المؤثرات (مرة واحدة)
bash fetch_fonts.sh                    # الخط العربي Cairo (مرة واحدة)
```

## الإعداد — ثلاث خطوات مرة واحدة

### 1) القناة (يدوية — يوتيوب لا يسمح بإنشائها عبر API)
الاسم الرسمي «خيال» `@KhayalAI` — كل الهوية في **BRANDING.md**.

### 2) ربط الـ API (OAuth)
```bash
python modules/03_oauth_setup.py   # يفتح نافذة موافقة Google ويحفظ token.json محلياً
```
(يفترض تفعيل YouTube Data API v3 وإضافة بريد القناة في Test users — التفاصيل أدناه.)

### 3) الخطوط والمؤثرات
Cairo عبر `fetch_fonts.sh` — والمؤثرات عبر `make_sfx.py` (كلاهما يعمل تلقائياً).

## الاستخدام اليومي — فيديو واحد كل يوم

```bash
# 1) وشوف حلقة اليوم وأمر تشغيلها:
python router.py data/episodes/ep01_week1.json

# 2) سكربت الحلقة: 16-20 مشهداً وفق prompts/SKILL_LONGFORM_ENGINE.md
#    (نموذج جاهز: remotion_studio/example_script.json)

# 3) صوت مصري + جدول زمني دقيق + رندر 1080p أفقي:
cd remotion_studio
python3 generate_voice.py ../data/episodes/l01_script.json
npx remotion render src/Root.tsx Longform out/l01.mp4

# 4) مصغرة + SEO + رفع مجدول 18:00 بتوقيت القاهرة:
cd ..
python modules/05_thumbnail.py --ep l01
python modules/06_seo_pack.py --ep l01
python modules/07_upload_youtube.py --ep l01 --type long --slot daily

# تقارير الأداء: YT_API_KEY="..." python modules/01_analyze_channel.py --handle "@KhayalAI"
# (المحركات القديمة 3D/واقعي عبر blender/ وcolab/ كما في FULLMOTION.md)
```

## رفع الحزمة إلى GitHub

المستودع: https://github.com/mos092jns1-lang/ai-video-studio

> تنبيه أمان حاسم: `client_secret.json` و`token.json` لا يُرفعان للمستودع ولا يُشاركان مع
> أحد (مغطيان بـ.gitignore). لو تسرب الـ Secret يوماً في أي مكان — دوّره فوراً من
> Google Cloud Console (OAuth Client → Rotate). التحقق الرسمي (بريك الـ100 مستخدم)
> يُطلب من Google عندما تكبر القناة.

## المبدأ الذهبي (القاعدة صفر)

المكدس الجديد كله مجاني وغير محدود: edge-tts (صوت) + Remotion (رندر محلي) + SFX مولدة.
حدود مواقع التوليد المجانية (snapgen/flow/vids) أُلغيت مع نظام التناوب — راجع FULLMOTION.md للفروع الواقعية فقط.
