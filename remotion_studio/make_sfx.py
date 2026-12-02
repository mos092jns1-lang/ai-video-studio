#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
make_sfx.py — توليد المؤثرات الصوتية الخمسة محلياً (مجاني 100% بدون تنزيل).

الناتج في public/sfx/:
    pop.mp3      — نقرة قصيرة لبداية ظهور العناصر البصرية (0.12 ثانية)
    whoosh.mp3   — انتقال سينمائي ناعم بين المشاهد (0.65 ثانية)
    ding.mp3     — جرس تأكيد للمعلومات المهمة (0.9 ثانية)
    scribble.mp3 — خربشة سريعة للكتابة/الرسم (0.45 ثانية)
    bg_music.mp3 — موسيقى خلفية هادئة قابلة للتكرار (8 ثوانٍ)

بديل أفضل لاحقاً: ضع ملفات حقيقية من Mixkit في نفس المسارات — الكود لن يتغير.
"""
import os
import subprocess

import numpy as np

BASE = os.path.dirname(os.path.abspath(__file__))
SFX = os.path.join(BASE, "public", "sfx")
SR = 44100


def write_mp3(name: str, x: np.ndarray, gain: float = 0.9) -> None:
    x = x / (np.max(np.abs(x)) + 1e-9) * gain
    pcm = (x * 32767).astype(np.int16)
    wav = os.path.join(SFX, name.replace(".mp3", ".wav"))
    raw = os.path.join(SFX, name.replace(".mp3", ".raw"))
    pcm.tofile(raw)
    with open(wav, "wb") as f:
        f.write(b"RIFF")
        f.write((36 + pcm.nbytes).to_bytes(4, "little"))
        f.write(b"WAVEfmt ")
        f.write((16).to_bytes(4, "little"))
        f.write((1).to_bytes(2, "little"))   # PCM
        f.write((1).to_bytes(2, "little"))   # mono
        f.write((SR).to_bytes(4, "little"))
        f.write((SR * 2).to_bytes(4, "little"))
        f.write((2).to_bytes(2, "little"))
        f.write((16).to_bytes(2, "little"))
        f.write(b"data")
        f.write(pcm.nbytes.to_bytes(4, "little"))
        with open(raw, "rb") as r:
            f.write(r.read())
    os.remove(raw)
    out = os.path.join(SFX, name)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-codec:a",
                    "libmp3lame", "-qscale:a", "4", out], check=True)
    os.remove(wav)
    print(f"  {name}: {os.path.getsize(out)} بايت")


def t(d: float) -> np.ndarray:
    return np.arange(int(SR * d)) / SR


def pop() -> np.ndarray:
    d = 0.12
    x = t(d)
    f = 900 * np.exp(-x * 8) + 300
    return np.sin(2 * np.pi * f * x) * np.exp(-x * 22)


def whoosh() -> np.ndarray:
    d = 0.65
    x = t(d)
    rng = np.random.default_rng(42)
    noise = rng.standard_normal(len(x))
    # فلتر متوسط متحرك متغير العرض = مسح ترددي منخفض→مرتفع→منخفض
    width = (6 + 90 * np.sin(np.pi * x / d) ** 2).astype(int)
    out = np.zeros_like(noise)
    for i, w in enumerate(width):
        a = max(0, i - w // 2)
        b = min(len(noise), i + w // 2 + 1)
        out[i] = noise[a:b].mean() * np.sqrt(w)
    env = np.sin(np.pi * x / d) ** 1.5  # صعود وهبوط ناعم — بلا قفزات
    return out * env


def ding() -> np.ndarray:
    d = 0.9
    x = t(d)
    tone = (np.sin(2 * np.pi * 1568 * x) + 0.5 * np.sin(2 * np.pi * 3136 * x)
            + 0.25 * np.sin(2 * np.pi * 4704 * x))
    return tone * np.exp(-x * 4.5)


def scribble() -> np.ndarray:
    d = 0.45
    x = t(d)
    rng = np.random.default_rng(7)
    noise = rng.standard_normal(len(x))
    gate = ((np.sin(2 * np.pi * 9 * x) > 0.1)).astype(float)
    smooth = np.convolve(noise, np.ones(8) / 8, mode="same")
    return smooth * gate * np.exp(-x * 1.2)


def bg_music() -> np.ndarray:
    d = 8.0
    x = t(d)
    # كورد هادئ (A2 + C3 + E3 + A3) مع تذبذب بطيء وتطبيع حلقي
    def pad(freq, amp, phase):
        trem = 1 - 0.25 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.125 * x + phase))
        return amp * np.sin(2 * np.pi * freq * x + phase) * trem
    y = (pad(110.0, 1.0, 0.0) + pad(130.81, 0.8, 1.1) + pad(164.81, 0.7, 2.3)
         + pad(220.0, 0.45, 3.7) + pad(329.63, 0.18, 0.6))
    y += 0.04 * np.sin(2 * np.pi * 55 * x)  # عمق خفيف
    # تطبيع الحلقة: تلاشي ناعم في الحواف لمنع الطقطقة عند التكرار
    fade = int(SR * 0.4)
    ramp = np.ones_like(y)
    ramp[:fade] = np.linspace(0, 1, fade)
    ramp[-fade:] = np.linspace(1, 0, fade)
    return y * ramp


if __name__ == "__main__":
    os.makedirs(SFX, exist_ok=True)
    print("توليد المؤثرات الصوتية:")
    write_mp3("pop.mp3", pop(), 0.95)
    write_mp3("whoosh.mp3", whoosh(), 0.85)
    write_mp3("ding.mp3", ding(), 0.8)
    write_mp3("scribble.mp3", scribble(), 0.8)
    write_mp3("bg_music.mp3", bg_music(), 0.6)
    print("تمت — الرندر سيستخدمها من public/sfx/")
