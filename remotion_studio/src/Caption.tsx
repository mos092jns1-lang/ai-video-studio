import React from "react";
import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { ARABIC_FONT, SPRING } from "./types";

/**
 * قاعدة العزل الزمني الصارم (Strict Layer Unmounting):
 * كل Caption يعيش داخل <Sequence> خاص به في Scene.tsx —
 * إذن يستحيل ظهور نصين في نفس اللحظة (عيب الفيديو الأول لن يتكرر).
 * الدخول دائماً Spring فيزيائي — لا opacity:0→1 مفاجئ.
 */
export const Caption: React.FC<{ text: string }> = ({ text }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const enter = spring({ frame, fps, config: SPRING });
  const exit = interpolate(
    frame,
    [durationInFrames - 10, durationInFrames - 1],
    [1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );

  return (
    <AbsoluteFill
      style={{
        justifyContent: "flex-end",
        alignItems: "center",
        paddingBottom: 40,
        direction: "rtl",
      }}
    >
      <div
        style={{
          fontFamily: ARABIC_FONT,
          fontSize: text.length > 70 ? 46 : text.length > 45 ? 54 : 62,
          fontWeight: 800,
          color: "#ffffff",
          background: "rgba(7,11,22,0.74)",
          border: "2px solid rgba(255,200,80,0.4)",
          borderRadius: 26,
          padding: "26px 52px",
          maxWidth: 1480,
          textAlign: "center",
          lineHeight: 1.55,
          boxShadow: "0 14px 44px rgba(0,0,0,0.5)",
          transform: `translateY(${(1 - enter) * 70}px) scale(${0.9 + enter * 0.1})`,
          opacity: enter * exit,
        }}
      >
        {text}
      </div>
    </AbsoluteFill>
  );
};

/**
 * العنصر البصري المرافق للجملة — في المنطقة الوسطى، خلف العنوان،
 * يدخل بفيزياء Spring ويطفو باستمرار (لا جمود).
 * يدعم: pyramid / question / exclamation / number:N / eye / scroll / none
 */
export const VisualElement: React.FC<{ name: string }> = ({ name }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: SPRING, delay: 3 });
  const float = Math.sin(frame / 17) * 12;
  const fade = interpolate(frame, [0, 8], [0, 1], { extrapolateRight: "clamp" });

  const box: React.CSSProperties = {
    position: "absolute",
    top: 110,
    left: "50%",
    marginLeft: -230,
    width: 460,
    height: 380,
    transformOrigin: "50% 60%",
    transform: `translateY(${(1 - enter) * 90 + float}px) scale(${0.8 + enter * 0.2})`,
    opacity: 0.94 * fade,
    filter: "drop-shadow(0 16px 30px rgba(0,0,0,0.45))",
  };

  if (name === "none" || !name) return null;

  const numMatch = name.match(/^number:(\d+)$/);

  return (
    <div style={box}>
      {name.startsWith("pyramid") && (
        <svg viewBox="0 0 460 380" width="460" height="380">
          <polygon points="230,40 430,340 30,340" fill="url(#gpyr)" stroke="#ffe9a8" strokeWidth={5} />
          <defs>
            <linearGradient id="gpyr" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0" stopColor="#f3c74e" />
              <stop offset="1" stopColor="#b07a1e" />
            </linearGradient>
          </defs>
          {name.includes("cross") && (
            <g stroke="#e33" strokeWidth={10} opacity={0.4 + 0.3 * Math.abs(Math.sin(frame / 10))}>
              <line x1="130" y1="120" x2="330" y2="300" />
              <line x1="330" y1="120" x2="130" y2="300" />
            </g>
          )}
        </svg>
      )}
      {name.includes("question") && (
        <div style={{
          fontFamily: ARABIC_FONT, fontSize: 300, fontWeight: 900, color: "#ffd76a",
          textAlign: "center", width: 460, textShadow: "0 10px 30px rgba(0,0,0,0.5)",
          transform: `rotate(${Math.sin(frame / 15) * 6}deg)`,
        }}>؟</div>
      )}
      {name.includes("exclamation") && (
        <div style={{
          fontFamily: ARABIC_FONT, fontSize: 300, fontWeight: 900, color: "#ff7a5a",
          textAlign: "center", width: 460, textShadow: "0 10px 30px rgba(0,0,0,0.5)",
          transform: `rotate(${Math.sin(frame / 13) * -5}deg)`,
        }}>!</div>
      )}
      {numMatch && (
        <div style={{
          fontFamily: ARABIC_FONT, fontSize: 240, fontWeight: 900, color: "#7ee0a3",
          textAlign: "center", width: 460, textShadow: "0 10px 30px rgba(0,0,0,0.5)",
        }}>{numMatch[1]}</div>
      )}
      {name.includes("eye") && (
        <svg viewBox="0 0 460 380" width="460" height="380">
          <ellipse cx="230" cy="190" rx="190" ry="110" fill="#f3ecd2" stroke="#2255aa" strokeWidth={10} />
          <circle cx="230" cy="190" r={52 + Math.sin(frame / 12) * 5} fill="#1d3f8f" />
          <circle cx="230" cy="190" r={22 + Math.sin(frame / 12) * 2} fill="#0a1030" />
          <ellipse cx="230" cy="190" rx="95" ry="55" fill="none" stroke="#c9971f" strokeWidth={12} opacity={0.65} />
        </svg>
      )}
      {name.includes("scroll") && (
        <svg viewBox="0 0 460 380" width="460" height="380">
          <rect x="90" y="70" width="280" height="240" rx="18" fill="#f4e7c0" stroke="#8a6a33" strokeWidth={8} />
          {[0, 1, 2, 3, 4].map((i) => (
            <rect key={i} x={130} y={110 + i * 40} width={200 - (i % 2) * 46} height="10" rx="5" fill="#8a6a33" opacity={0.5} />
          ))}
          <rect x="60" y="60" width="46" height="260" rx="16" fill="#d8c08c" stroke="#8a6a33" strokeWidth={6} />
          <rect x="354" y="60" width="46" height="260" rx="16" fill="#d8c08c" stroke="#8a6a33" strokeWidth={6} />
        </svg>
      )}
    </div>
  );
};
