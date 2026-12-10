# Spec Delta

## MODIFIED Requirements

### Requirement: Structured critique with score
Each round the Critic SHALL write a critique containing: whether this round improved the drawing, strengths, problems, 1–2 concrete next steps, and a score from 1 to 10 set by an anchored rubric given in its instruction, written as a line `Score: N/10`. Each next step SHALL name an object to redraw (with positions and colors where useful), add or delete. Next steps SHALL only fix listed problems, SHALL NOT ask for elements the subject does not mention, and SHALL NOT ask to paint a background color over an area. The rubric SHALL stay generic, with no examples specific to the subject.

#### Scenario: Critique content
- **WHEN** the Critic finishes a round
- **THEN** its text states whether the round improved the drawing, contains a line `Score: N/10` with N from 1 to 10, and 1–2 concrete next steps that each name an object

#### Scenario: No invented elements
- **WHEN** the subject does not mention a light beam
- **THEN** no next step asks the Painter to add a light beam

#### Scenario: Overlap fixed by redrawing the front object
- **WHEN** the sea is painted across the lighthouse
- **THEN** the Critic's next step redraws the lighthouse in front of the sea, not more sea

#### Scenario: Stray mark fixed by redrawing an object
- **WHEN** a stray mark sits left of the lighthouse
- **THEN** the Critic's next step redraws or deletes the object the mark belongs to, not an orange rectangle over it

## ADDED Requirements

### Requirement: Critic sees the object list
Every Critic turn SHALL include the current object list, measured by code: each object's name and bounding box in canvas coordinates, in drawing order.

#### Scenario: Object list in the Critic's input
- **WHEN** the canvas holds `sky`, `sea` and `gull_1`
- **THEN** the Critic's input lists those three names in that order with their bounding boxes

### Requirement: Critic counts subject elements before scoring
The Critic SHALL be instructed to list each element the subject names with how many it sees on the canvas, before scoring, and to treat a wrong count as a problem; a wrong count SHALL keep the score below 8.

#### Scenario: Too many seagulls
- **WHEN** the subject asks for two seagulls and the canvas shows four bird shapes
- **THEN** the critique lists the count as wrong, a next step deletes the extra gulls, and the score is below 8

### Requirement: Painter redraws objects by name
The Painter SHALL be instructed to give every object a short name, to fix an object by drawing it again under the same name (outline shape first, then details), and to remove an extra object with the delete tool, instead of painting background colors over it.

#### Scenario: Reshaping the tower
- **WHEN** the Critic asks for the tower to be tapered
- **THEN** the Painter's instruction directs it to draw `tower` again as one tapered outline followed by its stripes, not to paint sky over the old edges
