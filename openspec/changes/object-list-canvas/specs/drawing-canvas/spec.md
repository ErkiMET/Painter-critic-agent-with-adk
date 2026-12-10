# Spec Delta

## MODIFIED Requirements

### Requirement: Persistent per-session canvas
Each drawing session SHALL have one 200x200 RGB canvas with a white background, rendered from the session's ordered list of named objects, that keeps all drawn objects across rounds until the session ends. Different sessions SHALL NOT share a canvas or object list.

#### Scenario: Drawing persists across rounds
- **WHEN** the Painter draws a shape in round 1 and nothing covers it in round 2
- **THEN** the round 2 image still contains that shape

#### Scenario: Sessions are isolated
- **WHEN** two sessions run and one draws a red rectangle
- **THEN** the other session's canvas does not contain the rectangle

### Requirement: Round snapshot and restore
At the start of each Painter turn the session's object list SHALL be snapshotted. Restoring SHALL replace the object list with that snapshot and re-render the canvas. Only the latest snapshot is kept; restoring without a snapshot SHALL leave the canvas unchanged and report that nothing was restored.

#### Scenario: Restore undoes the round
- **WHEN** a snapshot is taken, a red rectangle is drawn, and the canvas is restored
- **THEN** the canvas equals the snapshot and contains no red rectangle

#### Scenario: Restore undoes a deletion
- **WHEN** a snapshot is taken, object `gull_2` is deleted, and the canvas is restored
- **THEN** `gull_2` is back in the object list and on the canvas

#### Scenario: Restore without snapshot
- **WHEN** restore is called for a session that has no snapshot
- **THEN** the canvas is unchanged and the result says nothing was restored

## ADDED Requirements

### Requirement: Drawing tools draw named objects
Every drawing tool SHALL take a required object name. Each shape belongs to the named object. The canvas SHALL be rendered by drawing the objects in list order, each object's shapes in the order they were drawn.

#### Scenario: Shape is stored under its name
- **WHEN** the Painter draws a red rectangle named `tower`
- **THEN** the object list contains `tower` with that rectangle, and the canvas shows it

### Requirement: Redraw replaces an object
The first draw of an object name in a round SHALL replace all of that object's earlier shapes and keep the object's position in the list; later draws of the same name in that round SHALL add shapes to it. A name not yet in the list SHALL be added at the end, drawn over existing objects.

#### Scenario: Redrawn gull leaves no leftover
- **WHEN** `gull_1` was drawn at (40,30) in round 2 and the Painter draws `gull_1` at (30,22) in round 5
- **THEN** the canvas shows `gull_1` only at (30,22), and the area at (40,30) shows what is behind it

#### Scenario: Several shapes in one round
- **WHEN** the Painter draws `tower` as a polygon and then three red stripes named `tower` in the same round
- **THEN** `tower` consists of the polygon and all three stripes

#### Scenario: Redrawn object keeps its place
- **WHEN** the list is `sky, sea, rocks, tower` and the Painter redraws `sea`
- **THEN** the list order is unchanged and `rocks` and `tower` are still drawn over `sea`

### Requirement: Details clipped to the object's outline
When an object's first shape is a filled rectangle, ellipse or polygon, every later shape of that object SHALL be drawn only inside the area of that first shape. Objects whose first shape is a line, an outline or a full-canvas fill SHALL NOT be clipped.

#### Scenario: Stripe stays inside a tapered tower
- **WHEN** `tower` is a filled tapered polygon and the Painter adds a red rectangle named `tower` wider than the polygon
- **THEN** red pixels appear only inside the polygon, and pixels outside it show what is behind the tower

#### Scenario: Line objects are not clipped
- **WHEN** `gull_1` is drawn as two lines forming a V
- **THEN** both lines appear in full

### Requirement: Delete an object
The Painter SHALL have a tool that removes a named object from the list and re-renders the canvas. Deleting a name not in the list SHALL change nothing and return an error message listing the existing names.

#### Scenario: Extra gull removed
- **WHEN** the Painter deletes `gull_3`
- **THEN** `gull_3` is no longer in the object list and the canvas shows what was behind it

#### Scenario: Unknown name
- **WHEN** the Painter deletes `gull_9`, which does not exist
- **THEN** the canvas is unchanged and the result lists the existing object names
