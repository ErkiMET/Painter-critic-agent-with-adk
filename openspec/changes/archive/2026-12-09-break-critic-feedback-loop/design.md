# Design

## Context

See proposal.md, "Why". Models only see the canvas through `canvas_png` / `snapshot_png` (`canvas.py`), which also writes the saved round files (`save_round_image`). The BEFORE snapshot is taken in `start_painter_turn`, and the Critic gets BEFORE and AFTER in `inject_before_after`. This callback fires on every model call of the Critic's turn, including the follow-up after `revert_round`.

## Goals / Non-Goals

**Goals:** make the false "sea cuts the tower" perception less likely, and let the Critic notice when its fix changed nothing.

**Non-Goals:** conversation history or compaction for either agent; cycle detection (A→B→A); any stop rule beyond the Critic's score and the 30-round cap (C10).

## Decisions

- **Upscale factor 4 (800x800) with `Image.NEAREST`, only for images sent to models.** Add a model-facing PNG path in `canvas.py`, and keep `canvas_png` at 200px for saved files. Gemma-family encoders work at about 896px, so 800 is close to their native size without padding. NEAREST keeps blocks the same color, so edges stay sharp. *Alternative:* a larger canvas (800x800 for drawing): rejected, because it changes the tool coordinates and the prompts.
- **A no-change round is "canvas pixel-equal to the snapshot", computed once per Critic turn in a `before_agent_callback`.** Count differing pixels against the snapshot. Store the count of changed pixels in `state["changed_pixels"]`; 0 means a no-change round. Computing it in `before_agent_callback`, before `revert_round` can run, means a revert is never counted as a no-change round. `inject_before_after` reads that state to add the notice, so the notice also appears on the follow-up call after a revert. *Alternative:* a yes/no equality check: cheaper, but gives the Critic no size to weigh.
- **The Critic always gets the measured pixel count, not just a no-change notice.** In run 5 the Critic reverted 5 of 6 rounds, calling AFTER "identical" when every round had changed. A number from code overrides that judgment. The Painter's image label states the zoom, because in run 5 it used 800px coordinates (y=250–500), which were clamped to the bottom edge.
- **The notice goes into the Critic's injected user content, not into the instruction template.** It only appears in no-change rounds and stays next to the images it describes.
- **No stagnation stop.** C10 allows only the Critic's stop or the 30-round cap. The notice plus the generic rubric should break the loop, and the cap bounds it otherwise.
- **Drop the subject-specific occlusion cap from the rubric.** In run `16cebc16` it turned one misperception into a permanent score of 6. Keep the generic "broken shapes = 6" anchor.

## Risks / Trade-offs

- [Larger images may cost more vision tokens or be rejected by the Lehmus endpoint] → check the token usage of the first call in a test run. If it is too high, fall back to factor 3 (600px).
- [Upscaling and the notice may not fix the misperception] → the 30-round cap bounds the run.
- [The Painter changes pixels without any real effect, e.g. alternating between two states] → not detected (non-goal). The 30-round cap still applies.
