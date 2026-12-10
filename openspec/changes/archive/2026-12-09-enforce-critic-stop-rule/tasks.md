# Tasks

## 1. Score-based stop

- [x] 1.1 In `painter_critic/agent.py`: remove `stop_drawing` and the critic "stop" edge (critic -> next_round). `revert_round` sets `state["reverted_round"]`. `next_round` routes "end" when round ≥ 3, the last `Score: N/10` in `state["critique"]` is ≥ 8 and the round was not reverted, and otherwise keeps the cap/continue logic. Verify: in `tests/test_agent.py`, replace `test_stop_drawing_ends_critic_turn` with tests for passing score → end, 6/10 → continue, round 2 at 9/10 → continue, reverted round → continue, no score → continue (`uv run --with pytest pytest`)

## 2. Prompts and docs

- [x] 2.1 Update `CRITIC_INSTRUCTION` in `painter_critic/prompts.py`: drop the stop tool, state that `Score: N/10` must be the last line and decides the stop, and add the overlap rule (main object cut or hidden = broken, ≤ 6; fix by redrawing the front object). Verify the template renders with `{round}` and mentions only `revert_round`
- [x] 2.2 Update the `README.md` design section on stopping. Verify it matches the code

## 3. End-to-end check

- [x] 3.1 Full run in `adk web` (needs VPN). Verify the run only ends on a critique with score ≥ 8 (round ≥ 3, no revert) or at round 30, and that the critique is saved in a reverted round. Record observations in `README.md`

## Workflow follow-up

- Archive `add-painter-critic-drawing` and `prevent-drawing-regression` first, so that `openspec/specs/painter-critic-loop` exists before this change is archived.
