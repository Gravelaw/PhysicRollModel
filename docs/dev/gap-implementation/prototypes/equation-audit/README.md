# Equation audit: which documented relations reach the output (interim, paused 2026-12-01)

A check of every formula written in `docs/band-diagnosis.md` against the code and the results:
is it implemented, is it executed, and does a change to it change a result. Nothing in
`physicroll` was changed by this audit.

- `report.md`: the findings. Sections 1 to 5 are complete. Section 6 (can a relation move the
  ranking of a worked example) holds the doubling runs on all six worked examples (690 runs);
  of the halving runs 271 of 690 were finished when the work was paused, and none of the 5 %
  follow-up runs.
- `equations.csv`: one row per relation with its code location, category and effect.
- `method.md`: how the relations were extracted, mapped, traced and perturbed.
- `state.tar.gz`: the working state needed to go on without repeating runs (`equations.json`,
  `records.json`, `exec.json`, the plans, and the per-run results in `perturb/` and `perturb2/`).
  The traces and the baseline results are not kept; `trace_runs.py` writes them again.
- The scripts are scratch scripts. They patch values at run time in their own process and
  import private names of `physicroll` as it was at commit `6748fcc`.

To go on: unpack `state.tar.gz` beside the scripts, run `python3.12 perturb2.py all` (finished
runs are skipped; about six hours on four cores for the rest), then `build_report.py`,
`shortlist_analysis.py` and `make_report.py`.

The proposed actions in section 7 of the report are proposals only and are on hold.
