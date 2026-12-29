"""Transcribe a video and save every word with its start and end time (seconds).

Usage: python listen.py VIDEO [--model large-v3-turbo] [--language en]
Writes VIDEO's name + .words.json next to the video. --model small is about five times faster and good enough to find
where to cut a long recording; leave it out for the finished cut, whose words end up on screen.
"""
import argparse
import json
import os
import sys
from pathlib import Path

from faster_whisper import WhisperModel

parser = argparse.ArgumentParser()
parser.add_argument("video", type=Path)
parser.add_argument("--model", default="large-v3-turbo")
parser.add_argument("--language", help="e.g. en, yue; detected if omitted")
args = parser.parse_args()
if not args.video.is_file():
    sys.exit(f"Video not found: {args.video}")

model = WhisperModel(args.model, device="auto", compute_type="int8", cpu_threads=os.cpu_count() or 0)
segments, info = model.transcribe(
    str(args.video), language=args.language, word_timestamps=True
)
words = [
    {"word": w.word.strip(), "start": round(float(w.start), 3), "end": round(float(w.end), 3)}
    for s in segments
    for w in s.words
]
if not words:
    sys.exit("No speech found; nothing saved.")

out = args.video.with_suffix(".words.json")
out.write_text(
    json.dumps(
        {"video": args.video.name, "language": info.language,
         "duration": round(info.duration, 3), "words": words},
        ensure_ascii=False, indent=1,
    ),
    encoding="utf-8",
)
print(f"{len(words)} words, language {info.language} -> {out}")
