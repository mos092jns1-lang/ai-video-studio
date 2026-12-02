# مهارة: Blender 3D — كرتون 3D بكاميرات وشخصيات متحركة عبر بايثون

## متى تُستخدم؟
كرتون 3D، شخصيات مجسمة، منتجات تدور، مشاهد معابد/أهرامات ثلاثية الأبعاد — بجودة أفلام
وحواسيب بكسار تقريباً دون أي نموذج AI فيديو.

## خيارا التشغيل
### أ) محلياً (أي جهاز)
1. ثبّت Blender 4.x من blender.org/download (لا يحتاج GPU للرندر بـ Cycles CPU).
2. شغّل المشهد الجاهز:
   ```bash
   blender -b -P blender/pyramid_scene.py     # هرم بكاميرا مدارية 300° + dolly-in
   ```
   الناتج: `output/blender_pyramid.mp4`.
3. لتشغيله عبر بايثون فقط: `pip install bpy` — يتطلب **Python 3.11** بالضبط (لا توجد عجلة
   لـ 3.12+؛ لذلك في هذه البيئة نستخدم ملف Blender الكامل كما فوق).

### ب) على Colab GPU مجاناً (أسرع 20-50 مرة)
```python
!wget -q https://download.blender.org/release/Blender4.2/blender-4.2.14-linux-x64.tar.xz
!tar -xf blender-4.2.14-linux-x64.tar.xz
!blender-4.2.14-linux-x64/blender -b -P pyramid_scene.py
from google.colab import files; files.download("output/blender_pyramid.mp4")
```

## نقاط أساسية في كتابة سكربتات bpy
- نظّف المشهد أولاً: `bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()`.
- الحركة عبر Keyframes: `obj.keyframe_insert(data_path="location", frame=f)` —
  المنحنيات (F-Curves) تعطي حركة ناعمة تلقائياً.
- تتبع الهدف: قيد `TRACK_TO` على الكاميرا (انظر pyramid_scene.py) = مدارات سينمائية حقيقية.
- محرك الرندر: `CYCLES` (يعمل CPU وGPU). **EEVEE يحتاج GPU بشاشة — تجنبه في التشغيل الصامت.**
- التصدير: `image_settings.file_format='FFMPEG'` + `bpy.ops.render.render(animation=True)`.
- الصوت يضاف بعدها بـ ffmpeg (سكربتات Blender لا تشمل الصوت).

## خط إنتاج كامل 3D (حلقة كرتون)
1. اكتب سكربت المشهد (شخصيات + فيزياء `bpy.ops.rigidbody` إن لزم) → رندر MP4.
2. الصوت المصري: `fullmotion/audio_vo.py` → `mix.m4a`.
3. الدمج: `ffmpeg -i scene.mp4 -i mix.m4a -c:v copy -c:a aac -shortest final.mp4`.
4. SEO + النشر: `modules/06_seo_pack.py` ثم `modules/07_upload_youtube.py`.

## بدائل جاهزة للتوسع
`ifBars/blender-agent-studio` (ربط وكلاء عبر MCP)، `otdnnc/Animato` (تحويل مجسمات fbx/gltf
لمتحركة تلقائياً)، `huanngzh/bpy-renderer` (تصيير برمجي متعدد الكاميرات) — كلها فوق نفس نمط bpy.
