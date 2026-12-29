"""Draw the scenes and put them back into the cut.

Usage: python film.py WORK FINAL.mp4 [--only 134.4 276.5]
Each scene is rendered by HyperFrames into WORK/scenes; between scenes the cut plays as it is. A scene whose part of
plan.json has not changed is not drawn again. A change to the page (kit.js, index.html, compositions) could touch any
scene, so then all are drawn, unless --only names a second in each scene it was meant for.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from scenes import load, probe

parser = argparse.ArgumentParser()
parser.add_argument("work", type=Path)
parser.add_argument("final", type=Path)
parser.add_argument("--only", type=float, nargs="+", help="the page changed, but only for the scenes at these seconds")
args = parser.parse_args()
work, final = args.work.resolve(), args.final.resolve()
plan, fps, total, scenes = load(work)
stage, made = work / "graphics", work / "scenes"
made.mkdir(exist_ok=True)
shutil.copy(work / "plan.json", stage / "plan.json")
npx = shutil.which("npx") or sys.exit("npx not found; install Node 22.19 or newer.")

for t in args.only or []:
    if not any(a <= t * fps < b for a, b, _ in scenes):
        sys.exit(f"--only {t}: no scene there.")


def light(a, b):
    """The stage with only this scene's pictures: HyperFrames goes through the whole folder before it draws."""
    small = made / "stage"
    shutil.rmtree(small, ignore_errors=True)
    for f in stage.rglob("*"):
        part = f.relative_to(stage)
        if f.is_dir() or part.parts[0].startswith(".") or (part.parts[0] == "assets" and part.parts[1] in ("frames", "person", "hand") and not a <= int(f.stem) < b):
            continue
        (small / part).parent.mkdir(parents=True, exist_ok=True)
        try:
            (os.link if part.parts[0] == "assets" else shutil.copy)(f, small / part)
        except OSError:  # this disk has no hard links
            shutil.copy(f, small / part)
    return small


page = hashlib.sha1()
for f in sorted([*stage.glob("*.js"), *stage.glob("*.html"), *stage.glob("compositions/**/*.*")]):
    page.update(f.read_bytes())
page = page.hexdigest()[:8]
cut = (work / "cut.mp4").stat()
shared = [plan.get(k) for k in ("dim", "accent", "wall")] + [cut.st_size, cut.st_mtime_ns]
files = []
for n, (a, b, graphics) in enumerate(scenes, 1):
    own = hashlib.sha1(json.dumps([shared, a, b, graphics]).encode()).hexdigest()[:8]
    f = made / f"{a:06d}-{own}-{page}.mp4"
    files.append(f)
    if args.only and not f.is_file() and not any(a <= t * fps < b for t in args.only):
        for old in sorted(made.glob(f"{a:06d}-{own}-????????.mp4"), key=lambda o: o.stat().st_mtime)[-1:]:
            old.rename(f)
    if f.is_file():
        continue
    clock = time.time()
    done = subprocess.run([npx, "hyperframes", "render", "--start", f"{float(a / fps):.6f}", "--end", f"{float(b / fps):.6f}", "--fps", str(fps), "--quality", "looks",
                           "--quiet", "-o", str(f)], cwd=light(a, b), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode or not f.is_file():
        sys.exit(f"Scene {n} ({float(a / fps):.1f} s) was not drawn:\n{done.stdout[-1500:]}\n{done.stderr[-1500:]}")
    if probe(f)[1] != b - a:
        f.rename(f.with_suffix(".wrong.mp4"))
        sys.exit(f"Scene {n} has {probe(f.with_suffix('.wrong.mp4'))[1]} frames, expected {b - a}.")
    print(f"scene {n} of {len(scenes)}: {float(a / fps):.1f}-{float(b / fps):.1f} s, drawn in {time.time() - clock:.0f} s", flush=True)

# One pass: cut, scene, cut, scene ... and the sound straight from the cut.
graph, order, at = "", "", 0
for i, (a, b, _) in enumerate(scenes, 1):
    if a > at:
        graph += f"[0:v]trim=start_frame={at}:end_frame={a},setpts=PTS-STARTPTS[c{i}];"
        order += f"[c{i}]"
    graph += f"[{i}:v]setpts=PTS-STARTPTS,settb=AVTB[s{i}];"
    order += f"[s{i}]"
    at = b
if at < total:
    graph += f"[0:v]trim=start_frame={at},setpts=PTS-STARTPTS[c0];"
    order += "[c0]"
graph += f"{order}concat=n={order.count('[')}:v=1:a=0[v]"
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(work / "cut.mp4"), *[x for f in files for x in ("-i", str(f))], "-filter_complex", graph, "-map", "[v]", "-map", "0:a",
                "-r", str(fps), "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                "-c:a", "copy", "-movflags", "+faststart", str(final)], check=True)
if probe(final)[1] != total:
    sys.exit(f"{final} has {probe(final)[1]} frames, the cut has {total}.")
shutil.rmtree(made / "stage", ignore_errors=True)
for f in made.glob("*.mp4"):
    if f not in files:
        f.unlink()
print(f"{final}: {float(total / fps):.1f} s, {len(scenes)} scenes")
