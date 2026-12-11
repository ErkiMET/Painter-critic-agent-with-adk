# Spec Delta: painter-critic-loop

## MODIFIED Requirements

### Requirement: Painter makes only the requested changes
The Painter SHALL be instructed to use at most 16 tool calls in round 1 (laying out the full scene back-to-front) and at most 10 tool calls in subsequent rounds (carrying out only the Critic's next steps). It SHALL use subject-appropriate craft (gradients, shaded rock polygons, soft water reflections), add no unrelated objects outside the subject, and not repeat changes the Critic reverted.

#### Scenario: Painter follows the critique
- **WHEN** the Critic's next steps ask only to reshape the seagulls
- **THEN** the Painter's tool calls in the next round change only the seagulls

#### Scenario: Round 1 back-to-front occlusion
- **WHEN** the Painter lays out the scene in round 1
- **THEN** its instruction directs it to draw `sky`, then `sun` (centered on the horizon), then `sea` so the sea occludes the sun's lower half, followed by foreground landforms, structures, and small elements

#### Scenario: One name per visual part
- **WHEN** the Painter draws a lantern room and a dark cap above the tower
- **THEN** its instruction gives each protruding part its own object name (`lantern`, `cap`) so nothing is clipped away, and shares a name only for details inside the first shape

#### Scenario: Painter follows the critique with complete object redraws
- **WHEN** the Critic's next steps ask to refine an existing object in round 2 or later
- **THEN** the Painter sees the existing named object list and redraws the object's base shape and details together within the 10-call budget

### Requirement: Structured critique with score
Each round the Critic SHALL write a critique with `Count:`, `Improved this round:`, `Strengths:`, `Problems:`, 1–2 concrete object-level `Next steps:` (or `none`), and a final `Score: N/10` line set by an anchored rubric. Next steps SHALL only fix listed problems, SHALL NOT invent off-subject objects, and SHALL NOT ask to paint background eraser patches. Flat rendering caps the score at `7/10`, and `8/10` or higher requires visual polish and `Problems: none`.

#### Scenario: Critique content
- **WHEN** the Critic finishes a round
- **THEN** its text states whether the round improved the drawing, contains a line `Score: N/10` with N from 1 to 10, and 1–2 concrete next steps (or `none` when there are no problems)

#### Scenario: No invented elements
- **WHEN** the subject does not mention a light beam
- **THEN** no next step asks the Painter to add a light beam

#### Scenario: Overlap fixed by redrawing the front object
- **WHEN** the sea is painted across the lighthouse
- **THEN** the Critic's next step redraws the lighthouse in front of the sea, not more sea

#### Scenario: Flat blocky landforms cap the score below 8
- **WHEN** all subject elements exist in the right count, but the rocky shore is a single flat grey rectangle/slab or a gull is a single straight stick
- **THEN** the Critic lists the flat/unfinished shape under `Problems:` and scores at most `7/10`

#### Scenario: Passing score requires visual polish and no listed problems
- **WHEN** the Critic scores `8/10` or higher
- **THEN** all subject elements are present in the right counts with clean, polished shapes and its `Problems:` line reads `none`
