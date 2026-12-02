# مهارة: ComfyUI + النماذج المفتوحة — مشاهد واقعية كاملة الحركة (Wan 2.2 / LTX-Video)

## متى تُستخدم؟
لقطات واقعية سينمائية، دراما، خيال علمي، مشاهد لا يقدر عليها المحرك المحلي: رمال متطايرة،
بحار، مدن، وجوه واقعية. **التشغيل عبر Google Colab مجاناً (T4)** — محلياً غير ممكن لغياب GPU.

## الأداة الجاهزة
`colab/generate_realistic_colab.py` — يعمل بنماذج مفتوحة عبر diffusers مباشرة (أبسط وأثبت من
سير عمل ComfyUI JSON)، ويدعم:
- **LTX-Video** (افتراضي — سريع، مناسب لكرت T4 المجاني): 121 إطاراً 24fps.
- **Wan 2.2 TI2V-5B** (أعلى جودة — لكرت A100/L4 في Colab Pro): 720p.

## التشغيل على Colab (دقيقتان إعداداً)
```python
# خلية 1 — التثبيت:
!pip -q install -U "diffusers>=0.35" transformers accelerate safetensors imageio imageio-ffmpeg
# (ارفع generate_realistic_colab.py من مشروعك إلى /content)
# خلية 2 — مشهد واحد:
!python generate_realistic_colab.py --engine ltx \
    --prompt "لقطة سينمائية: عاصفة رملية فوق أهرامات الجيزة عند الغروب، كاميرا منزلقة جانبية بطيئة، إضاءة ذهبية درامية" \
    --frames 121 --fps 24
# أو دفعة مشاهد من قائمة JSON (اكتبها بأناميم):
!python generate_realistic_colab.py --engine ltx --scenes prompts.json
# خلية 3 — التحميل:
from google.colab import files; files.download("scene_001.mp4")
```

## بعد التوليد — إعادة المشاهد للخط المحلي
1. ارفع الملفات إلى `scenes/` في المشروع.
2. الدمج والمونتاج: `python modules/04_merge_scenes.py --vertical` (للشورتس).
3. الصوت/التعليق المصري والتايتلات: عبر `fullmotion/` ثم الدمج النهائي بـ ffmpeg.
4. النشر: `modules/07_upload_youtube.py`.

## مطالبات عربية جاهزة (قِيَم مُجرَّبة)
- "لقطة جوية تنزلق فوق نهر النيل عند الفجر، ضباب خفيف، إضاءة زرقاء باردة، سينمائية 35mm"
- "عامل مصري قديم يسحب كتلة حجرية على منحدر رملي، غبار متطاير، عدسة واسعة، حركة بطيئة"
- "داخل ممر ضيق في هرم، مشاعل ترتجف، كاميرا تمشي للأمام ببطء، إضاءة دافئة ضد ظلام عميق"

## مزامنة الشفاه على لقطات واقعية (اختياري - Colab)
- LivePortrait (نقل تعابير وجه من فيديو مرجعي): `pip install git+https://github.com/KwaiVGI/LivePortrait`
- MuseTalk (مزامنة شفاه آنية عالية الدقة): `github.com/TMElyralab/MuseTalk`
كلاهما يعمل على Colab GPU نفسه؛ أضفهما بعد توليد اللقطة وقبل الدمج.

## بديل ComfyUI الكامل (لمن يريد عقداً ورسوماً)
نصّب ComfyUI على Colab وشغّل نفس النماذج عبر واجهته ثم استدعها برمجياً:
```python
!git clone https://github.com/comfyanonymous/ComfyUI && cd ComfyUI && pip install -r requirements.txt
# نماذج Wan2.2/LTX إلى models/... ثم: python main.py --listen (أو /api/prompt JSON)
```
اختر diffusers (السكربت أعلاه) للبساطة، وComfyUI فقط عند الحاجة لعقد مخصصة (ControlNet، LoRA).

## قيود صادقة
- T4 المجاني: LTX-Video يعمل جيداً؛ Wan 2.2 قد يحتاج تقليص الأبعاد أو Pro.
- لا تعتمد على دقة النص العربي داخل اللقطات المولدة — أضف النصوص لاحقاً عبر fullmotion.
