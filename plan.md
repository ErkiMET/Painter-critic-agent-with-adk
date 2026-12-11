# Plan: Painter–Critic Multi-Agent Drawing System (Google ADK)

> Status: **Active architecture & Option A upgrade plan** — reflects the implemented ADK `Workflow` architecture and the `improve-drawing-quality` (Option A) upgrade for expressive illustration quality.

---

## 1. Goal & Scope

Build a fully agentic multi-agent system in **Google ADK (`2.14.1`)** where two **Gemma 4 31B** (`LiteLlm` via Lehmus) agents collaborate iteratively over up to 30 rounds to create and refine a 200×200 digital illustration:

1. **Painter (`LlmAgent`):** Paints and refines named objects on a persistent 200×200 Pillow canvas using multi-pixel drawing tools (`draw_gradient`, `draw_polyline`, `draw_polygon`, `draw_rectangle`, `draw_ellipse`, `draw_line`, `fill_background`, `delete_object`).
2. **Critic (`LlmAgent`):** Visually evaluates BEFORE and AFTER rendered PNGs (multimodal vision), checks subject fidelity and visual polish against an anchored rubric, optionally reverts regressions via `revert_round`, and outputs structured object-level feedback ending with `Score: N/10`.
3. **ADK `Workflow` Orchestration:** Drives `START -> painter -> critic -> next_round` with conditional routing (`"continue"` vs `"end"`) based on the Critic's `Score: N/10` (`>= 8` from round 3 onward when not reverted, or hard cap `MAX_ROUNDS = 30`).

### Non-Goals

- Raw HTTP calls bypassing ADK or manual Python `for`/`while` runner loops.
- External image-generation models (all pixels come from Painter tool calls on the 200×200 Pillow canvas).
- Cross-restart database persistence for canvases (in-memory per-session state suffices for `adk web` / `adk run`).

---

## 2. Hard Constraints (from `Assignment.txt`)

| # | Constraint | Implementation |
|---|---|---|
| C1 | Python ≥ 3.11 | `pyproject.toml` (`requires-python = ">=3.11"`), `.python-version` |
| C2 | `google-adk==2.14.1`, `litellm==1.109.1` | Pinned in `pyproject.toml` and exported to `requirements.txt` |
| C3 | Gemma 4 31B on Lehmus (`openai/jwwqblcgkizlhxjjbkcp`) | `LiteLlm(api_base="https://api.lehmus-ai.oulu.fi/v1", api_key=...)` |
| C4 | Secret API key (`LEHMUS_API_KEY`) | Loaded from git-ignored `painter_critic/.env`; template in `painter_critic/.env.example` |
| C5 | Both agents are ADK `LlmAgent`s | `painter` and `critic` in `painter_critic/agent.py` |
| C6 | ADK-native round orchestration | `google.adk.workflow.Workflow` (`root_agent`) |
| C7 | 200×200 digital canvas | `SIZE = 200` in `painter_critic/canvas.py`; saved PNGs are 200×200 |
| C8 | ≥ 3 multi-pixel drawing tools | 7 drawing tools + `delete_object` in `DRAWING_TOOLS` |
| C9 | Multimodal vision for both agents | `before_model_callback` attaches inline PNG `types.Part`s to both agents |
| C10 | Stop on Critic verdict or 30 rounds | `next_round` routes to `done` at `Score >= 8` (round ≥ 3, no revert) or round 30 |
| C11 | Per-round saved PNGs | `outputs/round_001.png` … `round_NNN.png` + ADK Web UI artifacts |
| C12 | Full conversation log deliverable | Exported from `adk web` (**Export session** → `outputs/conversation_log.json`) |
| C13 | `README.md` with run steps, subject, design, observations | Maintained in `README.md` |

---

## 3. Architecture

```text
START -> painter -> critic -> next_round --"end" (score >= 8 at round >= 3, or round 30)--> done
            ^                         |
            '-------"continue"--------'
```

### 3.1 Shared Session State & Storage

| Key / Store | Owner | Purpose |
|---|---|---|
| `state["round"]` | `start_painter_turn` / `next_round` | 1-based round counter (`1..30`) |
| `state["critique"]` | `critic` (`output_key="critique"`) | Latest structured critique injected into `PAINTER_INSTRUCTION` (`{critique?}`) |
| `state["changed_pixels"]` | `count_changes` | Measured pixel diff between BEFORE snapshot and AFTER canvas |
| `state["reverted_round"]` | `revert_round` | Prevents stopping on a round that the Critic just reverted |
| `_objects[session_id]` | `painter_critic/canvas.py` | Ordered `dict[name, list[shape]]` rendered back-to-front onto a 200×200 RGB image |
| `_snapshots[session_id]` | `painter_critic/canvas.py` | Deep copy of `_objects[session_id]` at Painter turn start for BEFORE image & `revert_round` |

Both `LlmAgent`s run with `include_contents="none"` so context stays O(1) across 30 rounds instead of accumulating 30 turns of base64 images.

### 3.2 Expressive Object-List Canvas (`painter_critic/canvas.py` — Option A)

- **Named objects, clipping kept:**
  - Every shape belongs to a named object (`sky`, `sun`, `sea`, `rocks_1`, `rocks_2`, `tower`, `lantern`, `gull_1`, `gull_2`).
  - The first draw of an object `name` in a round replaces that object's shapes while keeping its z-order slot in `_objects[session_id]`; later draws of the same `name` that round add shapes, **still clipped to the first filled shape** (this keeps tower stripes inside a tapered tower). `_render_object` is unchanged.
  - The lantern cap and extra boulders were being chopped because they shared a name with a shape they stick out of. The fix is a prompt rule, not code: one name per visual part (`lantern`, `rocks_1`, `rocks_2`); only details that sit inside the first shape share its name.
  - `delete_object(name)` removes extra or unwanted objects cleanly.
- **Drawing tools (`DRAWING_TOOLS`):**
  1. `draw_gradient(name, x1, y1, x2, y2, top_color, bottom_color)` — vertical linear RGB gradient fill inside a rectangle (1-call atmospheric sunset sky and deep sea).
  2. `draw_polyline(name, points, color, width)` — connected multi-point stroke (1-call V/M seagulls, cliff ridges, water ripples).
  3. `draw_polygon(name, points, color, filled)` — arbitrary filled/outlined polygons (tapered tower, craggy rock facets, pointed roof cap, tapered tower stripes).
  4. `draw_rectangle(name, x1, y1, x2, y2, color, filled)` — filled/outlined axis-aligned rectangles.
  5. `draw_ellipse(name, x1, y1, x2, y2, color, filled)` — filled/outlined ellipses (setting sun, lantern glow).
  6. `draw_line(name, x1, y1, x2, y2, color, width)` — single straight segment.
  7. `fill_background(name, color)` — full-canvas solid fill.
  8. `delete_object(name)` — deletes a named object and re-renders.
- **Tolerant validation & pixel-diff feedback:**
  - Coordinates clamp to `0..199`; invalid colors or point lists return `"Error: ..."` strings rather than raising exceptions.
  - Every tool result reports exact `N pixels changed` (and flags `0 pixels changed` so the Painter can adjust using the ruler within the same turn).

### 3.3 Vision Upscaling & Spatial Grounding (`painter_critic/agent.py`, `canvas.py`)

- **Model-facing images:** Upscaled 4× (`MODEL_SCALE = 4`, 800×800) with `Image.NEAREST` inside a 40px top/left ruler margin (`840×840` total) showing ticks every 20 canvas pixels (`0..180`).
- **Saved deliverables:** Always pure 200×200 PNGs without rulers (`outputs/round_NNN.png` and ADK artifacts).
- **Critic grounding:** Receives labeled `BEFORE` and `AFTER` PNGs, measured `changed_pixels` (or `NO_CHANGE_NOTICE` when `0`), and `object_list(session_id)` (`name: x min-max, y min-max` in back-to-front draw order).

### 3.4 Layered Illustration Prompts & Rubric (`painter_critic/prompts.py` — Option A)

- **Back-to-front composition & higher tool budget:**
  - Round 1 allows up to **14 tool calls** to establish the complete scene in back-to-front order: `sky` (sunset gradient) → `sun` (drawn *before* `sea` so the horizon naturally cuts it into a half-sun) → `sea` (deep blue gradient + subtle sunset water reflection) → `rocks_1`, `rocks_2`, `rocks_3` (overlapping dark/mid/warm-lit grey polygons, one name each) → `tower` (tapered white polygon + red stripes under the same name, clipped inside it) → `lantern` (glass room + dark pointed cap) → `gull_1`, `gull_2` (1-call `draw_polyline` V/M birds).
  - Rounds 2+ allow up to **10 tool calls** focused on the Critic's 1–2 next steps, reminding the Painter that redrawing a `name` replaces its old shapes (so base shape + details of a modified object must be drawn together in that turn) and that anything sticking out past an object's first shape needs its own name.
- **Visual-polish Critic rubric:**
  - Bans unrelated off-subject clutter (no boats, trees, text, clouds), **while requiring visual craft** for `Score >= 8`: flat solid sky/sea blocks, a single rectangular grey slab for rocks, a floating uncut oval sun, or stick gulls are capped at `6–7/10`.
  - `Score >= 8` still requires `Problems: none` and exact element counts.

---

## 4. Planned Execution Waves (`openspec/changes/improve-drawing-quality/`)

1. **Wave 1 — Shared Contracts (`canvas.py` + `tests/test_canvas.py`, TDD):** Add `draw_gradient` (with `L`-mask support for `object_list`) and `draw_polyline` with their tests; export updated `DRAWING_TOOLS`. Clipping and its tests stay as they are.
2. **Wave 2 — Parallel Implementation:**
   - Worker A (`[owns: painter_critic/prompts.py, tests/test_agent.py]`): Tests first, then update `PAINTER_INSTRUCTION` (14/10 call budget, back-to-front z-order, gradient/polyline guidance, subject-appropriate shading) and `CRITIC_INSTRUCTION` (visual-polish rubric).
   - Worker B (`[owns: README.md]`): Document the new tools (`draw_gradient`, `draw_polyline`), the one-name-per-visual-part rule, and updated design rationale.
3. **Wave 3 — Integration, Verification & Live Run:** Run full `pytest` presubmit suite, run a live drawing session on VPN (`uv run adk web`), export matching `outputs/conversation_log.json` + `outputs/round_*.png`, and sync/archive OpenSpec changes.

---

## 5. Repository Layout & Deliverables

```text
project_root/
├── Assignment.txt
├── README.md
├── plan.md
├── pyproject.toml            # pins google-adk==2.14.1, litellm==1.109.1
├── uv.lock
├── requirements.txt          # uv export --format requirements-txt --no-hashes
├── painter_critic/
│   ├── __init__.py
│   ├── .env.example          # LEHMUS_API_KEY=your-lehmus-api-key-here
│   ├── agent.py              # LiteLlm model, Painter & Critic LlmAgents, callbacks, Workflow
│   ├── canvas.py             # Per-session 200x200 object-list canvas & DRAWING_TOOLS
│   └── prompts.py            # SUBJECT, PAINTER_INSTRUCTION, CRITIC_INSTRUCTION
├── tests/
│   ├── conftest.py
│   ├── test_agent.py
│   └── test_canvas.py
└── outputs/
    ├── round_001.png …       # 200x200 round progression from the final run
    └── conversation_log.json # exported from `adk web` for the final run
```
