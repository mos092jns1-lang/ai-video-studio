# -*- coding: utf-8 -*-
"""توليد مشاهد واقعية كاملة الحركة (Full Motion) بنماذج فيديو مفتوحة — تشغيل على Google Colab مجاناً.
- على T4 المجاني: استخدم LTX-Video (سريع).
- على A100/L4 (Colab Pro): استخدم Wan 2.2 TI2V-5B (أعلى جودة، 720p).

الاستخدام داخل Colab (خلية واحدة):
    !pip -q install -U "diffusers>=0.35" transformers accelerate safetensors imageio imageio-ffmpeg
    !python generate_realistic_colab.py --engine ltx --prompt "لقطة سينمائية: عاصفة رملية فوق أهرامات الجيزة عند الغروب، كاميرا تنزلق جانبية بطيئة، إضاءة ذهبية" --frames 121 --fps 24

أو لعدة مشاهد من ملف JSON (قائمة مطالبات نصية):
    !python generate_realistic_colab.py --scenes /content/prompts.json
ثم تُحلَّل النواتج (scene_001.mp4 ...) إلى مجلد المشروع scenes/ وتُركب مع الوحدات المحلية.
"""
import argparse, gc, json, os, time

def _dtype():
    import torch
    return torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16

def gen_ltx(prompt, out, w=768, h=448, nframes=121, steps=50, fps=24, model="Lightricks/LTX-Video"):
    import torch
    try:
        from diffusers import LTXPipeline
    except ImportError:
        from diffusers import LTXVideoPipeline as LTXPipeline
    from diffusers.utils import export_to_video
    pipe = LTXPipeline.from_pretrained(model, torch_dtype=_dtype())
    pipe.to("cuda")
    neg = ("worst quality, worst motion, blurry, jittery, distorted, "
           "watermark, text, static image, still frame")
    video = pipe(prompt=prompt, negative_prompt=neg, width=w, height=h,
                 num_frames=nframes, num_inference_steps=steps, guidance_scale=3.0).frames[0]
    export_to_video(video, out, fps=fps)
    del pipe; gc.collect(); torch.cuda.empty_cache()

def gen_wan(prompt, out, w=960, h=544, nframes=81, steps=30, fps=16, model="Wan-AI/Wan2.2-TI2V-5B"):
    """Wan 2.2 TI2V-5B — أقوى نموذج مفتوح للفيديو المتحرك (يحتاج كرت قوي + cpu offload)."""
    import torch
    from diffusers import WanPipeline, AutoencoderKLWan, WanTransformer3DModel
    from diffusers.utils import export_to_video
    vae = AutoencoderKLWan.from_pretrained(model, subfolder="vae", torch_dtype=_dtype())
    transformer = WanTransformer3DModel.from_pretrained(model, subfolder="transformer", torch_dtype=_dtype())
    pipe = WanPipeline.from_pretrained(model, vae=vae, transformer=transformer, torch_dtype=_dtype())
    pipe.enable_model_cpu_offload()
    neg = "low quality, blurry, static image, still frame, worst quality"
    video = pipe(prompt=prompt, negative_prompt=neg, width=w, height=h,
                 num_frames=nframes, num_inference_steps=steps).frames[0]
    export_to_video(video, out, fps=fps)
    del pipe; gc.collect(); torch.cuda.empty_cache()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", choices=["ltx", "wan"], default="ltx")
    ap.add_argument("--prompt", default="")
    ap.add_argument("--scenes", default="", help="ملف JSON فيه قائمة مطالبات")
    ap.add_argument("--out", default="")
    ap.add_argument("--w", type=int, default=0); ap.add_argument("--h", type=int, default=0)
    ap.add_argument("--frames", type=int, default=0)
    ap.add_argument("--fps", type=int, default=0)
    ap.add_argument("--steps", type=int, default=0)
    a = ap.parse_args()
    defaults = {"ltx": dict(w=768, h=448, nframes=121, steps=50, fps=24),
                "wan": dict(w=960, h=544, nframes=81, steps=30, fps=16)}[a.engine]
    kw = dict(w=a.w or defaults["w"], h=a.h or defaults["h"],
              nframes=a.frames or defaults["nframes"],
              steps=a.steps or defaults["steps"], fps=a.fps or defaults["fps"])
    gen = gen_ltx if a.engine == "ltx" else gen_wan
    if a.scenes:
        prompts = json.load(open(a.scenes, encoding="utf-8"))
        for i, p in enumerate(prompts, 1):
            out = f"scene_{i:03d}.mp4"
            t0 = time.time(); print(f"[{i}/{len(prompts)}] {p[:60]} ...", flush=True)
            gen(p, out, **kw)
            print(f"   -> {out}  ({time.time()-t0:.0f}s)", flush=True)
    elif a.prompt:
        out = a.out or "scene_001.mp4"
        gen(a.prompt, out, **kw)
        print(f"-> {out}")
    else:
        ap.error("استخدم --prompt أو --scenes")
    print("تم. ارفع الملفات إلى مجلد scenes/ في المشروع ثم شغّل الدمج المحلي.")

if __name__ == "__main__":
    main()
