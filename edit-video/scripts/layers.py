"""Split the cut into layers, so graphics can sit behind the speaker and under the hand.

Usage: python layers.py WORK --look    before planning: where the wall is open, and when the hand is up
       python layers.py WORK           after planning: the layers for every scene in WORK/plan.json
--look goes through the whole cut quickly and saves WORK/room.txt.
Without it: every frame of every scene, a mask of the person, a mask of the pointing hand, and track.js, the index
fingertip in each frame ([x, y] or null). Scenes that have not moved are kept from the last time.
"""
import json
import re
import shutil
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import mediapipe
import numpy as np
import onnxruntime

from scenes import load, probe

W, H = 1920, 1080
URL = "https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3_fp32.onnx"
MODEL = Path.home() / ".cache/edit-video/rvm_mobilenetv3_fp32.onnx"
work = Path(sys.argv[1])
cut, out = work / "cut.mp4", work / "graphics"
if not cut.is_file():
    sys.exit(f"Not found: {cut}")
if not MODEL.is_file():  # 15 MB, once
    MODEL.parent.mkdir(parents=True, exist_ok=True)
    print("Downloading the person model from", URL, flush=True)
    urllib.request.urlretrieve(URL, MODEL.with_suffix(".part"))
    MODEL.with_suffix(".part").rename(MODEL)
size = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(cut)],
                      capture_output=True, text=True, check=True).stdout.strip().split(",")
if size[:2] != [str(W), str(H)]:
    sys.exit(f"The cut is {size[0]}x{size[1]}; this skill needs {W}x{H}.")
fps, total = probe(cut)
net = onnxruntime.InferenceSession(str(MODEL), providers=[p for p in onnxruntime.get_available_providers() if "Azure" not in p])


def frames(w, h, start=0, count=None, rate=None):
    """Frames of the cut as BGR pictures, from frame `start`."""
    pipe = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{float(start / fps):.6f}", "-i", str(cut), *(["-frames:v", str(count)] if count else []),
                             "-vf", (f"fps={rate}," if rate else "") + f"scale={w}:{h}:flags=area", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    while len(raw := pipe.stdout.read(w * h * 3)) == w * h * 3:
        yield np.frombuffer(raw, np.uint8).reshape(h, w, 3)
    pipe.wait()


class Person:
    """The person's outline in each frame; it remembers the frames before."""
    def __init__(self):
        self.state = [np.zeros((1, 1, 1, 1), np.float32)] * 4

    def __call__(self, rgb):
        x = (rgb.astype(np.float32) / 255).transpose(2, 0, 1)[None]
        _, alpha, *self.state = net.run(None, {"src": x, "downsample_ratio": np.array([0.45], np.float32), **{f"r{k + 1}i": s for k, s in enumerate(self.state)}})
        return alpha[0, 0]


def finder():
    return mediapipe.solutions.hands.Hands(max_num_hands=1, model_complexity=1, min_detection_confidence=0.4, min_tracking_confidence=0.4)


def look():
    """Where the wall is open, how bright it is, and when the hand is up: 6 looks a second for the hand, one every 2 s for the wall."""
    rate, hands, there, tips, wall = 6, finder(), [], [], []
    for i, f in enumerate(frames(1280, 720, rate=rate)):
        rgb = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
        found = hands.process(rgb).multi_hand_landmarks
        tips.append([found[0].landmark[8].x * W, found[0].landmark[8].y * H] if found else None)
        if i % (2 * rate) == 0:
            person = Person()
            person(rgb)
            there.append((person(rgb)[: 720 // 2] > 0.5).any(0))
            wall.append(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)[60 : 720 // 2])
    # The head: what the upper half shows most of the time. An arm that points at the wall comes and goes.
    busy = np.flatnonzero(np.mean(there, 0) > 0.3) * W / 1280
    left, right = (busy.min(), busy.max()) if len(busy) else (W / 2, W / 2)
    lines = [f"The speaker's head: x {left:.0f} to {right:.0f}."]
    for side, a, b in (("right", right + 40, W - 40), ("left", 40, left - 40)):
        if b - a >= 380:
            part = np.median(wall, 0)[:, int(a / 1.5) : int(b / 1.5)]
            lines.append(f"Open wall on the {side}: \"wall\": [{a:.0f}, {b:.0f}], {b - a:.0f} px wide, brightness {part.mean() / 255:.2f}, unevenness {part.std() / 255:.2f}")
        else:
            lines.append(f"No open wall on the {side} ({max(0, b - a):.0f} px).")
    lines.append("Hand up (seconds: fingertip x,y):")
    where = [i for i, t in enumerate(tips) if t]
    for r in np.split(where, np.flatnonzero(np.diff(where) > 2) + 1) if where else []:
        if len(r) >= 2:
            lines.append(f"  {r[0] / rate:.1f}-{r[-1] / rate:.1f}  " + "  ".join(f"{i / rate:.1f}:{tips[i][0]:.0f},{tips[i][1]:.0f}" for i in r))
    if not where:
        lines.append("  never")
    (work / "room.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def path(kind, i):
    return str(out / "assets" / kind / f"{i:06d}.jpg")


def hand(i, p):
    """The hand only: inside the tracked outline, skin coloured, part of the person, one piece."""
    m = np.zeros((H, W), np.uint8)
    arm = p[0] + (p[0] - p[9]) * 0.9
    cv2.fillConvexPoly(m, cv2.convexHull(np.vstack([p, arm + [[0, -60], [0, 60]]]).astype(np.int32)), 255)
    m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61)))
    f, who = cv2.imread(path("frames", i)), cv2.imread(path("person", i), 0)
    light, cr, cb = (c.astype(np.int16) for c in cv2.split(cv2.cvtColor(f, cv2.COLOR_BGR2YCrCb)))
    skin = ((cr > 136) & (cr < 185) & (cb > 75) & (cb < 128) & (light > 50)).astype(np.uint8) * 255
    skin = cv2.morphologyEx(cv2.morphologyEx(skin, cv2.MORPH_OPEN, np.ones((5, 5))), cv2.MORPH_CLOSE, np.ones((15, 15)))
    m = cv2.min(cv2.min(m, skin), who)
    n, labels, stats, _ = cv2.connectedComponentsWithStats((m > 127).astype(np.uint8))
    if n > 1:
        m[labels != 1 + stats[1:, 4].argmax()] = 0
    cv2.imwrite(path("hand", i), cv2.GaussianBlur(m, (5, 5), 0), [cv2.IMWRITE_JPEG_QUALITY, 88])


def scene(a, b, save):
    """Every layer of frames a to b. Returns the fingertip in each."""
    lead, person, hands, points = min(a, 8), Person(), finder(), []  # a few frames early, so the outline has settled
    side = ThreadPoolExecutor(1)  # looks for the hand while the outline is being drawn
    for i, f in enumerate(frames(W, H, a - lead, b - a + lead), a - lead):
        rgb = cv2.cvtColor(cv2.resize(f, (1280, 720), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
        search = side.submit(hands.process, rgb)
        alpha, found = person(rgb), search.result().multi_hand_landmarks
        if i < a:
            continue
        points.append([[p.x * W, p.y * H] for p in found[0].landmark] if found else None)
        save.submit(cv2.imwrite, path("frames", i), f, [cv2.IMWRITE_JPEG_QUALITY, 95])
        save.submit(cv2.imwrite, path("person", i), cv2.resize((alpha * 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_CUBIC), [cv2.IMWRITE_JPEG_QUALITY, 92])
    n = len(points)
    # Fill gaps of up to 6 frames in the hand track, then smooth it a little.
    track = np.array([np.full((21, 2), np.nan) if p is None else p for p in points])
    seen = np.flatnonzero(~np.isnan(track[:, 0, 0]))
    for s, e in zip(seen, seen[1:]):
        for k in range(s + 1, e) if e - s <= 7 else ():
            track[k] = track[s] + (track[e] - track[s]) * (k - s) / (e - s)
    up = ~np.isnan(track[:, 0, 0])
    steady, weight = track.copy(), np.array([0.06, 0.24, 0.4, 0.24, 0.06])
    for i in np.flatnonzero(up):
        near = [k for k in range(i - 2, i + 3) if 0 <= k < n and up[k]]
        w = weight[[k - i + 2 for k in near]]
        steady[i] = (track[near] * w[:, None, None]).sum(0) / w.sum()
    return track, [[round(float(v), 1) for v in steady[i][8]] if up[i] else None for i in range(n)]


if "--look" in sys.argv:
    look()
    sys.exit()

plan, _, _, scenes = load(work)
kit, version = Path(__file__).resolve().parent.parent / "kit", f"{cut.stat().st_size}-{cut.stat().st_mtime_ns}"
notes = out / "assets/layers.json"
old = json.loads(notes.read_text()) if notes.is_file() else {}
if old.get("cut") != version:
    old = {"cut": version, "scenes": {}}
    for d in ("frames", "person", "hand"):
        shutil.rmtree(out / "assets" / d, ignore_errors=True)
for d in ("frames", "person", "hand"):
    (out / "assets" / d).mkdir(parents=True, exist_ok=True)
have = {}
for k, tips in old["scenes"].items():
    have.update({int(k) + i: t for i, t in enumerate(tips)})
for n, (a, b, _) in enumerate(scenes, 1):
    if all(i in have for i in range(a, b)):
        continue
    with ThreadPoolExecutor(4) as save:
        track, tips = scene(a, b, save)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda i: hand(a + i, track[i]), [i for i, t in enumerate(tips) if t]))
    have.update({a + i: t for i, t in enumerate(tips)})
    old["scenes"][str(a)] = tips
    notes.write_text(json.dumps(old))
    print(f"scene {n} of {len(scenes)}: {float(a / fps):.1f}-{float(b / fps):.1f} s", flush=True)

ranges = [[a, b] for a, b, _ in scenes]
tip = [have.get(i) for i in range(total)]
(out / "assets/track.js").write_text("window.TRACK = " + json.dumps({"fps": float(fps), "frames": total, "scenes": ranges, "points": tip}) + ";")
shutil.copy(kit / "Manrope.ttf", out / "assets/Manrope.ttf")
shutil.copy(work / "plan.json", out / "plan.json")
page = out / "index.html"
if not page.is_file():  # yours to change once it is there; only its length follows the cut
    shutil.copy(kit / "kit.js", out / "kit.js")
    shutil.copy(kit / "index.html", page)
page.write_text(re.sub(r'(data-composition-id="main"[^>]*data-duration=")[^"]*', rf"\g<1>{float(total / fps):.3f}", page.read_text(encoding="utf-8")), encoding="utf-8")
drawn = sum(b - a for a, b in ranges)
print(f"{len(ranges)} scenes, {float(drawn / fps):.0f} of {float(total / fps):.0f} s to draw")
