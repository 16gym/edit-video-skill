"""Check the plan before drawing, and the finished video after.

Usage: python check.py WORK              (plan only)
       python check.py WORK FINAL.mp4    (plan, then the finished file)
Plan: every graphic starts on its word or up to 0.6 s after, never before; it stays up long enough to read; only one is new at a time.
Video: same length and same sound as cut.mp4. Saves WORK/check.png: every graphic arriving, complete and leaving, at phone width.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

work = Path(sys.argv[1])
plan = json.loads((work / "plan.json").read_text(encoding="utf-8"))
words = json.loads((work / "cut.words.json").read_text(encoding="utf-8"))["words"]
seconds = lambda v: float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0", str(v)],
                                         capture_output=True, text=True, check=True).stdout.strip().strip(","))
total, bad = seconds(work / "cut.mp4"), 0
clean = lambda s: re.sub(r"[^\w]", "", s).lower()


def report(ok, text):
    global bad
    bad += not ok
    print(("ok    " if ok else "FAIL  ") + text)


spans = []
for g in plan["graphics"]:
    parts = g.get("items", [g])
    first, end = min(p["at"] for p in parts), g.get("out", total)
    spans.append((first, end, g["type"]))
    for p in parts:
        name, trigger = f"{g['type']} at {p['at']:.2f}", p.get("trigger", g.get("trigger"))
        near = [w for w in words if clean(w["word"]) == clean(trigger or "") and -1.5 < p["at"] - w["start"] < 1.5]
        if not near:
            report(False, f"{name}: the word {trigger!r} is not said near here")
            continue
        lag = min((p["at"] - w["start"] for w in near), key=abs)
        report(-0.1 <= lag <= 0.6 or (g["type"] == "bars" and lag <= 1.2), f"{name}: {lag:+.2f} s from {trigger!r}")
    need = {"words": 1.1 + 0.55 * len(g.get("lines", [])), "bars": g.get("land", first + 1.4) - first + 0.7, "diagram": 1.8,
            "terminal": 1.2 + 0.13 * len(g.get("ticks", []))}.get(g["type"], 0.9)
    report(end - first >= need - 0.01, f"{g['type']}: up for {end - first:.2f} s, needs {need:.2f}")
for a, b in zip(sorted(spans), sorted(spans)[1:]):
    together = {a[2], b[2]} == {"big", "terminal"}
    report(b[0] >= a[1] - 0.4 or together, f"{a[2]} is gone before {b[2]} arrives")

if len(sys.argv) > 2:
    video = sys.argv[2]
    length = seconds(video)
    report(abs(length - total) < 0.05, f"length {length:.2f} s, the cut is {total:.2f} s")
    sound = [np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(v), "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                                          capture_output=True, check=True).stdout, np.int16).astype(float) for v in (work / "cut.mp4", video)]
    n = min(map(len, sound))
    report(np.abs(sound[0][:n] - sound[1][:n]).mean() < 5, "the sound is the cut's own sound")
    shots = []
    for g in plan["graphics"]:
        ats = [p["at"] for p in g.get("items", [g])]
        end = g.get("out", total)
        done = g.get("land", max(ats) + {"words": 2.0, "diagram": 1.5, "terminal": 2.0}.get(g["type"], 0.8))
        shots += [(ats[0] + 0.25, "arrives"), ((ats[0] + min(done, end)) / 2, "halfway"), (min(done, end - 0.05), "complete"), (min(end + 0.15, total - 0.05), "leaves")]
        shots[-4:] = [(t, f"{g['type']} {s}") for t, s in shots[-4:]]
    PW, PH = 480, 270
    sheet = Image.new("RGB", (4 * (PW + 8), -(-len(shots) // 4) * (PH + 24)), (20, 20, 20))
    for i, (t, label) in enumerate(shots):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", "-vf", f"scale={PW}:{PH}:flags=lanczos", "-pix_fmt", "rgb24",
                              "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
        at = i % 4 * (PW + 8), i // 4 * (PH + 24)
        sheet.paste(Image.frombytes("RGB", (PW, PH), raw), (at[0], at[1] + 20))
        ImageDraw.Draw(sheet).text((at[0] + 4, at[1] + 4), f"{t:.2f}s {label}", fill="white")
    sheet.save(work / "check.png")
    print(f"Now look at {work / 'check.png'}.")
print(f"{bad} failed.")
sys.exit(bool(bad))
