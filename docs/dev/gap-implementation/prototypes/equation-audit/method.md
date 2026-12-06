**Step 1, extraction.** `extract.py` takes every line of a fenced block that holds a relation
marker (`=`, `≈`, `∝`, `<`, `>`, `≤`, `≥`, `->`, `integral`, `Int `) and every inline code span
holding one, including spans that wrap over a line break (19 hits a line-by-line count misses). The
hand classification is in `spec1.py` … `spec6.py`: one entry per hit with the kind, the code
location (file, a regular expression for the evaluating line, optionally the function) and a
note. `classify.py build` merges exact duplicate texts into one record (`records.json`).
One record = one distinct hit text; a fenced line that states two or three relations
(e.g. `U_mean = …, theta0 = …, Y_ps = …`) stays one record.

**Step 2, mapping.** Each regular expression was written after reading the function; it must
resolve to executable lines outside docstrings and comments (`codemap.py`), otherwise
`classify.py` reports it. "Derivation steps" (boundary conditions of a beam, an energy
functional whose minimiser is coded, a constitutive assumption whose closed-form consequence is
coded) are recorded as `code: none found` with the consequence named; they are honest (f)
entries, not missing physics. Where a relation has more than one implementation (half and
full roll-stack model; pitch laws in `band_signatures` and inline in `band_diagnosis`) all are
listed.

**Step 3, execution.** `trace_runs.py` records executed lines of `physicroll/` with
`sys.monitoring` (LINE events, each location disabled after its first hit, so the overhead is
negligible). The engine's spawn pools (`setup_check.run_jobs`, `setup_sensitivity.run_states`,
`band_survey._parallel_rows`) are forced serial by making `multiprocessing.get_context` raise
`OSError` in the harness: every pool already falls back to running the same jobs in the calling
process (documented as giving identical results), so the tracer sees the workers' lines. Runs:
P1 foil mill (quick, detailed), P2 sheet mill (quick, detailed), P3 blank set-up check on the
foil mill with the battery current-collector product (quick); D: the nine `scenarios/` examples
as `band_cli` runs them (`diagnose(case)`), the product survey (`survey_with_mills()`), and the
three set-up examples as the app runs them (table run and the "what moves it" sensitivity run,
quick profile, `path='setup'`). T: 26 test modules picked by grepping `tests/` for the functions
of records not executed in P or D (`t_modules.txt`). A record counts as executed when one of its
evaluating statements ran (`exec_analysis.py`, `exec.json`).

**Step 4, contribution.** `perturb.py` rewrites, in the harness process only, the outermost
function holding the record's executed statements (parsed from the source, instrumented,
compiled with the module's globals, swapped in through `__code__`; no file changes): the value
an assignment produces, a return value, the arguments of an `append`-style call, or the
compared quantities of an `if` (criteria) are multiplied by 1.05; when that changes nothing,
by 2 and by 0.5. Module constants are replaced on the module. The run used is the cheapest
traced run that executed the statement, preferring a cause-finding run (its result carries the
shortlist) when it costs at most twice the cheapest. The canonical result text is compared with
the unperturbed traced run; the unperturbed repeats were byte-identical (`perturb/BASE__*.json`).
`shortlist` = a hypothesis score, standing or rank (or the leading hypotheses / survey
rankings) moved; `numbers` = any other value of the result moved; `none` = identical at all
three factors. A crash under perturbation is recorded as such and counted as reaching the
result. Criteria were run a second time in threshold mode (`perturb.py criteria`, factors
`c1.05`, `c2`, `c0.5`): every comparison inside the statement has its right-hand operand scaled
(for the one chained comparison, EQ-265, the two outer bounds: factors `t…`), because scaling the
value an `ev.append(...)` produces does not move the threshold inside it. A record counts as
reaching the result if any of its runs changed it. Unperturbed repeats were made for
P1_foil_quick, P3_foil_setup_blank_quick, D_cli_bearing_order, D_cli_realistic_header and
D_app_setup_check_table_quick (the runs most perturbations use). Records whose statements are identical share one perturbation.

**Limits.**
- Statement-level scaling is a proxy: it moves the value the statement produces, which for a
  returned dict or an `out.update(...)` moves several quantities at once (records sharing such a
  statement share the answer).
- A criterion moves the result only when a case sits near its threshold; `none` for a
  criterion means "no measured case is near the threshold", not "the rule is dead".
- "Executed" is per statement, not per branch value; one plain run per mill is one case of
  many. Records that act only with optional inputs are in (b) with the example that exercises
  them; a record in (e) can still be reached by a case with the right inputs: "never executed"
  is not "dead code".
- `none` can also mean the value is reported in a part of the result that the scaled
  statement does not feed (e.g. a value recomputed later), or that a value is rounded in text.
- The T set traces only the listed test modules, not the whole suite.
- Scaling cannot move a value used only for its sign, the root of a residual, a boolean, or a
  constant copied into a dataclass default at import; those records carry a note
  (`by_reading.json`), and three of them (EQ-041, EQ-236, EQ-242) are answered by reading.
- Comparison is of the result JSON only; the HTML report is rendered from it, except for a
  few values `band_report` reads elsewhere.

**Reproduce** (from this folder, Python 3.12, `PYTHONPYCACHEPREFIX=$PWD/pycache` keeps byte
code out of the repository):

```
python3.12 extract.py /home/user/PhysicRollModel/docs/band-diagnosis.md raw_hits.json
python3.12 classify.py build            # records.json (classify.py check prints the mapping)
python3.12 trace_runs.py all            # traces/ and results/ for every P and D run
cat t_modules.txt | xargs -P 2 -I{} python3.12 trace_runs.py tests {}
python3.12 exec_analysis.py             # exec.json
python3.12 perturb.py plan && python3.12 perturb.py all
python3.12 build_report.py && python3.12 make_report.py
```
Logs: `trace_runs.log`, `t_runs.log`, `perturb.log`, `base.log`, `perturb/*.json`.
