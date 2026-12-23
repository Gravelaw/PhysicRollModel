# Building PhysicRoll as a program and its Windows installer

The app is called **PhysicRoll** (issue 99); up to version 0.3.0rc1 it was "Band Screening". Names
a person reads changed: the installer `physicroll-setup-<version>.exe`, the Start menu entry, the
uninstall entry, the file properties, the folder of a fresh install and the data folder. Kept on
purpose: the installer's `AppId` and `AppMutex` (so an update replaces the old program and sees it
running), the program file `BandScreening.exe` with its build folder `dist\BandScreening`, the
module names and `band-app.log`. See "Updating from 0.3.0rc1" below.

SPEC28 packages 1 and 7. The installed program is today's band app (`physicroll.band_app`) started by
`physicroll.band_desktop` and frozen with PyInstaller (a folder build, Python 3.12, no console
window), wrapped in an Inno Setup installer that installs for the current user only (no
administrator rights). `python -m physicroll.band_app`, the launch scripts and the wheel are
unchanged; the build tools are never a dependency of the wheel.

| File | What it is |
|---|---|
| `physicroll/band_desktop.py` | the desktop entry: data folder, default runs folder, log, window, quit route (desktop mode of `band_app.make_server`) |
| `packaging/windows/band_app_entry.py` | the frozen program's entry: `multiprocessing.freeze_support()` first, then `band_desktop.main()` |
| `packaging/windows/band-app.spec` | the PyInstaller spec (folder build, `console=False`, the worked examples, the package metadata, `build_info.json`) |
| `packaging/windows/band-app.iss` | the Inno Setup script (per-user install, Start menu entry, uninstaller) |
| `packaging/windows/smoke_installed.py` | the smoke test of the built or installed program (standard library only) |
| `packaging/windows/smoke_upgrade.py` | the smoke test of the update from the published 0.3.0rc1, on Windows (standard library only) |
| `packaging/windows/published_release.json` | that published installer: its address, size, SHA-256, version and app name (only here) |
| `packaging/build_info.py` | writes `build/build_info.json` (version, commit, build date, Python) |
| `packaging/release_info.py` | prints a release's version, tag, notes file, pre-release flag and file names; checks the tag and the notes |
| `packaging/build-requirements.txt` | the pinned build tools |
| `packaging/THIRD-PARTY-NOTICES.md` | the licences of what the installer carries |
| `.github/workflows/windows-app.yml` | the CI workflow: on a pull request or a branch push it builds, installs, smoke-tests and (when GitHub can) keeps the installer; on a version tag it makes the GitHub release; by hand it rehearses one |
| `.github/actions/windows-installer/action.yml` | the build and smoke-test steps the three jobs of that workflow share (a local composite action) |

## In CI

The workflow `Windows app` runs on every pull request, on a push to `main`, `dev/**` or
`claude/**` that touches one of the files above (or `band_app.py`, `band_app_assets.py`,
`pyproject.toml`), on a version tag `v<version>` (SPEC28 7.10) and by hand
(`workflow_dispatch`, "Run workflow"). It has three jobs on `windows-latest`, and exactly one of
them runs for an event:

| Event | Job | What it does |
|---|---|---|
| a pull request, a branch push | `frozen-app` | builds and smoke-tests the installer, tries to keep it |
| a pushed version tag | `release` | builds, checks and publishes the GitHub release ("Making a release", below) |
| "Run workflow" (on a branch or a tag) | `release-rehearsal` | everything `release` does but the release |

All three build and smoke-test the installer with the same steps, the local composite action
`.github/actions/windows-installer`: a clean venv with the pinned tools, `build_info.py`,
PyInstaller, Inno Setup (`ISCC.exe` from the runner image, found on `PATH`, through its uninstall
registry key or in `Program Files (x86)\Inno Setup 6`; installed with Chocolatey at version 6.7.1
only if absent), which compiles the installer and a second one of the same program with the
higher `AppVersion` `<version>+s11` (for check S11 only; never kept), then `smoke_installed.py
--installer --update-installer`, which installs silently into a temporary folder, runs the checks
S1 to S11 and uninstalls, then `smoke_upgrade.py`, which installs over the published 0.3.0rc1
(U1 to U7, below). Sizes and times are in the job summary. The installer is named
`physicroll-setup-<version>-<commit>`, on a tag `physicroll-setup-<version>` (and the job
fails unless the tag is `v` followed by the version in `pyproject.toml`).

`frozen-app` then tries to keep the installer as the workflow artifact of that name, 90 days for
`main` and 14 days for a branch or a pull request, and the logs, the PyInstaller warnings file
and the folder listing as `frozen-app-diagnostics`. GitHub can refuse these uploads (for example
when the account's artifact storage is full): that is a warning in the log and a line in the job
summary, not a failure; the job fails only when the build or the smoke test fails. So the
installer of an ordinary build is an artifact only when GitHub could keep it.

What the smoke test asserts (each a numbered line in the log, `PASS`, `FAIL` or `INFO`; the last
line is `RESULT: all asserted checks passed` or `RESULT: FAILED <checks>`): I1 the silent
per-user install; S1 the start; S2 the version and the eleven worked examples; S3 one worked example
with its process pool; S4 no console window; S5 the quit; S6 the log; S1b the default runs
folder; S9 a quit during a run (exit within 5 s, no process left, the run interrupted at the
next start); S9b the program killed during a run (no process left: the job object); S10 a second
start (it finds the first, ends with exit code 0, one process); I3 and S7a a re-install and an
uninstall while the program runs (refused, program untouched); S11 the update (the higher
version installed over the old in the same folder, the data folder and the run of S3 kept); S7
the uninstall (program gone, runs kept). Recorded only: S8 the Edge window, S10b the last port.

The update from the published version (`smoke_upgrade.py`) is a step of its own after these, with
its own table in the job summary and its files in `build/smoke/upgrade`. "Updating from 0.3.0rc1"
below lists its checks. The action's input `upgrade-check` says how strict it is: `required` in
`release` and `release-rehearsal`; `best-effort`, the default, in `frozen-app`, where a published
installer that cannot be downloaded gives a warning and "not run" and does not fail the job; `off`
leaves the step out. A wrong size or checksum, or a failed check, fails the job in both modes. To
run it by hand, use a computer or virtual machine that has neither version: it installs into the
default folder and uses the real data folder, and stops without changing anything when it finds
an installation or a data folder of the earlier name.

## Locally on Windows

From the repository root, in PowerShell, with Python 3.12 and Inno Setup 6 installed:

```
py -3.12 -m venv build\venv
build\venv\Scripts\python -m pip install -r packaging\build-requirements.txt
build\venv\Scripts\python -m pip install --no-deps .
build\venv\Scripts\python packaging\build_info.py
build\venv\Scripts\python -m PyInstaller packaging\windows\band-app.spec --noconfirm --clean
& "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" /DAppVersion=0.4.0rc1 /DFileVersion=0.4.0.0 packaging\windows\band-app.iss
python packaging\windows\smoke_installed.py --installer build\installer\physicroll-setup-0.4.0rc1.exe
```

The program is `dist\BandScreening\BandScreening.exe`; the installer
`build\installer\physicroll-setup-<version>.exe`. `build\` and `dist\` are ignored by git.

## Locally on Linux (the check before a push)

The same spec builds a Linux folder build (no installer, no Edge); the smoke test runs against
it with `--program`. Keep the build outside the repository:

```
S=/some/scratch/folder
python3.12 -m venv $S/venv
$S/venv/bin/pip install -r packaging/build-requirements.txt
mkdir -p $S/src && cp -r pyproject.toml LICENSE NOTICE physicroll $S/src/ && \
    $S/venv/bin/pip install --no-deps $S/src
$S/venv/bin/python packaging/build_info.py --out $S/build/build_info.json
BAND_BUILD_INFO=$S/build/build_info.json $S/venv/bin/pyinstaller packaging/windows/band-app.spec \
    --noconfirm --clean --workpath $S/build/work --distpath $S/dist
python3 packaging/windows/smoke_installed.py --program $S/dist/BandScreening/BandScreening \
    --data-home $S/data --out $S/smoke
```

(`pip install --no-deps .` from the checkout would write `build/` and an `.egg-info` folder into
it; installing from a copy keeps the checkout clean.)

## Making a release

A release puts three files on the repository's Releases page: the installer
`physicroll-setup-<version>.exe`, the wheel `physicroll-<version>-py3-none-any.whl` and
`SHA256SUMS.txt`. The workflow `Windows app` makes it from a version tag; nobody uploads a file
by hand.

1. **Set the version** in `pyproject.toml` (`version = "..."`), in the canonical PEP 440 form:
   `0.4.0rc1`, `0.4.0`, `0.4.1.dev1` (not `0.4.0-rc1` or `v0.4.0`). A version with `a`, `b`,
   `rc` or `dev` is published as a pre-release. `python packaging/release_info.py` prints the
   tag, the notes file, the pre-release flag and the file names it gives. Set the same version,
   and the date, in `CITATION.cff` (`tests/test_authorship.py` compares the version).
2. **Write the notes** `docs/releases/<version>.md`: what the version is and has, the downloads,
   how to install and check them, the known limits. They become the release's text. They must
   name the version and hold no placeholder (`TODO`, `TBD`, ...): `python
   packaging/release_info.py --check-notes` and `tests/test_release_step.py` check it.
3. **Merge to `main`** through a pull request, with the checks passing.
4. **Rehearse.** GitHub, Actions, "Windows app", "Run workflow" on `main`. It runs only the job
   `release-rehearsal`, which does what `release` does without the release: the notes check, the
   installer built and smoke-tested, the wheel built and checked, `SHA256SUMS.txt` written and
   verified, and in the log and the job summary the title, the tag, the pre-release flag, the
   notes file, the three files with their sizes and the checksum lines. It reports, without
   failing, whether the commit is on `main`. It then tries to keep the three files as the
   artifact `release-rehearsal` (7 days); if GitHub refuses the upload that is a warning. This job
   has a read-only token and runs no `gh` command: it cannot make or change a release. (By hand
   on `main` the installer's name ends in the commit; on the tag it does not.)
5. **Tag the `main` commit** with a signed tag and push it (the author's key, set up once:
   [`docs/authorship.md`](../docs/authorship.md)):

   ```
   git switch main && git pull
   git tag -s v0.4.0rc1 -m "PhysicRoll 0.4.0rc1"   # "v" + the pyproject.toml version
   git push origin v0.4.0rc1
   ```

What the workflow then does: the job `release` (the only job whose token can write to the
repository, and only the steps that call `gh` get the token), all in one job on the Windows
runner, in this order: checks the tag is `v` + the `pyproject.toml` version and the notes file
is written; refuses a tag whose commit is not on `main`; refuses when a release (also a draft)
exists for the tag; builds and smoke-tests the installer as `frozen-app` does; builds the wheel
from a copy of `pyproject.toml`, `LICENSE`, `NOTICE` and `physicroll/`, checks its name, installs
it in a new venv outside the checkout and runs `scripts/check_installed_wheel.py --wheel` on it;
puts the installer and the wheel in one folder and writes `SHA256SUMS.txt` there (the format
`sha256sum -c` reads) and verifies it; creates the release as a **draft** with the notes as its
text (a pre-release when the version is one); attaches the three files; checks the draft still is a
draft and holds them with the same sizes; and only then publishes it. A release does not use
GitHub's workflow-artifact storage at all: nothing is uploaded to it or fetched from it, so a
full artifact store cannot stop a release. A failure before the last step leaves at most a
draft, which nobody but the repository's writers sees.

**A bad release, or a failed run.** GitHub, Releases: open the release (or the draft), "Delete".
Then delete the tag: `git push origin --delete v<version>` and `git tag -d v<version>` (or, on
GitHub, Tags, the tag, "Delete"). Fix the problem on `main`. For a draft left by a failed run
the same version can be tagged again on the fixed commit. For a release that was published and
downloaded, prefer a new version (for example `0.4.0rc2`) over reusing the old one: a file with
the same name and other contents confuses anyone who has the first one.

## Updating from 0.3.0rc1 ("Band Screening")

The installer of the new name has the same `AppId`, so it updates the installed program: one entry
under Windows Settings, Apps, now "PhysicRoll". The program stays in the folder it was installed
in (`%LOCALAPPDATA%\Programs\Band Screening`, `UsePreviousAppDir`); a fresh install goes to
`%LOCALAPPDATA%\Programs\PhysicRoll`. `[InstallDelete]` removes the Start menu entry "Band
Screening". The runs stay in `%LOCALAPPDATA%\Band Screening` and are found there.

`smoke_upgrade.py` checks this on GitHub's Windows machine, with the published installer: U1
downloads it and compares its size and SHA-256; U2 installs it; U3 makes a run with the old
program; U3b starts the new installer while the old program runs; U4 installs the new version over
the old; U5 opens the old run in the new program; U6 tries the installer and the uninstaller while
the new program runs; U7 uninstalls; U7b puts the computer back as it was. Before the first release
of the new name six things were to be checked by hand, on a computer with 0.3.0rc1 and at least one
run. What the stage covers of each, and what is left for a person:

| Check | Covered by | Left for a person |
|---|---|---|
| 1. With the old program running, start the new installer: it asks to close the program first. | U3b: run silently, it stops and replaces nothing (U6: the same with the new program running) | the question on the screen, and that "Cancel" and "OK" after quitting the program do what they say |
| 2. Quit the old program, install: the installer calls itself PhysicRoll and proposes no new folder. | U4: the program folder is the old one | the name and the pages the installer shows |
| 3. Start menu: "PhysicRoll" is there and starts the app; "Band Screening" is gone. | U4: the one entry is there, the other gone; U5 starts the program file itself | start the app once from the Start menu |
| 4. Settings, Apps: one entry, "PhysicRoll", with the new version; no "Band Screening". | U4, in the registry, which Settings reads | nothing |
| 5. "Previous runs" lists the earlier runs and opens one; "Open the runs folder" opens `%LOCALAPPDATA%\Band Screening\runs`; no folder `%LOCALAPPDATA%\PhysicRoll` was made; the log says "was called Band Screening before". | U5: the list, the run's summary and report as the app serves them, the folder, the log | look at the opened run on the page; press "Open the runs folder" |
| 6. Uninstall: the program folder and the Start menu entry are gone, the runs are kept. | U7, silently; the uninstall entry too | nothing |

The notes of that release (`docs/releases/<version>.md`) should say in one line that the app was
called Band Screening and that the runs are kept.

## The 3D view on a Windows laptop

The automatic tests draw the 3D view in Chromium without a graphics card. Check it by hand on a laptop
with a real one, once in Edge and once in Chrome (start the app, copy its address into the other
browser). Use the worked examples; nothing of your own is needed. About 30 minutes.

What to try:

1. **Front page.** Turn on "3D view" in the top bar, then choose "Scratches or rub marks". Step 1 opens
   with the mill above the questions and dark strokes on the strip.
2. **Turn and zoom.** Drag the model, use + and −, the three fixed views and "Reset view". Then click
   the model and use the wheel, and the arrow keys. It should follow without a delay.
3. **The four cards.** Steps 1 and 2 (point at a question: its part turns orange), step 3 (select a
   part: its questions open), the result of "Find causes" (select another cause), the result of
   "Check a set-up" (change the pass; colours by limit and by part).
4. **Each choice of "Show".** Battery-foil example, Find causes: "Spray and roll heat" and "Band at the
   exit". A cause result with a spacing that fits a roll: "Mark spacing". Set-up example: "Flatness
   waves" and "Chatter".
5. **The coil.** Set-up example with "Along the coil": press Play, pause, move the slider. The coils
   change size and the line on the speed chart moves along.
6. **Dark scheme.** Windows Settings, Personalisation, Colours, Dark. The model, its labels and its
   colours can still be told apart.
7. **Window sizes.** 1366 x 768, 1920 x 1080 and 2560 x 1440, and Windows scaling at 125 % or 150 % if
   you use it. Nothing is cut off, nothing scrolls sideways.
8. **Off again.** Turn the switch off on each page: the page is the one without 3D. Turn it on, reload:
   it is still on.
9. **Without WebGL.** In Edge or Chrome: Settings, System, turn off "Use graphics acceleration when
   available", restart the browser. The browser may still draw the model, slowly; or the switch says
   "3D is not available on this computer." and the page works as with the switch off. Turn the setting
   on again.
10. **From the part to the form.** Set-up example, step 3: press "Flatness roll (shapemeter)" below the
    model, then a roll in the model itself. The form goes to the first question of that part, which
    lights up for a moment, and the model stays in sight. The same in steps 1 and 2.
11. **From the form to the part.** Click into questions of the form, and go through a few with Tab. The
    part turns orange and its place is marked; the form does not jump and what you type stays. The name
    of the case marks "Not on the mill".
12. **While it computes.** Start "Find causes" and "Check a set-up". After two or three seconds the mill
    runs; the orange parts, the line under the picture and the marked step change together. Try "Back to
    the answers" and turn the switch off and on meanwhile.
13. **Computed values.** Set-up example, "Show": "Computed values". Purple arrows push the rolls apart, blue ones
    pull the strip away on both sides, green ones follow the strip. Select a few lines of the list, click
    an arrow, change the pass and press "Play the route". Every plate can be read and none covers another.
14. **Laps that stick, and an open row.** Choose "Laps that stick before annealing" on the front page and say
    where they stick: the dark mark on the coil changes. Set the exit gauge to 15 µm in step 2 and run it. Open "More about
    this cause" of two rows, then select a third cause: the rows stay as you left them, and the
    picture stays beside the list (1920 x 1080) or above it. "Computed values" shows the pressure on the coil.

What to report back, with the browser and its version, the laptop's graphics card (Task Manager,
Performance, GPU) and the window size:

- How the motion feels: smooth, a little jerky, or slow; and on which card or choice of "Show". While a
  run is computed the processor is busy: say whether the mill of point 12 still runs.
- Any blank or black picture, and what you did just before it. Does it come back after "Reset view" or
  after the switch off and on?
- Whether the message of point 9 was shown, and whether the page still worked.
- Anything hard to read, in the light or the dark scheme, and any fan noise that stays on when nothing
  moves. A screenshot helps.

Without WebGL the app never asks for the 3D library: the switch goes back to off and cannot be turned on,
the message stands beside it, and every answer, result and report is there as usual.

## What the program does

- Data folder: `%LOCALAPPDATA%\PhysicRoll` on Windows (`$XDG_DATA_HOME/physicroll` or
  `~/.local/share/physicroll` elsewhere) with `runs\` (the default runs folder) and `logs\`
  (`band-app.log`, 1 MB × 5, and `crash.log`). The uninstaller leaves it as it is. Where the
  folder of the earlier name exists (`Band Screening`, `band-screening` elsewhere) and the new one
  holds no runs, the program uses the earlier folder in place, for runs, logs and settings, and
  the log says so at the start; nothing is copied, moved or deleted.
- Options: `--runs-dir`, `--port` (default: the last port used, from `settings.json`, when it is
  free, else a free one), `--window auto|edge|browser|none` (`auto`: `"window"` of
  `settings.json` when it is `"edge"` or `"browser"`, else Edge in app mode when Edge is
  installed, else the default browser; SPEC28 A7). Writing `{"window": "browser"}` into
  `settings.json` is the way back to the browser on a computer where the Edge window does not
  suit.
- One instance per data folder: the program holds an operating-system lock on
  `<data>\app.lock` and writes its process id, port and version into it. A second start reads
  the port and asks it `GET /`; when the answer is the band app (status 200, `Server: band-app`)
  it opens a window on that address and ends. A lock file whose lock is free (its program ended,
  crashed or was killed) is simply taken. A lock still held by a program that does not answer as
  the band app within 15 s is never taken: the second start writes an error to the log and ends
  without opening anything.
- It stops through "Quit the app" in its top bar (`POST /api/quit`), by itself when no page has
  been heard from for 15 minutes and no run waits or runs (the page sends `POST /api/alive`
  every 30 s), in Edge mode 10 s after the Edge window closed (once no run is going, and unless a
  page was heard from since), or Ctrl-C / SIGTERM.
- When it stops during a run it waits one second for the run store, then ends the run's pool
  workers (they run from the program folder and would hold its files); the next start lists that
  run as interrupted ("This run was interrupted: the app was closed before it finished. Start it
  again."). On Windows the program is also in a job object that ends its pool workers whenever
  the program ends, also when it is killed; the window it opened (Edge or the browser) and the
  Explorer windows it opens are outside the job and stay open.
- "Open the runs folder" and "Open the log folder" (in "Previous runs"; the log button also on
  the error views that name the log) ask the program to open its own folder in Explorer
  (`POST /api/open-folder` with `{"which": "runs"}` or `{"which": "logs"}`; never a path).
- While it runs it holds a named mutex (`band_desktop.APP_MUTEX`, the installer's `AppMutex`):
  the installer and the uninstaller then ask the person to close it first; run silently, they
  stop without changing the installed program (smoke checks I3 and S7a).
- If the engine's process pool cannot start, the run is computed in one process and the log says
  `process pool failed` (SPEC28 O7). The smoke test fails then.

## Signing (not switched on)

SPEC28 7.11 asks for a signing step behind `if: vars.SIGN_WINDOWS == 'true'`, using Azure
Artifact Signing (formerly Trusted Signing) through its GitHub Action, and the `SignTool` line of
`band-app.iss` used only then. It is **not written into the workflow**: the workflows of this
repository use only actions already pinned in it, and the exact published name, version and
inputs of that action could not be checked when package 7 was built (an unverified action name
in a workflow is worse than none). To be added, when the owner's organisation has a signing
account (SPEC28 O18):

1. In `windows-app.yml`, after "Freeze with PyInstaller" and before "Compile the installer": a
   step with `if: vars.SIGN_WINDOWS == 'true'` that signs `dist\BandScreening\BandScreening.exe`
   with the signing action (its account, certificate profile and endpoint as repository
   variables, its client secret as a repository secret), with a time stamp.
2. In "Compile the installer": when `SIGN_WINDOWS` is on, pass ISCC a sign tool named
   `signtool` (`/S"signtool=<the signing command> $f"`) and remove the `;` before `SignTool=` and
   `SignedUninstaller=` in `band-app.iss`, so the installer and its uninstaller are signed too.
3. After the smoke test: check the signatures (`Get-AuthenticodeSignature`) of the program, the
   installer and the uninstaller, and fail the job on one that is not `Valid`.

Until then the installer is unsigned: Windows may show "Windows protected your PC" (the guide,
`docs/band-app.md` section 1, says what to do).

## Licences

`THIRD-PARTY-NOTICES.md` lists what the installer carries; it is shown by the installer after
the install. When the build collects a new binary (the CI log lists every `.dll`, `.pyd` and
`.exe`), add it there. Inno Setup asks commercial users to buy a licence (SPEC28 O17).
