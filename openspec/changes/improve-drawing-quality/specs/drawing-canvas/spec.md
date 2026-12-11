# Spec Delta: drawing-canvas

## MODIFIED Requirements

### Requirement: At least three multi-pixel drawing tools
The Painter SHALL have at least three distinct multi-pixel drawing tools, including filled/outlined shapes (`draw_rectangle`, `draw_ellipse`, `draw_polygon`), strokes (`draw_line`, `draw_polyline`), a vertical linear color gradient (`draw_gradient`), a background fill (`fill_background`), and object removal (`delete_object`).

#### Scenario: Tool draws a filled shape
- **WHEN** the Painter calls `draw_rectangle` with name `box`, corners `(10, 10)` and `(50, 50)`, color `red`, `filled=True`
- **THEN** every pixel inside `[10, 10, 50, 50]` is red

#### Scenario: Gradient tool interpolates top to bottom
- **WHEN** the Painter calls `draw_gradient` with name `sky`, corners `(0, 0)` and `(199, 99)`, `top_color="#000000"`, `bottom_color="#ffffff"`
- **THEN** row `y=0` is `(0, 0, 0)`, row `y=99` is `(255, 255, 255)`, rows between are blended, and `object_list` reports `sky: x 0-199, y 0-99`

#### Scenario: Polyline tool draws several segments in one call
- **WHEN** the Painter calls `draw_polyline` with name `gull_1`, `points=[130, 35, 136, 40, 142, 35]`, `color="white"`, `width=2`
- **THEN** both wing segments of the V are drawn by that single call

### Requirement: Tolerant tool arguments
Drawing tools SHALL accept colors as hex strings or common color names and SHALL clamp out-of-range coordinates to the canvas bounds instead of failing. `draw_polyline` SHALL reject fewer than 2 points or an odd coordinate count, and `draw_gradient` SHALL reject an invalid `top_color` or `bottom_color`, each with an error message and no change to the canvas.

#### Scenario: Out-of-range coordinates
- **WHEN** the Painter draws a line or polyline with coordinates outside 0-199
- **THEN** the coordinates are clamped to 0-199 and the tool reports success

#### Scenario: Named color
- **WHEN** the Painter passes color "navy"
- **THEN** the shape is drawn in navy

#### Scenario: Invalid polyline points
- **WHEN** the Painter calls `draw_polyline` with `[10, 20, 30]`
- **THEN** the canvas is unchanged and the tool returns an error explaining the flat `(x, y)` list format

#### Scenario: Invalid gradient color
- **WHEN** the Painter calls `draw_gradient` with `top_color="orange"` and `bottom_color="notacolor"`
- **THEN** the canvas is unchanged and the error message names `notacolor`

#### Scenario: Zero-height gradient
- **WHEN** the Painter calls `draw_gradient` with `y1 == y2`
- **THEN** the call succeeds and draws one row
