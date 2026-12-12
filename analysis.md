## Design

- **Pattern & orchestration (`Workflow`)**: Uses an iterative **Generator–Critic** loop (`START -> painter -> critic -> next_round -> done / painter`) implemented as an ADK `Workflow` graph rather than `LoopAgent` (deprecated in ADK 2.14.1) for explicit conditional routing. Stops when the Critic's `Score: N/10` reaches `>= 8` (from round 3 onward, without a revert) or at `MAX_ROUNDS = 30`.
- **Agents & context**:
  - **Painter (`LlmAgent`)**: Sees the current canvas image (plus named objects and bounding boxes) and the Critic's latest `{critique}`, then calls drawing tools to refine the 200×200 PNG.
  - **Critic (`LlmAgent`)**: Sees both `BEFORE` and `AFTER` images plus the exact changed-pixel count, evaluates against an anchored rubric, and can call `revert_round` if a round degraded the image.
  - Both agents use `include_contents="none"`, keeping context bounded to `{round}`, `{critique}`, and the current round's images instead of 30 rounds of history.
- **Vision & canvas tools**:
  - **4× upscaling + ruler**: Model images are upscaled to 800×800 (`MODEL_SCALE = 4`, nearest-neighbour) with a 40px coordinate ruler margin (0–199) so the models can judge edges and coordinates accurately without blurring. This is because at first iterations the painter could not draw details on a little canvas so on further runs I upscaled the image for the painter and used a ruler to match the painted pixels to a 200x200 image
  - **Object-based canvas**: Shapes belong to named objects (`sky`, `tower`, `gull_1`, etc.) and re-render back-to-front, so redrawing an object replaces it cleanly instead of leaving stray artifacts. At there were no shapes  but in the first rounds when the critiquer asked the painter to "move blocks" I notcied the prompts from the critiquer to the painter were unclear so I decided to use a object-based canvas with back to front so from the bigger shapes like sky and sea to smaller objects. 
  - **Snapshots & revert**: Canvas state is snapshotted at the start of each Painter turn so `revert_round` can restore it before the Critic writes its final critique. This was done because the critique and he painter could only see the current iteration so the critiquer did not have any way of knowing if the image improved or not. And for the painter it did not know if the current painting painted any new pixels or not.
##Tools  
  
The painter draws with a custom drawing library.  The painter has only big privities to draw that affect many pixels. painter draws objects instead of pixels so when redrawing the painter replaces the whole object cleanly without leaving fragments and sub shaeps that clip throught.
Invalid inputs return text errors indead of crashing and every call reports changed pixels so the Painter can spot the 0-pixel miss immediatly.

Critic has only ability to restore the image if the next iteration of the image is worse than the last thus preventing regression from compouding accross rounds.