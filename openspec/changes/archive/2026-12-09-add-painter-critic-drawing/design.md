# Design

## Context

Empty repo; see proposal.md for motivation. Constraints that shape the approach: `google-adk==2.14.1` + `litellm==1.109.1` exactly, Gemma 4 31B via Lehmus (OpenAI-compatible, VPN only), ADK built-in orchestration only, fully agentic (agents decide, no Python round loop), Critic stop or 30 rounds max. Facts below were checked in the installed 2.14.1 source.

## Goals / Non-Goals

**Goals:**
- Smallest system that meets the assignment: one package, three modules, one graph.
- Agents make the decisions; code only provides tools, image injection and the round cap.

**Non-Goals:**
- Mock model mode, coordinate-grid overlay, dev dependency group, persistent session service, logging code of any kind.

## Decisions

### D1. Orchestration: `Workflow` graph, not `LoopAgent`

```
START --> painter --> critic --+-- "stop" (stop_drawing tool) --------> done
             ^                 |
             |                 +-- default --> next_round --+-- round >= 30 --> done
             |                                              |
             +------------------- "continue" ---------------+
```

- `painter`, `critic`: `LlmAgent`s, wrapped as nodes automatically.
- `next_round`: function node; increments `state["round"]`, routes `"continue"` or (at 30) to `done`.
- `done`: terminal function node. Needed because an unmatched route falls back to the default edge (`workflow/_graph.py:177`), so `"stop"` must have its own edge.
- Why: user's choice of the newer API. Alternative `LoopAgent`+`SequentialAgent` with `exit_loop`/`max_iterations` is simpler but the older API.

### D2. Stop: custom `stop_drawing` tool sets the route

`Workflow` ignores `escalate`, so built-in `exit_loop` does nothing here. `stop_drawing(tool_context)` sets `tool_context.actions.route = "stop"`; the node runner takes a node's route from any of its events (`workflow/_node_runner.py:471`). README explains why `exit_loop` isn't used.

Spike (offline, stub `BaseLlm`): the tool-set route passes through the `LlmAgent` node; `(critic, {"stop": done, DEFAULT_ROUTE: next_round})` takes `stop`, and the painter -> critic -> next_round cycle repeats until `next_round` routes `"end"`. No `state["done"]` fallback needed.

Critic stop rule (in its instruction): score 1–10 every round; may call `stop_drawing` only from round 3 and only with score ≥ 8. It writes its critique text first, then calls the tool.

### D3. Canvas: module-level `dict[session_id, Canvas]`

Pillow RGB 200×200 white. Tools look up the canvas via `tool_context` session id. Alternatives (PNG bytes in state, artifacts as storage) add serialization for no gain; one `adk web` process holds the dict, and the per-session key stops parallel sessions colliding.

### D4. Drawing tools (≥ 3)

`draw_rectangle`, `draw_ellipse`, `draw_line`, `draw_polygon`, `fill_background`. Typed signatures + docstrings (ADK builds schemas from them). Coordinates clamped to 0–199, colors as hex or names, errors returned as short text so the model can retry instead of crashing the run.

### D5. Vision input: `before_model_callback`

Each agent's `before_model_callback` appends the current canvas PNG as `types.Part(inline_data=Blob("image/png", ...))` in a user content. LiteLlm converts it to an OpenAI `image_url` data URI. Painter: image at the start of its turn only; instruction caps tool calls per turn (re-injecting after each call multiplies vision cost). Critic: the image saved as this round's PNG.

### D6. Round image saving

Painter `after_agent_callback` saves `outputs/round_NNN.png` and an ADK artifact of the same name (visible in the web UI). The Critic therefore reviews exactly the saved file. Round counter starts at 1 (seeded when absent) and is advanced by `next_round`.

### D7. Context: `include_contents="none"`

Both agents build their prompt from state (`subject`, `critique`, `round`) via instruction templating plus the one current image. Avoids 30 rounds of images in history.

### D8. Logging: web UI "Export session"

No logging code. After a run, the `adk web` "Export session" button (enabled by default in 2.14.1) downloads the full session JSON (every event, author, text, tool call/result, state delta), saved as `outputs/conversation_log.json`. Images are injected into model requests, not session events, so the export carries no image bytes. `agent.py` exposes plain `root_agent = workflow`; no `App` wrapper. Alternatives: a logging plugin (readable `.txt`, survives server stop, but extra code), a SQLite session service (extra setup).

### D9. Entry point: `adk web` (and `adk run`)

One start message begins the run; agents drive everything after. `.env` in `painter_critic/` is loaded by ADK before the agent module is imported (`cli/utils/agent_loader.py:334`). No `main.py`.

### D10. Project: uv, non-package

`pyproject.toml` with `[tool.uv] package = false`, exact pins only for `google-adk` and `litellm`, `uv.lock` committed, `requirements.txt` from `uv export --no-hashes`. Both pins were checked to resolve together.

### Spike findings (from the first real run, 3 rounds on Lehmus)

- Tool calls: Gemma called the drawing tools with valid arguments; round 1 laid out sky, sea, rocks, lighthouse and seagulls.
- Vision: both agents described the 200×200 canvas correctly (the Critic named colors, positions and missing elements), so the model-facing image is not upscaled.
- Stop: the `stop_drawing` route ended the run after round 3 (D2 confirmed on the real model).
- New finding: the picture got worse each round while the score rose; handled by change `prevent-drawing-regression`.

## Risks / Trade-offs

- [Route set inside a tool call may not pass through the `LlmAgent` node wrapper] → First spike verifies it; fallback is a function node after `critic` that routes on a `state["done"]` flag set by the tool.
- [Gemma tool calling / vision via Lehmus unreliable] → Spike first (one agent, one tool, one image); simple tool signatures; tools return errors as text.
- [Critic stops too early or never] → Stop rule in instruction; 30-round cap in `next_round`.
- [API key leak] → `.env` git-ignored, `.env.example` only; check the exported session JSON contains no key.
- [Sessions are in-memory; stopping `adk web` before exporting loses the log] → README step: export right after the run finishes.
- [Grader expects a readable text log, not JSON] → add a small JSON-to-txt script later if needed.
- [Module-level canvas lost on server restart] → Acceptable: a run is one session in one process.

## Open Questions

- Subject prompt wording (Q12) — a string in `prompts.py`.
- Upscale model-facing image (e.g. 600×600 nearest) if Gemma misses detail (Q9) — decided after spike.
- Painter gets only the latest critique vs. a short history (Q16) — start with latest only.
