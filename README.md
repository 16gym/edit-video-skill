# edit-video

A Claude Code skill that edits explainer videos, where you talk to the camera and teach something. It cuts your retakes, then puts graphics on the wall beside you. They arrive on the word you say, or where your hand points.

```
/edit-video talk.mp4
```

The finished video is `talk/final.mp4`, and `talk/chapters.txt` has the chapters to paste under it. Your original file is never changed.

## Install

Open Claude Code in the folder with your video and paste this:

```
Install the edit-video skill from https://github.com/16gym/edit-video-skill. Copy its edit-video folder into .claude/skills/ in this folder. Then check that I have Python 3.10 to 3.12, ffmpeg and Node 22.19 or newer, and install what is missing.
```

Then start a new conversation in the same folder and type `/edit-video` with your file name. The first run takes longer because it downloads the speech, hand and cutout models.

## What it needs

- Claude Code, which comes with a paid Claude plan
- A 1920x1080 video with some empty wall next to you, left or right. Pointing at it is optional

Everything else is free and runs on your computer.

## How it works

| Step | Who does it | Tools |
| --- | --- | --- |
| 1. Listen | Editor | faster-whisper |
| 2. Cut | Editor | FFmpeg |
| 3. Plan | Editor and Scout | MediaPipe finds your hand, the Scout searches HyperFrames |
| 4. Draw | Editor | RVM cuts you out, HyperFrames draws |
| 5. Check | Editor | Claude looks at the frames |

The Editor is the main Claude. The Scout is a subagent that goes through the HyperFrames guides and catalog for every new video and comes back with one page of ideas.

| File | What it is |
| --- | --- |
| `SKILL.md` | the steps |
| `scout.md` | the Scout's job |
| `look.md`, `reference.png` | the style |
| `kit/` | seven graphics already drawn in that style |
| `scripts/` | listening, cutting, tracking, drawing and checking |

## What it does in a long video

- Splits your lesson into sections, which become the YouTube chapters
- Draws lists, steps, comparisons, numbers and new terms, and leaves the wall empty while you tell a story
- Darkens the room only while a graphic is up
- Draws only the parts that have graphics, and after a change only the part that changed
- Brings the sound to YouTube's level

## Build it yourself

[PROMPTS.md](PROMPTS.md) has every prompt from the video, in order. The skill in this repo is a more finished version of what they build.

## Make it yours

Change `look.md` and `reference.png`. Give Claude a picture of the look you want and ask it to rewrite the rules.

## Good to know

- It is not fast. On a laptop without an NVIDIA card, ten minutes of raw video (six when finished) took just under two hours, and two minutes of raw video took 25 minutes.
- Watch the result yourself before you post it. The skill checks frames; it can't hear the video.

## License

MIT, see [LICENSE](LICENSE). The Manrope font in `kit/` has its own license, the SIL Open Font License (`kit/Manrope-OFL.txt`).
