import React from "react";
import { Composition, registerRoot } from "remotion";
import manifest from "./timeline_manifest.json";
import { Longform } from "./Longform";
import "./style.css";

const FPS = 30;

// المدة الكلية = آخر مشهد + نهايته + ثانية ذيل
const scenes = manifest as any[];
const last = scenes[scenes.length - 1] ?? { scene_offset_frames: 30, scene_duration_frames: 30 };
const totalFrames =
  (last.scene_offset_frames ?? 0) + (last.scene_duration_frames ?? 0) + 30;

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="Longform"
      component={Longform}
      durationInFrames={Math.max(totalFrames, 60)}
      fps={FPS}
      width={1920}
      height={1080}
      defaultProps={{}}
    />
  );
};
registerRoot(RemotionRoot);
