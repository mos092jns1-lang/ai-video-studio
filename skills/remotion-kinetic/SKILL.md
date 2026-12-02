# مهارة: Remotion — برمجة الفيديو كصفحة ويب متحركة (React/TypeScript)

## متى تُستخدم؟
مقدمات قناة، شعارات متحركة، تايبوغرافي سريع جداً، إحصاءات متحركة بأسلوب موشن جرافيك
شديد النظافة، أغلفة متحركة. الفيديو = كود React يُرندر إلى MP4 مجاناً.

## متى لا تُستخدم؟
محتوى القناة العربي الأساسي — محرك `fullmotion-2d` أسرع (لا يحتاج npm/كروم) ويخدم العربية
بنفس الجودة. استخدم Remotion للمقدمات والهويات فقط.

## التثبيت والتشغيل
```bash
npx create-video@latest my-intro --blank     # أنشئ مشروعاً (React + TypeScript)
cd my-intro
npx remotion studio                           # معاينة حية في المتصفح
npx remotion render src/Root.tsx Intro out/intro.mp4 --codec=h264
```
في هذه البيئة: الرندر ينزّل Chrome Headless تلقائياً عند أول `render` (احسب دقيقة إضافية).

## نمط مكوّن بسيط (60fps حقيقي)
```tsx
import {useCurrentFrame, useVideoConfig, interpolate, spring} from 'remotion';
export const Intro: React.FC = () => {
  const f = useCurrentFrame(), {fps, durationInFrames} = useVideoConfig();
  const scale = spring({frame: f, fps, config: {damping: 12}});
  const x = interpolate(f, [0, 30], [80, 0], {extrapolateRight: 'clamp'});
  return <div style={{flex: 1, background: '#14121f', justifyContent: 'center', alignItems: 'center', display: 'flex', flexDirection: 'row-reverse'}}>
    <div style={{transform: `translateX(${x}px) scale(${scale})`, fontSize: 120,
                 color: '#f2b632', fontFamily: 'Almarai'}} dir="rtl">خيال</div>
  </div>;
};
```
- العربية: ضع `dir="rtl"` وحدد `fontFamily` بخط مثبت محلياً (assets/fonts).
- المزامنة: `<Sequence from={30}>` + `<Audio src={...}>` + `interpolate` — كل شيء بالإطار.

## دمجه في القناة
1. رندر المقدمة (5-8 ثوانٍ): `npx remotion render ... out/intro.mp4`.
2. اربطها قبل أول مشهد عبر ffmpeg:
   `ffmpeg -i intro.mp4 -i final.mp4 -filter_complex "[0][1]concat=n=2:v=1:a=1" out/full.mp4`.

## بدائل خفيفة في نفس الفئة
- **Pixel2Motion / Open-Motion**: مكتبات تايبوغرافي برمجية أخف (بدون كروم) للاستخدامات الصغيرة.
- الاعتماد الأساسي للقناة يبقى على fullmotion لكل ما هو عربي/صوتي متزامن.
