"""Draw the scenes and put them back into the cut.

Usage: python film.py WORK FINAL.mp4
Each scene is rendered by HyperFrames into WORK/scenes; between scenes the cut plays as it is. A scene that has not
changed since the last time is not drawn again, so fixing one graphic costs one scene.
"""
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

from scenes import load, probe

work, final = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
plan, fps, total, scenes = load(work)
stage, made = work / "graphics", work / "scenes"
made.mkdir(exist_ok=True)
shutil.copy(work / "plan.json", stage / "plan.json")
npx = shutil.which("npx") or sys.exit("npx not found; install Node 22.19 or newer.")

shared = hashlib.sha1(json.dumps([plan.get(k) for k in ("dim", "accent", "wall")]).encode())
for f in sorted([*stage.glob("*.js"), *stage.glob("*.html"), *stage.glob("compositions/**/*.*")]):
    shared.update(f.read_bytes())
cut = (work / "cut.mp4").stat()
shared.update(f"{cut.st_size}-{cut.st_mtime_ns}".encode())
files = []
for n, (a, b, graphics) in enumerate(scenes, 1):
    key = shared.copy()
    key.update(json.dumps([a, b, graphics]).encode())
    f = made / f"{a:06d}-{key.hexdigest()[:10]}.mp4"
    files.append(f)
    if f.is_file():
        continue
    clock = time.time()
    done = subprocess.run([npx, "hyperframes", "render", "--start", f"{float(a / fps):.6f}", "--end", f"{float(b / fps):.6f}", "--fps", str(fps), "--quality", "looks",
                           "--quiet", "-o", str(f)], cwd=stage, capture_output=True, text=True, encoding="utf-8", errors="replace")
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
                "-r", str(fps), "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                "-c:a", "copy", "-movflags", "+faststart", str(final)], check=True)
if probe(final)[1] != total:
    sys.exit(f"{final} has {probe(final)[1]} frames, the cut has {total}.")
for f in made.glob("*.mp4"):
    if f not in files:
        f.unlink()
print(f"{final}: {float(total / fps):.1f} s, {len(scenes)} scenes")
