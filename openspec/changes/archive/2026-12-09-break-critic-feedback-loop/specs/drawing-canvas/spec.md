# Spec Delta

## ADDED Requirements

### Requirement: Sharp canvas images for models
Every canvas image sent to a model (the current canvas, BEFORE and AFTER) SHALL be upscaled by an integer factor to about 800x800 pixels with nearest-neighbour scaling, so each canvas pixel becomes a solid block with no blended colors. Saved round images and drawing-tool coordinates SHALL stay 200x200.

#### Scenario: Model image is upscaled without blending
- **WHEN** the 200x200 canvas is sent to a model
- **THEN** the image is 800x800 and contains only colors that are also in the canvas

#### Scenario: Saved images and coordinates unchanged
- **WHEN** a round ends
- **THEN** the saved `round_NNN.png` is 200x200, and the drawing tools still take coordinates from 0 to 199

#### Scenario: Painter is told the zoom
- **WHEN** the Painter receives the upscaled canvas
- **THEN** its label says the image is zoomed and that coordinates are still 0-199
