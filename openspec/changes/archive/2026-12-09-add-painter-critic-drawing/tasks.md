# Tasks

## 1. Project setup

- [x] 1.1 Create `pyproject.toml` (`requires-python = ">=3.11"`, `[tool.uv] package = false`, deps `google-adk==2.14.1`, `litellm==1.109.1`, `pillow`, `python-dotenv`) and `.python-version`; verify `uv sync` succeeds and `uv run python -c "import google.adk; print(google.adk.__version__)"` prints `2.14.1`
- [x] 1.2 Add `.gitignore` (`.env`, `.venv`, `__pycache__`) and `painter_critic/.env.example` (`LEHMUS_API_KEY=`); verify `git check-ignore painter_critic/.env` matches
- [x] 1.3 Generate `requirements.txt` with `uv export --format requirements-txt --no-hashes > requirements.txt`; verify it contains `google-adk==2.14.1` and `litellm==1.109.1`

## 2. Spike (needs university network/VPN)

- [x] 2.1 Throwaway script: one `LlmAgent` on Gemma via `LiteLlm`, one drawing tool, one inline 200x200 PNG; verify the model calls the tool with valid args and describes the image correctly
- [x] 2.2 Throwaway `Workflow` with a node whose tool sets `tool_context.actions.route = "stop"`; verify the `"stop"` edge is taken (otherwise switch design D2 to the `state["done"]` fallback)
- [x] 2.3 Record findings in `design.md` (tool-call reliability, whether to upscale the model-facing image, chosen stop mechanism); verify no open spike risk remains unrecorded, then delete the spike script

## 3. Canvas and drawing tools

- [x] 3.1 Implement `painter_critic/canvas.py`: per-session 200x200 white canvas, PNG export, and tools `draw_rectangle`, `draw_ellipse`, `draw_line`, `draw_polygon`, `fill_background` with clamping, hex/named colors and text results; verify with a small test (`uv run --with pytest pytest`) covering a filled rectangle, clamped line, invalid color error and session isolation

## 4. Agents and workflow

- [x] 4.1 Write `painter_critic/prompts.py`: subject prompt, Painter instruction (layered painting, tool-call cap per turn, act on latest critique), Critic instruction (strengths / problems / next steps / score, stop rule: round >= 3 and score >= 8, critique before stop); verify both templates reference `{subject}`, `{round}` and (Painter) `{critique?}`
- [x] 4.2 Implement `painter_critic/agent.py`: Painter and Critic `LlmAgent`s (`include_contents="none"`), `before_model_callback` image injection, Painter `after_agent_callback` saving `outputs/round_NNN.png` + artifact, `stop_drawing` tool, `next_round` and `done` nodes, `Workflow` graph exposed as `root_agent`; `__init__.py` imports `agent`; verify `uv run adk web` lists `painter_critic` and loads it without errors
- [x] 4.3 Write `README.md`: setup (`uv sync`, pip fallback), `.env`, run steps (`uv run adk web`, pick app, start message, where to see events/state/traces/artifacts, Export session to `outputs/conversation_log.json`), `adk run` alternative, subject prompt, design pattern and tool choices with rationale (incl. why `Workflow` + `stop_drawing` instead of `exit_loop`); verify each documented command runs as written

## 5. End-to-end run and deliverables

- [x] 5.1 Full run in `adk web` from one start message; verify `round_001.png`... are created, both agents' requests show an image part, and the run ends on a passing score (see `enforce-critic-stop-rule`) or at round 30
- [x] 5.2 Export the session to `outputs/conversation_log.json`; verify it lists Painter and Critic events in order and `grep` finds no API key
- [x] 5.3 Add observations on the image sequence to `README.md` (and optional web UI screenshots in `outputs/screenshots/`); verify README references the actual output files
