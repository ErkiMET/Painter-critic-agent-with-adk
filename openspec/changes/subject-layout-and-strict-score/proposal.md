# Proposal

## Why

Run 10 drifted for 25 rounds: the one-sentence subject says nothing about where things go, so the Critic invented a new composition each round (flat rock slab, tower stretched to the bottom edge). It then stopped the run with 10/10 one round after it listed "the rocks are a flat gray block rather than a shore" as a problem, and that problem was never fixed. Round 1 was again the closest to the goal picture.

## What Changes

- The subject gains a short layout description taken from the goal picture: lighthouse in the left third on a dark grey rock mound in the lower left, horizon across the middle, sea down to the bottom right, a half sun on the horizon at the right, a dark lantern cap on the tower, and V-shaped gulls in the upper right. It stays a plain-text description; no reference image is given to the agents.
- The Critic's rubric gets a rule: a score of 8 or higher requires "Problems: none"; any listed problem caps the score at 7. Only visible problems are listed (not object names).
- README's subject quote is updated to the new text.

## Capabilities

### New Capabilities
- (none)

### Modified Capabilities
- `painter-critic-loop`: the subject must describe the layout, and the structured critique's score must stay below 8 while visual problems are listed.

## Impact

- `painter_critic/prompts.py`: `SUBJECT` and `CRITIC_INSTRUCTION` (rubric).
- `README.md`: Subject section, plus a run 10 observation.
- No code or tool changes; the stop rule in `next_round` stays as it is.
