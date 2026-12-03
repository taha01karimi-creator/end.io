"""اثبات اینکه گفتار ویدیوی نهایی همان فایل‌های صوتی Downloads است (هم‌بستگی نمونه‌به‌نمونه)."""
import json
import os
import struct
import subprocess
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
AUDIO = os.path.join(ROOT, "audio")
SR = 8000


def load(path):
    wav = os.path.join(HERE, "_vs.wav")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", path,
                    "-vn", "-ac", "1", "-ar", str(SR), wav], check=True)
    with wave.open(wav) as fh:
        raw = fh.readframes(fh.getnframes())
    os.remove(wav)
    return struct.unpack("<%dh" % (len(raw) // 2), raw)


def pearson(a, b, off, n):
    sa = sb = saa = sbb = sab = 0.0
    for i in range(n):
        x = a[off + i]
        y = b[i]
        sa += x; sb += y; saa += x * x; sbb += y * y; sab += x * y
    den = ((n * saa - sa * sa) * (n * sbb - sb * sb)) ** 0.5
    return (n * sab - sa * sb) / den if den else 0.0


mix = load(os.path.join(HERE, "ad.mp4"))
timeline = json.load(open(os.path.join(ROOT, "timeline.json"), encoding="utf-8"))
print("scene  best_lag(s)  correlation")
for scene in timeline["scenes"]:
    clip = load(os.path.join(AUDIO, scene["voice"]))
    n = min(len(clip), 3 * SR)
    base = int((scene["start"] + 0.35) * SR)
    best = (-2.0, 0.0)
    for d in range(-80, 81, 4):
        off = base + d
        if off < 0 or off + n > len(mix):
            continue
        c = pearson(mix, clip, off, n)
        if c > best[0]:
            best = (c, d / SR)
    print(f"{scene['id']:>5}  {best[1]:+10.3f}  {best[0]:.3f}")
