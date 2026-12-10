# Spec Delta

## Purpose

Provides the persistent 200x200 canvas the Painter draws on, the drawing tools it calls, and the per-round image files that record the drawing's progress.

## ADDED Requirements

### Requirement: Persistent per-session canvas
Each drawing session SHALL have one 200x200 RGB canvas with a white background that keeps all drawn content across rounds until the session ends. Different sessions SHALL NOT share a canvas.

#### Scenario: Drawing persists across rounds
- **WHEN** the Painter draws a shape in round 1 and nothing covers it in round 2
- **THEN** the round 2 image still contains that shape

#### Scenario: Sessions are isolated
- **WHEN** two sessions run and one draws a red rectangle
- **THEN** the other session's canvas does not contain the rectangle

### Requirement: At least three multi-pixel drawing tools
The Painter SHALL have at least three distinct drawing tools, each of which changes many pixels in one call (for example rectangle, ellipse, line, polygon, background fill).

#### Scenario: Tool draws a filled shape
- **WHEN** the Painter calls the rectangle tool with corners (10,10) and (50,50), color red, filled
- **THEN** every pixel inside that rectangle is red

### Requirement: Tolerant tool arguments
Drawing tools SHALL accept colors as hex strings or common color names and SHALL clamp out-of-range coordinates to the canvas bounds instead of failing.

#### Scenario: Out-of-range coordinates
- **WHEN** the Painter draws a line from (-20, 100) to (250, 100)
- **THEN** the line is drawn from (0, 100) to (199, 100) and the tool reports success

#### Scenario: Named color
- **WHEN** the Painter passes color "navy"
- **THEN** the shape is drawn in navy

### Requirement: Tools report results as text
Every drawing tool call SHALL return a short text result: a confirmation on success, or an error message describing the problem on invalid input, without stopping the run.

#### Scenario: Invalid color
- **WHEN** the Painter passes color "notacolor"
- **THEN** the canvas is unchanged and the tool returns an error message naming the invalid color

### Requirement: Round image saved every round
After the Painter finishes each round, the system SHALL save the canvas as a 200x200 PNG named with the zero-padded round number (`round_001.png`, `round_002.png`, ...) in the output folder, and SHALL make the same image visible in the web UI.

#### Scenario: Files per round
- **WHEN** a run ends after round 4
- **THEN** the output folder contains `round_001.png` through `round_004.png`, each 200x200

#### Scenario: Critic reviews the saved image
- **WHEN** the Critic reviews round N
- **THEN** the image it receives matches `round_00N.png`
