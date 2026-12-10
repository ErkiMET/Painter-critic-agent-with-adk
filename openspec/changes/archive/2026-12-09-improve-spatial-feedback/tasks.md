# Tasks

## 1. Pixel count in tool results

- [x] 1.1 In `painter_critic/canvas.py`, add a `_diff(a, b)` pixel-count helper, use it in `changed_pixels`, and in `_draw` copy the canvas before painting and append the count to every success result, with the 0-pixel wording from the design. Verify: tests in `tests/test_canvas.py` check "100 pixels" for a red 10x10 rectangle on white, and the 0-pixel text for orange on orange (`uv run --with pytest pytest -q`)

## 2. Coordinate ruler on model images

- [x] 2.1 In `_png`, when `scale > 1`, paste the upscaled canvas into a white image with a top and left margin and draw labeled ticks every 20 canvas pixels. Verify: a test checks that the image is larger than 800x800, that the canvas area equals the plain NEAREST upscale, and that the scale-1 PNG is still 200x200
- [x] 2.2 In `painter_critic/agent.py`, update the Painter and Critic image labels to say the ruler numbers are canvas coordinates 0-199; in `prompts.py`, ask the Critic to read coordinates off the ruler. Verify: update the image-size assertions in `tests/test_agent.py`, and the tests pass

## 3. Painter shape advice

- [x] 3.1 In `PAINTER_INSTRUCTION`, add the generic one-outline-shape rule and "if a tool reports 0 pixels changed, check the ruler and paint the right area". Verify: `grep -n "lighthouse" painter_critic/prompts.py` shows only the `SUBJECT` line

## 4. Docs and end-to-end check

- [x] 4.1 Update the Vision and Tools sections of `README.md` (ruler, pixel count, shape rule). Verify that they match the code
- [x] 4.2 Full run in `adk web` (needs VPN). Record in the README observations: the scores, any run of 0-pixel rounds, and the Critic's prompt tokens per call (run 7 baseline: about 1,100)
