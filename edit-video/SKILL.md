---
name: edit-video
description: Turn one raw explainer video (someone talks to the camera and teaches something) into a finished one - listen, cut the retakes, plan the graphics, draw them on the wall beside the speaker, on the word or with the hand, check. Use when the user types /edit-video with a file name, or asks to cut, plan, draw, restyle, check or re-render one of their videos.
argument-hint: <video file>
---

# Edit an explainer video

`/edit-video talk.mp4` runs all five steps and ends with `talk/final.mp4`. It is made for explainer videos: one person talks to the camera and teaches something, for half a minute or for fifteen. Don't stop for approval between steps. Ask only if the file is missing or a choice would change what the speaker says.

- `S` = this skill's folder. `RAW` = the file named. `WORK` = a new folder next to it with the same name, no extension. If `WORK` already has a `final.mp4`, use `WORK-2` and so on; never overwrite the user's files.
- `PY` = the skill's own Python: `.venv` in the project folder (`.venv/Scripts/python` on Windows, `.venv/bin/python` elsewhere). First time only: `python -m venv .venv`, then `PY -m pip install -r S/requirements.txt`; on Windows also `PY -m pip install --force-reinstall --no-deps onnxruntime-directml`, which makes step 3 about four times faster. Needs Python 3.10 to 3.12, ffmpeg and Node 22.19+.
- All times are seconds. Judge the picture by looking at frames (ffmpeg, then the Read tool), never from code.
- The tools are made for 1920x1080, with the speaker to one side and open wall on the other. Check `RAW` with ffprobe; if it is another shape, say so before step 3.
- A long video is the same work in more pieces. Go section by section, and run anything that takes minutes in the background.

## 1. Listen

```
PY S/scripts/listen.py RAW       # every word with its time -> RAW's .words.json
PY S/scripts/relisten.py RAW     # each stretch of sound on its own; about as long as the video
```

Over five minutes of raw video, add `--model small` to the first: it only has to show where to cut. The finished cut is always heard with the big model.

The first pass smooths over retakes. Trust the second for where the retakes are, and the first for the wording: look for a sentence begun twice, a half sentence, and any "suspicious word". Read all of it, also when it is hundreds of lines: retakes hide in the middle.

## 2. Cut

Write `WORK/keep.json`: `[[start, end, "what is said"], ...]`, in order, in raw time.
- When a line is said more than once, keep the last complete take. An earlier complete take is better when the last one starts or ends badly. Drop false starts, dead air, and talk that is not for the viewer.
- When only the end of a sentence was said again, join it where the speaker took a breath, never in the middle of a phrase.
- `cut.py` melts each part into the next over 0.3 s. Start a part 0.35 s before its first sound.
- End a part 0.45 to 0.7 s after its last sound. Longer only when a gesture is still showing something: keep the whole gesture, then stop as soon as the hand has left the frame. A pause that shows nothing feels like lag. Between two sections, leave about half a second more: the viewer needs that breath.
- Where the speaker points at the wall and holds for a word such as "this", keep about 1.6 s after the word: the graphic needs it. They should still be looking at the camera at the end.
- Never cut inside a word. Never melt the same moment twice.

```
PY S/scripts/cut.py RAW WORK/keep.json WORK/cut.mp4
PY S/scripts/listen.py WORK/cut.mp4
PY S/scripts/check.py WORK        # with no plan yet, it checks the cut
```

Read the new transcript as a viewer would, start to end. If a word is clipped, doubled or missing, collect every fix first, then change `keep.json` and cut once more: each round takes about as long as the finished video, and a half again. The check lists phrases that are said twice and long silences: decide each one. Open `WORK/joins.png`, the middle of the 24 biggest jumps; if a hand is half faded or there are two faces, move the edge.

## 3. Plan

```
PY S/scripts/layers.py WORK --look      # about a third of the video's length; saves WORK/room.txt
```

It says where the wall is open, how bright it is, and when the hand is up. Look at a frame, then put into `WORK/plan.json`:
- `wall`: the open side, `[x0, x1]` from `room.txt`. Every graphic fits itself between those two. Both sides open: take the one with less unevenness.
- `dim`: how dark the room goes, 0.36 for a wall of medium brightness. White words must be easy to read, so on a wall brighter than 0.6 use 0.5.
- `graphics`: an empty list for now.
- `sections`: `[{"at": 0, "title": "..."}, ...]`, the parts of the lesson in the speaker's order, titles of 1 to 3 words. Usually one for every 40 to 90 seconds, each at least 10 s; a video under a minute needs none.

For each section, write down the one thing the viewer should remember. That thing gets the section's best graphic.

**Then send out a scout.** HyperFrames has about 450 ready-made pieces and dozens of guides, and what fits depends on this video. Start one subagent as soon as `room.txt` and the sections are there, with this brief and nothing about your own ideas: "Read S/scout.md and do that job for WORK. Reply with the page." It reads the guides, searches the catalog, looks at real frames, and brings back one page, `WORK/scout.md`. No subagents available: do the job in `scout.md` yourself.

**What earns a graphic in an explainer.** Something the viewer would otherwise have to hold in their head:
- a new section: its title in `words`, as the speaker starts it
- a list, or steps in order: `cards`, each on its own word, all of them staying up until the list is done
- two things compared: the same shape twice, with the one that matters in orange
- a number: `bars` when there are two or more, a catalog piece when it stands alone
- a new term, or the name of a thing they will look for: that word
- the parts of something: `diagram`
- something to type or paste: `terminal`

Not for a story, an opinion, a joke or a "so let's see": there the face does the work. Aim for a graphic every 8 to 12 seconds, and leave the wall empty for a third to a half of the video. Don't use one type three times in a row. Never write out the sentence that is being said.

While it is out, look at frames wherever the hand is up: is it pointing, sweeping, tapping, opening? Many explainers have no hand at all; then the word brings the graphic in. Write down what each moment should make the viewer understand.

When the page is back, choose for each moment. The seven graphics in the table below are already drawn in this look, fit the open wall and follow the hand. A piece from the catalog is an `html` graphic. Take whichever shows that moment better, and say why in one short sentence in the plan (`why`). Don't use a piece only because it was found, and don't fall back on the seven only because they are easy.

Write `WORK/plan.json` in the shape of `S/example/plan.json`. Each graphic has a `type`, a `trigger` (the word it belongs to, as spelled in `cut.words.json`), the `hand` move it follows, `at`, `out` and `why`.

| Type | Use it when | Fields (the defaults fit the open wall) |
| --- | --- | --- |
| `words` | a section starts, a new term, or the hand points at the wall and holds | `lines`: 1 or 2 short lowercase words; `x`, `y`, `size` |
| `bars` | numbers are compared, or the hand sweeps sideways | `rows`: 1 to 3 of `label` (one or two words), `value`, one `accent`; `unit`, `prefix`. No hand: `dir`: 1, they grow right by themselves. With a sweeping hand: `dir`: -1 grows left; `land`: when the sweep ends; `anchor`: the x where the sweep starts. The longest bar ends where the finger ends, even if it crosses the face for a second: never shorten it with `reach` |
| `cards` | a list, steps, or words that are tapped | `items`: 2 to 5 of `word`, `trigger`, `at`, `icon`, `accent` for the one that matters; `y` only to follow a tap |
| `diagram` | the parts of something are named or presented | `top`: an icon; `parts`: 2 to 5 icons |
| `stack` | the hand points at places one after another | `items`: `word`, `trigger`, `at`, `x`, `y`, `size`, `accent` for the last one or the one that matters |
| `big` | one word carries the line, no hand | `word` |
| `terminal` | something the viewer should type or paste | `command`; `ticks`: up to 3 single words, none on a wall under 700 px wide |
| `html` | a catalog piece, or a technique from a guide, shows it better | `piece`: its name; `layer`: `wall` (behind the speaker) or `front`; `cues`: `[{"trigger", "at"}, ...]` for each part that arrives later, so the check can test it; `land`: the second when all of it is shown |

Icons: `card sync file sound scissors list pencil check`, or any SVG path on a 24x24 grid.

- `at` is when the hand arrives, on the word or up to half a second after it. Never before the word. With no hand in the shot, `at` is the word itself.
- With a hand, put it where the hand is. A card's `y` is the fingertip's height at that tap minus 92; a bar's `anchor` is just right of the fingertip when the sweep begins, and `land` is when the hand leaves the frame.
- One graphic at a time; the first is gone before the next arrives. In a short video with a hand in every line, about one for every sentence. `big` and `terminal` may share the end.
- A graphic leaves when the speaker moves on to something else, not in the middle of the sentence it belongs to.
- `bars` need real numbers. If the speaker names none, use the cut's own: seconds filmed, cut out and kept, which must add up on screen after rounding. Put every measured number in `facts`. Never invent a number, a price or a claim.
- Show words the speaker says, or the thing they are talking about. If the speaker says the video can do something ("like this"), the graphic is a real example of it, not a picture of the idea.

```
PY S/scripts/check.py WORK       # fix the plan until nothing fails
```

## 4. Draw

**Read `S/look.md` and look at `S/reference.png` first, every time.** They win over any default style, including HyperFrames' own.

```
PY S/scripts/layers.py WORK             # the speaker and the hand, cut out of the room, only where a graphic is; about 6 s for each second
cd WORK/graphics
npx hyperframes snapshot --at T1,T2,... --no-end -o ../shots    # graphics arriving, halfway and complete; look, then fix plan.json and copy it to WORK/graphics
cd - && PY S/scripts/film.py WORK WORK/final.mp4    # draws each scene, then puts them back into the cut; about 20 s a scene, and 4 s for each second with a graphic
```

A scene is a stretch with graphics; between scenes the cut plays as it is, and a snapshot there is black. All times stay the cut's own seconds. `film.py` draws only the scenes whose part of `plan.json` changed, so to fix one graphic, change `plan.json` and run it again (run `layers.py` first if a graphic moved in time). After a change to `kit.js`, `index.html` or a piece it draws everything again, unless you name a second inside each scene you changed: `--only 134.4 276.5`. Snapshot every graphic once, and at least one per type at full size.

For every `html` graphic, put the piece on the stage before the snapshot:

1. `npx hyperframes add NAME --no-clipboard` inside `WORK/graphics`, then read the comment at the top of the installed file.
2. Give each use its own copy, `compositions/ID.html`, with the piece's name replaced by its name plus ID everywhere in it. Two uses of one file mix up their words.
3. Set its length in the copy: `data-duration`, and any `dataset.duration || "4"` or `DUR = 8` in its script. Left alone, it disappears after 3 to 8 seconds.
4. Put it into `#wall-html` or `#front-html` in `index.html`: `<div id="h-ID" class="clip" data-composition-id="NAME-ID" data-composition-src="compositions/ID.html" data-start="..." data-duration="..." data-track-index="1" data-variable-values='{...}' style="position:absolute;left:X0px;top:90px;width:(X1-X0)px;height:600px"></div>`. A piece that is only a snippet, without a `<template>`, is pasted there instead, its styles into `<style>` and its tweens into the `main` timeline.
5. Make it ours: the video's own words, `Manrope8`, the colors and sizes in `look.md`, no background of its own. The page already sets the colors that pieces read; sizes usually need `#h-ID .class { ... !important }`. Take out drifting, bouncing and scaling.
6. Fade it out at `out`, in the `main` timeline: `to("#h-ID", { opacity: 0, duration: .35 }, OUT)`. Times inside a piece count from its own start.
7. With a script that writes these files for all pieces at once, one change is one line. Look at each piece when it is complete: `check.py` tests its times, not whether a line runs past the wall or wraps once more than planned.
8. Tie it to the hand, if there is one. `FINGER(t)` gives the fingertip `[x, y]` at any second, or null. A piece that arrives with a point or a tap starts at the fingertip; a piece that is pulled reads `FINGER(t)` in the timeline's `onUpdate`.

The piece still needs its line in `plan.json`: that is what darkens the room, puts the speaker in front, and gets it checked.
Nothing in the catalog and none of the seven: add a function to `WORK/graphics/kit.js` in the same look, never to the skill's own copy.

## 5. Check

```
PY S/scripts/check.py WORK WORK/final.mp4
```

Open every `WORK/check-N.png` and answer for every graphic: Can I read it on a phone? Does it arrive with the word or the hand, not before and not after? Does it show what is being taught, or only repeat the sentence? Then go through the checklist in `look.md`, and look at full-size frames where the hand crosses a bar or a card.
Fix what fails in `plan.json`, run `film.py` again, and check the new file again. Finish only when everything passes. Then delete `WORK/scenes` and `WORK/graphics/assets/{frames,person,hand}`.

## Report

Keep it short: the path to `final.mp4`, filmed and finished length, the retakes removed with their times, one table of the graphics (second, what shows, from the catalog or the kit), the chapters from `WORK/chapters.txt` to paste under the video, what the check found and what was fixed, and anything still open. Say what was measured, and that playback was not watched or heard.
