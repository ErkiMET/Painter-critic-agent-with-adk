# Proposal

## Why

The assignment asks for a Google ADK multi-agent system where a Painter and a Critic, both Gemma 4 31B via Lehmus, improve a 200×200 drawing over several rounds. The point is to show ADK-native orchestration, vision input and tool use. The repo is empty, so this change builds the whole system.

## What Changes

- New `painter_critic/` ADK agent package that `adk web` / `adk run` discover, exposing `root_agent`.
- Painter `LlmAgent` that draws via ≥ 3 multi-pixel drawing tools; Critic `LlmAgent` that reviews the rendered image and stops the run with a `stop_drawing` tool.
- Rounds driven only by an ADK `Workflow` graph (Painter → Critic, cycle capped at 30 rounds); fully agentic, no Python round loop.
- Both agents receive the current canvas as an inline PNG image part.
- Each round saves `round_NNN.png`; the conversation log is the session exported from the `adk web` UI (`outputs/conversation_log.json`), no logging code.
- uv project (`pyproject.toml`, `uv.lock`, `.python-version`) with `google-adk==2.14.1` and `litellm==1.109.1` pinned; `requirements.txt` generated via `uv export`.
- `README.md`, `.env.example`, `.gitignore` (`.env`, `.venv`).
- Out of scope: other agent frameworks, raw HTTP model calls, image-generation models, a custom UI, mock-model mode.

## Capabilities

### New Capabilities
- `drawing-canvas`: The persistent 200×200 per-session canvas, the drawing tools the Painter calls (validation, clamping, text confirmations), and saving round images.
- `painter-critic-loop`: The Painter and Critic agents, their instructions, vision input, round orchestration and stop conditions (Critic's `stop_drawing` or 30 rounds).
### Modified Capabilities

## Impact

- New code: `painter_critic/agent.py`, `canvas.py`, `prompts.py`, `__init__.py`.
- Dependencies: `google-adk==2.14.1`, `litellm==1.109.1`, `pillow`, `python-dotenv`.
- External system: Lehmus OpenAI-compatible endpoint (university network/VPN only), key from `LEHMUS_API_KEY`.
- Source plan: `plan.md` (decisions in section 0).
