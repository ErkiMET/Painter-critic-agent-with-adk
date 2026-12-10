# Plan: Painter–Critic Multi-Agent Drawing System (Google ADK)

> Status: **Draft for exploration** — this plan covers intent, constraints, the design direction and open questions. It has no tasks yet; those come after exploration (`openspec-explore`).

---

## 0. Decisions from exploration (smallest working version)

**Step 0: model spike first.** Before anything else, a ~20-line spike: one `LlmAgent` on Gemma via `LiteLlm`, one drawing tool, one inline PNG. It answers Q7/Q8 (tool calling + vision through Lehmus). Its result decides Q1, Q3, Q9 and Q13. Needs university network/VPN.

| Q | Decision |
|---|---|
| Q2 | Canvas in a module-level `dict[session_id, Canvas]`. One `adk web` process is enough; per-session key stops parallel web sessions overwriting each other. No canvas bytes in state, no artifacts as storage. |
| Q4 | Painter sees the image only at the start of its turn; instructions cap tool calls per turn. Re-injecting after every tool call multiplies vision cost. |
| Q5 | Critic instruction: write the critique text **first**, then call `exit_loop`, so `output_key` and the log still capture the last critique. (Verify against 2.14.1 source.) |
| Q6 | `before_agent_callback` on the Painter does `state["round"] += 1`. |
| Q10 | Deferred: add a grid overlay only if the spike/first runs show bad placement. |
| Q17 | Three modules: `agent.py`, `canvas.py` (Canvas + tools), `prompts.py`. |
| Q19 | Free: `adk run painter_critic` works without extra code. Mention in README. |
| Q20 | Skipped: no mock mode. Test on VPN. |
| Q21 | Option (c): a callback/plugin appends each event to `outputs/conversation_log.txt` during the run. Survives a dropped stream; no export script or persistent session service. |
| Q26 | Pin exactly only `google-adk` and `litellm`; `uv.lock` covers the rest. |
| Q27 | Non-package project (`[tool.uv] package = false`); `adk web` only needs the folder. |
| Q28 | One README line for `uv export … > requirements.txt`. No hooks/Makefile. |
| Q29 | Skipped: no dev dependency group. |

---

## 1. Why

The assignment is to build a multi-agent system in Google's Agent Development Kit (ADK) where two LLM agents work together over several rounds to produce a digital drawing:

- A **Painter** draws on a 200×200 canvas by calling drawing tools.
- A **Critic** looks at the rendered image (vision input) and gives structured, actionable feedback, or ends the process.

The aim is to show ADK-native multi-agent orchestration, multimodal (vision) input, tool use and iterative improvement, with a reproducible, well-documented submission.

---

## 2. What changes (scope)

A new, self-contained Python project that:

1. Sets up two ADK `LlmAgent`s (Painter and Critic) that both use the Lehmus-hosted **Gemma 4 31B** model through ADK's `LiteLlm` wrapper.
2. Keeps a single persistent 200×200 canvas that the Painter changes through **at least three distinct multi-pixel drawing tools**.
3. Runs rounds (Painter → Critic) inside an **ADK workflow agent** (`LoopAgent` wrapping a `SequentialAgent`, or a `Workflow`), with `max_iterations=30`.
4. Lets the Critic end the loop with ADK's built-in **`exit_loop`** tool.
5. Saves each round's image as `round_001.png`, `round_002.png`, …
6. Is run and observed through the **ADK Dev Web UI (`adk web`)**, which is the main way to see the Painter↔Critic conversation (events, tool calls, state, traces). A plain-text log file is still exported for the submission.
7. Ships `requirements.txt` (pinned), `README.md`, `.env.example` and the output artifacts.

### Out of scope / non-goals

- Raw HTTP calls to the model, or any other agent framework (LangChain, CrewAI, etc.).
- Python `for`/`while` loops that call the runner or the agents round by round.
- Image-generation models. All pixels come from the Painter's tool calls.
- A custom UI or a custom logging/console framework. ADK's built-in Dev Web UI covers both.

---

## 3. Hard constraints (from the assignment)

| # | Constraint | Notes |
|---|---|---|
| C1 | Python ≥ 3.11 | |
| C2 | `google-adk==2.14.1`, `litellm==1.109.1` exactly | Pinned in `requirements.txt`. Many online examples target ADK 1.x and may not apply. |
| C3 | Model: Gemma 4 31B via Lehmus (`openai/jwwqblcgkizlhxjjbkcp`, `api_base=https://api.lehmus-ai.oulu.fi/v1`) | Reachable only from the university network or VPN. |
| C4 | API key from env / `.env` (`LEHMUS_API_KEY`), never committed | Add `.env` to `.gitignore`; provide `.env.example`. |
| C5 | Agents are ADK agent instances (`LlmAgent`) with role-defining instructions | |
| C6 | Rounds orchestrated by ADK (`LoopAgent` / `SequentialAgent` / `Workflow`) | `LoopAgent` shows a `DeprecationWarning` in 2.14.1. This is allowed. |
| C7 | Canvas is 200×200 | |
| C8 | Painter has ≥ 3 different drawing tools, each drawing many pixels | |
| C9 | **Both** Painter and Critic receive the actual rendered image (vision) | Sent as `google.genai.types.Part` with `inline_data`; LiteLLM converts it to OpenAI vision format. |
| C10 | Stop when the Critic calls stop, or after 30 rounds, whichever comes first | `exit_loop` + `max_iterations=30`. |
| C11 | Each round saves a PNG with the round number in its name | `round_001.png` … |
| C12 | Full conversation log is a deliverable | Text file. |
| C13 | README: how to run, subject prompt, design decisions (pattern + tools, and why), observations on outputs | |
| C14 | *(project choice)* Run and log through `adk web` | The project must be a valid ADK agent package that `adk web` can discover (see 4.6). |
| C15 | *(project choice)* Use **uv** for Python, the virtual environment and dependencies | `requirements.txt` with the pinned versions is still required by the assignment (see 4.8). |

---

## 4. Proposed architecture (starting point to explore)

```
DrawingSession (LoopAgent, max_iterations=30)
└── Round (SequentialAgent)
    ├── Painter (LlmAgent)  tools: [draw_* tools…]
    │     sees: subject prompt + latest critique + current canvas image
    └── Critic  (LlmAgent)  tools: [exit_loop]
          sees: subject prompt + this round's rendered image
          writes: critique → session state (output_key)
```

**Pattern:** iterative refinement / generator–critic (also called "evaluator–optimizer" or "reflection"). The `LoopAgent` gives the repetition, the `SequentialAgent` fixes the order inside each round, and the Critic owns the stop condition.

### 4.1 Shared state

| State key | Written by | Read by | Purpose |
|---|---|---|---|
| `subject` | setup | both | Subject prompt |
| `critique` | Critic (`output_key`) | Painter | Feedback from the previous round |
| `round` | callback | callbacks/tools | Round counter for file naming |
| *(not in state)* canvas | tools | callbacks | Module-level dict keyed by session id (Q2) |

### 4.2 Canvas and tool layer

- Pillow `Image` (RGB, 200×200, white background) wrapped in a small `Canvas` class.
- Candidate tools (choose ≥ 3, probably 4–6):
  - `draw_rectangle(x0, y0, x1, y1, color, filled)`
  - `draw_circle` / `draw_ellipse(cx, cy, rx, ry, color, filled)`
  - `draw_line(x0, y0, x1, y1, color, width)`
  - `draw_polygon(points, color, filled)`
  - `fill_region` / flood fill `(x, y, color)`
  - maybe `fill_background(color)` and `clear_canvas()`
- Tools validate and clamp arguments, accept colors as hex or named colors, and **return short text confirmations** so the model gets feedback on errors.
- Typed signatures with docstrings, because ADK builds tool schemas from them.

### 4.3 Getting images to the models (vision)

Main idea: a **`before_model_callback`** on each agent that adds the current canvas PNG as a `types.Part(inline_data=types.Blob(mime_type="image/png", data=...))` to the outgoing `LlmRequest`, inside a user-role content.

- Painter: image of the canvas *before* it draws (and possibly between tool calls; see Q4).
- Critic: image of the canvas *after* the Painter finishes this round. This is exactly the file saved as `round_NNN.png`.

### 4.4 Saving images and logs

- Save `round_NNN.png` at the end of the Painter's turn (an `after_agent_callback` on the Painter, or a `before_agent_callback` on the Critic), so the Critic reviews exactly the saved file.
- Also save each round image as an **ADK artifact** (e.g. `round_001.png`), so it shows up in the Dev Web UI next to the conversation and the visual progress can be followed live.

### 4.5 Logging through the ADK Dev Web UI

`adk web` is the main tool for logging and observing a run:

- **Chat/Events view:** every event in order, with author (`painter` / `critic`), text, function calls (drawing tool name and arguments), function responses, and the `exit_loop` call that ends the run.
- **State view:** `subject`, `critique`, `round` after each step.
- **Trace view:** per-agent and per-model-call spans, useful for checking the loop structure (LoopAgent → SequentialAgent → Painter/Critic) and finding slow or failing calls.
- **Artifacts:** round images saved as artifacts appear in the UI.
- **Request inspection:** the outgoing `LlmRequest` for an event can be inspected, which is the easiest way to show that the image part actually reaches the model (supports the "multimodal" grading criterion).

The run starts by typing a message in the UI, e.g. "Start drawing". That one message drives the whole loop. There is still no manual Python round loop.

The text log deliverable (`conversation_log.txt`) is written during the run by a callback/plugin that appends each event to the file (Q21, option c).

### 4.6 Project layout required by `adk web`

`adk web` finds agents by folder: it runs from a parent directory and lists each subfolder that is an agent package.

```
project_root/            # run `adk web` here
└── painter_critic/      # app name shown in the UI
    ├── __init__.py      # from . import agent
    ├── agent.py         # defines `root_agent` (the LoopAgent)
    ├── .env             # LEHMUS_API_KEY=… (git-ignored)
    ├── canvas.py        # Canvas + drawing tools
    └── prompts.py       # agent instructions
```

Consequences:

- `root_agent` must be built at import time. Setup that a `main.py` would usually do (initial state, the subject, the output folder) moves into callbacks, e.g. a `before_agent_callback` on the root agent that seeds state the first time.
- Where `.env` is loaded and how `adk web` picks it up needs checking (Q22).

### 4.8 Environment and dependency management with uv

The project uses [uv](https://docs.astral.sh/uv/) instead of `python -m venv` + `pip`:

- `pyproject.toml` declares `requires-python = ">=3.11"` and the dependencies with exact pins: `google-adk==2.14.1`, `litellm==1.109.1`, plus `pillow` and `python-dotenv`.
- `.python-version` pins the interpreter (e.g. 3.11 or 3.12). uv downloads it if it isn't installed.
- `uv.lock` is committed so every machine gets identical versions.
- `requirements.txt` is **generated** from the lock file (e.g. `uv export --format requirements-txt --no-hashes > requirements.txt`) so the assignment's deliverable and the uv setup can't drift apart. Graders who don't use uv can still `pip install -r requirements.txt`.
- Run commands go through uv, so no manual activation is needed:
  - `uv sync`: create `.venv` and install
  - `uv run adk web`: start the Dev Web UI from the project root
  - `uv run adk run painter_critic`: optional terminal run (Q19)
  - `uv run python -c "import google.adk; print(google.adk.__version__)"`: check it prints `2.14.1`

### 4.9 Context management

Thirty rounds of images in the history would overflow context and slow every call. Direction: set `include_contents="none"` on both agents and build each prompt from state (subject, latest critique, maybe a short history summary) plus the one current image.

---

## 5. Open questions to explore

**Framework / ADK 2.14.1**

- **Q1.** `LoopAgent` + `SequentialAgent`, or the new `Workflow` API? Compare readability, how well each is documented for 2.14.1, and how `exit_loop`/escalation behaves in each.
- **Q2.** Where should the canvas live? Module-level singleton, an object reached through `ToolContext`, PNG bytes in session state, or saved as an ADK artifact (`tool_context.save_artifact`)? Consider: does session state need to be JSON-serializable, and does `adk web` compatibility matter?
- **Q3.** Is `before_model_callback` the right hook for injecting images in 2.14.1, or is there a cleaner way (e.g. `instruction` as an `InstructionProvider`, artifacts loaded into context, `load_artifacts` tool)? Check the current docs for the exact callback signatures.
- **Q4.** Should the Painter see the canvas again *during* its turn (after each tool call), or only at the start? Tool results can't carry images in OpenAI-format tool messages. Possible options: re-inject the image on every model call within the turn, or cap the number of tool calls per turn.
- **Q5.** How does `exit_loop` behave if the Critic calls it and also writes a critique? Is the critique still saved to state and the log? Does the loop stop before or after the next Painter turn?
- **Q6.** Round counter: where is it incremented reliably (a callback vs. derived from loop iteration info)?

**Model / LiteLLM**

- **Q7.** How reliably does Gemma 4 31B do tool calling through the Lehmus OpenAI-compatible endpoint? Does it handle parallel tool calls, or should the instructions ask for one call at a time? How does it fail (malformed JSON, invented tool names)?
- **Q8.** Check that LiteLLM 1.109.1 converts `inline_data` image parts into `image_url` data URIs that the endpoint accepts. Are there size or format limits?
- **Q9.** Is 200×200 too small for the model to see detail? Consider upscaling (e.g. nearest-neighbor to 600×600) **only for the vision input**, while keeping 200×200 as the real canvas and saved file.
- **Q10.** Would a light coordinate grid or axis tick overlay on the *model-facing* image help the Painter place shapes accurately ("Do not make the Painter guess where to put pixels")? Keep the saved PNGs clean.
- **Q11.** Timeouts, rate limits, retries: what does LiteLLM/ADK offer, and how should transient Lehmus errors be handled without breaking the run?

**Agent design**

- **Q12.** Subject choice. It should be complex enough to show improvement over several rounds but achievable with simple shapes (e.g. "a lighthouse on a rocky shore at sunset", "a red fox sitting in a snowy forest", "a sailboat on a lake with mountains"). How detailed should the subject prompt be?
- **Q13.** Critic output format: free text vs. a fixed structure (Strengths / Problems / Concrete next-step suggestions with coordinates and colors / Score 1–10 / Decision). Should `output_schema` be used? (Note: in ADK, `output_schema` usually rules out tools, which conflicts with `exit_loop`.)
- **Q14.** Stop criteria for the Critic: score threshold, "no meaningful improvement possible", minimum number of rounds before stopping is allowed? How to stop it from quitting too early (round 1) or never quitting?
- **Q15.** Painter strategy: always refine on top of the canvas, or allow a full redraw? Should it plan (background → large shapes → details) and paint in layers?
- **Q16.** Should the Painter get the full critique history or only the latest critique?

**Deliverables / DX**

- **Q17.** How much to split the agent package (`agent.py` only vs. `canvas.py`, `tools.py`, `callbacks.py`, `prompts.py`)? The assignment says "Python script", so think about how much splitting is appropriate.
- **Q18.** Output folder layout and cleanup between runs (timestamped run directory per session vs. overwriting `outputs/`). Each new session in the web UI is a new run.
- **Q19.** Besides `adk web`, also support `adk run painter_critic` (terminal) for headless runs? A grader without a browser might want it.
- **Q20.** A dry-run or mock-model mode for testing tools and orchestration offline (without VPN)?

**Dev Web UI logging**

- **Q21.** How to produce the `conversation_log.txt` deliverable from a web UI session:
  - (a) copy it manually from the UI,
  - (b) export the session JSON from the `adk web` API server (session endpoint) and convert it to text with a small script,
  - (c) an ADK **plugin** or `after_agent_callback` that appends each event to a file while the run is going,
  - (d) a persistent session service (e.g. SQLite through `--session_service_uri`) and export afterwards.
  Which is the most reliable and fits "ADK-native" best?
- **Q22.** How does `adk web` in 2.14.1 load `.env` (from the agent folder?) and does `LiteLlm` read the key at import time? Check that the key never shows up in the UI, traces or exported logs.
- **Q23.** Are inline images in the `LlmRequest` shown readably in the UI, or as huge base64 blobs? Does that slow the UI down over 30 rounds? Does it affect log export (strip image bytes from the text log)?
- **Q24.** Does the web UI render the artifacts (round PNGs) inline, and do artifacts need an artifact service configured (default in-memory vs. file-based `--artifact_service_uri`)?
- **Q25.** Does the `LoopAgent` `DeprecationWarning` or a long 30-round run cause problems in the web UI (timeouts, SSE stream cut-offs)?

**uv**

- **Q26.** Should `pillow` and `python-dotenv` also be pinned exactly, or only ADK and LiteLLM (with the lock file covering the rest)? Does `uv lock` resolve cleanly with `google-adk==2.14.1` and `litellm==1.109.1` together, or are there conflicting transitive pins?
- **Q27.** Should the project be an installable package (`[build-system]`, `uv sync` installs `painter_critic`) or a non-package project (`[tool.uv] package = false`) that just runs from the root? Which one works best with how `adk web` finds agent folders?
- **Q28.** Where to keep the `requirements.txt` regeneration step (README instruction, a `Makefile`/script, or a pre-commit hook) so it doesn't go stale?
- **Q29.** Dev-only tools (e.g. `ruff`, `pytest` for the canvas tools) as a uv dependency group (`uv add --dev`), kept out of `requirements.txt`?

---

## 6. Risks

| Risk | Impact | Mitigation to explore |
|---|---|---|
| ADK 1.x examples don't match 2.14.1 | Wasted time, broken code | Check every API against the 2.14.1 docs and source in `.venv` |
| Gemma tool-calling flakiness | Painter turns with no drawing | Simple tool signatures, clear docstrings, error-tolerant tools, explicit instructions |
| Images don't reach the model correctly | Fails the "multimodal critic" criterion | Check early with a single vision call through `LiteLlm`; log request shape |
| Context explosion over many rounds | Slow, errors, cost | `include_contents="none"` + state-built prompts |
| Critic stops too early or never | Weak demo of improvement | Rubric + minimum-rounds guidance in instructions |
| VPN-only API | Can't run or test off-campus | Schedule spike and real runs on VPN (no mock mode, Q20) |
| API key leak | Security issue | `.env` + `.gitignore`, `.env.example` only; check the key isn't visible in web UI traces/exports |
| Web UI session data is in-memory | Log lost when `adk web` stops | Log is appended to a file during the run (Q21c) |
| Long run in the browser | Stream drops | Check long-run behavior early; the file log is already complete up to the drop |

---

## 7. Success criteria (mapped to grading)

- **Agent architecture:** two `LlmAgent`s with distinct, clear instructions; a named design pattern, justified in the README.
- **Multimodal:** both agents get real PNG image parts. The README shows how.
- **Iterative improvement:** the Painter's prompt includes the latest critique, and the image sequence visibly improves.
- **Image generation:** a valid `round_NNN.png` every round; ≥ 3 drawing tools.
- **ADK usage:** rounds driven only by `LoopAgent`/`Workflow`; stop through `exit_loop` or `max_iterations=30`.
- **Docs and reproducibility:** README with setup (`uv sync`, with a `pip install -r requirements.txt` fallback), the `uv run adk web` run steps (start the server, pick `painter_critic`, send the start message, where to find events/state/traces/artifacts), subject prompt, design rationale and observations; pinned `requirements.txt`; the code runs as documented. Screenshots of the web UI (event list, a trace, an image in the request) could support the README.

---

## 8. Expected deliverables

```
project_root/                 # run `uv run adk web` from here
├── README.md
├── pyproject.toml            # uv project; exact pins for google-adk and litellm
├── uv.lock                   # committed lock file
├── .python-version           # interpreter version for uv
├── requirements.txt          # generated with `uv export`; google-adk==2.14.1, litellm==1.109.1, …
├── .gitignore                # .env, .venv, __pycache__
├── painter_critic/
│   ├── __init__.py
│   ├── agent.py              # root_agent
│   ├── .env.example          # LEHMUS_API_KEY=
│   ├── canvas.py             # Canvas + drawing tools
│   └── prompts.py            # agent instructions
└── outputs/
    ├── round_001.png …
    ├── conversation_log.txt  # exported from the web UI session (see Q21)
    └── screenshots/          # optional: web UI views for the README
```
