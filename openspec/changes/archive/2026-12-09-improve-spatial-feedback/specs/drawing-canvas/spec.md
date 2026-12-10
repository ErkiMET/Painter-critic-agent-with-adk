# Spec Delta

## MODIFIED Requirements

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

## ADDED Requirements

### Requirement: Coordinate ruler on model images
Every canvas image sent to a model SHALL place the upscaled canvas inside a margin that carries a coordinate ruler: labeled ticks every 20 canvas pixels along the top and left edges, in canvas coordinates (0-199). The ruler SHALL NOT be drawn over the canvas area.

#### Scenario: Ruler sits outside the canvas area
- **WHEN** the canvas is sent to a model
- **THEN** the image has a margin with labeled ticks at canvas coordinates 0, 20, 40 ... 180 on the top and left edges, and the canvas area is pixel-identical to the plain upscaled canvas
