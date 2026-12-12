"""Painter-Critic drawing loop as an ADK Workflow graph.

START -> painter -> critic -> next_round --"end"--> done
            ^                         |
            '-------"continue"--------'
"""

import os
import re
from pathlib import Path

from dotenv import load_dotenv
from google.adk.agents import LlmAgent
from google.adk.agents.callback_context import CallbackContext
from google.adk.models.lite_llm import LiteLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.tools import ToolContext
from google.adk.workflow import START, Workflow
from google.genai import types

from .canvas import DRAWING_TOOLS, canvas_png, changed_pixels, mark_failed, object_list, restore, snapshot, snapshot_png
from .prompts import CRITIC_INSTRUCTION, NO_CHANGE_NOTICE, PAINTER_INSTRUCTION

MAX_ROUNDS = 30
STOP_SCORE = 8
MODEL_SCALE = 4  # images reach the model as 800x800 plus a ruler margin; the canvas itself stays 200x200
SCORE_RE = re.compile(r"score\*{0,2}:\*{0,2}\s*(\d+(?:\.\d+)?)\s*/\s*10", re.IGNORECASE)
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "outputs"

load_dotenv(Path(__file__).resolve().parent / ".env")
API_KEY = os.environ.get("LEHMUS_API_KEY")
if not API_KEY:
    raise RuntimeError("LEHMUS_API_KEY is not set. Put it in painter_critic/.env (see .env.example).")

MODEL = LiteLlm(
    model="openai/jwwqblcgkizlhxjjbkcp",  # Gemma 4 31B on Lehmus
    api_base="https://api.lehmus-ai.oulu.fi/v1",
    api_key=API_KEY,
)


def start_painter_turn(callback_context: CallbackContext):
    if "round" not in callback_context.state:
        callback_context.state["round"] = 1
    snapshot(callback_context.session.id)


def guard_failed_draw(tool, args: dict, tool_context: ToolContext, tool_response) -> None:
    """Marks a target object failed for the round when a drawing tool returns an error.

    Ignores `delete_object`, non-error responses, and missing, non-string, or blank `name` args.
    Always returns `None` so ADK forwards `tool_response` unchanged.
    """
    if getattr(tool, "name", None) == "delete_object":
        return None
    is_error = (
        (isinstance(tool_response, dict) and "error" in tool_response)
        or (isinstance(tool_response, str) and tool_response.startswith("Error:"))
    )
    if is_error and isinstance(args, dict):
        mark_failed(tool_context.session.id, args.get("name"))
    return None


def inject_canvas(callback_context: CallbackContext, llm_request: LlmRequest):
    # Only on the first model call of a turn; follow-ups after tool calls skip it to save vision cost.
    if any(p.function_response for c in llm_request.contents for p in (c.parts or [])):
        return None
    sid = callback_context.session.id
    parts = [
        types.Part(text=f"Current canvas, round {callback_context.state['round']} "
                        f"(shown at {MODEL_SCALE}x zoom; the ruler numbers are canvas coordinates 0-199):"),
        types.Part.from_bytes(data=canvas_png(sid, MODEL_SCALE), mime_type="image/png"),
    ]
    objs = object_list(sid)
    if objs != "(no objects)":
        parts.append(types.Part(text=f"Objects on the canvas, back to front (name: bounding box):\n{objs}"))
    llm_request.contents.append(types.Content(role="user", parts=parts))
    return None


def count_changes(callback_context: CallbackContext):
    # Once per Critic turn, before revert_round can run, so a revert never resets the count.
    callback_context.state["changed_pixels"] = changed_pixels(callback_context.session.id)


def inject_before_after(callback_context: CallbackContext, llm_request: LlmRequest):
    # On every call: after revert_round the Critic writes its critique in a follow-up call and still needs the images.
    sid = callback_context.session.id
    parts = [
        types.Part(text="BEFORE: canvas before this round's Painter turn (ruler numbers are canvas coordinates 0-199):"),
        types.Part.from_bytes(data=snapshot_png(sid, MODEL_SCALE), mime_type="image/png"),
        types.Part(text=f"AFTER: canvas after the Painter's turn, round {callback_context.state['round']}:"),
        types.Part.from_bytes(data=canvas_png(sid, MODEL_SCALE), mime_type="image/png"),
    ]
    # Measured, not judged: the Critic once reverted rounds it wrongly called "identical".
    n = callback_context.state.get("changed_pixels", 0)
    parts.append(types.Part(text=NO_CHANGE_NOTICE if n == 0 else f"Measured: AFTER differs from BEFORE in {n} pixels."))
    parts.append(types.Part(text=f"Objects on the AFTER canvas, back to front (name: bounding box):\n{object_list(sid)}"))
    llm_request.contents.append(types.Content(role="user", parts=parts))
    return None


async def save_round_image(callback_context: CallbackContext):
    name = f"round_{callback_context.state['round']:03d}.png"
    png = canvas_png(callback_context.session.id)
    OUTPUT_DIR.mkdir(exist_ok=True)
    (OUTPUT_DIR / name).write_bytes(png)
    await callback_context.save_artifact(name, types.Part.from_bytes(data=png, mime_type="image/png"))


def revert_round(tool_context: ToolContext) -> str:
    """Undoes the Painter's changes from this round, restoring the BEFORE canvas. Call it first, before writing the critique, only when AFTER is worse than BEFORE."""
    # Revert first, critique after: output_key only saves the final text, not text sent alongside a tool call.
    if not restore(tool_context.session.id):
        return "Nothing to revert."
    tool_context.state["reverted_round"] = tool_context.state["round"]
    return "Round reverted: the canvas is back to the BEFORE image. Now write your critique."


painter = LlmAgent(
    name="painter",
    model=MODEL,
    instruction=PAINTER_INSTRUCTION,
    tools=DRAWING_TOOLS,
    include_contents="none",
    before_agent_callback=start_painter_turn,
    before_model_callback=inject_canvas,
    after_tool_callback=guard_failed_draw,
    after_agent_callback=save_round_image,
)

critic = LlmAgent(
    name="critic",
    model=MODEL,
    instruction=CRITIC_INSTRUCTION,
    tools=[revert_round],
    include_contents="none",
    output_key="critique",
    before_agent_callback=count_changes,
    before_model_callback=inject_before_after,
)


def passed(state) -> bool:
    # The stop rule lives in code: the model once called a stop tool at 6/10.
    scores = SCORE_RE.findall(state.get("critique") or "")
    return (state["round"] >= 3 and bool(scores) and float(scores[-1]) >= STOP_SCORE
            and state.get("reverted_round") != state["round"])


def next_round(ctx: ToolContext):
    if ctx.state["round"] >= MAX_ROUNDS or passed(ctx.state):
        ctx.route = "end"
        return
    ctx.state["round"] += 1
    ctx.route = "continue"


def done(ctx: ToolContext) -> str:
    return f"Drawing finished after round {ctx.state['round']}."


root_agent = Workflow(
    name="painter_critic",
    edges=[
        (START, painter, critic, next_round),
        (next_round, {"continue": painter, "end": done}),
    ],
)
