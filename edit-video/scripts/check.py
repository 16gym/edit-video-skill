"""Check the cut before planning, the plan before drawing, and the finished video after.

Usage: python check.py WORK              (the cut; and the plan, once WORK/plan.json is there)
       python check.py WORK FINAL.mp4    (the plan, then the finished file)
Cut: no phrase said twice within a few seconds, no long silence. Saves WORK/joins.png: the middle of each melt, the biggest jumps first.
Plan: every graphic starts on its word or up to 0.6 s after, never before; it stays up long enough to read; only one is new at a time.
Video: same length and same sound as cut.mp4, and the same picture where a scene begins and ends.
Saves WORK/check-1.png, check-2.png ...: every graphic arriving, halfway, complete and leaving, at phone width. FAIL must be fixed; look at every "note".
"""
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from scenes import load, probe, span

work = Path(sys.argv[1])
words = json.loads((work / "cut.words.json").read_text(encoding="utf-8"))["words"]
bad = 0
clean = lambda s: re.sub(r"[^\w]", "", s).lower()
clock = lambda t: f"{int(t // 60)}:{int(t % 60):02d}"


def report(ok, text):
    global bad
    bad += not ok
    print(("ok    " if ok else "FAIL  ") + text)


def repeats(said, size=3, within=12):
    """Runs of `size` words or more said again within a few seconds: a retake that is still in."""
    found, i = [], 0
    while i < len(said) - size:
        best = 0
        for j in range(i + size, len(said)):
            if said[j]["start"] - said[i]["end"] > within:
                break
            n = 0
            while j + n < len(said) and i + n < j and clean(said[i + n]["word"]) == clean(said[j + n]["word"]):
                n += 1
            if n > best:
                best, where = n, j
        if best >= size:
            found.append((said[i]["start"], said[where]["start"], " ".join(w["word"] for w in said[i : i + best])))
            i += best
        else:
            i += 1
    return found


for a, b, text in repeats(words):
    print(f"note  said twice, at {a:.2f} and {b:.2f}: {text!r}. A retake left in, or meant?")
for a, b in zip(words, words[1:]):
    if b["start"] - a["end"] > 1.0:
        print(f"note  {b['start'] - a['end']:.1f} s of silence at {a['end']:.2f}, after {a['word']!r}")
    if clean(a["word"]) == clean(b["word"]):
        print(f"note  {a['word']!r} twice in a row at {a['start']:.2f}")


def picture(video, t, w, h):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t):.3f}", "-i", str(video), "-frames:v", "1", "-vf", f"scale={w}:{h}:flags=lanczos", "-pix_fmt", "rgb24",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return Image.frombytes("RGB", (w, h), raw)


def sheet(video, shots, name):
    with ThreadPoolExecutor(6) as pool:
        pictures = list(pool.map(lambda s: picture(video, s[0], PW, PH), shots))
    page = Image.new("RGB", (4 * (PW + 8), -(-len(shots) // 4) * (PH + 24)), (20, 20, 20))
    for i, (p, (t, label)) in enumerate(zip(pictures, shots)):
        at = i % 4 * (PW + 8), i // 4 * (PH + 24)
        page.paste(p, (at[0], at[1] + 20))
        ImageDraw.Draw(page).text((at[0] + 4, at[1] + 4), f"{t:.2f}s {label}", fill="white")
    page.save(name)
    print(f"Now look at {name}")


PW, PH, PAGE = 480, 270, 24
if not (work / "plan.json").is_file():
    joins = json.loads((work / "cut.joins.json").read_text())
    small = lambda t: np.asarray(picture(work / "cut.mp4", t, 160, 90), float)
    with ThreadPoolExecutor(6) as pool:
        jump = list(pool.map(lambda j: np.abs(small(j - 0.25) - small(j + 0.25)).mean(), joins))
    order = sorted(range(len(joins)), key=lambda i: -jump[i])[:PAGE]
    if order:
        sheet(work / "cut.mp4", [(joins[i], f"jump {jump[i]:.0f}") for i in order], work / "joins.png")
    print("That was the cut. No plan yet.")
    sys.exit()

plan, fps, frames, scenes = load(work)
total = float(frames / fps)
L, R = plan.get("wall", [985, 1880])
spans = []
for g in plan["graphics"]:
    parts, (first, end) = g.get("items", [g]) + g.get("cues", []), span(g, total)
    spans.append((first, end, g["type"]))
    for p in parts:
        name, trigger = f"{g['type']} at {p['at']:.2f}", p.get("trigger", g.get("trigger"))
        near = [w for w in words if clean(w["word"]) == clean(trigger or "") and -1.5 < p["at"] - w["start"] < 1.5]
        if not near:
            report(False, f"{name}: the word {trigger!r} is not said near here")
            continue
        lag = min((p["at"] - w["start"] for w in near), key=abs)
        report(-0.1 <= lag <= 0.6 or (g["type"] == "bars" and lag <= 1.2), f"{name}: {lag:+.2f} s from {trigger!r}")
        if not L - 45 <= p.get("x", L) < R:
            report(False, f"{name}: x {p['x']} is off the open wall, {L} to {R}")
    need = {"words": 1.1 + 0.55 * len(g.get("lines", [])), "bars": g.get("land", first + 1.4) - first + 0.7, "diagram": 1.8,
            "terminal": 1.2 + 0.13 * len(g.get("ticks", []))}.get(g["type"], 0.9)
    last = max(p["at"] for p in parts)
    report(end - first >= need - 0.01 and end - last >= 0.9, f"{g['type']} at {first:.2f}: up for {end - first:.2f} s, needs {need:.2f}; {end - last:.2f} s after its last part")
spans.sort()
for a, b in zip(spans, spans[1:]):
    together = {a[2], b[2]} == {"big", "terminal"}
    report(b[0] >= a[1] - 0.4 or together, f"{a[2]} is gone before {b[2]} arrives at {b[0]:.2f}")
for a, b in zip([(0, 0, "")] + spans, spans + [(total, total, "")]):
    if b[0] - a[1] > 25:
        print(f"note  nothing on the wall for {b[0] - a[1]:.0f} s, {clock(a[1])} to {clock(b[0])}")
for a, b, c in zip(spans, spans[1:], spans[2:]):
    if a[2] == b[2] == c[2]:
        print(f"note  three {a[2]} in a row from {clock(a[0])}")
print(f"{len(spans)} graphics in {len(scenes)} scenes; something is on the wall {sum(min(b, total) - a for a, b, _ in spans) / total:.0%} of {clock(total)}")
if plan.get("sections"):
    chapters = "\n".join(f"{clock(s['at'])} {s['title']}" for s in plan["sections"])
    (work / "chapters.txt").write_text(chapters + "\n", encoding="utf-8")
    report(plan["sections"][0]["at"] == 0 and all(b["at"] - a["at"] >= 10 for a, b in zip(plan["sections"], plan["sections"][1:])),
           "sections: the first at 0:00, each at least 10 s (YouTube shows no chapters otherwise)")


if len(sys.argv) > 2:
    video = sys.argv[2]
    report(probe(video) == (fps, frames), f"{probe(video)[1]} frames, the cut has {frames}")
    sound = [np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(v), "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                                          capture_output=True, check=True).stdout, np.int16).astype(float) for v in (work / "cut.mp4", video)]
    n = min(map(len, sound))
    report(np.abs(sound[0][:n] - sound[1][:n]).mean() < 5, "the sound is the cut's own sound")
    edges = [float(f / fps) - 0.25 / float(fps) for a, b, _ in scenes for f in (a, b - 1) if 0 < f < frames - 1]
    off = [(t, np.abs(np.subtract(*(np.asarray(picture(v, t, 320, 180), float) for v in (work / "cut.mp4", video)))).mean()) for t in edges]
    worst = max(off, key=lambda o: o[1], default=(0, 0))
    report(worst[1] < 3, f"scenes begin and end on the cut's own picture (worst {worst[1]:.1f} of 255, at {worst[0]:.2f})")
    shots = []
    for g in sorted(plan["graphics"], key=lambda g: span(g, total)):
        ats = [p["at"] for p in g.get("items", [g])]
        end = g.get("out", total)
        done = g.get("land", max(ats + [c["at"] for c in g.get("cues", [])]) + {"words": 2.0, "diagram": 1.5, "terminal": 2.0}.get(g["type"], 0.8))
        four = [(ats[0] + 0.25, "arrives"), ((ats[0] + min(done, end)) / 2, "halfway"), (min(done, end - 0.05), "complete"), (min(end + 0.15, total - 0.05), "leaves")]
        shots += [(t, f"{g['type']} {s}") for t, s in four]
    for f in work.glob("check*.png"):
        f.unlink()
    for page in range(0, len(shots), PAGE):
        sheet(video, shots[page : page + PAGE], work / f"check-{page // PAGE + 1}.png")
print(f"{bad} failed.")
sys.exit(bool(bad))
