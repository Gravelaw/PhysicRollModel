# PhysicRollModel

**PhysicRoll: screening for aluminium cold and foil rolling.** A tool for thin-gauge aluminium strip
and foil, including battery collector foil, for process and quality engineers on a cold mill or
foil mill. Up to version 0.3.0rc1 the app was called "Band Screening". It has two ways in. **Find causes**:
you describe the fault on the strip or coil, the product and the mill; the tool returns a shortlist of
causes that fit and the measurements that would separate them. **Check a set-up**: you enter the
product, the passes and the mill; the tool shows, pass by pass, how close each published or
entered limit comes, and can follow one coil run "Along the coil". It can also propose the
passes from the stock gauge to the product gauge within the limits it knows of, check them and
set them beside yours: a proposal, not a set-up for a mill.

**Status:** a screening tool on synthetic, uncalibrated models. Its result is a shortlist from a
screening model, not a finding. Nothing in it has been compared with plant data.

Python package `physicroll`, standard library only.

## What it looks like

![Result page of the guided app: the headline "What you entered fits best with: Blocked or weak coolant nozzle", the quick-run line, the links to what you added, the trust level Low with "Why not higher?" in two columns under it, and the shortlist with its closed "Table tools" and its top bars](docs/images/band-app/result-shortlist.png)

Finding causes, the result: the cause that fits best, the trust level and why it is not higher,
and the start of the shortlist.

![Input step "Where across the width are the bands?": the row of coolant nozzles above the work roll and the strip, two numbered bands drawn at 473 mm and 838 mm from the strip edge, the same positions in typed fields, and "Add band"](docs/images/band-app/step-bands-and-nozzles.png)

Placing the bands: drawn on the strip or typed in millimetres; the coolant nozzles above it, the
rolling direction marked.

![Add-on result card "Can the mill do these passes?": for each pass of the route, a bar of the room left to (or past) the force, drive power, roll speed, unwind and rewind reel tension and screw load limits of the mill's data sheet, a dash where a value is not checked; 9 of 41 checked values lie outside; "Table tools" above the grid](docs/images/band-app/card-mill-limits.png)

An add-on card: every pass checked against the limits of the mill's data sheet.

![Set-up check result for Li-ion cathode current-collector foil: the statement that it is a margin from a screening model, not a verdict; the headline "F2 (30 → 18 µm): thickness 3.76 to 6.64 % against at most 3 %: outside"; the closest limit on each checked pass S1 to F2; and the card "How close each limit is" with the choice Pass by pass, The whole route or Both, and the start of the whole-route table with one column per pass](docs/images/band-app/setup-check-result.png)

Checking a set-up: the closest limit on each pass, then every check against every pass of the
route (shown pass by pass, as the whole route, or both).

![Card "Along the coil": six rows (the coil, the roll gap at lower speed, the reels, the main drive, crown and bending, the tail), each with its status, the box on the two friction assumptions, and the exit speed against time for the whole coil with its start and end magnified](docs/images/band-app/along-the-coil.png)

Along the coil: one coil run from thread to tail, row by row, with the speed against time.

The images show the app's worked examples (battery foil, battery foil with a mill data sheet,
the battery-foil route and that route followed along its coil). They are synthetic cases, not a
plant case.

## Start the guided app

```bash
python -m physicroll.band_app --runs-dir band-app-runs
```

Or double-click `start-band-app.bat` (Windows), `start-band-app.command` (macOS) or
`start-band-app.sh` (Linux). The page opens in your browser and runs on this computer only.

On Windows 10 or 11 (64-bit) the app can also be installed as a program, without Python. The
installer `physicroll-setup-<version>.exe` installs for the current user only (no
administrator), starts from the Start menu "PhysicRoll", keeps the runs in
`%LOCALAPPDATA%\PhysicRoll\runs` (an update or an uninstall keeps them) and has "Quit the
app" in its top bar. For a person who used 0.3.0rc1 the runs stay where they are, in
`%LOCALAPPDATA%\Band Screening`, and the app goes on using them there. In the pilot it is not signed, so Windows may warn before it runs; the
[guide](docs/band-app.md#installing-on-windows) says what to do. Once a version is published,
the installer and the Python wheel are on the repository's Releases page (GitHub, "Releases"),
with `SHA256SUMS.txt` to check them. Until then the installer is the artifact
`physicroll-setup-<version>-<commit>` of the job "Windows frozen app, installer and smoke
test" in the workflow "Windows app" (GitHub, Actions; kept for 90 days for a build of `main`,
14 days for a build of a branch or a pull request), when GitHub could keep it: when GitHub
refuses the upload (for example a full artifact store) the run shows a warning and has no
installer to download.

- The first screen asks "What do you want to solve?": find causes of a fault (its eleven kinds stand
  there as buttons: choose one, or start without), or check
  a set-up (the product, the passes and the mill, pass by pass against the product's published
  limits, as margins from a screening model, not a verdict). On that path "Your mill" can also
  say how a coil is run, the reel drives and a law of friction against speed; the result then
  shows "Along the coil" (the coil timeline, the roll gap at lower speed, the reels, crown and
  bending, the tail), a screening of one coil run, not a record of the mill.
- The route takes per pass the roll force your mill logged in place of the friction: the tool
  works the friction out of it and says per pass which friction it used and where it came from.
- Finding causes takes three steps (what you see, what you are rolling, your mill); checking a
  set-up takes the last two.
- Every question starts at "Don't know". An unanswered observation never counts against a cause.
- The result is a shortlist of causes with a trust level. The trust level stays low until your
  own mill values are entered, and it is never higher than "fair".
- "What to check next" lists the checks that would separate the causes. Answering one updates
  the shortlist and shows what changed.
- "Your mill" has optional groups for what else the plant has (a flatness roll, a thickness gauge,
  the mill's data sheet, roll drawings, pass records and others; fourteen groups). Each adds a
  result card.
- A data sheet takes the questions to the shopfloor: download it as an Excel file, a JSON file
  or a page to print, with what each value means, its unit and the value used if it stays empty;
  fill it in at the mill and upload it, and the app shows what it read before it changes anything.
- The results are interactive: tables can be sorted, filtered, copied and saved as CSV; every
  chart gives exact values on pointing or by keyboard, can hide lines and zoom in time, and can
  be saved as a picture or its points.

The [band app guide](docs/band-app.md) covers the steps, each result block, the trust rule and
where runs are kept.

## Run from the command line

```bash
python -m physicroll.band_cli scenarios/band_diagnosis_battery_foil.json --out my_demo
```

This runs the synthetic battery-foil demo (about a minute) and prints the ranked standings. It
writes `battery-foil-demo.result.json` and `battery-foil-demo.report.html` into `my_demo/`. The
committed outputs of all eleven demos (`setup-check-demo` is the set-up check: the product's
reject classes per pass with value, limit, margin and status; `along-coil-demo` adds the coil
timeline: thread, ramps, run, slow-down and tail; `setup-check-forces-demo` takes the
logged roll force of every pass in place of its friction; `recipe-demo` proposes
the passes from stock to product gauge and shows each state of the coil as a table; the newest,
`machine-today-demo`, runs the along-coil demo with the machine as it is: waits between the
passes, the rolls as ground, a stop before the coil, a weighed coil, a deflector roll and a
spray header fed from one end, every added value invented) are in
[`artifacts/band_diagnosis/`](artifacts/band_diagnosis/).

Your own case: copy `scenarios/band_diagnosis_template.json`, enter your observations (leave
`null` what nobody has looked at), the pass and your mill values in SI units, then run
`python -m physicroll.band_cli my_case.json --out my_output` and open the `.report.html`. See
[filling in the template](docs/band-diagnosis.md#5-filling-in-the-template-for-your-mill) and
[how to read the report](docs/band-diagnosis.md#12-the-report).

## What it covers

- **Two families of causes**, twenty candidates in all: lengthwise bands at fixed width
  positions (coolant nozzles, cooling-zone switching, roll surface, coil build-up, tension
  troughs and others) and transverse marks that repeat along the strip (chatter, roll-borne and
  bearing marks and others).
  [Guide, section 1](docs/band-diagnosis.md#1-purpose-scope-and-what-is-established).
- **Battery foil**: what the tool can and cannot assess at foil gauge.
  [Section 3](docs/band-diagnosis.md#3-battery-foil-what-the-tool-can-and-cannot-tell-you).
- **The mill data-sheet check**: every pass against force, power, speed, reel-tension, roll,
  width and coil limits. A rule check, no physics.
  [Section 3.13](docs/band-diagnosis.md#313-mill-limits-and-pass-margins).
- **The roll model across the width**: how the work and backup rolls bend, whether the work
  rolls touch outside the strip, and the gauge across the strip.
  [Section 7.16](docs/band-diagnosis.md#716-roll-stack-and-roll-kiss-roll_stackpy).
- **Coil and product rules**: coil winding, coil temperature against softening onsets, pinhole
  limits by gauge.
  [Section 7.15](docs/band-diagnosis.md#715-winding-model-wound_rollpy) and
  [recipe rules](docs/thin-gauge-products.md#recipe-rules-pinhole-limits-by-gauge-and-softening-onsets).
- **Product catalogue and survey**: 27 thin-gauge products from the literature, alloy and
  temper by gauge, and a survey that screens one pass per product, also on your own mill.
  [Thin-gauge products](docs/thin-gauge-products.md),
  [survey](docs/band-diagnosis.md#310-product-survey),
  [your own mill](docs/band-diagnosis.md#53-using-your-own-mill).

## Status and limits

- Synthetic, uncalibrated models; nothing compared with plant data.
- The score is an ordinal evidence tally, not a probability.
- One stand of a four-high mill. Tandem coupling and six-high layouts are not modelled.
- At foil gauge the roll bite comes from an experimental model (order of magnitude only). Where
  the work rolls touch outside the strip, the roll model reports it beside the result; the
  shortlist does not use it. A doubled pass is not modelled.
- The demo observations were generated from the model itself, so the demos test the screening
  logic, not the physics.

Every limitation, analyst choice and flag is listed in the
[register of limitations](docs/limitations.md).

## Documentation

| Read | For |
|---|---|
| [`docs/band-app.md`](docs/band-app.md) | The guided app |
| [`docs/band-diagnosis.md`](docs/band-diagnosis.md) | The engineering guide: running, the case file, evidence rules, equations with sources, the report |
| [`docs/limitations.md`](docs/limitations.md) | Register of limitations, analyst choices, discrepancies and flags |
| [`docs/thin-gauge-products.md`](docs/thin-gauge-products.md) | Product reference, generated from the catalogue |
| [`docs/simulation-coverage-gaps.md`](docs/simulation-coverage-gaps.md) | What the simulation does not cover yet, from a literature review |
| [`docs/research/band-screening-2026-11/`](docs/research/band-screening-2026-11/README.md) | The research reports behind the tool |
| [`docs/core-demonstrator.md`](docs/core-demonstrator.md) | The core rolling demonstrator (below) |
| [`docs/authorship.md`](docs/authorship.md) | Who wrote this, how to credit it and how to check a release |

## The core rolling demonstrator

The repository also holds an older part: a generic, synthetic four-high aluminium cold rolling
demonstrator. It has a steady roll-bite process model, checked workflows, saved runs with an
HTML report, a guided editor, bounded transient transport and reel mechanics, and a parametric
Blender scene with USD export. It is a prototype, not a plant replica or a validated production
model.

![Generic mill and analytical roll bite](artifacts/preview.png)

Commands, scope and the optional studies are in
[`docs/core-demonstrator.md`](docs/core-demonstrator.md).

## Requirements, tests, licence

- Python 3.10 or newer, standard library only. Run the commands from the repository root.
  Optional extras (Blender preview, USD check) are described in the core demonstrator document.
- Tests:

  ```bash
  python scripts/smoke.py
  python -m unittest discover -s tests -v
  ```

- Licence: Copyright 2026 Akshay Jain / Gravelaw, Apache-2.0, see [`LICENSE`](LICENSE). A copy,
  changed or not, must keep the `LICENSE` and the [`NOTICE`](NOTICE). To cite PhysicRoll, use
  [`CITATION.cff`](CITATION.cff). Who wrote it and how to check a release:
  [`docs/authorship.md`](docs/authorship.md).
