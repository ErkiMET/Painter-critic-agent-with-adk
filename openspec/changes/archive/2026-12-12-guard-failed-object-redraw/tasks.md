# Tasks

## Wave 1: Shared Contracts

- [x] 1.1 Define and document `mark_failed(session_id: str, name: str) -> None` contract in `painter_critic/canvas.py` (preconditions for blank/non-string names, no-op once drawn, per-session isolation, reset on `snapshot`/`restore`) and `guard_failed_draw` callback signature in `painter_critic/agent.py`; verify signatures match `design.md` and import cleanly (`uv run python -c "import painter_critic.canvas, painter_critic.agent"`).

## Wave 2: Parallel Implementation

- [x] 2.1 Implement per-round `_failed` lock tracking in `painter_critic/canvas.py` (`mark_failed`, lock check in `_draw`, early validation error marking in `draw_polygon`/`draw_polyline`/`draw_gradient`, lock clearing in `snapshot`/`restore`/`delete_object`) and add unit tests in `tests/test_canvas.py` covering existing object lock, new object lock, other objects unaffected, next-round/restore reset, detail failure after valid base, `delete_object` interaction, session isolation, and blank/non-string names; verify `uv run --with pytest pytest tests/test_canvas.py -q` passes [owns: painter_critic/canvas.py, tests/test_canvas.py].
- [x] 2.2 Implement `guard_failed_draw` and wire it as `after_tool_callback` on `painter` in `painter_critic/agent.py` (handling ADK `{"error": ...}` dicts and `"Error:"` strings on drawing tools while ignoring `delete_object`, successful responses, and missing/blank names) and add unit tests in `tests/test_agent.py` reproducing the Run 14 round 20 missing-`color` failure and callback edge cases; verify `uv run --with pytest pytest tests/test_agent.py -q` passes [owns: painter_critic/agent.py, tests/test_agent.py].

## Wave 3: Integration & Verification

- [x] 3.1 Run the full test suite (`uv run --with pytest pytest -q`) and strict OpenSpec validation (`openspec validate guard-failed-object-redraw --strict`), audit public contract docstrings and naming against `design.md`, and confirm no unrelated files were modified.

## Workflow follow-up

- Hold review checkpoint (diff review), archive `guard-failed-object-redraw`, and open PR after local checks pass.
