# Proposal

## Why

In run8 every glitch came from patches on the raster canvas: old gulls stayed under new ones (4 gulls), an orange "erase" rectangle shaved the tower and cut a notch into the sea, and repainting the sea left rock peaks as triangles. The Critic then scored 8/10 without counting elements. Redrawing an object must replace it, not layer on top.

## What Changes

- The canvas becomes an ordered list of named objects, each a list of shapes; the image is re-rendered from the list after every change.
- **BREAKING** Every drawing tool takes a required `name`. The first draw of a name in a round replaces that object; later draws of the same name that round add to it.
- New `delete_object(name)` tool.
- An object's later shapes are clipped to its first shape (stripes stay inside the tower).
- Snapshot/revert work on the object list.
- The Critic receives the object list (names + bounding boxes), counts each subject element before scoring, and asks for named objects to be redrawn or deleted, never for background-colored patches.
- The Painter prompt drops "paint over the old one first" and says to redraw objects by name.

## Capabilities

### New Capabilities
- none

### Modified Capabilities
- `drawing-canvas`: canvas built from named objects, replace-on-redraw rule, clipping, delete tool, snapshot of the object list.
- `painter-critic-loop`: Critic gets the object list, counts elements, and gives object-based next steps; Painter redraws by name.

## Impact

- `painter_critic/canvas.py`: object store, renderer, tool signatures, snapshot/restore.
- `painter_critic/agent.py`: object list in the Critic's input, round number available to tools.
- `painter_critic/prompts.py`: Painter and Critic instructions.
- `tests/test_canvas.py`, `tests/test_agent.py`: updated for named tools.
- Builds on the unarchived `improve-spatial-feedback` change (pixel counts, ruler); archive it first.
