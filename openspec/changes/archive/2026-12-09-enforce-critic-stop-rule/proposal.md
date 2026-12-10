# Proposal

## Why

In the last run the Critic scored round 3 at 6/10 and called the stop tool anyway, so the run ended with the sea painted across the lighthouse. The stop rule (round ≥ 3, score ≥ 8, no revert) exists only in the prompt, and the model ignored it. The clipping itself came from the Critic's own advice ("remove the red pixels over the sea"), which the Painter carried out by painting sea over the tower. The rubric did not count that as broken.

## What Changes

- **BREAKING** Remove the Critic's stop tool. The workflow decides when to stop by reading the `Score: N/10` line from the critique: stop when round ≥ 3, score ≥ 8 and the Critic did not revert this round. Otherwise the run continues, up to the 30-round cap.
- The critique always ends with a `Score: N/10` line in that exact form. A missing or unreadable score means the run continues.
- Rubric: a shape that cuts through or hides the main object counts as broken (score ≤ 6). Next steps fix an overlap by redrawing the front object, never by painting over it.

## Capabilities

### New Capabilities

### Modified Capabilities
- `painter-critic-loop`: the stop decision moves from a Critic tool call to a rule applied to the critique score. The critique format requires a parseable score line. Next steps fix overlaps by redrawing the front object.

## Impact

- `painter_critic/agent.py`: remove `stop_drawing`. `next_round` parses the score and routes to `done`. `revert_round` records the round it reverted.
- `painter_critic/prompts.py`: update the Critic's stopping text and rubric. Add the overlap rule to the next-steps guidance.
- `tests/test_agent.py`: replace the `stop_drawing` test with tests for the score-based routing.
- `README.md`: update the design section on stopping.
