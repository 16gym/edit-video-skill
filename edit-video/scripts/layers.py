"""Split the cut into layers, so graphics can sit behind the speaker and under the hand.

Usage: python layers.py WORK
Reads WORK/cut.mp4. Makes WORK/graphics: every frame, a mask of the person, a mask of the pointing hand,
and track.js, the index fingertip in every frame ([x, y] or null). Saves WORK/hands.txt: when the hand is up and where it points.
"""
import json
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
for d in ("frames", "person", "hand"):
    shutil.rmtree(out / "assets" / d, ignore_errors=True)
    (out / "assets" / d).mkdir(parents=True)
info = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate",
                       "-of", "csv=p=0", str(cut)], capture_output=True, text=True, check=True).stdout.strip().split(",")
if info[:2] != [str(W), str(H)]:
    sys.exit(f"The cut is {info[0]}x{info[1]}; this skill needs {W}x{H}.")
top, bottom = map(int, info[2].split("/"))
fps = top / bottom

net = onnxruntime.InferenceSession(str(MODEL), providers=[p for p in onnxruntime.get_available_providers() if "Azure" not in p])
hands = mediapipe.solutions.hands.Hands(max_num_hands=1, model_complexity=1, min_detection_confidence=0.4, min_tracking_confidence=0.4)
state = [np.zeros((1, 1, 1, 1), np.float32)] * 4
ratio = np.array([0.45], np.float32)
save = ThreadPoolExecutor(4)
points, frame_no = [], 0


def path(kind, i):
    return str(out / "assets" / kind / f"{i:05d}.jpg")


pipe = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(cut), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
while len(raw := pipe.stdout.read(W * H * 3)) == W * H * 3:
    f = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
    small = cv2.cvtColor(cv2.resize(f, (1280, 720), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
    x = (small.astype(np.float32) / 255).transpose(2, 0, 1)[None]
    _, alpha, *state = net.run(None, {"src": x, "downsample_ratio": ratio, **{f"r{k + 1}i": s for k, s in enumerate(state)}})
    mask = cv2.resize((alpha[0, 0] * 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_CUBIC)
    found = hands.process(small).multi_hand_landmarks
    points.append([[p.x * W, p.y * H] for p in found[0].landmark] if found else None)
    save.submit(cv2.imwrite, path("frames", frame_no), f, [cv2.IMWRITE_JPEG_QUALITY, 95])
    save.submit(cv2.imwrite, path("person", frame_no), mask, [cv2.IMWRITE_JPEG_QUALITY, 92])
    frame_no += 1
save.shutdown()

# Fill gaps of up to 6 frames in the hand track, then smooth it a little.
track = np.array([np.full((21, 2), np.nan) if p is None else p for p in points])
seen = np.flatnonzero(~np.isnan(track[:, 0, 0]))
for a, b in zip(seen, seen[1:]):
    for k in range(a + 1, b) if b - a <= 7 else ():
        track[k] = track[a] + (track[b] - track[a]) * (k - a) / (b - a)
up = ~np.isnan(track[:, 0, 0])
steady, weight = track.copy(), np.array([0.06, 0.24, 0.4, 0.24, 0.06])
for i in np.flatnonzero(up):
    near = [k for k in range(i - 2, i + 3) if 0 <= k < frame_no and up[k]]
    w = weight[[k - i + 2 for k in near]]
    steady[i] = (track[near] * w[:, None, None]).sum(0) / w.sum()
tip = [[round(float(v), 1) for v in steady[i][8]] if up[i] else None for i in range(frame_no)]
(out / "assets/track.js").write_text("window.TRACK = " + json.dumps({"fps": fps, "frames": frame_no, "points": tip}) + ";")


def hand(i):
    """The hand only: inside the tracked outline, skin coloured, part of the person, one piece."""
    m = np.zeros((H, W), np.uint8)
    if up[i]:
        p = track[i]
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
        m = cv2.GaussianBlur(m, (5, 5), 0)
    cv2.imwrite(path("hand", i), m, [cv2.IMWRITE_JPEG_QUALITY, 88])


with ThreadPoolExecutor(4) as pool:
    list(pool.map(hand, range(frame_no)))

kit = Path(__file__).resolve().parent.parent / "kit"
shutil.copy(kit / "Manrope.ttf", out / "assets/Manrope.ttf")
shutil.copy(kit / "kit.js", out / "kit.js")
(out / "index.html").write_text((kit / "index.html").read_text(encoding="utf-8").replace("@LENGTH@", f"{frame_no / fps:.3f}"), encoding="utf-8")
print(f"{frame_no} frames at {fps:g} fps, {frame_no / fps:.3f} s")
lines = ["Hand up (seconds: fingertip x,y every 0.2 s):"]
where = np.flatnonzero(up)
for r in np.split(where, np.flatnonzero(np.diff(where) > 1) + 1):
    if len(r) >= fps / 5:
        lines.append(f"  {r[0] / fps:.2f}-{r[-1] / fps:.2f}  " + "  ".join(f"{i / fps:.1f}:{tip[i][0]:.0f},{tip[i][1]:.0f}" for i in r[:: max(1, round(fps / 5))]))
(work / "hands.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
