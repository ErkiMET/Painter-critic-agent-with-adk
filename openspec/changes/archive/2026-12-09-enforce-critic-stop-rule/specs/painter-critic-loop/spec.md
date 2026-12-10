# Spec Delta

## MODIFIED Requirements

### Requirement: Structured critique with score
Each round the Critic SHALL write a critique containing: whether this round improved the drawing, strengths, problems, 1–2 concrete next steps (with positions and colors where useful), and a score from 1 to 10 set by an anchored rubric given in its instruction, written as a line `Score: N/10`. Next steps SHALL only fix listed problems and SHALL NOT ask for elements the subject does not mention. Next steps SHALL fix an overlap by redrawing the front object, not by painting background over it. The rubric SHALL stay generic, with no examples specific to the subject.

#### Scenario: Critique content
- **WHEN** the Critic finishes a round
- **THEN** its text states whether the round improved the drawing, contains a line `Score: N/10` with N from 1 to 10, and 1–2 concrete next steps

#### Scenario: No invented elements
- **WHEN** the subject does not mention a light beam
- **THEN** no next step asks the Painter to add a light beam

#### Scenario: Overlap fixed by redrawing the front object
- **WHEN** the sea is painted across the lighthouse
- **THEN** the Critic's next step redraws the lighthouse in front of the sea, not more sea

## REMOVED Requirements

### Requirement: Critic decides when to stop
**Reason**: The model called the stop tool at score 6/10, ignoring the rule in its instruction.
**Migration**: Replaced by "Run stops on a passing score". The workflow applies the rule to the critique, and the Critic has no stop tool.

## ADDED Requirements

### Requirement: Run stops on a passing score
After each Critic turn, the workflow SHALL read the score from the critique and end the run only when the round is 3 or later, the score is 8 or higher, and the Critic did not revert this round. In any other case, including a missing or unreadable score, the run SHALL continue to the next round, subject to the 30-round cap. After the stop, no further Painter turn SHALL run.

#### Scenario: Passing score stops the run
- **WHEN** the round 5 critique ends with `Score: 8/10` and nothing was reverted
- **THEN** the run ends after round 5 and no `round_006.png` is created

#### Scenario: Low score continues
- **WHEN** the round 3 critique ends with `Score: 6/10`
- **THEN** round 4 starts

#### Scenario: Too early to stop
- **WHEN** the round 2 critique ends with `Score: 9/10`
- **THEN** round 3 starts

#### Scenario: Reverted round never stops
- **WHEN** the Critic reverts in round 4 and its critique ends with `Score: 8/10`
- **THEN** round 5 starts

#### Scenario: Missing score continues
- **WHEN** the critique has no `Score: N/10` line
- **THEN** the next round starts
