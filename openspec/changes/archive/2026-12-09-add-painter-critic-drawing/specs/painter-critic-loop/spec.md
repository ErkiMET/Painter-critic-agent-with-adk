# Spec Delta

## Purpose

Defines how the Painter and Critic agents collaborate in rounds to improve a drawing of a subject: what each agent sees, the round order, and when the run stops.

## ADDED Requirements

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
The Painter SHALL receive the current canvas image at the start of its turn, and the Critic SHALL receive the image saved for the current round, both as real image input to the model.

#### Scenario: Image reaches the model
- **WHEN** the model request for either agent is inspected in the web UI
- **THEN** it contains a PNG image part of the canvas

### Requirement: Painter acts on the latest critique
From round 2 on, the Painter's input SHALL include the subject and the Critic's most recent critique. In round 1 it SHALL include the subject only.

#### Scenario: Critique forwarded
- **WHEN** the Critic writes a critique in round 2
- **THEN** the Painter's input in round 3 contains that critique

### Requirement: Structured critique with score
Each round the Critic SHALL write a critique containing strengths, problems, concrete next steps (with positions and colors where useful), and a score from 1 to 10.

#### Scenario: Critique content
- **WHEN** the Critic finishes a round
- **THEN** its text contains a numeric score from 1 to 10 and at least one concrete next step, unless it stops the run

### Requirement: Critic decides when to stop
The Critic SHALL be able to stop the run by calling a stop tool. It SHALL be instructed to stop only from round 3 onward and only when its score is 8 or higher, and to write its critique before stopping. After the stop, no further Painter turn SHALL run.

#### Scenario: Critic stops
- **WHEN** the Critic calls the stop tool in round 5
- **THEN** the run ends after round 5 and no `round_006.png` is created

### Requirement: Hard cap of 30 rounds
The run SHALL end after round 30 even if the Critic has not stopped it.

#### Scenario: Critic never stops
- **WHEN** the Critic does not call the stop tool in any round
- **THEN** the run ends after round 30 with `round_030.png` as the last image

### Requirement: Conversation log available from the web UI
The full conversation of a run (each agent's messages, tool calls and tool results, in order) SHALL be exportable from the web UI as a file, and SHALL NOT contain the API key.

#### Scenario: Export after run
- **WHEN** the user exports the session after the run ends
- **THEN** the file contains every Painter and Critic event in order, and no API key
