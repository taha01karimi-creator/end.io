import os
import subprocess
import sys

W, H = 716, 1274
FPS = 30
SRC = os.path.join("build", "source.mp4")
OUT = os.path.join("build", "ad.mp4")

FFMPEG = os.environ.get("FFMPEG", "ffmpeg")

SEGS = [
    ("c1", 30),
    ("c2", 31),
    ("c3", 31),
    ("c4", 31),
    ("c5", 30),
    ("logo", 34),
]


def main():
    cmd = [FFMPEG, "-y", "-i", SRC]
    for name, _ in SEGS:
        cmd += ["-loop", "1", "-framerate", str(FPS), "-i", os.path.join("build", "cards", f"{name}.png")]

    filters = [
        "[0:v]trim=start_frame=0:end_frame=54,setpts=PTS-STARTPTS,"
        "setsar=1,format=yuv420p[v0]"
    ]
    labels = ["[v0]"]

    for i, (name, frames) in enumerate(SEGS, start=1):
        if name == "logo":
            z = "if(lte(on,10),0.93+0.007*on,1)"
        else:
            z = "if(lte(on,9),1.045-0.01*on,1)"
        zp = (
            f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
            f":d=1:s={W}x{H}:fps={FPS}"
        )
        filters.append(
            f"[{i}:v]fps={FPS},{zp},trim=end_frame={frames},setpts=PTS-STARTPTS,"
            f"setsar=1,format=yuv420p[v{i}]"
        )
        labels.append(f"[v{i}]")

    filters.append("".join(labels) + f"concat=n={len(labels)}:v=1:a=0[outv]")

    cmd += [
        "-filter_complex",
        ";".join(filters),
        "-map", "[outv]",
        "-map", "0:a",
        "-c:v", "libx264",
        "-preset", "slow",
        "-crf", "17",
        "-pix_fmt", "yuv420p",
        "-profile:v", "high",
        "-r", str(FPS),
        "-c:a", "copy",
        "-shortest",
        "-movflags", "+faststart",
        OUT,
    ]
    print(" ".join(cmd))
    sys.exit(subprocess.call(cmd))


if __name__ == "__main__":
    main()
