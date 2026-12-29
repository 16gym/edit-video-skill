"""The plan, and its scenes: the stretches of the video that have a graphic. Only these are drawn.

A scene runs from just before its first graphic to just after its last. Graphics less than JOIN seconds apart share one,
so the room does not go dark and bright again between them. Every script gets its scenes from here.
"""
import json
import subprocess
from fractions import Fraction
from pathlib import Path

JOIN = 2.0           # seconds
BEFORE, AFTER = 0.5, 0.7


def probe(video):
    """Frame rate and number of frames."""
    r, n = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate,nb_frames", "-of", "csv=p=0", str(video)],
                          capture_output=True, text=True, check=True).stdout.strip().split(",")[:2]
    return Fraction(r), int(n)


def span(g, total):
    """When a graphic arrives, and when it is told to leave."""
    return min(p["at"] for p in g.get("items", [g])), g.get("out", total)


def load(work):
    """The plan, the frame rate, the number of frames, and the scenes as (first frame, last frame + 1, graphics)."""
    plan = json.loads((Path(work) / "plan.json").read_text(encoding="utf-8"))
    fps, frames = probe(Path(work) / "cut.mp4")
    total, out = float(frames / fps), []
    for g in sorted(plan["graphics"], key=lambda g: span(g, total)):
        a, b = span(g, total)
        if out and a - out[-1][1] < JOIN:
            out[-1][1] = max(out[-1][1], b)
            out[-1][2].append(g)
        else:
            out.append([a, b, [g]])
    clip = lambda t: min(frames, max(0, round(t * fps)))
    return plan, fps, frames, [(clip(a - BEFORE), clip(b + AFTER), g) for a, b, g in out]
