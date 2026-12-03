"""ساخت صدا و تایم‌لاین تبلیغ دوبعدی؛ خروجی: timeline.json + build/mix.m4a"""

import json
import math
import os
import random
import struct
import subprocess
import sys
import urllib.request
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio")
BUILD = os.path.join(HERE, "build")
SR = 48000

# ---------------------------------------------------------------------------
# انتخاب صدا
# گوینده/برنامه‌نویس = «آرش» (ElevenLabs، مرد فارسی، روشن و حرفه‌ای)
# مشتری = «سارا» (ElevenLabs، زن فارسی با لهجهٔ تهرانی، واضح و صمیمی)
# هر دو فارسی بومی‌اند و همهٔ کلمات را درست تلفظ می‌کنند.
# اگر کلید ElevenLabs موجود نبود یا --edge داده شود، صداهای Azure (Farid/Dilara) می‌آیند.
# ---------------------------------------------------------------------------

def _load_env() -> None:
    path = os.path.join(HERE, "..", "..", ".env")
    if not os.path.exists(path):
        return
    for raw in open(path, encoding="utf-8", errors="ignore"):
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env()
ELEVEN_KEY = os.environ.get("ELEVENLABS_API_KEY", "").strip()
ELEVEN_MODEL = os.environ.get("ELEVENLABS_MODEL", "eleven_v3").strip()
USE_EDGE = "--edge" in sys.argv or not ELEVEN_KEY
EXTERNAL = "--external" in sys.argv

# برش فایل‌های ElevenLabs دستی (یک فایل برای هر نقش) به خطوط صحنه‌ها.
# مرزها از سکوت‌های تشخیص‌داده‌شده انتخاب شده و با شروع صحنه‌های ویدیو هم‌زمان می‌شوند.
SPLITS = {
    "s1": ("jack", 0.000, 5.574),
    "s2": ("jessica", 0.000, 4.653),
    "s3": ("jack", 5.999, 13.757),
    "s4": ("jessica", 4.968, 9.730),
    "s5": ("jack", 14.163, 20.780),
    "s6": ("jessica", 10.120, 14.819),
    "s7": ("jack", 21.203, 26.490),
    "s8": ("jack", 26.855, 30.086),
}

NARRATOR = {"voice": "Mn0jJ3FC9Ijz7lQe8ELI", "name": "Arash", "rate": "-4%", "pitch": "+0Hz"}
CUSTOMER = {"voice": "RBEKbcQ62sKk2tsmPsAU", "name": "Sara", "rate": "-2%", "pitch": "+0Hz"}
EDGE_NARRATOR = "fa-IR-FaridNeural"
EDGE_CUSTOMER = "fa-IR-DilaraNeural"

LINES = [
    {
        "id": "s1",
        **NARRATOR,
        "text": "کسب‌وکارت رو حرفه‌ای‌تر کن؛ با یک سایت اختصاصی که از صفر با کد نوشته می‌شه.",
        "min": 5.2,
        "pad": 0.9,
    },
    {
        "id": "s2",
        **CUSTOMER,
        "text": "من یه فروشگاه لباس دارم. از کجا بدونم سایتم واقعاً امنه؟",
        "min": 5.6,
        "pad": 0.9,
    },
    {
        "id": "s3",
        **NARRATOR,
        "text": "امنیت از پایه ساخته می‌شه: احراز هویت روی هر مسیر، اعتبارسنجی ورودی‌ها، و پشتیبان‌گیری منظم.",
        "min": 8.6,
        "pad": 0.9,
    },
    {
        "id": "s4",
        **CUSTOMER,
        "text": "کدش مال خودم می‌شه؟ بعداً بخوام چیزی رو تغییر بدم، گیر نمی‌کنم؟",
        "min": 6.4,
        "pad": 0.9,
    },
    {
        "id": "s5",
        **NARRATOR,
        "text": "همهٔ سورس کد تحویل خودت می‌شه؛ بدون قالب آماده. طوری هم نوشته می‌شه که بعداً راحت توسعه‌اش بدی.",
        "min": 9.0,
        "pad": 1.0,
    },
    {
        "id": "s6",
        **CUSTOMER,
        "text": "آهان! خیالم راحت شد... ولی قیمت‌هاتون بالاست!",
        "min": 5.2,
        "pad": 0.9,
    },
    {
        "id": "s7",
        **NARRATOR,
        "text": "نه! قیمت از هشت میلیون تومان شروع می‌شه، و توی دو ماه هم پرداختش رو تقسیط می‌کنیم.",
        "min": 7.4,
        "pad": 1.0,
    },
    {
        "id": "s8",
        **NARRATOR,
        "text": "برای سفارش و مشاوره، همین حالا به ربات پیام بده.",
        "min": 4.8,
        "pad": 1.4,
    },
]


def ffprobe_duration(path: str) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    return float(out)


def synth_eleven(line: dict) -> str:
    path = os.path.join(AUDIO, f"{line['id']}.mp3")
    url = (
        "https://api.elevenlabs.io/v1/text-to-speech/"
        f"{line['voice']}?output_format=mp3_44100_192"
    )
    body: dict = {"text": line["text"], "model_id": ELEVEN_MODEL}
    if ELEVEN_MODEL.startswith("eleven_v3"):
        body["voice_settings"] = {"stability": 0.5}
    else:
        body["voice_settings"] = {
            "stability": 0.5,
            "similarity_boost": 0.8,
            "style": 0.0,
            "use_speaker_boost": True,
        }
    req = urllib.request.Request(
        url,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={
            "xi-api-key": ELEVEN_KEY,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
    )
    with urllib.request.urlopen(req, timeout=240) as resp, open(path, "wb") as fh:
        fh.write(resp.read())
    return path


def _external_sources() -> dict[str, str]:
    import glob

    downloads = os.path.expanduser("~/Downloads")
    wanted = {
        "jack": "*Jack John*.mp3",
        "jessica": "*Jessica*.mp3",
    }
    found: dict[str, str] = {}
    for role, pattern in wanted.items():
        matches = sorted(glob.glob(os.path.join(downloads, pattern)))
        if not matches:
            raise SystemExit(f"فایل صدا برای {role} در Downloads پیدا نشد: {pattern}")
        found[role] = matches[-1]
    print("external:", {k: os.path.basename(v) for k, v in found.items()})
    return found


def split_external() -> list[str]:
    sources = _external_sources()
    paths: list[str] = []
    for line in LINES:
        role, start, end = SPLITS[line["id"]]
        out = os.path.join(AUDIO, line["id"] + ".mp3")
        dur = end - start
        subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-i", sources[role],
                "-af", (
                    f"atrim=start={start:.3f}:end={end:.3f},asetpts=N/SR/TB,"
                    f"afade=t=in:st=0:d=0.015,afade=t=out:st={max(0.0, dur - 0.03):.3f}:d=0.03"
                ),
                "-c:a", "libmp3lame", "-b:a", "192k", out,
            ],
            check=True,
        )
        paths.append(out)
    return paths


def synth_edge(line: dict) -> str:
    import asyncio
    import edge_tts

    path = os.path.join(AUDIO, f"{line['id']}.mp3")
    voice = EDGE_NARRATOR if line.get("voice") == NARRATOR["voice"] else EDGE_CUSTOMER
    communicate = edge_tts.Communicate(
        line["text"],
        voice,
        rate=line.get("rate", "+0%"),
        pitch=line.get("pitch", "+0Hz"),
    )
    asyncio.run(communicate.save(path))
    return path


# ---------------------------------------------------------------------------
# ابزارهای ساخت صدا
# ---------------------------------------------------------------------------
def write_wav(name: str, samples: list[float]) -> str:
    path = os.path.join(BUILD, name)
    with wave.open(path, "wb") as fh:
        fh.setnchannels(1)
        fh.setsampwidth(2)
        fh.setframerate(SR)
        frames = b"".join(struct.pack("<h", max(-32767, min(32767, int(s * 32767)))) for s in samples)
        fh.writeframes(frames)
    return path


def env(i: int, n: int, attack: float = 0.01, release: float = 0.2) -> float:
    attack_n = max(1, int(attack * SR))
    release_n = max(1, int(release * SR))
    if i < attack_n:
        return i / attack_n
    if i > n - release_n:
        return max(0.0, (n - i) / release_n)
    return 1.0


def tone(freq: float, dur: float, gain: float = 0.5, sweep: float = 1.0) -> list[float]:
    n = int(dur * SR)
    out = []
    phase = 0.0
    for i in range(n):
        f = freq * (1 + (sweep - 1) * (i / n))
        phase += 2 * math.pi * f / SR
        out.append(math.sin(phase) * gain * env(i, n, 0.005, 0.35))
    return out


def noise_burst(dur: float, gain: float = 0.4) -> list[float]:
    random.seed(7)
    n = int(dur * SR)
    out = []
    for i in range(n):
        sample = random.uniform(-1, 1) * math.exp(-4 * i / n)
        out.append(sample * gain * env(i, n, 0.002, 0.5))
    return out


def mix_layers(*layers: list[float]) -> list[float]:
    size = max(len(layer) for layer in layers)
    out = [0.0] * size
    for layer in layers:
        for i, value in enumerate(layer):
            out[i] += value
    peak = max(1e-6, max(abs(v) for v in out))
    if peak > 0.98:
        out = [v / peak * 0.98 for v in out]
    return out


def make_sfx() -> dict[str, str]:
    files: dict[str, str] = {}
    whoosh = mix_layers(noise_burst(0.5, 0.5), tone(180, 0.5, 0.25, sweep=3.2))
    files["whoosh"] = write_wav("whoosh.wav", whoosh)
    files["pop"] = write_wav("pop.wav", mix_layers(tone(760, 0.16, 0.6, sweep=0.55), noise_burst(0.06, 0.15)))
    files["click"] = write_wav("click.wav", tone(1600, 0.045, 0.35, sweep=0.8))
    files["question"] = write_wav("question.wav", mix_layers(tone(620, 0.16, 0.45), tone(880, 0.22, 0.4, sweep=1.05)))
    files["answer"] = write_wav("answer.wav", mix_layers(tone(880, 0.18, 0.4), tone(660, 0.34, 0.4, sweep=0.98)))
    files["success"] = write_wav(
        "success.wav",
        mix_layers(tone(784, 0.18, 0.4), tone(988, 0.5, 0.42), tone(1175, 0.5, 0.22)),
    )
    files["coin"] = write_wav("coin.wav", mix_layers(tone(1320, 0.1, 0.35), tone(1760, 0.22, 0.28)))
    files["outro"] = write_wav(
        "outro.wav",
        mix_layers(tone(523, 0.24, 0.35), tone(659, 0.34, 0.35), tone(784, 0.9, 0.35)),
    )
    return files


# ---------------------------------------------------------------------------
# ریتم پس‌زمینه: ۹۲ بام، آرام و گرم (پد، بیس، کیک نرم، شیکر و پلاک)
# ---------------------------------------------------------------------------
def make_beat(total: float) -> str:
    bpm = 92.0
    beat = 60.0 / bpm
    bar = beat * 4
    n = int((total + 1.2) * SR)
    buf = [0.0] * n

    chords = [
        (220.00, [220.00, 261.63, 329.63]),  # Am
        (174.61, [174.61, 261.63, 349.23]),  # F
        (130.81, [196.00, 261.63, 329.63]),  # C
        (196.00, [196.00, 246.94, 293.66]),  # G
    ]
    melody = [440.0, 523.25, 659.25, 587.33, 523.25, 440.0, 392.0, 523.25]
    rng = random.Random(11)

    def add(start_s: float, dur: float, freq: float, amp: float, attack=0.02, release=0.28, detune=0.0):
        start = int(start_s * SR)
        length = int(dur * SR)
        if start >= n:
            return
        length = min(length, n - start)
        attack_n = max(1, int(attack * SR))
        release_n = max(1, int(release * SR))
        phase = 0.0
        phase2 = 0.0
        step = 2 * math.pi * freq / SR
        step2 = 2 * math.pi * (freq * (1 + detune)) / SR
        for i in range(length):
            if i < attack_n:
                a = i / attack_n
            elif i > length - release_n:
                a = max(0.0, (length - i) / release_n)
            else:
                a = 1.0
            phase += step
            phase2 += step2
            buf[start + i] += (math.sin(phase) * 0.7 + math.sin(phase2) * 0.3) * amp * a

    def add_kick(start_s: float, amp: float = 0.5):
        start = int(start_s * SR)
        length = min(int(0.34 * SR), n - start)
        phase = 0.0
        for i in range(length):
            t = i / SR
            freq = 46 + 80 * math.exp(-28 * t)
            phase += 2 * math.pi * freq / SR
            buf[start + i] += math.sin(phase) * amp * math.exp(-9 * t)

    def add_brush(start_s: float, amp: float = 0.1):
        start = int(start_s * SR)
        length = min(int(0.22 * SR), n - start)
        low = 0.0
        for i in range(length):
            t = i / SR
            raw = rng.uniform(-1, 1)
            low += (raw - low) * 0.35
            buf[start + i] += (raw - low) * amp * math.exp(-16 * t)

    def add_shaker(start_s: float, amp: float = 0.05):
        start = int(start_s * SR)
        length = min(int(0.09 * SR), n - start)
        high = 0.0
        prev = 0.0
        for i in range(length):
            t = i / SR
            raw = rng.uniform(-1, 1)
            high = 0.85 * (high + raw - prev)
            prev = raw
            buf[start + i] += high * amp * math.exp(-26 * t)

    bars = int((total + 1.2) / bar) + 1
    for b in range(bars):
        t0 = b * bar
        root, chord = chords[b % len(chords)]
        # پد گرم و آرام
        for freq in chord:
            add(t0, bar * 1.05, freq, 0.045, attack=0.35, release=0.6, detune=0.004)
        # بیس
        add(t0, beat * 1.6, root / 2, 0.16, attack=0.02, release=0.35)
        add(t0 + beat * 2, beat * 1.4, root / 2, 0.12, attack=0.02, release=0.35)
        # درام نرم
        add_kick(t0, 0.42)
        add_kick(t0 + beat * 2, 0.34)
        add_brush(t0 + beat * 1, 0.09)
        add_brush(t0 + beat * 3, 0.09)
        for k in range(8):
            add_shaker(t0 + beat * k / 2, 0.035 if k % 2 else 0.05)
        # پلاک ملایم
        add(t0 + beat * 1.5, 0.5, melody[(b * 2) % len(melody)], 0.075, attack=0.01, release=0.4)
        add(t0 + beat * 3.5, 0.45, melody[(b * 2 + 1) % len(melody)], 0.06, attack=0.01, release=0.4)

    peak = max(1e-6, max(abs(v) for v in buf))
    buf = [v / peak * 0.85 for v in buf]
    # محو شدن ابتدا و انتها
    fade_in = int(1.2 * SR)
    fade_out = int(min(2.4 * SR, n / 3))
    for i in range(fade_in):
        buf[i] *= i / fade_in
    for i in range(fade_out):
        buf[n - 1 - i] *= i / fade_out
    return write_wav("beat.wav", buf)


def main() -> None:
    os.makedirs(AUDIO, exist_ok=True)
    os.makedirs(BUILD, exist_ok=True)

    if EXTERNAL:
        print("engine: external ElevenLabs files")
        paths = split_external()
    else:
        engine = "Azure/edge" if USE_EDGE else f"ElevenLabs ({ELEVEN_MODEL})"
        print("engine:", engine)
        if USE_EDGE:
            paths = [synth_edge(line) for line in LINES]
        else:
            paths = [synth_eleven(line) for line in LINES]
    durations = {line["id"]: ffprobe_duration(path) for line, path in zip(LINES, paths)}

    tl_path = os.path.join(HERE, "timeline.json")
    if EXTERNAL and os.path.exists(tl_path):
        # در حالت صداهای آماده، زمان‌بندی ویدیو دست‌نخورده می‌ماند تا تصویر و صدا هم‌زمان بمانند
        with open(tl_path, encoding="utf-8") as fh:
            timeline = json.load(fh)
        scenes = timeline["scenes"]
        for scene in scenes:
            scene["voiceDur"] = round(durations[scene["id"]], 3)
        total = float(timeline["total"])
        with open(tl_path, "w", encoding="utf-8") as fh:
            json.dump(timeline, fh, ensure_ascii=False, indent=2)
        for scene in scenes:
            room = scene["dur"] - 0.35 - scene["voiceDur"]
            if room < 0.05:
                print(f"هشدار: صدای {scene['id']} در صحنه جا نمی‌شود ({room:.2f}s)")
    else:
        scenes = []
        start = 0.0
        for line in LINES:
            voice_dur = durations[line["id"]]
            dur = max(line["min"], voice_dur + line["pad"])
            scenes.append({"id": line["id"], "start": round(start, 3), "dur": round(dur, 3),
                           "voice": line["id"] + ".mp3", "voiceDur": round(voice_dur, 3)})
            start += dur
        total = round(start, 3)

        timeline = {
            "total": total,
            "fps": 30,
            "scenes": scenes,
            "offset": {"book": 1},
        }
        with open(tl_path, "w", encoding="utf-8") as fh:
            json.dump(timeline, fh, ensure_ascii=False, indent=2)

    sfx = make_sfx()
    beat = make_beat(total)
    by_id = {scene["id"]: scene for scene in scenes}
    cues: list[tuple[str, float, float]] = []

    def cue(name: str, at: float, volume: float) -> None:
        cues.append((name, max(0.0, at), volume))

    for scene in scenes:
        if scene["id"] != "s1":
            cue("whoosh", scene["start"] - 0.16, 0.45)
    cue("question", by_id["s2"]["start"] + 0.55, 0.5)
    cue("answer", by_id["s3"]["start"] + 0.5, 0.45)
    cue("question", by_id["s4"]["start"] + 0.55, 0.5)
    for i in range(4):
        cue("click", by_id["s5"]["start"] + 0.55 + i * 0.85, 0.45)
    cue("question", by_id["s6"]["start"] + 0.5, 0.5)
    cue("coin", by_id["s7"]["start"] + 0.5, 0.5)
    cue("success", by_id["s7"]["start"] + 1.5, 0.4)
    cue("outro", by_id["s8"]["start"] + 0.5, 0.5)

    inputs: list[str] = []
    filters: list[str] = []
    labels: list[str] = []

    inputs += ["-i", beat]
    filters.append(
        f"[0:a]volume=0.18,highpass=f=50,lowpass=f=12000,"
        f"afade=t=in:st=0:d=1.2,afade=t=out:st={max(0.0, total - 2.2):.2f}:d=2.2[bg]"
    )

    # گفتار: EQ برای حضور و وضوح + کمپرسور و کمی تقویت، تا روی موسیقی شنیده شود
    # صدای ElevenLabs از قبل تمیز و بلند است، پس پردازش سبک‌تر می‌شود تا طبیعی بماند.
    if USE_EDGE and not EXTERNAL:
        voice_chain = (
            "highpass=f=95,equalizer=f=280:t=q:w=1:g=-2.5,equalizer=f=3200:t=q:w=1.1:g=3.5,"
            "acompressor=threshold=-20dB:ratio=3.2:attack=8:release=200:makeup=1.6,volume=1.5"
        )
    else:
        voice_chain = (
            "highpass=f=80,equalizer=f=300:t=q:w=1:g=-1.2,equalizer=f=3000:t=q:w=1:g=1.6,"
            "acompressor=threshold=-18dB:ratio=2:attack=10:release=180:makeup=1.15,volume=1.15"
        )
    # render.py هنگام چسباندن صدا به تصویر ۲۵۰ میلی‌ثانیه تأخیر می‌دهد (adelay=250)
    # تا افکت‌ها با لحظهٔ واقعی برش صحنه‌ها جور شوند؛ پس گفتار داخل میکس با
    # ۰٫۱۰ ثانیه تأخیر گذاشته می‌شود تا در خروجی نهایی حدود ۰٫۳۵ ثانیه بعد از شروع صحنه بنشیند.
    VOICE_LEAD = 0.10
    voice_labels: list[str] = []
    index = 1
    for scene, path in zip(scenes, paths):
        inputs += ["-i", path]
        delay = int((scene["start"] + VOICE_LEAD) * 1000)
        filters.append(
            f"[{index}:a]adelay={delay}|{delay},{voice_chain}[v{index}]"
        )
        voice_labels.append(f"[v{index}]")
        index += 1

    # موسیقی هنگام صحبت خودکار کم می‌شود (ducking) تا کلمات گم نشوند
    # [vox] هم کلید ducking است و هم باید در میکس نهایی بماند؛ بدون asplit،
    # ffmpeg برای یکی از دو مصرف‌کننده سکوت می‌دهد و صدای گوینده از خروجی حذف می‌شود.
    filters.append("".join(voice_labels) + f"amix=inputs={len(voice_labels)}:normalize=0:duration=longest,asplit=2[vox][voxkey]")
    filters.append("[bg][voxkey]sidechaincompress=threshold=0.02:ratio=12:attack=10:release=420[bgd]")

    sfx_labels: list[str] = []
    for name, at, volume in cues:
        inputs += ["-i", sfx[name]]
        delay = int(at * 1000)
        filters.append(f"[{index}:a]adelay={delay}|{delay},volume={volume * 0.45:.2f}[s{index}]")
        sfx_labels.append(f"[s{index}]")
        index += 1

    labels = ["[bgd]", "[vox]"] + sfx_labels
    filters.append(
        "".join(labels)
        + f"amix=inputs={len(labels)}:normalize=0:dropout_transition=0:duration=longest,"
        + "alimiter=limit=0.95:level=false,apad,"
        + "aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[out]"
    )

    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *inputs,
           "-filter_complex", ";".join(filters), "-map", "[out]", "-t", str(total),
           "-c:a", "aac", "-b:a", "192k", os.path.join(BUILD, "mix.m4a")]
    subprocess.run(cmd, check=True)
    print("total", total, "scenes", [(s["id"], s["start"], s["dur"]) for s in scenes])


if __name__ == "__main__":
    main()
