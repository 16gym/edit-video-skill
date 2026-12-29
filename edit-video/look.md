# The look: calm type on the wall

`reference.png` shows four finished frames. `kit/kit.js` draws this look. These rules win where anything differs.

## Rules

1. **The graphics belong to the room.** They sit on the open wall beside the speaker, where the hand points if there is one. Never a full-screen slide, never a new background.
2. **The word brings them in, or the hand.** With no hand, a graphic starts on its word. With a hand, it starts when the hand arrives, and grows with the hand while it moves. It is never there before, and never catches up afterwards.
3. **Behind the speaker, then under the hand.** Words and diagrams sit on the wall, so the speaker passes in front of them. Bars and glass cards may cross the speaker, but the hand stays on top.
4. **White, plus one warm orange** for the one thing that matters in each graphic.
5. **Few words, big.** One word a card, three bars at most. Words 86 px or more on a 1920x1080 frame; 72 in a list of four or five; only labels may be smaller, 54 px.
6. **Calm.** Things ease in, settle once and stop. No shaking, no zooms, no flashes, no 3D blocks.

## Values

| Use | Value |
| --- | --- |
| Font | Manrope, weight 800; thin letters in `words` start at 230 |
| White, orange | `#FFFFFF`, `#FFB257` |
| Room while graphics are up | 36% darker, warm, up to 50% on a bright wall; bright again between scenes; the speaker keeps full brightness |
| Open wall | `wall` in `plan.json`, measured for each video; x 985 to 1880 in the picture |
| Cards | clear glass that bends the wall at its edge, 184 px high, 62 px corners |
| Leaving | fades in 0.35 s, finished before the next graphic arrives |

## Checklist

- [ ] Nothing is on screen before the hand or the word
- [ ] The longest bar touches the fingertip until the sweep ends; crossing the face for a second is fine
- [ ] The hand is in front of every bar and card
- [ ] No word is hidden behind the head
- [ ] One orange idea in each graphic
- [ ] Every word can be read at phone width
