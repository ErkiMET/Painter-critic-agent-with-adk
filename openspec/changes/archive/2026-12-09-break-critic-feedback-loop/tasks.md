# Tasks

## 1. Sharp model images

- [x] 1.1 In `painter_critic/canvas.py`, add model-facing PNGs of the canvas and the snapshot, upscaled 4x with `Image.NEAREST`. Keep `canvas_png` at 200px for saved files. Verify: in `tests/test_canvas.py`, a test checks that the model PNG is 800x800 and that its set of colors equals the canvas's (`uv run --with pytest pytest`)
- [x] 1.2 In `painter_critic/agent.py`, switch `inject_canvas` and `inject_before_after` to the model PNGs. Verify: `test_critic_gets_before_and_after_images` (updated) checks that the injected images are 800x800, and a new test checks that the saved `round_NNN.png` is still 200x200

## 2. No-change notice

- [x] 2.1 In `canvas.py`, add a check for whether the canvas is pixel-equal to the snapshot. In `agent.py`, add a Critic `before_agent_callback` that sets `state["unchanged"]`. Verify: tests cover equal → True, changed → False, and a revert during the Critic's turn does not change the flag
- [x] 2.2 In `inject_before_after`, add the no-change notice text when `state["unchanged"]` is true. Verify: one test checks that the notice is present in a no-change round, and another checks that it is absent after a visible change
- [x] 2.3 Update the README section on the Critic's input with the upscaling and the notice. Verify it matches the code

- [x] 2.4 Always tell the Critic the measured pixel difference (`state["changed_pixels"]`), and label the Painter's image with the zoom and the 0-199 coordinates (run 5: false reverts, 800px coordinates). Verify: tests check the count (441 for a 21x21 rectangle, 0 after white on white) and the text sent to the Critic

## 3. Rubric and stop wording

- [x] 3.1 Remove the lighthouse-specific "cut through = 6 or lower" sentence from the `CRITIC_INSTRUCTION` rubric, and update the README stop-rule text and the `enforce-critic-stop-rule` spec delta to match. Verify: `grep -n "6 or lower" painter_critic/prompts.py` finds nothing, and the tests pass
- [x] 3.2 In `README.md`, explain how the stop meets C10: the Critic decides by writing `Score: N/10`, and code only applies the threshold, because the model once called a stop tool at 6/10. Fix line 3, which still says the Critic "decides when the drawing is done", so it describes the score line. Verify the README never mentions a stop tool and matches `next_round` in `agent.py`

## 4. End-to-end check

- [x] 4.1 Full run in `adk web` (needs VPN). Verify that the Lehmus endpoint accepts the 800px images (record vision token usage), that the run ends on a passing score or at round 30, and that no run of more than 2 identical round images appears. Record observations in `README.md`. Result (run 7): 800px accepted (~1,100 prompt tokens per Critic call), ended at round 30; the identical-image check failed (rounds 23–27 unchanged), recorded in README

## Workflow follow-up

- Archive `add-painter-critic-drawing`, `prevent-drawing-regression` and `enforce-critic-stop-rule` first, so `openspec/specs/painter-critic-loop` and `drawing-canvas` exist before this change is archived.
