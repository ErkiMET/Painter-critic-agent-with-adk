# Design

## Context

See proposal.md - Why. Current code: both agents share `inject_canvas` (one image), the Painter's `before_agent_callback` is `seed_round`, `after_agent_callback` saves the round PNG, and the Critic's only tool is `stop_drawing`. The canvas lives in `canvas._canvases[session_id]`.

## Goals / Non-Goals

**Goals:**
- The loop can't silently get worse: a bad round is visible to the Critic and can be undone.
- Smallest change: prompt edits plus one snapshot slot per session.

**Non-Goals:**
- ADK skills, multi-level undo, score parsing in code, keeping the best-scoring round automatically.

## Decisions

### D1. Snapshot at the start of the Painter turn

`canvas.snapshot(session_id)` copies the current canvas into `_snapshots[session_id]`; `canvas.restore(session_id)` copies it back. Called from the Painter's `before_agent_callback` (next to `seed_round`). One slot is enough: a revert only ever undoes the current round.
Alternative: snapshot every round to disk and reload `round_NNN.png` → more code, and rounds already reverted would leave stale files to choose from.

### D2. Critic gets before/after images

A Critic-specific `before_model_callback` injects two labeled images: "BEFORE this round" (the snapshot) and "AFTER the Painter's turn" (current canvas). Injected on every Critic call (see D3). The Painter keeps the single-image callback.
Alternative: describe the previous critique only → the model can't see a visual regression from text.

### D3. Revert is a Critic tool, not code

`revert_round(tool_context)` calls `canvas.restore` and returns a short confirmation. The Critic decides (fully agentic, same as `stop_drawing`). It does not change the route; the loop continues to the next round. The Critic calls it *first* and writes its critique in the follow-up model call: `output_key` saves only the final text of the turn (`llm_agent.py:1120`), so text sent alongside the tool call would be lost. That's why the Critic's image callback injects BEFORE/AFTER on every call, not only the first.
Alternative: auto-revert when the parsed score drops → regex on free text, fragile with Gemma's "8.5/10" style.

### D4. Critic rubric and format (prompts.py)

Format: `Improved this round: yes/no + why`, `Strengths`, `Problems`, `Next steps (1-2)`, `Score: N/10`. Anchors, for example: 2 = subject unrecognizable; 4 = main object recognizable, key elements missing; 6 = all subject elements present but some broken/misplaced; 8 = all elements present, clean shapes, no stray or extra marks; 10 = nothing to fix. Rules: penalize elements not in the subject and stray marks; don't reward adding detail; revert if the round made it worse; never stop in a round you revert.

### D5. Painter limits (prompts.py)

Max 6 tool calls; do only the listed next steps; never add elements not in the subject or critique; if the critique says a change was reverted, try a different approach. Round 1 keeps "lay out big shapes back-to-front".

## Risks / Trade-offs

- [Critic over-reverts and the drawing never progresses] → 30-round cap still ends the run; instruction says revert only when clearly worse. Check in the end-to-end run.
- [Two images double the Critic's vision cost] → 200×200 PNGs are small; acceptable.
- [Gemma ignores the rubric and stays lenient] → Rubric anchors are concrete ("no stray marks"); if it still scores 8+ on cluttered images, tighten wording after one run.
- [Snapshot in memory only] → same limit as the canvas itself (existing shortcut comment).
