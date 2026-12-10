# Design

## Context

`canvas.py` keeps one PIL image per session and the tools draw straight onto it; snapshot/restore copy the image. Requirements are in the spec deltas; motivation in proposal.md.

## Goals / Non-Goals

**Goals:** redraw replaces, no leftovers; keep tool count, pixel diff, ruler, NO_CHANGE notice and stop rule as they are.

**Non-Goals:** gradients or new shape types; moving objects in the draw order; persistence across server restarts.

## Decisions

- **Store:** per session a `dict[name, list[shape]]` (insertion order = draw order). A shape is a small dict (`kind`, coords, color, filled/width). Rendering draws all objects from scratch onto a white image; at 200x200 this is cheap. Alternative, keeping the raster and erasing old shapes, cannot know what was behind them.
- **Replace rule (a):** a per-session set of names drawn this round, cleared when the Painter turn starts (same place as `snapshot`). A draw whose name is not in the set clears the object's shapes first. Chosen over "always add + delete first" (the model skips the erase, see run8 gulls) and over one `set_object` call with nested shapes (Gemma 31B handles flat args more reliably).
- **Clipping:** if the first shape is a filled rect/ellipse/polygon, render it into an `L` mask and paste later shapes through that mask. Lines, outlines and `fill_background` give no mask, so a two-line gull is not clipped.
- **`fill_background`:** stays as a tool and stores a full-canvas fill under its name (e.g. `sky`).
- **Snapshot/restore:** deep-copy the object dict instead of the image; the round's image is re-rendered on restore.
- **Object list for the Critic:** code builds lines like `sea: x 0-199, y 110-199` from each object's rendered footprint (`getbbox` on a per-object mask), appended to the existing "Measured: ..." text.
- **Prompts:** Painter: remove "first paint over the old one", add naming, redraw-by-name and delete. Critic: count each subject element, next steps name an object, never a background-colored patch.

## Risks / Trade-offs

- [Painter reuses a name for a different thing, e.g. draws gull 2 as `gull_1`] → redraw replaces the first gull; the Critic's count and object list surface it.
- [Painter invents many tiny objects instead of reusing names] → Critic sees the list and can ask to delete extras.
- [A redrawn object stays under objects drawn after it, e.g. rocks over a new tower base] → accepted; the Critic can ask to redraw the covering object smaller.

## Migration Plan

Archive `improve-spatial-feedback` first; this change modifies the same spec files. Existing outputs are unaffected.
