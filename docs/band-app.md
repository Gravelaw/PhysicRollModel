# PhysicRoll: screening for aluminium cold and foil rolling

PhysicRoll is the guided app of this repository. It was called "Band Screening" up to version
0.3.0rc1; this guide, the module names and some file names still say "band app". It is a front door
to the screening engine (`docs/band-diagnosis.md`) for people who
know the mill and the product but not the model: a plant supervisor, a quality engineer, an
operator. It asks three short sets of questions, runs the screening on this computer and shows
the result as pictures: which few causes fit what you saw, what to check next, and how far to
trust it.

**What it is not.** The result is a shortlist from a screening model that has not been compared
with plant data. It never names "the cause". Every screen that shows a ranking says so, and the
trust level is never higher than "fair".

## Contents

1. [Starting it](#1-starting-it)
2. [The three steps](#2-the-three-steps) (2.4: [A data sheet for the shopfloor](#24-a-data-sheet-for-the-shopfloor); 2.5: [Spray headers with blocks, typical headers, the coil stack law](#25-spray-headers-with-blocks-typical-headers-the-coil-stack-law); 2.6: [Two backup rolls, the grinding card and flat rolls](#26-two-backup-rolls-the-grinding-card-and-flat-rolls); 2.7: [Where the spray header is fed, and the one-sided part](#27-where-the-spray-header-is-fed-and-the-one-sided-part))
3. [Running](#3-running)
4. [The result, block by block](#4-the-result-block-by-block) (4.1: [Table tools: sort, filter, copy and CSV](#41-table-tools-sort-filter-copy-and-csv); 4.2: [Reading a chart](#42-reading-a-chart); 4.3: [The 3D view](#43-the-3d-view))
5. [Quick and detailed runs](#5-quick-and-detailed-runs)
6. [The trust level](#6-the-trust-level)
7. [Where runs are kept](#7-where-runs-are-kept)
8. [Safeguards](#8-safeguards)
9. [What it cannot tell you](#9-what-it-cannot-tell-you)
10. [Troubleshooting](#10-troubleshooting)
11. [Checking a set-up](#11-checking-a-set-up) (11.3: [pass by pass, the whole route, or both](#113-how-close-each-limit-is-pass-by-pass-the-whole-route-or-both); 11.6: [Along the coil](#116-along-the-coil); 11.7: [The route with roll forces](#117-the-route-with-roll-forces); 11.8: [Propose passes for me](#118-propose-passes-for-me); 11.9: [Thin gauges and the doubled pass](#119-thin-gauges-and-the-doubled-pass); 11.10: [Between the passes, a stop, the coil weight and the rolls the strip turns](#1110-between-the-passes-a-stop-the-coil-weight-and-the-rolls-the-strip-turns); 11.11: [The worked example of the machine as it is](#1111-the-worked-example-of-the-machine-as-it-is))

## 1. Starting it

On Windows 10 or 11 the app can be installed as a program (below, "Installing on Windows"); then
no Python is needed. Otherwise you need Python 3.10 or newer. Nothing else is installed: the app
uses only the Python standard library and opens in the web browser you already have.

### Installing on Windows

**Where to get the installer.** Once a version is published, download
`physicroll-setup-<version>.exe` from the repository's Releases page (GitHub, "Releases");
`SHA256SUMS.txt` beside it holds its checksum. Until then, and for a build of a change not yet
released, the installer is built on GitHub by the workflow "Windows app" (its job "Windows
frozen app, installer and smoke test") on every change to the app. Open a finished run of that
workflow under "Actions" and download the artifact `physicroll-setup-<version>-<commit>`; it
is kept for 90 days for a build of `main` and 14 days for a build of a branch or a pull request.
The download is a zip file with the installer in it. The artifact is there only when GitHub
could keep it: when GitHub refuses the upload (for example because the artifact storage is
full), the run shows a warning "Not kept as a workflow artifact" and has no installer to
download.

**Install (Windows 10 or 11).** Run `physicroll-setup-<version>.exe`. It installs for you
only and does not ask for an administrator. While the installer is not signed, Windows may show
"Windows protected your PC": choose "More info", then "Run anyway" (or ask your IT department to
allow it). Start the app from the Start menu, "PhysicRoll". It opens in its own window (or
in your browser) and runs on this computer only.

**Your runs** are kept in `%LOCALAPPDATA%\PhysicRoll\runs`, and the app's log in
`…\logs`. "Previous runs" has buttons that open both folders. **If you used the app when it was
called Band Screening** (0.3.0rc1), your runs, log and settings stay in
`%LOCALAPPDATA%\Band Screening` and the app goes on using that folder: nothing is copied, moved or
deleted, and the log says so at the start. Read "Band Screening" for "PhysicRoll" in the folder
names below.

**Update.** Run the newer installer; your runs stay. Quit the app first (the installer asks). An
update of 0.3.0rc1 replaces it: the Start menu and Windows Settings then show "PhysicRoll" only,
and the program stays in the folder it was installed in
(`%LOCALAPPDATA%\Programs\Band Screening`).

**Remove.** Windows Settings, Apps, "PhysicRoll", Uninstall. Your runs, logs and settings
stay in `%LOCALAPPDATA%\PhysicRoll`; delete that folder yourself if you no longer need them.

**Stop the app.** "Quit the app" in the top bar. If you just close the window, the app stops by
itself after 15 minutes without a page and without a run.

More about the installed app:

- **The window.** With Microsoft Edge on the computer (it is on every Windows 10 and 11) the app
  opens in an Edge window of its own, without an address bar; without Edge, in your default
  browser. Closing the Edge window stops the app 10 seconds later, or, if a run is going, once it
  has finished. To use the default browser instead, write `{"window": "browser"}` into
  `%LOCALAPPDATA%\PhysicRoll\settings.json`.
- **Once at a time.** Starting the app while it runs opens a window on the app already running;
  there is never a second one.
- **"Quit the app"** stops it at once. With a run going it asks first ("A run is going.
  Quitting stops it; it will be listed as interrupted."); the page then says "The app has
  stopped. You can close this window." In the Python command (below) there is no such button:
  Ctrl-C stops it, as before.
- **The version** is the small line at the foot of every screen, for example "PhysicRoll
  0.4.0rc1 (build abc1234, 2026-12-20)"; with the Python command it names the package version only.
- **The port.** The installed app uses the port it used last when it is free, so a page left open
  finds it again after a restart.
- It writes nothing outside `%LOCALAPPDATA%\PhysicRoll` (runs, logs, settings) and its
  program folder (`%LOCALAPPDATA%\Programs\PhysicRoll`), and sends nothing anywhere
  (register L-APP-16 to L-APP-18 and L-APP-27).

### The Python command and the launchers

**Double click**, in the repository folder:

| Computer | File | Notes |
|---|---|---|
| Windows | `start-band-app.bat` | tries `py -3`, then `python` |
| macOS | `start-band-app.command` | opens in Terminal; tries `python3`, then `python` |
| Linux | `start-band-app.sh` | run it from a terminal, or with "Run in terminal" in the file manager; tries `python3`, then `python` |

Each launcher checks that the Python it finds is 3.10 or newer, starts the app with the runs kept
in the folder `band-app-runs` next to it, and keeps its window open with a readable message if
something goes wrong. On macOS and Linux the file must be executable (`chmod +x
start-band-app.command`) if your copy lost that mark.

**One command**, from the repository folder:

```
python -m physicroll.band_app --runs-dir my_runs
python -m physicroll.band_app --runs-dir my_runs --no-browser --port 8765
```

- `--runs-dir` (required): the folder where runs are kept; it is created if it does not exist.
- `--port`: the port to use; without it the app picks a free one.
- `--no-browser`: do not open the browser; open the address it prints yourself.

The app prints its address, for example `http://127.0.0.1:52817/`, and opens it. Press Ctrl-C in
the window (or close it) to stop the app. Runs stay on disk.

**Installed from a wheel** (`pip install physicroll-...whl`) the same command works from any folder.
The worked examples (section 2.3) are then not offered: they are read from the `scenarios/`
folder of a source checkout, which a wheel does not contain. Everything else works the same.

## 2. The three steps

With the keyboard, the first Tab on the page reaches a "Skip to the content" link (shown only
while it has the focus): Enter on it moves the focus past the top bar to the page's content. On a
phone or a touch screen every button, link button, chip, tab, fold heading and chart point is at
least 32 by 32 pixels to tap (the main buttons 44 pixels high); a tap close to a chart point
picks the nearest point.

The page is laid out for a laptop. Up to a window 1366 pixels wide it looks as in the pictures of
this guide; on a wider window the page grows with it (up to about 1880 pixels), so tables, charts
and the shortlist use the room while paragraphs keep a readable line length, and the top bar lines
up with the page.

**The header** is the same on every screen: the name PhysicRoll, under it "Screening for aluminium
cold and foil rolling", and beside it one standing line: "Screening from models and published rules,
not compared with plant data: for checking, not a finding". It holds for both ways in; each result
adds its own statement. The browser tab says which way in is open ("Find causes - PhysicRoll",
"Set-up check - PhysicRoll"). On a phone the header shows the name only.

**What do you want to solve?** The first screen opens with one sentence on what the tool does and
does not do, then asks one question, with two cards:

- **Find causes of a fault on the strip or coil.** The eleven kinds of fault stand on the card as
  buttons, in the three groups of the first question of step 1 (on the surface; holes, shape and
  thickness; the coil and after). Choosing one opens step 1 (section 2.1) with that kind chosen and
  its questions shown. "Start" opens step 1 without a choice. The card draws the groups, their
  order and their words from the question itself (`fault_kind`).
- **Check a set-up.** The card lists what a check covers: the limits of the mill and the product
  pass by pass, strip break indicators, output and drive energy, the coil from thread to tail, and a
  recipe from the route or passes proposed for you (`band_plain.SETUP_COVERS`; some parts need
  their own answers, section 11). "Check a set-up" opens the set-up path of section 11.

The cards come from one list in the plain layer (`band_plain.WAYS_IN`). A small "Change what you
want to solve" link above the steps returns to this screen; the answers given so far are kept, and
choosing another kind there changes only that answer. A stored run or a worked example opens on its
own path (a run stored before this screen existed opens on the cause-finding path). This section
and sections 3 to 10 describe the cause-finding path.

Under the two cards one line of links opens a worked example on its own path, ready to run: "or
look at a worked example: bands on battery foil · checking the battery-foil route · following
the battery-foil pass along its coil" (the same names as under "Start from" and in "Previous
runs"; on a phone the three links stand one under the other, without the dots).
The example opens at its first step with the notice "Loaded ..." at the
top. If you have given answers that it would replace, the page asks first ("This replaces 3
answers you gave", with the true count, a value only marked "measured" included; "Keep my answers" is the default and Escape keeps them);
with nothing to lose there is no question. In a wheel install, where the examples are not
available, the line is not shown.

**Back, Forward and reloading.** The front screen, each step and each result (by its run) are
one entry each in the browser's history: Back and Forward move one screen and do not leave the
app from inside it. The address names the screen (`?way=causes&step=rolling`, `?run=<id>`), so
reloading reopens that step, or that result. Answers you have not run yet are kept in the
browser's session storage (this tab only, cleared when the tab closes; nothing else is kept in
it, and nothing is sent anywhere) and are given back after a reload, with the line "Restored 2
answers you had not run yet." They go through the same check as typing: an answer this version
of the app no longer accepts is left out and named, not applied. A case file you had opened is
not kept over a reload (the page says so; open it again). With session storage switched off the
app works the same, without this. Once a run is started from them they are the run's answers: the
app's own address, opened again in the same tab, is then a fresh start, and "Change the answers"
on the result brings them back (issue 100). **New screening** (top right) asks before it clears answers
you gave ("Start a new screening? This clears 2 answers you gave.").

**A value in the wrong unit (issue 100).** A thickness, width, roll or coil size, speed, tension,
force or temperature far outside anything rolled is refused beside its field, with the likely
unit: "0.018 µm is thinner than any foil. Did you mean 0.018 mm (18 µm)?" The data sheet's review
and an opened case file meet the same rule. The bounds are wide and are this tool's own choice
(`physicroll/plausible.py`, register L-APP-48). The same holds for friction, the mill modulus, the
reel tensions, the roll bending, the flow stress and the three shares in per cent (drive efficiency
and the two of the roll-gap heat): "0.9 % is less than any drive passes on. Did you mean 0.9 as a
fraction (90 %)?" It also holds for the free strip lengths, the roll masses, the stiffness of
the roll contact, the damping of the stand, the moduli, Poisson's ratio and the deflector diameters.

A progress line at the top shows the three steps; you can move between them freely. A panel at
the side says in plain words what the tool has so far ("Lengthwise bands at 3 positions, come and
go; 18 µm battery foil at 600 m/min; typical foil mill, 2 values measured") and how many of the
"ask first" questions are still unknown. The **Run the screening** button at the bottom is always
there; you can run at any time and add answers later. Until the last step the main button of that
bar is **Next: <the next step>** and running is the second button ("Run" on a phone); on the last
step running is the main button. If an answer is marked in red on another step, that step's
button in the progress line carries a red mark, and the bar's message "Fix the answer marked in
red before running." is a link that opens the step at that answer. The side panel says "No
problems found." when the inputs are accepted, and "Before the answer marked in red:" above a
summary that is from before an answer that is not accepted.

Every question has a "Don't know / not checked" answer, and that is where every question starts.

- For an **observation** (what you saw), "Don't know" means nobody has looked. The tool then
  scores it as "not looked at" and it never counts against a cause.
- For a **mill, pass or material value**, "Don't know" keeps the starting point's typical value.

**Where a value comes from.** A mill, pass or material value carries one small mark at the right
of its unit: **typical** while it is the starting point's value, **estimated** as soon as you
change it. Press the mark to make it **measured**; press it again to take that back. When a value
differs from the typical one, the line under the field says "Typical value: 30 µm." with **Use
the typical value**, which sets the value (and its mark) back; the line appears while you type,
as soon as the value differs, and goes when it is the typical one again. The mark is a button: Tab reaches
it, Enter or Space presses it, and a screen reader hears "Where this value comes from:
estimated". One line before the first mark of a step says this; the side panel counts the values
measured and estimated as before, and the trust level reads the same three states as before.

On a wide screen, values that pair naturally sit two across: entry beside exit gauge, entry beside
exit tension, the unwind reel beside the rewind reel, the largest entry gauge beside the smallest
exit gauge of the mill limits. The two fields of a pair stand on one line with one rule above
them. Under column heads ("Unwind reel (entry strip)", "Rewind reel (exit strip)") a label does not
repeat its head ("Gear ratio (motor over reel speed)"); its full name ("Unwind reel: gear ratio
...") stays what a screen reader hears, and on a phone, where the heads are not shown, it is the
label. On a phone they stack.

**Folds.** Every fold opens with a triangle in front of its words (▸ closed, ▾ open), in one of
two looks: a group of questions or of details is a bordered box with its title in bold ("More
details" parts, "How a coil is run", "Details, and the chart as a list"); the details of one row
or line are a blue line ("details" under a table row, "Which ones", "What the quick run left
out", the closed lines of the checks the tool cannot assess, the rows of "Along the coil"). On a
phone the "details" line of a table row is a 44 px tall target across the row.

**Drawings and charts** are drawn at the width they are shown at (in the column beside the side
panel, in a fold, in a card inside a card), so their text is 12 px or more on the screen on a
phone and on a desktop; where a chart's words would not fit a phone, it has its own phone layout
(fewer ticks, a key under it).

Each step shows a short "ask first" set: the questions that separate the causes best (the
engineering guide `docs/band-diagnosis.md` explains how they were chosen, in its sections on what
each observation separates and on the inputs). On steps 2 and 3 **More details** is a heading
over one closed fold per part ("Rolls and stand", "Rolling oil", ...); each fold's line says its
state ("7 values, all typical", "2 of 12 changed", "10 values, none given"). The yes/no questions
no longer repeat "Answer yes, no, or leave it at ..." in their help (the three chips say it).
The help under a question has at most 20 words (issue 88): what to enter and where to find it, in
the order of the fields. What else there is to say (why it matters, published values, what "Don't
know" does) opens with **More about this question** beside it. A data sheet has no folds: it
prints both, the short help first.

### 2.1 What do you see?

**What kind of fault is it?** (issue 95, ranks 2, 6 and 8, and issue 101; register L-APP-36 to L-APP-46 and
L-APP-49 to L-APP-52). The step starts with one question, its eleven choices under three small headings. On the surface: **Bands,
stripes or repeating marks** (the questions below, as before; nothing chosen counts as this),
**Scratches or rub marks**, **Spots, dirt or stains**, **Matt side of doubled foil**. Holes, shape
and thickness: **Holes (light shows through)**, **Edge faults (cracks, burr, raised edge)**,
**Thickness that varies**, **Wrinkles or creases**. The coil and after: **A badly wound coil
(loose, stepped, towered, collapsed)**, **Laps that stick before annealing**, **After annealing
(stain, sticking, poor wetting)**. Beside a kind stand words a plant may use for it: line mark,
bright line and mill line beside the bands, off-gauge beside the thickness, sticky coil and
blocking beside the laps that stick. For any kind but
bands the band questions of the step (the
pictures, the strip drawing, the band questions) are not shown; the kind asks its own few
questions, all yes / no / don't know or a short choice, and "Before it started" stays below them:

- **Holes**: if the holes repeat, at what speed the strip was rolled and how far apart they are
  (the mark spacing of the band questions, in the words of holes); did they disappear after a
  work-roll change; are there more at thinner exit gauge; under a magnifier, is there a particle
  or a dark rim at the hole; are they larger than 0.2 mm; is the thinnest pass rolled doubled (the
  question of step 2, asked here too since issue 100: one answer); and, when it is, are they at
  the same place on both sheets. "Matt-side valley meeting an oil pit" does not fit foil rolled
  single: only doubled foil has a matt side.
- **Edge faults**: which is it (cracks, burr, a raised edge on the coil, a pattern on the coil end,
  or a strip that bows to one side); on one edge or
  both; was the edge trimmed since the last anneal; is the burr on the same face along the whole
  coil (asked for burr); is it seen only on the coil, at the slitter or on the table, not in the
  mill.
- **A badly wound coil**: what does the coil look like (steps both ways, a tower one way, even
  but soft or loose, a V or a bulge over some laps, out of round or collapsed); did it happen
  while winding or later; does it change with the ironing-roll pressure; does it get worse as the
  mill speeds up; did it follow a stop or a strip break; is the damage near the core.
- **Thickness that varies** (along the coil, not across the width): how does it vary (regular,
  only at the head and the tail, a slow drift, irregular); does the repeat length change through the coil at
  steady speed (asked for regular); at what speed and how long is one repeat; is it already in
  the entry gauge trace; is the thinnest pass rolled doubled (the question of step 2); did it start
  at a stop.
- **Scratches or rub marks**: can you feel it with a fingernail (after "no", one sentence and a
  button lead to the band questions, which look closer at a line that repeats or stays at one
  place); what does it look like (one continuous line, short dashes, a patch of fine lines, lines at
  an angle, short dull scratches, dark patches, fine lines across the strip); for a continuous line,
  is it at the same distance from the edge on every coil; did it go away after a work-roll change; where do they first appear; is there a mirror image on the
  facing lap; a ladder pattern inside the scratch; are they mostly near the core; how far apart
  are they if they repeat.
- **Spots, dirt or stains**: what does it look like (a dark film, scattered black spots, drops or
  comets, yellow-black points that leave a pit when scraped, a white, grey or iridescent stain,
  stripes along the strip, an oily film or poor wetting, bright spots, a dark line); does it wipe off; is it at one place
  across the width under something above the strip; did it change after the roll wipers were
  cleaned; on both faces or one; does it follow the mother coil. **Bright spots** have questions of
  their own instead of the drip, the wipers and the faces: a smooth dent under a magnifier; how far
  apart; gone after a work-roll change; a mirror image on the facing lap; more at another speed;
  more with warmer oil.
- **Wrinkles or creases**: does the fold run along, across or at an angle, or does the foil split along it; is it ironed bright;
  does the strip tension or the ironing-roll pressure change the wrinkles; are they stronger
  toward the outside of the coil; are they there only after annealing.
- **Matt side of doubled foil**: bright spots, two kinds of gloss or light and dark stripes; at the
  same place on both sheets; does it follow the doubling-oil applicator, the mill speed or the
  mother coil.
- **After annealing**: a stain, poor wetting, laps that stick, bumps or a raised band, wrinkles
  around the outside, or bubbles and burst places; at the edges, in the middle or in one lane; was the coil wound hard or
  loosely; is it under a known drip; does the ironing-roll pressure change it.
- **Laps that stick before annealing** (also for hard foil that is never annealed): is the thinnest
  pass rolled doubled, and if so, do the laps of the coil stick or the two sheets of the pack; where
  across the width; do they part cleanly when pulled slowly; under a known drip; matching marks on
  the two faces; wound hard or loosely; does the ironing-roll pressure change it; worse near the
  core; for a pack, does it follow the doubling-oil applicator.

A reused question keeps one answer: changing the kind back to bands shows it in its band words.
Four of the new questions serve two kinds in the same way (the stop, the core, the drip, the
mother coil). For thickness the spacing column is called "Repeat length". The data sheet
lists "What kind of fault is it?" first; on a sheet for bands the questions of the other kinds
come last, each marked "only if" its kind; a sheet made with a kind
chosen lists that kind's questions in its words. With these, step 1 asks 73 questions
(66 before issue 101, 53 before rank 8, 43 before rank 6, 35 before rank 2). Only the answers to questions the form
shows for the way in and the kind chosen enter the case and are stored with the run (issue 100):
answers given for another kind stay on the page, and come back with that kind. A "Computed" line
that rests on the typical mill's values says so.

Pick the picture that matches: **stripes along the strip** (lengthwise bands at fixed places
across the width), **marks across the strip** (lines repeating along the length), or **not
sure**. In the pictures, as in the strip drawing below them, the strip runs up the page (the
"rolling direction" arrow points up): stripes along the strip are bars parallel to the arrow,
marks across the strip are lines across it. Diagonal, V-shaped and irregular marks are below the
pictures.

For stripes along the strip the step asks, first:

- **where across the width the bands are**: placed on a drawing of the strip. The drawing is a
  top view of the strip at its width, with a ruler in millimetres and the coolant nozzles above
  it. Click or tap on the strip to add a band, drag a band to move it, or use the list beside the
  drawing (type a position, delete a band). With the keyboard the drawing is one Tab stop: the
  arrow keys go from mark to mark across the strip (Home and End to the first and last), Enter on
  a band starts moving it (the arrow keys then move it by 1 mm, with Shift by 10 mm; Enter or
  Escape places it), Delete removes it, and Escape leaves the drawing for the band list. Measure from the strip edge nearest
  the first coolant nozzle (nozzle 1); if the strip does not run in the middle of the roll, set
  "Strip centre on the barrel" under "Your mill";
- whether the bands sit at the same places on the next coils;
- whether they moved or went away after a work-roll change;
- whether they come and go when cooling zones switch;
- whether they are invisible in the mill and only seen on the coil, at the slitter or on the
  table;
- whether they are always there or come and go;
- what a band looks like (bright or dull stripe, loose wavy band, tight stripe, stain, crease);
- for foil below 100 µm: whether they fade at higher exit tension, what cleaning the roll wipers
  did, and whether they follow speed changes.

For marks across the strip it asks, first: the mark spacing along the strip at two speeds at least
20 % apart; whether the exit thickness gauge shows a repeating thickness change; what a work-roll
and a backup-roll change did; and whether the marks are on one face or both.

**Before it started** (issue 95; register L-APP-35). At the end of "More details", for both kinds
of mark: "What changed before it started?", a list where you tick every change you know of (work
rolls changed or reground; backup rolls changed; rolling oil changed, topped up or additive
added; oil filter changed; stock from another supplier, cast or route; work on sprays or nozzles;
work on bearings, chocks, drives, hydraulics or reels; speed, reduction or tension changed; wider
strip after narrower; cold or damp weather, or a coil stored or shipped cold; nothing I know of),
and three yes / no / don't know questions: did it start after a strip break, a wrap on the roll
or a pick-up; does it get worse the longer the rolls are in; did a thickness swing appear after a
roll change or a stop and fade over a few coils. Nothing ticked is "Don't know". These answers
never move the shortlist, its order or the trust level. When something is ticked or answered
yes, the result shows a block "What changed before it started" before "What to check next": one
short row each with the defects published for it, the one check that separates it, and its
sources with how each was read. They are published cases from other plants, often one plant or a
steel mill, not a model, and a change that came first is not proof. Each row's check is added to
"What to check next" (after the checks still open, before the answered ones), once. The data sheet lists the four questions under
"Before it started" (several ticks in one cell, separated by ";"). With these, step 1 asks 35
questions (31 before).

### 2.2 What are you rolling?

- **Product**: the thin-gauge catalogue, grouped by family and searchable by typing. "Fill in
  typical values for this product" fills the pass and the material from the literature (the
  product survey's starter values on the default mill of the product's gauge class). They are
  marked "suggested — confirm" until you change or confirm them, and the alloy and temper count as
  a literature suggestion until you say they are the plant's own statement.
- **The pass where the bands show**: entry and exit gauge (µm), strip width (mm), exit speed
  (m/min); under "More details" flow stress and tensions (MPa).
- **The route**: the other passes, as a list you can add to and remove from (each pass's name on
  a line of its own above its numbers; on a phone one block per pass); with no pass entered it is
  only **Add a pass** and the line "Nothing entered: counts as "Don't know""; the route pass the engine takes as the pass is marked "the pass"; "Use as the pass"
  copies a route pass into the pass where the bands show. The route feeds the "thinner or
  thicker" pictures. A line under the route says which route pass is the pass where the bands
  show, by the engine's own test (same gauges, flow stress, friction and tensions), or that none
  is; when the run computes flow stress or friction itself it says that the run compares them
  again with the computed values.
- Under "More details": the rest of the material (yield stress, modulus, yield-point strain,
  magnesium, grain size, doubled final pass), a hardening law, incoming-coil hardness variation,
  case-specific width inputs (crowns, incoming ridges, earlier narrower widths) and inputs from a
  plant foil model.

### 2.3 Your mill

- **Start from**: one line with a list: the typical foil mill or the typical sheet mill (the two
  synthetic mills of the product survey), a worked example (the six demos, with their
  observations; these were generated by the model, not seen on a plant, and the page says so),
  an earlier run when you came from "Change the answers", or **Open a case file…** (a band case
  JSON from this tool or the template; it is checked by the engine and not stored). Choosing
  another one asks first when it would replace answers you gave ("This replaces 3 answers you
  gave"; a typical mill keeps your answers of steps 1 and 2 and counts only those of step 3); the
  notice "Loaded ..." appears right under the list.
- **"These are my mill's real values"**: tick it only when the mill values are your mill's.
  Without it the trust level stays low.
- **The key mill values**, each with its mark (typical, estimated or measured):
  work-roll diameter, friction in the roll gap, mill modulus of the whole stand, free strip length after the roll
  gap, barrel length, distance between nozzles, spray cooling strength and the share of the
  roll-gap heat that stays in the strip.
- **The two stiffnesses of the stand.** "Mill modulus of the whole stand" is what a stretch test
  gives, at the load and strip width of the test (take the slope near your rolling force; a value
  in t/mm times 9.81 is kN/mm). The tool works out the housing stiffness of one half stack from it and from the contact
  stiffness between work roll and backup roll: 1 / (1 / (2 x modulus) - 1 / contact stiffness).
  A modulus of half the contact stiffness or more leaves no housing stiffness and is refused, with
  both values named. The contact stiffness is typical unless you enter yours, and an error in it goes
  into the housing stiffness (register L-APP-55). If you have the housing stiffness itself, enter only
  that, under More details (the tool's stand has two equal halves: a value for the whole housing
  is entered twice as large); giving one sets the other back to its typical value, and a line under
  it says what follows, and says so when the housing comes out stiffer than the roll contact. "Mill stiffness for the gauge control" is a third value, used only for the gauge
  control.
- **The spray header**: the same strip drawing with the row of nozzles above it. Click a nozzle
  (or press Enter or Space on it) to cycle healthy, weak (flow level 0.5) and blocked; as on step
  1 the drawing is one Tab stop, the arrow keys go from nozzle to nozzle and Escape leaves it. The nozzle
  list under the drawing takes any flow level from 0 to 1. Until you mark a nozzle the state is
  "Don't know" (the model then uses full flow for every nozzle). Nozzles of a known valve event
  have a dotted ring.
- **Add what else you have (optional)**: one folded entry point under the spray header. Inside
  it the add-on inputs are grouped by what you have; each group is one line when closed, with a
  filled mark (● or ○, never colour alone) and a short summary ("24 zones of 52 mm", "2 records",
  "not filled in"), and a **Clear** button when filled that sets every answer of the group back to
  "Don't know" in one action. None of these answers is "ask first", none changes the shortlist or
  the trust level unless a model choice says so, and each stays "Don't know" until you answer it.
  The fourteen groups (147 questions; 140 before SPEC30 package 12 added the header's feed, 142
  before issue 95 added the ironing roll's diameter, surface and cover stiffness to "The coil",
  145 before it added the flatness target and how loose its edges are):
  - **A flatness roll (shapemeter)** (7): the width of one measuring zone and the number of zones
    (both needed), narrower edge zones if any, the share of a zone's signal that spreads to each
    neighbour (only if your vendor states it; otherwise none), the smallest flatness difference
    your system shows (otherwise the tool's own 2 I-unit band level), and whether it corrects for
    strip temperature. From the shapemeter data sheet or its configuration. Once width and count
    are answered, the strip drawing shows the zone boundaries as dashed lines just above the strip,
    placed by the same engine code the run uses (centred where the tool puts the strip centre),
    with the zones and the nozzles under each one in words and as a list beside the drawing;
  - **A thickness gauge** (5): spot length along the strip and response time (both needed), time
    between readings, where it sits across the strip and its spot width;
  - **A strip temperature scan** (1) across the width after the roll gap (a pyrometer or probe
    reading; at least three points, positions from the strip edge, °C). The tool uses the scan as
    given and never works out a strip temperature itself;
  - **A roll grinder report** (2): the deviation of the radius (half of a diameter deviation), in
    µm, at positions from the barrel end where nozzle 1 is (at least five points; the tool removes
    the smooth crown and keeps the local marks), and grinder or chatter marks on a roll (the
    number of marks counted around the roll, or the wheel and roll speeds of the last grinding
    pass from the grinder's program sheet);
  - **The mill's data sheet** (18): the limits the mill maker's data sheet gives: the largest
    rolling force, the largest torque per work roll, the main-drive power (one value, or a short
    table of roll speed and power), the drive efficiency, the highest roll speed and the highest
    strip speed (a data sheet's "rolling speed" may mean either), the unwind and rewind reel
    tensions as a lowest and a highest steady value (in N; many listings give kgf: multiply by
    9.81), the bending range per chock (positive opens the gap at the barrel ends), the tilt range,
    the work and backup roll diameter ranges, the strip width range, the thickest entry and
    thinnest exit gauge, the heaviest and largest coil, and the spool diameters. Every limit is
    "Don't know" until you enter it, and an unknown limit is not checked (never taken as
    unlimited). A range is two numbers separated by a comma. The questions sit under the plain
    sub-headings "Force and drive", "Speeds", "Reels and coil", "Bending and tilt" and "Sizes";
  - **Roll drawings and grinding** (18): the distance between the backup-roll bearing centres and
    between the work-roll bending cylinders (both needed for the roll model; no typical value is
    filled in: the question says which drawing to look them up on), the backup barrel length and
    diameter when they differ, how the work rolls are ground (a crown on the radius, or the
    measured profile of the grinder report) and the backup crown, where the benders push back,
    the bending and tilt in use, what stays the same when the bender moves (the load, the gap position
    position or the gauge), the profile, flatness and wedge of the incoming strip, and the roll
    ends (heat loss of the end faces, edge heaters, the largest edge tension you accept), under
    the plain sub-headings "The stand", "The grinding card: how the rolls in the mill today are
    ground", "In use on this pass", "The incoming strip" and "Roll ends and edges". Once
    the two centres are entered, the group shows the roll outline as the run reads it: the
    barrels, the bearing centres (triangles) and the bending cylinders (crosses);
  - **Pass records (force, torque, slip)** (1): up to 8 logged coils of this pass, each with the
    rolling force (needed) and, if you have them, the forward slip, the torque of one work roll and
    the exit speed. The tool works out which friction each one corresponds to; it changes nothing
    in the case;
  - **Oil data and the oil film across the width** (15): viscosity at several temperatures, the
    pressure law and its Roelands index, the Eyring stress and limiting shear (with their
    temperature coefficients), the flash point and the site's supply-temperature cap; how the oil
    and the metal answer a hot roll stripe (how much the roll warms the oil entering the roll gap,
    0 to 1, which nobody has measured; how much softer the foil gets per degree; the oil flow of
    one nozzle); and places where the oil film or roll surface is known to differ (position,
    half-peak width and how much higher or lower the friction is there); and the sideways metal
    flow in the roll gap (the one published value is 0.05, for steel; leave it empty unless you
    want to compare);
  - **The spray nozzles: data sheet and where they hit the roll** (8): the fan pattern, the
    pattern width along the roll and how cooling follows flow, from the nozzle maker's data sheet;
    where the header is fed and how much lower the pressure is at the far end (section 2.7); how
    much of the circumference the sprays wet and where each spray band starts and how long it
    is; and the rows of the spray bar (from its drawing: the kind of each row, its share of the
    flow, whether it stays on when a flatness zone closes, its own coolant temperature), drawn
    under the list as the run lays them out. With more than one row, nozzle marks, valve events,
    a step test and valve groups would have to be given row by row, which the app does not ask:
    the page then asks you to set them back to "Don't know" or to give the rows in a case file;
  - **A flatness control on the sprays, or a zone step test** (14; the line says "needs: a
    flatness roll" until the flatness roll is described, because the loop reads its zones): how the
    valves are switched (on or off, three steps, 5 % steps), the shortest on and off times, the dead
    band, whether the flatness target is flat or set for loose edges and, for loose edges, how
    loose (the edge against the middle, in I-units; foil is often rolled so on purpose, against
    edge cracks and strip breaks: one mill used 30 I-units on two layers of 6.5 µm foil), the
    nozzles one valve switches (drawn as brackets over the nozzle row, from the engine's
    own grouping), the control cycle, the distance to the flatness roll and its filter; a test you
    ran with one zone closed (its nozzles, how long, the filter); and whether the loop also moves
    the bender (this needs the bending range of "The mill's data sheet" and "Roll drawings and
    grinding", and the question says so when they are missing). A loose-edge target is one number;
    the tool draws a parabola from the middle of the strip to its edges (an analyst choice,
    `docs/limitations.md` part 4). "Flat" and "Don't know" leave the case without a target, so
    after a run is reopened "Flat" reads "Don't know". The plant's own target for every zone can
    be given in a case file only (`width_model.flatness_control.target_i_units`), and the app
    keeps it unless you answer the target question;
  - **The coil: build-up, stack press test, ironing roll, cooling, product rules** (18): how stiff a stack of
    your foil is (a press test: one stiffness, a fraction of the foil's own stiffness, or two
    numbers of a stiffening law). This has **no preset value**: the question says what to measure,
    and it offers the one published law for 13 µm foil by name (section 2.5); the coil is not
    computed lane by lane without an answer; the core stiffness, the winding taper, the ironing roll's load and friction,
    and how the coil cools (surface heat transfer, hall temperature, conductivity, what fills the
    gap between laps and how wide it is); and the product rules: the coil temperature after
    rolling and how long it stays there, the pinhole standard and grade on the order (without
    them the tool lists every standard and grade that applies to the product);
  - **A roller alignment survey** (6): misalignment (mm per metre), taper and diameter of the
    rollers before and after the mill;
  - **Gauge control and coil run-out** (15): how the gap is held (with "With a mill stiffness I
    enter" the mill stiffness in kN/mm is asked as well, the force that opens the loaded roll gap
    by 1 mm, from the mill builder's data or a stiffness test; it has no default and the check
    names it when it is empty), the gauge distance and response,
    the tension loop, the largest tension trim, a Smith predictor, the speed ramp limit, the entry
    coil (diameters, motor inertia, run-out, a tension regulator) and gauge ripple pitches you
    measured;
  - **Model choices** (16): the wavelength search for waves (a detailed-run feature); the roll-gap model (the foil starting points
    use the reduced half-space model where the sheet model stops; the page names its benchmark standing: on the one published foil case it gives a load of 89 and the
    mattress foil model 50, while the published 118 depends on a numerical detail the paper does
    not state) and its friction cap; the friction law with the oil film (the placeholder law, or
    the share of touching surface from a published foil pass, which needs only **your contact
    friction**, asked for with what to measure: the roll force or forward slip, or a strip-drawing
    test with your oil and roll finish; the placeholder law's own three numbers are not asked
    for); the interface conductance and whether to use the computed heat share; and a speed and
    temperature factor on the metal's strength (rate exponent, its reference rate, the temperature
    softening in % per K, its reference temperature, and whether the roll forces use it); and the
    roll model with the entry-tension term as a third estimate (it needs the roll drawings).
  Questions show only when they apply (the extra numbers of the Tome-Voce hardening law, the
  number of the stack law you chose, the regulator speed when a regulator acts).
  Not asked in the app (enter them in a case file if you have them): the roller tube of each
  alignment span (outer diameter, wall, face length, modulus, wrap angle), the rewind reel of the
  gauge control (only the entry coil is asked), and the air mode of the coil winding (the
  winding runs without air unless the case file says otherwise). Also not asked: a thickness scan
  of the incoming strip as its profile for the roll model (only a crown, or the entry strip crown
  of step 2). More than one row of the spray bar together with nozzle marks, valve events, a zone
  step test or valve groups is refused (the engine wants those row by row, and the app does not
  ask for them). The width chart of the roll-model card is drawn for the half model only: with a
  tilt, an entry wedge or an off-centre strip the card gives the crown at the two strip edges,
  the kiss force and the tilt for a level strip in words and draws no chart.
  A spray calibration from a measured roll temperature or camber scan is not in the app: the
  engine runs it from the command line only (`python -m physicroll.band_cli CASE.json
  --calibrate-spray FILE.json`, with a case file downloaded from a run and the scan in its own
  file).
- Under "More details": every other mill input the engine takes (stand masses and stiffnesses,
  spans, bearings and gears, rolling oil, gauge control, drive, coil, grinder, model settings).

If an answer is not accepted, the question is marked in red with at most
two short sentences: what is wrong, then what to do. For example "Exit gauge of the pass where the
bands show: 80 µm is not below the entry gauge (50 µm). Check both." or "Oil flow of one spray
nozzle: -1 l/min is too low. Enter more than 0 and at most 6000 l/min." The value and the limit
are in the field's own unit, and pressing Run takes you there. When the app has no words of its
own for a reason, it says "the tool cannot use this answer" and writes the engine's own words to
its log (the installed app) or to the window it was started from. A case file that cannot be used
is refused after the words "Not opened:". A case file holds SI values, so the refusal gives the
file's own number and unit and says what the file must hold: "Highest roll surface speed: the
file holds -1 m/s, which is too low. The file must hold more than 0 m/s, or leave the value
out." Where the form asks a
diameter and the file holds the radius, the refusal says so. A value that another answer makes necessary is named by its question: with the gauge control described and no thickness
gauge, an empty response time gives "To use the gauge control, also answer: Response time of the
gauge signal used by the control. Or describe the thickness gauge under "A thickness gauge"."

**What the drawings show.** Every drawing and every statement about the case on the input pages
(the strip and band drawing with its ruler, the band list, the spray header with its nozzle
states, the nozzle counts and list, the blocked-nozzle numbers, the coverage line, the route line
and the side panel "What the tool has so far") is drawn from the case the engine will be given:
after each change the app builds that case and sends back what to draw, computed from it the way
the engine reads it (for example the flow level of each nozzle after the blocked nozzles are
applied). The page redraws whenever that differs from what is on the screen. While an answer is
not accepted, the drawings stay at the last accepted inputs, greyed, with the note "Not updated".
Pressing Run first waits for the last change to be checked.

**One set of nozzle marks.** The nozzle state is kept in one place: the flow level of each nozzle
(the drawing and its nozzle list). "Blocked nozzles (by number)" shows the nozzles at level 0 and
edits them: a number typed there is marked blocked on the drawing, a number removed there is
marked healthy again. An opened case file or an earlier answer set with blocked numbers gets
them as blocked nozzles on the drawing (the engine simulates the same thing), with a notice.
"Don't know" stays "Don't know" until you mark a nozzle (an empty blocked-number list leaves it).
The simple spray coverage check uses the same physical header whenever its barrel length and
nozzle distance give the same nozzles (always so when you change them here): it then uses the
drawing, counting every nozzle marked weak or blocked as not spraying, because it only knows on
and off (the worked examples are built that way), and the page shows its nozzles as a line, not as
a second field. If an opened case marks nozzles blocked only for the coverage check, they are
marked blocked on the drawing with a notice, and the run waits until that notice has been shown.
Only a case whose coverage header is different (or which has no spray header model) has its own
coverage numbers, and the page says why.

**Answers that depend on other answers.** The nozzle marks (the drawing, the blocked-nozzle
numbers and the valve events) belong to one spray header. When the distance between nozzles
changes and the number of nozzles stays the same, the marks stay on their nozzles and the header
is redrawn at the new positions; when you change the barrel length or the distance between
nozzles and the number of nozzles changes, the marks are reset to "Don't know"
(never moved to other nozzles), the header is redrawn and a notice says so ("The spray header now
has 25 nozzles instead of 28, so the nozzle marks were reset. Mark them again if you know them.").
A run is not started until the page has shown that notice: pressing Run with stale marks shows the
redrawn header instead, and the next press runs. Band positions, the band width and incoming ridges
that lie outside the strip, or a strip that does not fit on the roll where it is placed, get a
notice on the question without being changed. Choosing another product after filling in its
typical values says that those values were for the previous product.

**Changing the answers of an earlier run.** "Change the answers" (on a result, or on a run opened
from "Previous runs") brings back that run's answers on that run's own starting point. A run
started from a typical mill or a worked example reopens on that starting point. A what-if, an
updated result, a run in detail of one of those, and a run from an opened case file reopen on the
case of that run as it was run: step 3 then shows "Starting point: the earlier run '<name>'" (or
"the case file you opened"), and every value you do not change stays as it was in that run. This
also works after the app was restarted or the page reloaded, because the app reads the run's
stored case from the runs folder. The notice "These are the answers of the run ..." carries
**Back to the result** (**Back to the run** while that run is still going, which returns to its
waiting view): it opens that run's result again without running anything (the same
after "Go to this question" in an "Along the coil" row). If that folder can no longer be read, the page says so ("the
earlier run this one was built on can no longer be read") instead of using another mill.

### 2.4 A data sheet for the shopfloor

**A data sheet for the shopfloor.** If you collect the values away from the computer, choose
"Get a data sheet" on the first step. It lists every value the app will ask for your choice of
way in, starting point and product: what it means, its unit, the values it may take, and what
the tool uses if you leave it empty. Take it as an Excel file, a JSON file, or a page to print.
Fill in only what you know and mark what you measured. Back at the computer, choose "Fill in from
a data sheet": the app shows what it read and what needs a look before it changes any answer.
Write numbers in the unit shown; the app does not convert units or read handwriting.

The sheet asks for "Mill modulus of the whole stand" (row `stretch_modulus`, the stretch test) and
"Housing stiffness of one half stack" (row `mill_modulus`). Fill in one of them; if both are filled in
they must agree. Sheets made before the first of these rows existed called the row `mill_modulus`
"Mill modulus (housing stiffness)": a value there is still read as the housing stiffness.

The two links sit on the first step of each way in ("What do you see?" when you look for causes,
"What are you rolling?" when you check a set-up), on one line under the step's first sentence.

- **Get a data sheet** opens a small window. It names the way in, the starting point and the
  product the sheet is made for (change them in the form first if they are not the ones you will
  collect for), lets you choose the form (an Excel workbook, a JSON file, a page to print) and
  the add-on groups to include. The questions of each step are always in; the groups already
  holding values are ticked; "Tick all" ticks every group. On the set-up path the groups are the
  four folds of "Your mill" ("How a coil is run", "Between the passes", "The reel drives", "How
  friction changes with speed"), "Your recipe values" and the add-on groups; "Propose passes for me" and its questions
  are in the sheet when that choice is made.
- **The workbook** has a sheet "About" (how to fill it in, the tool's version, the date, the way
  in, the starting point, the product and a cell "Name of this case"), one sheet per step and a
  sheet "Lists" for the questions that are lists (the passes of the route, a list of
  measurements): one block per list, one row per entry, as many empty rows as the starting point
  has entries plus three. Each step sheet has one row per value: its id, the question (with "only
  if ..." when another answer decides whether it is asked), **Your value**, the unit,
  **Measured or estimated**, the default if left empty, the values allowed, what it means and
  where the default comes from. A value with no default reads "none: if left empty, the tool
  treats it as not known"; a value that a choice makes necessary (the mill stiffness with "With a
  mill stiffness I enter", the stack stiffness with its kind of press test, a ground crown, the
  pressure drop of a fed header, the coefficients of a speed law, the stop before the coil) reads
  "none: needed when you choose ..." with the choice's words (a yes or no with its question:
  "none: needed when you answer "Yes" to "Entry reel: does a tension regulator act on the
  reel?""). Only "Your value" and "Measured or
  estimated" are white; the
  shaded columns are locked (the sheets are protected without a password, so a slip of the hand
  cannot change an id). Choices, yes/no and "measured, estimated" have a drop-down. Numbers in a
  list cell (band positions, the level of each nozzle) are separated by `;`.
- **The page to print** shows the same values as boxes to write in and tick boxes for the
  choices, laid out for A4 and readable on a phone. Print it from the browser (or print to PDF).
  It is not read back: type the values into the app or into the workbook later.
- **Fill in from a data sheet** reads the workbook or the JSON file you choose (at most 700 KiB;
  the page refuses a larger file before sending it) and shows **what the data sheet holds**:
  "42 values read, 3 need a look, 2 not used", "This replaces 5 answers you gave" when it would
  change answers you gave, and three lists: *Need a look, not applied* (out of range, not
  understood, unit does not match, or a value the app's check refuses with the other answers),
  *Not used* (asked only with other answers, an id the tool does not know, a value of the other
  way in) and *Will be filled in*, each with the value and the reason. Nothing changes before you
  press **Apply**; **Cancel** changes nothing. A sheet made for another starting point or way in
  is read against the one you are on, and the window says so: switch first if you want the
  other.
- **Apply** fills in the accepted values with their marks (measured, or estimated when the cell
  was empty or said so) and the name of the case, and the app checks the inputs as when you type.
  A note above the step says how many values were filled in and lists each value that needs a
  look with **Go to the question**.

![The window "What the data sheet holds" after a filled workbook was chosen: "5 values read, 1 needs a look, 1 not used. 132 left empty.", the name of the case, the strip width "1,500" under "Need a look, not applied" because it could be 1.500 or 1500, a band width under "Not used" because it belongs to the other way in, the closed list "Will be filled in (3)", and the buttons Cancel and Apply](images/band-app/data-sheet-review.png)

The review of a filled data sheet on the worked example "checking the battery-foil route": nothing
is changed before **Apply**.

What is read: rows are matched by their id, never by their place, so moved rows, added columns,
blank rows, notes and other sheets do no harm. A number typed as text is read; "0,03" (one comma,
no point) is read as 0.03; "1,500" could be one and a half or fifteen hundred and needs a look; a
unit typed after the number is accepted when it is the row's unit ("700 m/min" in an m/min row)
and needs a look otherwise (no unit is converted); a choice by its words or its value; yes and no
as yes, no, y, n, 1, 0; an id written twice needs a look (neither value is applied); an empty
cell means not given and leaves the form's answer as it is. A
cell with a formula is not read ("a formula: type the value instead"), and a number the
spreadsheet turned into a date needs a look.

### 2.5 Spray headers with blocks, typical headers, the coil stack law

These are fields and links on questions that were already there; no question was added
(register L-APP-30).

- **A header whose nozzles are not all the same distance apart** is entered under "Rows of the
  spray header per work roll" (in the add-on group of the sprays) as one row (its share 100 %)
  with its blocks: **Nozzles in each block, from nozzle 1** (for example 18, 22), **Spacing in
  each block** (mm, for example 26, 35), and, optional, **First nozzle from the barrel end** (mm;
  blank: the nozzles centred on the barrel), **Pattern width in each block, if not all the same**
  (mm; blank: the header's) and **Side of the roll** (entry, exit or not stated; recorded and
  reported, not modelled). Blank block fields leave the row as before. The rows are shown as one
  block per row on every screen width. The help of "Distance between nozzles" points there. The
  drawing of the spray header draws the nozzles at their real positions and its label reads the
  blocks ("spacing 18 at 26 mm, 22 at 35 mm"); marked nozzles are reset with a notice when the
  count changes.
- **Fill in a typical header for a foil mill / a four-high cold mill**: a link at the top of
  "Spray header". It fills only the spray answers (distance between nozzles, distance from the
  roll, fan angle, twist; for the four-high cold mill also its two rows on the entry side) from
  the typical headers of the literature (`spray_rows.typical_header`), and marks each filled
  field "typical (literature), not your mill's" with where the value comes from (published, or
  assumed by the tool), until you change it. The spray cooling strength is never filled in.
- **How stiff a stack of your foil is** offers **The published law for 13 µm foil (one
  measurement)**: the one measured stack law for wound aluminium foil, 13 µm oily foil, on
  loading, valid from 0.4 to 3.8 MPa of coil pressure (its tooltip says so); outside that range
  or gauge the result says so.

### 2.6 Two backup rolls, the grinding card and flat rolls

Register L-APP-31. One question was added (the mill count of the cause-finding path is 225, 227
since SPEC30 package 12; the ask-first questions, the steps and the fourteen add-on groups are as
before).

- **The other backup roll's diameter, if the two differ** (mm, under "Rolls and stand" right
  after "Backup-roll diameter", not ask-first, "Don't know" by default): from the roll shop
  record. Marks once per turn of a backup roll fit one roll only; a second roll 3 % or more away
  cannot pass the mark rule with one diameter (at foil gauge, where the model's forward slip is not
  reliable, it can still match partly; see "On the result" below). With both diameters the tool tests each roll and
  keeps the one that fits better. "Backup-roll diameter" is then the top roll. The app writes the
  roll set of the case from the two answers (the record `roll_set`, "entered in the band app")
  and gives the roll gap, the frequency catalogue and the roll model the mean of the two (one
  place for each value). Left at "Don't know", the case is exactly the one the app made before.
  "Backup roll diameter for the roll model" (Roll drawings and grinding) must then stay "Don't
  know" or be that mean; otherwise the check says "Enter the backup rolls under Rolls and stand
  only". A case file's roll set reads back into the two answers; the second work-roll diameter
  and the date the rolls were ground are case-file only (the work pair is matched to 0.05 mm and
  only marked). The data sheet lists the question like any other.
- **The grinding card**: the sub-heading of "Roll drawings and grinding" is "The grinding card:
  how the rolls in the mill today are ground"; the help of "How the work rolls are ground" names
  the published crowns for foil work rolls (40 to 90 µm, basis not stated), shown beside the
  result as a reference and never filled in.
- **On the result.** The line of the mark rule names the roll it used ("mark spacing against the
  backup-roll circumference (the bottom backup roll, 720 mm)") and says how each roll fared; the
  cause adds one plain line only for a fact that line does not carry (a work-roll pair from a
  case file that is not matched). The roll-model card says in its details "Backup rolls 750 and
  720 mm: the roll model takes their mean, 735 mm" (the equal-compliance diameter is in the
  result and the report). The mark rule's expectation reads "within 3 % for one whole number of
  marks per turn from 1 to 8, the same number for every spacing", with entered grinder mark
  counts named. Where the page says "Do not use the forward slip" (foil passes with a large model
  slip), the row of the work roll, the backup roll and the gears, bearings and spindles says in
  numbers what was compared: "You saw: mark spacing 848 mm at 600 m/min. One turn of the work roll
  is 848 mm; with the model's forward slip (19 %, not reliable at this thickness) it would be
  1,009 mm. Your spacing lies in between: partly matches." Such a match counts a little, also
  at the spacing with the model's slip itself; a spacing outside both ends (3 % for rolls, 5 % for
  the drive) speaks against the cause. More than one cause can match partly on the
  same spacing; a roll change tells them apart (register L-BITE-19). Where the work roll and the
  backup roll have the same score, the one that needs fewer marks per turn is listed first and says
  so under its row: "Listed before the mark on a backup roll, which has the same score: it needs one
  mark per turn, the other three." The scores stay equal, and the backup roll is not ruled out; see
  whether the marks go after a work-roll change. The report carries the same sentence. (Sorted by
  open questions, the list has another order and the sentence is left out.) A result made with flat rolls (no ground camber entered) says so once in the
  notes of the set-up table, "Made with flat rolls (no ground camber entered)"; its tooltip
  (hover, tap or Tab) is short: "No ground camber is entered, so the rolls are taken as ground
  flat. A camber changes the bending, the roll kiss and the flatness more than most inputs:
  enter it from the grinding card. Published crowns for foil work rolls: 40 to 90 µm (diameter
  or radius not stated). A reference, not your rolls." The rows of the table that read the roll
  model say it in their tooltip; the roll-model card of the cause-finding path shows the same
  line, its words first in its details. The published crowns with their sources: 40 to 90 µm by
  pass and 80 to 90 µm on finishing passes (full text); 40 then 60 for a battery-foil route
  (vendor page, unit printed as per mille); 90 and 120 µm on the diameter on a 1600 mm face
  (vendor page); read on the diameter, 20 to 45 µm on the radius (the result file carries them
  with their source ids, `width.roll_stack.cambers.ground_camber.published_crowns`).

### 2.7 Where the spray header is fed, and the one-sided part

Register L-APP-33 (SPEC30 package 12). Two questions were added to the add-on group "The spray
nozzles", on both ways in: the mill count of the cause-finding path is 227 (225 before) and the
fourteen groups hold 142 questions (140 before); the ask-first questions and the steps are as
before. The feed is part of the header drawing this group already asks for, and the roll
temperature model reads it on both paths.

- **Where is the spray header fed?** At the end of nozzle 1, at the other end, in the middle, or
  at both ends; "Don't know" by default. Help: "From the header drawing: where the coolant pipe
  joins the header. Nozzle 1 is at the barrel end the drawing counts from."
- **How much lower is the pressure at the far end?** (%; shown only once a feed is chosen, no
  default; more than 0 and at most 60 %). Help: "From two pressure gauges or the header maker:
  the drop from the fed point to the farthest nozzle, in % of the fed pressure." For a feed in
  the middle the farthest nozzles are the two ends; for both ends, the middle.

The app writes the feed of the case (`width_model.spray_header.feed`, "entered in the band app")
only when both are answered; a feed chosen without the drop is refused with "To use the header
feed, also answer: How much lower is the pressure at the far end." Left at "Don't know", the case
is exactly the one the app made before (checked byte for byte for every starting point and both
ways in). A case file's feed reads back into the two answers and keeps its own record while they
stay. The tool turns the pressure into the flow of each nozzle (the flow follows the square root
of the pressure; the shape of the pressure between the ends is the tool's choice) and, when the
header cools one side more, solves the roll model over the whole barrel, about 2 s more per pass.
A case file whose header already gives the flow of each nozzle cannot take a feed too; the
question says "Your case file already gives the flow of each nozzle, and the tool takes the flow
from one place only: leave the feed at "Don't know"." The data sheet lists both questions like any
other.

A reference, not your header: one spray-bar guide's worked example of a bar fed from one end loses
6.8 % of the pressure at the far nozzle (a vendor page). Measure your own.

**The header drawing.** With a feed, a small arrow points at the fed nozzle (both end nozzles for a
header fed at both ends, the middle for a feed in the middle) with the words "fed here; far end
−6.8 %" ("nozzle 1 end", "ends" or "middle" for the other feeds); its tooltip says the feed in a
sentence ("Fed at the end of nozzle 1, 6.8 % lower pressure at the far end."). The spacing label
is unchanged.

**On the set-up result.** Where the full-length roll model applies to a checked pass (a header
that cools one side more, or a strip off the barrel centre), the pass's table ends with one line,
"One-sided part, not in these rows: tilt for a level strip 0.93 µm; the rolls touch with 270 kN
near, 269 kN far" (the numbers of the set-up example fed at the end of nozzle 1 with 6.8 %, pass
F2). Its tooltip (hover, tap or Tab) is the full sentence, why the full-length model is used, and
"A screening estimate, not compared with a mill." With "The whole route" alone the line of the
last checked pass shows under the table, named ("F2: One-sided part, ..."). The rows themselves
are the half model's, as before: their values, statuses and margins do not change. For a header
you entered that is symmetric (fed in the middle or at both ends), the line reads "No one-sided
part: the header cools both sides alike", no place named. For a strip off the barrel centre, the
thickness row shows a tag "strip off centre" whose tooltip says why its estimate with the work
rolls touching and the roll model's edge drop are not computed. Presentation only: every number
is the result's own. The roll-model card of the cause-finding path keeps its chart.

## 3. Running

The running view shows the elapsed time, the kind of run (quick or detailed) and the expected
time: "About 20 s on the last run of this kind." taken from the app's own records (the last
finished run of the same way in, the same step, the same depth and, on the set-up path, with or
without "Along the coil"); "First run of this kind: no estimate yet." when there is none; for
the second step of a set-up check with no earlier one, the range its offer formed from the time
the table took. A bar fills with the time gone against that figure; it never fills before the run
ends: past the estimate it holds short of full and the line adds "Taking longer than last time. Keep
waiting, or go back to the answers."
The engine does not report which part it is in, so the page shows no list of steps. What a quick
run leaves out of this case is one line, "A quick run leaves out 5 parts of this case: what they
are" on the battery-foil example with the mill's data sheet (the server works the list out when
the run is started, by the same rule the run applies, so the result's "What the quick run left
out (5)" says the same; a run stored before this shows "up to 7 parts"), that opens to the list.
The line under the title says what the run is: "Quick run.", "Detailed run of the same inputs."
after "Run in detail", "Quick run of your updated answers (...)." after "Update the result" in
"What to check next", and "Quick run of a what-if (...)." for a what-if tried beside a result. Runs are done one at a time on this computer; a run that is still waiting can be cancelled.
A run that has started cannot be stopped from the page (see section 10).

You can leave the running view. While any run is going, the **Previous runs** button carries a
small mark, "running, 45 s" (or "waiting"), on every screen; on the running view the big counter
and the mark show the same second. When it ends while you are elsewhere,
or in another tab, the mark reads "done", the tab title starts with "Done - " (for example "Done
- PhysicRoll") and a notice "The run ... is done. Open the result" appears at the bottom of
the screen, above the run bar; all three stay until that result is opened. Screen readers hear
them as polite announcements; none of them takes the keyboard focus. A finished second step of a
set-up check ("What moves it") opens at the card "What moves the closest limits". If a run fails, the page says what happened and which
answer to look at ("Go to this question"); it never shows a program error trace. A run cut short
because the app was closed shows as "interrupted" and can be started again with the same inputs.

If the screening ran but the picture page could not be built from its result, the page says "The
screening ran, but the visual summary could not be built" and offers the full engineering report
and the result and case files to download: the engine result and the report are saved before the
picture page is built, so they are never lost.

When the roll-gap model could not compute the pass where the bands show, the result page opens with
a "What could not be assessed" block right under the headline, the headline says so, and the trust
level stays low.

## 4. The result, block by block

Each block says how to read it in at most 25 words. Where it has more marks than that names, the
fold "How to read this" behind the text lists every one of them, one fact per line (issue 88).

A block that shows computed values has at most two caveat lines above its table or chart, no
visible sentence over 30 words, and the rest in a fold under it with no sentence over 45 words.
It says what it was computed from: typical values, your values, both, or a friction from your
logged force. Where neither a card nor its own entries reach the scores it says "This card and
its entries change nothing in the shortlist."
Values are in the units they are entered in: m/min, kN, and N for a reel; only a law of friction
against speed keeps m/s, as it is asked (issue 88).

**The kinds that are not bands** (issue 95, ranks 2, 6 and 8, and issue 101). For these kinds no screening model
runs: the answers are read against published rules (six causes of holes, seven of edge
faults, seven of a badly wound coil, eight of thickness that varies, thirteen of scratches, fifteen
of spots and stains, seven of wrinkles, four of the matt side, nine of faults after annealing, seven
of laps that stick before annealing). The result
page keeps the same pattern, shorter: the result bar (Shortlist, Before it started when
something was named there, Check next, Trust, Report); the headline ("What you entered fits best
with: ..." when one cause fits best, otherwise "Your answers do not single out one cause."),
the line "A list from published rules, not a model and not a finding" and the trust level,
always Low ("Published rules, no model; nothing compared with plant data."); the shortlist as
rows, no bars: each cause with its standing (fits, open, does not fit), the answers that speak
for and against it (as many as fit in one line, then "+ N more"), a short form of the one check
that separates it, the first line of what the tool computed where it has one (listed below: the
number, where its inputs come from, and "not a limit" where that holds) and, beside the name, what
is our reading and not published ("Our reading: what speaks against it"). Each row has its own
fold, "More about this cause · N sources", with every answer, the check and the "Computed" text in
full, how the cause comes about, and "From N published sources, named in the report" with the
row's note and how the sources were read; several can be open at once. "Also called" under a row gives other names of that
cause, and above the list the words that name the fault itself ("off-gauge", "sticky coil"), so
that a text search finds both; "What changed before it started"; "What to check next" (the
checks of the causes that fit or are still open, then those of "Before it started"); "How far to
trust this"; "Take it with you". A cause fits when an answer speaks for it and none against;
"Don't know" never counts against one. The report names the sources with how each was read and
the mechanism of each cause. "Where across the width", "Along the strip" and the add-on cards are
not shown for these kinds. In "Previous runs" such a run is named by its kind ("holes", "a badly wound coil").

What the "Computed" lines are. None of them changes a standing:

- **Spacing** (holes, scratches, bright spots, thickness): the measured spacing against one turn of each roll of
  "Your mill", within 8 %. These kinds of fault run no roll-gap model, so no forward slip is known: it is
  taken as zero, and the line says so ("848.2 mm without forward slip"). Every roll that fits is named; for thickness the line
  says when neither the work roll nor the backup roll does.
- **Edge cracks**: the thickness reduction since the first pass of the route, a fact and not a
  threshold.
- **Thickness, a repeat that follows the coil**: whether one turn of the rewind or the unwind coil
  fits the repeat length, over the whole range from core to full coil where both are given, else
  at the one coil diameter given. A range fits many lengths, so the line asks for two coil sizes.
- **The coil, inner laps**: when "Your mill" has the coil build-up (the winding tension and how
  stiff the foil stack is; also the taper, the core and the ironing roll if given), the winding
  model runs on its own, without the band model, for a strip that is even across the width. The
  line says over which coil radii laps are in hoop compression, once without air and once with
  the air the ironing roll lets through where that is asked. No limit is published for when laps
  buckle.
- **The coil, air**: with the coil's radii, tension and speed, two bounds for the air per lap
  (none, and all that a smooth strip carries in); with the load, the diameter and the surface of
  the ironing roll, the published formula for the film past it. Neither was checked on foil.
- **Wrinkles, tension troughs**: with the strip width, the span lengths and the tensions, the
  sideways stress at which troughs form in the span before and after the roll gap, the formula
  behind "Troughs and creases in the spans" of "Check a set-up". It is set beside the sideways
  stress when one is entered or follows from the entered roller alignment. It does not say that
  the wrinkles are troughs.
- **Laps** (issue 101; laps that stick, bright spots from lap contact): the pressure between the laps
  in the body of the coil, near the core and in the hardest lane, with its share of the yield stress;
  the friction between laps below which the winding torque can slide them; the air film against the
  roughness of the two faces; and, for scale, the weight of 2 m of hanging foil. Outside 9 to 20 µm
  the line says that the stiffness of the coil stack has to be entered.
- **Thickness, the exit gauge** (issue 101): how much it moves for 1 % in entry gauge, 2 % in hardness,
  10 % in speed, 1 MPa in entry tension and 1 °C in oil temperature, with the gap position held and no gauge
  control. The lines on speed and oil say that the friction law behind them is not fitted to any mill.

None of the lines of issue 101 is a limit, and each says so.

The matt side and faults after annealing have no "Computed" line. For the anneal, two rows
state a patent's rule: coil width (m) ÷ √(roughness Ra in µm × hours) between 0.1 and 0.6. Above 0.6
oil stays in the coil, below 0.1 the anneal is too long. The tool does not work it out, because it
asks neither the hours of the anneal nor Ra on this path; "Check a set-up" works it out for an
annealed product (section 11.3).

For the head and the tail the row points to "Check a set-up" ("Thickness change at a speed
change"); it is not run here. Whether the strip slips on a wrapped roll is not worked out: it
needs the angle of wrap, which the app does not ask.

**The result bar.** A bar stays at the top of both result pages while you scroll: **Change the
answers**, then one chip per card that is on this result (here: Shortlist, Where, Check next,
"What you added" when you added something (or "From the starting point" when only the starting
point brought cards), Trust; on a set-up result: Proposed passes when the tool proposed them,
Table, What moves it, Along the coil when it was computed, Trust), then **Report** (the full engineering report). A
chip scrolls its card's heading to just below the bar and puts the keyboard focus on it. On a
phone the bar is one row; its chips scroll sideways and fade at the right edge while more
follow. On a phone the trust level comes after the shortlist.

1. **Headline and trust.** One or two sentences: which causes fit best ("What you entered fits
   best with: ... This is a shortlist from a screening model, not a finding."), whether leaders
   tie, or, when nothing leads, what is missing. Only the first sentence is bold ("Nothing
   stands out yet." when nothing leads); the rest follows in normal type. On a wide screen the
   trust level comes under it across the card: the three-step meter (low, moderate, fair) at the
   left and "Why not higher?" (section 6) beside it in two columns, so the card leaves no tall
   empty area, whether a cause leads or not. The not-validated status is always
   shown here in plain words. Below the headline: whether this was a quick or a detailed run, what
   quick left out, and **Run in detail**.
2. **The shortlist.** One horizontal bar per cause of the kind of mark you described, on one
   scale that includes negative scores: bars to the right fit what you entered, bars left of
   zero do not. Each bar has a small sketch of the mechanism, its plain name and its standing word
   (fits best, fits, weakened, cannot tell, does not fit; the bar colours are green, blue,
   amber, grey and red in that order, and colour is never the only signal). The
   score is a tally of what fits minus what speaks against; it is not a measure of how likely a
   cause is. Select a bar to open its detail: a one-sentence description, a labelled sketch, what
   fits and what speaks against (each line says whether it is something you saw, something the
   model computed or one of your mill values, and what the cause expects; the first three lines
   of each are open, the rest under one fold "6 more lines that fit"; a partial answer the tool
   counts as a match says why, for example under "Matches": "You saw: Some always there, some
   come and go. This cause expects: Always there, along the whole coil. Counted as a match: some
   of your bands are always there, as this cause expects."), what has not been
   looked at yet (each with "Answer this"), and how to check it on the floor. Causes of the other
   kind are folded underneath.
3. **Where across the width** (stripes along the strip). The strip seen from above with the spray
   header over it. Solid bars are the bands you saw. Outlined boxes with a letter are where the
   model puts a candidate: S a hot stripe on the roll, N a weak or blocked nozzle, V a nozzle of a
   valve event, E a short-lived stripe after a valve event, R a ridge in the incoming strip, T the
   edge of earlier narrower strip. The line above the strip is how much the roll grows across the
   barrel (bumps are hot stripes). A dashed link with a shaded box under the strip marks a band
   that lies within the matching tolerance of a predicted position. Letters over close marks
   stand on rows of their own that never touch (on a phone at most two rows; a letter already
   shown at that place, or one with no free row, is left out: its box keeps its dash pattern and
   its tooltip names it). Hover, tap or move the keyboard focus to any mark for its position in
   millimetres. The number of each band you saw stands in a round badge at the foot of its bar,
   drawn over the candidate boxes. "The same as a list" gives the
   matches in words. **Along the strip** (marks across the strip) shows instead the spacing you
   measured against the spacing of the best-fitting candidate with a spacing. Where that candidate
   fits only between no slip and the model's slip (foil, "Do not use the forward slip"), its marks
   are shaded bands, each from the position without slip to the one with the model's slip, wider
   from mark to mark, and the line below says so: "Shaded bands: between no slip (848 mm) and the
   model's slip (1,009 mm, not reliable at this thickness)." Bands stop where they would overlap,
   and the line says how many are drawn. The report's map is the same.
4. **What to check next.** The measurements that would narrow the shortlist, each in one short
   line with the cause it tests and how well that cause fits. The checks still open come first,
   those of the best-fitting cause before the others. Five are shown, the rest is under "more
   checks"; "Check first" at the top of the result is the first five of the same list. "Check in
   full" opens the long text: how to do it, what it would mean, what else to look at. For those that
   answer a question of the form, "I have checked this" opens the question in place; answer it and
   press **Update the result** (or **Discard**), directly under the answer. Items you have
   answered already are marked "answered" and come after the others ("Change the answer");
   a check with no question in the form says so: note what you find. The new
   result opens at the shortlist with one line above the bars saying what changed, for example
   "What changed: Blocked or weak coolant nozzle 19 → 20." (scores that moved, causes that now
   fit or no longer fit; "Nothing in the shortlist changed." when nothing did); "Cause by
   cause" opens the full list ("Tension troughs or creases: fits → does not fit, score 6 → 0").
   The bars move from the old to the new score (a thin grey line marks the earlier score) and
   **Back to the earlier result** returns to the run before. This is the main loop: answer one
   question, see the shortlist narrow.
5. **What if.** Change the exit gauge, the speed, the exit tension or one nozzle (weak or
   blocked) and press **Try it**. The two results are shown side by side (shortlist, strip picture,
   the gauge numbers of the pass), labelled "what the model says would change", never what will
   happen.
6. **Thinner or thicker.** One small chart per quantity over the passes of the route, thickest on
   the left: the roll-stripe height at which a band buckles in the mill and at which it shows after
   tension release, the ridge height the coil turns into a band, and the sideways stress at which
   troughs form. Lower heights (or a stress closer to zero) mean a smaller disturbance already
   shows. Passes whose roll-gap result is not credible, or that have none, are hatched and named
   and left out of the trend sentence under the charts.
7. **Temperature.** The modelled strip temperature leaving each pass, as bars against the
   published coil limit when the product has one. A strip exit temperature is not a coil
   temperature; read the bars as indicators.
   **The add-on cards.** What you gave under "Add what else you have" comes back as cards under
   one heading per input group, after "What to check next". Each heading is one line when
   closed (its title, the number of cards and the first card's takeaway) and opens to show its
   cards; a line near the top, "From what you added: ...", links to each heading. A group you did
not fill in whose cards show because the starting point carries the data (the coil's product
rules on the battery-foil example with the mill's data sheet, whose step-3 line reads "not
filled in; the starting point checks the product rules") is not listed there: it has its own
line, "From the starting point: ...", its heading comes after the others and says "from the
starting point", and its cards end "From the starting point: '<group>' in step 3 is not filled
in.". The heading's
   one-line takeaway shows only while the heading is closed (open, the card says it). A run with no
   add-on shows neither. The cards are all built the same way: the title; one sentence that says what it
   shows (the takeaway); one chart; one "how to read this" sentence that adds only what the axes
   and the legend do not say; the caveat that must stay with it; **Details, and the chart as a
   list** (the chart in words) folded; and "From '<group>' in step 3". A card appears only when
   its group is in use, so a run with no add-on shows no add-on card; a closed fold under the
   cards, "More you can add (N)", names the groups that would add more and what each would
   show.
   Every chart is drawn from one description in the plain layer: each series has one shape,
   fill, colour and line style, and its legend entry is drawn by the same code as the mark
   itself. One colour carries one meaning in a chart: the data series of the card charts are
   blue, orange and purple, readable for colour-blind people in the light and dark theme, with
   filled and open marks, shapes and dashes so that colour is never the only signal (the
   shortlist bars are the exception: they carry the standing colours named above, with the
   standing word beside each bar); reference lines and ranges (the friction of
   the case, the band level, half, no change, the measured foil-mill range, the published
   figure) are always the neutral grey. The value axes carry their title with the unit; the
   legend appears only where the series cannot be labelled on the chart (on a phone the roll
   surface lines are listed in the legend instead). Charts across the width use the strip
   picture's scale. Passes are named the way the route is entered, by their gauges ("50 → 30
   µm"), with "(this pass)" on the pass where the bands show and "(alternative route)" where the
   route row says so. How to read a value off a chart, hide a line, zoom or save a chart is in
   section 4.2. Chart text is 12 px or more on the screen; the data-sheet grid names its columns on a
   phone by number, with the key under it. A technical
   term (I-unit, forward slip, heat share, half-space model, ...) is underlined with its plain
   meaning on its first use on a screen; the meanings come from one glossary in the plain layer.
   **What your flatness roll would show** (when you described a flatness roll and the model has
   a flatness profile across the width). One bar per zone on the same scale across the width as
   the strip picture: the average of the modelled flatness over that zone; the line is the
   modelled flatness itself; the dashed lines are the band level (the resolution you gave, or the
   tool's own 2 I-units). Under it one sentence per modelled band, for example (battery-foil
   example) "At 472 mm the model has a band of 25.1 I-units; a zone of 52 mm would read 24.5: it
   would show on the flatness display", or, for a narrow ground mark of a roll profile, "At 348 mm
   the model has a band of 3.13 I-units; a zone of 52 mm would read 1.07, below 2: the flatness
   display would probably not show it". What these mean: zone averages of a model, what a flatness roll with those zones
   would show; not a forecast of your flatness display. What they do not mean: "would probably not
   show" is a statement about the display, not that the band is not there or about which cause it
   is. The card always ends with "The tool does not model what the flatness control would do with
   these readings." This card is part of the printed page.
   **Flatness measured hot and after cooling** (with a temperature scan): "Measured hot the band
   reads 30.5 I-units, after the coil has cooled 25.1", always with "The temperature profile was
   supplied as an input (entered), not computed by the tool."
   **A friction or oil-film stripe** (when the case carries the friction estimate, as the
   battery-foil example does): the friction difference at one place that would make a 2 I-unit
   band, said together with both levels of the model for 1 % more friction (with the exit-tension
   feedback, and without it: roll and strip compliance alone) and a chart of both for every pass
   (filled and open marks). A quick run leaves this estimate out unless you entered a stripe; the
   card then says so and offers **Run in detail**.
   They differ greatly (-3.1 against -390 I-units in the battery-foil example) and neither is
   checked on a mill; read them together, never one alone. Your own stripes are listed with their state. It never changes the scores.
   **Your measured roll profile**: the bands the profile makes in the model, with what your
   flatness roll would show of them (a narrow ground mark is diluted by wide zones).
   **What the thickness gauge keeps**: for each mark spacing you measured, about how much of it
   the gauge keeps (spot size and response time only); when you saw no gauge variation but the
   gauge could not show these marks, the card says that answer tells little and that the scores
   were not changed.
   **Friction from your pass records**: for each logged coil the friction its force, forward slip
   and torque correspond to in this model, each with the range its measuring error allows (the
   app asks for no error, so the tool's assumption of ±5 % force, ±1 percentage point slip and
   ±10 % torque is used and named), for example "Your force of 1200 kN corresponds to a friction
   of 0.0308 in this model (between 0.0299 and 0.0317 for a force error of ±5 %, the tool's
   assumption); your forward slip to 0.017 (between 0.0164 and 0.0175 for a slip error of ±1
   percentage point, the tool's assumption)", and whether they agree within these measuring
   errors. "Nothing was changed; enter the value yourself if you want to use it."
   **The roll surface within one turn** (with the spray bands placed around the roll): "Just
   before the roll gap the roll surface is at 59.4 °C at the band position and 45.4 °C beside it;
   the average the model works with is 59.4 °C", with the temperature over one turn at three
   places across the barrel. Reported only; it does not change the stripe heights.
   **The metal's strength with speed and temperature** (with the speed and temperature factor):
   the factor per pass, said as "shown only, the roll forces do not use it" unless you chose to
   use it, and always "The speed part is an extrapolation".
   **The heat share: entered and computed** (when you use "Model choices" or "Oil data" and the
   run computes the share, which needs the oil data the examples carry): "You entered that 22 % of the heat stays in the strip; the tool's own
   estimate is 44 %", per pass, beside the range measured on a foil mill. A comparison: the
   entered share is used unless you choose the computed one under "Model choices".
   **The roll-gap model** (when you use "Model choices" and a foil roll-gap model ran): which model gave this pass's numbers,
   and the standing of the half-space model on the one published foil case: a load of 89 against
   50 for the mattress foil model, the published 118 depending on a numerical detail the paper
   does not state (the same equations give 78 to 134), and its contact length against the
   published solution's. The loads are the recorded benchmark runs of the repository; no ratio is
   shown.
   For foil tension lines the cause detail adds **A candidate spacing (not evidence)**: the
   wrinkle spacing that air trapped while winding would give for the rolls and coil of the case.
   Almost any foil coil gives a spacing inside the published 5 to 20 mm, so a match proves
   nothing; the detail says how to test it (the spacing at two coil sizes and two gauges).
8. **How far to trust this.** The tool's notes on this case in plain words with what to do about
   each, what could not be assessed and why, and what is always true (one stand of a four-high
   mill; no closed-gap rolling; nothing compared with plant data; the score is a tally, not a
   likelihood). "Always true" is always shown. Of the notes, at most five that ask you to do or
   avoid something are shown; notes that say the same thing are shown once (the three notes on
   the experimental foil model are one note), and notes with one consequence are one note that
   lists its reasons ("The roll-gap numbers are rough for more than one reason"). A note says in
   sentences of at most 30 words what is not known or not modelled, then what to do. The five are chosen in this order, the result's
   own order kept within each: first the notes that change how a shown result should be read
   ("Do not lean on ...", "Treat ... as rough / with caution", "order of magnitude only", "not
   modelled"), then those that ask for a check or a value, last those that point to another
   part of the page ("See the zone table ..."). The rest is under one line that counts it, for
   example "29 more notes on this case: 24 ask for something, 5 need no action", and opens in
   two groups, "Ask for something" and "No action needed". "The rule" under the trust level is a
   list, one line per condition. The engineering report lists every
   note; the printed page keeps the fold open. On the screen a comparison is written in words
   ("at most 75 °C", "below 0.005", "38 to 45 °C"); the report keeps the engine's text.
9. **Take it with you.** Open the full engineering report (`docs/band-diagnosis.md`, section 12),
   download the case file or the result, or print a one-page summary. The summary is the first
   page of the engineering report, printed alone: the date of the run, the version, the result,
   the first checks, what the result is and is not, what was entered (the longest part; what does
   not fit is counted and is in the report) and how to read the source codes. It is one A4 page
   for every type of result. The browser's own print command still prints the whole result page,
   with its drawings, in black and white with patterns and words instead of colour. A run made by
   an earlier version has a report without this page: the button then prints the whole page.

**Previous runs** (top right) lists every run by its name, with one short line: what was run, its
time in your computer's local time ("today 08:05", "yesterday 17:40", "28 Nov 09:12") and its
result, for example "Cause of bands · today 08:05 · fits best: Blocked or weak coolant nozzle" or
"Set-up check · today 21:29 · closest limit on F2: thickness, outside". Hold the pointer on a run
to see its product, gauge and trust level. A set-up check of an earlier version reads "done".
Updates and what-ifs are listed under the run they came from, each said as what it is ("The same
inputs, run again", "Updated: ...", "What-if: ..."). A run of a worked example whose name you left
as the example's, with one or two numbers changed, shows them after its name ("Worked example:
battery foil (exit speed 700 m/min)"); the stored case keeps its name.
"Previous runs" opens over the page as a dialog (on a phone it fills the screen): the first run
in it takes the keyboard focus, Tab and Shift-Tab stay inside it, and Escape or "Close" closes it
and puts the focus back on the "Previous runs" button.

**A part that could not be drawn.** If one card of a result cannot be drawn (a script error in
that card), a small card in its place says "This part could not be drawn: <its title>. The full
report has it." and the rest of the result is drawn as usual; in a closed group of add-on cards
its heading says "One card could not be drawn". Read that part in the full engineering report
(L-APP-26).

**The cards of the add-on groups** (each only when its group is in use). Several results are ranges or not
decided, and they look the same everywhere: one **range chart**, a bar from low to high, the
value the scores use as an orange diamond, other values as points, neutral reference lines; the
takeaway states the range first.
- **What the flatness control would do**: the valve map (one row per valve, its level as the
  shade over time) and the largest zone error under it; a row that keeps changing shade is a zone
  that keeps switching. "The control law is this tool's own, not your system's." Whether such a
  loop settles or keeps trimming depends on choices of the control law nobody has measured; the
  slow overall shape is left to bending and tilt, which the tool does not model. With a
  loose-edge target the zone error is "against your target (loose edges, 30 I-units at the edge)".
  Such a target is smooth, so without the bender in the loop the sprays do the same as for a flat
  one, and the card says so; with the bender in the loop the bending it ends at moves. The same
  answer adds one line to the cause "Profile and flatness mismatch" (loose edges up to the target
  are meant; the score does not read the target), one to the card of the flatness roll, and, on
  the set-up path, "your target has loose edges on purpose" beside the rows of flatness, edge
  tension and profile mismatch, whose comparisons stay as they are.
- **Your zone step test in the model** (the reading over time) and **Response time against the
  test length** (a range): a fit that changes with the test length is not one time constant; a
  match with the published 20 s is not evidence.
- **A hot stripe: four effects** (a range per band, from oil entering at the strip to oil
  entering at the roll temperature): read the signs, not the digits.
- **How large the band is: four estimates** (a range on a log scale, 25 against 230 I-units and
  more on the battery-foil example): a second estimate, not a corrected value.
- **Waves**: the band against the onset of waves in the mill and after release; wave height of
  the order of an upper estimate; a band lying flat on a table still carries its length
  difference.
- **Winding the coil, lane by lane** (the compaction factor of the lanes against the 0.5 the
  scores use; "not decided" verdicts are said so) and **How the coil cools** (an upper bound,
  against the published limits).
- **Sideways stress from the roller alignment**: not a prediction that the foil wrinkles.
- **Gauge control and coil run-out**: the gauge change per MPa and per % of friction; the loop is
  the tool's own; the speed effect on gauge is not the mill's speed effect.

**The cards of the mill data and the roll drawings** (each only when its input is
there; the worked example "battery foil with the mill's data sheet and roll drawings" shows all
three). They use the same card pattern and are printed in a compact form (title and takeaway,
chart, caveat) by the browser's print command.
- **Can the mill do these passes?** (under "The mill's data sheet"). One row per pass of the
  route, one column per limit that was entered (force, torque, power at the rolls, main-drive
  power, roll speed, strip speed, unwind and rewind reel tension, and the stand load of the roll
  model on the pass where the bands show). Each cell is a bar from the column's middle line (the
  limit): to the right the room left, to the left how far the pass goes past it, as a share of
  the limit up to 100 % each side (a "‹" marks more). Blue: within; orange with a diamond: within
  with less than 10 % to spare; purple outline: outside; a grey dash: not checked (the tooltip
  says why, for example "not checked: no limit entered"; the stand load of a pass the roll model
  does not cover is a dash too, its tooltip "not formed for this pass (the roll model covers the
  pass where the bands show)"). The tooltip gives the value, the limit
  and the margin of every check of the cell; the stand load gives both levels of the roll model.
  The takeaway counts the checked values outside the data sheet and names the furthest (on the
  example: "9 of the 41 checked values lie outside the mill's data sheet; the furthest: on the
  pass 0.26 → 0.135 mm the rewind reel tension would be 5670 N, above the data sheet's 2485 N").
  A route pass that is the pass where the bands show (same gauges, speed and tensions, and the
  same checked values) is shown once, as "(this pass)", and counted once.
  The details list the case-wide checks (roll diameters, strip width, gauges, coil, spools, the
  bending for a flat strip, the tilt for a level strip, the two estimates named as on the rolls
  card: "if strip tension acts strongly on the gauge" and "if strip tension acts weakly on the
  gauge") and what was not checked. What it can
  say: whether a pass asks more (or, for a reel, less) than a limit you entered. What it cannot
  say: anything about a limit you did not enter, threading or speed changes, or whether your
  data sheet is right; at foil gauge the torque and power come from the experimental foil
  roll-gap model and are an order of magnitude only.
- **What the rolls do: gauge across the width, kiss and bending** (under "Roll drawings and
  grinding"). The exit gauge across the strip, on the strip picture's width scale, at the two
  feedback levels of the roll model, each line labelled on the chart by what it means: "if strip
  tension acts strongly on the gauge" and "if it acts weakly" (the level with the larger feedback
  in the result is the strong one; in the details they are named the pointwise level, the
  published models' form, and the kernel level, this tool's second estimate), the shading
  between them. Under the chart a short block "What this means for the mill" gives, each as a
  range over the two estimates: whether the work rolls touch outside the strip and with how much
  force; the bending a flat strip needs beside your data sheet's bending range (with the tilt
  for a level strip and the bender of the simulated flatness loop when they exist, "indicative
  only" when flagged); what would stop (or start) the touching; and the strip edge. On the
  example: "At the bending in use on this pass, 0 kN per chock, the work rolls touch outside the
  strip with 54.4 to 61.1 kN in total (both sides).", "The rolls stop touching above about 27.6
  to 29.5 kN of bending per chock, or with about 12 to 12.6 µm or more added work-roll crown (on
  the radius), or a strip wider than about 1.44 m.", "A flat strip needs +111 to +114 kN of
  bending per chock; your data sheet allows −250 to +400. At that bending the rolls no longer
  touch." and "The model's strip edge comes out slack: outside what this linear model can say,
  so no edge tension is given." (detailed run). The bending of the first line is the one the
  result's roll states were computed with (the bending in use you entered, 0 when none); the
  last sentence of the third line is said only when both estimates found both bendings and they
  agree. The takeaway states
  the range first ("Depending on how strongly strip tension acts, which nobody has measured for
  this case, the gauge at the strip centre is between 0.0557 and 0.522 µm thicker than 25 mm from
  the edge, and the work rolls touch outside the strip (the roll kiss) with 58.7 to 65.2 kN in
  total (both sides)" on the quick run of the example). The details give, always for both levels:
  the kiss force and length, where the rolls stop or start touching (bending, added crown, strip
  width), the bending for a flat strip against your bending range, the tilt for a level strip and
  the kiss per side (with a tilt, wedge or off-centre strip), how much of the incoming crown the
  strip keeps, the strip edge (on the example "the model's edge comes out slack at both levels:
  outside what a linear model can say", never a tension), how far the roll's heat growth reaches
  beyond the strip edge, the third estimate with the entry-tension term when you asked for it,
  and the bender of the simulated flatness loop (marked "indicative only" when the roll contact
  changed along the way). It never prints one level without the other, because the tool does not
  know which holds. Nothing in it changes the shortlist, which uses the shape chain.
- **Coil and product rules** (under the coil group). With a coil temperature (entered, or from
  the coil cooling): the coil on a temperature scale against the published 90 °C line of battery
  foil and the alloy's published softening onset. Without one: the pinhole acceptance limits at
  the final gauge by standard and grade (on the example 6 to 15 pinholes per m² at 12 µm). These
  are limits the product must meet: the tool does not predict pinholes, and a coil below an
  onset is not shown to be safe.

The hot-stripe card also shows the oil supply of a header of rows as the engine reports it: which
bound the header's rows choose (the oil following the valves), the carry-over bound (the oil held
as before) beside it as a second mark, and whether the two coincide, with the ratio of the remaining
supply to the film's need at the worst lane.

### 4.1 Table tools: sort, filter, copy and CSV

Most tables of a result have a small fold **Table tools** above them, closed until you open it.
With no tool used, every table reads as it always has. What each table offers:

- **How close each limit is** (set-up path): "Closest margin first", "Show only" one or more
  statuses (outside, close, depends, within), the pinned pass (section 11.3), **Copy** (the rows
  as text, pass by pass, for a mail) and **Download CSV**.
- **Can the mill do these passes?** (the mill data sheet card): passes "Worst margin first",
  "passes with a value outside" only, the limits shown (a tick per column) and CSV.
- **The recipe, state by state**: rows where your value differs from the tool's, where it lies
  outside the window, or where the tool has no model; one friction end in place of "+1" (its line
  in each cell); a state pinned by its column head (its column marked; **Copy** then copies that
  state for the recipe sheet, else the whole table, tab separated). Its header stays in sight
  while you scroll.
- **The tables of "Along the coil"**: one friction end only, CSV. Pointing at a row (or moving the
  keyboard focus into it) marks its point in the chart, and pointing at a point marks its row.
- **How far each setting can go**: "Least room first" (the room each window leaves as a share of
  the range searched), the settings whose window ends inside the range, one friction end.
- **What moves the closest limits**: the most room gained or lost first, one setting only.
- **The proposed passes, what binds**: sort by the exit gauge or the reduction (the column
  heads; on a phone the same as chips), CSV.
- **Previous runs**: a search over the name, product and gauge, "Way in" and "Status" chips,
  and "Select two cause-finding runs to compare": tick two finished runs and **Compare the two**
  shows, from the older to the newer, which causes changed standing, place or score and whether
  the trust level moved (the words of an update's comparison). Where the two runs were made with
  different versions of the tool, or one does not say with which, a note above the comparison says
  so: a change can then come from the tool. Delete works as before.
- **The shortlist**: order by score, standing or open questions, one or more standings only,
  **Copy as text** (the causes in order with their standing and score).
- **How far to trust this**: a search over the notes, "Asks for something" only.
- **What to check next**: the checks still open, or those answered.

While a tool is in force a line under the fold says what it changed ("Showing only rows outside;
closest margin first") with **Show all, in the app's order**. The choices stay when the page
redraws, when the window is resized and when you open the run again. Sorting and filters use the
numbers and statuses the result carries, never its words; every number shown or exported is the
result's own, rounded as the result states it (L-APP-22).

**CSV.** A file in UTF-8 with a byte-order mark (Excel opens it with the right characters),
comma separated, "." as the decimal point, one header row. Beside each text column with a number
comes the number in SI units and a column with its unit (for example "Value (SI)" and "Value unit
(SI)"); a column with a fixed unit names it in its header ("Exit gauge (m)", "Share of the limit,
low (fraction)"). Numbers stay numbers; a text cell that would start with =, +, - or @ starts with
' so no spreadsheet reads it as a formula. The file holds the rows shown (after the filters).

**Copy** uses the clipboard; where the browser offers none, the text appears selected in a box
under the tools: press Ctrl+C (on a Mac ⌘C).

Every tool is a button or a tick box with a word, works by keyboard (Tab to it, Enter or Space)
and keeps the focus where it was after the table redraws. Each tool is listed with the tables it
appears on in `band_plain.RESULT_CONTROLS`; a tool found to be noise is dropped there.

### 4.2 Reading a chart

Every chart of a result works the same way, in the cause-finding result and in a set-up result.

**A value.** Hover over a point, a bar or a line with the mouse, or tap it on a phone or a touch
screen: a small box gives its exact value with its unit and what the point is (the pass, the
zone, the time). The same words appear in a line under the chart, so they stay readable when the
box would hide something. A tap that misses a point picks the nearest one within reach. The
numbers are the result's own, rounded as the result states them.

**With the keyboard.** Each chart is one Tab stop. Once the chart has the focus, the arrow keys
go from point to point (Left and Right along a line, Up and Down from one line to the next;
Home and End go to the first and the last point), and the line under the chart says the value of
the point you are on. Escape leaves the chart; the next Tab goes on to what follows it.

**Lines on and off.** Where a chart has more than one line or kind of bar, its key above the
chart is a row of buttons, one per line, each with the mark it stands for. Press one to hide
that line; press it again to show it. A hidden line keeps its button, drawn faded. Lines that
belong together (a response and its linear estimate) go on and off together. Reference lines
(a limit, the band level, the measured range) are grey and are named on the chart or in the key;
they cannot be hidden.

**Pinning a pass.** On a set-up result, select a point of a pass (click, tap, or Enter on the
point with the keyboard) to pin that pass: it is marked in every chart and in the table of
limits ("Pinned: 50 → 30 µm" above each chart that shows it). Select it again, press **Unpin**
or Escape in the table to clear it.

**Across the width.** The charts across the width of the strip (what a flatness roll would show,
the roll surface across the barrel, the rolls stacked up) use the same scale as the strip
drawing above them: both strip edges sit at the same place on the drawing and on every chart.
Pointing at one of them draws a dashed line at that width on the strip drawing and on the other
charts, so you can see what lies at the same place in each.

**Zoom in time.** A chart over time (the coil from threading to the tail, a step test, the
valves over time) has buttons over it: **Zoom in**, **Zoom out** and **Whole coil** (**Whole
time** on a card). Where the result names a crowded start or end, **Start** and **End** show
those few seconds magnified, as the earlier separate start and end panels did; the line under
the buttons says what each shows ("Start: the first 6 s."). When zoomed in, drag
the chart sideways with the mouse to move in time; on a phone the page scrolls as usual and the
buttons do the zooming. The scale of the time axis always says which part is shown.

**Save this chart.** A closed fold under the chart. **Picture (PNG)** and **Drawing (SVG)** save
the chart as it is shown, in the page's colours (the lines you hid stay hidden); **Points (CSV)**
saves its points, one row per point, with the words of the value box. Not every chart offers all
three.

**The chart as a list.** A closed fold under the chart with the same content in words: what it
shows, then one line per point or bar with its value. A screen reader announces the chart by its
one-sentence description, and this list is the chart for anyone who would rather read it.

**On paper.** Printing (or saving the page as PDF) draws each chart as a drawing scaled to the
width of the paper, without the buttons, the value box and the folds. A chart over time is printed whole, and its
Start and End, where it has them, as charts of their own under it, each with its heading. Charts
that appear only on paper (the flatness roll, the valve loop) are drawn
the same way.

**When the chart library is missing.** The charts are drawn by one chart library that comes with
the app; the page loads nothing from the internet. If that file is missing or damaged, the page
says "Charts could not be drawn: the chart library is missing. Reinstall the app." once at the
top of the result, and every chart shows its list ("The chart as a list") open in its place, so
no value is lost. The strip and mill drawings, the shortlist and the table of limits are drawn by
the page itself and still show. A result stored by a much older version of the app may lack a
chart's description; the place of that chart then says so and points to the full report.

### 4.3 The 3D view

A switch **3D view** in the top bar (laptop windows only) shows the mill in 3D. It is off when
the app starts; once turned on it stays on in that browser tab, also over a reload, as the
set-up view does (it is kept with the answers not yet run). Turned off, the page is exactly as
without it. On a computer without WebGL the switch says "3D is not available on this computer."
and the page stays as it is. The 3D library (three.js) is loaded from the app only when the
switch is turned on; nothing is fetched from the internet.

**The model is drawn from your answers, not from a drawing of your mill.** It is a schematic
four-high stand with the strip running from the unwind coil over the entry roll through the
roll gap, past the thickness gauge and the flatness roll, over the exit roll to the rewind coil
with its ironing roll; the spray headers with their nozzles, the rolling oil feed, the housing
with its gap cylinders, and the main drive with the spindles. Sizes come from your answers where
you gave them (work-roll and backup-roll diameters, barrel length, strip width, coil and core
diameters, the number and spacing of the nozzles, the diameters of the rolls outside the stand,
the distances to the gauge and the flatness roll); everything else has typical proportions.
The free strip lengths are drawn between 1.2 and 2.6 m so that the stand stays readable, and
the strip thickness is not to scale. A line on the panel says so every time: "A schematic drawn
from your answers: to scale only where you gave sizes. It is not a simulation of your mill."
Each roll you enter under "rolls the strip turns" (set-up check, with its side and diameter) is
drawn between the entry or exit roll and the coil, with the strip lying on it; how far apart they
stand is typical, not yours.

**Colours.** Each kind of part has its own colour, listed under **Part colours** (press it to fold
the list away): the strip and coils, work rolls, backup rolls, guide rolls, housing and frames,
sprays and oil, the gauge and flatness roll, and the main drive. Orange is used only for the
selected part. The near side of the housing is drawn see-through so that the rolls can be seen.
The colours follow the light or dark setting of the computer.

Hovering a part, or a place below the model, names it on the model, beside the part with a thin line
to it; a selected place shows its drawn size next to the model.

**Questions by place (step 3, "Your mill").** With the switch on, the model sits at the top of
the step (in a window of 1600 pixels or wider: beside the questions, where it stays in view while
you scroll) with the places of the mill listed below it (Unwind reel and coil, Entry rolls, Work
rolls, Backup rolls, Stand and housing, Roll gap and gap cylinders, Spray header and nozzles,
Rolling oil, Thickness gauge, Flatness roll, Exit rolls, Ironing roll, Rewind reel and coil,
Main drive and spindles, The strip, and "Not on the mill" for model settings). Select a part on
the model or a place in the list: its question groups open in the form, are marked at
their left edge, and are listed beside the model, and **the form goes to the first of them**, which
lights up for a moment; each item of the list leads to its group. The keyboard focus stays where it
was. Selecting the same place again clears it and leaves the form where it is; pointing at a place
never moves the form. In a window narrower than 1600 pixels the model stays at the top of the window
above the questions (its list of part colours scrolls away), so that both are in sight. In a window
less than 640 pixels high there is no room for both: the model scrolls with the page, the form is not
moved, and the list beside the model leads to the questions. A place marked with an amber "!" has key values still at the typical ones. **It works the other way round
too:** click or tab into a question, or onto the title of a group, and its part is lit, its place
marked in the list and named beside the model; "Not on the mill" for a question that has no part. The
form does not move and what you type is not touched. The form itself is unchanged: the
answers are typed there as before. Which group belongs to which place is one table of the plain
layer (`band_plain.MILL_GROUP_PLACES` and `MILL_QUESTION_PLACES`).

**While you answer (steps 1 and 2).** With the switch on, "What do you see?" and "What are you
rolling?" have a small picture of the mill above the questions; it stays at the top of the window
while you answer (in a window at least 640 pixels high), and **Hide the picture** folds it to one
line, which is remembered in that browser tab. In a window of 1600 pixels or wider it stands beside
the questions and is always open. The picture shows what you entered; nothing is computed yet, and the
panel says so. The question you are in, or point at, lights its place on the mill in orange with its
name; a question that has no place there (the product, for example) lights nothing and marks "Not on
the mill". Beside its title are the places this step asks about: select one, or a part in the picture,
and the form goes to its first question, as in step 3. For a part this step asks nothing about the
panel says so and the form stays where it is.

- Step 1 draws what you see on the strip after the roll gap: bands at the places you entered (wider
  than to scale), three stripes when you gave only the direction, marks across, at an angle or
  V-shaped at the spacing you entered (without a spacing the panel says that the distance drawn
  means nothing yet), on both faces if you said so, holes, or the edges with the fault. For the kinds
  added later: dark rings on the rewind coil (a badly wound coil), short strokes along the strip,
  across it or at an angle, or one long line (scratches), dark marks, stripes or one line (spots, dirt
  or stains; bright spots are drawn dark too, so that they are seen), a few folds along, across or at an
  angle, or parted in two (wrinkles, and a split along a fold). For **laps that stick before annealing**
  the coil after the mill is marked: dark rings, or, once you say where they stick, bars over the
  whole width, one lane, both edges or patches. A pattern on the coil end is only marked on the coil,
  and nothing is drawn for a bow of the strip (camber), sheets that stay together in a pack,
  thickness that varies, the matt side of doubled foil and faults after annealing; the panel says why.
  When a line you cannot feel sends you on ("Go to the band questions"), the picture and the places
  change to those of the bands.
- Step 2 draws the strip width and the coils to scale as you type them, with the tensions, the
  speed and the reduction as small labels. The panel names the product and the alloy and gives the
  thickness, which is too thin to draw.

The switch is on the front page too: turned on there, a kind of fault chosen on the front page opens
step 1 with its drawing.

Which question belongs to which place is one table (`band_plain.MILL_STEP_QUESTION_PLACES`; for "What
the product must meet", asked in step 2 of a set-up check, `MILL_TARGET_QUESTION_PLACES`).

**While a run is computed.** With the switch on, the waiting view also lists the steps the tool works
through, with the one it is in now, and after two and a half seconds shows the mill running with the
parts of that step in orange and one line on what is worked out. The step shown is the one the
calculation has really reached; there is no pass number and no share done, because the passes of a
route are computed several at a time and are not counted. Nothing in the picture is a result: no value,
no band, no colour by a limit, and the motion is only illustrative. A run that the last one of its kind
finished in less than four and a half seconds shows no picture, so that nothing flashes by. With
"reduce motion" set on the computer the mill stands still with its parts lit. The buttons stay where
they are, and with the switch off the waiting view is as before. Which step belongs to which places is
one table (`band_plain.MILL_STAGES`).

**On the mill (the result of Find causes).** A band result gets the card "On the mill" after the
headline: the same model with the part where the selected cause sits highlighted in orange
(the best-fitting cause until you select another one in the shortlist; selecting another bar
moves the highlight), the weak or blocked nozzles marked for a nozzle cause, and the bands you
saw drawn on the strip after the roll gap and on the rewind coil at their places across the
width (the positions of "Where across the width"), each with its distance from the strip edge
nearest nozzle 1 in mm. The bands are drawn wider than to scale so that they can be seen. The card
stays in view under the bar at the top while you read the shortlist, and names the cause it shows;
in a window of 1600 pixels or wider it stands beside the shortlist. The rolls, coils and strip move gently; the
motion is only illustrative. **Pause** stops it; with "reduce motion" set on the computer it
starts paused. Which cause points at which part is one table (`band_plain.MILL_CAUSE_PLACES`),
not a computed location. The report, the print and the other cards stay as they are.

The result of **the other ten kinds of fault** (holes, edge faults, a badly wound coil and so on) has
the same card. Its causes are published rules, so there is no model behind the place either: the
table is `band_plain.MILL_FAULT_CAUSE_PLACES`, and the panel says that the place is our reading. Click the
name of a cause in the shortlist to see its place; what happens at the slitter, the doubler or in the
furnace is "Not on the mill". The fault is drawn as in step 1. Holes are drawn on the strip after the roll gap, and for edge faults the strip edges are drawn
dark, wider than to scale (one or both, as you said). **Mark spacing** can be chosen for holes, for
scratches, for bright spots and for thickness that varies when the spacing you entered fits one turn
of a roll. Selecting a cause marks its row; it opens no "More about this cause".

**Computed values** can be chosen for the kinds with a "Computed:" line that names one: the pressure
between the laps on the rewind coil, at the core and in the middle (laps that stick, bright spots), the
most air that can lie between the laps (laps that stick), and how the thickness after the pass answers
to the entry thickness, the hardness, the tension, the speed and the oil (thickness that varies). The
last ones stand in the list and as a plate at the gauge, with no arrow: a ratio has no direction. They
are the numbers of the "Computed:" lines, no others; none is a limit. Outside the gauges the
published coil data covers, the list says so.

**On the mill (the result of Check a set-up).** The set-up result gets the same card after its
headline, in view while the table is read (beside it in a window of 1600 pixels or wider). **Pass**
chooses the pass shown; it is the pass of "Pass by pass" and the other way round. Each part has the
colour of its closest limit on that pass, with the table's own colours and marks: red for outside
the limit, amber for within with less than 10 % left, striped amber for "depends on the estimate"
(each also with its own mark), green for within, dark grey for a row that only says what the
model gives, light grey where nothing was assessed. A part takes the status of its worst
row; the entry side of the strip and the rolls outside the stand have no row and stay grey.
**Colours** switches to the colours of the parts and back. Select a part, on the model or in the
list beside it, to see its rows with their values and limits; each leads to its row in the table, and
a row clicked or reached with Tab in the table lights its part. The colours are margins from a
screening model against published or entered limits, or limits the tool computes itself; they are
not a verdict on the product. The strip break indicators, the output and drive energy, the surface for
coating and the final anneal are not limits: they colour no part.

| Part | Rows of the check |
|---|---|
| Stand and housing | roll force, chatter marks |
| Roll gap and gap cylinders | roll force, herringbone, skidding |
| Work rolls | roll and strip speed, bending range, work rolls touching, roll holes, roughness, roll marks, rolling stripes, grooves, pick-up |
| Main drive and spindles | torque, drive power |
| Unwind reel, rewind reel | the tension of each reel; on the rewind also coil build, telescoping, ridges, coil-locked gauge marks, softening in the coil |
| The strip (exit side) | flatness, profile, strip-edge tension, strength, troughs and creases, edge waves, pinholes and the other marks of the strip |
| Thickness gauge | thickness, thickness at a speed change |
| Spray header | heat stripes |
| Rolling oil | flash point, oil left on the surface |
| Not on the mill | the roll-gap model's range, and what is set after rolling (slitting, heating, forming, sealing) |

The table is `band_plain.MILL_ROW_PLACES`; the order of the statuses is `MILL_ROW_KINDS`.

**The coil played.** When the result has "Along the coil", a slider under the model follows the coil
from threading to the tail; **Play** runs it in about 25 seconds, whatever its real length. Time is
compressed, and the start and the end less than the run, so that they can be followed. The unwind
coil shrinks and the rewind coil grows to the sizes of the result, the rolls and coils turn in
proportion to the strip speed, and the panel gives the phase, the time, the speed, both diameters and
the rows of "Along the coil" that apply at that moment. A line on the chart "The coil: speed
against time" moves with the slider; click the chart to move the slider. Nothing plays by itself. The
colours of the parts stay those of the pass at its set speed. A result stored by an earlier version
has no coil sizes: the card says so and shows no slider; run the check again to play it.

**Show: what the model computed, drawn on the mill.** The card "On the mill" of both ways in has the
control **Show**: one thing at a time, or **None** (the start). Each one draws numbers the result
holds on the part they belong to, and moves the view to where it is seen best unless you have turned
the model yourself. A key on the picture and the panel beside it state the scale. A choice this
result has no numbers for has a dashed edge; click it (or point at it) for the reason.

| Show | Way in | What is drawn | Scale | When it can be chosen |
|---|---|---|---|---|
| Computed values | both | the values of the pass as arrows and small plates where they act, with a list beside the picture (see below) | the longest arrow of each kind is named above the picture | the run computed any of them (a result of the app does) |
| Spray and roll heat | Find causes | colour along both work rolls: how much hotter the roll surface is than with every nozzle working (without a stripe: than the coolant); weak nozzles with the share they spray; the backup rolls see-through meanwhile | colour, from 0 to the largest rise in K | the run computed the temperature across the roll |
| Band at the exit | Find causes | the model's flatness across the width on the exit strip: higher and one colour where it is loose, lower and the other where it is tight; two dark lines enclose each band you saw | "10 I-units drawn N mm high" | the run computed the flatness across the width and it is not a straight line |
| Mark spacing | Find causes | marks across the exit strip at the spacing of the turning part that fits, moving with the strip, and that part in orange; for a roll also its own marks round it; the panel names the part in plain words first, then the model's own name for it | to scale along the strip, with "every Nth mark drawn" when they lie close; "not to scale" when they lie too far apart to be drawn | the spacing you entered fits the best-fitting vibration cause and it is a roll, a gear or bearing, or a coil; for holes, scratches, bright spots and thickness that varies, one turn of a roll. When it fits only on the range the model gives, the marks are drawn at the spacing you entered and the range is given in words |
| Flatness waves | Check a set-up | the flatness across the width by the roll model as waves where the strip is loose ("loose edges", "loose centre"); the estimate with the larger waves is drawn, the other is given in words | "100 I-units drawn N mm high"; the length of the waves is only for the drawing | the pass under study (the result has no shape across the width for the other passes) |
| Chatter | Check a set-up | the upper and the lower rolls moving apart and together, with the row's own speed, limit, margin and frequency | "drawn about N times slower and much larger": the model gives no size of the shake | the chatter row of the pass is outside, close to its limit or depends on the estimate |

These are numbers of the screening model, not measured on your mill. With "reduce motion" set on
the computer the rolls do not shake: the stand is outlined, and the panel gives the same numbers.
A result stored by an earlier version has nothing to show here until it is run again.

Three fixed views: **Whole line** (the first one), **The stand** and **From above** (the strip runs
left to right, the edge nearest nozzle 1 at the top). Drag the model to turn it; **+** and **−**
zoom, and so does the wheel once you have clicked the model (before that the wheel scrolls the
page); **Reset view** goes back to the first view. The view moves smoothly from one to the next,
or at once with "reduce motion" set on the computer. With the keyboard: Tab to the model, the arrow keys turn it, + and − zoom, 0 resets;
the places below the model are buttons.

**Computed values: is each one the right way round, in the right place and of a sensible size?**
Choose "Computed values" under "Show". The mill turns pale, and at once you see the values that give
the pass its direction:

- **Roll force**, purple: two arrows from the roll gap, up and down. The strip pushes the rolls apart.
- **Entry and exit tension**, blue: both pull the strip away from the roll gap, given in kN and MPa.
- **Speeds**, green, below the strip: the strip in, the roll surface and the strip out. The last two
  start at one line, so the longer one is the faster one. Between their tips stands the **forward
  slip**. Where the roll-gap model marks the slip as not reliable, it is pale and says so.

The others are drawn when you select them in the list: roll torque (round each work roll, the way it turns),
drive power, contact length (much longer than to scale), reduction (the thickness before and after
as two bars), the strip and roll temperature, the pressure between the laps (at the core, the
middle and the outside of the rewind coil) and the vibration of the stand. Select a line and its
arrow turns orange; click an arrow or a plate and its line opens, with what to look for. With the
keyboard: Tab to the list, Enter selects.

- **Lengths.** Compare arrows of one kind only, for example the roll force of two passes. A force arrow
  says nothing against a tension arrow. The line above the picture names the longest of each kind.
- **Directions** are fixed by a table. A value below zero turns its arrow round.
- **Hints** stand first in the list when a value looks odd, for example "Forward slip is negative: the
  strip leaves slower than the roll." "Why it is marked" gives the reason. A hint is this view's own;
  it is not a limit and changes no result.
- **Not computed for this pass** lists what is missing, and why. The app invents nothing. On a set-up result the
  roll temperature, the coil and the vibration are computed for the pass under study only.
- **Several passes.** The arrows change with the pass. **Play the route** shows the passes one after the other;
  a click or a key stops it. With "reduce motion" set, the button is **Next pass**.

A value that looks right can still be wrong: the picture checks direction and size, not how exact a
value is. See L-APP-54 in [limitations.md](limitations.md).

**Not yet in the 3D view:** a window of 860 pixels or narrower, as on a phone; the machines after the mill (doubler,
slitter, furnace); the shape of a badly wound coil (steps, a tower, a collapse); the change in thickness
along the strip; the flatness waves of the passes other than the one under study; and the picture in the
report or the print.

See L-APP-53 in [limitations.md](limitations.md).

## 5. Quick and detailed runs

**Quick** is the default. It leaves out up to eight things; most of them apply only when the case
carries the input they need, so a result lists only those that applied to this run ("What the
quick run left out (5)" means five of the eight applied):

- the heat-share and spray-coefficient sensitivity table;
- the fine roll-temperature grid: it uses 20 mm cells, 6 radial cells and a 5 s step instead of
  5 mm, 16 and 1 s (only when the case does not set its own grid);
- the fine roll-gap grid: 128 cells instead of 256 (foil roll-gap models keep at least 200);
- the friction stripe estimate per pass, when the case carries it (the battery-foil example
  does). The friction card then says the quick run left it out and offers "Run in detail". When
  you entered friction stripes yourself it is kept: the tool works out your stripes only
  together with the per-pass table. Leaving it out changes no score, standing or other value;
- the wavelength search for waves, when you switched it on (it is set back to the standard
  result; the waves card offers "Run in detail");
- the effects of a hot stripe on the oil and the metal, when the case describes them: they need
  the fine roll-temperature grid, so the quick run cannot assess them (the card offers "Run in
  detail").
- the fine roll-model slices: 40 mm across the strip body and 20 mm at the strip edges and
  beyond them instead of 20 and 10 mm (only with the roll drawings, and when the case does not set
  its own slices); on the mill-data example the crown moves by under 1 % and the kiss force by
  about 8 %, so read the detailed run for those digits;
- the sensitivity run of a set-up check on passes other than the last checked pass (only when a
  case file asks for every pass; the app itself offers the last checked pass, section 11.4).
The flatness loop and the zone step test run on the quick grid. Quick runs, measured one at a
time on the development machine (seconds; each case measured twice, the two values given):
typical foil mill 5.8 / 6.3, sheet mill 10.8 / 11.3, battery-foil example (with its loop and step
test) 16.2 / 16.1, lengthwise example 19.8 / 20.3, thin-gauge example 9.1 / 8.7, bearing example
4.7 / 4.3, typical spray header example 15.2 / 15.3; the battery-foil example with every add-on
group of the first release answered takes about 21 s. Measured again after the mill's data sheet
and the roll drawings were added to the app (the engine alone, without the page): typical foil
mill 5.5 / 5.3, sheet mill 11.3 / 10.3, battery-foil example 15.4 / 14.9, lengthwise example
18.7 / 17.6, thin-gauge example 8.0 / 7.9, bearing example 3.4 / 4.1, typical spray header
example 13.7 / 12.9; the mill-data example takes 13.4 s quick and 34 s in detail.

**Detailed** runs the case as entered with the engine's own settings. Every result says which
kind produced it and what quick left out, and offers "Run in detail".

No automatic test compares quick and detailed runs; the tests check only that leaving out the
friction stripe estimate changes nothing else (on the battery-foil example's pass). The
comparison was made by hand: when the app was built, on four of the demos and two plant dry-run
cases (the table below), and again on 2026-11-23 on all six worked examples (battery foil,
lengthwise bands, thin-gauge chatter, bearing order, typical spray header, mill data). Each time
the quick runs gave the same scores, standings and ranks (and the same best-fitting causes) as the
detailed runs. Measured one run at a time on the development machine (seconds), when the app was
built:

| Case | Quick | Detailed |
|---|---|---|
| battery-foil demo | 13.2 | 67.3 |
| lengthwise-bands demo | 20.0 | 47.7 |
| thin-gauge chatter demo | 8.8 | 16.6 |
| bearing-order demo | 4.6 | 8.4 |
| plant dry run, 18 µm final pass | 9.6 | 13.4 |
| plant dry run, 12 µm thinnest pass | 5.3 | 9.2 |

The battery-foil demo asks for the full sensitivity table, which is most of its detailed time.

## 6. The trust level

The trust level is a rule, not a statistic. It starts at **fair** and takes the lowest of these
limits:

- **Low** when the inputs are a worked example's or typical values, when any key mill value is left at the
  typical value or the mill values are not marked as your own, when fewer than half of the
  "ask first" observations are answered or the direction of the marks is not given, when no cause
  leads, when the roll-gap model could not compute the pass or its result is not credible, or
  when part of the screening could not be computed.
- **Moderate** when half to four fifths of the "ask first" observations are answered, when causes
  tie for the lead or the leader is less than 3 points ahead of the next cause of the same kind,
  or when the experimental foil roll-gap model, an extended roll-gap range, closed-gap rolling or
  a literature alloy suggestion is involved.

It is never higher than fair, because nothing in the tool has been compared with plant data.
**Low is the normal level** until your own mill values and more observations are entered; "Why not
higher?" lists the reasons for this case.

## 7. Where runs are kept

Every run gets a folder under the runs folder, named by a random 32-character id. The runs
folder is `band-app-runs` for the launchers, the one named by `--runs-dir` for the Python
command, and `%LOCALAPPDATA%\PhysicRoll\runs` for the installed app on Windows (its log is
in `%LOCALAPPDATA%\PhysicRoll\logs`; both under `Band Screening` for a person who used 0.3.0rc1,
section 1; "Previous runs" has the buttons "Open the runs folder"
and "Open the log folder"; uninstalling the app keeps both):

| File | What it is |
|---|---|
| `answers.json` | the answers as entered (with the starting point and the kind of run) |
| `case.json` | the band case the answers make (`physicroll.band_case.v2`); it opens with `python -m physicroll.band_cli case.json --out DIR` or in the app |
| `result.json` | the engine's full result |
| `report.html` | the full engineering report; its first page shows the date of the run and the version from `meta.json` |
| `summary.json` | the plain-language summary the page draws from (missing when it could not be built; `meta.json` then says why) |
| `meta.json` | when it was made, its status, the kind of run, the run it came from (for updates and what-ifs), the engine version and the time it took (the expected time of the next run of the same kind comes from it) |

When the app starts it lists the runs already in the folder and skips any it cannot read. A run
that was still waiting or running when the app was closed is marked as interrupted.

**"Previous runs"** lists the newest 100 runs, newest first. With more, its first line says so,
for example "100 of 340 runs shown; the others are in the runs folder": the older runs are not
deleted, they are only not listed (register L-APP-19).

**Deleting a run.** Each run in "Previous runs" that has finished (done, failed, cancelled or
interrupted) has a "Delete" button beside it, and a result has "Delete this run" under "Take it
with you". The page first asks, on the page itself: "Delete the run "…"? Its folder is removed
from this computer. This cannot be undone." "Keep it" (or Escape) keeps it; "Delete the run"
removes that run's folder from the runs folder, and the list says "Deleted the run "…"." There
is no undo (L-APP-20): keep a copy of the folder, or download the case file and the result,
first if you may need it again. One run is deleted at a time. A run that is waiting or running
has no delete button and the app refuses to delete it; cancel a waiting run first, or let a
running one finish. Runs made from a deleted run (an update, a what-if, the second step of a
set-up check) stay: "Previous runs" says "Made from a deleted run" under them and their result
says "Made from a run that was deleted since" where the button back to it was. A page that still
shows a deleted run (in another tab or window) says "This run is no longer here" when you next
act on it. You can still delete a folder by hand while the app is stopped.

A run made without a name is listed by what it is: "Causes: holes, 12 µm, 22 Dec 2026 13:42" or
"Set-up check, household foil, 14 µm, 22 Dec 2026 13:42" (issue 100). The name is worked out when
the list is shown; the stored files keep theirs, and a run you named keeps its name.

## 8. Safeguards

- **Only this computer.** The app listens on 127.0.0.1 only and refuses any request whose address
  is not `127.0.0.1:<port>` or `localhost:<port>`.
- **A session token.** Every page load carries a random token; every request that reads or changes
  data must present it, so another web page open in your browser cannot use the app.
- **Nothing leaves the computer.** The page loads no external files, fonts or scripts, sends
  nothing anywhere else and is served with a strict content security policy.
- **Nothing the browser sends is used as a file path.** Runs are addressed by ids the app makes
  itself; an opened case file is read as JSON, checked by the engine's own validation and never
  written under a name from the browser. Request bodies are limited to 1 MiB and must be JSON; a larger file gets a plain "too large" message (the page itself refuses a case file above 900 KiB before sending it).
- The engineering report is served under a stricter policy (no scripts at all).
- **Deleting a run** goes through the same checks (address, token, JSON only); the run is named
  only by its id, so nothing outside the runs folder can be removed. The app's icon
  (`/favicon.ico`) is served without the token, like the page itself, its script and its style.
- **The set-up view of a run and a comparison of two runs** (`POST /api/runs/<id>/view` with
  `{"setup_view": "pass" | "route" | "both"}`, `POST /api/compare` with `{"runs": [id, id]}`)
  go through the same checks; runs are named only by their ids, any other value or key is
  refused, and nothing is run: the view is written into that run's `meta.json` (`view_pref`).
- **A page error report** (`POST /api/client-error`) goes through the same checks, is at most
  4 KiB, takes only the error's own words and where it happened (an unknown key is refused, so
  an answer cannot be sent in it), and stays on this computer: in the app's log or its window.
- **The installed app's own routes** exist only in the installed app (desktop mode); the Python
  command answers them "unknown": "Quit the app" (`POST /api/quit`), the page's heartbeat every
  30 s (`POST /api/alive`) and "Open the runs folder" / "Open the log folder"
  (`POST /api/open-folder`). Each goes through the same checks (address, origin, token, JSON
  only). The folder is named by one word, `{"which": "runs"}` or `{"which": "logs"}`; the app
  opens its own folder for it, and any other body is refused: no path comes from the page.
- **A data sheet is data** (`POST /api/sheet/make`, `POST /api/sheet/read`; the same checks:
  address, origin, token, JSON only; the file travels in base64 inside the JSON body, never with
  its name). Nothing in a sheet is evaluated: a formula is not read and its stored result is
  ignored; a workbook with macros (.xlsm) is read for its cell values only, its macro part is
  never opened or run, and the review says so; external links and any part the reader does
  not need are never opened; every part is refused if it holds a document type declaration
  (`<!DOCTYPE`), before it is parsed. A workbook is refused above 50 parts, above 20 MB unpacked
  in all, above 5 MB for one part, or when a part expands more than a hundredfold; at most 3 000
  rows and 500 characters a cell are read. A JSON sheet above 700 KiB or nested deeper than six
  levels is refused. Nothing is written to disk. The installed app's log says that a sheet was
  made or read, its form, its size and the counts by status; never a value. The sheet holds no
  name of a person, a plant or a mill beyond your own "Name of this case".

## 9. What it cannot tell you

- It screens; it does not find "the cause". The shortlist ranks how well each candidate fits what
  you entered, with evidence weights that are engineering judgement.
- It models one stand of a four-high mill. Multi-stand effects are not modelled.
- At foil gauge the work rolls may touch beside the strip (closed-gap rolling); the shortlist
  does not use it. Only the roll model of "Roll drawings and grinding" shows the touching, beside
  the shortlist; the rest of the tool assumes an open gap.
- Nothing in the tool has been compared with plant data. The typical mills, the worked examples
  and the product values are synthetic or literature values.
- The one-page summary has no drawings, and it shows at most 8 causes or 9 passes, 5 checks and
  26 answers; it counts the rest, which is in the report. The browser's own print command prints
  the whole result page, which takes one to fourteen pages.
- The guide `docs/band-diagnosis.md` (section 14) lists the model limitations in full; the
  register `docs/limitations.md` collects every limitation, exception, analyst choice, recorded
  discrepancy and flag of the tool in one place.

## 10. Troubleshooting

- **"Python 3.10 or newer was not found."** Install Python 3.10 or newer (on Windows from
  python.org, ticking "Add python.exe to PATH"), then start the launcher again.
- **The browser did not open.** Copy the address the window prints (`http://127.0.0.1:.../`) into
  your browser. On a computer without a desktop browser start with `--no-browser`.
- **"Port ... is already in use."** Another band app (or another program) uses that port. Start
  without `--port` to let the app pick a free one, or choose another port.
- **The page says the app does not answer.** A bar under the top of the page says "The app does
  not answer. Trying again…", and a run you are waiting for says the same and keeps its waiting
  view; the mark on "Previous runs" reads "not answering". The page asks again after 1, 2, 4 and
  8 seconds and then every 15 seconds, for as long as it is open, and goes on by itself when the
  app answers: a run that was still going shows its result, a run the app was closed during shows
  as interrupted. If you closed the app, start it again; your answers stay on the page and your
  runs are in the runs folder. A request that gets no answer in time counts the same: 20 seconds
  for a check or a start (a start sent again is started only once), 15 seconds for each look at
  a run, 60 seconds for the questions the page reads when it opens.
- **"The app was restarted. Reloading this page…"** The app was started again while the page was
  open: the page keeps the answers you had not run yet, reloads itself once and carries on. If it
  happens again at once, it asks you to reload the page with a button. After a restart on
  another port (the Python command without `--port` picks a free one) the old tab cannot reach
  the app: open the address the app shows.
- **"Part of this page failed to draw. Your answers and runs are safe. Reload the page."** A
  script error the page did not expect. Press "Reload the page": the answers you had not run yet
  come back after the reload, and your runs are in the runs folder. The page sends the error's
  own words and where it happened (never your answers) to the app, which writes them to its log
  (the installed app) or to the window it was started from, so the error can be fixed (at most
  20 a minute and 200 per start of the app are written). A single card that fails shows a
  small card in its place instead (section 4).
- **"The run list could not be read."** "Previous runs" could not get the list (the app did not
  answer): press "Try again", or wait until the bar says the app answers again.
- **No worked examples are offered.** The app was started from an installed wheel; the examples
  come with the source folder (`scenarios/`).
- **"Charts could not be drawn: the chart library is missing. Reinstall the app."** The file of
  the chart library that comes with the app is missing or damaged. Every chart then shows its
  values as a list in its place, so nothing is lost (section 4.2). Install the app again (the
  installed app), or take a fresh copy of the source folder or the wheel. Your runs are not
  touched.
- **"This result cannot be shown on this page."** The run was stored by another version of the
  app, and this version cannot read its picture page (register L-APP-21). The page offers the
  full engineering report, the result and the case file of that run. Open the run in the version
  that made it, or open its case file under "Start from" and run it again.
- **A run takes long.** Detailed runs can take a few minutes; use the quick run first. A run that
  has started cannot be stopped from the page: the engine runs inside the app, partly in helper
  processes, and has no safe point at which it could be ended without leaving those processes
  or a half-written run behind. To end one, stop the app (Ctrl-C or close its window; in the
  installed app "Quit the app"): the run is then listed as "interrupted" when the app starts
  again, and nothing else is lost.
- **"Windows protected your PC"** (the installed app). The installer is not signed yet (register
  L-APP-16): choose "More info", then "Run anyway", or ask your IT department to allow it. A
  company policy may block it altogether; then IT has to allow it.
- **Where are the logs?** The installed app writes its log to `%LOCALAPPDATA%\Band
  Screening\logs\band-app.log` (five older files of 1 MB are kept beside it, and `crash.log`
  for a hard crash). "Open the log folder" in "Previous runs", and on an error view that says
  "The details are in the app's log", opens that folder. Nothing in it is sent anywhere; send it
  yourself with a question if you want. The Python command writes its messages to the window it
  was started from.
- **The app is already running** (the installed app). Starting it again opens a window on the
  app already running. If nothing opens, the running app did not answer within 15 seconds; its
  log says "does not answer". Wait a minute and start it again; if that does not help, end
  "PhysicRoll" (`BandScreening.exe`) in the Task Manager and start it again (a run it was
  computing is then listed
  as interrupted). The installer, too, asks you to quit the app before it updates or removes it.
- **"This part could not be drawn: ... The reason is in the app's log."** One part of the result
  could not be worked out (issue 100); the rest of the page and of the report is drawn as usual.
- **The answers came back after a reload, or did not.** Answers not yet run are kept for the
  browser tab only; a closed tab, another browser, or session storage switched off starts empty.
  The app's address carries its port, so after the app was restarted on another port the earlier
  tab's answers are not offered either.

## 11. Checking a set-up

The second card of the first screen. The question it answers: for this product, these passes
and this mill, how close does each published or entered limit come, pass by pass, in a screening
model? The answer is a margin per limit with a status in words, never a verdict: every result
page says "A margin from a screening model against an entered or published limit; not a verdict
on the product." where it can be read without opening anything. The engine part is described in
`docs/band-diagnosis.md`, section 3.14; the report shows the same part, with its own sentence "A
margin from a screening model compared with a literature limit; not a verdict on the product."
(also under "More about this result").

### 11.1 The two steps

The set-up path has two steps, the existing ones with the same questions:

- **What are you rolling?** The route comes first ("The passes of the route, in rolling order";
  the last one makes the product; each pass is checked as its own case), then the product, now
  required ("Choose the product: the limits come from it"), then the pass under study (the pass
  the tool computes in full; "Study this pass" in its route row copies a pass there, and the row
  the model takes as the pass under study is marked), alloy and temper, "More details" as on the
  other path (whether the last pass is doubled stays there, under Material, where the check's own
  sentence points), and at the end one more group: **What the product must meet**, folded, one
  line saying whether it is filled in. Its questions, each "Don't know"
  until answered: the thickness tolerance class on the order (a list of the classes the
  catalogue gives for the chosen product: the standard and class with the tolerance and the
  gauges it applies to; where it was read stays in the report; "Don't know" compares with the ordinary class of the standard where the catalogue knows one, as for battery foil, and otherwise with the tightest class that applies; a tighter class reads "not ordered"), your
  own thickness tolerance (plus or minus, % of gauge; read as a local limit, the roll model's
  edge drop added), the flatness limit on the order (I-units) and how it is measured, the pinhole
  standard and grade (the coil group's own two questions, shown here on this path only), the
  length of a weighed piece, and six disturbance sizes along the coil (hardness, friction, entry
  and exit tension, the speed change at the head and tail, the stock gauge; the help of the
  hardness and the stock gauge names the published typical size the tool uses without your
  value, 2 % and 5 %, the others say the tool needs your value). At its end, under "The stock and
  its edge trim": the flatness of the stock (I-units), its crown or wedge (% of thickness), the
  edge trim per side (mm) and the thickness when the edge was last trimmed (mm), read only by the
  strip break indicators (section 11.3). Last, under "Between two coils": the handling time between
  coils (min), read only by the output (section 11.3). For the products of the next two parts
  "Work-roll roughness Rq in the last pass" (µm) follows, read only by those parts and never filled
  in from a starting point. For battery collector foil "Before coating" follows: "Corona treatment
  at the slitter?" (yes / no) and "Days between rolling and coating". For a product annealed after
  the last pass (temper O or an H2 temper such as H22 or H24 entered, or, with no temper entered, a
  product whose every temper in the catalogue is one of these) "Final anneal" follows: the oil's end
  of distillation (°C), the anneal temperature (°C) and the anneal time (h, read for a soft temper
  only). Any other product is asked none of them; an answer given before the product or temper was
  changed is kept and not used.
- **Your mill**, as on the other path (the pinhole standard and grade are not repeated in the coil
  group on this path), with three folds of its own before "Add what else you have" (section
  11.6).

On a phone the route (and every other list question, on both paths) is one block per entry: the
pass name on top with its "Study this pass" (or "Use as the pass") control and "Remove", the
numbers as labelled fields in two columns.

The starting points on this path are the two typical mills, a case file and five worked
examples, in this order: **checking the battery-foil route** (the mill-data example's route S1
to F2, scenario `band_diagnosis_setup_check.json`), **following the battery-foil pass along its
coil** (section 11.6), **the battery-foil route from logged roll forces** (section 11.7),
**proposing passes for battery foil, and comparing them with the plant's** (section 11.8) and
**the battery-foil mill as it is** (section 11.11). The first of them opens by running: its table
takes about 18 s quick on the development machine (measured through the app; about 37 s in detail, measured on
the engine).

**Check the set-up** runs the engine's set-up path (`diagnose(case, path='setup')`) on the case;
the sensitivity run is left out of this run whatever the case says (section 11.4). A case file or
starting point that asks for the sensitivity run says so in one line when it is opened; on the
cause-finding path the run is left out as well, and the line says that it is offered on the
set-up path.

### 11.2 The result: the top of the page

The product, a product-scope sentence and a doubled-pass sentence when they apply, the statement
above, then one short sentence in bold: the margin closest to an entered or published limit on
the last checked pass, at most 20 words (on the worked example "F2 (30 → 18 µm): thickness 3.76
to 6.64 % against at most 3 %: outside."), with its conditions on a small line below ("at a held
gap position, no gauge control credited"); the full sentence is in the report and in the
table's row. Then the closest over the whole route when it lies on another pass, the route as
one line ("5 passes checked, 2 left out"; open it for the passes, those left out, whether the
last pass is doubled and the rule the route follows), one line per checked pass with its
closest margin (a link to that pass's table; outside a limit with the share of the limit, "(over
100 % of the limit)" past 100 %, where the report gives none), "What the marks mean" (the six status marks,
closed), and the kind of run with "Run in detail". Passes are named by their gauges in µm
("S1, 260 → 135 µm") on both result pages. The second step is offered in one line ("Takes
roughly 58 s to 3 minutes. Shows which settings move the closest limits and how far each can
go."), with the counts behind "How it is computed"; the box "Two ends, each an assumption of
the tool." is shown once, on the first card that needs it, and later cards point back to it.

**The last pass and "rolled doubled?" (issue 100).** The figures of the last pass are
worked out for one sheet, so none is compared with a limit until you say whether the pass is
rolled doubled. While the question is unanswered the form says "Say
whether the last pass is rolled doubled: without it the last pass is not checked.", a link to the
question; a run made without the answer says first that the last pass is not checked.

**A pass the roll-gap model cannot work out.** It reads "not calculated" in the headline, the
summary and the table, and has no closest limit: its roll force, slip and thickness are not
checked. Only the rows that need no roll-gap result are shown.

### 11.3 How close each limit is: pass by pass, the whole route, or both

**Show the set-up result.** In the bar at the foot of both set-up steps, beside "Quick" and
"Detailed": **Pass by pass**, **The whole route (all passes)** or **Both** (the default). It is a
display choice only: it changes nothing the tool computes, the case, the run or the report
(L-APP-25); it is not a question of the case and is never in a data sheet. It is kept with your
unsent answers and goes with the run; the same three choices sit at the top of the card on the
result ("Show"), and a change there redraws the card at once and is remembered for that run
(nothing is run again). A run stored before this choice existed opens as "Both"; a run whose
result has no whole-route table (made by an older version) opens pass by pass, without the choice.

- **The whole route**: one table, the checks as rows (grouped as in the pass table), the passes
  as columns, each column head with the pass's gauges and its counts; each cell the status mark
  and the margin bar of that check on that pass (its tooltip is the row's; the cells are one Tab
  stop, the arrow keys go from cell to cell); a dash where the pass has no such check. Select a
  column head to pin that pass: its column is marked, its tab opens below, and the pass is marked
  in every chart that shows passes (section 4.2); "Unpin" or Escape clears it. Choosing a pass tab pins that pass too. With
  "The whole route" alone, the pinned pass's rows open in a fold under the table, followed by the
  route's own rows. On a phone the whole route is one block per check with the passes as a row
  of marks; a mark opens that pass's line.
- **Both**: the whole route first, "Pass by pass" under it; on a phone two tabs, "The whole route"
  and "Pass by pass", with the pin shared between them.
- **Pass by pass**: the card described here, as it was.

One pass at a time, on desktop and phone alike: a row of buttons, one per checked pass in rolling
order, each with the number of its rows within, close to and outside a limit (the last checked
pass is open first). The buttons are tabs: the arrow keys (Home, End) go to the next pass, and
each button's tooltip and the name a screen reader hears give its counts in words, "S2: 7
within, 1 close, 3 outside". For the pass: its closest margin in one sentence, then one line per check
that has a margin (or a value to show beside a limit that does not apply), grouped "What the product must meet", "The pass and the mill" and "Marks and
defects on the strip": the status (word, mark and colour from the same status, the words of the
report, in one word), the short name, a bar and the value against the limit with where the limit
comes from (entered, typical, published, computed, tool threshold; "our reading" for the herringbone band), in at most 18 words; a tag of at
most 8 words where it changes how the row is read (a thickness row: "gap position held, no gauge control").
The full name and status, the margin and the condition are under "details". Two rows say what the
model gives and carry a neutral mark, "not judged", counted apart from "outside": "Work rolls outside
the strip" reads "touching" or "clear" (at foil gauges touching is how thin foil is rolled; above 200 µm exit gauge the row is counted
like any other), and "Gauge chatter"
reads "above" or "below the model's onset speed". A stand damping marked as measured changes the tag of the
chatter row only. The technical report keeps its own words for both (L-SET-26). Three rows are not
compared where their limit does not apply: herringbone for an alloy that is not an Al-Mg alloy
with 2 % Mg or more, strength without a tensile strength entered, and skidding where the model overstates the slip.
The bar is the margin as a share of the limit: the middle line is the limit, to the right the
room left, to the left how far the value is past it, clipped at the whole limit with "‹" or "›";
two estimates are one bar, solid where both are and light where only one reaches. A row without a
share (a temperature margin in kelvin, the bending at which the work rolls stop touching) has no
bar and says why. Hover, tap or tab to a bar for the value, the limit, its source and the status
(the bars of one pass are one Tab stop; the arrow keys go from bar to bar);
"details" under each line gives the full sentence, the two estimates and the sources. The checks
the tool cannot assess are one folded line per kind ("2 checks have no published limit", "5
checks cannot be assessed on this pass", "6 checks have no model in the tool", "1 check is set
before or after rolling; the tool cannot say"), each opening to the checks and their reasons;
the last checked pass also lists the route's own rows (pinholes, strength).

After the limits, in the whole-route table and under each pass, comes **Strip break indicators**
(issue 95): rules of thumb, not a break forecast. Per pass: the entry and the exit tension as a
share of the strip's strength, the tension at the strip edge where the roll model gives one, the
highest tension in a speed change where "Along the coil" ran for the pass, a line that points to
the chatter row, and, when the thickness of the last edge trim is entered, the reduction since
then. A mark of one to four bars in plain ink says the band: up to 20 % usual practice, 20 to 30 %
used when conditions allow, 30 to 50 % high, above 50 % extreme (a rule from steel cluster mills;
one foil plant's settings are named beside it). "details" names the strength used and which way it
errs. A line that cannot be formed says "not assessed" and why. These lines have no limit: they are
in no count, headline or closest margin, not in the sort, the copied rows or the CSV, and they are
hidden while "Show only" picks one kind of limit. Under them stands the stock beside what two foil
producers ask of theirs, from the answers "Flatness of the stock", "Crown or wedge of the stock",
"Edge trim per side", "Thickness when the edge was last trimmed" and "Stock gauge variation" in
"What the product must meet" (step 2 "What are you rolling?"); all are optional, and nothing else
in the result reads the first four (register L-SET-14 to L-SET-16).

Below them comes **Output and drive energy** (issue 95), a table of computed figures with no limit:
for each pass and the whole route the strip length out (m), the rolling time (min), the tonnes per
hour while rolling and the drive energy per tonne (kWh/t): the mill drive, the rewind reel and the
two together. With "Handling time between coils" answered (step 2, "What the product must meet") a
column adds the tonnes per hour with handling; without it the column is not shown. The bold line
always says that this is energy at the drives only, not the plant's, with the published plant total
beside it; the notes name the coil, how the time is formed (from "Along the coil" where it ran, else
length over speed), the foil passes whose friction power reads high, and what is not in the figure.
Without the coil size the time is per kilometre of strip and the length reads "not assessed"; without
a limit from the mill's data sheet the tool has no drive power and the energy reads "not assessed".
Like the break indicators, these figures are in no count, headline, closest margin or sort, not in
the copied rows or the CSV, and hidden while "Show only" picks one kind of limit (register L-SET-17,
L-SET-18). The report has the same table with the sources.

Last come two parts that only some products have (issue 95, rank 9), both published figures with no
limit, kept out of every count, headline, closest margin, sort, copied row and CSV in the same way:

- **Surface for coating**, battery collector foil only: the wetting tension that one group
  standard asks for in 10 to 16 µm foil (T/ZZB 1203) and that GB/T 33143 recommends, the line that the tool does not predict it, and what is published to move it with the size (the
  additive level, the first day, 100 days in store, corona, a hold under vacuum, a hold of the hard
  coil at 80 to 160 °C, lamps at the slitter, less oil carried over), each with how it was read; the
  answers on corona and days choose which lines are shown. Then the roughness: across the rolling
  direction the foil comes out about as rough as the work roll of the last pass, and where that lies
  against the window one patent claims for coating (Ra 0.15 to 2.0 µm along and across rolling).
  Along the rolling direction foil is smoother, so a roll roughness does not place it in the window
  there, and the sentence says so. Without a value for the last pass the mill's one "Work-roll
  roughness Rq" stands in, which the sentence says too, with a hint when it is above the published
  finishing rolls. Published finishing rolls and foils stand beside it for reference, never in its
  place. Without an entered roll roughness it says what to enter (register L-SET-20, L-SET-21).
- **After the mill: final anneal**, products annealed after the last pass only. For a soft temper
  (O, soft, dead soft, annealed): the time range of one published rule for your coil width and
  roughness (the strip roughness entered, else the last pass's roll, else the mill's roll, named in
  the sentence; for a doubled last pass it adds that a roll gives the bright faces only and the
  times read long), the anneal temperature beside the oil's end of distillation and the anneal time
  beside the range when you gave them, in words without a mark, and what is published on sticking
  and stains. Its first line says that it is one patent, read through a translation with its tables
  missing, and not a furnace recipe. For a partly annealed temper (H21 to H28, "partly annealed") a
  short form: the temperature beside the oil's end of distillation and the published facts, with
  what is published on partial anneals, and a line in place of the time range that the rule is
  published for foil annealed soft and not worked out here. H1, H3 and H4 tempers, "hard" and words
  such as "semi-hard" do not show the part. Anneals between passes are not looked at (register
  L-SET-22 to L-SET-24).

Beside: the checks
closest to a limit the tool computes itself (read apart), and how the two estimates of the roll
model are named ("if strip tension acts strongly on the gauge", "if it acts weakly").

What it can say: how far each modelled value lies from a published or entered limit in this
screening model, for each estimate. What it cannot say: whether a product is rejected; anything
about the checks it lists as having no model, no limit or set before or after rolling; the gauge
of a real mill (the thickness row is the model's gauge variation at a held setting).

### 11.4 What moves it, and how far each setting can go

These two cards come from the sensitivity run, which costs minutes, so it is never run by
default: the result page offers it as its own step, with its cost from the plan of the run (the
number of re-solved states of the last checked pass, a range because the check states depend on
the windows) and a time range formed from the time the table run just took. On the worked
example (quick): "It re-solves F2, 30 → 18 µm, 62 to 92 times, up to 4 at a time ... The table is
computed again first; it just took 18 s for its 5 passes. At that pace the whole step takes
roughly 74 s to 4 minutes, the table again included: an estimate from this run, not a promise."
The button carries the same figure. The step ran 86 states and
took 91 s in all on the development machine. It is a run of its own, kept under "Previous runs"
beside the table it came from; the page can be left meanwhile, and "Back to the table" returns.
Its waiting view shows the same range ("Roughly 75 s to 4 minutes, estimated from the time the
table took.") until a second step of the same depth has run once; after that, the time that one
took. When it is done it opens at "What moves the closest limits".

- **What moves the closest limits**: per pass what is already outside at the operating point
  and what would bring it back (a linear estimate, not checked), the note on the friction ends,
  then for each margin at risk the three settings that move it most: an arrow (up: more room,
  down: less room) and a bar for raising the setting by the run's smaller step, the change in the
  margin's unit, and the settings not linked in the model or below what it resolves, folded. Each
  statement is one short line (the setting, its step, the margin, whether it is then inside its
  limit); its full sentence and conditions are under "details". A move of the last pass's exit
  gauge is marked "changes the product gauge".
- **How far each setting can go**: one block per setting, one under the other on desktop and
  phone alike: a range bar across the whole block (the range
  searched as a grey track, the setting now as a tick, each way only what the run holds: solid to
  where a margin is used up with an end mark, solid to the range end when none is used up, light
  where it is used up by an amount not known, nothing where there is no window), and for each way
  the status in the report's words ("ends here (checked)", "none used up in range", "amount not
  known", "not established", "no link in the model", which reads "no window: a gap of the
  model"; "a limit drops out" where the report has a second "not established") with how far and what ends it. Speed, the oil inlet temperature and the roll roughness
  have two named rows, "friction held" and "friction falling with speed (assumed slope, not fitted)",
  never one without the other, and the box at the head of the first card says that the ends are the tool's two
  assumptions, not bounds of a mill.

What they can say: how the model's margins move when one setting moves, the others held, and
where a linear estimate checked by one re-solved state uses a margin up. What they cannot say:
what two settings moved together do, what a mill does between or beyond the two friction ends,
anything the model has no link for.

### 11.5 Runs, report and print

A set-up run is stored like any other run, with its way in (`way_in` in `answers.json` and
`meta.json`), and reopens on the set-up path. "Open the full engineering report" opens the
report of the set-up run: the first page, the set-up part in short (the closest limit of each
pass, the last checked pass, strip breaks, output), then as appendices every check pass by pass and
the process, temperature, roll-model and dynamics sections the set-up path computes; one line
before the set-up part says that the cause shortlist, the strip spans and the frequency checks were
not computed and are not in it. "Print a one-page summary" prints the report's first page.

### 11.6 Along the coil

**The inputs.** On the set-up path only, "Your mill" has four folds of their own, each closed
with one line saying whether it is filled in ("Between the passes", the second, is in section
11.10). They are not in the add-on group list and the
cause-finding path never shows them, so its steps and question counts are as before (31, 44
and 227 questions, one more since issue 65, one more since SPEC30 package 10, the other backup
roll, and two more since SPEC30 package 12, the header's feed; since issue 95, 35 in step 1 with
the four history questions and 230 in step 3 with the three ironing-roll questions, 43 in
step 1 since its rank 2, the kind of fault and the seven questions of holes and edge faults, 53
since its rank 6, ten questions of the coil, thickness and scratches, 66 since its rank 8, thirteen
questions of spots, wrinkles, the matt side and faults after annealing, 73 since issue 101, seven of line
marks, bright spots and laps that stick, 232 in step 3 since its rank 4, the flatness target and how loose its edges are, 233 since the mill modulus
of the whole stand is asked beside the housing stiffness; 29 asked first; 14
groups with 147 questions).

- **How a coil is run**: which passes to follow (the last pass of the route, or every checked
  pass; a case file that names passes keeps its list as one more choice), the speed while
  threading (m/min; the help names one foil-mill listing's 10 to 20 m/min and says it is not
  filled in), the strip run at thread speed before the tension comes on, the time while the
  tension builds, how fast the mill speeds up and slows down (a rate in m/s² or a time in s,
  one of the two), the speed and the strip run at the tail, the laps left on the spool, the
  entry coil diameter and the two spool core diameters, and how warm the rolls are at the start
  (cold after a roll change, or already warm). "Don't know" stays empty; the line says what the
  timeline still needs (the cores fall back to the gauge-control reels and the entry coil to the
  pass under study, as the engine does, and the result says so). The bearing oil film is not
  asked: a case file can enter it, and the fold's help says so.
- **The reel drives**: per reel (unwind, then rewind) the gear ratio first (without it the reel
  reads "not computed": the tool never takes one for you), the motor inertia, the largest and the
  lowest steady motor torque, the largest power, the largest motor speed (r/min), the loss torque
  at standstill and per motor speed, inertia compensation on or off; then, for both reels, the
  tension error the compensation leaves (without it, the band one listing states, shown as that
  listing's figure). Each limit is optional; one left at "Don't know" is not checked.
- **How friction changes with speed**: the form (falls with speed and levels off, or a power of
  the speed), its coefficients (only those of the chosen form are shown) and where they come
  from (required). The help carries the steel sentence with its clause: on a steel pilot mill
  the friction backed out from slip has this form; this shows the form of the law, not its size
  for aluminium foil. It sits in "Your mill" beside the coil run because the rolling-oil and
  friction questions of the app are there.

**When it runs.** With "How a coil is run" filled in, "Along the coil" is computed with the
table (the decision of SPEC25 package 9, measured on the worked example through the engine's
set-up path on the development machine: quick 18.5 s without it and 31.2 s with it, detailed
43.5 s and 82.7 s), and the line beside the run button says so: "It includes "Along the coil"
for F2: on the worked example that adds about 13 s to a quick run and about 39 s to a detailed
one (measured on the development machine; an estimate, not a promise)." A case file that asks
for it runs it the same way on this path; on the cause-finding path it is left out and a line
says that it is offered on the set-up path. The sensitivity run stays its own step; with a law
entered its cost statement counts the extra end.

**The card.** After the other cards of the set-up result, only when the result carries the
block: the statement "A screening of one coil run, computed from typical values: not a record of
the mill, and not counted in the marks above." ("your values" where you marked them as yours,
issue 88), the ramp sentence, then the six lines of the report's top box (the
coil; the roll gap at lower speed; the reels; the main drive; crown and bending; the tail), each
a row with its status as word, mark and colour from one kind ("computed, no limit" for a line
with nothing to compare with). Closed, a row says one fact ("The main drive (the rolls): 61.3
kW of 650 kW, 90.6 % left"; a row that is not assessed says what is missing, "The reels:
Reel-drive limits not entered: the reel motors are not checked", and the slack strip the tool
computed is in the opened row with its conditions); open, the report's whole sentence comes first, then the part's
sentences, small tables
(on a phone stacked blocks, the longer ones behind "The table, row by row"), the two readings
(gauge held at the run gauge, gap position held at its run value) always in separate tables, and a
"Needs" line naming the question with "Go to this question" wherever a value is missing (no case
key is shown). A row with no fact (a part not computed) shows its first sentence, on a phone
cut at three lines.

Then the friction-ends box (each end an assumption of the tool, or your own law, with the steel
sentence and its clause; an entered law is named "friction from the law you entered" with where
it comes from) and three charts, each with a "how to read this" line, drawn from the result rows
(each point carries its row's value, with the exact value on hover, tap or keyboard focus): the
speed against time for the whole coil with the start and the end magnified on their own time
axes; the bending for a flat strip of both roll-model estimates against time with the bender
range end drawn where it is in sight (the other end stated with its distance) and the roll crown
on its own panel, and where its points lie close together at the start and at the end (closer
than 16 units on its time axis) those spans drawn again below, magnified, each on its own time
axis, so every point can be picked by touch; the tail's exit gauge change against the entry tension per gauge response with
the linear estimate dotted and the tolerance line. On a wide screen the charts take the card's
width (up to 1000 px) and name their lines at the right end ("if strip tension acts strongly on
the gauge", "roll crown"); the key under each chart stays, and on a phone it alone names them.
Each chart is one Tab stop with the arrow keys inside. One chart per friction end; an end that is
not formed is named with its reason, never drawn, and no band is drawn over ends. At the end,
visible, the out-of-scope statement (the head gauge at thread speed and tail pinching are not
buildable without plant data; a span time simulation and a speed-dependent gauge loop are
planned later).

What it can say: how a coil run with the values you entered moves the model's roll gap, reels,
crown and bending and tail, at each speed as if steady, against the limits you entered. What it
cannot say: what a real mill does through a thread, a ramp or a tail (no time series of a mill
was compared), the gauge of the strip head at thread speed, pinching and fold-over, anything
between or beyond the friction ends; nothing here is a verdict or a set-up value.

### 11.7 The route with roll forces

A plant knows per pass the gauges, the tensions, the speed and the roll force the mill displays;
it seldom knows the flow stress or the friction. The route (on both paths: one list question, the
same on desktop and phone) therefore has a field **Roll force (measured)** (kN, the load-cell
force from the mill log) after the friction, and flow stress and friction may be left empty:

- **A row with a logged force and no friction**: the tool backs the friction out of the force on
  the pass's own roll-gap model (guide `docs/band-diagnosis.md`, section 8.5.1). One force gives
  one unknown: the flow stress is still needed.
- **A row without a flow stress**: type it, use a work-hardening law for every pass (What are you
  rolling?, More details, Hardening), or press **Use an estimated figure** in the row (or **Use it
  for every pass without a flow stress** under the table). The figure is the product's one
  as-rolled strength from the catalogue (`band_products.estimated_flow_stress`), shown with its
  origin at the point of use: published with its read tag, or assumed. It is offered only once a
  product is chosen; without one a line says why. A filled field shows **estimated** until you
  type a value of your own. Where it is offered the page says what it costs, in two sentences:
  it is the finished strip's strength, the same figure for every pass; earlier passes are softer,
  so for them it is too high and the friction worked out of the force comes out too low (on the
  example route 0.019 on the first pass against a true 0.030), and that can take the thickness
  check of the whole route with it. "What the tool has so far" counts the passes on a logged force
  and those with an estimated flow stress; an estimated value never counts as your mill's own.
- **A row with neither**: the check names the pass and what it needs, for example "The passes of
  the route, in rolling order, pass "S3": needs a friction, or the roll force you logged (kN)".
- Each column has a hint (what it is, where a plant gets it, a typical figure shown, never
  filled): the first sentence is the tooltip of the column's label, all of them are in the fold
  **What each column means** under the table.
- **The pass under study** has no force question of its own: when its route row (same gauges,
  flow stress and tensions) has a logged force and no friction and its friction is left at the
  typical value, it takes that row's force and its friction question says "Backed out of the roll
  force you logged for route pass ... (see the result)". A friction you enter is kept and the
  force is compared beside it. "Study this pass" copies the force with the other values; a flow
  stress it takes from an estimated route row (or the pass being that row) is marked
  "estimated" on the pass question too and reads "with an estimated flow stress" in the result,
  until you type your own. A friction
  backed out this way counts as neither measured nor typical in the trust rule (section 6); an
  estimated flow stress behind it keeps the trust low (register L-APP-14).
- On the half-space roll-gap model each back-out takes about 90 s; the page says how long before
  the run.

**What the result says.** On the set-up path, under each pass's heading, one short line: the
friction used and where it came from, for example "Friction 0.0301 from your logged roll force
(sheet model), with your flow stress of 160 MPa" (or "with an estimated flow stress of 180 MPa");
then one line: only the roll force against the mill's maximum is held by your logged force; the
rows marked **rests on the flow stress** move with the flow stress. That is what the measurement
of SPEC26 found: with the same force and a 10 % different flow stress every other result that
uses the roll gap moves (the thickness budget by up to 48 %). Where the work rolls touch outside
the strip, part of the force went through the roll contact and the line gives the friction as a
range ("between 0.0283 and 0.0334"); a row whose status differs between the two ends reads
"depends on the friction within the range your force allows" and shows each end on its own short
line. The flow-stress dependence (the 5 % ends) and the roll-contact range are two separate
uncertainties, kept apart; the full sentences are under "how this friction was found". The top of
the page lists the friction per pass under each pass's closest margin. With an estimated flow
stress a box at the top names the passes and, when the thickness rows cannot be assessed, on which
pass and why, in the result's own words (on the example route with the estimate on every pass:
S1's friction falls to 0.0193, its gauge sensitivities cannot be formed, and every later pass has
no entry-gauge variation to start from).

On the cause-finding path the card **Friction of the route passes** (beside "Friction from your
pass records", only when a pass has a logged force) shows the same lines and a chart: the
friction used, the 5 % flow-stress ends as a line and the roll-contact range as an open bar, never added together.

The worked example **the battery-foil route from logged roll forces** (set-up path, scenario
`band_diagnosis_setup_check_forces.json`) has a force on every pass and no friction; the forces
are synthetic (the stand loads the tool computes for the set-up example at its own friction,
rounded), not a mill. It opens at once; a quick check took about 20 s through the app and a
detailed one about 43 s on the engine (development machine).

### 11.8 Propose passes for me

On the set-up path, "What are you rolling?" asks above the route **Where the passes come from**:

- **Use my passes** (the default, and what "Don't know" means): the route you enter is checked,
  as before.
- **Propose passes for me (stock gauge to product gauge)**: three questions appear.
  **Stock gauge** (µm; "Don't know": the entry gauge of the first of your passes, when you enter
  them), **Product gauge** (µm; filled in from the chosen product's typical final gauge in the
  catalogue and marked **from the product** until you type your order's gauge) and **Transfer
  gauges, if your mill has one** (up to four, each between the stock and the product gauge).
  The fold **How the tool chooses** holds the largest reduction in one pass, the exit temperature
  limits (one for every pass before the last, one for the last pass, 40 to 200 °C), how the
  reduction is
  split among the passes, what happens when a tension falls outside a reel's range, and whether
  the roll-gap model's range or the herringbone band may stop a pass. Each "Don't know" is the
  tool's own choice, stated in the question's help (at most 60 % per pass, 110 °C leaving a pass of
  foil and 80 °C leaving the last pass of battery collector foil, equal reductions where
  the limits allow, a tension moved onto the reel's limit, the model's range and, for Al-Mg alloys with
  2 % Mg or more, the herringbone band marking a pass without stopping it). The herringbone question
  acts only for those alloys; for another alloy the proposal says that nothing is compared. None is a
  value of your mill.

The route question then reads **Your passes (optional: the tool compares them with its
proposal)**. For a product whose last pass is rolled doubled (two sheets in one roll gap) the
tool does not model the doubled pass, so it proposes the passes up to the gauge before doubling:
with your passes it takes the doubled pass from your route, and the product gauge is that pass's
exit gauge; without them the product gauge per sheet is enough, and the gauge before doubling is
taken at the tool's rule of 50 % reduction for the doubled pass (a different reduction is entered
in the case file, `setup_check.recipe.doubled_reduction`). With neither, the page asks for the
product gauge per sheet or the route. Below 8 µm the product gauge follows the floors of section
11.9.

**Your recipe values** is a fold of "Your mill" on the set-up path, outside the add-on groups: per
state of the coil (threading to the heel) the values a plant has on its recipe sheet for the last
pass: thread speed, laps on the rewind before tension, speed-up and slow-down rates, the entry
coil diameter at the slow-down trigger, tail speed, laps left on the entry spool, the gap move
at threading and at the run speed, and the bending at threading, at the end of speeding up, in
the run and at the slow-down trigger, with one answer for where they come from (measured or read
from the recipe sheet, or estimated). Its line says how many are filled in. Nothing is filled in
for you.

The run bar names the time a proposal adds ("Proposes the passes (about 68 s more)"); the waiting
view of a first proposal says the same, from `band_plain.RECIPE_ADDED_S` (measured once on the
worked example: 68 s on a quick run, 120 s on a detailed one, development machine; register
L-APP-15), and from then on the time the last run of its kind took.

**The result.** A first card **The proposed passes**, above the per-pass tables: one sentence
(how many passes, from which gauge to which, and what binds: what stops a pass going further);
one chart of the gauge against the pass number, the proposal as a step line and your passes as
a second, dashed step line, each named at its right end; on a wide screen each step of the
proposal is labelled with what ended it, on a phone the same labels are a list under the chart;
each point's tooltip gives the gauges, the reduction and what bound it. "Each
step is one pass; the label says what ended it. Within the limits the tool knows of, not a set-up
for a mill." Folded below: the fewest passes under each set of limits, what binds pass by pass,
the speed window of each pass (one row per friction end), the friction levels, your passes
beside the proposal and how the proposal was checked. The per-pass tables then check the
proposed passes, named by their gauges with "(proposed)", for example "35.1 → 18 µm
(proposed)". When no proposal could be made the card says why and what it needs, with a button
to the question.

**The recipe, state by state** is the first fold of "Along the coil" (it needs "How a coil is
run" filled in): on a wide screen a table, one row per setting or value that recurs from state to
state and one column per state; a cell shows the value (where it rests on friction, the held
friction end first, the others behind the tooltip and counted as "+1"); "no model" cells are grey
with the reason in the tooltip; "not applicable" cells are a dot. On a phone the same cells are
one block per state, stacked; no table scrolls sideways. Where you entered your recipe values,
yours stand beside the tool's with a mark: inside or outside the window the tool computes, or
beside its value with no window. Under it: how your values compare in numbers and every value of
each state in a list.

**What it can and cannot say.** A proposal is the fewest passes within the limits the tool knows
of (your mill's entered limits and the exit temperature limits), from a screening model on
the values entered; it is not a set-up for a mill and not a verdict, and nothing of it feeds the
cause-finding shortlist. Your passes are compared with it at the search's level only; a full
check of your route is one more run with "Use my passes". Speeds are not proposed: each pass
runs at the speed of your nearest route row, with its speed window beside. Values that rest on
the tool's unfitted placeholder friction law say so. Nothing here has been compared with a mill.

The worked example **proposing passes for battery foil, and comparing them with the plant's**
(scenario `band_diagnosis_recipe.json`) proposes four passes from a 260 µm stock to 18 µm (the
strip may leave the passes before the last at up to 110 °C and the last at up to 80 °C) and
sets them beside the plant's five passes and eight recipe values; every mill, coil and recipe
value is synthetic. A quick run took about 75 s through the app (development machine).

### 11.9 Thin gauges and the doubled pass

What the app asks and shows for thin gauges and for a doubled last pass (register L-APP-29).

**The last pass: one sheet or a double pass?** stands beside the gauges under "What are you
rolling?", on both ways in and for every product. The choice is **One sheet** or **Double pass (two
sheets together)**; under it a small drawing and one line say what is in the roll gap ("Double pass:
2 × 5.5 µm, 11 µm in the roll gap. Gauges are per sheet."). From 4.0 to below 6 µm per sheet only a
doubled pass is covered (no single sheet that thin is reported), so the app takes the double pass
itself, whichever product is chosen, says so and marks it "from the gauge". It never changes an
answer you gave; "Take back my choice" returns to the tool's own. From 6 to below 8 µm it says that
foil is usually rolled as a double pass there and leaves the choice to you.

**Proposed passes to a thin product gauge** end with the double pass as a row of its own ("D1 2 ×
11→2 × 5.5 µm (double pass, proposed)"), after the single-sheet passes to the gauge before doubling.
A route of yours that ends above the product gauge is set beside the proposal.

**The product gauge of "Propose passes for me"** follows the tool's floors by kind of last pass
(`thin_gauge.floor_level`): a single sheet from 8 µm and a doubled pass from 4.5 µm per sheet are
inside what the tool is built to; 6 to below 8 µm single sheet and 4.0 to below 4.5 µm per sheet
doubled are accepted with a mark under the field ("covered with a mark, not built to", with the
floors' sentence; a 6 to 8 µm single sheet adds that the tool does not propose passes to it, since
its roll gap reaches a strip of 8 µm today); below 6 µm single sheet or 4.0 µm doubled the value is
refused ("The product gauge 5.5 µm is too low. Enter 6 µm or more (single sheet), or answer that
the last pass is rolled doubled."). The reason: no single-sheet aluminium foil below 6 µm is
reported, as product or as trial; such gauges are rolled doubled, and foil below 4 µm is not
reported as a product of a foil mill. Below 8 µm, when the kind of last pass is neither answered
nor given by the catalogue, the field asks you to first answer "Is the thinnest pass rolled
doubled (two sheets in one roll gap)?". The app refused every gauge of 8 µm and below before.

**On the set-up result**, the row "Roll-gap model inside its range" of a pass carries, where it
changes what a reader concludes (a strip below 12 µm, a gauge covered with a mark, a roll gap from
the half-space foil model or no roll gap at all):

- one short line: the gauge, its floor and where the roll gap comes from, and "its force is not
  credible: shown, not used" where a fallback roll gap is not used (the rows of that pass that
  need a roll gap then read "not assessable" with that reason, under "The tool cannot say more");
- the line of the published force records of its gauge ("inside / above / below the printed
  records for single-sheet passes with a strip exit of below 10 µm (2 records, none with a
  printed width)", and, without an entered mill force limit, against what foil mills are built to
  apply, about 3 to 6 kN/mm); this line is on every row where the engine put the records, the
  demos' 18 µm passes included;
- for a thin pass, the fold **At two friction values**: the pass at the two friction values
  fitted to published thin passes (fits, not measured) and at its own friction, each row with
  its force, model and mark (inside the reported range, or not credible: shown, not used), the
  conclusion sentence of the engine, the not-used reason and Stone's minimum gauge as context
  ("context, not a floor").

The floor's full sentence, the roll-gap source and the records' span are in the row's details. A
row folded into "The tool cannot say more" shows these lines on the pass instead. The thickness
row of the last checked pass carries the gauge-noise line (a vendor's stated ±0.1 µm at two
standard deviations unless you entered your gauge's, its share of the tolerance band; never
added to the gauge budget).

**A doubled last pass** gets its own card under the per-pass tables: **The doubled pass, estimated
as one strip of twice the gauge**. Not the headline and not counted. Its gauges per sheet and as
one strip, the estimated roll force and slip, its floor and force records, a table of the
estimated force, torque and roll power against the limits you entered (every number named an
estimate), and the fold of the rule rows of published doubled-pass practice (reduction, speed,
finishing roll roughness, partner sheet, number of sheets, width, matt side), each with the
engine's status words; a rule that needs an input says which one, and that it is entered in the
case file (the app does not ask it). Below them stand the roll force at both ends of the friction range of
published double passes and **The same checks as for the other passes**: the rows of a pass table
(thickness per sheet, touching rolls, reel tension, bending, speed and the others) from a computation
of the two sheets as one strip, what the tool cannot say, and how the checks read the two sheets. The per-sheet rows (wrinkle rule, the pinhole band) and what
the estimate leaves out are folded. In "The proposed passes", the doubled pass follows the
proposal as an estimate, with where the gauge before doubling comes from (your route, the tool's
50 % rule or the reduction you entered); the fold **Pinholes at the product gauge** says where a
standard sets no number ("by agreement between supplier and customer") and holds the particle
context of the pinhole rule, marked **Context, not used by the rule**.

![Card "The doubled pass, estimated as one strip of twice the gauge": the pass 2 × 9 → 2 × 4.5 µm per sheet as one strip of 18 → 9 µm, the box "Not the headline and not counted ... Every number here is an estimate.", the estimated roll force per width marked not credible, the gauge floor, the force against the printed records, a table of the estimated roll force, torque and roll power against the entered limits, and the closed folds of published practice, the per-sheet rows and what the estimate leaves out](images/band-app/doubled-pass.png)

The card of a doubled last pass. No worked example has one: the picture shows a result the engine
made from one of its own test cases (`tests/fixtures/thin/`), not a plant case.

**How far to trust this** gains, where the result has it, the fold **Your spray cooling strength
against published values**: the basis of your coefficient first, then each published band on its
own basis, "not compared" where the engine says so.

**Inputs left to the case file** (no new question; the pinned counts of the cause path stay):
the doubled pass's own inputs (`setup_check.doubled_inputs`: the other sheet's gauges, the
finishing roll's roughness, the number of sheets), the reduction of the doubled pass
(`setup_check.recipe.doubled_reduction`), the gauge's own noise
(`measurement.thickness_gauge.noise_m`) and anneal steps (`hardening.anneals`).

### 11.10 Between the passes, a stop, the coil weight and the rolls the strip turns

Register L-APP-32 (SPEC30 package 11). Set-up path only: every new question is in a fold of
"Your mill" that the cause-finding path never shows, so its counts stay 31, 44 and 225, 29 asked
first, 14 groups with 140 questions (SPEC30 package 12 then added two questions to both ways in:
227 and 142, section 2.7). Every answer is optional; left at "Don't know" the case is
exactly the one the app made before (checked byte for byte for every starting point and both
ways in).

**The inputs.**

- **Between the passes** (a fold of its own after "How a coil is run"; its line says how many
  waits are entered). One table, **How long each coil waits before its next pass**: one row per
  route pass after the first, the pass written in (not editable), the wait in hours (0 to
  2777 h; empty: none). Help: "From the production log: from the end of the pass before to the
  start of this one. Left empty, the pass enters at the strip temperature you entered." What the
  help leaves to this page: the coil enters its next pass at the temperature the tool's own coil
  cooling gives after that wait (the coil's mean; the hottest point is shown beside); the coil
  cooling inputs (how fast the coil surface gives off heat, the temperature where the coil
  stands, the gap between the laps) are under "The coil"; without them the result says the
  waits are not used and points to those questions. Published practice for battery foil is at
  least 10 h of natural cooling before the final pass (an excerpt; the result names it as a
  reference, never as a rule of the tool). The rows follow the route: change the route and the
  rows are rebuilt from it, each pass keeping its wait; a wait of a pass the route no longer has
  is dropped and a note under the question says so. A route of one pass has no row. The first
  pass always enters at the strip temperature you entered. A proposal of "Propose passes for me"
  is not chained: the waits apply to your route.
- **How a coil is run** gains three things. "How warm the rolls are at the start" has a third
  choice, **After a stop (the rolls stood for a while)**; with it, **How long the mill stood
  before this coil** (minutes, 1 min to one week) and **Did the sprays run during the stop?**
  (yes or no, no default: it decides how fast the rolls cool) are asked, and both are needed.
  **Weight of a full entry coil, from the scale** (kg) gives, with the fold's entry coil and core
  diameters (both needed), how much of the coil is metal; after the check the share shows under
  the field ("98 % of a solid coil."), computed with the tool's 2700 kg/m³ for aluminium (a value
  from memory) and the strip width. A weight heavier than a solid coil of those sizes, or below
  half of one, is refused in words. The packing factor and the gap between the laps as packing
  inputs are case-file only (an opened case keeps them while the weight stays empty).
- **The reel drives** gains a sub-heading **Rolls the strip turns** with one list, **Rolls the
  strip turns between a reel and the roll gap**: per roll its name, side (entry: between the
  unwind and the roll gap; exit: between the roll gap and the rewind), diameter (mm), and either
  its inertia (kg·m²) or its mass (kg) with its construction (solid, thin shell, tube; a tube
  also its wall in mm, the wall field shows "tube only" otherwise), and optionally a drag torque
  (N·m, from a spin-down test; empty: no drag, the result says it is left out). One row is one
  block of fields on every width.

The data sheet lists the new questions like any other; the waits are one entry per route pass,
its pass written in.

**The result.**

- **Between the passes** (a part of the set-up result under the per-pass tables, only when
  waits are entered): one sentence, for the last pass that enters after a wait, against the
  published battery-foil limits where they apply ("F2 enters at 59 °C after 4 h and leaves at
  85 °C: within the published 75 °C going in, above the published 80 °C coming out."); a chart
  of the coil and strip temperature along the route (each pass rises from its entry dot to its
  exit dot; a dashed fall is a wait you entered; the published 75 °C entering and 80 °C leaving
  the final pass as dashed lines, for battery collector foil only); one how-to-read line; then
  under folds the passes one by one (pass, wait before it, enters at, hottest point, leaves at,
  how it enters; "Show only" after a wait or as you entered, and CSV, in its table tools) and how
  it is computed (the coil mean after the wait, the rise of each pass computed at the entry
  temperature you entered, exact for the model when the heat share is entered and approximate
  otherwise, the coil cooling inputs used, the published 10 h as a reference). Every
  temperature is in °C and every number is the result's own. The chart has the read-out, the
  "Save this chart" tools and its list.
- **The fire row** of a pass after a wait shows the value after the waits with a tag "after
  your waits"; its tooltip gives the value at the entry temperature you entered ("After the
  waits you entered; 66.1 °C at the entry temperature you entered."). The row's own tooltip ends
  "after the waits you entered".
- **Along the coil.** The timeline line adds the packing ("coil packed at 98 % of solid (from
  the weighed coil)"); the line "Crown and bending" starts with the stop ("After a stop of 60
  min with the sprays off: ..."); a line **The rolls the strip turns** after the reels says the
  largest difference at the roll gap ("41 N less tension at the roll gap while speeding up
  (4.52 % of the set tension)"), opens to the engine's sentences (the gauge each leaves, the slow-down, a
  drag left out) and lists the rolls with the inertia used.
- **The recipe, state by state** says in one line when the strip temperatures in it are at the
  entry temperature you entered while its pass enters after a wait, or that a proposal is not
  chained.


### 11.11 The worked example of the machine as it is

Register L-DATA-01 (SPEC30 package 13). The worked example **the battery-foil mill as it is**
(set-up path; scenario `band_diagnosis_machine_today.json`, result
`artifacts/band_diagnosis/machine-today-demo.result.json` and `.report.html`) is the along-coil
example (section 11.6: the route S1 to F2 of battery collector foil, F2 followed along its coil)
with every input of sections 2.6, 2.7 and 11.10 filled in. Each added value is invented for the
example, not a mill's:

- **Between the passes:** a wait of 10 h before S2, S3, F1 and F2.
- **The rolls:** work rolls 270.00 and 270.04 mm (the work-roll diameter reads their mean,
  270.02 mm), backup rolls 750 and 720 mm (the backup-roll diameter 750 mm, the other backup
  roll 720 mm; the tool takes their mean, 735 mm), ground on 2026-11-30. The two work rolls and
  the date are in the case file only: the app does not ask for them, and they stay as they are
  while the backup-roll answers stay.
- **The grinding:** the work rolls ground with a parabolic crown of 20 µm on the radius.
- **The coil run of F2:** a start after a stop of 60 min with the sprays off; a full entry coil
  of 2270 kg (98 % of a solid coil); one deflector roll on the exit side, a steel tube of
  250 mm, wall 10 mm, 88.8 kg, drag torque 1.0 N·m.
- **The spray header:** fed at the nozzle 1 end, the pressure 6.8 % lower at the far end.

It is listed under "Worked examples" in **Start from** on the set-up path; it has no link on the
front screen. Its line in the list: "The battery-foil route with 10 h waits between passes,
today's rolls, a stop and a one-sided spray header. The values are synthetic, not a mill's."

**What its result shows.** Every coil waits 10 h, so each pass enters at about 38 to 43 °C (the
first at the 40 °C entered); F2 enters at 43 °C and leaves at 69 °C, within the published 75 °C
going in and 80 °C coming out ("Between the passes"). The closest limit is the one of the
along-coil example: on F2 the thickness against the tolerance, 4.53 to 6.55 % against at most
3 %, outside (3.76 to 6.64 % there). Each pass has its
one-sided line, because the header cools one side more: on S1 to F1 a tilt of a few thousandths
of a micrometre and the rolls clear of each other, on F2 a tilt of 0.93 µm and the rolls touching
outside the strip with 194 kN near and 193 kN far. "Along the coil" starts after the stop
("After a stop of 60 min with the sprays off"), gives the coil packed at 98 % of solid and the
line of the rolls the strip turns. The two backup rolls differ by 4.2 %, more than the 3 % the
mark rule allows around one diameter, so the mark rules test each roll; the work rolls differ by
40 µm, a matched pair. These roll facts are in the result file (`roll_set`) and on the cause path;
the set-up result does not repeat them.

A quick run took about 46 s and a detailed one about 94 s on the development machine (measured
through the app, 2026-12-30; the along-coil example 39 s and 66 s, the recipe example, the slowest,
94 s and 139 s).
