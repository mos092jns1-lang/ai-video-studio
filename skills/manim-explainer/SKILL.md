# مهارة: Manim — التحريك الرياضي الاحترافي للشروحات

## متى تُستخدم؟
شروحات رياضية وهندسية، إحصاءات متحركة، أشكال دقيقة تتكتب وتتحرك بجودة 60fps،
مقارنات عددية، فيديوهات تعليمية "معلومة بدقة". أقوى خيار عندما يكون الموضوع شكلياً/هندسياً.

## التثبيت (مرة واحدة)
```bash
pip install manim          # يعمل مباشرة (pycairo وmanimpango بعجلات جاهزة)
```
العربية: Pango يشكّل العربية تلقائياً، لكن يجب أن يجد الخط. في هذه البيئة:
```bash
# سجّل الخطوط من مشروعك (بدون الكتابة في مجلد المنزل):
mkdir -p /home/z/my-project/.cache/xdg/fonts
cp download/ai_video_studio/assets/fonts/*.ttf /home/z/my-project/.cache/xdg/fonts/
XDG_DATA_HOME=/home/z/my-project/.cache/xdg fc-cache -f
```
ثم في الكود: `Text("أسرار الأهرامات", font="Almarai", weight=BOLD)`.

## التشغيل
```bash
cd fullmotion
XDG_DATA_HOME=/home/z/my-project/.cache/xdg manim -ql --disable_caching manim_demo.py PyramidsDemo
# -ql 480p15 للتجربة | -qm 720p30 | -qh 1080p60 للنشر | -qk 4K
```
الناتج: `media/videos/<file>/<جودة>/<Class>.mp4`.

## نمط مشهد عربي جاهز
انظر `fullmotion/manim_demo.py`: عنوان عربي + هرم `DrawBorderThenFill` + `Circumscribe`
لإبراز الكلمة. بنى مهمة: `Write`، `Create`، `Transform`، `NumberLine`، `Axes`، `BarChart`،
`ValueTracker` + `always_redraw` (للعدادات الحية)، `MathTex` للمعادلات.

## دمجه في خط القناة
- الصوت: أنتج `timeline.json` عبر `fullmotion/audio_vo.py` ثم زامن `self.wait` والانتقالات على
  توقيتات الجمل (ابنئ `Scene` بعدد ثوانٍ مطابق أو استورد `sched`).
- بعد الرندر: `modules/06_seo_pack.py` ثم `modules/07_upload_youtube.py` كالمعتاد.

## ملاحظات
- ألوان مثل `SAND_E` غير موجودة في Manim 0.22 — استخدم HEX مباشرة `"#D2B48C"`.
- للنصوص العربية الطويلة استخدم عدة `Text` أو `Paragraph(text, font="Almarai", ...)` مع `line_spacing`.
