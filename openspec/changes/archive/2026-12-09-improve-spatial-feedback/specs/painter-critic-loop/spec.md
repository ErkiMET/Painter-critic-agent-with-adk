# Spec Delta

## ADDED Requirements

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
