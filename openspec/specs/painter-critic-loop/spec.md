# painter-critic-loop Specification

## Purpose

Defines how the Painter and Critic agents collaborate in rounds to improve a drawing of a subject: what each agent sees, the round order, and when the run stops.

## Requirements

### Requirement: Two role-defined agents on the configured model
The system SHALL have a Painter agent and a Critic agent, each with instructions defining its role, both using Gemma 4 31B through the Lehmus endpoint. The API key SHALL come from the environment or a git-ignored `.env` file and SHALL NOT appear in the repository.

#### Scenario: Missing key
- **WHEN** a run starts without `LEHMUS_API_KEY` set
- **THEN** the run fails with an error that names the missing variable

#### Scenario: Key not committed
- **WHEN** the repository is inspected
- **THEN** it contains `.env.example` without a real key, and `.env` is git-ignored

### Requirement: Rounds run Painter then Critic
Each round SHALL run the Painter, then the Critic. The next round SHALL start automatically unless the run has stopped. Rounds SHALL be driven by the framework's built-in orchestration, started by a single user message, with no hand-written round loop.

#### Scenario: Single start message
- **WHEN** the user sends one start message in the web UI
- **THEN** rounds continue without further user input until a stop condition is met

### Requirement: Both agents see the rendered canvas
The Painter SHALL receive the current canvas image at the start of its turn. The Critic SHALL receive two images, both as real image input to the model: the canvas as it was before this round's Painter turn, and the image saved for the current round, each clearly labeled.

#### Scenario: Image reaches the model
- **WHEN** the model request for either agent is inspected in the web UI
- **THEN** it contains a PNG image part of the canvas

#### Scenario: Critic sees before and after
- **WHEN** the Critic's model request in round 2 is inspected
- **THEN** it contains two labeled PNG image parts: the canvas before round 2's Painter turn and the round 2 image

### Requirement: Painter acts on the latest critique
From round 2 on, the Painter's input SHALL include the subject and the Critic's most recent critique. In round 1 it SHALL include the subject only.

#### Scenario: Critique forwarded
- **WHEN** the Critic writes a critique in round 2
- **THEN** the Painter's input in round 3 contains that critique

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

### Requirement: Hard cap of 30 rounds
The run SHALL end after round 30 even if the Critic has not stopped it.

#### Scenario: Critic never stops
- **WHEN** no critique reaches a passing score in any round
- **THEN** the run ends after round 30 with `round_030.png` as the last image

### Requirement: Conversation log available from the web UI
The full conversation of a run (each agent's messages, tool calls and tool results, in order) SHALL be exportable from the web UI as a file, and SHALL NOT contain the API key.

#### Scenario: Export after run
- **WHEN** the user exports the session after the run ends
- **THEN** the file contains every Painter and Critic event in order, and no API key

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

### Requirement: Critic is told about no-change rounds
When the canvas after the Painter's turn is pixel-identical to the BEFORE canvas, the Critic SHALL receive a notice that the Painter's changes had no visible effect, so the problem it reported last round is probably not on the canvas, and it should look at the image again and either report a different problem or update the score.

#### Scenario: Painter paints white over white
- **WHEN** the Painter's only change is to fill an area that is already white with white
- **THEN** the Critic's input this round includes the no-change notice

#### Scenario: Visible change
- **WHEN** the Painter's turn changes at least one pixel
- **THEN** the Critic's input this round has no no-change notice

### Requirement: Critic gets the measured change
Every Critic turn SHALL include the number of pixels in which AFTER differs from BEFORE, measured by code, so the Critic cannot wrongly judge a changed round as identical.

#### Scenario: Changed round is reported with its size
- **WHEN** the Painter's turn changes 441 pixels
- **THEN** the Critic's input states that AFTER differs from BEFORE in 441 pixels

### Requirement: Painter draws objects as one shape
The Painter SHALL be instructed to draw each object as one outline shape (for example a tapered polygon) with details such as stripes added on top, instead of stacking separate rectangles.

#### Scenario: Main object drawn as one shape
- **WHEN** the Painter lays out or redraws the main object
- **THEN** its instruction asks for one outline shape such as a polygon, with details drawn on top

### Requirement: Painter reacts to no-op tool calls
The Painter SHALL be instructed that when a tool result reports 0 changed pixels, it must check the ruler and the image and paint the area where the target really is.

#### Scenario: Missed mark
- **WHEN** a tool result says 0 pixels changed
- **THEN** the Painter's instruction tells it to locate the target again with the ruler instead of repeating the same call
