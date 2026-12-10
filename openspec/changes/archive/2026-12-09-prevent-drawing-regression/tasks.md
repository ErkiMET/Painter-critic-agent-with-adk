# Tasks

## 1. Canvas snapshot

- [x] 1.1 Add `snapshot(session_id)` and `restore(session_id) -> bool` to `painter_critic/canvas.py` (one slot per session, copy not reference); verify new tests in `tests/test_canvas.py` pass: restore undoes a drawn rectangle, restore without snapshot leaves the canvas unchanged (`uv run --with pytest pytest`)

## 2. Agents

- [x] 2.1 In `painter_critic/agent.py`: Painter `before_agent_callback` seeds the round and takes the snapshot; verify with a test or REPL that after the callback the snapshot equals the canvas
- [x] 2.2 Add a Critic-only `before_model_callback` that injects labeled BEFORE (snapshot) and AFTER (current canvas) images on the first model call; verify in `adk web` that the Critic's request shows two image parts
- [x] 2.3 Add `revert_round` tool (calls `canvas.restore`, returns text, does not set a route) to the Critic's tools; verify a stubbed call restores the canvas and the workflow continues to `next_round`

## 3. Prompts

- [x] 3.1 Rewrite `CRITIC_INSTRUCTION` in `painter_critic/prompts.py`: improved yes/no, strengths, problems, 1–2 subject-bound next steps, anchored rubric, revert rule, no stop in a reverted round; verify the template still renders with `{round}` and mentions both tools
- [x] 3.2 Update `PAINTER_INSTRUCTION`: max 6 tool calls, only the Critic's next steps, no unrequested elements, don't repeat reverted changes; verify the template still renders with `{round}` and `{critique?}`
- [x] 3.3 Update `README.md` design section (revert tool, before/after images, rubric, why not ADK skills); verify it matches the code

## 4. End-to-end check

- [x] 4.1 Full run in `adk web` (needs VPN); verify the Critic's critiques follow the new format, no next step asks for elements outside the subject, and the final image is not worse than earlier rounds (compare `outputs/round_*.png`). Record observations in `README.md`

## Workflow follow-up

- Archive `add-painter-critic-drawing` first so `openspec/specs/` holds the specs this change modifies, then archive this change.
