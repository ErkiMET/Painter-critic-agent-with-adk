# Painter–Critic drawing agents (Google ADK)

Two Gemma 4 31B agents (via Lehmus) take turns improving a 200×200 drawing. The **Painter** draws with tools. The **Critic** looks at the rendered image, writes a critique and ends it with `Score: N/10`; that score line is its decision on whether the drawing is done. The round loop is an ADK `Workflow` graph: the agents make every decision, and code only applies the Critic's verdict.

## Setup

Needs Python ≥ 3.11 and [uv](https://docs.astral.sh/uv/). Lehmus is reachable only from the university network or VPN.

```bash
uv sync
cp painter_critic/.env.example painter_critic/.env   # then put your key in LEHMUS_API_KEY
```

Without uv: `python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt`, then use `adk ...` instead of `uv run adk ...`.

`.env` is git-ignored; never commit the key. If the key is missing, loading the agent fails with `LEHMUS_API_KEY is not set`.

## Run

```bash
uv run adk web
```

1. Open http://localhost:8000 and pick **painter_critic**.
2. Send one message (for example `start`). The rounds then run on their own until the Critic's score passes or round 30 ends.
3. While it runs, the web UI shows:
   - **Events**: each Painter tool call and result, and each critique
   - **State**: `round`, `critique` and `changed_pixels`
   - **Trace**: model requests, including the injected canvas image
   - **Artifacts**: `round_NNN.png`
4. Round images are also written to `outputs/round_001.png`, `outputs/round_002.png`, and so on. Move them into an `outputs/runN/` folder before the next run, which overwrites them.
5. When the run ends, click **Export session** and save the file as `outputs/conversation_log.json`. Sessions live in memory, so export before stopping the server.

Terminal alternative: `uv run adk run painter_critic`. It has no export button.

Tests for the canvas tools: `uv run --with pytest pytest -q`.

## Subject

Set in `painter_critic/prompts.py`:

> a red-and-white lighthouse on a rocky shore at sunset, with an orange sky, a dark blue sea and two small seagulls. Layout: the lighthouse stands in the left third on a dark grey mound of rocks that fills the lower left corner; the horizon runs across the middle; the dark blue sea fills the rest of the lower half down to the bottom right; a half sun sits on the horizon on the right of the orange sky; the tower has red and white bands and a dark lantern cap on top; the two seagulls are small V shapes in the upper right

The layout part was added after run 10 (see Observations); runs 1–10 used only the first sentence.

## Design

- **Pattern & orchestration (`Workflow`)**: Uses an iterative **Generator–Critic** loop (`START -> painter -> critic -> next_round -> done / painter`) implemented as an ADK `Workflow` graph rather than `LoopAgent` (deprecated in ADK 2.14.1) for explicit conditional routing. Stops when the Critic's `Score: N/10` reaches `>= 8` (from round 3 onward, without a revert) or at `MAX_ROUNDS = 30`.
- **Agents & context**:
  - **Painter (`LlmAgent`)**: Sees the current canvas image (plus named objects and bounding boxes) and the Critic's latest `{critique}`, then calls drawing tools to refine the 200×200 PNG.
  - **Critic (`LlmAgent`)**: Sees both `BEFORE` and `AFTER` images plus the exact changed-pixel count, evaluates against an anchored rubric, and can call `revert_round` if a round degraded the image.
  - **Stateless turns (`include_contents="none"`)**: Both agents build their prompt from `{round}`, `{critique}`, and the current images rather than carrying 30 rounds of chat history, keeping token usage flat and preventing old mistakes from biasing later rounds.
- **Vision & canvas**:
  - **4× upscaling + ruler**: Model images are upscaled to 800×800 (`MODEL_SCALE = 4`, nearest-neighbour) with a 40px coordinate ruler margin (0–199). Why: on a raw 200×200 image, the vision model's internal resizing blurred edges and made the Painter miss small targets; nearest-neighbour upscaling preserves sharp pixels, while the ruler lets both agents read and target exact 0–199 coordinates without confusing the zoomed image for an 800×800 canvas.
  - **Object-based back-to-front canvas**: Shapes belong to named objects (`sky`, `tower`, `gull_1`, etc.) rendered back-to-front from large background layers (sky, sea) to foreground details. Why: early unlayered runs produced vague "move blocks" critiques and leftover fragments when redrawing; named objects let the Critic point to specific elements, redrawing a name replaces the whole object cleanly, and back-to-front ordering lets later layers overlap earlier ones naturally (e.g., the sea cutting the half-sun on the horizon).
  - **Snapshots, pixel deltas & revert**: The canvas is snapshotted before each Painter turn so the Critic can compare `BEFORE` vs `AFTER`, see the measured `changed_pixels` count, and call `revert_round` if a round got worse. Why: seeing only the latest image left the Critic unable to tell whether a round actually improved or even changed pixels (causing false "identical" reverts or compounding broken edits); snapshotting and reverting keep bad rounds from polluting the next turn.

### Tools

- **Painter (`DRAWING_TOOLS` in `painter_critic/canvas.py`)**: Thin ADK tool wrappers around Pillow (`PIL`) exposing 8 tools: `draw_gradient`, `draw_rectangle`, `draw_ellipse`, `draw_line`, `draw_polyline`, `draw_polygon`, `fill_background`, and `delete_object`.
  - **Why coarse shape primitives (and `draw_gradient` / `draw_polyline`)**: Each call paints an entire region or multi-segment path instead of pixels, so a full 200×200 scene fits inside the 16-call (round 1) / 10-call (later rounds) budget while still supporting smooth sunset gradients and single-call V-shaped seagulls.
  - **Why object-scoped drawing, clipping & `delete_object`**: Redrawing an object replaces it cleanly without fragments, follow-up shapes clip to the object's first filled shape (so stripes never bleed outside a tapered tower), and `delete_object` removes extras cleanly instead of painting background colors over them.
  - **Why text errors & pixel-change counts**: Invalid arguments return readable error messages so the model can self-correct instead of crashing, and every call returns how many pixels changed so the Painter knows immediately when a draw had 0 visible effect.
- **Critic (`revert_round` in `painter_critic/agent.py`)**: The Critic's only tool restores the `BEFORE` snapshot when `AFTER` is worse than the previous round, preventing regressions from compounding across rounds.

| File | Role |
|------|------|
| `painter_critic/agent.py` | Model, both `LlmAgent`s, callbacks, `revert_round`, `next_round` / `done` nodes, the `Workflow` (`root_agent`) |
| `painter_critic/canvas.py` | Per-session Pillow canvas and the 8 drawing tools |
| `painter_critic/prompts.py` | Subject prompt and agent instructions |

## Observations

Each run tested a concrete change against what broke in the previous run:

- **Run 1** (`outputs/run1/`, baseline prompts):
  - *Observed:* Round 1 produced the best image, then quality degraded. The Critic asked for elements never mentioned in the subject (light beam, sun reflection, foam), the Painter drew them clumsily, and the Critic still inflated scores (`6 → 7 → 8.5`) and stopped at round 3 on the worst picture.
  - *Hypothesis & change:* If we restrict the Critic to the subject, show both `BEFORE` and `AFTER`, and add `revert_round`, it should stop inventing extras and undo regressions.

  | Start (round 1) | End (round 3) |
  |-----------------|---------------|
  | ![Run 1 start (round 1)](outputs/run1/round_001.png) | ![Run 1 end (round 3)](outputs/run1/round_003.png) |

- **Run 2** (`outputs/run2/`, strict Critic + `revert_round`):
  - *Observed:* Hypothesis held on scoring and scope—no invented extras, honest scores (`4–7`), and 3 reverts of broken lighthouse rounds. However, redrawing the tower painted over old pixels and left fragments (rounds 7–10), and the run hung at round 11 because the Critic kept calling `stop_drawing`.
  - *Hypothesis & change:* If we end the Critic's turn on `stop_drawing` (`skip_summarization`) and instruct the Painter to paint over old shapes before moving them, the loop shouldn't hang and fragments should disappear.

  | Start (round 1) | End (round 11) |
  |-----------------|----------------|
  | ![Run 2 start (round 1)](outputs/run2/round_001.png) | ![Run 2 end (round 11)](outputs/run2/round_011.png) |

- **Run 3** (images overwritten by run 4; `skip_summarization` + paint-over rule):
  - *Observed:* Hypothesis held—every round improved the image (seagulls, lantern cap, cleaner gulls) with no regressions, and the Critic stopped at round 4 at `8/10`.
  - *Change before Run 4:* Moved the stop decision into code (`Score: N/10 >= 8`) because the model had called `stop_drawing` prematurely in earlier testing, and added a rubric line `"main object cut through = 6 or lower"`.
- **Run 4** (`outputs/run4/`, code stop rule + cut-through rubric line):
  - *Observed:* Stopping worked cleanly, but scores stalled at `6/10` for 18 rounds. From ~round 8 onward, the Critic falsely claimed the sea cut through the tower's white stripe even though the pixels were intact, while the Painter painted white over white (rounds 13, 14, and 17 were byte-identical).
  - *Hypothesis & change:* The vision model's internal resizing of 200×200 images was blurring thin stripes, and the subject-specific rubric line primed false alarms. If we upscale model images 4× to 800×800 (`MODEL_SCALE`), remove that rubric line, and inject a no-change note when `BEFORE == AFTER`, the Critic should stop hallucinating cut-through defects and zero-diff loops.

  | Start (round 1) | End (round 19) |
  |-----------------|----------------|
  | ![Run 4 start (round 1)](outputs/run4/round_001.png) | ![Run 4 end (round 19)](outputs/run4/round_019.png) |

- **Run 5** (`outputs/run5/`, 800px model images + no-change note, stopped at round 7):
  - *Observed:* Cut-through hallucinations disappeared, but every round scored `4/10` and the Critic reverted 5 of 6 rounds claiming `AFTER` was "identical" despite real pixel changes. Meanwhile the Painter sometimes used 800px coordinates (`y=250–500`).
  - *Hypothesis & change:* Without explicit coordinate bounds or pixel measurements, the Painter mistakes the zoomed image for 800×800 and the Critic guesses pixel changes. If we label the Painter's image with the zoom factor (`0–199` coordinates) and give the Critic a code-measured `changed_pixels` count, coordinates should stay in bounds and false "identical" reverts should stop.

  | Start (round 1) | End (round 8) |
  |-----------------|---------------|
  | ![Run 5 start (round 1)](outputs/run5/round_001.png) | ![Run 5 end (round 8)](outputs/run5/round_008.png) |

- **Run 6** (`outputs/run6/`, zoom label + measured pixel count, stopped at round 5 to switch to web UI):
  - *Observed:* Hypothesis held on coordinates—the Painter stayed in `0–199` (scores `6, 6, 7, 6`).
  - *Next:* Repeated the run with nothing changed to complete a full web-UI run.

  | Start (round 1) | End (round 5) |
  |-----------------|---------------|
  | ![Run 6 start (round 1)](outputs/run6/round_001.png) | ![Run 6 end (round 5)](outputs/run6/round_005.png) |

- **Run 7** (`outputs/run7/`, repeated with nothing changed):
  - *Observed:* Measured `changed_pixels` eliminated false "identical" reverts, and 800px images kept reasonable token cost (~1,100 Critic / ~1,700 Painter prompt tokens). Still, the run hit the 30-round cap (`4–7`, ~6 reverts): rounds 23–27 changed 0 pixels in a row, with the Critic repeating the same 4–6px fix despite the no-change note, leaving a too-wide tower base and a stray sky mark.
  - *Hypothesis & change:* Guessing positions off an unlabeled border causes small misses, and stacked rectangles yield blocky shapes. If we add a 40px coordinate ruler margin, return changed pixel counts on every Painter tool call, and require drawing each object as one outline shape, targeting should become accurate and 0-pixel misses should self-correct immediately.

  | Start (round 1) | End (round 30) |
  |-----------------|----------------|
  | ![Run 7 start (round 1)](outputs/run7/round_001.png) | ![Run 7 end (round 30)](outputs/run7/round_030.png) |

- **Run 8** (`outputs/run8/`, log in `outputs/conversation_log.json`; ruler + tool pixel counts + one-outline-shape rule):
  - *Observed:* Hypothesis held—stopped at round 10 with `8/10` (`4, 5, 6, 6, 6, 6, 7, 5, 6, 8`), zero reverts, zero 0-pixel tool calls, and a clean tapered polygon tower, without increasing Critic prompt tokens (~1,100–1,150). Weak spot: the rocks shrank to a thin grey strip in the sea rather than a shore, which the Critic accepted.
  - *Hypothesis & change:* Drawing directly on raw pixels still risks leftover fragments when objects move or duplicate. If we switch to an object-based canvas that renders from a named object dict, redrawing an object should replace it cleanly and keep element counts exact.

  | Start (round 1) | End (round 10) |
  |-----------------|----------------|
  | ![Run 8 start (round 1)](outputs/run8/round_001.png) | ![Run 8 end (round 10)](outputs/run8/round_010.png) |

- **Run 9** (`outputs/run9/`, object-list canvas; no log exported):
  - *Observed:* Hypothesis held on cleanliness—zero leftovers and exact gull count (`2`). However, the Critic stopped at round 3 (earliest allowed) on a wide, stubby tower sitting on a flat grey slab—worse than round 1.
  - *Next:* Repeated with `adk run --save_session` and no design changes to observe behavior over a longer run.

  | Start (round 1) | End (round 3) |
  |-----------------|---------------|
  | ![Run 9 start (round 1)](outputs/run9/round_001.png) | ![Run 9 end (round 3)](outputs/run9/round_003.png) |

- **Run 10** (`outputs/run10/`, repeated with `adk run --save_session`, no design changes):
  - *Observed:* Zero reverts, zero leftovers, and 2 gulls across 25 rounds, but scores lingered at `6–7` (`4` once) as the Critic kept changing the composition under the vague one-sentence subject—then jumped from `6` to `10` even though round 24 still listed `"the rocks are a flat gray block rather than a shore"` and round 25 only darkened them.
  - *Hypothesis & change:* If we add an explicit layout to `SUBJECT` and require `"Problems: none"` for scores `>= 8`, composition drift and premature high scores should stop. Orchestration also moved to ADK `Workflow`.

  | Start (round 1) | End (round 25) |
  |-----------------|----------------|
  | ![Run 10 start (round 1)](outputs/run10/round_001.png) | ![Run 10 end (round 25)](outputs/run10/round_025.png) |

- **Runs 11–12** (`run11/`, `run12/`, ADK `Workflow` + layout subject + `"Problems: none"` gate; Run 12 repeated on the same setup):
  - *Observed:* Hypothesis held on orchestration, layout stability, and zero leftovers, but images looked like flat box diagrams (solid orange/blue fills), a whole sun floated in front of the horizon (`run11/round_019.png`), and in Run 12 the lantern cap was clipped away under `tower` (`round_007.png`). Also 6 tool calls per round wasn't enough to finish round 1.
  - *Hypothesis & change:* If we add `draw_gradient` and `draw_polyline`, raise call limits to 16/10, enforce back-to-front order with separate names for protruding parts (`lantern`, `cap`), pass the object list to the Painter from round 2 onward, and cap flat rendering at `7/10`, round 1 should produce a complete, layered scene without flat boxes or clipping accidents.

  | Run | Start (round 1) | End |
  |-----|-----------------|-----|
  | Run 11 | ![Run 11 start (round 1)](outputs/run11/round_001.png) | ![Run 11 end (round 19)](outputs/run11/round_019.png) |
  | Run 12 | ![Run 12 start (round 1)](outputs/run12/round_001.png) | ![Run 12 end (round 7)](outputs/run12/round_007.png) |

- **Run 13** (`outputs/run13/`, copied from ADK session artifacts; gradients, polylines, 16/10 calls, back-to-front + flat cap):
  - *Observed:* Hypothesis held—stopped at round 10 with `Score: 8/10` (`7, 6, 7, 7, 7, 7, 7, 7, 7, 8`; 1 revert in round 6). Round 1 built the full layered scene (sky gradient, half sun cut by horizon, tapered striped tower, separate lantern and dark cap, layered rocks, 2 V-gulls). Rounds 4–9 stalled at `7/10` because the Critic saw low-contrast gradients as `"flat solid colors"`, until round 10 boosted gradient contrast (`#ff4500`→`#ffcc00` sky, `#4169e1`→`#000080` sea), resolving `Problems: none` and producing the cleanest image of all runs.
  - *Next:* Repeated the exact same code in Run 14 to test run-to-run consistency.

  | Start (round 1) | End (round 10) |
  |-----------------|----------------|
  | ![Run 13 start (round 1)](outputs/run13/round_001.png) | ![Run 13 end (round 10)](outputs/run13/round_010.png) |

- **Run 14** (`outputs/round_001.png`–`outputs/round_030.png`; repeated with nothing changed):
  - *Observed:* Rounds 1–10 again produced a strong layered scene, but the run hit the 30-round cap with 9 reverts (`8, 17, 18, 20, 22, 23, 25, 26, 30`) and scores stuck at `6–7/10`. In round 20, `draw_polygon("tower")` omitted its required `color` argument and errored, so the next call (`draw_rectangle("tower")` red stripe) became `tower`'s first filled shape and clipped the shaft to a floating 10px red bar; the failed redraw pattern recurred after reverts and left `round_030.png` without a tower shaft.
  - *Next hypothesis (unimplemented):* If a failed base-shape call prevents subsequent sub-shape draws for that object from creating a broken clipping mask (or rolls back the partial object redraw), an argument typo won't destroy an existing object.

  | Start (round 1) | End (round 30) |
  |-----------------|----------------|
  | ![Run 14 start (round 1)](outputs/round_001.png) | ![Run 14 end (round 30)](outputs/round_030.png) |

### Summary: what went well vs. what went wrong

- **What went well:**
  - **Reliable loop & bounded context:** State-driven turns (`include_contents="none"`) and per-round PNG saving worked across all 14 runs, and once orchestration moved to ADK `Workflow` with code-gated `Score: N/10` stopping (Runs 11–14), the loop ran cleanly up to 30 rounds without the `stop_drawing` hangs seen in Run 2.
  - **Grounded multimodal vision:** 4× nearest-neighbour upscaling, the 0–199 coordinate ruler, `BEFORE`/`AFTER` image pairs, and measured `changed_pixels` eliminated blur-induced hallucinations (Run 4), out-of-bounds 800px coordinates (Run 5), and false "identical" reverts (Run 5).
  - **Object-based back-to-front rendering:** Named objects, `draw_gradient`, `draw_polyline`, and back-to-front ordering eliminated leftover redraw fragments (Runs 9–14), kept element counts exact, and enabled full layered scenes from round 1 onward (Runs 13–14).
  - **Best result (Run 13):** Visibly improved from round 1 to round 10 (natural rock layering, stronger sky/sea gradients, refined gulls) and stopped cleanly at `8/10`.
- **What went wrong / remaining weaknesses:**
  - **First-shape clipping fragility (still open in `canvas.py`):** Because `objects[name]` is initialized on the first *valid* call in a round, if the base shape call fails validation (e.g., missing `color` on `draw_polygon("tower")` in Run 14 round 20), the next detail call (`draw_rectangle`) becomes the clipping base and collapses the object.
  - **Subtle-change blindness:** Gemma 4 31B misses low-contrast gradients (stalling Run 13 for 6 rounds) and small pixel edits on a 200×200 canvas, leading to repeated zero-progress rounds or reverts even with `NO_CHANGE_NOTICE`.
  - **High run-to-run variance:** Identical prompts and tools produced the best result in Run 13 (10 rounds, `8/10`, 1 revert) and hit the 30-round cap with 9 reverts in Run 14.
