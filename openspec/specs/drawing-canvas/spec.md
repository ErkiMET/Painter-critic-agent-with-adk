# drawing-canvas Specification

## Purpose

Provides the persistent 200x200 canvas the Painter draws on, the drawing tools it calls, and the per-round image files that record the drawing's progress.

## Requirements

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
Every drawing tool call SHALL return a short text result: a confirmation on success that includes how many canvas pixels the call changed, or an error message describing the problem on invalid input, without stopping the run. When a call changes 0 pixels, the result SHALL say that the area already had that color, so nothing visible changed.

#### Scenario: Invalid color
- **WHEN** the Painter passes color "notacolor"
- **THEN** the canvas is unchanged and the tool returns an error message naming the invalid color

#### Scenario: Result reports the changed pixels
- **WHEN** the Painter draws a filled red 10x10 rectangle on a white canvas
- **THEN** the tool result states that 100 pixels changed

#### Scenario: No-op call is flagged
- **WHEN** the Painter paints an area orange that is already orange
- **THEN** the tool result states that 0 pixels changed because the area already had that color

### Requirement: Round image saved every round
After the Painter finishes each round, the system SHALL save the canvas as a 200x200 PNG named with the zero-padded round number (`round_001.png`, `round_002.png`, ...) in the output folder, and SHALL make the same image visible in the web UI.

#### Scenario: Files per round
- **WHEN** a run ends after round 4
- **THEN** the output folder contains `round_001.png` through `round_004.png`, each 200x200

#### Scenario: Critic reviews the saved image
- **WHEN** the Critic reviews round N
- **THEN** the image it receives matches `round_00N.png`

### Requirement: Round snapshot and restore
At the start of each Painter turn the session's canvas SHALL be snapshotted. Restoring SHALL replace the canvas with that snapshot. Only the latest snapshot is kept; restoring without a snapshot SHALL leave the canvas unchanged and report that nothing was restored.

#### Scenario: Restore undoes the round
- **WHEN** a snapshot is taken, a red rectangle is drawn, and the canvas is restored
- **THEN** the canvas equals the snapshot and contains no red rectangle

#### Scenario: Restore without snapshot
- **WHEN** restore is called for a session that has no snapshot
- **THEN** the canvas is unchanged and the result says nothing was restored

### Requirement: Sharp canvas images for models
Every canvas image sent to a model (the current canvas, BEFORE and AFTER) SHALL show the canvas upscaled by an integer factor to about 800x800 pixels with nearest-neighbour scaling, so each canvas pixel becomes a solid block with no blended colors. Saved round images and drawing-tool coordinates SHALL stay 200x200.

#### Scenario: Model image is upscaled without blending
- **WHEN** the 200x200 canvas is sent to a model
- **THEN** the canvas area of the image is 800x800 and contains only colors that are also in the canvas

#### Scenario: Saved images and coordinates unchanged
- **WHEN** a round ends
- **THEN** the saved `round_NNN.png` is 200x200 with no ruler, and the drawing tools still take coordinates from 0 to 199

#### Scenario: Painter is told the zoom
- **WHEN** the Painter receives the upscaled canvas
- **THEN** its label says the image is zoomed, that coordinates are still 0-199, and that the ruler labels are canvas coordinates

### Requirement: Coordinate ruler on model images
Every canvas image sent to a model SHALL place the upscaled canvas inside a margin that carries a coordinate ruler: labeled ticks every 20 canvas pixels along the top and left edges, in canvas coordinates (0-199). The ruler SHALL NOT be drawn over the canvas area.

#### Scenario: Ruler sits outside the canvas area
- **WHEN** the canvas is sent to a model
- **THEN** the image has a margin with labeled ticks at canvas coordinates 0, 20, 40 ... 180 on the top and left edges, and the canvas area is pixel-identical to the plain upscaled canvas

### Requirement: Failed base draw locks object for the round
When a drawing tool call for an object name fails before any valid draw for that name has succeeded in the current round, the system SHALL lock that object name for the rest of the round. Later drawing calls for a locked name in the same round SHALL return an error without modifying the canvas. Locks SHALL be per session and reset on round snapshot or restore.

#### Scenario: Canvas validation failure locks existing object
- **WHEN** `"tower"` was drawn in round 1, a round 2 snapshot is taken, a round 2 draw call for `"tower"` fails with an invalid color or too few points, and a follow-up valid draw call for `"tower"` is made in round 2
- **THEN** the follow-up call returns an error stating `"tower"` was left unchanged this round, and the canvas still shows round 1's `"tower"` untouched

#### Scenario: Tool-layer argument error locks existing object
- **WHEN** `"tower"` was drawn in round 1, a round 2 snapshot is taken, a drawing tool call for `"tower"` fails pre-invocation argument validation (returning an `{"error": ...}` response), and a follow-up valid draw call for `"tower"` is made in round 2
- **THEN** the follow-up call returns an error stating `"tower"` was left unchanged this round, and round 1's `"tower"` pixels remain unchanged

#### Scenario: Failed first draw on a new object prevents partial creation
- **WHEN** no `"tower"` object exists, a draw call for `"tower"` fails, and a follow-up valid draw call for `"tower"` is made in the same round
- **THEN** the follow-up call is rejected with an error and `"tower"` is not created on the canvas

#### Scenario: Other objects remain drawable while one object is locked
- **WHEN** `"tower"` is locked after a failed base draw in round 2 and the Painter draws `"gull_1"` in the same round
- **THEN** `"gull_1"` succeeds and updates the canvas normally

#### Scenario: Lock resets on next round snapshot and on restore
- **WHEN** `"tower"` is locked in round 2 and `snapshot()` is called for round 3 (or `restore()` reverts round 2)
- **THEN** `"tower"` is unlocked and a valid redraw of `"tower"` succeeds

#### Scenario: Failure on a detail shape after a valid base does not lock the object
- **WHEN** a valid base shape for `"tower"` succeeds in round 2, a subsequent detail draw for `"tower"` fails validation, and another valid detail draw for `"tower"` follows in round 2
- **THEN** the failed detail call returns an error without locking `"tower"`, and the subsequent valid detail draw succeeds on top of the new base

#### Scenario: Delete tool errors do not lock objects and deleting clears any lock
- **WHEN** `delete_object("tower")` fails because `"tower"` does not exist, or `delete_object("tower")` is called while `"tower"` is locked
- **THEN** a failed `delete_object` does not lock `"tower"`, and a valid `delete_object` deletes `"tower"` and removes any lock on it

#### Scenario: Locks are isolated per session and ignore missing or blank names
- **WHEN** `"tower"` fails in session A, or a tool error occurs with a missing, non-string, or whitespace-only `name`
- **THEN** `"tower"` remains unlocked in session B, and missing or blank names do not raise an exception or lock any object
