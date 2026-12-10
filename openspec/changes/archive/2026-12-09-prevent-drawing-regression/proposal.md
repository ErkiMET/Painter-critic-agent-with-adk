# Proposal

## Why

In the first full run the drawing got worse each round: round 1 was the best image and round 3 the worst, yet the Critic scored 6 → 7 → 8.5 and stopped. The Critic must ask for 2–4 next steps every round, so it invents extras the subject never mentions (light beam, sun reflection, foam). It only sees the current image, so it cannot notice a regression. The Painter can only add, never undo.

## What Changes

- Critic sees two images: the canvas before this round's Painter turn and the canvas after it, and must judge whether the round improved the drawing.
- Critic gets a `revert_round` tool that restores the canvas to its state before this round's Painter turn when the round made things worse.
- Critic instruction gets an anchored 1–10 score rubric, penalizes elements not in the subject and broken or misplaced shapes, and asks for 1–2 next steps (was 2–4) that only fix listed problems. **BREAKING** for the critique format: next-step count changes.
- Painter instruction: at most 6 tool calls (was 12), carry out only the Critic's next steps, and never add elements the subject or critique does not ask for. If the last round was reverted, do not repeat the reverted changes.
- Out of scope: ADK skills (guidance is needed on every turn, so it stays in the instructions), automatic score parsing, multi-step undo history.

## Capabilities

### New Capabilities

### Modified Capabilities
- `painter-critic-loop`: Critic compares before/after images, can revert a round, scores against a rubric and gives 1–2 subject-bound next steps; Painter limits itself to the requested fixes.
- `drawing-canvas`: canvas keeps a snapshot from the start of each Painter turn so a round can be reverted.

## Impact

- Code: `painter_critic/prompts.py` (both instructions), `painter_critic/canvas.py` (snapshot + restore), `painter_critic/agent.py` (snapshot callback, two-image injection for the Critic, `revert_round` tool).
- Tests: `tests/test_canvas.py` gains snapshot/restore tests.
- `README.md`: design section mentions the revert mechanism and rubric.
- Depends on `add-painter-critic-drawing` (not archived yet): its specs must be archived to `openspec/specs/` before this change is archived.
