export interface Segment {
  display_text: string;
  audio_file: string;
  sfx: string;
  visual_element: string;
  start_sec: number;
  duration_sec: number;
  start_frame: number;
  duration_frames: number;
}

export interface SceneData {
  scene_id: number;
  visual_theme: string;
  camera_motion: string;
  transition_in: string;
  character_action: string;
  scene_offset_frames: number;
  scene_duration_frames: number;
  segments: Segment[];
}

export const SPRING = { damping: 14, stiffness: 120 };
export const ARABIC_FONT =
  '"Cairo", "Noto Naskh Arabic", "Amiri", "DejaVu Sans", sans-serif';
