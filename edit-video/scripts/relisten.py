"""Second listen: transcribe each stretch of sound on its own, so retakes can't be smoothed over.

Usage: python relisten.py VIDEO [--model small]   (run listen.py first)
Prints words that last suspiciously long in VIDEO's .words.json, then every stretch with
its real sound start/end in seconds and what was heard in it.
"""
import argparse
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio

RATE = 16000
QUIET_DB = -35    # raise for a noisy room, lower for a quiet speaker
MIN_PAUSE = 0.22  # seconds of quiet that separate two stretches
LONG_WORD = 0.8   # seconds; a longer "word" usually hides a retake


def stretches(audio):
    step = RATE // 100
    frames = audio[: len(audio) // step * step].reshape(-1, step)
    loud = np.flatnonzero(20 * np.log10(np.sqrt((frames**2).mean(1)) + 1e-9) > QUIET_DB)
    if not len(loud):
        return []
    parts = np.split(loud, np.flatnonzero(np.diff(loud) > MIN_PAUSE * 100) + 1)
    return [(p[0] / 100, (p[-1] + 1) / 100) for p in parts]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("video", type=Path)
    parser.add_argument("--model", default="small")  # finds retakes 5x faster; take the wording from listen.py
    args = parser.parse_args()

    first = json.loads(args.video.with_suffix(".words.json").read_text(encoding="utf-8"))
    print("Suspicious words:")
    for w in first["words"]:
        if w["end"] - w["start"] > LONG_WORD:
            print(f"  {w['start']:.2f}-{w['end']:.2f}  {w['word']}")

    audio = decode_audio(str(args.video), sampling_rate=RATE)
    model = WhisperModel(args.model, device="auto", compute_type="int8", cpu_threads=max(1, (os.cpu_count() or 4) // 4), num_workers=4)
    pad = np.zeros(RATE // 2, "float32")
    print("Stretches of sound:")

    def hear(stretch):
        start, end = stretch
        if end - start < 0.15:
            return f"  {start:.2f}-{end:.2f}  (click or breath)"
        clip = audio[int(max(0, start - 0.08) * RATE) : int((end + 0.08) * RATE)]
        segments, _ = model.transcribe(
            np.concatenate([pad, clip, pad]), language=first["language"],
            condition_on_previous_text=False,
        )
        return f"  {start:.2f}-{end:.2f}  {' '.join(s.text.strip() for s in segments)}"

    with ThreadPoolExecutor(4) as pool:
        for line in pool.map(hear, stretches(audio)):
            print(line, flush=True)
