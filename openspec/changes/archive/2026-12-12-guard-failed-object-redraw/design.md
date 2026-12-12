# Design: Guard Failed Object Redraws

## Context

See `proposal.md` for motivation. In `painter_critic/canvas.py`, `_objects[sid][name]` is cleared and re-initialized on the first *valid* draw for `name` in a round (`name not in _drawn[sid]`), making that first valid shape the object's clipping mask. In installed `google-adk`, `FunctionTool.run_async` checks mandatory/typed parameters before invoking the Python tool function and returns `{"error": ...}` synchronously (without raising an exception), so `canvas.py` never sees omitted-argument failures unless an ADK tool callback notifies it.

## Goals / Non-Goals

**Goals:**
- Catch both ADK-level argument failures (`{"error": ...}`) and `canvas.py` validation failures (`"Error: ..."`) before any follow-up shape for the same object can overwrite its base shape.
- Preserve strict tool JSON schemas (keep required parameters required).
- Keep session state isolated and reset cleanly on round boundaries (`snapshot` / `restore`).

**Non-Goals:**
- Same-round retry recovery after a failed base draw (Painter retries on the next round).
- Rolling back an already-valid base shape when a later *detail* shape fails.
- Changing tool signatures, prompts, or critic logic.

## Decisions

### 1. Failure interception across ADK and `canvas.py`
- **Chosen (Option A):** Add a synchronous `after_tool_callback` on `painter` in `painter_critic/agent.py` that inspects drawing-tool responses (excluding `delete_object`) and calls `mark_failed(session_id, name)` in `painter_critic/canvas.py` whenever ADK returns an error dict (`isinstance(tool_response, dict) and "error" in tool_response`) or a tool returns an `"Error:"` string. Also call `mark_failed` directly on `canvas.py`'s own validation error paths (`_draw`, `draw_polygon`, `draw_polyline`, `draw_gradient`) so direct Python callers and unit tests get identical behavior.
- **Rejected Option B (optional tool args validated inside `canvas.py`):** Weakens the JSON schemas sent to Gemma 4 so required parameters look optional, likely increasing omitted-argument errors.
- **Rejected Option C (single-call object redraw tool):** Larger API and prompt rewrite; nested schemas are harder for Gemma 4 31B.

### 2. Object state and recovery semantics
- **Chosen (Option A):** Track `_failed: dict[str, set[str]]` per session in `painter_critic/canvas.py`. `mark_failed(session_id, name)` normalizes `name` (`name.strip()`) and adds it to `_failed[session_id]` **only if** `name` is non-empty and `name not in _drawn.get(session_id, set())`. At the start of `_draw()` (and early-validated tools after name check), if `name in _failed.get(session_id, set())`, immediately return an error message without mutating `_objects` or `_drawn`. Clear `_failed[session_id]` in `snapshot()` and `restore()`, and discard `name` in `delete_object()`.
- **Rejected Option B (clear lock on next model turn within the same round):** Couples `before_model_callback` to failure state and still allows the Run 14 bug if the model sends a detail call on the next turn without redrawing the base.
- **Rejected Option C (roll back `name` to snapshot on any detail failure too):** Discards valid base + earlier stripes when a later detail call has a typo; unnecessary for the Run 14 clipping bug.

## Contracts & Edge Cases

- **Public helper in `painter_critic/canvas.py`:**
  - `mark_failed(session_id: str, name: str) -> None`
  - Preconditions: `name` may be any value from untrusted tool args; if not a non-blank `str`, no-op.
  - Postcondition: if `name.strip()` has not yet been validly drawn this round (`not in _drawn`), adds it to `_failed[session_id]`. Idempotent.
- **Callback in `painter_critic/agent.py`:**
  - `guard_failed_draw(tool, args, tool_context, tool_response) -> None` (registered as `after_tool_callback` on `painter`).
  - Ignores `delete_object` (a failed delete of a nonexistent object must not lock that name).
  - Ignores non-error responses and missing/non-string/blank `args.get("name")`.
  - Always returns `None` so ADK forwards the original `tool_response` unchanged.
- **Concurrency assumption:** Verified against installed `google-adk`'s `_batch_executor.py` and `FunctionTool.run_async`: batched tool calls run as `asyncio` tasks via `asyncio.gather`, and `FunctionTool.run_async` returns `{"error": ...}` synchronously before any `await`, so a synchronous `after_tool_callback` marks `_failed` before the next batched call executes.
- **File decoupling:** Wave 2 splits cleanly between `painter_critic/canvas.py` + `tests/test_canvas.py` and `painter_critic/agent.py` + `tests/test_agent.py`.

## Risks / Trade-offs

- **Wasted round on a locked object** → Acceptable: keeping last round's intact object avoids clipping corruption and full-round reverts; the Painter redraws it on the next round.
- **ADK response format changes in future upgrades** → Mitigation: check both `isinstance(resp, dict) and "error" in resp` and `isinstance(resp, str) and resp.startswith("Error:")` (plus `canvas.py` marks its own errors directly).
