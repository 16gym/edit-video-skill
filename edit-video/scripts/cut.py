"""Keep only the chosen parts of a video and join them.

Usage: python cut.py VIDEO KEEP.json OUT.mp4
KEEP.json is [[start, end, "note"], ...] in seconds, in order. Each edge moves to the
quietest spot within 0.05 s, then to a whole frame, so cuts don't click or drift.
Parts melt into each other over FADE seconds, in picture and sound, instead of a hard jump.
"""
import json
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
from faster_whisper.audio import decode_audio

RATE = 16000
FADE = 0.3  # seconds; each join uses this much of the silence on both sides
video, keep_file, out = map(Path, sys.argv[1:4])
if out.resolve() == video.resolve():
    sys.exit("OUT must not be the original video.")
fps = Fraction(subprocess.run(
    ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
     "-of", "default=nw=1:nk=1", str(video)], capture_output=True, text=True, check=True).stdout.strip())
audio = decode_audio(str(video), sampling_rate=RATE)
total = len(audio) / RATE


def snap(t):
    def level(c):
        i = int(c * RATE)
        return float((audio[max(0, i - 160) : i + 160] ** 2).mean())
    spots = [t + d / 100 for d in range(-5, 6) if 0.01 <= t + d / 100 <= total - 0.02]
    best = min(spots, key=level) if spots else t
    return float(round(best * fps) / fps)


keep = [(snap(k[0]), snap(k[1])) for k in json.loads(keep_file.read_text(encoding="utf-8"))]
if not keep or any(s >= e for s, e in keep) or any(a[1] > b[0] for a, b in zip(keep, keep[1:])):
    sys.exit(f"Keep list must be in order, without overlaps: {keep}")

if any(e - s < 3 * FADE for s, e in keep):
    sys.exit(f"Every part must last at least {3 * FADE:.1f} s.")
graph = ""
for i, (s, e) in enumerate(keep):
    graph += f"[0:v]trim={s:.6f}:{e:.6f},setpts=PTS-STARTPTS,fps={fps},settb=AVTB[v{i}];"
    graph += (f"[0:a]atrim={s:.6f}:{e:.6f},asetpts=PTS-STARTPTS,"
              f"afade=t=in:d=0.01,afade=t=out:st={e - s - 0.01:.6f}:d=0.01[a{i}];")
v, a, at = "v0", "a0", keep[0][1] - keep[0][0]
starts = [0.0]
for i, (s, e) in enumerate(keep[1:], 1):
    graph += f"[{v}][v{i}]xfade=transition=fade:duration={FADE}:offset={at - FADE:.6f}[x{i}];"
    graph += f"[{a}][a{i}]acrossfade=d={FADE}[y{i}];"
    starts.append(at - FADE)
    v, a, at = f"x{i}", f"y{i}", at + e - s - FADE
graph = graph.rstrip(";")
subprocess.run(
    ["ffmpeg", "-y", "-v", "error", "-i", str(video), "-filter_complex", graph, "-map", f"[{v}]", "-map", f"[{a}]",
     "-c:v", "libx264", "-crf", "18", "-g", str(round(fps)), "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
     "-movflags", "+faststart", str(out)], check=True)

for (s, e), t in zip(keep, starts):
    print(f"{s:7.2f}-{e:7.2f} -> {t:.2f}")
print(f"{total:.2f} s -> {at:.2f} s: {out}")
