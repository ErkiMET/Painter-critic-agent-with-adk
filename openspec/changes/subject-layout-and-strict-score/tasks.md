# Tasks

## 1. Prompts

- [x] 1.1 Replace `SUBJECT` in `painter_critic/prompts.py` with the layout wording from design.md; verify with `uv run python -c "from painter_critic.prompts import SUBJECT; print(SUBJECT)"`
- [x] 1.2 Add the score-cap line to the rubric in `CRITIC_INSTRUCTION`; verify `uv run --with pytest pytest -q` still passes and the instruction text contains "at most 7"

## 2. README

- [x] 2.1 Update the Subject quote in `README.md` to the new `SUBJECT` text and add a Run 10 observation (25 rounds, 6/10 plateau, 6 -> 10 jump with an unfixed listed problem, saved in `outputs/run10/`); verify by reading the Subject and Observations sections

## 3. Verify in a run

- [ ] 3.1 Move the current `outputs/round_*.png` into `outputs/run10/`, run one drawing, and check that the tower sits in the left third on a rock mound and that no round scoring 8+ lists a visible problem in its critique
