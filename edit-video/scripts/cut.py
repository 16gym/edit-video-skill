"""Keep only the chosen parts of a video and join them.

Usage: python cut.py VIDEO KEEP.json OUT.mp4
KEEP.json is [[start, end, "note"], ...] in seconds, in order. Each edge moves to the
quietest spot within 0.05 s, then to a whole frame, so cuts don't click or drift.
Parts melt into each other over FADE seconds, in picture and sound, instead of a hard jump.
A 50 or 60 fps video comes out at half its rate: half the frames to draw later. The sound is
brought to LOUD, the level YouTube plays at, without clipping.
"""
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from pathlib import Path

import numpy as np
from faster_whisper.audio import decode_audio

RATE = 16000
FADE = 0.3  # seconds; each join uses this much of the silence on both sides
LOUD = -14  # LUFS
GROUP = 8   # parts joined by one ffmpeg; a hundred in one is many times slower


def ffmpeg(*args):
    return subprocess.run(["ffmpeg", "-y", "-hide_banner", "-nostats", *map(str, args)], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stderr


video, keep_file, out = map(Path, sys.argv[1:4])
if out.resolve() == video.resolve():
    sys.exit("OUT must not be the original video.")
fps = Fraction(subprocess.run(
    ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
     "-of", "default=nw=1:nk=1", str(video)], capture_output=True, text=True, check=True).stdout.strip())
if fps > 31:
    fps /= 2
audio = decode_audio(str(video), sampling_rate=RATE)
total = len(audio) / RATE


def snap(t):
    def level(c):
        i = int(c * RATE)
        return float((audio[max(0, i - 160) : i + 160] ** 2).mean())
    spots = [t + d / 100 for d in range(-5, 6) if 0.01 <= t + d / 100 <= total - 0.02]
    best = min(spots, key=level) if spots else t
    return round(best * fps)  # a frame number


fade = round(FADE * fps)
keep = [(snap(k[0]), snap(k[1])) for k in json.loads(keep_file.read_text(encoding="utf-8"))]
sec = lambda f: float(f / fps)
if not keep or any(s >= e for s, e in keep):
    sys.exit("Every part needs a start before its end.")
for (a, b), (c, d) in zip(keep, keep[1:]):
    if b > c:
        sys.exit(f"Parts must be in order, without overlaps: {sec(a):.2f}-{sec(b):.2f} and {sec(c):.2f}-{sec(d):.2f}")
for s, e in keep:
    if e - s < 3 * fade:
        sys.exit(f"{sec(s):.2f}-{sec(e):.2f} is too short: every part must last at least {3 * FADE:.1f} s.")

starts, at = [], 0
for s, e in keep:
    starts.append(at)
    at += e - s - fade
length = at + fade

# Each file is one group of parts, cut in the middle of a part on both sides, so no melt is ever split.
work = out.with_suffix(".parts")
work.mkdir(exist_ok=True)
groups = [list(range(i, min(i + GROUP, len(keep)))) for i in range(0, len(keep), GROUP)]


def middle(i):
    return (keep[i][0] + keep[i][1]) // 2


def join(n):
    """Group n runs from the middle of its first part to the middle of the next group's first part."""
    ids = groups[n] + groups[n + 1][:1] if n + 1 < len(groups) else groups[n]
    parts = [list(keep[i]) for i in ids]
    if n:
        parts[0][0] = middle(ids[0])
    if n + 1 < len(groups):
        parts[-1][1] = middle(ids[-1])
    zero = max(0, parts[0][0] - 2 * round(fps))  # ffmpeg starts reading two seconds early
    pieces, joined, last = [], [], len(parts) - 1

    def piece(a, b):
        pieces.append(f"trim=start_frame={a - zero}:end_frame={b - zero},setpts=PTS-STARTPTS,settb=AVTB")
        return f"[p{len(pieces) - 1}]"

    # Only the melts go through xfade: it holds on to every frame until its second input starts.
    melts = ""
    for k, (s, e) in enumerate(parts):
        joined.append(piece(s + (fade if k else 0), e - (fade if k < last else 0)))
        if k < last:
            melts += f"{piece(e - fade, e)}{piece(parts[k + 1][0], parts[k + 1][0] + fade)}xfade=transition=fade:duration={sec(fade):.6f}:offset=0,settb=AVTB[m{k}];"
            joined.append(f"[m{k}]")
    graph = f"[0:v]fps={fps}:start_time=0,split={len(pieces)}" + "".join(f"[i{n}]" for n in range(len(pieces))) + ";"
    graph += "".join(f"[i{n}]{p}[p{n}];" for n, p in enumerate(pieces)) + melts + "".join(joined) + f"concat=n={len(joined)}[v]"
    size = sum(e - s for s, e in parts) - fade * last
    ffmpeg("-ss", f"{sec(zero):.6f}", "-t", f"{sec(parts[-1][1] - zero) + 1:.3f}", "-i", video, "-filter_complex", graph, "-map", "[v]", "-frames:v", size, "-r", fps,
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-g", round(fps), "-pix_fmt", "yuv420p", work / f"{n:03d}.mp4")
    return size


with ThreadPoolExecutor(3) as pool:
    made = sum(pool.map(join, range(len(groups))))
if made != length:
    sys.exit(f"Joined {made} frames, expected {length}.")

# The sound in one piece, so it never drifts from the picture.
graph = ""
for i, (s, e) in enumerate(keep):
    graph += (f"[0:a]atrim={sec(s):.6f}:{sec(e):.6f},asetpts=PTS-STARTPTS,"
              f"afade=t=in:d=0.01,afade=t=out:st={sec(e - s) - 0.01:.6f}:d=0.01[a{i}];")
a = "a0"
for i in range(1, len(keep)):
    graph += f"[{a}][a{i}]acrossfade=d={sec(fade):.6f}[y{i}];"
    a = f"y{i}"
wav = work / "sound.wav"
ffmpeg("-i", video, "-filter_complex", graph.rstrip(";"), "-map", f"[{a}]", "-ar", "48000", "-c:a", "pcm_f32le", wav)
heard = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", ffmpeg("-i", wav, "-af", "ebur128", "-f", "null", "-"))[-1])
gain = min(LOUD - heard, 20)
(work / "list.txt").write_text("".join(f"file '{n:03d}.mp4'\n" for n in range(len(groups))), encoding="utf-8")
ffmpeg("-f", "concat", "-i", work / "list.txt", "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", f"volume={gain:.2f}dB,alimiter=limit=0.7:level=false:latency=true",
       "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out)
for f in work.iterdir():
    f.unlink()
work.rmdir()

out.with_suffix(".joins.json").write_text(json.dumps([round(sec(t + fade / 2), 2) for t in starts[1:]]))  # the middle of each melt
for (s, e), t in zip(keep, starts):
    print(f"{sec(s):7.2f}-{sec(e):7.2f} -> {sec(t):.2f}")
print(f"{total:.2f} s -> {sec(length):.2f} s, {float(fps):g} fps, sound {heard:.1f} -> {LOUD} LUFS: {out}")
