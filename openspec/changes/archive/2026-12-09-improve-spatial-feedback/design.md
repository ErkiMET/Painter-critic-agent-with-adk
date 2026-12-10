# Design

## Context

All drawing goes through `_draw` in `canvas.py`, and every model image goes through `_png(img, scale)`. Saved round files use `canvas_png(sid)` with scale 1. `changed_pixels` already compares the canvas to the round snapshot. The Painter and Critic image labels are built in `agent.py` (`inject_canvas`, `inject_before_after`).

## Goals / Non-Goals

**Goals:** both agents can name canvas positions accurately; the Painter notices a no-op call within the same turn; the main object looks like one shape, not a stack of blocks.

**Non-Goals:** a region-inspection tool for the Critic; any new stop rule (C10); subject-specific prompt text; changes to saved PNGs or tool coordinates.

## Decisions

- **Pixel count in `_draw`: copy the canvas before painting, then count the differing pixels.** Every tool reports the count with no per-tool code. Reuse the comparison from `changed_pixels` by factoring it into a small `_diff(a, b)` helper. At 40,000 pixels this costs a few milliseconds per call. *Alternative:* `ImageChops.difference` + histogram: faster, but more code for no visible gain.
- **0 changed pixels gets its own wording:** "0 pixels changed: that area already had this color. Check the ruler and the image for where the target really is." This text, not just a number, is what the Painter needs to act on a miss.
- **Ruler in a margin, only when `scale > 1`.** `_png` pastes the upscaled canvas into a larger white image with a margin of about 40px on the top and left, then draws ticks and labels (0, 20, ... 180) at canvas coordinates times `scale`, using `ImageFont.load_default(size=...)` in dark grey. Saved files (scale 1) take the old path unchanged. *Alternative:* a grid drawn over the canvas: rejected, because the Critic would report grid lines as stray marks.
- **Labels mention the ruler.** The Painter and Critic image labels say that the ruler numbers are canvas coordinates (0-199), and the Critic's instruction asks it to read positions off the ruler when naming coordinates.
- **Generic shape advice in the Painter instruction:** draw each object as one outline shape (a polygon for a tapered tower, for example), then details on top. Keep it out of the rubric, since a subject-specific rubric rule caused the run-4 loop.

## Risks / Trade-offs

- [The labels add tokens, and the model may still misread the position] → the 0-pixel tool result is the fallback that makes a miss visible either way.
- [`load_default(size=...)` needs Pillow ≥ 10.1 with FreeType] → check the installed Pillow; if it lacks FreeType, use the default bitmap font, which is small but readable at this margin.
- [The Painter may still miss a mark after seeing a 0] → bounded by the 30-round cap. Record in the observations if it happens.
