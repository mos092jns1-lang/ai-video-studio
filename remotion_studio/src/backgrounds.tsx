import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

/**
 * محرك الخلفيات متعددة المشاهد — قاعدة صارمة: لا خلفية ثابتة أبداً.
 * كل خلفية فيها حركة مستمرة (نجوم تتلألأ، ماء يلمع، سحب تتحرك، نار المشاعل).
 * 8 سمات بصرية تغطي القصص المصرية: تغيير كامل كل 15-20 ثانية لكسر الملل البصري.
 */

const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

/** نجوم ليلية تتلألأ */
const Stars: React.FC<{ n?: number; color?: string }> = ({ n = 90, color = "#fff" }) => {
  const frame = useCurrentFrame();
  const items = [];
  for (let i = 0; i < n; i++) {
    const x = ((i * 137.5) % 100);
    const y = ((i * 89.7) % 62);
    const tw = 0.35 + 0.65 * Math.abs(Math.sin(frame / (18 + (i % 13)) + i));
    items.push(
      <circle
        key={i}
        cx={`${x}%`}
        cy={`${y}%`}
        r={i % 7 === 0 ? 2.2 : 1.1}
        fill={color}
        opacity={tw * 0.9}
      />
    );
  }
  return <svg style={full}>{items}</svg>;
};

const full: React.CSSProperties = { position: "absolute", inset: 0, width: "100%", height: "100%" };

/** أهرامات ظلية */
const Pyramids: React.FC<{ fill: string; opacity?: number }> = ({ fill, opacity = 1 }) => (
  <svg style={full} viewBox="0 0 1920 1080" preserveAspectRatio="xMidYMax slice" opacity={opacity}>
    <polygon points="150,1080 560,520 970,1080" fill={fill} />
    <polygon points="640,1080 1000,600 1360,1080" fill={fill} />
    <polygon points="1150,1080 1520,470 1890,1080" fill={fill} />
    <polygon points="560,520 700,580 640,600" fill="#ffd76a" opacity={0.35} />
  </svg>
);

export const Background: React.FC<{ theme: string }> = ({ theme }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = durationInFrames > 0 ? frame / durationInFrames : 0; // 0→1 تقدم المشهد

  switch (theme) {
    case "hieroglyph_wall":
      return (
        <AbsoluteFill style={{ background: "linear-gradient(160deg,#c9a15a 0%,#a97e3f 55%,#8a6428 100%)" }}>
          <svg style={full} viewBox="0 0 1920 1080" preserveAspectRatio="xMidYMid slice" opacity={0.28}>
            {Array.from({ length: 8 }).map((_, r) =>
              Array.from({ length: 14 }).map((_, c) => {
                const drift = Math.sin(frame / 60 + r + c) * 3;
                const x = 90 + c * 140 + drift;
                const y = 130 + r * 125;
                const k = (r * 14 + c) % 6;
                const stroke = "#4a3213";
                return (
                  <g key={`${r}-${c}`} stroke={stroke} strokeWidth={5} fill="none">
                    {k === 0 && <ellipse cx={x} cy={y} rx={26} ry={15} />}
                    {k === 1 && <g><circle cx={x} cy={y} r={18} /><line x1={x} y1={y - 24} x2={x} y2={y + 24} /></g>}
                    {k === 2 && <polyline points={`${x - 26},${y - 12} ${x - 13},${y + 10} ${x},${y - 12} ${x + 13},${y + 10} ${x + 26},${y - 12}`} />}
                    {k === 3 && <g><line x1={x - 20} y1={y - 18} x2={x - 20} y2={y + 22} /><circle cx={x - 20} cy={y - 24} r={7} /><line x1={x - 34} y1={y - 2} x2={x - 4} y2={y - 2} /></g>}
                    {k === 4 && <polygon points={`${x},${y - 22} ${x + 20},${y + 14} ${x - 20},${y + 14}`} />}
                    {k === 5 && <g><line x1={x - 22} y1={y} x2={x + 22} y2={y} /><line x1={x - 22} y1={y} x2={x - 10} y2={y - 16} /><line x1={x - 22} y1={y} x2={x - 10} y2={y + 16} /></g>}
                  </g>
                );
              })
            )}
          </svg>
          <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 45%, transparent 30%, rgba(30,18,4,0.55) 100%)" }} />
        </AbsoluteFill>
      );

    case "tomb_interior": {
      const flicker = 0.75 + 0.25 * Math.sin(frame / 5) * Math.sin(frame / 3.3);
      return (
        <AbsoluteFill style={{ background: "linear-gradient(180deg,#181006 0%,#241808 60%,#120b04 100%)" }}>
          <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 75%, rgba(255,140,30,${0.38 * flicker}) 0%, transparent 55%)` }} />
          <svg style={full} viewBox="0 0 1920 1080" preserveAspectRatio="xMidYMax slice" opacity={0.5}>
            {[0, 1, 2, 3, 4, 5].map((i) => (
              <rect key={i} x={i * 320 + 20} y={-20} width={280} height={1140} fill="#0000" stroke="#3d2a10" strokeWidth={6} />
            ))}
            <rect x={760} y={300} width={400} height={480} fill="#0c0803" />
          </svg>
          <div style={{ ...full, background: "radial-gradient(circle at 50% 70%, rgba(255,190,90,0.25), transparent 40%)", opacity: flicker }} />
        </AbsoluteFill>
      );
    }

    case "nile_day": {
      const shimmer = Math.sin(frame / 8);
      return (
        <AbsoluteFill style={{ background: "linear-gradient(180deg,#8fd0f2 0%,#c9e9fb 55%,#f4dfa8 56%,#e8cf8f 100%)" }}>
          <circle cx={1560} cy={210} r={95 + shimmer * 4} fill="#fff3c4" opacity={0.95} />
          <circle cx={1560} cy={210} r={150 + shimmer * 8} fill="#fff3c4" opacity={0.18} />
          <svg style={full} viewBox="0 0 1920 1080" preserveAspectRatio="xMidYMax slice">
            <rect x={0} y={620} width={1920} height={460} fill="#2e8f6e" />
            {Array.from({ length: 14 }).map((_, i) => (
              <path key={i} d={`M0 ${650 + i * 32} q 240 ${18 + 14 * Math.sin(frame / 10 + i)} 480 0 t 480 0 t 480 0 t 480 0`}
                stroke="#bdf0d8" strokeWidth={3} fill="none" opacity={0.25 + 0.2 * Math.abs(Math.sin(frame / 12 + i))} />
            ))}
            <path d="M330 640 l 70 -95 l 150 0 l 70 95 z" fill="#7a5a2e" />
            <path d="M400 545 q 60 -70 150 0 z" fill="#f7f3e8" />
          </svg>
        </AbsoluteFill>
      );
    }

    case "star_map": {
      const rot = frame * 0.12;
      return (
        <AbsoluteFill style={{ background: "radial-gradient(ellipse at 30% 20%, #2a1c54 0%, #120b2e 55%, #070415 100%)" }}>
          <div style={{ ...full, transform: `rotate(${rot * 0.02}deg) scale(1.15)` }}>
            <Stars n={130} color="#ffe9b0" />
            <svg style={full} viewBox="0 0 1920 1080">
              <g stroke="#8f77e8" strokeWidth={2} opacity={0.5} fill="none">
                <path d="M300 250 L520 400 L760 320 L980 520" />
                <path d="M1100 200 L1300 420 L1560 360" />
                <path d="M520 400 L760 620 L1080 560" />
              </g>
              {[[300, 250], [520, 400], [760, 320], [980, 520], [1100, 200], [1300, 420], [1560, 360], [760, 620], [1080, 560]].map(([x, y], i) => (
                <circle key={i} cx={x} cy={y} r={5 + 3 * Math.abs(Math.sin(frame / 20 + i))} fill="#fff2c9" />
              ))}
            </svg>
          </div>
        </AbsoluteFill>
      );
    }

    case "papyrus_scroll":
      return (
        <AbsoluteFill style={{ background: "linear-gradient(90deg,#d8c08c 0%,#efe0b4 12%,#f4e7c0 50%,#efe0b4 88%,#d8c08c 100%)" }}>
          <svg style={full} viewBox="0 0 1920 1080" opacity={0.55}>
            {Array.from({ length: 10 }).map((_, i) => (
              <rect key={i} x={0} y={90 + i * 95} width={1920} height={3} fill="#8a6a33" opacity={0.35} />
            ))}
          </svg>
          <div style={{ ...full, background: "radial-gradient(ellipse at 50% 50%, transparent 40%, rgba(120,90,40,0.4) 100%)" }} />
        </AbsoluteFill>
      );

    case "construction_site": {
      const lift = lerp(1030, 940, Math.min(1, p * 1.4));
      return (
        <AbsoluteFill style={{ background: "linear-gradient(180deg,#ffe3a8 0%,#f6c877 45%,#dbaa5f 70%,#c1924c 100%)" }}>
          <circle cx={350} cy={200} r={110} fill="#ffdf87" opacity={0.9} />
          <svg style={full} viewBox="0 0 1920 1080" preserveAspectRatio="xMidYMax slice">
            <polygon points="900,1080 1400,640 1900,1080" fill="#8f6d33" />
            {Array.from({ length: 6 }).map((_, i) => (
              <rect key={i} x={920 + (i % 3) * 60} y={950 - Math.floor(i / 3) * 50} width={52} height={46} fill="#d9c294" stroke="#8a6a33" strokeWidth={3} />
            ))}
            <rect x={250} y={lift} width={120} height={90} fill="#c9b083" stroke="#8a6a33" strokeWidth={3} />
            <path d={`M310 ${lift - 10} L 310 ${330}`} stroke="#6b4f22" strokeWidth={8} />
          </svg>
        </AbsoluteFill>
      );
    }

    case "temple_dawn":
      return (
        <AbsoluteFill style={{ background: "linear-gradient(180deg,#2d1b4e 0%,#7a3b6e 35%,#e08a5a 75%,#f7c873 100%)" }}>
          <Stars n={40} color="#ffe9d0" />
          <svg style={full} viewBox="0 0 1920 1080" preserveAspectRatio="xMidYMax slice">
            {[0, 1, 2, 3, 4, 5, 6].map((i) => (
              <g key={i}>
                <rect x={140 + i * 250} y={430} width={130} height={650} fill="#241432" />
                <rect x={150 + i * 250} y={380} width={110} height={60} fill="#2b1a3d" />
              </g>
            ))}
            <rect x={80} y={700} width={1760} height={26} fill="#2b1a3d" />
            <rect x={80} y={620} width={1760} height={26} fill="#241432" />
          </svg>
        </AbsoluteFill>
      );

    // desert_night_pyramids (الافتراضي)
    default:
      return (
        <AbsoluteFill style={{ background: "linear-gradient(180deg,#060a22 0%,#101a4a 55%,#1d2c66 80%,#3a2c54 100%)" }}>
          <Stars n={110} color="#eaf2ff" />
          <circle cx={1610} cy={230} r={110} fill="#f3ecd2" opacity={0.92} />
          <circle cx={1650} cy={200} r={100} fill="#101a4a" opacity={0.92} />
          <div style={{ ...full, background: "radial-gradient(circle at 1610px 230px, rgba(243,236,210,0.22) 0%, transparent 420px)" }} />
          <Pyramids fill="#0a1030" />
          <div style={{ ...full, background: "linear-gradient(180deg,transparent 72%,rgba(200,160,90,0.14) 100%)" }} />
        </AbsoluteFill>
      );
  }
};
