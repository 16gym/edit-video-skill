# The prompts from the video

Open Claude Code in a new folder with your raw video, `opening.mp4`, and paste these one at a time. Wait for each one to finish.

## Set up the tools

```
I'm going to build a video editing skill in this folder. It needs ffmpeg, Python, Node, faster-whisper, MediaPipe, RVM and HyperFrames. Check what I already have, and install what is missing. Keep the Python packages inside this folder. Test each one on opening.mp4, then show me one table.
```

## 1. Listen

```
I want to build a skill called edit-video in this folder, one piece at a time. Piece one: listen. Write a script that transcribes a video with faster-whisper and saves every word with its start and end time. Run it on opening.mp4 and show me the first ten words.
```

## 2. Cut

```
Piece two: cut. Use those word times to find where I repeat a sentence. Keep the last good take, and cut the rest and the dead air. A transcript can hide a retake, so listen again to any spot that looks suspicious. Save it as cut.mp4.
```

## 3. Plan

```
Piece three: plan. For every line I kept, note what I say and what my hands do. Then send a subagent through the HyperFrames guides and catalog to find what fits each line, and have it look at real frames before it picks. Use real numbers: seconds filmed, cut and kept. Show me the plan as one table.
```

## 4. Draw

```
Piece four: draw. Build the plan with HyperFrames on top of cut.mp4. I stay full screen. Save it as draft-1.mp4.
```

## The style

Put a picture of the look you want in the folder first and call it `reference.png`. Change the rules to your own.

```
Now the style. This is the look I want: reference.png. Keep the graphics on the wall where I point, never full screen. Find my hand with MediaPipe and cut me out with RVM, so they pass behind me and my hand stays in front. They move with my hand, not after it. White plus one orange, few big words, three bars at most. Write these rules to look.md and save draft-2.mp4.
```

## 5. Check

```
Piece five: check. Look at frames from the finished video and ask three questions. Can I read it on a phone? Does it arrive with my hand? Does it land on the right word? Fix what fails and save final.mp4.
```

## Put it together

```
Now put the five pieces together: listen, cut, plan, draw, check. Keep the search as its own subagent, so every new video gets its own graphics. Write one SKILL.md so next time I only type /edit-video and a file name.
```

## Use it

Start a new conversation, then type this with the name of your video.

```
/edit-video opening.mp4
```
