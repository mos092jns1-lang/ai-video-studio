import React from "react";
import {
  staticFile,
  useCurrentFrame,
  useVideoConfig,
  spring,
} from "remotion";
import { useAudioData, visualizeAudio } from "@remotion/media-utils";
import { SceneData, SPRING } from "./types";

/**
 * الشخصية المصرية متعددة الطبقات — بديل الرسم البدائي الجامد.
 * الطبقات المستقلة: body (تنفس مستمر) / head / eyes (رمش) /
 * mouth (مزامنة شفاه مع الصوت الفعلي useAudioData+visualizeAudio) /
 * leftArm + rightArm (إيماءات فيزيائية Spring).
 */
export const Character: React.FC<{ action: string; scene: SceneData }> = ({
  action,
  scene,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // المقطع الصوتي النشط في هذا الإطار (لتشغيل الفم مع الكلام الفعلي)
  const segs = scene.segments.length
    ? scene.segments
    : [{ audio_file: "", start_frame: 0, duration_frames: 0 }];
  const active =
    segs.find(
      (s) => frame >= s.start_frame && frame < s.start_frame + s.duration_frames
    ) ?? segs[0];
  const speaking =
    active.audio_file !== "" &&
    frame >= active.start_frame &&
    frame < active.start_frame + active.duration_frames - 5;

  // Hook ثابت العدد دائماً (قواعد React) — المصدر يتغير حسب المقطع النشط
  const audioData = useAudioData(active.audio_file ? staticFile(active.audio_file) : null);
  const amp =
    speaking && audioData
      ? visualizeAudio({
          fps,
          audioData,
          frame: Math.max(0, frame - active.start_frame),
          numberOfSamples: 16,
        })
      : 0;
  // فم: مغلق 0.12 → مفتوح 1.0 حسب شدة الصوت الحقيقية
  const mouthOpen = 0.12 + Math.min(1, amp * 1.8) * 0.88;

  // تنفس مستمر + رمش كل ~4 ثوانٍ
  const breathe = Math.sin(frame / 34) * 3;
  const blink = frame % 115 < 7 ? 0.12 : 1;

  // إيماءات الذراعين (Spring — لا ظهور مفاجئ)
  const enter = spring({ frame, fps, config: SPRING });
  const gesture =
    action === "pointing"
      ? Math.sin(frame / 14) * 6
      : action === "calm"
      ? Math.sin(frame / 26) * 3
      : Math.sin(frame / 11) * 14; // explaining_excited
  const armL = -8 + gesture;
  const armR = 8 - gesture;

  return (
    <div
      style={{
        position: "absolute",
        left: 70,
        bottom: 26,
        width: 380,
        height: 480,
        transformOrigin: "50% 100%",
        transform: `scale(${0.86 + enter * 0.14})`,
        opacity: enter,
        filter: "drop-shadow(0 18px 34px rgba(0,0,0,0.5))",
      }}
    >
      <svg viewBox="0 0 380 480" width="380" height="480">
        <defs>
          <linearGradient id="tunic" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#f6ecd4" />
            <stop offset="1" stopColor="#d9c493" />
          </linearGradient>
          <linearGradient id="nemes" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#f3c74e" />
            <stop offset="1" stopColor="#2255aa" />
          </linearGradient>
        </defs>

        {/* body — تنفس مستمر */}
        <g transform={`translate(0 ${breathe * 0.6})`}>
          <path d="M110 210 L270 210 L300 470 L80 470 Z" fill="url(#tunic)" stroke="#8a6a33" strokeWidth={5} />
          <rect x={80} y={452} width={220} height={18} fill="#b58a3a" opacity={0.6} />

          {/* rightArm */}
          <g transform={`rotate(${armR} 262 235)`} style={{ transformOrigin: "262px 235px" }}>
            <rect x={252} y={228} width={26} height={150} rx={13} fill="url(#tunic)" stroke="#8a6a33" strokeWidth={4} />
            <circle cx={265} cy={388} r={17} fill="#e0a86b" />
          </g>
          {/* leftArm */}
          <g transform={`rotate(${armL} 118 235)`} style={{ transformOrigin: "118px 235px" }}>
            <rect x={102} y={228} width={26} height={150} rx={13} fill="url(#tunic)" stroke="#8a6a33" strokeWidth={4} />
            <circle cx={115} cy={388} r={17} fill="#e0a86b" />
          </g>

          {/* head */}
          <g transform={`translate(0 ${breathe})`}>
            <rect x={88} y={60} width={204} height={150} rx={26} fill="url(#nemes)" stroke="#7a5a1a" strokeWidth={5} />
            <rect x={88} y={150} width={204} height={66} rx={24} fill="#2255aa" opacity={0.85} />
            <ellipse cx={190} cy={150} rx={74} ry={82} fill="#e8b577" />
            {/* العينان — رمش طبيعي */}
            <g>
              <ellipse cx={163} cy={132} rx={12} ry={13 * blink} fill="#22160c" />
              <ellipse cx={217} cy={132} rx={12} ry={13 * blink} fill="#22160c" />
              <ellipse cx={166} cy={128} rx={3.5} ry={4 * blink} fill="#fff" opacity={0.9} />
              <ellipse cx={220} cy={128} rx={3.5} ry={4 * blink} fill="#fff" opacity={0.9} />
            </g>
            {/* الحاجبان */}
            <path d="M148 114 q 15 -9 30 -2" stroke="#3a240e" strokeWidth={5} fill="none" />
            <path d="M202 112 q 15 -7 30 2" stroke="#3a240e" strokeWidth={5} fill="none" />
            {/* الفم — مزامنة الشفاه مع الصوت */}
            <ellipse
              cx={190}
              cy={188}
              rx={16 + mouthOpen * 10}
              ry={3 + mouthOpen * 13}
              fill="#5b1c14"
              stroke="#7a2f24"
              strokeWidth={2}
            />
            {/* الكحل المصري */}
            <path d="M143 132 h 38" stroke="#1d2b6b" strokeWidth={4} opacity={0.55} />
            <path d="M199 132 h 38" stroke="#1d2b6b" strokeWidth={4} opacity={0.55} />
          </g>
        </g>
      </svg>
    </div>
  );
};
