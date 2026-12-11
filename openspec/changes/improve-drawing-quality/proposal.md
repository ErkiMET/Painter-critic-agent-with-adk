# Proposal: Expressive Tools & Layered Illustration Prompts

## Why

Visual inspection of Runs 8, 11, and 12 shows that the ADK `Workflow` and the named-object canvas work (no leftover fragments), but the images look like flat 5-box diagrams:
1. **6-tool-call starvation:** Round 1 cannot finish the base scene (`run12/round_001.png` lacks tower stripes, cap and second gull; one V-gull costs 2 `draw_line` calls).
2. **Names shared by parts that don't fit inside each other:** the lantern cap was drawn under `tower` and clipped to a 1px line (`run12/round_007.png`). The clipping itself is useful (it keeps stripes inside a tapered tower), so the cause is the naming, not the clip.
3. **Flat fills and z-order:** no gradient tool and prompt bans on shading force solid orange/blue/grey rectangles, and drawing `sun` after `sea` leaves it floating in front of the horizon (`run11/round_019.png`).

## What Changes

- **Keep object clipping** in `painter_critic/canvas.py` unchanged.
- **Add `draw_gradient` and `draw_polyline`** to `painter_critic/canvas.py` (`DRAWING_TOOLS`):
  - `draw_gradient(name, x1, y1, x2, y2, top_color, bottom_color)` renders a vertical RGB gradient (1-call sunset sky and sea), compatible with the `object_list` mask render.
  - `draw_polyline(name, points, color, width)` renders connected segments (1-call V/M seagulls, ridges, water highlights).
- **Upgrade `PAINTER_INSTRUCTION` and `CRITIC_INSTRUCTION`** in `painter_critic/prompts.py`:
  - Raise tool-call caps to **14 in Round 1** and **10 later**.
  - Back-to-front Round 1 order (`sky -> sun -> sea -> rocks -> tower -> lantern -> gulls`) so `sea` cuts `sun` into a half-sun.
  - New naming rule: one name per visual part; pieces that stick out past an object's first shape (lantern, cap, extra boulders) get their own name (`lantern`, `rocks_1`, `rocks_2`).
  - Replace the blanket anti-detail ban with subject-appropriate craft (gradients, shaded rock polygons, water reflections); off-subject objects stay banned.
  - Critic rubric: flat blocks (solid sky/sea, one grey slab for rocks, uncut oval sun, stick gulls) cap at 6-7.
- **Docs and tests:** `plan.md` (updated first), `README.md`, new tests in `tests/test_canvas.py` and `tests/test_agent.py`.

## Capabilities

### New Capabilities
- none

### Modified Capabilities
- `drawing-canvas`: add `draw_gradient` and `draw_polyline`.
- `painter-critic-loop`: higher tool-call limits, back-to-front order, one-name-per-part rule, and a visual-polish rubric for scores of 8+.

## Impact

- `plan.md`: updated first.
- `painter_critic/canvas.py`: two new tools, `DRAWING_TOOLS` updated. No change to rendering or clipping.
- `painter_critic/prompts.py`: Painter and Critic instructions.
- `tests/test_canvas.py`, `tests/test_agent.py`: new tests for the tools and prompt rules.
- `README.md`: Tools and Design sections.
- Builds on `object-list-canvas` and `subject-layout-and-strict-score`.
