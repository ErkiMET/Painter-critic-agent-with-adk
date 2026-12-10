# Design

## Context

See proposal.md - Why. The subject is one f-string constant used by both instructions; the stop rule (`next_round`) only reads the Critic's `Score:` line.

## Goals / Non-Goals

**Goals:**
- Give both agents a fixed composition to work toward, so fixes converge instead of reshaping the scene.
- Keep a listed, unfixed visual problem from ending the run.

**Non-Goals:**
- Matching the goal picture's detail (gradients, waves, lit window). Flat shapes are enough.
- Changing tools, the canvas, or the stop threshold.

## Decisions

- **Layout as text, not a reference image.** The goal picture is AI-generated, and the assignment wants every pixel to come from the Painter. A detailed reference would also make a flat 200x200 drawing look like a permanent failure to the Critic. Text keeps the scale right.
- **Score cap in the rubric, not in code.** Code could parse the Problems line and refuse to stop, but that would override the Critic's verdict, which the README argues code never does. A rubric line keeps the Critic the decider; the round-3, score >= 8 and no-revert checks stay unchanged.
- **Subject wording** (`SUBJECT` in `prompts.py`):
  > a red-and-white lighthouse on a rocky shore at sunset, with an orange sky, a dark blue sea and two small seagulls. Layout: the lighthouse stands in the left third on a dark grey mound of rocks that fills the lower left corner; the horizon runs across the middle; the dark blue sea fills the rest of the lower half down to the bottom right; a half sun sits on the horizon on the right of the orange sky; the tower has red and white bands and a dark lantern cap on top; the two seagulls are small V shapes in the upper right.
- **Rubric line:** "A score of 8 or higher requires the line \"Problems: none\". If you list any problem, the score is at most 7. List only problems visible on the canvas, not object names." Run 11 used a softer version ("anything visible caps at 7"); the Critic held 7 for 18 rounds, then gave 8 while listing the sun's shape as a problem. A binary "none" test leaves no room to argue a problem is minor.

## Risks / Trade-offs

- [More elements (sun, lantern cap) make 8 harder; more runs may hit the 30-round cap] -> Accept; a cap run with a faithful picture is a better result than an early stop on a wrong one. Note it in README observations.
- [The Critic may hide problems to give 8] -> The Count line and Problems line still have to be written first; check the next run's log for an empty Problems line on an obviously flawed image.
