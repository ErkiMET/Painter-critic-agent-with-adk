# Spec Delta

## ADDED Requirements

### Requirement: Subject describes the layout
The subject given to both agents SHALL name each element and also say where it goes on the canvas (for example which third or corner, where the horizon is), in plain text. The subject SHALL NOT be given as a reference image.

#### Scenario: Layout in the subject
- **WHEN** the Painter or the Critic receives its instruction
- **THEN** the subject text states the position of the lighthouse, the rocks, the horizon, the sea, the sun and the seagulls

#### Scenario: Critic checks placement against the subject
- **WHEN** the lighthouse is drawn in the centre while the subject puts it in the left third
- **THEN** the Critic lists the placement as a problem

## MODIFIED Requirements

### Requirement: Structured critique with score
Each round the Critic SHALL write a critique containing: whether this round improved the drawing, strengths, problems, 1–2 concrete next steps (with positions and colors where useful), and a score from 1 to 10 set by an anchored rubric given in its instruction, written as a line `Score: N/10`. Next steps SHALL only fix listed problems and SHALL NOT ask for elements the subject does not mention. Next steps SHALL fix an overlap by redrawing the front object, not by painting background over it. The rubric SHALL stay generic, with no examples specific to the subject. The rubric SHALL require the Problems line to read `none` for a score of 8 or higher, cap the score at 7 whenever a problem is listed, and tell the Critic to list only problems visible on the canvas.

#### Scenario: Critique content
- **WHEN** the Critic finishes a round
- **THEN** its text states whether the round improved the drawing, contains a line `Score: N/10` with N from 1 to 10, and 1–2 concrete next steps

#### Scenario: No invented elements
- **WHEN** the subject does not mention a light beam
- **THEN** no next step asks the Painter to add a light beam

#### Scenario: Overlap fixed by redrawing the front object
- **WHEN** the sea is painted across the lighthouse
- **THEN** the Critic's next step redraws the lighthouse in front of the sea, not more sea

#### Scenario: Listed visual problem caps the score
- **WHEN** the critique's Problems line says the rocks are a flat block rather than a shore
- **THEN** the score is 7 or lower

#### Scenario: Passing score needs no listed problems
- **WHEN** the Critic scores 8 or higher
- **THEN** its Problems line reads `none`
