# The prompts from the video

Open Claude Code in a new folder with your raw video, `opening.mp4`, and paste these one at a time. Wait for each one to finish.

## Set up the tools

```
I want to build a skill that edits my videos. We need ffmpeg, Python, Node, faster-whisper, MediaPipe, RVM and HyperFrames. Check which ones I already have, and install the rest. Keep the Python packages in this folder. Then try each one on opening.mp4, and show me in a table what works.
```

## 1. Listen

```
Let's build a skill called edit-video in this folder, one piece at a time. Start with listening. Write a script that uses faster-whisper to write down everything I say. Save every word with its start and end time. Try it on opening.mp4, and show me the first ten words.
```

## 2. Cut

```
Now let's cut it. I said some lines a few times, because I kept making mistakes. Use the word times to find them, and only keep my last good try. Cut the other tries, and the silence too. The text can miss some mistakes, so if a part looks strange, listen to it again. Save it as cut.mp4.
```

## 3. Plan

```
Now let's plan the graphics. For each line, write down what I say and what my hands are doing. Then send a subagent to look through the HyperFrames guides and catalog, and find a graphic that fits each line. Have it look at real frames from my video before it picks anything. For the statistics, use the real numbers: how many seconds I filmed, cut and kept. Show me the plan in a table.
```

## 4. Draw

```
The plan looks good, so go ahead and draw it. Use HyperFrames to put the graphics on top of cut.mp4, and keep me full screen. Save it as draft-1.mp4.
```

## The style

Put a picture of the look you want in the folder first and call it `reference.png`. Change the rules to your own.

```
It works, but it's not my style yet. I put a picture called reference.png in the folder, and that's the look I want. Put the graphics on the wall where I point, and never cover the whole screen. Use MediaPipe to find my hand, and RVM to cut me out. That way the graphics go behind me, and my hand stays in front. They should move at the same time as my hand. Only use white and one orange, just a few big words, and no more than three bars in a chart. Save these rules in look.md, then make draft-2.mp4.
```

## 5. Check

```
Now check your own video. Look at frames from it, and ask yourself three questions. Can I read it on a phone? Do the graphics move with my hand? Does each one show up on the right word? Fix anything that fails, and save it as final.mp4.
```

## Put it together

```
Everything works, so let's turn it into one skill. Put the five pieces together: listen, cut, plan, draw and check. Keep the search in its own subagent, so every new video gets its own graphics. Put the steps in SKILL.md, so next time I just type /edit-video and the file name.
```

## Use it

Start a new conversation, then type this with the name of your video.

```
/edit-video opening.mp4
```
