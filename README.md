# Painter–Critic drawing agents (Google ADK)

Two Gemma 4 31B agents (via Lehmus) take turns improving a 200×200 drawing. The **Painter** draws with tools. The **Critic** looks at the rendered image, writes a critique and ends it with `Score: N/10`; that score line is its decision on whether the drawing is done. The round loop is an ADK `Workflow` graph: the agents make every decision, and code only applies the Critic's verdict.

## Setup

Needs Python ≥ 3.11 and [uv](https://docs.astral.sh/uv/). Lehmus is reachable only from the university network or VPN.

```bash
uv sync
cp painter_critic/.env.example painter_critic/.env   # then put your key in LEHMUS_API_KEY
```

Without uv: `python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt`, then use `adk ...` instead of `uv run adk ...`.

`.env` is git-ignored; never commit the key. If the key is missing, loading the agent fails with `LEHMUS_API_KEY is not set`.

## Run

```bash
uv run adk web
```

1. Open http://localhost:8000 and pick **painter_critic**.
2. Send one message (for example `start`). The rounds then run on their own until the Critic's score passes or round 30 ends.
3. While it runs, the web UI shows:
   - **Events**: each Painter tool call and result, and each critique
   - **State**: `round`, `critique` and `changed_pixels`
   - **Trace**: model requests, including the injected canvas image
   - **Artifacts**: `round_NNN.png`
4. Round images are also written to `outputs/round_001.png`, `outputs/round_002.png`, and so on. Move them into an `outputs/runN/` folder before the next run, which overwrites them.
5. When the run ends, click **Export session** and save the file as `outputs/conversation_log.json`. Sessions live in memory, so export before stopping the server.

Terminal alternative: `uv run adk run painter_critic`. It has no export button.

Tests for the canvas tools: `uv run --with pytest pytest -q`.

## Subject

Set in `painter_critic/prompts.py`:

> a red-and-white lighthouse on a rocky shore at sunset, with an orange sky, a dark blue sea and two small seagulls. Layout: the lighthouse stands in the left third on a dark grey mound of rocks that fills the lower left corner; the horizon runs across the middle; the dark blue sea fills the rest of the lower half down to the bottom right; a half sun sits on the horizon on the right of the orange sky; the tower has red and white bands and a dark lantern cap on top; the two seagulls are small V shapes in the upper right

The layout part was added after run 10 (see Observations); runs 1–10 used only the first sentence.

## Design

**Approach & design pattern (why `Workflow`).** The system uses an iterative **Generator–Critic (refinement loop)** pattern with two distinct `LlmAgent` roles:
- **Painter** (`painter`): sees the current canvas image (plus the named object list from round 2 onward) and the Critic's latest feedback, then calls drawing tools to create or refine the 200×200 PNG.
- **Critic** (`critic`): receives both the BEFORE and AFTER rendered images each round, evaluates visual progress against a structured rubric (element counts, strengths, problems, 1–2 concrete next steps, and `Score: N/10`), and can call `revert_round` if a round degraded the image.

```
START -> painter -> critic -> next_round --"end" (score >= 8 or round 30)--> done
            ^                         |
            '-------"continue"--------'
```

| File | Role |
|------|------|
| `painter_critic/agent.py` | Model, both `LlmAgent`s, callbacks, `revert_round`, `next_round` / `done` nodes, the `Workflow` (`root_agent`) |
| `painter_critic/canvas.py` | Per-session Pillow canvas and the 8 drawing tools |
| `painter_critic/prompts.py` | Subject prompt and agent instructions |

**Why ADK `Workflow` instead of `LoopAgent` or a Python loop.** Rounds are orchestrated entirely by ADK's native `Workflow` graph (no manual Python `for` loop). `Workflow` was chosen over `LoopAgent` because `LoopAgent` is deprecated in ADK 2.14.1, and `Workflow` gives explicit conditional routing via `next_round`. ADK's built-in `exit_loop` tool works by setting `escalate`, which only `LoopAgent` listens for, so inside a `Workflow` it does nothing. An earlier `stop_drawing` tool (setting `route = "stop"`) was dropped because the model called it at 6/10, ignoring the rubric. Now `next_round` reads the Critic's `Score: N/10` line and routes to `done` or back to `painter`, enforcing the 30-round cap.

This still meets the rule "stop when the Critic says stop, or after 30 rounds": the Critic's stop signal is its `Score: N/10` line, and its instruction tells it that 8 or more ends the run. Code only reads that verdict and applies the threshold the instruction already states (round ≥ 3, score ≥ 8, no revert). It never stops a run the Critic scored below 8, apart from the 30-round cap.

**Vision.** A `before_model_callback` attaches the canvas as an inline PNG, which LiteLLM sends as an OpenAI `image_url`. The Painter gets the current canvas on the first model call of its turn (plus the named object list with bounding boxes once objects exist, so it keeps names and alignments consistent across rounds); follow-up calls after a tool result skip it to save vision tokens. The Critic gets two labeled images on every call: BEFORE (the canvas at the start of this round's Painter turn) and AFTER (the canvas now), so it can see whether the round made things better or worse.

Images sent to the models are upscaled 4× to 800×800 with nearest-neighbour scaling (`MODEL_SCALE`). In run 4 the 200×200 image was blurred by the model's own resize, and the Critic kept seeing the sea "cut through" a tower that was intact. They also get a coordinate ruler in a 40px margin (labeled ticks every 20 canvas pixels, never drawn over the canvas): in run 7 the Critic put a stray mark 4–6 pixels off, and the Painter painted the empty spot for 5 rounds. The canvas, the tool coordinates and the saved PNGs stay 200×200. The Painter's image label says it is zoomed and that coordinates are still 0–199; without it, the Painter in run 5 used 800px coordinates. The Critic is also told how many pixels AFTER differs from BEFORE, measured by code, because in run 5 it reverted rounds it wrongly called identical. If the count is 0, it gets a note instead: its last fix had no visible effect, so the problem it reported is probably not there.

**Revert.** The canvas is snapshotted when the Painter's turn starts. If AFTER is worse than BEFORE, the Critic calls `revert_round`, which restores the snapshot; the loop then continues normally. The round's `round_NNN.png` stays as a record of the reverted attempt. The Critic must revert *before* writing its critique: `output_key` saves only the final text of a turn, and text sent alongside a tool call is not final.

**Why the Critic is strict.** In the first run the picture got worse each round while the score rose (6, 7, 8.5). The Critic had to give 2–4 next steps every round, so it invented extras (light beam, sun reflection), and it only saw the current image. Now it scores against an anchored rubric (8 = all subject elements, clean shapes, no stray or extra marks), gives 1–2 next steps that only fix listed problems, and may not ask for elements the subject doesn't mention. The Painter makes at most 16 tool calls in round 1 and 10 in later rounds, and only the requested fixes. Since runs 11–12 looked like flat box diagrams, the rubric also caps flat rendering at 7: a flat solid sky or sea, rocks as one slab, a whole sun floating above the horizon, or stick gulls. This guidance lives in the instructions, not in ADK skills: both agents need it on every turn, and skills are loaded on demand.

**Context.** Both agents use `include_contents="none"`. Each turn's prompt is built from state: `{round}`, the Critic's latest `{critique}` (through `output_key`) and the one current image. This avoids carrying 30 rounds of history.

**Tools.** The tools are `draw_gradient`, `draw_rectangle`, `draw_ellipse`, `draw_line`, `draw_polyline`, `draw_polygon`, `fill_background` and `delete_object`.
- `draw_gradient` fills a box with a vertical gradient (a sunset sky or sea in one call); `draw_polyline` draws connected segments (one V gull per call). With 6 calls, round 1 of run 12 could not finish the scene.
- Every shape belongs to a named object (`sky`, `tower`, `gull_1`). The canvas is re-rendered from the ordered object list, so redrawing an object replaces it instead of leaving old pieces behind (run 8 ended with 4 gulls and a shaved tower from such leftovers). Later shapes of an object are clipped to its first filled shape, and the Critic gets the object list to count elements.
- Each one changes many pixels per call, so a picture takes a few calls, not thousands.
- They have plain typed arguments, so ADK builds the schema from the signature and docstring.
- Coordinates are clamped to 0–199, and colors can be hex or names.
- Errors come back as text, so the model can retry instead of crashing the run.
- Every result says how many pixels changed. A 0 says the area already had that color, so the Painter can see a miss in the same turn.
- The Painter is told to draw each object as one outline shape (e.g. a tapered polygon) with details on top, not stacked rectangles; in run 7 the Critic kept calling the tower "a stack of blocks".
- One name per visual part: only details inside an object's first shape share its name (for example, wide red stripes drawn under `tower` are clipped cleanly to the tapered sides). In run 12 the lantern cap was drawn under `tower` and clipped to a 1px line, so parts that stick out (`lantern`, `cap`, extra boulders) get their own names.
- Round 1 is drawn back to front: sky, sun (centered on the horizon), sea, rocks, tower, lantern, cap, gulls. Drawing the sea after the sun cuts the sun into a half sun on the horizon.

**Stop rule.** The Critic ends every critique with `Score: N/10`. `next_round` takes the last such line and ends the run only from round 3 onward, with a score of 8 or more, and not in a round the Critic reverted (`revert_round` records `reverted_round`). A missing score means the run continues. To fix an overlap, next steps must redraw the front object instead of painting background over it.

**Logging.** There is no logging code. The web UI's Export session gives the full event log: authors, texts, tool calls and results, and state deltas.

## Observations

- **Run 1** (`outputs/run1/`, original prompts): round 1 was the best image. The Critic asked for extras the subject never mentioned (light beam, sun reflection, foam), and the Painter added them as clumsy shapes. The score still rose 6 → 7 → 8.5 and the Critic stopped at round 3 on the worst picture.
- **Run 2** (`outputs/run2/`, strict Critic + revert): no invented extras, honest scores (4–7), and 3 reverts of rounds that broke the lighthouse. The Painter redrew the tower over the old one, leaving fragments (rounds 7–10). The run hung at round 11 because the Critic kept calling `stop_drawing`; fixed by ending its turn on the stop call (`skip_summarization`).
- **Run 3** (images overwritten by run 4; plus a Painter rule to paint over old shapes before moving them): every round improved the picture (seagulls, lantern cap, cleaner seagulls) and nothing degraded. The Critic stopped at round 4 with 8/10.
- **Run 4** (`outputs/run4/`, score stop in code + a rubric line "main object cut through = 6 or lower"): stuck at 6/10 for 18 rounds. From about round 8 the Critic kept reporting that the sea cut through the tower's white stripe, but the pixels show a clean tower. The Painter painted white over white, so rounds 13, 14 and 17 are byte-identical. Fixes: the subject-specific rubric line was removed, model images were upscaled, and the Critic now gets the no-change note.
- **Run 5** (`outputs/run5/`, 800px model images, stopped at round 7): every score 4/10, and the Critic reverted 5 of 6 rounds, calling AFTER "identical" although every round changed pixels. The Painter sometimes used 800px coordinates (y=250–500). Fixes: the Painter's image label states the zoom, and the Critic gets the measured pixel difference.
- **Run 6** (`outputs/run6/`, zoom label + measured pixel count, stopped at round 5 to start run 7 in the web UI): scores 6, 6, 7, 6. The Painter stayed in 0–199.
- **Run 7** (`outputs/run7/`): ran to the 30-round cap, scores 4–7 (mostly 6), about 6 reverts. With the measured count there were no false "identical" reverts. The Lehmus endpoint accepted the 800px images: a Critic call with two images used about 1,100 prompt tokens, a Painter call about 1,700. But rounds 23–27 changed 0 pixels in a row: the Critic got the no-change note each time and still asked for the same fix. The lighthouse ended cleaner but with a too-wide base and a stray mark in the sky.
- **Run 8** (`outputs/run8/`, log in `outputs/conversation_log.json`; ruler, pixel counts in tool results, one-outline-shape rule): the Critic stopped at round 10 with 8/10. Scores 4, 5, 6, 6, 6, 6, 7, 5, 6, 8; no reverts, no tool call that changed 0 pixels, no round without changes. The Painter drew the tower as a tapered polygon with stripes. The ruler did not raise the Critic's prompt tokens (about 1,100–1,150 per call). The rocks became a thin grey strip in the sea rather than a shore, which the Critic accepted.
- **Run 9** (`outputs/run9/`, object list canvas; no log exported): stopped at round 3, the earliest allowed. No leftovers and exactly 2 gulls, but round 3 had a wide, stubby tower on a flat grey slab and looked worse than round 1.
- **Run 10** (`outputs/run10/`, `adk run --save_session`): ran 25 rounds with scores 6, 6, 6, 6, 7, 6, 6, 6, 6, 7, 6, 6, 6, 6, 6, 4, 6, 6, 6, 6, 6, 6, 6, 6, 10; no reverts, no leftovers, 2 gulls throughout. With a one-sentence subject the Critic chose a new composition most rounds: the rocks became a flat slab and the tower grew down to the bottom edge before being cut back. It then jumped from 6 to 10 although its previous critique still listed "the rocks are a flat gray block rather than a shore" and the Painter had only darkened them. Fixes: the subject now describes the layout, and a score of 8 or more now requires "Problems: none".
- **Runs 11–12** (`run11/`, `run12/`, ADK `Workflow` + object list): clean orchestration and no leftover fragments, but flat images: solid orange and blue boxes, a sun floating in front of the horizon (`run11/round_019.png`), and in run 12 a lantern cap clipped away under `tower` (`round_007.png`). Fixes: `draw_gradient` and `draw_polyline`, 16/10 tool calls, back-to-front order, one name per part (separate `lantern` and `cap`), object list shown to the Painter from round 2 onward, and the flat-rendering cap in the rubric.
- **Run 13** (ADK session artifacts; first run with gradients, polylines, 16/10 tool calls, and the updated rubric): stopped at round 10 with `Score: 8/10` (scores `7, 6, 7, 7, 7, 7, 7, 7, 7, 8`; 1 revert in round 6). Round 1 immediately established the full scene with a sunset sky gradient, half sun cleanly cut by the horizon, tapered red-and-white tower, separate lantern and dark cap, layered rocks, and two V-shaped gulls. Rounds 4–9 stalled at 7/10 because the Critic kept calling the subtle sky/sea gradients "flat solid colors" until round 10 increased the gradient contrast (`#ff4500`→`#ffcc00` sky, `#4169e1`→`#000080` sea), which resolved the critique (`Problems: none`) and produced the cleanest result of all runs.
- **Run 14** (`outputs/round_001.png`–`outputs/round_030.png`; same code as run 13): hit the 30-round cap with 9 reverts (rounds 8, 17, 18, 20, 22, 23, 25, 26, 30) and scores stuck at 6–7/10. Rounds 1–10 produced a strong scene (gradients, layered rocks, tapered striped tower, glowing half sun, curved gulls). In round 20, while trying to adjust the tower base, the Painter omitted the required `color` argument on `draw_polygon("tower")`; that call errored, so the following `draw_rectangle("tower")` red stripe became the object's first filled shape and clipped the rest of the tower to a floating 10px red bar. Even after `revert_round`, the same failed redraw pattern recurred in later rounds and left the final image (`round_030.png`) missing the lighthouse shaft.

### Summary: what went well vs. what went wrong

- **What went well:**
  - ADK `Workflow` orchestration, per-round PNG saving, and state-driven context (`include_contents="none"`) ran reliably across 14 full runs up to 30 rounds.
  - Multimodal vision with 4× upscaling, a coordinate ruler, BEFORE/AFTER comparison, and measured pixel deltas eliminated hallucinated "identical round" reverts and out-of-bounds coordinates.
  - Named-object re-rendering, `draw_gradient`, `draw_polyline`, and back-to-front ordering enabled complete, layered scenes in round 1 (runs 13–14) with zero leftover fragments and exact element counts.
  - Run 13 visibly improved from round 1 to round 10 (natural rock layering, stronger sky/sea gradients, refined gulls) and stopped cleanly at `8/10`.
- **What went wrong / remaining weaknesses:**
  - **First-shape clipping fragility (run 14):** if the first shape call for a named object fails validation (e.g. missing `color` on `draw_polygon("tower")`), the next detail call (`draw_rectangle`) becomes the clipping base and destroys the object.
  - **Subtle-change blindness:** Gemma 4 31B still misses low-contrast gradients (stalling run 13 for 6 rounds) and small pixel edits on a 200×200 canvas, leading to repeated zero-progress rounds or reverts.
  - **Run-to-run variance:** identical prompts and tools produced the best result in run 13 (10 rounds, `8/10`) and a degraded 30-round cap in run 14.
