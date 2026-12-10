# Proposal

## Why

In run 7, rounds 23–27 changed 0 pixels in a row. The Critic placed a real stray mark at (98,45), when it actually spans x=95–105, y=45–49. The Painter painted orange over orange each round and got a plain "Drew ..." back, so neither agent could notice the miss. The score also stayed at 6–7, mainly because the Critic called the tower "a stack of blocks".

## What Changes

- Drawing tools report how many canvas pixels each call changed, and say so plainly when the count is 0 (the area already had that color).
- Images sent to models get a light coordinate ruler: labeled ticks every 20 canvas pixels, in a margin outside the drawing, so neither agent mistakes them for marks on the canvas. Saved PNGs stay clean at 200x200.
- Painter instruction: draw the main object as one outline shape (for example a tapered `draw_polygon` for a tower), then add details such as stripes on top, instead of stacking rectangles. The wording stays generic, not lighthouse-specific.

## Capabilities

### New Capabilities
- None

### Modified Capabilities
- `drawing-canvas`: tool results include the changed-pixel count; model images carry a coordinate ruler.
- `painter-critic-loop`: the Painter is instructed to draw the main object as one outline shape and add details on top.

## Impact

- `painter_critic/canvas.py`: `_draw` (pixel count) and `_png` (ruler margin).
- `painter_critic/agent.py`: the image labels mention the ruler.
- `painter_critic/prompts.py`: Painter instruction.
- `tests/test_canvas.py`, `tests/test_agent.py`, and `README.md`. The Lehmus token use per image grows a little with the margin.
