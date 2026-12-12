Mode: PAIR

# Proposal: Guard Failed Object Redraws

## Why

In Run 14 (round 20), `draw_polygon("tower")` failed ADK argument validation because `color` was omitted, so the next call (`draw_rectangle("tower")` for a red stripe) became `tower`'s first valid shape of the round—wiping the previous round's tower and clipping the shaft to a 10px bar. Preventing subsequent draws for an object after its base-shape call fails stops a single argument typo from destroying an existing object.

## What Changes

- Track per-session failed object redraws in `painter_critic/canvas.py`: if a drawing call for `name` fails before any valid draw for `name` succeeds in the current round, lock `name` for the rest of the round so later draw calls for `name` return an error and leave the previous round's object (or absence) intact.
- Add an `after_tool_callback` on `painter` in `painter_critic/agent.py` to detect ADK-level tool validation failures (`{"error": ...}` dicts) on drawing tools and lock the target object name via `canvas.py`.
- Reset the per-round failed-object lock on `snapshot()` (start of next round) and `restore()` (revert).

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `drawing-canvas`: Add per-round failed-base-draw protection so a failed first draw for an object name locks that object for the rest of the round instead of letting a later detail shape replace it as the clipping base.

## Impact

- **Affected modules:** `painter_critic/canvas.py`, `painter_critic/agent.py`, `tests/test_canvas.py`, `tests/test_agent.py`.
- **Non-goals:** Changing tool schemas/signatures, same-round retry recovery for a locked object, rolling back an already-established valid base when a later detail call fails, or modifying prompts.
- **Architectural risk:** Low (small, localized state guard and callback hook; standard model tier is sufficient).
