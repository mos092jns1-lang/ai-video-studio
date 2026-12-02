import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile } from "remotion";
import manifest from "./timeline_manifest.json";
import { SceneBlock } from "./Scene";

/**
 * التكوين الرئيسي: فيديو يومي 1920x1080 @30fps — مشاهد متتالية معزولة.
 * الموسيقى الخلفية حلقة هادئة طوال المدة بمستوى 0.08.
 */
export const Longform: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: "#05070f" }}>
      <Audio src={staticFile("sfx/bg_music.mp3")} volume={0.08} loop />
      {(manifest as any).map((scene: any) => (
        <Sequence
          key={scene.scene_id}
          from={scene.scene_offset_frames}
          durationInFrames={scene.scene_duration_frames}
          name={`مشهد ${scene.scene_id}`}
        >
          <SceneBlock scene={scene} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
