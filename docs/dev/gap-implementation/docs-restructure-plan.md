# Plan: a structure for `docs/`

> **Status (2026-12-06): on hold by the owner's decision, until primary development is
> complete. Nothing has been moved.** The notes this plan calls "waiting" were placed in the
> existing folders on 2026-12-06 (the research folder of November 2026 and
> `docs/dev/gap-implementation/`), so their moves would join tier 1 when this is taken up.
> Tracked in issue 31. The move map is `docs-restructure-tier1-moves.tsv` beside this file.

Planning only. Nothing in the repository was moved, edited or created. Repository state read at
commit `c20a3df` (2026-12-06), clean working tree. 552 tracked files under `docs/` (15 MB).

Companion files in this folder (inputs for the work, not part of the plan's text):
`tier1-moves.tsv` (the 87 tier 1 moves, old path TAB new path, ready for a `git mv` loop),
`tier12-moves.tsv` (tiers 1 and 2), `simulate.py` and `permove.py` (the scripts that counted the
references below by applying a move map to every tracked file), `links.py` (the baseline link check).

---

## 1. The proposed tree

Tier 1 (the request: research and domain analysis) is shown in full. Tier 2 and tier 3 changes are
marked. Everything not shown stays where it is.

```
docs/
├── README.md                         NEW  map of docs/: what each folder holds, what to read first
├── band-diagnosis.md                 stays  guide and theory of the screening tool
├── band-app.md                       stays  guide to the guided app
├── limitations.md                    stays  register (part generated)
├── thin-gauge-products.md            stays  generated product reference
├── simulation-coverage-gaps.md       stays  the maintained gap study
├── core-demonstrator.md              stays  guide to the older core demonstrator
├── images/                           stays  (+ images/frontend-study/, 24 screenshots, NEW)
│
├── domain/                           NEW  products, what they are rejected on, the rolling process
│   ├── README.md
│   ├── products-battery-foil.md
│   ├── products-packaging-foil.md
│   ├── products-heat-exchanger-litho.md
│   ├── battery-foil-grades-by-gauge.md
│   ├── product-requirements-foil.md
│   ├── product-requirements-strip.md
│   ├── process-temperatures.md
│   ├── roll-grinding.md
│   ├── spray-nozzles.md
│   ├── thin-foil-4-to-8-micron.md
│   └── thin-foil-lowest-gauge.md     NEW (waiting note)
│
├── research/                         literature behind a model or a decision, by subject
│   ├── README.md                     REWRITTEN  subjects, read tags, first note per subject
│   ├── corrections-to-delivered-reports.md   <- band-screening-2026-11/README.md (its correction list)
│   ├── roll-gap-and-friction/        README, gap-bite-tribology, roll-gap-equations-and-constants
│   │                                 (<- phase1-equations), aluminium-friction-speed-data
│   ├── thermal-and-coolant/          README, gap-thermal-material-dynamics
│   ├── shape-stack-and-winding/      README, gap-shape-stack-winding, roll-stack-and-closed-gap
│   │                                 (<- phase3-roll-stack-and-closed-gap)
│   ├── transitions-and-dynamics/     README, transitions-models-and-open-data
│   ├── pass-schedules-and-setup/     README, setup-systems-and-transitions-literature
│   │                                 (<- phase4-literature), multipass-theory (<- multipass-theory-2026-10-02)
│   ├── open-data-and-codes/          README, gap-open-data-codes
│   ├── literature-second-pass/       NEW  README, literature-second-pass, gap-ledger, results-A ... results-H
│   ├── cold-rolling-report/          README, the Word/PDF report, report-update (md/docx/pdf),
│   │                                 source-ledger.md, contact-sources.json
│   └── data/                         STAYS  (packaged in the wheel; RunSpecs name these paths)
│
├── studies/                          NEW  studies of the tool itself
│   ├── README.md
│   ├── evidence-audit/               <- research/comprehensive-audit-2026-10-02/ (52 files, same depth)
│   ├── product-first-recipe-framing.md   <- phase4-repo-and-framing.md
│   ├── what-else-to-simulate.md
│   ├── shao-conditional-benchmark.md     <- conditional-benchmark-2026-10-02.md
│   ├── shao-prior-sensitivity.md         <- shao-prior-sensitivity-2026-10-08.md
│   ├── frontend-and-installer-options.md NEW (waiting note)
│   ├── (tier 2) mechanics-audit, mechanics-change-log, energy-specialist-audit, aa5052-study,
│   │            report-sync-*, verification, i01-/p1- validation records
│   └── (tier 3) equation-audit/      <- dev/gap-implementation/prototypes/equation-audit/
│
├── model/                            NEW  how the model works (3 notes in tier 1, the rest in tier 2)
│   ├── README.md
│   ├── multipass-foundation.md           <- research/multipass-foundation-2026-10-02.md
│   ├── checked-schedule-integration.md   <- research/checked-schedule-integration-2026-10-02.md
│   ├── schedule-search-foundation.md     <- research/schedule-search-foundation-2026-10-02.md
│   └── (tier 2) model, capabilities, contact-increment, energy-handoff, passive-contact,
│                operational-replay, sensors, next_modules, v03-foundations, traceability,
│                architecture-and-research-path (<- research.md), v1/ (the 24 v1-* notes)
│
└── dev/
    ├── (tier 2) development-preferences.md  <- docs/development.md
    └── gap-implementation/           STAYS  briefs, app page sources, verify scripts, prototypes
        └── prototypes/
            ├── thin-foil-lowest-gauge/       NEW  lg_checks.py, lg_checks.out
            └── literature-second-pass/       NEW  harness/ (7 scripts), raw-manifest.tsv, small run records
```

## 2. The decisions that matter

1. **Four kinds, four folders.** `domain/` = facts about products and how plants roll them.
   `research/` = literature behind a model or a decision, one sub-folder per subject. `studies/` =
   studies of the tool itself (audits, gap and scope studies, benchmarks, the frontend study).
   `model/` = how the model works. Guides and the maintained registers stay at the top of `docs/`;
   build briefs stay in `docs/dev/`. The top level then holds only what a user reads.
2. **Research subjects follow the eight gap families of the second literature pass** (roll gap and
   friction; material; thermal and coolant; shape, stack and winding; transitions and dynamics;
   surface, pinholes and pack rolling; measurement and control; open data and codes), plus pass
   schedules and set-up, and the founding cold-rolling report. A folder is created only when a note
   exists for it (no empty `material/` yet). New notes therefore have an obvious home.
3. **Nothing the code, the tests, the wheel or a committed artifact reads by path moves in tier 1**,
   with one exception (`spray-nozzles.md`, decision 6). The five maintained documents at the top
   of `docs/`, `docs/research/data/`, `docs/dev/gap-implementation/` (verify scripts, app page
   sources, prototypes) all stay.
4. **History is kept**: every move is a `git mv` in a commit that contains only renames (no edits),
   so `git log --follow` and rename detection work at 100 % similarity. Link fixes come in the next
   commit.
5. **Delivered notes are not rewritten.** Only their relative Markdown links are fixed so they
   resolve. Path strings in prose of historical records (the briefs `SPEC17`-`SPEC27`, prototype
   scripts, the evidence audit's ledgers, delivered notes) stay as written; a new
   `docs/moved-paths.tsv` (old path TAB new path) lets readers and the link checker resolve them.
   Living documents (guides, indexes, code comments, tests) are updated to the new paths.
6. **`spray-nozzles.md` is the one move that reaches committed artifacts**: `physicroll/band_thermal.py`
   writes its path into 8 committed `*.result.json`. Default: move it, change the string, and
   regenerate the 8 demos deliberately in a separate commit after the open pull request is merged;
   `verify_additive.py` will then report exactly 8 changed values at
   `...basis_comparable_source` and nothing else. If the owner wants no artifact change, leave this
   one note in place for now (see open point O3).
7. **Raw research data stays out of the repository** with a manifest: the second pass's raw result
   tables (13.7 MB of CSV), its fetched full texts (12 MB, third-party papers: the repository's own
   rule is not to commit them) and its request cache (82 MB). Scripts, small run records and the
   manifest (name, bytes, SHA-256) go in. The frontend study's 24 screenshots (5.3 MB) go in, under
   `docs/images/frontend-study/` (open point O6).
8. **Do the work after the open pull request is merged**, on a fresh branch, so the restructure
   never collides with the other agent's edits to `band-diagnosis.md`, the briefs or the artifacts.

## 3. The tiers and their cost

| Tier | What moves | Files moved | References that change (living files) | Code / tests / artifacts touched |
|---|---|---:|---|---|
| 1 | `docs/research/` and its sub-folders into `domain/`, `research/<subject>/`, `studies/`, `model/`; three waiting notes added | 87 moved, ~60 added (notes, indexes, scripts, screenshots) | 94 relative Markdown links (38 of them inside the two index files that are rewritten anyway) and 22 path strings | 6 modules (comments and docstrings; one runtime string in `band_thermal.py`), 1 test (`tests/test_reject_limits.py`, a path constant), 8 artifacts (only via `spray-nozzles.md`) |
| 2 | Flat top level: model notes and the `v1-*` series into `model/` and `model/v1/`, audits and validation records into `studies/`, `development.md` into `dev/` | 47 | about 121 more relative links (most inside the `v1-*` series and `core-demonstrator.md`), about 30 more path strings (README, `traceability.md`, `verification.md`, 5 code docstrings) | 5 modules (docstrings only: `model.py`, `slab.py`, `materials.py`, `energy_handoff.py`, `operational_replay.py`); 0 tests; 1 hand-written artifact (`artifacts/flowing_energy_specialist_review.json` names `docs/energy-specialist-audit.md`; default: leave it as written, resolved through `moved-paths.tsv`) |
| 3 | `docs/dev/gap-implementation/` | default: only `prototypes/equation-audit/` (26 files) into `studies/equation-audit/` | 1 (the dev README row) | none for the default. A full split (briefs / prototypes / app sources / tools) would change 8 path constants in 7 test modules (and 4 comments in 3 more), 4 code comments, the depth `parents[4]` in `app-page-sources/build.py`, the gate command everyone runs, and 68 mentions in 38 files; not recommended |

The owner can stop after any tier. Tier 1 alone leaves the top level of `docs/` as it is today, with
`docs/README.md` pointing into the new folders.

## 4. Tier 1 in detail

### 4.1 Move map (87 moves)

Paths are relative to the repository root. `B` = `docs/research/band-screening-2026-11`,
`R` = `docs/research`, `A` = `docs/research/comprehensive-audit-2026-10-02`. "Links in" are
relative Markdown links in other files that must be rewritten; "text" are path strings in living
files that must be rewritten; "own links" are links inside the moved file that change because its
folder changes. Path strings in historical records (briefs, prototype scripts, the audit's ledgers)
are listed as "left, via moved-paths" and are not edited. `B/README.md` links (28, one per report)
disappear with it and are not repeated per row.

| # | Old path | New path | References that change with it |
|---:|---|---|---|
| 1 | `B/products-battery-foil.md` | `docs/domain/products-battery-foil.md` | index only |
| 2 | `B/products-packaging-foil.md` | `docs/domain/products-packaging-foil.md` | index only |
| 3 | `B/products-heat-exchanger-litho.md` | `docs/domain/products-heat-exchanger-litho.md` | index only |
| 4 | `B/battery-foil-grades-by-gauge.md` | `docs/domain/battery-foil-grades-by-gauge.md` | index only (`band_products.py:7424`, `tests/test_recipe_rules.py` cite the file name only; name kept) |
| 5 | `B/product-requirements-foil.md` | `docs/domain/product-requirements-foil.md` | links in: `dev/gap-implementation/README.md`, `SPEC24.md`, `SPEC27.md`; **test**: `tests/test_reject_limits.py:17` `RESEARCH = ROOT/'docs'/'research'/'band-screening-2026-11'` (reads this file and #6); left, via moved-paths: `prototypes/phase4a/m01_matrix.py` (absolute path), `m02_classify.py`, `pqf_checks.py` |
| 6 | `B/product-requirements-strip.md` | `docs/domain/product-requirements-strip.md` | links in: dev README, `SPEC24.md`; test as #5; the link between #5 and #6 is unchanged (same folder) |
| 7 | `B/process-temperatures.md` | `docs/domain/process-temperatures.md` | index only |
| 8 | `B/roll-grinding.md` | `docs/domain/roll-grinding.md` | text: dev README row `SPEC20`; left: `SPEC20.md` |
| 9 | `B/spray-nozzles.md` | `docs/domain/spray-nozzles.md` | links in: `phase3` note (#16); text: dev README row `SPEC22`; **code**: `physicroll/band_thermal.py:940-941` (runtime string, split over two literals); **artifacts**: 8 `artifacts/band_diagnosis/*.result.json` (`along-coil`, `battery-foil`, `lengthwise-bands`, `mill-data`, `realistic-header`, `recipe`, `setup-check`, `setup-check-forces`); left: `SPEC22.md`; `band-diagnosis.md:8183` names the file only (unchanged) |
| 10 | `B/thin-foil-4-to-8-micron.md` | `docs/domain/thin-foil-4-to-8-micron.md` | index only; left: `tf_checks.py` docstring |
| 11 | `B/gap-bite-tribology.md` | `R/roll-gap-and-friction/gap-bite-tribology.md` | links in: `phase3` note (#16) |
| 12 | `B/phase1-equations.md` | `R/roll-gap-and-friction/roll-gap-equations-and-constants.md` | links in: dev README; text: `band-diagnosis.md:6784, 8127`, `simulation-coverage-gaps.md:979`; **code** docstrings: `asperity_contact.py:9`, `halfspace_bite.py:5`, `benchmarks.py:52`; left: `SPEC18.md` |
| 13 | `B/aluminium-friction-speed-data.md` | `R/roll-gap-and-friction/aluminium-friction-speed-data.md` | index only |
| 14 | `B/gap-thermal-material-dynamics.md` | `R/thermal-and-coolant/gap-thermal-material-dynamics.md` | index only |
| 15 | `B/gap-shape-stack-winding.md` | `R/shape-stack-and-winding/gap-shape-stack-winding.md` | index only |
| 16 | `B/phase3-roll-stack-and-closed-gap.md` | `R/shape-stack-and-winding/roll-stack-and-closed-gap.md` | links in: `SPEC23.md:10`; text: `band-diagnosis.md:5176, 8162`; **code** docstrings: `roll_stack.py:6`, `band_roll_stack.py:9`, `benchmarks.py:1625`; own links: 2 (to #11, #9); left: 2 prose paths in #26 |
| 17 | `B/transitions-models-and-open-data.md` | `R/transitions-and-dynamics/transitions-models-and-open-data.md` | links in: `band-diagnosis.md:8202`, dev README, `SPEC25.md`, `SPEC27.md`; left: `tr_checks.py` |
| 18 | `B/phase4-literature.md` | `R/pass-schedules-and-setup/setup-systems-and-transitions-literature.md` | links in: dev README, `SPEC24.md`, `SPEC27.md`, #26; own links: 1 (to #26) |
| 19 | `R/multipass-theory-2026-10-02.md` | `R/pass-schedules-and-setup/multipass-theory.md` | links in: `R/README.md`, #85, #84; own links: 3 (`../energy-handoff.md` etc. become `../../`); frozen audit ledgers: 39 mentions, left |
| 20 | `B/gap-open-data-codes.md` | `R/open-data-and-codes/gap-open-data-codes.md` | index only |
| 21 | `R/Aluminium_cold_rolling_research_for_PhysicRollModel.docx` | `R/cold-rolling-report/` same name | links in: `R/README.md`; same-folder link from #23 unchanged; frozen audit: 384 mentions, and `A/validate_audit.py` checks this path (historical script, not in any gate) |
| 22 | `R/Aluminium_cold_rolling_research_for_PhysicRollModel.pdf` | `R/cold-rolling-report/` same name | as #21 (370 frozen mentions) |
| 23 | `R/report-update-2026-10-02.md` | `R/cold-rolling-report/report-update-2026-10-02.md` | links in: `R/README.md`; own links: 9 (`../x.md` become `../../x.md`, `../../artifacts/` become `../../../artifacts/`) |
| 24 | `R/report-update-2026-10-02.docx` | `R/cold-rolling-report/` same name | none (27 frozen) |
| 25 | `R/report-update-2026-10-02.pdf` | `R/cold-rolling-report/` same name | none (27 frozen) |
| 26 | `B/phase4-repo-and-framing.md` | `docs/studies/product-first-recipe-framing.md` | links in: dev README, `SPEC24.md`, `SPEC25.md`, `SPEC27.md`, #18; text: `band-diagnosis.md` (1, by name in a path) ; own links: 1 (to #18) |
| 27 | `B/what-else-to-simulate.md` | `docs/studies/what-else-to-simulate.md` | index only; left: `we_checks.py` |
| 28 | `R/source-ledger.md` | `R/cold-rolling-report/source-ledger.md` | links in: `docs/passive-contact.md:59`, `R/README.md`; own links: 4 |
| 29 | `R/contact-sources.json` | `R/cold-rolling-report/contact-sources.json` | links in: `docs/research.md:148`, `R/README.md`; link from #28 unchanged |
| 30 | `B/README.md` | `R/corrections-to-delivered-reports.md` | links in: root `README.md:145` (link and its text), `simulation-coverage-gaps.md:20` (retarget to `research/README.md`), `R/README.md`; text: `core-demonstrator.md:150`; own links: 3 of the 31 (the report table is cut out to the indexes, see 4.3) |
| 31 | `R/conditional-benchmark-2026-10-02.md` | `docs/studies/shao-conditional-benchmark.md` | links in: #32; own links: 3 (`data/...` becomes `../research/data/...`, `schedule-search-...` becomes `../model/schedule-search-foundation.md`) |
| 32 | `R/shao-prior-sensitivity-2026-10-08.md` | `docs/studies/shao-prior-sensitivity.md` | own links: 3 (to #31, to `evidence-audit/roadmap.md`, to `../research/data/...`) |
| 33 | `R/multipass-foundation-2026-10-02.md` | `docs/model/multipass-foundation.md` | links in: `capabilities.md:21`, `traceability.md:65`, `R/README.md`, #34; own: 1 (to #19) |
| 34 | `R/checked-schedule-integration-2026-10-02.md` | `docs/model/checked-schedule-integration.md` | links in: `capabilities.md:22`, `traceability.md:71`, `R/README.md`, #35; own: 2 |
| 35 | `R/schedule-search-foundation-2026-10-02.md` | `docs/model/schedule-search-foundation.md` | links in: #31; own: 1 (its `../../scenarios/` links keep working: same depth) |
| 36-87 | `A/<52 files>` | `docs/studies/evidence-audit/<same names>` | links in: `R/README.md` (1); #32 (1). Its own links keep working: same depth (`docs/x/y/`), including the 21 links to `../../../physicroll/` and `../../../tests/`. Its `README.md` names the two rebuild commands with the old path (update those 2 lines, add one line: "paths inside the ledgers refer to the layout at `caec37ef`; see `docs/moved-paths.tsv`"). Its ledgers and `validate_audit.py` keep the old paths (918 frozen mentions). `operational-replay.md` and `i01-validation-2026-10-02.md` link it through a commit-pinned GitHub URL: still valid, no change |

Stays in place: `R/README.md` (rewritten, see 4.3) and `R/data/` (3 files).

Totals for tier 1: 87 files moved; 94 relative links and 22 path strings in living files change
(root README 2, `band-diagnosis.md` 5 and 1 link, `simulation-coverage-gaps.md` 1 and 1 link,
`core-demonstrator.md` 1, dev README 2 and 6 links, audit README 2, code 8 in 6 modules, test 1);
48 path strings in briefs, prototype scripts and delivered prose are left and resolved through
`moved-paths.tsv`; 8 committed artifacts change only through #9.

### 4.2 Renames, merges and splits

- Renamed because the name says nothing to a reader: `phase1-equations` to
  `roll-gap-equations-and-constants`, `phase3-roll-stack-and-closed-gap` to
  `roll-stack-and-closed-gap`, `phase4-literature` to `setup-systems-and-transitions-literature`,
  `phase4-repo-and-framing` to `product-first-recipe-framing`. Dated file names lose the date
  (each of those notes carries it in its first lines). No other renames: the source prefixes
  (`E`, `P3`, `P4`, `PQF`, `BF-` ...) live inside the notes, not in file names.
- **Split proposed, one only**: `band-screening-2026-11/README.md` holds two things, an index of
  21 reports and a long, valuable list "Statements later corrected". Move the file (history) to
  `research/corrections-to-delivered-reports.md`, keep the corrections list and "How to read
  them" there, and move its report table into the new indexes.
- **Notes that hold several subjects, not split** (they are delivered reports; propose only):
  `thin-foil-4-to-8-micron.md` (products and rejects, tool runs, literature, a build list);
  `gap-thermal-material-dynamics.md` (thermal, material, mill dynamics); `phase4-literature.md`
  (set-up systems and transitions). The indexes list each under every subject it covers.
- No merges.

### 4.3 Index files to write

| File | Content |
|---|---|
| `docs/README.md` (new) | One table: folder, what is in it, read first. The top-level guides named first. One line on the naming rule and on `moved-paths.tsv`. |
| `docs/domain/README.md` (new) | Three tables (products; requirements; process), one row per note with date, source prefix and one line, from the band-screening table. Read first: `product-requirements-foil.md`. Points to the generated `../thin-gauge-products.md` as the maintained version. |
| `docs/research/README.md` (rewrite) | The subject folders, the read tags (from the band-screening README), the rule that delivered notes are not edited, a pointer to `corrections-to-delivered-reports.md`. The October reading-order table moves to `cold-rolling-report/README.md`. |
| `docs/research/<subject>/README.md` (8 new) | Notes in the subject with date and prefix, read first, the matching results file of the second pass, related studies and model notes. |
| `docs/research/cold-rolling-report/README.md` (new) | The October text of today's `research/README.md` (report, addendum, reading order), with links fixed. |
| `docs/research/corrections-to-delivered-reports.md` | The moved band-screening README minus its report table. Its links to the 21 notes are rewritten. |
| `docs/studies/README.md` (new) | Audits, gap and scope studies, benchmarks, the frontend study; status of each (current, historical). Read first: `../simulation-coverage-gaps.md`, then `what-else-to-simulate.md`. |
| `docs/model/README.md` (new) | The three multi-pass notes now; tier 2 fills it. |
| `docs/moved-paths.tsv` (new) | Every old path and its new path (the 87 rows, plus later tiers). Read by the link checker. |
| `docs/dev/gap-implementation/README.md` (edit) | 6 links and 2 path strings; rows for the two new prototype folders. |

### 4.4 Naming rule for new notes

- File name: subject first, then aspect, lowercase words joined by hyphens:
  `<subject>-<aspect>.md` (for example `roll-gap-friction-speed-law.md`). No phase numbers, no
  month and no spec number in the name.
- First lines of every new note: title; `Date: YYYY-MM-DD`; `Kind:` (domain, literature research,
  study of the tool, model, guide, brief); `Status:` (research only / maintained / historical,
  superseded by ...); the source prefix if it has one.
- Put it in the folder of its kind, and in research in the folder of its subject; add one row to
  that folder's `README.md`. Scripts and their outputs go in
  `docs/dev/gap-implementation/prototypes/<note-name>/`, named in the note's "Files" part.
- Raw data larger than about 1 MB stays out of the repository; commit a manifest
  (`name`, bytes, SHA-256) and say where the archive is.

### 4.5 The three waiting notes

| Waiting material (scratchpad) | Home | Edits needed on arrival |
|---|---|---|
| `lg/thin-foil-lowest-gauge.md` (76 KB) | `docs/domain/thin-foil-lowest-gauge.md` | 1 relative link (to `thin-foil-4-to-8-micron.md`: same folder, unchanged). Its "Files" part already names `docs/dev/gap-implementation/prototypes/thin-foil-lowest-gauge/` (4 mentions): unchanged. Index row from `lg/readme-row.md` (prefix `LG`). |
| `lg/lg_checks.py`, `lg/lg_checks.out` (24 KB, 192 KB) | `docs/dev/gap-implementation/prototypes/thin-foil-lowest-gauge/` | Docstring line 1 names `docs/research/band-screening-2026-11/thin-foil-lowest-gauge.md`: correct it (new file, not yet a record). |
| `lit2/literature-second-pass.md` (76 KB), `gap-ledger.md` (48 KB), `results-A.md` ... `results-H.md` (8 files, about 70 KB) | `docs/research/literature-second-pass/` | 27 relative links written for `band-screening-2026-11/` (to `../../limitations.md`, `../../simulation-coverage-gaps.md` and 12 sibling reports): rewrite to the new layout before the first commit. Its "Files" part says "not in the repository": rewrite to the committed paths and the archive. Index row from `lit2/readme-row.md` (prefix `L2`). |
| `lit2/harness/` (7 scripts, 102 KB, plus a `__pycache__` to leave behind) | `docs/dev/gap-implementation/prototypes/literature-second-pass/harness/` | none |
| `lit2/raw/`: `_stats.json`, `_stats_round2.json`, `_read_log.jsonl`, `_run.log`, `exa_runs.md`, `_note_*.md` (about 150 KB), and the 40 `*_top.txt` (450 KB, the screened titles that were read) | `.../prototypes/literature-second-pass/raw/` | none |
| `lit2/raw/*_all.csv` and `*_round2.csv` (48 files, 13.7 MB) | **out of the repository**: one archive (owner's choice of place, default a release asset of the repository); `raw-manifest.tsv` with name, bytes and SHA-256 committed | The note's `raw/G-...` mentions then resolve through the manifest |
| `lit2/fulltext/` (24 files, 12 MB: fetched third-party papers) and `lit2/cache/` (82 MB) | **not committed**: third-party full texts (the research README says the repository holds none) and a request cache | none; the note already says the cache is not delivered |
| `fe/frontend-and-installer-options.md` (48 KB) | `docs/studies/frontend-and-installer-options.md` | no relative links; its "Files" part names `shots/` and `work/`: point `shots/` to `../images/frontend-study/` and say `work/`, `web/`, `runs*/` (about 300 MB of probes and fetched pages) were not kept |
| `fe/shots/` (24 PNG, 5.3 MB) | `docs/images/frontend-study/` | none (the study names the folder, not single files) |
| `fe/SPEC28.md` (84 KB, a build brief, not one of the three notes) | `docs/dev/gap-implementation/SPEC28.md` when the owner accepts it (open point O7) | It names `app-page-sources/` by path: one more reason not to move that folder |

### 4.6 What does not move, and why

| Path | Reason |
|---|---|
| `docs/research/data/` (3 JSON) | Packaged in the wheel as `physicroll/_resources/shao_research/`; the paths `docs/research/data/shao2015_*.json` are identities inside `physicroll/workflows.py:44-56`, in four RunSpecs (two under `physicroll/_resources/examples/`, two under `scenarios/`) with source hashes, and `tests/test_package_resources.py:14`, `tests/test_conditional_workflows.py:64` compare them. A move changes packaged RunSpecs. |
| `docs/limitations.md` | Written by `python -m physicroll.limitations --write docs/limitations.md`; `tests/test_limitations_register.py` and `physicroll/reject_register.py` name it. It cites no research note by path (checked: only 3 relative links, to `band-app.md`, `band-diagnosis.md`, `simulation-coverage-gaps.md`), so tier 1 does not touch it. |
| `docs/thin-gauge-products.md` | Generated by `python -m physicroll.band_products --write`; its path is printed in 21 committed artifacts (every `*.report.html` and 10 `*.result.json`), in `band_diagnosis.py`, `band_survey.py`, `scenarios/band_diagnosis_template.json` and `tests/test_band_products.py`. |
| `docs/band-diagnosis.md`, `docs/band-app.md` | The guides: README (14 links), code (`band_plain.py`, `band_diagnosis.py`, `benchmarks.py`, `band_survey.py`), tests (`test_band_diagnosis.py`, `test_band_plain.py`, `test_benchmarks_boe20.py`), the template scenario. |
| `docs/simulation-coverage-gaps.md` | Read by `tests/test_benchmarks_boe20.py:35` and `tests/test_limitations_register.py:11`. A gap study by kind, but maintained and read by tests: it stays at the top with the guides. |
| `docs/dev/gap-implementation/` | The gate: `verify_additive.py` (run from root), `verify_tests.sh` (named by 5 test modules); `app-page-sources/build.py` locates `physicroll/` by `parents[4]` and the briefs SPEC23-SPEC28 tell coders to edit that folder; 3 tests read prototype outputs by path. |
| `docs/images/band-app/` | Root README embeds the 5 images. |

## 5. Safety

### 5.1 Order of work

1. Wait for the open pull request to merge. Branch from the merged main. Run the gate once and
   keep its output as the baseline (all checks in 5.5).
2. Commit A, **link checker only**: add `scripts/check_doc_links.py` and `tests/test_doc_links.py`
   (5.2) with an allowlist of the 4 path strings that are already missing today. Green.
3. Commit B, **renames only**: the 87 `git mv` from `tier1-moves.tsv` (create the folders with
   `mkdir -p` first). No content edits, so Git records pure renames. The checker now fails: expected.
4. Commit C, **references**: fix the 94 links and 22 strings of 4.1 (code comments and the test
   constant included, `band_thermal.py` excepted); write `docs/moved-paths.tsv` and the indexes
   of 4.3; cut the report table out of `corrections-to-delivered-reports.md`. Checker green; gate
   green; artifacts byte-identical (`git diff --stat artifacts/` empty).
5. Commit D, **waiting notes**: add the three notes, scripts, small raw records, the manifest and
   screenshots (4.5), with their links already rewritten. Checker green.
6. Commit E, **the spray-nozzle source string** (only if O3 stays at its default): change
   `band_thermal.py:940-941`, regenerate the 8 demos with the repository's usual regeneration
   commands, run `verify_additive.py -v` and confirm the only "changed" entries are the 8
   `basis_comparable_source` values. State this in the commit message.
7. Tier 2 and tier 3, if wanted, each as its own pair of commits (renames, then references).

Each commit leaves the repository consistent except B, which is never pushed alone (push B and C
together).

### 5.2 The link checker (standard library only)

`scripts/check_doc_links.py`, run by `tests/test_doc_links.py` (so CI's
`python -m unittest discover -s tests` runs it on both OSes) and runnable alone:

1. Every tracked `.md` file: every Markdown link `](target)` that is not a URL or a pure `#anchor`
   resolves to an existing tracked file or folder, relative to the file. Skip fenced code blocks.
   Optional second step: an `#anchor` into a `.md` file matches a heading slug (GitHub rules).
2. Every tracked text file in `physicroll/`, `tests/`, `scripts/`, `scenarios/`, `artifacts/`,
   `docs/` and root `README.md`: every string matching `docs/[A-Za-z0-9_./-]*[A-Za-z0-9_/]`
   exists, **or** is listed (or under a folder listed) in `docs/moved-paths.tsv` with an existing
   new path, **or** is in a short allowlist. Today the allowlist needs 4 entries:
   `docs/artifacts` (a prose fragment in the audit), `docs/dev/gap-implementation/prototypes/spec26/`
   (a planned folder, `SPEC26.md`), `docs/dev/gap-implementation/research_phase1_equations.md`
   (the brief that moved it, `SPEC18.md`), `docs/research/data/shao2015_` (a glob prefix in
   `v1-portable-package.md`). Living files (code, tests, README, guides, indexes) must not rely on
   `moved-paths.tsv`: the checker reports those separately as errors.
3. `Path` joins in tests (`ROOT / 'docs' / ...`) are not parsed: those tests fail on their own if
   the file is missing, which is the same signal.
4. Output: one line per broken reference, `file:line: target`. Exit 1 if any.

Baseline measured today with the same rules: 0 broken relative Markdown links in 552 tracked
`docs/` files plus root README; 4 missing `docs/` path strings (the allowlist above).

### 5.3 `docs/limitations.md`

Tier 1 does not change the register's paths: neither the generator (`physicroll/limitations.py`,
`physicroll/reject_register.py`) nor the hand-written part cites a research note by path. So no
regeneration is needed. Still run `python3 -m physicroll.limitations --check docs/limitations.md`
after commit C and E. If a later tier changes a path the generator prints, regenerate with
`--write`, then `--check` must pass.

### 5.4 Committed artifacts

| Artifact | Path it prints | Tier | Default |
|---|---|---|---|
| 8 `artifacts/band_diagnosis/*.result.json` | `docs/research/band-screening-2026-11/spray-nozzles.md` (from `band_thermal.py`) | 1 | regenerate on purpose, commit E (or leave the note in place: O3) |
| 11 `*.report.html` and 10 `*.result.json` in `artifacts/band_diagnosis/` | `docs/thin-gauge-products.md` | none | the file does not move |
| `artifacts/flowing_energy_specialist_review.json` (hand-written, no generator found) | `docs/energy-specialist-audit.md` | 2 | leave the artifact unchanged; the path resolves through `moved-paths.tsv` |
| `physicroll/_resources/examples/v1_shao_*.runspec.json`, `scenarios/v1_shao_*.runspec.json` | `docs/research/data/*.json` | none | `data/` does not move |

### 5.5 Checks after each step

- `python3 scripts/check_doc_links.py` (new).
- `python3 docs/dev/gap-implementation/verify_additive.py -v`: "additive only" after commits C
  and D; after E, exactly the 8 expected changed paths.
- `git diff --stat HEAD~1 -- artifacts/` empty after C and D.
- `python3 -m physicroll.limitations --check docs/limitations.md`.
- `python3 scripts/smoke.py`; `python3 scripts/check_installed_wheel.py` (proves the wheel does
  not depend on `docs/`; nothing under `docs/` is in `package-data`).
- The test modules that name docs paths: `tests.test_reject_limits` (changes in tier 1),
  `tests.test_recipe_rules`, `tests.test_package_resources`, `tests.test_conditional_workflows`,
  `tests.test_limitations_register`, `tests.test_benchmarks_boe20`, `tests.test_band_products`,
  `tests.test_band_diagnosis`, `tests.test_band_plain`, `tests.test_band_grinding`,
  `tests.test_setup_check_targets`, `tests.test_route_friction`, `tests.test_band_app`,
  `tests.test_band_app_setup`, plus the new `tests.test_doc_links`.
- Then `bash docs/dev/gap-implementation/verify_tests.sh` and the full
  `python -m unittest discover -s tests -q` as CI runs it.
- `git log --follow --oneline docs/domain/spray-nozzles.md` shows the old history (rename kept).

## 6. Open points, each with a default

| # | Question | Default |
|---|---|---|
| O1 | Is the comprehensive audit a study of the tool or literature research? It is both (a source ledger of 182 identities and a code audit with a roadmap). | `studies/evidence-audit/` (audits are studies; same depth keeps its 21 outward links working). |
| O2 | `roll-grinding.md`, `spray-nozzles.md`, `process-temperatures.md`: domain (process practice) or research (the basis of the grinding rules and the spray model)? | `domain/` (they describe plant equipment and practice); the research subject indexes link them. |
| O3 | `spray-nozzles.md` reaches 8 committed artifacts. | Move it and regenerate the 8 demos on purpose in a separate commit (E). Alternative: leave it at its old path until the next planned regeneration (then `band-screening-2026-11/` keeps one file). |
| O4 | Rename the phase-named notes? | Yes, the four renames of 4.2. |
| O5 | Raw tables of the second pass (13.7 MB). | Out of the repository, as a release asset; manifest with SHA-256 committed; the 450 KB of screened titles committed. Full texts and cache never committed. |
| O6 | Screenshots of the frontend study (5.3 MB, +35 % on `docs/`). | Commit all 24 under `docs/images/frontend-study/` as they are (they are the observations behind the study's ids). Alternative: only the 8 that show defects. |
| O7 | `fe/SPEC28.md` (a build brief next to the frontend study). | Not part of the docs restructure; add it to `docs/dev/gap-implementation/` when the owner accepts it, unchanged (it names `app-page-sources/`). |
| O8 | The three multi-pass development notes leave `research/`. Where? | `docs/model/` in tier 1 (their kind), so they move only once. |
| O9 | The second pass's per-family results: one bundle or spread into the subject folders? | One bundle in `research/literature-second-pass/`; each subject README links its family file. |
| O10 | Historical records (briefs, prototype scripts, the audit's ledgers, delivered prose) keep old paths? | Yes, resolved by `docs/moved-paths.tsv`; only living files are updated. |
| O11 | Tier 2 and tier 3. | Do tier 2 after tier 1 has settled (it is cheap: no tests, docstrings only, one hand-written artifact left as is). In tier 3 move only the equation audit. |
| O12 | `docs/dev/gap-implementation/verify_tests.sh` hard-codes one session's scratch path (`S=/tmp/claude-0/.../scratchpad/vt`). Not a docs question, noticed in passing. | Leave; mention to the owner. |

---

## 7. Inventory

Kinds: **G** user guide; **M** model description; **D** domain analysis (products, requirements,
process); **L** literature research behind a model or a decision; **S** study of the tool (audit,
gap study, verification, benchmark); **B** build brief; **P** prototype or check script with
outputs; **Gen** generated file; **Bin** binary deliverable; **Idx** index. Dates are from the
file's header where it has one, else the first commit date (marked "git"). How far I read: for
every top-level file and every note in `docs/research/`, the first lines (about 8) and the commit
dates; for the 21 band-screening reports, also their one-paragraph description in the
band-screening index; the audit's files from its own README table and names; the briefs from the
dev README and their first lines; the prototypes from listings only. No file was read in full.

### 7.1 Top level of `docs/` (53 files)

| File | What it is | Kind | Date | Status |
|---|---|---|---|---|
| `aa5052-study.md` | AA5052 three-pass literature comparison and conditional gauge search | S | 2026-09-30 (git) | historical; continued by the Shao conditional benchmark |
| `band-app.md` | Guide to the guided browser app (1265 lines) | G | 2026-12-05 (git) | current |
| `band-diagnosis.md` | Guide and theory of the band screening tool (8211 lines) | G, M | 2026-12-06 (git) | current, maintained |
| `capabilities.md` | Physics capability boundary of the core model | M | 2026-12-05 (git) | current |
| `contact-increment.md` | Optional contact and material mechanics increment | M | 2026-09-30 | current for the core demonstrator |
| `core-demonstrator.md` | Guide to the older core demonstrator and its workflows | G | 2026-11-25 (git) | current |
| `development.md` | Development preferences (which model to use, review rules) | process note | 2026-09-30 | historical |
| `energy-handoff.md` | Optional flowing-strip energy handoff | M | 2026-10-01 | current for the core |
| `energy-specialist-audit.md` | Specialist audit of the energy handoff | S | 2026-10-01 | historical record |
| `i01-validation-2026-10-02.md` | I01 passive-contact validation record | S | 2026-10-02 | historical |
| `limitations.md` | Register of limitations and exceptions (part generated) | Gen + G | 2026-12-06 (git) | current, maintained |
| `mechanics-audit.md` | Specialist mechanics and dimensional audit of v0.3 | S | 2026-10-01 | historical record |
| `mechanics-change-log.md` | Append-only mechanics findings log | S | 2026-10-01 (git) | historical (append-only) |
| `model.md` | Process model contract, equations and limits (core) | M | 2026-09-30 | current for the core |
| `next_modules.md` | Sensor-to-physics roadmap after prototype 0.2 | M (plan) | 2026-09-30 | superseded by the evidence-audit roadmap and the gap study |
| `operational-replay.md` | O0 operating-phase and model-readiness contracts | M | 2026-10-05 | current |
| `p1-operational-validation-2026-10-05.md` | P1 operating-contract validation record | S | 2026-10-05 | historical |
| `passive-contact.md` | Optional passive contact boundary for the energy ledger | M | 2026-10-02 | current |
| `report-sync-contact-increment.md` | Report-sync packet for the contact increment | S | 2026-10-01 | historical |
| `report-sync-energy-handoff.md` | Report-sync packet for the energy handoff | S | 2026-10-01 | historical |
| `research.md` | Engineering architecture and research path of prototype 0.1 | M | 2026-09-30 | historical; partly superseded |
| `sensors.md` | Disconnected sensor and force-observation map | M | 2026-11-20 (git) | current |
| `simulation-coverage-gaps.md` | Literature gap study and implementation status (1083 lines) | S | 2026-11-18 | current, maintained |
| `thin-gauge-products.md` | Product reference, generated from `band_products.py` (3080 lines) | Gen, D | 2026-11-25 (git) | current |
| `traceability.md` | Research to implementation traceability (core) | S | 2026-10-02 (git) | historical |
| `v03-foundations.md` | v0.3 research-informed foundations (candidate) | M | 2026-09-30 | superseded by `mechanics-audit.md` and `aa5052-study.md` (it says so) |
| `v1-checked-workflows.md` | Checked public workflows, first W3 adapter (CLI usage) | G, M | 2026-10-10 (git) | current |
| `v1-conditional-workflows.md` | Conditional benchmark and sensitivity adapters | G, M | 2026-10-10 (git) | current |
| `v1-contract-foundation.md` | W0 baseline and W1 contract | M | 2026-10-10 (git) | historical record |
| `v1-editor.md` | Local scenario editor | G | 2026-10-10 (git) | current |
| `v1-integration-critical-path.md` | Transient integration critical path, status | M (plan) | 2026-10-10 (git) | historical status |
| `v1-operating-workflow.md` | Offline operating replay adapter | G, M | 2026-10-10 (git) | current |
| `v1-portable-package.md` | W2 portable package (wheel resources) | M | 2026-10-10 (git) | current |
| `v1-run-bundle.md` | Reproducible run bundle | G | 2026-10-10 (git) | current |
| `v1-scope-amendment-2026-10-10.md` | Scope amendment: transient solver and interface | decision record | 2026-10-10 | historical |
| `v1-search-workflow.md` | Finite schedule-search workflow | G, M | 2026-10-10 (git) | current |
| `v1-transient-T0-design.md` | T0 transient solver design candidate | M (design) | 2026-10-10 (git) | design record |
| `v1-transient-T1.md` | T1 prescribed-motion transport contract | M | 2026-10-10 (git) | current |
| `v1-transient-T2-event-sequence.md` | Bounded two-reel event sequence | M | 2026-10-10 (git) | current |
| `v1-transient-T2-integrated.md` | Torque-driven elastic span and right reel | M | 2026-10-10 (git) | current |
| `v1-transient-T2-isolated-donor-restart.md` | One isolated internal donor restart | M | 2026-10-10 (git) | current |
| `v1-transient-T2-isolated-recapture.md` | One isolated reel release-to-wind recapture | M | 2026-10-10 (git) | current |
| `v1-transient-T2-pickup-decision.md` | T2 stored-strain pickup decision | M (decision) | 2026-10-10 (git) | current |
| `v1-transient-T2-two-reel.md` | Pre-engaged two-reel elastic-span increment | M | 2026-10-10 (git) | current |
| `v1-transient-T2A-benchmark.md` | T2A shaft, span and reel benchmarks | M, S | 2026-10-10 (git) | current |
| `v1-transient-T2A5-design.md` | T2A5 distributed moving elastic-span benchmark | M (design) | 2026-10-10 (git) | implemented |
| `v1-transient-T2A6-design.md` | T2A6 append-only reaction reel benchmark | M (design) | 2026-10-10 (git) | implemented |
| `v1-transient-T2A7-design.md` | T2A7 torque-driven span and reel benchmark | M (design) | 2026-10-10 (git) | implemented |
| `v1-transient-T2A8-design.md` | T2A8 retained-strain release to first tension zero | M (design) | 2026-10-10 (git) | implemented |
| `v1-transient-T2A9-design-candidate.md` | T2A9 matched reaction-mode reversal | M (design) | 2026-10-10 (git) | implemented (its status line says so) |
| `v1-transient-T3-3d-verification-candidate.md` | T3 full 3D verification candidate | M (design) | 2026-10-10 (git) | candidate, not implemented |
| `verification.md` | Verification and portable handoff of the first build | S | 2026-09-30 | historical |
| `images/band-app/*.png` (5) | Screenshots of the app used in the root README | Bin | 2026-11/12 | current |

### 7.2 `docs/research/` top (13 files and 3 data files)

| File | What it is | Kind | Date | Status |
|---|---|---|---|---|
| `README.md` | Entry point of the October research record, link to the November reports | Idx | 2026-10-02 (updated later) | partly stale (its reading order covers October only) |
| `Aluminium_cold_rolling_research_for_PhysicRollModel.docx` / `.pdf` | Full research report, 53-page revision | Bin, L | 2026-10-02 | historical snapshot of code `fbafee54` |
| `report-update-2026-10-02.md` / `.docx` / `.pdf` | Status addendum to the 30 September report | L | 2026-10-02 | historical (its own header says so) |
| `source-ledger.md` | Claim-level source index for the addendum | L | 2026-10-02 | historical |
| `contact-sources.json` | Source records of the contact work | L (data) | 2026-10-02 | historical |
| `multipass-theory-2026-10-02.md` | Multi-pass theory and scheduler boundary | L | 2026-10-02 | current as theory record |
| `multipass-foundation-2026-10-02.md` | Prescribed multi-pass foundation (code increment) | M | 2026-10-02 | current for the core |
| `checked-schedule-integration-2026-10-02.md` | Checked multi-pass solver integration | M | 2026-10-02 | current for the core |
| `schedule-search-foundation-2026-10-02.md` | Bounded schedule search foundation | M | 2026-10-02 | current for the core |
| `conditional-benchmark-2026-10-02.md` | Shao AA5052 conditional benchmark replay | S | 2026-10-02 | current |
| `shao-prior-sensitivity-2026-10-08.md` | Shao prior-history sensitivity, no fit | S | 2026-10-08 | current |
| `data/shao2015_raw.json`, `shao2015_conditional_adapter.json`, `shao2015_prior_sensitivity.json` | Source transcription, adapter and study contract; packaged in the wheel | L (data) | 2026-10 | current, read through the package |

### 7.3 `docs/research/band-screening-2026-11/` (22 files)

| File | What it is | Kind | Date | Status |
|---|---|---|---|---|
| `README.md` | Index of the reports, read tags, and "Statements later corrected" | Idx + corrections | 2026-11-19 (git), updated 2026-12-05 | current |
| `products-battery-foil.md` | Battery and electronics foil: gauges, alloys, tempers, routes (`BF-`) | D | 2026-11-19 (git) | delivered; one statement corrected in the catalogue (8011 strength) |
| `products-packaging-foil.md` | Packaging and household foil (`PK-`) | D | 2026-11-19 (git) | delivered; PK-S16 corrected in the catalogue |
| `products-heat-exchanger-litho.md` | Heat-exchanger stock, litho and thin strip (`HX-`) | D | 2026-11-19 (git) | delivered |
| `battery-foil-grades-by-gauge.md` | Which alloy and temper at which gauge (`BG-`) | D | 2026-11-19 (git) | delivered |
| `process-temperatures.md` | Strip, oil and roll temperatures in foil rolling (`PT-`) | D | 2026-11-19 (git) | delivered; PT-T18/T19 qualified by the spray report |
| `gap-bite-tribology.md` | Gap study: roll bite, friction, lubrication (`BT-`) | L | 2026-11-18 | delivered; barrel length corrected (P3-JIA11) |
| `gap-shape-stack-winding.md` | Gap study: shape, stack, winding, flatness (`SS-`) | L | 2026-11-19 (git) | delivered; entry/exit gauge corrected (P3-MAS83) |
| `gap-thermal-material-dynamics.md` | Gap study: thermal, material, dynamics (`TM-`) | L (three subjects) | 2026-11-19 (git) | delivered |
| `gap-open-data-codes.md` | Open data, codes, benchmarks, validation plan (`OD-`) | L | 2026-11-18 | delivered |
| `phase1-equations.md` | Equations and constants the gap reports cite (`E1`-`E19`) | L | 2026-11-19 | delivered; behind `halfspace_bite.py`, `asperity_contact.py` |
| `roll-grinding.md` | Roll grinding for foil mills (`RG`) | D (process) | 2026-11-20 | delivered; behind SPEC20 |
| `spray-nozzles.md` | Coolant nozzles and spray headers (`SN`) | D (process) | 2026-11-20 | delivered; behind SPEC22 |
| `phase3-roll-stack-and-closed-gap.md` | Four-high stack, closed gap, width coupling (`P3`) | L | 2026-11-21 | delivered; part 4 all corrected in the guide |
| `phase4-literature.md` | Set-up systems, transitions, rejects by pass (`P4`) | L | 2026-11-23 | delivered |
| `phase4-repo-and-framing.md` | What the code computes toward a product-first recipe; Houses of Quality | S | 2026-11-23 | delivered; findings corrected (appendix items 1-5) |
| `product-requirements-foil.md` | What each of 19 foil products is rejected on (`PQF`) | D | 2026-11-25 | delivered; read by `tests/test_reject_limits.py` |
| `product-requirements-strip.md` | Same for 8 strip products (`PQS`) | D | 2026-11-25 | delivered; read by `tests/test_reject_limits.py` |
| `transitions-models-and-open-data.md` | Threading, ramps, tail-out: models and open data (`TR`) | L | 2026-11-25 | delivered |
| `aluminium-friction-speed-data.md` | Friction against rolling speed for aluminium (`AS`) | L | 2026-11-30 | delivered |
| `what-else-to-simulate.md` | What the tool could simulate next, ranked (`WE`) | S | 2026-12-05 | delivered |
| `thin-foil-4-to-8-micron.md` | Final gauges 4-8 µm: products, tool runs, literature, build list (`TF`) | D (several subjects) | 2026-12-05 | delivered |

### 7.4 `docs/research/comprehensive-audit-2026-10-02/` (52 files; evidence audit of 2026-10-02 at `caec37ef`; all historical snapshot)

| Files | What they are | Kind |
|---|---|---|
| `README.md` | Findings, corpus reconciliation, deliverable table, rebuild commands | Idx, S |
| `audit-scope.md` | Audit contract: scope, identity, copyright, user decisions | S |
| `roadmap.md` | End-to-end roadmap with phase gates | S (plan) |
| `gaps-and-backlog.md` | Gap register and backlog | S |
| `validation-and-deployment-checklists.md` | Validation, packaging and deployment checklists | S |
| `implementation-traceability.md`, `traceability.csv` | Code, units, tests audit; 52-row traceability | S |
| `annotated-source-review.md`, `source-ledger.json`, `source-ledger.csv`, `source-counts.json`, `citation-occurrences.csv`, `original-bibliography.json`, `additional-sources.json`, `url-aliases.json`, `baseline-files-scanned.json` | The source corpus: 182 identities, access depth, counts, occurrences | L (ledger, generated by `build_inventory.py`) |
| `contact-review.md` + `contact-source-reviews.json` | Mechanics, contact, foil, numerics review | L |
| `materials-thermal-review.md` + `materials-thermal-source-reviews.json` | Hardening, temperature, heat review | L |
| `sensing-profile-review.md` + `sensing-profile-source-reviews.json` | Sensors, stack, profile, flatness review | L |
| `optimisation-data-review.md` + `optimisation-data-source-reviews.json` | ML, identifiability, optimisation review | L |
| `benchmark-independent-review.md` + `benchmark-source-reviews.json` | Calibration contract and datasets, independent check | S, L |
| `supplemental-route-review.md` + `supplemental-route-source-reviews.json` | Pass history, route, patents | L |
| `fundamentals-review.md`, `fundamentals-independent-review.md`, `fundamentals-mechanics-review.md`, `fundamentals-materials-thermal-review.md`, `fundamentals-numerics-optimisation-review.md` + 3 `*-source-reviews.json` | Fundamentals bibliography and reviews | L |
| `p1-p2-access-priorities.md` + `p1-p2-access-source-reviews.json` | Access blockers and alternatives | L |
| `thermal-numerical-handoff.md`, `thermal-handoff-independent-review.md`, `thermal-demo-checks.json` | Thermal defect, corrective alternatives, demo evidence | S |
| `operational-phase-review.md`, `operational-papers-review.md`, `operational-independent-review.md`, `operational-papers-independent-review.md`, `operational-oem-source-reviews.json`, `operational-papers-source-reviews.json`, `integration-source-reviews.json` | Operational phases: requirements and sources | L, S |
| `independent-review.md` | First publication review record (159 sources) | S |
| `build_inventory.py`, `validate_audit.py`, `validation-results.json` | Ledger builder and validator (use `parents[2]`, read baseline Git objects); the validator's checks against later commits would not pass today, and it is in no gate | P |

### 7.5 `docs/dev/gap-implementation/` (404 files)

| Path | What it is | Kind | Date | Status |
|---|---|---|---|---|
| `README.md` | What each brief and prototype folder is | Idx | 2026-11 / 12 | current |
| `SPEC-house-rules.md` | House rules every brief refers to | B | 2026-11 | current |
| `SPEC17.md` ... `SPEC19.md` | Phase 0, 1, 2 briefs | B | 2026-11 | built, historical |
| `SPEC20.md`, `SPEC21.md`, `SPEC22.md` | Grinding corrections; limitations register; spray header step 1 | B | 2026-11 | built |
| `SPEC23.md` ... `SPEC26.md` | Phase 3a, 4a, 4b, route friction | B | 2026-11 / 12 | built |
| `SPEC27.md` | The recipe | B | 2026-12 | planned (README: not yet built) |
| `ux-review-2026-11.md` | Interface review of the app; cited by `band_plain.py` and 3 tests | S | 2026-11-30 | input; package 2 acted on (per code comments) |
| `verify_additive.py`, `verify_tests.sh` | The gate scripts | P (tool) | — | current; named by 5 tests |
| `app-page-sources/` (13 files) | App page sources (`0*.js`, `app.css`) and `build.py` (writes `physicroll/band_app_assets.py`) | source | — | current |
| `prototypes/phase0/` (10) | Phase 0 planner scripts (`s21`) | P | 2026-11 | historical |
| `prototypes/phase1/` (48) | Phase 1 planner scripts, `SPEC18_before_amendment.md` | P | 2026-11 | historical |
| `prototypes/phase1-research/` (8) | Scripts and part notes of the equations research (`s24`), Fleck checks | P | 2026-11 | historical |
| `prototypes/phase2/` (19) | Phase 2 planner scripts (`s25`) | P | 2026-11 | historical |
| `prototypes/phase3-research/` (9) | Phase 3 research scripts (benchmarks, kiss onset) | P | 2026-11 | historical |
| `prototypes/phase3a/` (69) | `p3a/` planner and `p3r/` research prototypes re-run, with outputs | P | 2026-11 | historical |
| `prototypes/phase4-research/` (69) | Phase 4 research: `literature/p4_checks.py`, `repo/` runners and `out/` (48 outputs); `out/` read by `tests/test_setup_check_targets.py` | P | 2026-11-23 | historical, read by a test |
| `prototypes/phase4a/` (33) | SPEC24 planner scripts and outputs | P | 2026-11 | historical |
| `prototypes/phase4b/` (23) | SPEC25 planner scripts, outputs, a pickle | P | 2026-11 | historical |
| `prototypes/route-friction/` (27) | SPEC26 prototypes; `a08_flow_stress_split.json` read by `tests/test_route_friction.py` | P | 2026-12 | historical, read by a test |
| `prototypes/recipe/` (19) | SPEC27 planner prototypes and outputs | P | 2026-12 | current input to SPEC27 |
| `prototypes/equation-audit/` (26) | Audit of which formulas of the guide reach the output: report, CSV, scripts, `state.tar.gz` | S + P | 2026-12-05 | completed; actions on hold |
| `prototypes/grinding-research/` (2) | Check scripts of the roll-grinding report | P | 2026-11-20 | historical |
| `prototypes/product-requirements-research/` (2) | Arithmetic of the two requirements reports | P | 2026-11-25 | historical |
| `prototypes/spray-nozzle-research/` (1) | Check script of the spray report | P | 2026-11-20 | historical |
| `prototypes/thin-foil-4-to-8-micron/` (2) | `tf_checks.py` and its output | P | 2026-12-05 | historical |
| `prototypes/transitions-research/` (7) | Transitions checks; `boe20/boe20_tables.json` read by `tests/test_benchmarks_boe20.py` and cited by `physicroll/boe20_data.py` | P | 2026-11-25 | read by a test |
| `prototypes/what-else-research/` (2) | `we_checks.py` and output | P | 2026-12-05 | historical |

44 prototype files contain the absolute path `/home/user/PhysicRollModel/...`; they are not portable
whatever the layout.

## 8. Reference map

### 8.1 Patterns searched

Over all tracked files (`git ls-files`, binaries skipped; compiled `__pycache__` files are not
tracked and were ignored):

- `docs/[A-Za-z0-9_./-]*` (every literal docs path);
- `band-screening-2026-11`, `comprehensive-audit`, `gap-implementation`, `prototypes/`,
  `research/` without the `docs/` prefix;
- the base name of every file under `docs/research/` (finds citations by name only);
- `'docs'` in `Path` joins and `os.path.join` in `tests/` and `physicroll/`;
- every Markdown link `](target)` in every tracked `.md`, resolved relative to its file;
- `parents[`, `__file__` and absolute paths in scripts under `docs/`.
Then the tier 1 and tier 1+2 move maps were applied to every tracked file to count what changes
(`simulate.py`, `permove.py`).

### 8.2 Python package `physicroll/`

| File:line | Path named | Use | Tier that changes it |
|---|---|---|---|
| `limitations.py:1,3,20` | `docs/limitations.md` | generator target, in docstring and in the generated block marker | none |
| `reject_register.py:151,725` | `docs/limitations.md` | comment | none |
| `band_thermal.py:940-941` | `docs/research/band-screening-2026-11/spray-nozzles.md` | **runtime string** in result JSON | 1 (with 8 artifacts) |
| `asperity_contact.py:9`, `halfspace_bite.py:5`, `benchmarks.py:52` | `.../phase1-equations.md` | docstring / comment | 1 |
| `roll_stack.py:6`, `band_roll_stack.py:9`, `benchmarks.py:1625` | `.../phase3-roll-stack-and-closed-gap.md` | docstring / comment | 1 |
| `benchmarks.py:8` | `docs/research/band-screening-2026-11/` | docstring | 1 |
| `benchmarks.py:7,20` | `docs/simulation-coverage-gaps.md`, `docs/band-diagnosis.md` | docstring | none |
| `band_products.py:4,8348,8351`; `:1607,7208` | `docs/thin-gauge-products.md` (write target); `docs/simulation-coverage-gaps.md` | generator, comments | none |
| `band_products.py:7424` | `battery-foil-grades-by-gauge.md` (name only) | comment | none |
| `band_diagnosis.py:13,34,217,2607`; `band_survey.py:1713,1813`; `band_plain.py:8,4529,7032` | `docs/band-diagnosis.md`, `docs/thin-gauge-products.md`, `docs/limitations.md` | docstrings and **report text** (the thin-gauge path lands in 21 artifacts) | none |
| `band_plain.py:11758` | `docs/dev/gap-implementation/ux-review-2026-11.md` | comment | none (tier 3 only) |
| `band_process.py:3410`; `band_width.py:2917`; `boe20_data.py:6,9` | prototypes `route-friction/`, `grinding-research/`, `transitions-research/boe20/` | comments | none (tier 3 only) |
| `workflows.py:44,53,55`; `_resources/examples/v1_shao_*.runspec.json` (3 each) | `docs/research/data/*.json` | **source identities, hashed** | never move |
| `model.py:3`, `slab.py:3`, `materials.py:118`, `energy_handoff.py:7,182`, `operational_replay.py:4` | top-level model and audit notes | docstrings | 2 |

Packaging: `pyproject.toml` ships `physicroll` only; `package-data` lists `_resources/*` (copies of
the Shao data). Nothing under `docs/` is in the wheel or read at run time (`boe20_data.py` says so
in its docstring; no `open`/`read_text` of a docs path in the package). `scripts/package.py`
(portable ZIP) copies all of `docs/`: added files grow that ZIP.

### 8.3 Tests

| Test:line | Path | Tier that changes it |
|---|---|---|
| `test_reject_limits.py:17` | `docs/research/band-screening-2026-11/` + `product-requirements-{foil,strip}.md` (reads tables) | **1** |
| `test_recipe_rules.py` | report names in comments; reads `docs/thin-gauge-products.md` (`:137`) | none |
| `test_band_grinding.py:166` | `prototypes/grinding-research/detrend_check.py` (comment) | none |
| `test_package_resources.py:14`, `test_conditional_workflows.py:64` | `docs/research/data` | never |
| `test_limitations_register.py:1,11,36` | `docs/limitations.md`, `docs/simulation-coverage-gaps.md` | none |
| `test_benchmarks_boe20.py:31,35,36` | `prototypes/transitions-research/boe20/boe20_tables.json`, `simulation-coverage-gaps.md`, `verify_tests.sh` | 3 |
| `test_setup_check_targets.py:38` | `prototypes/phase4-research/repo/out` | 3 |
| `test_route_friction.py:28` | `prototypes/route-friction/a08_flow_stress_split.json` | 3 |
| `test_speed_law.py:37`, `test_setup_check.py:37`, `test_setup_check_speed.py:49`, `test_setup_check_sensitivity.py:42` | `verify_tests.sh` | 3 |
| `test_band_plain.py:178,1292,1453`, `test_band_app.py:483`, `test_band_app_setup.py:765`, `test_band_diagnosis.py:258`, `test_band_products.py:439` | `band-diagnosis.md`, `ux-review-2026-11.md`, `thin-gauge-products.md` | none / 3 |

### 8.4 Scripts, CI, gate, packaging

- `.github/workflows/source-checks.yml`: runs `scripts/smoke.py`, the unittest discovery,
  two CLI commands and `scripts/check_installed_wheel.py`. No docs path.
- `scripts/`: only `package.py` names `docs` (copies the whole folder into the ZIP).
- `docs/dev/gap-implementation/verify_additive.py`, `verify_tests.sh`: no docs path inside;
  their own paths are named by 5 tests.
- `app-page-sources/build.py`: `Path(__file__).resolve().parents[4] / 'physicroll'`; depth-sensitive.
- `comprehensive-audit-2026-10-02/build_inventory.py`, `validate_audit.py`: `HERE.parents[2]`
  (unchanged by the move to `studies/evidence-audit/`, same depth); the validator hard-codes the
  four report files under `docs/research/` and compares with a historical commit.

### 8.5 Root `README.md`

34 docs paths: 26 Markdown links (band-diagnosis 10, band-app 2, core-demonstrator 2, images 5,
limitations 2, thin-gauge-products 3, simulation-coverage-gaps 1,
`docs/research/band-screening-2026-11/README.md` 1) and 8 code-formatted paths. Tier 1 changes 1
line (`:145`, the link and its text). Tier 2 changes the 2 `core-demonstrator.md` links only if
that file moved (default: it stays).

### 8.6 Markdown links into `docs/research/` today (inbound)

| Target | Linked from |
|---|---|
| `band-screening-2026-11/README.md` | root `README.md`, `research/README.md`, `simulation-coverage-gaps.md` |
| `phase1-equations.md` | dev README, band-screening README x2 |
| `phase3-roll-stack-and-closed-gap.md` | `SPEC23.md`, band-screening README x2 |
| `phase4-literature.md` | dev README, `SPEC24.md`, `SPEC27.md`, band README, `phase4-repo` note |
| `phase4-repo-and-framing.md` | dev README, `SPEC24.md`, `SPEC25.md`, `SPEC27.md`, band README, `phase4-literature` note |
| `product-requirements-foil.md` | dev README, `SPEC24.md`, `SPEC27.md`, band README, strip note |
| `product-requirements-strip.md` | dev README, `SPEC24.md`, band README, foil note |
| `transitions-models-and-open-data.md` | `band-diagnosis.md`, dev README, `SPEC25.md`, `SPEC27.md`, band README |
| `gap-bite-tribology.md`, `gap-shape-stack-winding.md`, `spray-nozzles.md` | band README (x2, x2, x1), `phase3` note |
| the other 12 band-screening reports | band README only |
| `multipass-foundation-2026-10-02.md` | `capabilities.md`, `traceability.md`, `research/README.md`, checked-schedule note |
| `checked-schedule-integration-2026-10-02.md` | `capabilities.md`, `traceability.md`, `research/README.md`, schedule-search note |
| `multipass-theory-2026-10-02.md` | `research/README.md`, checked-schedule note, multipass-foundation note |
| `source-ledger.md` | `passive-contact.md`, `research/README.md`, report-update |
| `contact-sources.json` | `research.md`, `research/README.md`, source-ledger |
| Word / PDF report | `research/README.md`, report-update |
| `report-update-2026-10-02.md` | `research/README.md` |
| `conditional-benchmark-2026-10-02.md`, `schedule-search-foundation-2026-10-02.md` | the Shao sensitivity note; the conditional benchmark |
| `data/*.json` | conditional benchmark (2), Shao sensitivity (1) |
| `comprehensive-audit-2026-10-02/*` | `research/README.md` (README), the Shao sensitivity note (roadmap), and 76 links inside the folder |

Text mentions without a link (counted per moved file in 4.1): `band-diagnosis.md` 5,
`simulation-coverage-gaps.md` 1, `core-demonstrator.md` 1, dev README 2, briefs 18
(`SPEC17` 2, `SPEC18` 3, `SPEC19` 1, `SPEC20` 2, `SPEC22` 2, `SPEC23` 4, `SPEC24` 2, plus
`SPEC18_before_amendment.md` 1), prototype scripts 3, delivered notes 3; the audit's ledgers
918 (frozen).

### 8.7 Committed artifacts that print a docs path

| Artifact | Path |
|---|---|
| 8 `artifacts/band_diagnosis/*.result.json` | `docs/research/band-screening-2026-11/spray-nozzles.md` |
| 11 `*.report.html`, 10 `*.result.json` in `artifacts/band_diagnosis/` | `docs/thin-gauge-products.md` |
| `artifacts/flowing_energy_specialist_review.json:25` | `docs/energy-specialist-audit.md` |

## 9. Tier 2 and tier 3, in brief

**Tier 2 (top level, 47 moves).** Rule: the top of `docs/` keeps only what users read (the five
band documents, `core-demonstrator.md`, `README.md`). Moves: to `model/` `model.md`,
`capabilities.md`, `contact-increment.md`, `energy-handoff.md`, `passive-contact.md`,
`operational-replay.md`, `sensors.md`, `next_modules.md`, `v03-foundations.md`, `traceability.md`,
`research.md` (as `architecture-and-research-path.md`; the name `research.md` beside a `research/`
folder misleads); to `model/v1/` the 24 `v1-*` notes, dropping the `v1-` prefix (they are a
coherent series with 33 links among themselves; renaming them changes those links too, so keep the `v1-` names if the owner prefers fewer edits);
to `studies/` `mechanics-audit.md`, `mechanics-change-log.md`, `energy-specialist-audit.md`,
`aa5052-study.md`, `report-sync-contact-increment.md`, `report-sync-energy-handoff.md`,
`verification.md`, `i01-validation-2026-10-02.md` and `p1-operational-validation-2026-10-05.md`
(as `i01-passive-contact-validation.md`, `p1-operational-validation.md`); `development.md` to
`dev/development-preferences.md`. Cost measured with the move map (`tier12-moves.tsv`): about 121
more relative links (`core-demonstrator.md` 27, `research/README.md` 17, `v1-transient-T2A-benchmark.md`
10, `capabilities.md` 7, `v1-integration-critical-path.md` 7, others 1-6), about 30 more path
strings in living files (root README 4, `traceability.md` 5, `verification.md` 2, 5 code
docstrings); 0 tests; 1 hand-written artifact left as is. The audit's ledgers gain about 200 frozen
mentions (left). Not moved in tier 2: the five band documents, `core-demonstrator.md`,
`images/`.

**Tier 3 (`docs/dev/`).** Default: move only `prototypes/equation-audit/` (26 files; it is a
completed study) to `studies/equation-audit/`; 1 reference changes (dev README); its scripts use
`HERE` or absolute paths, so the move does not change how they run. Not recommended: splitting
`gap-implementation/` into `briefs/`, `prototypes/`, `app-page-sources/`, `tools/`. That would
change 8 path constants in 7 test modules (and 4 test comments), 4 code comments, `build.py`'s `parents[4]`, the gate command,
the instructions of SPEC23-SPEC28, and 68 mentions in 38 files, for little gain to a reader once
`docs/README.md` explains the folder.

## 10. What I could not check

- I did not run the gate or the test suite (planning only; another agent is working). Whether some
  test compares a fresh demo run with a committed artifact as a whole is not settled: a search
  found no such test, but commit E must run the full suite to be sure.
- I did not read any note in full; classification rests on headers, the index descriptions and
  commit dates (7 says which).
- Whether GitHub renders all anchors in the moved notes the same way was not checked (the headings
  do not change, so anchor links should hold).
- The place for the 13.7 MB raw archive (release asset, other storage) is the owner's choice and
  was not checked for size limits.
- `validate_audit.py` was not run; from its code it compares with a historical commit and would
  not pass on today's tree regardless of the move.
- Whether `.docx` / `.pdf` files contain relative links of their own (to `source-ledger.md` and
  similar) was not checked; they are kept byte-identical either way.
