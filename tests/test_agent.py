import asyncio
import io
from types import SimpleNamespace

from google.adk.models.llm_request import LlmRequest
from PIL import Image

from painter_critic import agent, canvas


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


def test_low_score_continues():
    assert route_after({"round": 3, "critique": "Score: 6/10"}) == "continue"


def test_too_early_to_stop():
    assert route_after({"round": 2, "critique": "Score: 9/10"}) == "continue"


def test_reverted_round_continues():
    assert route_after({"round": 4, "reverted_round": 4, "critique": "Score: 8/10"}) == "continue"


def test_missing_score_continues():
    assert route_after({"round": 4, "critique": "Looks great."}) == "continue"


def test_critic_gets_object_list():
    c = ctx("p7", {"round": 2})
    agent.start_painter_turn(c)
    canvas.fill_background("sky", "orange", c)
    canvas.draw_line("gull_1", 20, 20, 30, 25, "white", 2, c)
    assert "sky: x 0-199, y 0-199\ngull_1: x" in critic_texts(c)
