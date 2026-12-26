---
name: edit-video
description: Turn one raw talking-head video into a finished one - listen, cut the retakes, plan the graphics, draw them on the wall beside the speaker so they follow the speaker's hand, check. Use when the user types /edit-video with a file name, or asks to cut, plan, draw, restyle, check or re-render one of their videos.
argument-hint: <video file>
---

# Edit a video

`/edit-video talk.mp4` runs all five steps and ends with `talk/final.mp4`. Don't stop for approval between steps. Ask only if the file is missing or a choice would change what the speaker says.

- `S` = this skill's folder. `RAW` = the file named. `WORK` = a new folder next to it with the same name, no extension. If `WORK` already has a `final.mp4`, use `WORK-2` and so on; never overwrite the user's files.
- `PY` = the skill's own Python: `.venv` in the project folder (`.venv/Scripts/python` on Windows, `.venv/bin/python` elsewhere). First time only: `python -m venv .venv`, then `PY -m pip install -r S/requirements.txt`; on Windows also `PY -m pip install --force-reinstall --no-deps onnxruntime-directml`, which makes step 3 about four times faster. Needs Python 3.10 to 3.12, ffmpeg and Node 22.19+.
- All times are seconds. Judge the picture by looking at frames (ffmpeg, then the Read tool), never from code.
- The tools are made for 1920x1080 with the speaker on the left. Check `RAW` with ffprobe; if it is another shape, say so before step 4.

## 1. Listen

```
PY S/scripts/listen.py RAW       # every word with its time -> RAW's .words.json
PY S/scripts/relisten.py RAW     # each stretch of sound on its own
```

The first pass smooths over retakes. Trust the second: look for a sentence begun twice, a half sentence, and any "suspicious word".

## 2. Cut

Write `WORK/keep.json`: `[[start, end, "what is said"], ...]`, in order, in raw time.
- When a line is said more than once, keep the last complete take. Drop false starts and dead air.
- `cut.py` melts each part into the next over 0.3 s. Start a part 0.35 s before its first sound.
- End a part 0.45 to 0.7 s after its last sound. Longer only when a gesture is still showing something: keep the whole gesture, then stop as soon as the hand has left the frame. A pause that shows nothing feels like lag.
- Where the speaker points at the wall and holds for a word such as "this", keep about 1.6 s after the word: the graphic needs it. They should still be looking at the camera at the end.
- Never cut inside a word. Never melt the same moment twice.

```
PY S/scripts/cut.py RAW WORK/keep.json WORK/cut.mp4
PY S/scripts/listen.py WORK/cut.mp4
```

Read the new transcript as a viewer would. If a word is clipped, doubled or missing, fix `keep.json` and cut again. Look at a strip of frames across every join, 0.3 s before to 0.3 s after; if a hand is half faded, move the edge.

## 3. Plan

First separate the speaker and the hand from the room. It also saves `WORK/hands.txt`: when the hand is up and where the fingertip is.

```
PY S/scripts/layers.py WORK      # about 1 to 8 minutes; run it in the background
```

**Then send out a scout.** HyperFrames has about 450 ready-made pieces and dozens of guides, and what fits depends on this video. Start one subagent as soon as `hands.txt` is there, with this brief and nothing about your own ideas: "Read S/scout.md and do that job for WORK. Reply with the page." It reads the guides, searches the catalog, looks at real frames, and brings back one page, `WORK/scout.md`. No subagents available: do the job in `scout.md` yourself.

While it is out, look at frames wherever the hand is up: is it pointing, sweeping, tapping, opening? Write down what each line should make the viewer understand.

When the page is back, choose for each line. The seven graphics in the table below are already drawn in this look and follow the hand. A piece from the catalog is an `html` graphic. Take whichever shows that line better, and say why in one short sentence in the plan (`why`). Don't use a piece only because it was found, and don't fall back on the seven only because they are easy.

Write `WORK/plan.json` in the shape of `S/example/plan.json`. Each graphic has a `type`, a `trigger` (the word it belongs to, as spelled in `cut.words.json`), the `hand` move it follows, `at`, `out` and `why`.

| Type | Use it when | Fields (defaults fit a speaker on the left) |
| --- | --- | --- |
| `words` | the hand points at the wall and holds | `lines`: 1 or 2 short lowercase words; `x`, `y`, `size` |
| `bars` | the hand sweeps sideways, or numbers are compared | `rows`: 1 to 3 of `label`, `value`, one `accent`; `unit`; `land`: when the sweep ends; `dir`: -1 grows left (default), 1 grows right; `anchor`: the x where the sweep starts. The longest bar ends where the finger ends, even if it crosses the face for a second: never shorten it with `reach` |
| `cards` | words are tapped or listed | `items`: `word`, `trigger`, `at`, `icon`, `y` |
| `diagram` | the parts of something are named or presented | `top`: an icon; `parts`: 2 to 5 icons |
| `stack` | the hand points at places one after another | `items`: `word`, `trigger`, `at`, `x`, `y`, `size` |
| `big` | one word carries the line, no hand | `word` |
| `terminal` | a command is what the viewer should do | `command`, `ticks` |
| `html` | a catalog piece, or a technique from a guide, shows it better | `piece`: its name; `layer`: `wall` (behind the speaker) or `front` |

Icons: `card sync file sound scissors list pencil check`, or any SVG path on a 24x24 grid.

- `at` is when the hand arrives, on the word or up to half a second after it. Never before the word. With no hand in the shot, `at` is the word itself.
- Put it where the hand is. A card's `y` is the fingertip's height at that tap minus 92; a bar's `anchor` is just right of the fingertip when the sweep begins, and `land` is when the hand leaves the frame.
- One graphic at a time; the first is gone before the next arrives. About one for every sentence. `big` and `terminal` may share the end.
- `bars` need real numbers. If the speaker names none, use the cut's own: seconds filmed, cut out and kept, which must add up on screen after rounding. Put every measured number in `facts`. Never invent a number, a price or a claim.
- Show words the speaker says, or the thing they are talking about. If the speaker says the video can do something ("like this"), the graphic is a real example of it, not a picture of the idea.

```
PY S/scripts/check.py WORK       # fix the plan until nothing fails
```

## 4. Draw

**Read `S/look.md` and look at `S/reference.png` first, every time.** They win over any default style, including HyperFrames' own.

```
cp WORK/plan.json WORK/graphics/plan.json
cd WORK/graphics
npx hyperframes snapshot --at T1,T2,...    # each graphic arriving, halfway and complete; look, then fix plan.json and copy it again
npx hyperframes render --fps FPS --quality looks -o ../render.mp4      # FPS = the cut's own rate
```

For every `html` graphic, put the piece on the stage before the snapshot:

1. `npx hyperframes add NAME --no-clipboard` inside `WORK/graphics`, then read the comment at the top of the installed file.
2. Paste its markup into `#wall-html` or `#front-html` in `index.html`, on an element with `class="clip"`, `data-start` and `data-duration`. Its styles go in `<style>`, its tweens in the `main` timeline. A block with its own timeline goes in as a `<div data-composition-src="compositions/NAME.html" ...>`.
3. Make it ours: the video's own words, the font `Manrope8`, the colors and sizes in `look.md`, no background of its own.
4. Tie it to the hand. `FINGER(t)` gives the fingertip `[x, y]` at any second, or null. A piece that arrives with a point or a tap starts at the fingertip; a piece that is pulled reads `FINGER(t)` in the timeline's `onUpdate`.

The piece still needs its line in `plan.json`: that is what darkens the room, puts the speaker in front, and gets it checked.
Nothing in the catalog and none of the seven: add a function to `WORK/graphics/kit.js` in the same look, never to the skill's own copy.
HyperFrames renders the picture; the sound comes straight from the cut:

```
ffmpeg -y -i WORK/render.mp4 -i WORK/cut.mp4 -map 0:v -map 1:a -c copy -movflags +faststart WORK/final.mp4
```

## 5. Check

```
PY S/scripts/check.py WORK WORK/final.mp4
```

Open `WORK/check.png` and answer for every graphic: Can I read it on a phone? Does it arrive with the hand, not before and not after? Does it land on the right word? Then go through the checklist in `look.md`, and look at full-size frames where the hand crosses a bar or a card.
Fix what fails in `plan.json`, render again, and check the new file again. Finish only when everything passes. Then delete `render.mp4` and `WORK/graphics/assets/{frames,person,hand}`.

## Report

Keep it short: the path to `final.mp4`, filmed and finished length, the retakes removed with their times, one table of the graphics (second, what shows, which hand move, from the catalog or the kit), what the check found and what was fixed, and anything still open. Say what was measured, and that playback was not watched or heard.
