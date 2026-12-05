# Equation audit: which documented relations reach the output (completed 2026-12-05)

A check of every formula written in `docs/band-diagnosis.md` against the code and the results:
is it implemented, is it executed, and does a change to it change a result. Nothing in
`physicroll` was changed by this audit.

- `report.md`: the findings. Sections 1 to 5: the counts and the records that do not contribute.
  Section 6: can a relation move the ranking of a worked example (every relation doubled and
  halved on the six cause-path worked examples, 690 runs each, and changed by 5 % where either
  moved a hypothesis, 148 runs). Section 7: proposed actions (proposals only, on hold). Section 8:
  the relations that only ran in tests, by the feature that switches them on.
- `equations.csv`: one row per relation with its code location, category and effect.
- `method.md`: how the relations were extracted, mapped, traced and perturbed.
- `state.tar.gz`: the working state (`equations.json`, `records.json`, `exec.json`, the plans, and
  the per-run results in `perturb/` and `perturb2/`). The traces and the baseline results are not
  kept; `trace_runs.py` writes them again.
- The scripts are scratch scripts. They patch values at run time in their own process and
  import private names of `physicroll` as it was at commit `6748fcc`. `stage.py` runs the
  follow-up in bounded stages.

Limits, as the report says: six synthetic examples, four of them lengthwise cases on nearly the
same battery-foil pass; a factor of 2 or 0.5 on one relation is a probe of whether the ranking can
react, not an uncertainty estimate.
