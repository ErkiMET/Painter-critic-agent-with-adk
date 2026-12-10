# Proposal

## Why

In the last run (session `16cebc16`) the drawing stopped changing from round ~8 to round 19. Each round the Critic reported "the sea cuts through the white stripe at (90,100)-(110,115)", but sampling the pixels showed a clean tower. The Painter painted white over white, so the canvas stayed the same (rounds 13, 14 and 17 are byte-identical) and the Critic repeated the same false problem. The score stayed at 6.

Context is not the cause: both agents already use `include_contents="none"`. There are two causes. The models see a 200x200 image that the vision encoder blurs when it scales it up. And the workflow cannot detect a round that changed nothing.

## What Changes

- Images sent to the models are upscaled with nearest-neighbour scaling, so thin shapes and borders stay sharp. Saved round images and the canvas coordinate system stay 200x200.
- After each Painter turn, the workflow checks whether the canvas is pixel-identical to the BEFORE snapshot (a "no-change round").
- In a no-change round, the Critic is told that the Painter's changes had no visible effect, so the problem it reported last time is probably not on the canvas.
- The Critic rubric drops the lighthouse-specific "cut through = 6 or lower" cap. Combined with the misperception, it held every score at 6 (spec edit in `enforce-critic-stop-rule`).
- No extra stop rule. Assignment constraint C10 only allows the Critic's stop or the 30-round cap. The README states that the Critic's `Score` line is its stop decision.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `drawing-canvas`: adds a requirement that canvas images sent to models are upscaled without blending colors.
- `painter-critic-loop`: adds no-change detection and the Critic notice.

These capabilities are defined in the unarchived changes `add-painter-critic-drawing` and `prevent-drawing-regression`, so this change only adds requirements.

## Impact

- `painter_critic/canvas.py`: a model-facing PNG at a larger scale, and a check for whether the canvas equals the snapshot.
- `painter_critic/agent.py`: the image injection callbacks, a no-change flag in state, and the Critic notice.
- `painter_critic/prompts.py`, `README.md`: the rubric line and the stop-rule wording.
- `tests/`: new tests for upscaling and no-change detection.
- Vision cost per image may change with the larger input. See design.md.
