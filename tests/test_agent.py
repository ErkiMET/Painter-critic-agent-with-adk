import asyncio
import io
from types import SimpleNamespace

from google.adk.models.llm_request import LlmRequest
from google.adk.tools import FunctionTool
from PIL import Image

from painter_critic import agent, canvas, prompts


def ctx(sid, state):
    return SimpleNamespace(session=SimpleNamespace(id=sid), state=state, actions=SimpleNamespace(route=None))


def test_painter_turn_snapshots_canvas():
    c = ctx("p1", {})
    canvas.draw_rectangle("obj", 0, 0, 20, 20, "blue", True, c)
    agent.start_painter_turn(c)
    assert c.state["round"] == 1
    assert canvas.snapshot_png("p1") == canvas.canvas_png("p1")


def test_critic_gets_before_and_after_images():
    c = ctx("p2", {"round": 2})
    agent.start_painter_turn(c)
    canvas.draw_rectangle("obj", 0, 0, 20, 20, "red", True, c)
    req = LlmRequest()
    agent.inject_before_after(c, req)
    images = [p.inline_data.data for p in req.contents[-1].parts if p.inline_data]
    assert images == [canvas.snapshot_png("p2", 4), canvas.canvas_png("p2", 4)] and images[0] != images[1]
    assert Image.open(io.BytesIO(images[1])).size == (840, 840)


def critic_texts(c):
    agent.count_changes(c)
    req = LlmRequest()
    agent.inject_before_after(c, req)
    return " ".join(p.text for p in req.contents[-1].parts if p.text)


def test_no_change_round_gets_notice():
    c = ctx("p4", {"round": 2})
    agent.start_painter_turn(c)
    canvas.draw_rectangle("obj", 0, 0, 20, 20, "white", True, c)  # white on white: no pixel changes
    assert "pixel-identical" in critic_texts(c)
    agent.revert_round(c)
    assert c.state["changed_pixels"] == 0  # counted before the revert, not recomputed by it


def test_visible_change_has_no_notice():
    c = ctx("p5", {"round": 2})
    agent.start_painter_turn(c)
    canvas.draw_rectangle("obj", 0, 0, 20, 20, "red", True, c)
    texts = critic_texts(c)
    assert "pixel-identical" not in texts and "differs from BEFORE in 441 pixels" in texts


def test_saved_round_image_stays_200(tmp_path, monkeypatch):
    monkeypatch.setattr(agent, "OUTPUT_DIR", tmp_path)
    c = ctx("p6", {"round": 1})
    c.save_artifact = lambda name, part: asyncio.sleep(0)
    asyncio.run(agent.save_round_image(c))
    assert Image.open(tmp_path / "round_001.png").size == (200, 200)


def test_revert_round_restores_and_keeps_route():
    c = ctx("p3", {"round": 1})
    agent.start_painter_turn(c)
    before = canvas.canvas_png("p3")
    canvas.draw_rectangle("obj", 0, 0, 20, 20, "red", True, c)
    assert "reverted" in agent.revert_round(c)
    assert c.state["reverted_round"] == 1
    assert canvas.canvas_png("p3") == before
    assert c.actions.route is None  # default edge -> next_round


def route_after(state):
    c = SimpleNamespace(state=state, route=None)
    agent.next_round(c)
    return c.route


def test_passing_score_ends_run():
    assert route_after({"round": 5, "critique": "Score: 6/10 earlier... Score: 8/10"}) == "end"
    assert route_after({"round": 5, "critique": "**Score:** 8/10"}) == "end"
    assert route_after({"round": 5, "critique": "**Score**: 8.5/10"}) == "end"


def test_low_score_continues():
    assert route_after({"round": 3, "critique": "Score: 6/10"}) == "continue"


def test_too_early_to_stop():
    assert route_after({"round": 2, "critique": "Score: 9/10"}) == "continue"


def test_reverted_round_continues():
    assert route_after({"round": 4, "reverted_round": 4, "critique": "Score: 8/10"}) == "continue"


def test_missing_score_continues():
    assert route_after({"round": 4, "critique": "Looks great."}) == "continue"


def test_painter_has_new_tools():
    names = [tool.__name__ for tool in agent.painter.tools]
    assert "draw_gradient" in names and "draw_polyline" in names


def test_painter_instruction_budget_order_and_naming():
    text = prompts.PAINTER_INSTRUCTION
    assert "at most 16 tool calls in round 1" in text and "at most 10 tool calls in later rounds" in text
    assert text.index("sky (") < text.index("sun (") < text.index("sea (")
    assert "own name" in text and "lantern (" in text and "cap (" in text


def test_painter_gets_object_list_when_non_empty():
    c = ctx("p8", {"round": 1})
    req1 = LlmRequest()
    agent.inject_canvas(c, req1)
    assert "Objects on the canvas" not in " ".join(p.text for p in req1.contents[-1].parts if p.text)
    canvas.draw_rectangle("tower", 40, 40, 60, 120, "white", True, c)
    c.state["round"] = 2
    req2 = LlmRequest()
    agent.inject_canvas(c, req2)
    texts = " ".join(p.text for p in req2.contents[-1].parts if p.text)
    assert "Objects on the canvas" in texts and "tower: x 40-60, y 40-120" in texts


def test_critic_caps_flat_shapes():
    text = prompts.CRITIC_INSTRUCTION
    assert "flat" in text and "at most 7" in text


def test_critic_gets_object_list():
    c = ctx("p7", {"round": 2})
    agent.start_painter_turn(c)
    canvas.fill_background("sky", "orange", c)
    canvas.draw_line("gull_1", 20, 20, 30, 25, "white", 2, c)
    assert "sky: x 0-199, y 0-199\ngull_1: x" in critic_texts(c)


def test_painter_wires_guard_failed_draw_callback():
    assert agent.painter.after_tool_callback is agent.guard_failed_draw


def test_guard_failed_draw_blocks_stripe_after_missing_color_in_adk_tool():
    c = ctx("p9", {"round": 1})
    agent.start_painter_turn(c)
    canvas.draw_polygon("tower", [90, 40, 110, 40, 120, 130, 80, 130], "white", True, c)
    before = canvas.canvas_png("p9")

    c.state["round"] = 2
    agent.start_painter_turn(c)
    poly_tool = FunctionTool(canvas.draw_polygon)
    bad_args = {"name": "tower", "points": [90, 40, 110, 40, 120, 130, 80, 130], "filled": True}
    resp = asyncio.run(poly_tool.run_async(args=bad_args, tool_context=c))
    assert isinstance(resp, dict) and "error" in resp
    assert agent.guard_failed_draw(poly_tool, bad_args, c, resp) is None

    followup = canvas.draw_rectangle("tower", 80, 60, 120, 70, "red", True, c)
    assert "Error" in followup and "tower" in followup and "left unchanged this round" in followup
    assert canvas.canvas_png("p9") == before


def test_guard_failed_draw_edge_cases():
    c = ctx("p10", {"round": 1})
    agent.start_painter_turn(c)
    draw_tool = SimpleNamespace(name="draw_rectangle")
    delete_tool = SimpleNamespace(name="delete_object")

    # delete_object errors must not lock the object
    assert agent.guard_failed_draw(delete_tool, {"name": "tower"}, c, "Error: no object named 'tower'.") is None
    assert "Error" not in canvas.draw_rectangle("tower", 10, 10, 30, 30, "blue", True, c)

    # successful responses must not lock the object
    agent.start_painter_turn(c)
    assert agent.guard_failed_draw(draw_tool, {"name": "tower"}, c, "Drew filled red rectangle.") is None
    assert agent.guard_failed_draw(draw_tool, {"name": "tower"}, c, {"result": "ok"}) is None
    assert "Error" not in canvas.draw_rectangle("tower", 10, 10, 30, 30, "green", True, c)

    # missing, blank, or non-string names must not raise or lock anything
    agent.start_painter_turn(c)
    for bad_args in ({}, {"name": ""}, {"name": "   "}, {"name": None}, {"name": 42}):
        assert agent.guard_failed_draw(draw_tool, bad_args, c, {"error": "bad args"}) is None
    assert "Error" not in canvas.draw_rectangle("other", 50, 50, 60, 60, "red", True, c)

    # "Error:" string response on a drawing tool locks the object
    assert agent.guard_failed_draw(draw_tool, {"name": "tower"}, c, "Error: invalid color 'bad'.") is None
    assert "left unchanged this round" in canvas.draw_rectangle("tower", 10, 10, 30, 30, "red", True, c)
