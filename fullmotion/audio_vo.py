# -*- coding: utf-8 -*-
"""توليد التعليق الصوتي باللهجة المصرية (edge-tts) مع توقيتات كل كلمة
+ موسيقى شرقية مولّدة برمجياً (حجاز) + جدولة المشاهد + المزج النهائي.
التشغيل:  python audio_vo.py   → يكتب output/<ep>/timeline.json و mix.m4a"""
import asyncio, json, math, os, subprocess, sys, wave
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(ROOT, "..", "output", "ep01_s01"))
os.makedirs(OUT, exist_ok=True)

VOICE = "ar-EG-SalmaNeural"   # صوت مصري أنثوي (بديل: ar-EG-ShakirNeural)
RATE = "+12%"

LINES = [
    "استنى! كل اللي تعرفه عن الأهرامات ممكن يكون غلط!",
    "اللي بنوا الأهرامات مش عبيد، دي أكبر كذبة في التاريخ!",
    "كانوا عمال مأجورين، بياخدوا أكل، وسكن، وطب مجاني!",
    "ومن كتر الفرح، كانوا بيسموا نفسهم أصدقاء خوفو!",
    "وفيه هرم بنوا نصه وحسوا إنه هيقع، فقلبوا زاوية البناء في النص، اسمه الهرم المنحني!",
    "والهرم الأكبر فضل أطول مبنى في العالم 3800 سنة!",
    "لو المعلومات دي جديدة عليك، اعمل اشترك دلوقتي، عشان الجاي أغرب بكتير!",
]

def dur_of(path):
    r = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                 "-of", "csv=p=0", path]).decode().strip()
    return float(r)

async def gen_vo():
    import edge_tts
    meta = {"voice": VOICE, "lines": []}
    for i, text in enumerate(LINES):
        mp3 = os.path.join(OUT, f"vo_{i}.mp3")
        c = edge_tts.Communicate(text, VOICE, rate=RATE, boundary="WordBoundary")
        words = []
        with open(mp3, "wb") as f:
            async for ch in c.stream():
                if ch["type"] == "audio":
                    f.write(ch["data"])
                elif ch["type"] == "WordBoundary":
                    words.append({"w": ch["text"], "t": ch["offset"] / 1e7, "d": ch["duration"] / 1e7})
        if not words:  # خطة بديلة: توزيع زمني متناسب مع طول الكلمة
            toks = text.replace("،", " ").replace("!", " ").replace(":", " ").split()
            ws = [max(2, len(w)) for w in toks]; sw = sum(ws)
            dur = dur_of(mp3) - 0.15
            t0, words = 0.02, []
            for w, wgt in zip(toks, ws):
                d = dur * wgt / sw
                words.append({"w": w, "t": t0, "d": d}); t0 += d
        meta["lines"].append({"text": text, "mp3": mp3, "dur": dur_of(mp3), "words": words})
        print(f"line {i}: {meta['lines'][-1]['dur']:.2f}s  {len(words)} words")
    return meta

def synth_music(duration, path, sr=44100, bpm=102):
    """موسيقى شرقية خفيفة (مقام حجاز) مولدة بالكامل بلا ملفات خارجية."""
    rng = np.random.default_rng(7)
    spb = 60.0 / bpm
    total = int(duration * sr)
    out = np.zeros(total, np.float32)

    def add(sig, at):
        i = int(at * sr)
        if i < total:
            m = min(len(sig), total - i)
            out[i:i + m] += sig[:m]

    def kick():
        n = int(0.30 * sr); t = np.arange(n) / sr
        f = 105 * np.exp(-t * 11) + 44
        return (np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 14)).astype(np.float32) * 0.9

    def tek():
        n = int(0.07 * sr); t = np.arange(n) / sr
        x = np.diff(rng.standard_normal(n) * np.exp(-t * 85), prepend=0.0)
        m = np.max(np.abs(x)) + 1e-9
        return (x / m * np.exp(-t * 55) * 0.5).astype(np.float32)

    def pluck(freq, dur=0.7, amp=0.30):
        n = int(dur * sr); t = np.arange(n) / sr
        env = np.exp(-t * 5.0) * (1 - np.exp(-t * 700))
        x = sum(np.sin(2 * np.pi * freq * k * t) / k ** 1.3 for k in (1, 2, 3, 4))
        return (x * env * amp).astype(np.float32)

    D, Eb, Fs, G, A, Bb, Cs, D5 = 293.66, 311.13, 369.99, 392.0, 440.0, 466.16, 554.37, 587.33
    mel = [D, Eb, Fs, A, G, Fs, Eb, D, A, Bb, A, G, Fs, Eb, D, D5]
    tb, beat = 0.0, 0
    while tb < duration:
        if beat % 2 == 0: add(kick(), tb)
        else: add(tek(), tb)
        if beat % 4 in (0, 3):
            add(pluck(mel[beat % len(mel)], 0.8, 0.26), tb + spb * 0.5)
        tb += spb; beat += 1

    out = np.tanh(out * 1.35) * 0.62
    fade = int(0.9 * sr)
    out[:fade] *= np.linspace(0, 1, fade)
    out[-fade:] *= np.linspace(1, 0, fade)
    st = np.column_stack([out, out]).reshape(-1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((st * 32767).astype(np.int16).tobytes())

def build_timeline(meta, gap=0.42, lead=0.55):
    sched, t = [], lead
    for ln in meta["lines"]:
        sched.append(t); t += ln["dur"] + gap
    total = sched[-1] + meta["lines"][-1]["dur"] + 0.75
    return sched, total

def mix(meta, sched, total, music="music.wav"):
    mp = os.path.join(OUT, music)
    synth_music(total, mp)
    n = len(meta["lines"])
    ins, flt = [], []
    for i, ln in enumerate(meta["lines"]):
        ins += ["-i", ln["mp3"]]
        ms = int(sched[i] * 1000)
        flt.append(f"[{i}:a]adelay={ms}:all=1[a{i}]")
    flt.append(f"[{n}:a]volume=0.16[am]")
    join = "".join(f"[a{i}]" for i in range(n)) + "[am]"
    flt.append(f"{join}amix=inputs={n + 1}:normalize=0:duration=longest[out]")
    mixp = os.path.join(OUT, "mix.m4a")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-i", mp,
                    "-filter_complex", ";".join(flt), "-map", "[out]",
                    "-c:a", "aac", "-b:a", "192k", mixp], check=True)
    return mixp

def main():
    meta = asyncio.run(gen_vo())
    sched, total = build_timeline(meta)
    meta["sched"], meta["total"] = sched, total
    mixp = mix(meta, sched, total)
    meta["mix"] = mixp
    with open(os.path.join(OUT, "timeline.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print(f"TOTAL {total:.2f}s  mix={mixp}")

if __name__ == "__main__":
    main()
