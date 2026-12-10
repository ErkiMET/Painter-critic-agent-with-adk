# Spec Delta

## MODIFIED Requirements

### Requirement: Both agents see the rendered canvas
The Painter SHALL receive the current canvas image at the start of its turn. The Critic SHALL receive two images, both as real image input to the model: the canvas as it was before this round's Painter turn, and the image saved for the current round, each clearly labeled.

#### Scenario: Image reaches the model
- **WHEN** the model request for either agent is inspected in the web UI
- **THEN** it contains a PNG image part of the canvas

#### Scenario: Critic sees before and after
- **WHEN** the Critic's model request in round 2 is inspected
- **THEN** it contains two labeled PNG image parts: the canvas before round 2's Painter turn and the round 2 image

### Requirement: Structured critique with score
Each round the Critic SHALL write a critique containing: whether this round improved the drawing, strengths, problems, 1–2 concrete next steps (with positions and colors where useful), and a score from 1 to 10 set by an anchored rubric given in its instruction. Next steps SHALL only fix listed problems and SHALL NOT ask for elements the subject does not mention.

#### Scenario: Critique content
- **WHEN** the Critic finishes a round
- **THEN** its text states whether the round improved the drawing, contains a numeric score from 1 to 10, and 1–2 concrete next steps, unless it stops the run

#### Scenario: No invented elements
- **WHEN** the subject does not mention a light beam
- **THEN** no next step asks the Painter to add a light beam

### Requirement: Critic decides when to stop
The Critic SHALL be able to stop the run by calling a stop tool. It SHALL be instructed to stop only from round 3 onward, only when its score is 8 or higher, and never in a round it reverts, and to write its critique before stopping. After the stop, no further Painter turn SHALL run.

#### Scenario: Critic stops
- **WHEN** the Critic calls the stop tool in round 5
- **THEN** the run ends after round 5 and no `round_006.png` is created

## ADDED Requirements

### Requirement: Critic can revert a round
The Critic SHALL be able to call a revert tool that restores the canvas to its state before this round's Painter turn. It SHALL be instructed to revert when the round made the drawing worse, and to say in its critique which changes were reverted. The round's saved image SHALL stay as the record of the reverted attempt.

#### Scenario: Worse round is undone
- **WHEN** the Critic calls the revert tool in round 3
- **THEN** the Painter's canvas at the start of round 4 equals the canvas before round 3's Painter turn, and `round_003.png` still exists

### Requirement: Painter makes only the requested changes
The Painter SHALL be instructed to use at most 6 tool calls per turn, to carry out only the Critic's next steps (round 1: lay out the subject), to add no element that neither the subject nor the critique asks for, and not to repeat changes the Critic reverted.

#### Scenario: Painter follows the critique
- **WHEN** the Critic's next steps ask only to reshape the seagulls
- **THEN** the Painter's tool calls in the next round change only the seagulls
