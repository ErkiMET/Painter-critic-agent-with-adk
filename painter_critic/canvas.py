"""Per-session 200x200 canvas and the Painter's drawing tools."""

import io

from google.adk.tools import ToolContext
from PIL import Image, ImageColor, ImageDraw, ImageFont

SIZE = 200
MARGIN = 40  # ruler strip on the top and left of model images, in output pixels
# shortcut: in-memory per process, lost on server restart; fine for one run per `adk web` session.
# Per session: ordered {object name: [(paint, color, clips)]}; the canvas is rendered from it.
_objects: dict[str, dict[str, list]] = {}
_canvases: dict[str, Image.Image] = {}
# Object list at the start of the current Painter turn, so the Critic can revert the round.
_snapshots: dict[str, dict[str, list]] = {}
# Names drawn since the last snapshot: the first draw of a name per round replaces the object.
_drawn: dict[str, set[str]] = {}
# Names whose first draw failed this round: locked until snapshot/restore so detail shapes can't replace the base.
_failed: dict[str, set[str]] = {}


def mark_failed(session_id: str, name: str) -> None:
    """Locks an object name for the rest of the round after a failed base draw.

    No-op if `name` is not a non-blank string or has already been validly drawn this round.
    Locks are isolated per `session_id`, idempotent, and reset on `snapshot()` or `restore()`.
    """
    if not isinstance(name, str) or not name.strip():
        return
    normalized = name.strip()
    if normalized not in _drawn.get(session_id, set()):
        _failed.setdefault(session_id, set()).add(normalized)


def get_canvas(session_id: str) -> Image.Image:
    if session_id not in _canvases:
        _canvases[session_id] = _render(_objects.get(session_id, {}))
    return _canvases[session_id]


def _render(objects: dict[str, list]) -> Image.Image:
    img = Image.new("RGB", (SIZE, SIZE), "white")
    for shapes in objects.values():
        _render_object(img, shapes)
    return img


def _render_object(img: Image.Image, shapes: list, ink=None) -> None:
    (paint, color, clips), rest = shapes[0], shapes[1:]
    paint(ImageDraw.Draw(img), color if ink is None else ink)
    if not rest:
        return
    layer = img.copy()
    d = ImageDraw.Draw(layer)
    for p, c, _ in rest:
        p(d, c if ink is None else ink)
    mask = Image.new("L", img.size, 255 if not clips else 0)
    if clips:  # details stay inside the object's filled first shape
        paint(ImageDraw.Draw(mask), 255)
    img.paste(layer, (0, 0), mask)


def _rerender(session_id: str) -> None:
    _canvases[session_id] = _render(_objects.get(session_id, {}))


def object_list(session_id: str) -> str:
    """One line per object in draw order: name and bounding box of its visible footprint."""
    lines = []
    for name, shapes in _objects.get(session_id, {}).items():
        mask = Image.new("L", (SIZE, SIZE), 0)
        _render_object(mask, shapes, 255)
        box = mask.getbbox()
        lines.append(f"{name}: x {box[0]}-{box[2] - 1}, y {box[1]}-{box[3] - 1}" if box else f"{name}: empty")
    return "\n".join(lines) or "(no objects)"


def canvas_png(session_id: str, scale: int = 1) -> bytes:
    return _png(get_canvas(session_id), scale)


def _png(img: Image.Image, scale: int = 1) -> bytes:
    if scale > 1:
        # NEAREST keeps each pixel a solid block; the model's own resize blurs thin shapes at 200px.
        img = _with_ruler(img.resize((SIZE * scale, SIZE * scale), Image.NEAREST), scale)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _with_ruler(big: Image.Image, scale: int) -> Image.Image:
    # Outside the canvas area, so the Critic can't mistake ruler lines for stray marks.
    out = Image.new("RGB", (big.width + MARGIN, big.height + MARGIN), "white")
    out.paste(big, (MARGIN, MARGIN))
    d, font = ImageDraw.Draw(out), ImageFont.load_default(size=16)
    for v in range(0, SIZE, 20):
        p = MARGIN + v * scale
        d.line([p, MARGIN - 8, p, MARGIN - 1], fill="dimgray", width=2)
        d.line([MARGIN - 8, p, MARGIN - 1, p], fill="dimgray", width=2)
        d.text((p + 2, 2), str(v), fill="black", font=font)
        d.text((2, p + 2), str(v), fill="black", font=font)
    return out


def _copy(objects: dict[str, list]) -> dict[str, list]:
    return {name: list(shapes) for name, shapes in objects.items()}


def snapshot(session_id: str) -> None:
    _snapshots[session_id] = _copy(_objects.get(session_id, {}))
    _drawn[session_id] = set()
    _failed[session_id] = set()


def _snapshot_canvas(session_id: str) -> Image.Image:
    snap = _snapshots.get(session_id)
    return get_canvas(session_id) if snap is None else _render(snap)


def snapshot_png(session_id: str, scale: int = 1) -> bytes:
    return _png(_snapshot_canvas(session_id), scale)


def changed_pixels(session_id: str) -> int:
    """Number of pixels that differ from the snapshot taken at the start of this round."""
    if session_id not in _snapshots:
        return SIZE * SIZE
    return _diff(_snapshot_canvas(session_id), get_canvas(session_id))


def _diff(a: Image.Image, b: Image.Image) -> int:
    return sum(x != y for x, y in zip(a.get_flattened_data(), b.get_flattened_data()))


def restore(session_id: str) -> bool:
    if session_id not in _snapshots:
        return False
    _objects[session_id] = _copy(_snapshots[session_id])
    _failed[session_id] = set()
    _rerender(session_id)
    return True


def _c(v: int) -> int:
    return max(0, min(SIZE - 1, int(v)))


def _box(x1: int, y1: int, x2: int, y2: int) -> list[int]:
    x1, y1, x2, y2 = _c(x1), _c(y1), _c(x2), _c(y2)
    return [min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)]


def _draw(tool_context: ToolContext, name: str, color: str, paint, done: str, clips: bool = False) -> str:
    if not name or not name.strip():
        return "Error: name is required, e.g. 'tower' or 'gull_1'."
    sid, name = tool_context.session.id, name.strip()
    if name in _failed.get(sid, set()):
        return f"Error: '{name}' was left unchanged this round after an earlier draw failed; redraw it next round."
    try:
        rgb = ImageColor.getrgb(color.strip())
    except ValueError:
        mark_failed(sid, name)
        return f"Error: invalid color '{color}'. Use a hex like '#ff8800' or a name like 'navy'."
    before = get_canvas(sid)
    objects, drawn = _objects.setdefault(sid, {}), _drawn.setdefault(sid, set())
    if name not in drawn:  # first draw this round: replace, keeping the object's place in the list
        objects[name] = []
        drawn.add(name)
    objects[name].append((paint, rgb, clips))
    return _apply(sid, before, f"{done[:-1]} as '{name}'.")


def _apply(sid: str, before: Image.Image, done: str) -> str:
    _rerender(sid)
    n = _diff(before, get_canvas(sid))
    if n == 0:
        return (f"{done} 0 pixels changed: that area already had this color, or the shape fell outside the "
                "object's first filled shape and was clipped (use a new object name for parts that stick out). "
                "Check the ruler and the image for where the target really is.")
    return f"{done} {n} pixels changed."


def delete_object(name: str, tool_context: ToolContext) -> str:
    """Removes the named object from the canvas, showing what is behind it. Use it for extra or unwanted objects.

    Args:
        name: Name of the object to remove, e.g. 'gull_3'.
    """
    sid, name = tool_context.session.id, name.strip()
    objects = _objects.get(sid, {})
    if name not in objects:
        return f"Error: no object named '{name}'. Existing objects: {', '.join(objects) or 'none'}."
    before = get_canvas(sid)
    del objects[name]
    _drawn.get(sid, set()).discard(name)
    _failed.get(sid, set()).discard(name)
    return _apply(sid, before, f"Deleted '{name}'.")


def draw_rectangle(name: str, x1: int, y1: int, x2: int, y2: int, color: str, filled: bool, tool_context: ToolContext) -> str:
    """Draws a rectangle between corners (x1, y1) and (x2, y2) on the 200x200 canvas (0,0 is top-left).

    Args:
        name: Object this shape belongs to, e.g. 'tower' or 'gull_1'. The first draw of a name in a round replaces
            that object; later draws of it this round add details, clipped to its first filled shape.
        x1, y1, x2, y2: Corner coordinates, 0-199.
        color: Hex like '#ff8800' or a color name like 'navy'.
        filled: True for a solid rectangle, False for an outline.
    """
    box = _box(x1, y1, x2, y2)
    return _draw(tool_context, name, color, lambda d, c: d.rectangle(box, fill=c if filled else None, outline=c, width=2),
                 f"Drew {'filled' if filled else 'outlined'} {color} rectangle {box}.", filled)


def draw_ellipse(name: str, x1: int, y1: int, x2: int, y2: int, color: str, filled: bool, tool_context: ToolContext) -> str:
    """Draws an ellipse inside the bounding box (x1, y1)-(x2, y2) on the 200x200 canvas (0,0 is top-left).

    Args:
        name: Object this shape belongs to, e.g. 'tower' or 'gull_1'. The first draw of a name in a round replaces
            that object; later draws of it this round add details, clipped to its first filled shape.
        x1, y1, x2, y2: Bounding box corners, 0-199.
        color: Hex like '#ff8800' or a color name like 'navy'.
        filled: True for a solid ellipse, False for an outline.
    """
    box = _box(x1, y1, x2, y2)
    return _draw(tool_context, name, color, lambda d, c: d.ellipse(box, fill=c if filled else None, outline=c, width=2),
                 f"Drew {'filled' if filled else 'outlined'} {color} ellipse in {box}.", filled)


def draw_line(name: str, x1: int, y1: int, x2: int, y2: int, color: str, width: int, tool_context: ToolContext) -> str:
    """Draws a straight line from (x1, y1) to (x2, y2) on the 200x200 canvas (0,0 is top-left).

    Args:
        name: Object this shape belongs to, e.g. 'tower' or 'gull_1'. The first draw of a name in a round replaces
            that object; later draws of it this round add details, clipped to its first filled shape.
        x1, y1, x2, y2: End point coordinates, 0-199.
        color: Hex like '#ff8800' or a color name like 'navy'.
        width: Line thickness in pixels, 1-20.
    """
    pts = [_c(x1), _c(y1), _c(x2), _c(y2)]
    w = max(1, min(20, int(width)))
    return _draw(tool_context, name, color, lambda d, c: d.line(pts, fill=c, width=w),
                 f"Drew {color} line {pts[:2]} -> {pts[2:]} width {w}.")


def draw_polygon(name: str, points: list[int], color: str, filled: bool, tool_context: ToolContext) -> str:
    """Draws a polygon through the given points on the 200x200 canvas (0,0 is top-left).

    Args:
        name: Object this shape belongs to, e.g. 'tower' or 'gull_1'. The first draw of a name in a round replaces
            that object; later draws of it this round add details, clipped to its first filled shape.
        points: Flat list of coordinates [x1, y1, x2, y2, x3, y3, ...], at least 3 points, each 0-199.
        color: Hex like '#ff8800' or a color name like 'navy'.
        filled: True for a solid polygon, False for an outline.
    """
    if len(points) < 6 or len(points) % 2:
        mark_failed(tool_context.session.id, name)
        return "Error: points must be a flat list of at least 3 (x, y) pairs, e.g. [10, 10, 50, 10, 30, 40]."
    pts = [(_c(points[i]), _c(points[i + 1])) for i in range(0, len(points), 2)]
    return _draw(tool_context, name, color, lambda d, c: d.polygon(pts, fill=c if filled else None, outline=c, width=2),
                 f"Drew {'filled' if filled else 'outlined'} {color} polygon with {len(pts)} points.", filled)


def draw_polyline(name: str, points: list[int], color: str, width: int, tool_context: ToolContext) -> str:
    """Draws connected line segments through the given points in one call (e.g. a V-shaped gull or a ridge line).

    Args:
        name: Object this shape belongs to, e.g. 'tower' or 'gull_1'. The first draw of a name in a round replaces
            that object; later draws of it this round add details, clipped to its first filled shape.
        points: Flat list of coordinates [x1, y1, x2, y2, ...], at least 2 points, each 0-199.
        color: Hex like '#ff8800' or a color name like 'navy'.
        width: Line thickness in pixels, 1-20.
    """
    if len(points) < 4 or len(points) % 2:
        mark_failed(tool_context.session.id, name)
        return "Error: points must be a flat list of at least 2 (x, y) pairs, e.g. [130, 35, 136, 40, 142, 35]."
    pts = [(_c(points[i]), _c(points[i + 1])) for i in range(0, len(points), 2)]
    w = max(1, min(20, int(width)))
    return _draw(tool_context, name, color, lambda d, c: d.line(pts, fill=c, width=w, joint="curve"),
                 f"Drew {color} polyline with {len(pts)} points width {w}.")


def draw_gradient(name: str, x1: int, y1: int, x2: int, y2: int, top_color: str, bottom_color: str,
                  tool_context: ToolContext) -> str:
    """Fills the box (x1, y1)-(x2, y2) with a vertical gradient from top_color to bottom_color, e.g. a sunset sky or sea.

    Args:
        name: Object this shape belongs to, e.g. 'sky' or 'sea'. The first draw of a name in a round replaces
            that object; later draws of it this round add details on top.
        x1, y1, x2, y2: Box corners, 0-199.
        top_color: Color of the top row. Hex like '#ff8800' or a color name like 'navy'.
        bottom_color: Color of the bottom row, same format.
    """
    try:
        bottom = ImageColor.getrgb(bottom_color.strip())
    except ValueError:
        mark_failed(tool_context.session.id, name)
        return f"Error: invalid color '{bottom_color}'. Use a hex like '#ff8800' or a name like 'navy'."
    box = _box(x1, y1, x2, y2)
    span = max(1, box[3] - box[1])

    def paint(d, c):
        if isinstance(c, int):  # object_list renders a single-ink mask
            d.rectangle(box, fill=c)
            return
        for y in range(box[1], box[3] + 1):
            t = (y - box[1]) / span
            d.line([box[0], y, box[2], y], fill=tuple(round(a + (b - a) * t) for a, b in zip(c[:3], bottom[:3])))

    return _draw(tool_context, name, top_color, paint, f"Drew {top_color} -> {bottom_color} gradient in {box}.")


def fill_background(name: str, color: str, tool_context: ToolContext) -> str:
    """Fills the whole canvas with one color as a background object (e.g. name 'sky'). Use it first; later objects are drawn over it.

    Args:
        name: Object this shape belongs to, e.g. 'tower' or 'gull_1'. The first draw of a name in a round replaces
            that object; later draws of it this round add details, clipped to its first filled shape.
        color: Hex like '#ff8800' or a color name like 'navy'.
    """
    return _draw(tool_context, name, color, lambda d, c: d.rectangle([0, 0, SIZE - 1, SIZE - 1], fill=c),
                 f"Filled background with {color}.")


DRAWING_TOOLS = [draw_gradient, draw_rectangle, draw_ellipse, draw_line, draw_polyline, draw_polygon, fill_background,
                 delete_object]
