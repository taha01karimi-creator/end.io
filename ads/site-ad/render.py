"""ضبط، هم‌زمان‌سازی با صدا و خروجی نهایی MP4 (و کپی در پوشهٔ Downloads)."""

import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
RAW = os.path.join(BUILD, "raw.webm")
MIX = os.path.join(BUILD, "mix.m4a")
OUT = os.path.join(BUILD, "ad.mp4")
DOWNLOADS = os.path.expanduser("~/Downloads")
FINAL_NAME = "codeline-site-ad-1080x1920.mp4"


def ff(args: list[str]) -> None:
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def find_flash_start() -> float:
    log = os.path.join(BUILD, "avg.txt")
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", RAW,
         "-vf", "signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=avg.txt",
         "-an", "-f", "null", "-"],
        cwd=BUILD, check=True,
    )
    t = 0.0
    for line in open(log, encoding="utf-8"):
        m = re.search(r"pts_time:([\d.]+)", line)
        if m:
            t = float(m.group(1))
            continue
        m = re.search(r"YAVG=([\d.]+)", line)
        if m and float(m.group(1)) > 60:
            return max(0.0, t - 0.04)
    return 0.0


def main() -> int:
    if "--skip-record" not in sys.argv or not os.path.exists(RAW):
        subprocess.run([sys.executable, os.path.join(HERE, "record.py")], check=True)

    with open(os.path.join(HERE, "timeline.json"), encoding="utf-8") as fh:
        total = float(json.load(fh)["total"])

    start = find_flash_start()
    print(f"trim start: {start:.2f}s, total: {total:.2f}s")

    ff([
        "-ss", f"{start:.3f}", "-i", RAW, "-i", MIX,
        "-map", "0:v:0", "-map", "1:a:0",
        "-vf", "fps=30,scale=1080:1920:flags=lanczos,format=yuv420p",
        "-t", f"{total:.3f}",
        "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-profile:v", "high",
        "-af", "volume=1.5dB,alimiter=limit=0.96,adelay=250:all=1",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest", OUT,
    ])
    print("out:", OUT, os.path.getsize(OUT))

    target = os.path.join(DOWNLOADS, FINAL_NAME)
    shutil.copyfile(OUT, target)
    print("downloads:", target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
