# Tasks

## 1. Object-list canvas

- [x] 1.1 Store shapes per session as an ordered `name -> shapes` dict and render the canvas from it; verify with a test that a shape drawn under a name appears on the canvas and in the list
- [x] 1.2 Add the required `name` arg to every drawing tool and apply the replace rule (first draw of a name per round replaces, later ones add, new names go last); verify with tests for the redrawn gull, several shapes in one round, and unchanged order
- [x] 1.3 Clip later shapes to a filled first shape; verify with tests: stripe stays inside a tapered polygon, two-line gull is not clipped
- [x] 1.4 Add `delete_object(name)` with an error listing existing names; verify with tests for delete and unknown name
- [x] 1.5 Snapshot/restore the object list and reset the per-round name set at the Painter turn start; verify restore undoes a draw and a deletion

## 2. Agents and prompts

- [x] 2.1 Add the object list (name + bounding box, in draw order) to the Critic's input; verify with a test on `inject_before_after`
- [x] 2.2 Update the Painter prompt: name every object, redraw by name (outline then details), delete extras, drop "paint over the old one first"; verify by reading `prompts.py`
- [x] 2.3 Update the Critic prompt: count each subject element before scoring, wrong count keeps the score below 8, next steps name an object, never a background-colored patch; verify by reading `prompts.py`

## 3. Verification

- [x] 3.1 Update existing tests for named tools and run `pytest`; all pass
- [ ] 3.2 Run one drawing in `adk web` and check the saved rounds for leftovers and the gull count

## Workflow follow-up

- Archive `improve-spatial-feedback` before archiving this change.
