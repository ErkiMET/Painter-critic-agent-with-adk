import io
from types import SimpleNamespace

from PIL import Image

from painter_critic import canvas


def ctx(sid):
    return SimpleNamespace(session=SimpleNamespace(id=sid))


def test_filled_rectangle():
    assert "Error" not in canvas.draw_rectangle("obj", 10, 10, 50, 50, "red", True, ctx("a"))
    img = canvas.get_canvas("a")
    assert all(img.getpixel((x, y)) == (255, 0, 0) for x in range(10, 51) for y in range(10, 51))


def test_clamped_line():
    result = canvas.draw_line("obj", -20, 100, 250, 100, "navy", 1, ctx("b"))
    assert "[0, 100] -> [199, 100]" in result
    img = canvas.get_canvas("b")
    assert img.getpixel((0, 100)) == img.getpixel((199, 100)) == (0, 0, 128)


def test_invalid_color_leaves_canvas_unchanged():
    before = canvas.canvas_png("c")
    result = canvas.draw_ellipse("obj", 0, 0, 100, 100, "notacolor", True, ctx("c"))
    assert "Error" in result and "notacolor" in result
    assert canvas.canvas_png("c") == before


def test_sessions_isolated():
    canvas.draw_rectangle("obj", 0, 0, 199, 199, "red", True, ctx("d"))
    assert canvas.get_canvas("e").getpixel((100, 100)) == (255, 255, 255)


def test_restore_undoes_round():
    canvas.snapshot("f")
    canvas.draw_rectangle("obj", 10, 10, 50, 50, "red", True, ctx("f"))
    assert canvas.restore("f")
    assert canvas.get_canvas("f").getpixel((30, 30)) == (255, 255, 255)


def test_restore_without_snapshot():
    canvas.draw_rectangle("obj", 10, 10, 50, 50, "red", True, ctx("g"))
    assert not canvas.restore("g")
    assert canvas.get_canvas("g").getpixel((30, 30)) == (255, 0, 0)


def test_model_png_upscaled_without_blending():
    canvas.draw_ellipse("obj", 10, 10, 120, 90, "red", True, ctx("m"))
    big = Image.open(io.BytesIO(canvas.canvas_png("m", 4))).convert("RGB")
    big = big.crop((canvas.MARGIN, canvas.MARGIN, big.width, big.height))
    assert big.size == (800, 800)
    assert {c for _, c in big.getcolors()} == {c for _, c in canvas.get_canvas("m").getcolors()}


def test_changed_pixels_counts_against_snapshot():
    canvas.snapshot("u")
    assert canvas.changed_pixels("u") == 0
    canvas.draw_rectangle("obj", 0, 0, 9, 9, "black", True, ctx("u"))
    assert canvas.changed_pixels("u") == 100


def test_tool_reports_changed_pixels():
    assert "100 pixels changed" in canvas.draw_rectangle("obj", 10, 10, 19, 19, "red", True, ctx("n1"))
    canvas.fill_background("obj", "orange", ctx("n2"))
    assert "0 pixels changed: that area already had this color" in canvas.draw_rectangle("obj", 5, 5, 9, 9, "orange", True, ctx("n2"))


def test_model_png_has_ruler_outside_canvas():
    canvas.draw_ellipse("obj", 10, 10, 120, 90, "red", True, ctx("r"))
    big = Image.open(io.BytesIO(canvas.canvas_png("r", 4))).convert("RGB")
    assert big.size == (800 + canvas.MARGIN, 800 + canvas.MARGIN)
    plain = canvas.get_canvas("r").resize((800, 800), Image.NEAREST)
    assert big.crop((canvas.MARGIN, canvas.MARGIN, big.width, big.height)).tobytes() == plain.tobytes()
    assert Image.open(io.BytesIO(canvas.canvas_png("r"))).size == (200, 200)


def test_shape_stored_under_name():
    canvas.draw_rectangle("tower", 10, 10, 20, 20, "red", True, ctx("o1"))
    assert canvas.object_list("o1") == "tower: x 10-20, y 10-20"
    assert canvas.get_canvas("o1").getpixel((15, 15)) == (255, 0, 0)


def test_redraw_in_new_round_replaces_object():
    c = ctx("o2")
    canvas.fill_background("sky", "orange", c)
    canvas.draw_line("gull_1", 35, 30, 45, 30, "white", 2, c)
    canvas.snapshot("o2")  # next round
    canvas.draw_line("gull_1", 25, 20, 35, 20, "white", 2, c)
    img = canvas.get_canvas("o2")
    assert img.getpixel((40, 30)) == (255, 165, 0) and img.getpixel((30, 20)) == (255, 255, 255)


def test_several_shapes_in_one_round_and_order_kept():
    c = ctx("o3")
    for name in ["sky", "sea", "tower"]:
        canvas.draw_rectangle(name, 0, 0, 50, 50, "blue", True, c)
    canvas.draw_rectangle("tower", 0, 10, 50, 12, "red", True, c)
    canvas.snapshot("o3")
    canvas.draw_rectangle("sea", 0, 0, 199, 199, "navy", True, c)
    assert [l.split(":")[0] for l in canvas.object_list("o3").splitlines()] == ["sky", "sea", "tower"]
    assert len(canvas._objects["o3"]["tower"]) == 2
    assert canvas.get_canvas("o3").getpixel((5, 11)) == (255, 0, 0)  # tower still over the redrawn sea


def test_details_clipped_to_filled_first_shape():
    c = ctx("o4")
    canvas.draw_polygon("tower", [90, 40, 110, 40, 120, 130, 80, 130], "white", True, c)
    canvas.draw_rectangle("tower", 60, 60, 140, 70, "red", True, c)
    img = canvas.get_canvas("o4")
    assert img.getpixel((100, 65)) == (255, 0, 0) and img.getpixel((70, 65)) == (255, 255, 255)
    assert canvas.object_list("o4") == "tower: x 80-120, y 40-130"


def test_line_objects_not_clipped():
    c = ctx("o5")
    canvas.draw_line("gull_1", 20, 20, 30, 25, "black", 2, c)
    canvas.draw_line("gull_1", 30, 25, 40, 20, "black", 2, c)
    assert canvas.get_canvas("o5").getpixel((38, 21)) == (0, 0, 0)


def test_delete_object():
    c = ctx("o6")
    canvas.draw_rectangle("gull_3", 10, 10, 20, 20, "red", True, c)
    assert "Deleted 'gull_3'" in canvas.delete_object("gull_3", c)
    assert canvas.get_canvas("o6").getpixel((15, 15)) == (255, 255, 255)
    assert "Existing objects: none" in canvas.delete_object("gull_9", c)


def test_gradient_blends_top_to_bottom():
    assert "Error" not in canvas.draw_gradient("sky", 0, 0, 199, 99, "#000000", "#ffffff", ctx("g1"))
    img = canvas.get_canvas("g1")
    assert img.getpixel((50, 0)) == (0, 0, 0) and img.getpixel((50, 99)) == (255, 255, 255)
    assert 0 < img.getpixel((50, 50))[0] < 255
    assert img.getpixel((50, 100)) == (255, 255, 255) and img.getpixel((50, 98)) != (255, 255, 255)
    assert canvas.object_list("g1") == "sky: x 0-199, y 0-99"


def test_gradient_zero_height_draws_one_row():
    assert "Error" not in canvas.draw_gradient("line", 0, 50, 199, 50, "red", "blue", ctx("g2"))
    assert canvas.get_canvas("g2").getpixel((10, 50)) == (255, 0, 0)
    assert canvas.object_list("g2") == "line: x 0-199, y 50-50"


def test_gradient_invalid_bottom_color_leaves_canvas_unchanged():
    before = canvas.canvas_png("g3")
    result = canvas.draw_gradient("sky", 0, 0, 199, 99, "orange", "notacolor", ctx("g3"))
    assert "Error" in result and "notacolor" in result
    assert canvas.canvas_png("g3") == before and canvas.object_list("g3") == "(no objects)"


def test_polyline_draws_v_gull_in_one_call():
    assert "Error" not in canvas.draw_polyline("gull_1", [130, 35, 136, 40, 142, 35], "black", 2, ctx("p1"))
    img = canvas.get_canvas("p1")
    assert img.getpixel((133, 37)) == (0, 0, 0) and img.getpixel((139, 37)) == (0, 0, 0)


def test_polyline_clamps_points():
    canvas.draw_polyline("ridge", [-50, 100, 100, 100, 300, 100], "black", 1, ctx("p2"))
    img = canvas.get_canvas("p2")
    assert img.getpixel((0, 100)) == img.getpixel((199, 100)) == (0, 0, 0)


def test_polyline_rejects_bad_points():
    for points in ([10, 20], [10, 20, 30]):
        result = canvas.draw_polyline("gull_1", points, "black", 2, ctx("p3"))
        assert "Error" in result and "(x, y)" in result
    assert canvas.object_list("p3") == "(no objects)"


def test_new_tools_registered():
    names = [tool.__name__ for tool in canvas.DRAWING_TOOLS]
    assert "draw_gradient" in names and "draw_polyline" in names and len(names) == 8


def test_restore_undoes_deletion():
    c = ctx("o7")
    canvas.draw_rectangle("gull_2", 10, 10, 20, 20, "red", True, c)
    canvas.snapshot("o7")
    canvas.delete_object("gull_2", c)
    assert canvas.restore("o7")
    assert "gull_2" in canvas.object_list("o7") and canvas.get_canvas("o7").getpixel((15, 15)) == (255, 0, 0)


def test_clipped_shape_reports_clipping_hint():
    c = ctx("o8")
    canvas.draw_rectangle("lantern", 45, 35, 55, 45, "yellow", True, c)
    result = canvas.draw_polygon("lantern", [40, 34, 50, 20, 60, 34], "black", True, c)
    assert "0 pixels changed" in result and "clipped" in result


def test_whitespace_color_and_delete_name_trimmed():
    c = ctx("o9")
    assert "Error" not in canvas.draw_gradient("sky", 0, 0, 10, 10, " #ff8800 ", " navy ", c)
    assert "Deleted 'sky'" in canvas.delete_object(" sky ", c)


def test_failed_validation_locks_existing_object_for_round():
    for sid, fail_call in [
        ("f1a", lambda c: canvas.draw_rectangle("tower", 40, 40, 60, 120, "notacolor", True, c)),
        ("f1b", lambda c: canvas.draw_polygon("tower", [40, 40, 60, 40], "white", True, c)),
        ("f1c", lambda c: canvas.draw_polyline("tower", [40, 40], "white", 2, c)),
        ("f1d", lambda c: canvas.draw_gradient("tower", 40, 40, 60, 120, "white", "notacolor", c)),
    ]:
        c = ctx(sid)
        canvas.draw_rectangle("tower", 40, 40, 60, 120, "blue", True, c)
        before = canvas.canvas_png(sid)
        canvas.snapshot(sid)
        assert "Error" in fail_call(c)
        followup = canvas.draw_rectangle("tower", 40, 60, 60, 70, "red", True, c)
        assert "Error" in followup and "tower" in followup and "left unchanged this round" in followup
        assert canvas.canvas_png(sid) == before


def test_failed_first_draw_on_new_object_prevents_partial_creation():
    c = ctx("f2")
    assert "Error" in canvas.draw_polygon("tower", [10, 10, 20, 20], "white", True, c)
    followup = canvas.draw_rectangle("tower", 10, 10, 30, 30, "red", True, c)
    assert "Error" in followup and "left unchanged this round" in followup
    assert canvas.object_list("f2") == "(no objects)"


def test_other_objects_remain_drawable_when_one_is_locked():
    c = ctx("f3")
    canvas.draw_rectangle("tower", 40, 40, 60, 120, "blue", True, c)
    canvas.snapshot("f3")
    assert "Error" in canvas.draw_rectangle("tower", 40, 40, 60, 120, "badcolor", True, c)
    assert "Error" not in canvas.draw_line("gull_1", 10, 10, 20, 15, "black", 2, c)
    assert "gull_1" in canvas.object_list("f3")


def test_lock_resets_on_snapshot_and_restore():
    c = ctx("f4")
    canvas.draw_rectangle("tower", 40, 40, 60, 120, "blue", True, c)
    canvas.snapshot("f4")
    canvas.mark_failed("f4", "tower")
    assert "Error" in canvas.draw_rectangle("tower", 40, 40, 60, 120, "red", True, c)
    assert canvas.restore("f4")
    assert "Error" not in canvas.draw_rectangle("tower", 40, 40, 60, 120, "green", True, c)
    assert canvas.get_canvas("f4").getpixel((50, 80)) == (0, 128, 0)

    canvas.snapshot("f4")
    canvas.mark_failed("f4", "tower")
    assert "Error" in canvas.draw_rectangle("tower", 40, 40, 60, 120, "red", True, c)
    canvas.snapshot("f4")
    assert "Error" not in canvas.draw_rectangle("tower", 40, 40, 60, 120, "red", True, c)
    assert canvas.get_canvas("f4").getpixel((50, 80)) == (255, 0, 0)


def test_detail_failure_after_valid_base_does_not_lock_object():
    c = ctx("f5")
    canvas.draw_rectangle("tower", 40, 40, 60, 120, "blue", True, c)
    canvas.snapshot("f5")
    assert "Error" not in canvas.draw_rectangle("tower", 40, 40, 60, 120, "white", True, c)
    assert "Error" in canvas.draw_rectangle("tower", 40, 60, 60, 70, "badcolor", True, c)
    assert "Error" not in canvas.draw_rectangle("tower", 40, 60, 60, 70, "red", True, c)
    assert canvas.get_canvas("f5").getpixel((50, 65)) == (255, 0, 0)


def test_delete_object_error_does_not_lock_and_valid_delete_clears_lock():
    c = ctx("f6")
    assert "Error" in canvas.delete_object("tower", c)
    assert "Error" not in canvas.draw_rectangle("tower", 40, 40, 60, 120, "blue", True, c)
    canvas.snapshot("f6")
    canvas.mark_failed("f6", "tower")
    assert "Deleted 'tower'" in canvas.delete_object("tower", c)
    assert "Error" not in canvas.draw_rectangle("tower", 40, 40, 60, 120, "red", True, c)
    assert canvas.get_canvas("f6").getpixel((50, 80)) == (255, 0, 0)


def test_failed_locks_isolated_per_session_and_ignore_blank_or_non_string():
    ca, cb = ctx("f7a"), ctx("f7b")
    canvas.mark_failed("f7a", "tower")
    assert "Error" in canvas.draw_rectangle("tower", 10, 10, 20, 20, "red", True, ca)
    assert "Error" not in canvas.draw_rectangle("tower", 10, 10, 20, 20, "red", True, cb)

    for bad_name in ("", "   ", None, 123):
        canvas.mark_failed("f7b", bad_name)  # must not raise or lock anything
    assert "Error" not in canvas.draw_rectangle("other", 30, 30, 40, 40, "blue", True, cb)
