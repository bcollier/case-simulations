# How the demo video was made

The Fog Line's 2:18 demo video (the trailer) was built by Claude Code with one script, [`scripts/make_demo.py`](../scripts/make_demo.py). Nothing was recorded by hand, and nothing was edited in a video editor. A script drives Chrome through the game, captures frames, and assembles the clips with transitions and a soundtrack. This page explains each step, the tools involved, what went wrong along the way, and how to rebuild the video.

The voiceover script that goes with the video is kept outside the repository with the video file.

## The result

| Time | Section | Recorded on |
|---|---|---|
| 0:00 | Title card over the foggy-bridge photo | Rendered HTML |
| 0:03 | Slides: learning objectives, the Prediction Machines framework, "move along the curve, or pay to move the curve" | Rendered HTML |
| 0:25 | Title screen: a student types a class code | Local server |
| 0:30 | Ingrid's narrated introduction (her voice) | Local server |
| 0:42 | Practice round with Sam (his voice), two celebrations with the jingle | Local server |
| 1:09 | Interview with Yuki, notes beside the chat (her voice) | Live site |
| 1:33 | Judging a claim in the briefing folder | Live site |
| 1:42 | Planning Q1, then the quarter's results | Live site |
| 1:55 | The city's audit and the board debrief | Live site |
| 2:01 | The board's follow-up question | Live site |
| 2:07 | The completion certificate | Live site |
| 2:14 | Closing card | Rendered HTML |

## Tools

| Tool | What it did |
|---|---|
| [Claude Code](https://claude.com/claude-code) | Planned the video, wrote and ran every script, checked every clip by looking at frames, and fixed what was wrong |
| [Playwright](https://playwright.dev/python/) (Python, async) driving the installed Google Chrome, off screen | Clicked, typed and dragged through the game like a student would |
| Chrome DevTools Protocol `Page.startScreencast` | Captured full-HD JPEG frames whenever the page changed (about 50 a second while things move) |
| An overlay injected into the page | A visible cursor that glides to each click with a red ripple, and short captions in the top-right corner |
| FastAPI game server, run locally | The beginning of the game (no AI needed), with a fresh class code for each take |
| The live game on Vercel, with test runs | The middle and end, so the interviews and the board are real Claude replies |
| ElevenLabs (through the game) | Ingrid's and Sam's recorded narration, and Yuki's spoken reply |
| ffmpeg (the copy bundled in the `imageio-ffmpeg` Python package; nothing installed system-wide) | Encoding, speed changes, transitions, the title-card push-in, and the audio mix |
| Python's `wave` module | Recreated the game's celebration jingle as a sound file |

## Step by step

### 1. Plan the story

The brief was the beginning, middle and end of a game in about 90 seconds of play, with strong transitions. A follow-up request added opening slides on the learning objectives. Each section became one clip function in the script, so any clip can be re-recorded on its own.

### 2. Build the opening slides from the game's own content

The design docs' images still used the game's earlier wording ("phantom brakes", "missed pedestrians"), so the slides were rebuilt as HTML in the game's current terms and Tepper colors:

- **Learning objectives:** the five objectives from [GAME_DESIGN.md](../GAME_DESIGN.md), each a card with its measurable verb.
- **The framework:** data, prediction, judgment, action and outcome, each with the lever that changes it.
- **The curve:** drawn as SVG directly from `fogline/engine.py`. It plots checks per fog night against recall for cameras, radar and lidar, with the 95% line and what four operators can clear. It uses the same model the game runs on.

Each slide animates in (staggered fade-ups, curves that draw themselves), and the recorder captures the animation.

### 3. Drive the game and capture frames

For each clip, the script opens the page in an off-screen Chrome, injects the cursor and caption overlay, starts the screencast, and plays the student's part:

- **Title:** request a fresh class code from the local server's admin API, type it, start.
- **Intro:** restart Ingrid's first scene so her voice can be lined up, and let it play to the end.
- **Practice:** jump Sam's guided tour to the "your turn" step. The script works out where 95% recall falls and drags the slider there, which triggers a celebration. It then adds exactly as many operators as needed to stop the stalls, which triggers a second one.
- **Interview:** open Yuki with the notes pane showing, type a question with a stated purpose, and send it.
- **Claim:** rate the briefing folder's last claim, give a reason, and read the advisor's verdict.
- **Decision:** drag the cautiousness slider, add operators, pick radar and replay review, write the note to the board, and run Q1.
- **Ending:** quarters 2 to 4 are played through the game's API off camera, using the cheat sheet's winning plan. Then the city's audit and the board debrief are recorded, and the student types an answer.
- **Certificate:** the test run's placeholder name is shown as "Demo Student".

While the AI is thinking, capture pauses, so the video cuts straight from the question to the answer.

### 4. Log when each voice starts

While a clip records, a watcher polls the page every 80 milliseconds and writes down when each sound starts:

- the intro scene that's showing
- Sam's current tour step
- each celebration (the game's jingle function was wrapped so it could be counted)

These timestamps are saved next to the frames, so the soundtrack can be placed exactly.

### 5. Edit

1. **Resample** each clip to exactly 30 frames a second, holding the latest captured frame at each moment.
2. **Set the speed** of each clip. Typing and waiting are sped up (the decision screen plays at 2×). Clips with voices play at normal speed.
3. **Make the title and closing cards:** render HTML at 1920×1080 with the bridge photo, and add a slow push-in.
4. **Join everything** with ffmpeg `xfade` transitions: fades, slides, a circle reveal and fades through black, each 0.6 seconds.
5. **Build the soundtrack:**
   - place each recorded voice and jingle at its logged moment
   - trim each one where the next begins, with a short fade
   - mix them and attach the mix to the video

### 6. Check by looking

After every build, Claude pulled frames out of the finished video into a single contact-sheet image and checked each one: whether captions overlapped anything, whether the slider had moved, whether the celebration fired, and whether the board's reply was on screen. It also measured the soundtrack's loudness by section to confirm that the voices sat where they should and that the rest stayed silent for the voiceover.

### 7. Write the voiceover

The voiceover is timed to the video's sections. It leaves quiet gaps while Ingrid, Sam and Yuki speak. It was rewritten once, after the first draft read like AI (lists of three, clipped sentences), into plain spoken English.

## What went wrong, and the fixes

| Problem | Fix |
|---|---|
| The live site's security policy blocked the recorder's "wait until this appears" checks | The off-screen browser bypasses the page's script policy (only for the recording) |
| A class code always resumes its student's game, so a second take reopened the first take | Each take picks a fresh code |
| The script dragged the slider while Sam was still explaining, so it stopped at 90% and nothing was celebrated | The practice clip now follows Sam's tour step by step |
| The board's quarter note needed a main move and an AI stage before Q1 would run | The script fills in both, plus the note |
| The board's reply arrived after the clip stopped capturing, because a still page sends no frames | Resuming now nudges the cursor by a pixel to force a fresh frame. A short follow-up clip shows the board's saved reply. |
| A first ending run "broke a rule" in three quarters, because shortcut thresholds sat just under 95% | The ending was replayed on a fresh test run, using the game's own permit threshold minus a small margin. That run got the all-weather permit. |
| Every clip came out up to twice as long, which cut scenes off halfway and would have put voices out of sync | ffmpeg rounds each single-image frame up to 1/25 of a second, so frames arriving 50 a second were stretched. Clips are now resampled to an exact 30 fps sequence before encoding. |
| The celebration jingle has no sound file (the game synthesizes it) | It was recreated as a WAV file from the same four notes and envelope as `celebrate.js` |
| Yuki's reply was silent (the interview was recorded in Type mode), and that game had since finished | The spoken version of her exact on-screen reply was fetched from the live game. It was cut at a natural pause after two sentences and placed on the frame where her reply appears. |
| A Google Drive duplicate of a git file (`main (1)`) broke `git pull` | Moved out of the `.git` folder (not deleted) |

## Rebuild it

```bash
# 1. A local server for the beginning (no AI keys needed)
FOG_SQLITE=local/demo.db FOG_ADMIN_KEY=localtest uv run --no-project --with-requirements requirements.txt \
  --with uvicorn uvicorn main:app --port 8770

# 2. Set FOG_DEMO_CLASS_CODE privately to the code for a live test run in the investigation phase.
# Record everything and edit.
FOG_ADMIN_KEY=localtest uv run --no-project --with playwright --with imageio-ffmpeg \
  python scripts/make_demo.py --run <live test run id> --out ~/Downloads/fog-line-demo.mp4

# Re-record only some clips, or just re-edit from the saved frames
... python scripts/make_demo.py --clips slides,title,intro,practice --run <id>
... python scripts/make_demo.py --edit-only
```

Frames, clip timings and logged sound cues are kept in `local/demo-frames/`, which isn't committed. A live run costs a few cents of AI usage: two or three interview replies, the board debrief, and one spoken reply.

## Honest notes

- The interview replies and the board's questions are real replies from the deployed game. They weren't scripted.
- Quarters 2 to 4 were played off camera to keep the video short.
- The certificate shows "Demo Student" in place of the test run's name.
- Typing and waiting are sped up. Moments with voices play at normal speed.
