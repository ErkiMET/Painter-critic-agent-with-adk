# Design

## Context

The Critic currently stops the run by calling `stop_drawing`, which sets `route = "stop"`. Every other Critic turn falls through the default edge to `next_round`, which handles the 30-round cap. The critique text is saved to `state["critique"]` through `output_key`. See proposal.md (Why) for the failure that motivates this change.

## Goals / Non-Goals

**Goals:**
- Only code can stop the run. The model has no way to end it early.

**Non-Goals:**
- Checking that the score is honest. A model that inflates its score can still end the run.
- Changing the Painter, the canvas or the revert behavior.

## Decisions

- **Gate in `next_round`.** `next_round` already owns the 30-round cap, so it also decides the stop. The graph becomes `critic -> next_round -> {continue: painter, end: done}`, and the `critic` "stop" edge goes away. Alternative considered: keep the tool and make it check a `score` argument (option A). Rejected: the tool still depends on the model calling it correctly, and it keeps the `skip_summarization` workaround.
- **Parse the last `Score: N/10` match** in `state["critique"]` with a regex, case-insensitive with flexible whitespace. Take the last match so that a score quoted earlier in the text cannot win. If there is no match, the run continues.
- **Revert marker:** `revert_round` sets `state["reverted_round"] = state["round"]`, and the stop needs `reverted_round != round`. Because the round number keys the marker, nothing has to reset it.
- **Prompt:** the Critic's instruction says the score line decides whether the run stops (it no longer mentions a stop tool), always ends with `Score: N/10`, and gets the overlap rule in the rubric and the next-steps guidance.

## Risks / Trade-offs

- [The Critic writes the score in another form, e.g. "8 out of 10"] → the run continues to the cap. That costs extra rounds but never ends early. The prompt pins the exact format.
- [`output_key` saves only the final text of the Critic's turn] → after `revert_round` the critique is a separate final response, so it is still saved. Check this in the end-to-end run.
