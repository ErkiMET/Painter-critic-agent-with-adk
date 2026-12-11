# Tasks

## Wave 1: Shared Contracts (`painter_critic/canvas.py`, `tests/test_canvas.py`)

- [x] 1.1 Add failing tests for `draw_gradient` (top/bottom/mid rows, zero-height box, invalid `bottom_color` leaves canvas unchanged, `object_list` bbox without `TypeError`); implement `draw_gradient(name, x1, y1, x2, y2, top_color, bottom_color, tool_context)`; verify `pytest tests/test_canvas.py -q` passes
- [x] 1.2 Add failing tests for `draw_polyline` (V-gull in one call, clamped points, fewer than 2 points or odd count rejected); implement `draw_polyline(name, points, color, width, tool_context)`; verify `pytest tests/test_canvas.py -q` passes
- [x] 1.3 Add both tools to `DRAWING_TOOLS` (order in design.md); verify the existing clipping tests still pass and a test asserts both names are in `DRAWING_TOOLS`

## Wave 2: Parallel Implementation

- [x] 2.1 [owns: painter_critic/prompts.py, tests/test_agent.py] Add failing tests: Painter has both tools; instruction says 16 calls in round 1 and 10 later, sky before sun before sea, and the one-name-per-part rule; Critic instruction caps flat shapes below 8. Then update `PAINTER_INSTRUCTION` and `CRITIC_INSTRUCTION`; verify `pytest tests/test_agent.py -q` passes
- [x] 2.2 [owns: README.md] Update Tools, Critic-strictness and Observations sections for the new tools, the naming rule and the new budgets; verify by reading README.md

## Wave 3: Integration & Verification

- [x] 3.1 Run the full suite `pytest -q`; all pass
- [x] 3.2 `python -c "import painter_critic.canvas as c; print([t.__name__ for t in c.DRAWING_TOOLS])"` lists 8 tools (needs `LEHMUS_API_KEY` only for `agent.py`, not `canvas.py`)
- [ ] 3.3 (User, on VPN) Run one drawing in `uv run adk web`, export `outputs/conversation_log.json`, and check the rounds show gradients, a half-sun on the horizon, shaded rocks, a capped tower and two V gulls
