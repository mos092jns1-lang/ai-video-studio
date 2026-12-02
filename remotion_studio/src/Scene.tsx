import React from "react";
import {
  AbsoluteFill,
  Audio,
  interpolate,
  Sequence,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { SceneData, SPRING } from "./types";
import { Background } from "./backgrounds";
import { Character } from "./Character";
import { Caption, VisualElement } from "./Caption";

/**
 * كتلة المشهد — القواعد الصارمة:
 * 1) انتقال دخول ناعم (slide/crossfade/zoom) بفيزياء Spring — ممنوع الوميض الأبيض نهائياً
 * 2) خروج متلاشي في آخر 14 إطاراً (بديل قطع المونتاج الحاد)
 * 3) حركة كاميرا مستمرة على الخلفية (zoom/pan) طول المشهد
 * 4) كل جملة (segment) في <Sequence> معزول خاص بها → العزل الزمني مضمون بنيوياً
 */
export const SceneBlock: React.FC<{ scene: SceneData }> = ({ scene }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const enter = spring({ frame, fps, config: SPRING });

  // --- انتقال الدخول السينمائي (لا وميض أبيض أبداً) ---
  let enterStyle: React.CSSProperties = {};
  switch (scene.transition_in) {
    case "slide_left":
      enterStyle = { transform: `translateX(${(1 - enter) * 1920}px)` };
      break;
    case "slide_right":
      enterStyle = { transform: `translateX(${(enter - 1) * 1920}px)` };
      break;
    case "zoom":
      enterStyle = {
        transform: `scale(${0.82 + enter * 0.18})`,
        opacity: enter,
      };
      break;
    default:
      enterStyle = { opacity: enter }; // crossfade
  }

  // --- خروج متلاشي ناعم ---
  const exit = interpolate(
    frame,
    [durationInFrames - 14, durationInFrames - 1],
    [1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );

  return (
    <AbsoluteFill
      style={{
        ...enterStyle,
        opacity: (enterStyle.opacity ?? 1) * exit,
        backgroundColor: "#05070f",
      }}
    >
      {/* الخلفية بحركة كاميرا مستمرة */}
      <AbsoluteFill style={{ transform: cameraTransform(scene.camera_motion, frame, durationInFrames), willChange: "transform" }}>
        <Background theme={scene.visual_theme} />
      </AbsoluteFill>

      {/* مؤثر انتقال المشهد */}
      <Audio src={staticFile("sfx/whoosh.mp3")} volume={0.22} />

      {/* الشخصية متعددة الطبقات مع مزامنة الشفاه */}
      <Character action={scene.character_action} scene={scene} />

      {/* الجُمل — كل جملة في Sequence معزول (عزل زمني صارم) */}
      {scene.segments.map((seg, i) => (
        <Sequence
          key={i}
          from={seg.start_frame}
          durationInFrames={seg.duration_frames}
          name={`جملة ${i + 1}`}
        >
          <VisualElement name={seg.visual_element} />
          <Caption text={seg.display_text} />
          {/* التعليق الصوتي — التوقيت مطابق للمدة المقاسة بالمللي ثانية */}
          <Audio src={staticFile(seg.audio_file)} volume={1} />
          {/* مؤثر ظهور العنصر البصري */}
          <Audio src={staticFile("sfx/" + (seg.sfx || "pop.mp3"))} volume={0.4} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};

/** حركة الكاميرا المستمرة: scale(1→1.08) أو Pan أفقي */
function cameraTransform(motion: string, frame: number, dur: number): string {
  switch (motion) {
    case "slow_zoom_out":
      return `scale(${interpolate(frame, [0, dur], [1.08, 1])})`;
    case "pan_right":
      return `scale(1.08) translateX(${interpolate(frame, [0, dur], [42, -42])}px)`;
    case "pan_left":
      return `scale(1.08) translateX(${interpolate(frame, [0, dur], [-42, 42])}px)`;
    default:
      return `scale(${interpolate(frame, [0, dur], [1, 1.08])})`; // slow_zoom_in
  }
}
