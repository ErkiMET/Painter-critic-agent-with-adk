# Design: Expressive Tools & Layered Illustration Prompts

## Context

`painter_critic` uses an ADK `Workflow` (`START -> painter -> critic -> next_round -> done`) driving two Gemma 4 31B `LlmAgent`s against an in-memory per-session object-list Pillow canvas (`SIZE = 200`). Runs 11-12 showed clean orchestration and no leftover fragments, but flat images: a 6-call per-turn cap, no gradient or multi-point line primitive, prompts that banned shading, and parts sharing one object name (the lantern cap drawn under `tower` was clipped away).

## Goals & Explicit Non-Goals

### Goals
- Give the Painter two high-leverage primitives (`draw_gradient`, `draw_polyline`).
- Allow a complete Round 1 scene (14 calls) in back-to-front order so the sea cuts the sun into a half-sun; 10 calls in later rounds.
- Stop parts from being clipped away by telling the Painter to give each visual part its own object name.
- Make the Critic rubric require visual polish for 8+, while off-subject objects stay banned.
- Keep `agent.py`, 200x200 saved PNGs, 4x zoom + ruler, `revert_round` and the `Score: N/10` stop logic untouched.

### Non-Goals
- Removing or changing object clipping or `_render_object`.
- New dependencies beyond Pillow; z-order parameters on tools; persistence across restarts.
- Changing `STOP_SCORE`, `MAX_ROUNDS` or the session export.

## Alternatives Considered

1. **Option A (chosen): new tools + prompts, clipping kept.** Smallest code change (~30 LOC in `canvas.py`), fixes each observed cause.
2. **Remove clipping.** Rejected: stripes spilled outside the tower in run 8 before clipping existed; Gemma's coordinates are often a few pixels off. The clipped parts were a naming problem, fixable in the prompt.
3. **Prompt-only tuning, no new tools.** Rejected: sky and sea stay flat, and each gull still costs several `draw_line` calls.
4. **Plain raster canvas.** Rejected: brings back leftover fragments when objects move.

## Detailed Design

### 1. New tools (`painter_critic/canvas.py`)
Both go through the existing `_draw(...)` helper, so naming, the replace-per-round rule, error text and pixel counts work as for the other tools. Neither clips (`clips=False`), so they never clip other shapes and can be a first shape without masking.

- `draw_gradient(name, x1, y1, x2, y2, top_color, bottom_color, tool_context)`:
  - Box from `_box(...)`. Both colors parsed with `ImageColor.getrgb`; an invalid one returns `Error: invalid color '<c>'...` and changes nothing.
  - Painter closure `paint(d, c)`: if `c` is an `int` (the 255 ink used by `object_list` on an `L` mask), fill the box with it; otherwise draw 1px horizontal lines, interpolating RGB over `span = max(1, y2 - y1)`.
  - Because `_draw` currently validates a single `color`, add a small shared helper `_rgb(color)` returning `(rgb, error)`, or validate `bottom_color` in the tool before calling `_draw` with `top_color`.
- `draw_polyline(name, points, color, width, tool_context)`:
  - Needs at least 2 points and an even count, else `Error: points must be a flat list of at least 2 (x, y) pairs...`.
  - Points clamped with `_c`, width clamped to 1-20, drawn with `d.line(pts, fill=c, width=w)`.
- `DRAWING_TOOLS = [draw_gradient, draw_rectangle, draw_ellipse, draw_line, draw_polyline, draw_polygon, fill_background, delete_object]`.

### 2. Prompts (`painter_critic/prompts.py`)
- **Painter:** 14 calls in round 1, 10 later. Round 1 order: `sky` (gradient) -> `sun` (ellipse, drawn before `sea`) -> `sea` (gradient, plus optional reflection lines) -> `rocks_1..3` (overlapping grey polygons) -> `tower` (tapered polygon, then stripes under the same name) -> `lantern` (own name: room + dark cap) -> `gull_1`, `gull_2` (one `draw_polyline` each). Naming rule: one name per visual part; only details inside the first shape share its name. Reminder that redrawing a name replaces it, so draw its base shape and details together.
- **Critic:** keep the format, `Problems: none` for 8+, count check. Add: flat solid sky/sea, one slab for the rocks, an uncut floating sun or single-stick gulls are problems and cap the score at 7. Keep the rubric generic apart from the subject text.

## Trust Boundaries, Security & Error Handling

- Tool arguments from the model are untrusted: coordinates clamp to 0-199, widths clamp to 1-20, bad colors and short or odd point lists return error text and leave the canvas unchanged. A zero-height gradient uses `span = max(1, ...)`, so no division by zero.
- `object_list` renders with an int ink on an `L` image; `draw_gradient` handles that branch so no `TypeError` occurs.
- `LEHMUS_API_KEY` handling and per-session canvas isolation are unchanged.

## Testing & Rollout

- **Hermetic tests (`tests/test_canvas.py`):** gradient (top row, bottom row, mid blend, zero-height box, invalid `bottom_color` unchanged, `object_list` bbox); polyline (V-gull in one call, clamping, too few or odd points rejected); `DRAWING_TOOLS` contains both. Existing clipping tests stay and must still pass.
- **Prompt tests (`tests/test_agent.py`):** Painter has both tools; instruction says 14 / 10 calls, sky before sun before sea, and the one-name-per-part rule; Critic instruction caps flat shapes below 8.
- **Live check (user, on VPN):** one `adk web` run, export the log, inspect the rounds.
- **Compatibility:** existing tools keep their signatures.

## Risks

- Gemma may ignore the naming rule and clip a part again. The tool result already reports `0 pixels changed` for a fully clipped shape. If runs still show it, add a "N pixels clipped" note then.
- 14 calls in round 1 cost more tokens; acceptable at 200x200.
