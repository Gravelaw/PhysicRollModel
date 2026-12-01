# Band app: interface and experience review

> Review of 30 November 2026 by an independent reviewer who had not built the screens. It is the
> input to the interface fixes that follow; nothing in it has been changed in the app yet. The
> roll-force route table (SPEC26 package 3) was built while this review ran and is covered only
> in general.

Reviewed: the repository at commit d2d3fa7, quick profile only, Chromium through Playwright, desktop 1280 x 800 and phone 390 x 844 (touch emulated), light and dark theme. No code was changed and nothing was committed.

The screenshots the findings name were taken during the review and are not kept in the repository; the file names below identify the screen and the width each finding was seen at. Prefixes: A = find causes, B = check a set-up, C = along the coil, D = things going wrong, E = keyboard, F = dark theme and phone audit, P/BP/CP = phone. Ignore `A25` to `A32` (taken at headings inside closed folds) and the three `CP04-*-phone` files (scrolled to the wrong element).

Sizes are measured in the browser: page heights are `scrollHeight` in CSS pixels; a "screen" is 800 px on desktop and 844 px on the phone.

Measured run times on this machine (quick): blank cause run 10 s, battery-foil example 12 to 17 s, set-up example 20 s, set-up with "Along the coil" 28 s, the second step 127 s.

---

## 1. The ten findings that would improve the app most

### 1. Result pages are 10 to 21 screens long and the way back is the last control on the page

- **Where:** both result pages, desktop and phone.
- **What the user meets:** one long scroll with no contents list and no fixed controls.

  | Result | Desktop | Phone |
  |---|---|---|
  | Find causes, battery-foil example | 8,176 px (10 screens) | 15,261 px (18 screens) |
  | Set-up example | 6,950 px | 12,798 px |
  | Set-up with "Along the coil" | 9,863 px | 17,667 px (21 screens) |
  | Set-up after the second step | 10,877 px | not measured |

  "Change the answers" sits in the last card "Take it with you": at y = 8,087 on desktop and y = 17,586 on the phone. The first screen of a result holds no control that leads back to the answers. "Along the coil" starts at y = 3,030 (desktop) and 5,404 (phone) and nothing above it says it is there. On the phone the shortlist itself starts at y = 1,315 because the trust panel is stacked above it.
- **Why it costs them:** the most common loop (read, change one value, run again) needs 10 to 21 screens of scrolling each time, and a card the user asked for (the coil run) can be missed.
- **One change:** give the result page the same sticky bar the steps have. One row: "Change the answers", then jump chips for the cards of this result (Shortlist, Where, Check next, Trust; or Table, What moves it, Along the coil, Trust), then "Report". On the phone the chips scroll sideways in one 44 px row. Move the shortlist above the trust panel on the phone.
- **Effort:** medium.
- **Shots:** `A21-result-top-desktop.png`, `A37-result-take-it-with-you-desktop.png`, `A21-result-top-phone.png`, `A22-result-the-shortlist-phone.png`, `C13-along-card-top-phone.png`, `P24-setup-result-top-phone.png`.

### 2. "How far to trust this" is a wall of 37 to 52 notes

- **Where:** both result pages, desktop and phone.
- **What the user meets:** a flat list of sentences, each with a "What to do" line.

  | Result | Notes | Words | Height desktop | Height phone |
  |---|---|---|---|---|
  | Find causes example | 37 | 1,380 | 2,992 px | about 5,600 px |
  | Set-up with "Along the coil" | 52 | 1,813 | 3,848 px | 7,292 px (8.6 screens) |

  That is 37 to 41 % of the page. Six or seven notes end "What to do: No action." Several say the same thing in different words: "The roll-gap numbers come from the experimental foil model.", "A roll-gap result was computed by the experimental foil model.", "At this foil gauge the roll gap comes from an experimental model with no benchmark; its numbers are order of magnitude only."
- **Why it costs them:** the two or three notes that change how a number should be read ("Do not lean on the chatter result") are buried among notes that need nothing. A reader with little patience skips the whole card, including those.
- **One change:** show only the notes that ask the user to do or avoid something, at most five, and fold the rest under one line: "32 more notes on this case; none needs action". Merge the duplicates in the plain layer. Keep "Always true" (four lines) visible: it is the standing statement. Print keeps everything open, as the print style sheet already does for folds.
- **Effort:** small for the fold, medium for merging duplicates.
- **Shots:** `A36-result-how-far-to-trust-this-desktop.png`, `A37-result-take-it-with-you-desktop.png`, `B22-setup-trust-desktop.png`, `A36-result-how-far-to-trust-this-phone.png`.

### 3. Answering a "what to check next" item gives no visible response

- **Where:** find-causes result, card "What to check next", desktop and phone.
- **What the user meets:** "I have checked this" opens the question in place (good). After choosing an answer nothing changes on screen. An "Update the result" bar does appear, in two places, both off screen: at the end of the shortlist card (about 900 px above the answered item in the test) and at the end of the list (about 850 px below). After the update the page reloads at the top with the same headline and no line saying what changed. The list has 13 items in no stated order, does not say which causes an item separates, and still lists an item whose question the user has already answered (item 2 opened with "Yes" already chosen in the example).
- **Why it costs them:** this card is the reason to come back to the tool from the shop floor. The user answers, sees nothing, and cannot tell whether the answer counted.
- **One change:** put "Update the result" and "Discard" inside the opened answer block, directly under the answer. After the update, land on the shortlist and show one line above it, for example: "Changed by your answer: Blocked or weak coolant nozzle 19 to 21; Roll-grinding feed lines no longer fits." Mark answered items as answered, or drop them from the list.
- **Effort:** small for the button, medium for the change line.
- **Shots:** `A41-checknext-open-desktop.png`, `A42-checknext-answered-desktop.png`, `A43-checknext-update-button-desktop.png`, `A45-checknext-updated-desktop.png`.

### 4. A run that takes minutes gives no progress, cannot be stopped, and finishes silently

- **Where:** waiting view and what follows it, both ways in, desktop and phone.
- **What the user meets:**
  - The waiting view lists four to six steps but never marks the current one; only a seconds counter moves. The set-up waiting view gives no expected time on a first run.
  - Under the list on the cause path: "This quick run leaves out: the heat-share and spray-coefficient sensitivity table ...; the fine roll-gap grid: 128 cells instead of 256 ..." (118 words of model detail).
  - A running job has no "Stop" (the code offers "Cancel this run" only while queued). The second step ran 127 s here and can run "roughly 75 s to 4 minutes".
  - The text says "You can leave the page; the run stays under Previous runs." After leaving, nothing shows that a run is going or done: the tab title stays "Band screening", the "Previous runs" button carries no mark, no message appears when it finishes (checked 25 s after the run ended).
  - When the second step finishes the page opens at y = 0 of a 10,877 px page; the two new cards start at y = 2,751.
  - Reopening the table run later still shows "Not computed yet: it is its own step, because it takes minutes." with the compute button, although the computed run exists under it in "Previous runs".
- **Why it costs them:** the user cannot tell a slow run from a stuck one, cannot back out of a four-minute run started by mistake, and after doing something else has to remember to come back and look.
- **One change:** show "about 20 s on the last run of this kind" with a bar filled by elapsed time against that figure (the app already forms the estimate for the second step). While any run is active put a small "running, 45 s" mark on the "Previous runs" button, and on completion change the tab title to "Done - Band screening" and offer "Open the result". Open a finished second step at "What moves the closest limits". On the table run replace the offer with "Computed 07:06: open it".
- **Effort:** medium.
- **Shots:** `A08-running-1s-desktop.png`, `B31-sens-waiting-45s-desktop.png`, `D40-left-waiting-page-desktop.png`, `D41-left-waiting-page-after-finish-desktop.png`, `B21-setup-second-step-offer-desktop.png`, `B33-previous-runs-with-sens-desktop.png`, `P23-setup-waiting-phone.png`.

### 5. Worked examples are hidden in the last step, and loading one replaces every answer without asking

- **Where:** step "Your mill" (step 3 of find causes, step 2 of check a set-up), desktop and phone.
- **What the user meets:** the front screen offers no example. The examples are radio cards 3 to 8 of nine under "Starting point", mixed with two mill presets and "Open a case file". A first-time user answers steps 1 and 2 first, then meets them. Choosing one replaces the answers of all steps at once: in the test "Marks across the strip" in step 1 became "Lengthwise bands at 2 positions" with no question and no undo. On the phone the nine cards fill y = 380 to 2,119, so "The key mill values" starts 2.6 screens down, and the confirmation "Loaded "Worked example: ..."" is rendered 341 px above the visible area (page at scroll 559), so the tap seems to do nothing.
- **Why it costs them:** the fastest way to understand the tool is the hardest to find, and it can destroy ten minutes of typed answers.
- **One change:** one text line under the two front cards: "or look at a worked example: bands on battery foil, checking a battery-foil route, following a pass along its coil". In the step, shrink "Starting point" to one line with a select ("Start from: Typical foil mill"). When answers exist, ask before replacing ("This replaces 3 answers you gave") and show the "Loaded" notice where the user is looking.
- **Effort:** medium.
- **Shots:** `A07-step3-blank-desktop.png`, `A12-step3-example-picked-desktop.png`, `P09-step3-blank-phone.png`, `CP03-setup-example-picked-phone.png`.

### 6. Input steps are one field per row, each with three "where this value comes from" radios

- **Where:** "What are you rolling?" and "Your mill", and the folds of the set-up path, desktop and phone.
- **What the user meets:** every value is a block of label, help line, a 152 px input, and the radios "Measured / Estimated / Left at the typical value". On desktop the four pass values take 600 px in a column 798 px wide. Fold sizes:

  | Fold | Fields | Desktop | Phone |
  |---|---|---|---|
  | How a coil is run | 13 | 2,132 px | 2,995 px |
  | The reel drives (the same nine questions for unwind, then again for rewind) | about 19 | 2,737 px | 3,595 px |
  | What the product must meet | 13 | 2,117 px | 3,431 px |
  | More details (75 more values), one flat list | 75 | not measured | adds about 14,500 px (page 5,314 to 19,859 px) |

  On the phone each radio label is 20 px tall (three per field, 41 fields on step 2 with "More details" open), below any tap-size guideline. The radio also shows a stale state after an edit (bug 1 in section 4).
- **Why it costs them:** entering a mill's own values, which is what raises the trust level, means scrolling through thousands of pixels and hitting 20 px targets.
- **One change:** lay fields out two across on desktop (entry and exit gauge side by side, unwind beside rewind). Replace the three radios by one small control at the right of the unit that reads "typical" and turns to "estimated" when the value is edited, with "measured" one tap away. Split "More details" into the sub-groups it already has (their headings exist), each its own fold.
- **Effort:** medium.
- **Shots:** `A05-step2-blank-desktop.png`, `P07-step2-pass-phone.png`, `C04-step2-fold-the-reel-drives-desktop.png`, `P13-step3-more-open-phone.png`, `P21-coil-fold-open-phone.png`.

### 7. Result sentences are written for the report, not for the screen, and leak internal words

- **Where:** result headlines, row details, the second-step cards, option lists; both ways in.
- **What the user meets (quoted):**
  - Set-up headline, 53 words in bold: "On F2, 30 → 18 µm, the last checked pass, the margin closest to an entered or published limit: Thickness against the tolerance: 3.76 to 6.64 % against at most 3 % (published); outside the limit for each estimate, by 0.757 to 3.64 percentage points, at a held screw position, no gauge control credited." 809 characters come before the first control of that page.
  - Source keys and code names: "(BF-S2, read as EX)", "TM-LC18, read as VP", "PK-S1, read as F", "PQF-TZZB1203, read as full_text", "[PT-T1, PT-T2]", "(limitations.md)" (a file name, not a link).
  - Raw values: "This cause expects: False (same place).", "multiples [7]", "must be >= 0".
  - Model words with no explanation on the page: "window", "re-solved state", "none used up in range", "no link in the model no window: a gap of the model", "friction from the tool's unfitted placeholder law", "As last accepted:", "The tool accepts these inputs."
  - The offer of the second step, 105 words: "It re-solves F2, 30 → 18 µm, 62 to 92 times, up to 4 at a time: every setting of the list moved by two steps each way (50 states, with the operating point) ..."
  - The box "Two ends, each an assumption of the tool." (118 words) appears word for word in both second-step cards, and a third version in "Along the coil".
  - A "details" fold of one row is a single 180-word paragraph. An opened "Along the coil" row (the reels) is 2,104 px of sentences.
- **Why it costs them:** the user must read 50 words to learn "thickness is outside its tolerance on the last pass". The source keys mean nothing to them and make the page look unfinished.
- **One change:** a screen sentence per result with a hard length: "F2 (30 → 18 µm): thickness 3.8 to 6.6 % against ±3 %: outside." The conditions ("at a held screw position, no gauge control credited") go on the line below in small type, where the table row already has them. Replace source keys by the standard's name or drop them from the screen (they stay in the report). Show the "Two ends" box once, in the first card, and refer to it. Offer text: "Takes about 2 to 5 minutes. Shows which settings move the closest limits and how far each can go." with the counts behind "how it is computed".
- **Effort:** medium (text in the plain layer; no layout work).
- **Shots:** `B12-setup-result-top-desktop.png`, `B17-setup-row-details-desktop.png`, `B21-setup-second-step-offer-desktop.png`, `B35-sens-moves-desktop.png`, `B38-sens-howfar-2-desktop.png`, `A40-shortlist-bar-open-desktop.png`, `C18-along-row-reels-open-desktop.png`, `B08-setup-step1-mustmeet-open-desktop.png`.

### 8. Two charts on the find-causes result cannot be read

- **Where:** cards "Temperature" and "Thinner or thicker", desktop and phone.
- **What the user meets:**
  - "Temperature" on the phone is the desktop drawing scaled to 340 px: its text is 6 to 8 px high on screen. The other drawings have a phone version; this one does not.
  - Its pass labels read "0.26, 0.135, 85, 50, 30 (final), 50, 25 (final)": the first two are millimetres, the rest micrometres, no unit shown, and no axis title. The value labels "72 °C" and "73 °C" sit on top of the dashed limit line and its caption. Two bar shades are used with no explanation.
  - "Thinner or thicker": the label in the hatched area is cut off as "not credi" in all four small charts. Tick text is 9 to 10 px high on desktop. The ticks use the same mixed units ("0.26" over "135 µm").
- **Why it costs them:** the owner's requirement is that graphs are "good and clear to look at". These two are the weakest on either result page, and the unit mix can mislead.
- **One change:** draw both with the chart parts used by "Along the coil" (14 px text, own phone layout, direct labels). Label passes by name or as "260 → 135 µm", always in µm. Keep value labels clear of the limit line. Give the hatched area a legend entry "not credible, left out" instead of text inside it.
- **Effort:** medium.
- **Shots:** `F08-cause-temperature-phone.png`, `F08-cause-temperature-desktop-dark.png`, `A34-result-thinner-or-thicker-desktop.png`, `A34-result-thinner-or-thicker-phone.png`.

### 9. "Check a set-up" still speaks and looks like "find causes"

- **Where:** both steps of the set-up path, desktop and phone.
- **What the user meets:**
  - Under "The pass under study" the fields are named "Entry gauge of the pass where the bands show" and "Exit gauge of the pass where the bands show". The error text repeats it.
  - "Your mill" shows the spray-header drawing with the legend "Band you saw (solid)", nozzle marking, and key values whose help speaks of "stripe heights".
  - The app title is "Band screening" on both paths. A run without a name is listed as "default foil mill".
  - On the phone the one required answer, "Which product is it?", comes after the route: at y = 3,101 with the example's seven passes.
  - The run bar on desktop grows to three lines (86 px): "Ready to check. It includes "Along the coil" for F2: on the worked example that adds about 13 s to a quick run and about 39 s to a detailed one (measured on the development machine; an estimate, not a promise). What moves it is offered on the result, as its own step." The same sentence is repeated in the side panel.
- **Why it costs them:** a user who came to check a set-up has no bands. The wording makes them doubt they are on the right path, and half of "Your mill" is about a question they did not ask.
- **One change:** labels by way in ("Entry gauge of the pass under study"). On the set-up path put the product first and fold "Spray header" closed. Shorten the run-bar line to "Ready. Includes "Along the coil" (about 13 s more)."
- **Effort:** small to medium.
- **Shots:** `B01-setup-step1-blank-desktop.png`, `D10-setup-run-blank-error-desktop.png`, `B02-setup-step2-blank-desktop.png`, `C04-step2-fold-how-a-coil-is-run-desktop.png`, `CP05-setup-step1-example-phone.png`.

### 10. Nothing protects answers in progress, and the browser's back button leaves the app

- **Where:** whole app, desktop and phone.
- **What the user meets:**
  - The app has one address and adds no history entries. The browser's back button leaves it (in the test: to `about:blank`).
  - Coming back or reloading shows the front screen; every answer not yet run is gone. No warning is shown on leaving.
  - "New screening" in the header clears all answers at once with no question.
  - From "Change the answers", and from "Go to this question" in an "Along the coil" row, there is no "Back to the result": the only way back without running again is "Previous runs".
- **Why it costs them:** on a phone the back gesture is a reflex. One swipe on step 3 loses everything entered.
- **One change:** push a history entry for front, each step and each result (the run id) so Back moves one screen. Keep the unsent answers in the browser's session storage and restore them on load. Ask before "New screening" when answers exist. Add "Back to the result" to the notice "These are the answers of the run ...".
- **Effort:** medium.
- **Shots:** `D25-after-browser-back-desktop.png`, `D30-change-answers-landing-desktop.png`, `C22-goto-question-desktop.png`.

---

## 2. Remaining findings, by journey

### A. Find causes

| # | Mark | Where | What the user meets | Change | Effort | Shots |
|---|---|---|---|---|---|---|
| A1 | slows the user | Step 1, yes/no questions | 8 of the 10 "ask first" questions end their help with the same sentence: "Answer yes, no, or leave it at "Don't know / not checked"." The three chips already say it. Step 1 with stripes is 2,864 px desktop, 4,944 px phone. | Delete the sentence. | small | `A04-step1-questions-desktop.png` |
| A2 | polish | Side panel | "The tool accepts these inputs." and "As last accepted:" do not say what they mean (the inputs passed the check; the summary is from before the red answer). | "No problems found." and "Before the answer marked in red:". | small | `A02-step1-blank-desktop.png`, `D21-exit-thicker-than-entry-desktop.png` |
| A3 | polish | Step 2, empty route | An empty route still shows nine column heads and a row of the three radios beside "Add a pass". | Show only "Add a pass" until a pass exists. | small | `A06-step2-route-blank-desktop.png` |
| A4 | polish | Step 2, product | The search box is 256 px with a browser-default look and a cut placeholder "Type to search, for example ba"; the list under it is 616 px. | Same width and style as the list; placeholder "Search products". | small | `A05-step2-blank-desktop.png` |
| A5 | slows the user | Route table, desktop | The pass-name column is about 76 px: names show as "S1 0.260", "ALT1 0.0". (The table is being reworked; reported as a general point only.) | Wider name column, or the name on its own line as the phone layout has. | small | `A16-step2-example-route-desktop.png` |
| A6 | polish | Result, first card, desktop | When no cause leads, the headline is a 49-word bold paragraph. The trust panel is taller than the text beside it, leaving about 200 px of empty card. | Headline "Nothing stands out yet." with the rest in normal weight; let the limitations line fill the gap or put the trust panel under a fold "Why not higher?" closed. | small | `A10-result-blank-top-desktop.png` |
| A7 | slows the user | Shortlist, a bar opened | The details open in place and add 1,569 px, pushing the other bars away. One line reads "Matches (counts): ... You saw: Some always there, some come and go. This cause expects: Always there, along the whole coil.", which looks like a mismatch marked as a match. | Open the first three matches and fold the rest; add the reason when a partial answer counts as a match. | small | `A40-shortlist-bar-open-desktop.png` |
| A8 | polish | "What to check next" | The last item has no button, only "(no question in the form for this)". Below the add-on list one sentence names ten more groups in quotes. | Drop items with no question into "Other checks" at the end; turn the sentence into a fold "More you can add (10)". | small | `A24-result-what-to-check-next-desktop.png`, `A33-result-what-if-desktop.png` |
| A9 | polish | "Where across the width", phone | The letters N, S, E, V above the strip stack and touch at 390 px. | Stagger on two fixed rows or show letters only in the legend on the phone. | small | `A23-result-where-across-the-width-phone.png` |
| A10 | polish | Previous runs | Runs of the same example have identical names; times are in UTC; no way to rename or remove; the drawer has no label for which way in a cause run used. | Local time, "today 08:05"; add the changed value to the name of a re-run ("exit speed 700"). | small | `D01-previous-runs-drawer-desktop.png`, `BP13-previous-runs-phone.png` |
| A11 | polish | Step buttons | "Next" and "Back" are plain buttons at the end of the step; "Run the screening" is the dark primary button and always visible, so step 1 invites running before steps 2 and 3. At 800 px height the "Next" button of step 1 sits partly under the bar. | Keep run always available, but put "Next: ..." into the bar as the primary action until the last step. | small | `A02-step1-blank-desktop.png` |

### B. Check a set-up

| # | Mark | Where | What the user meets | Change | Effort | Shots |
|---|---|---|---|---|---|---|
| B1 | polish | Pass buttons | Each shows counts as icon and number only (for example a tick 7, a triangle 1, a cross 3). No tooltip and no text for a screen reader (no title or label on the button). The legend is in the card above. | Label "7 within, 1 close, 3 outside" as tooltip and accessible name. | small | `B14-setup-passes-desktop.png` |
| B2 | slows the user | Row "details", phone | The word "details" is 12.8 px in a target 19 px high, 12 times per pass. | Make the whole row the fold, or a 44 px high target. | small | `BP16-setup-rows-mill-phone.png` |
| B3 | polish | Top of the result | The six-mark legend is 2 lines of badges before any table; the line "Route: S1 → S2 → ... Left out, not on this route: ALT1, ALT2. The last pass is not doubled. The route: the route as entered." is four statements in small type. | Legend behind "What the marks mean"; route line as "5 passes checked, 2 left out". | small | `B12-setup-result-top-desktop.png` |
| B4 | polish | "How far each setting can go", desktop | Blocks are laid three across with unequal heights; speed and oil temperature have two sub-rows, so their neighbours leave tall empty cards. | One block per row with the bar at full width, as the guide describes. | small | `B38-sens-howfar-2-desktop.png` |
| B5 | slows the user | "What the product must meet" | Options of the class list end in " — PQF-TZZB1203, read as full_text" and " — BF-S2, read as excerpt". | Option text: standard, class and tolerance only. | small | `B08-setup-step1-mustmeet-open-desktop.png` |
| B6 | polish | Folds | Four looks for the same idea: a grey bar ("More details"), a white card with a status dot ("How a coil is run"), a blue text link ("details"), a title with the triangle after it ("The coil ▸"). | One fold style for groups, one for row details; triangle always in front. | medium | `C04-step2-fold-how-a-coil-is-run-desktop.png`, `B19-setup-cannot-say-open-desktop.png`, `C13-along-card-top-desktop.png` |

### C. Along the coil

| # | Mark | Where | What the user meets | Change | Effort | Shots |
|---|---|---|---|---|---|---|
| C1 | slows the user | The six rows | Each closed row carries one sentence of 40 to 75 words ("Closest entered limit, friction held and friction from the tool's unfitted placeholder law: 61.3 kW against the main-drive power curve of 650 kW (entered) at 10 m/s (600 m/min), 90.6 % of it left (...)"). The card is 2,832 px and 1,268 words. | One fact per row ("Main drive: 61 kW of 650 kW, 91 % left"); the rest in the opened row. The phone's three-line cut is a good stop-gap. | medium | `C13-along-card-top-desktop.png`, `C13-along-card-top-phone.png` |
| C2 | polish | Bending chart | Nine or more points fall within about 20 px at the start and at the end; each is a 7 to 8 px target. On the phone one point cannot be picked. The speed chart has magnified start and end panels; this chart has none. | Reuse the magnified panels, or let a tap pick the nearest point and step with arrows. | medium | `C16-along-chart-bending-phone.png` |
| C3 | polish | Charts, desktop | Charts stop at 720 px in a card 1,114 px wide; lines are told apart only by the legend below. | Label the two lines at their right end. | small | `C16-along-chart-bending-desktop.png` |

### D. Things going wrong

| # | Mark | Where | What the user meets | Change | Effort | Shots |
|---|---|---|---|---|---|---|
| D1 | polish | Invalid value | The message is correct and in the right place, but 45 words long and names the field three times: "The answer to "Exit gauge of the pass where the bands show" is not accepted: "Exit gauge of the pass where the bands show" must be below "Entry gauge of the pass where the bands show". Check the value and its unit, or set it back to "Don't know"." A negative value gives "must be >= 0". | "Exit gauge (80 µm) must be below the entry gauge (50 µm)." and "must be 0 or more". | small | `D21-exit-thicker-than-entry-desktop.png`, `D23-run-with-error-phone.png` |
| D2 | slows the user | Red answer on another step | With a red answer in step 2, step 3 shows step 2 as done (green) and the bar says "Fix the answer marked in red before running." with nothing red in sight. Pressing run does jump to the field. | Red mark on the step button; make the bar message a link to the field. | small | `D22-step3-with-pending-error-desktop.png` |
| D3 | polish | Phone, edited value | The hint "Typical value: 30 µm." appears directly under the input and touches its border. | Normal spacing. | small | `D23-run-with-error-phone.png` |

### E. Keyboard, contrast, tap size

| # | Mark | Where | What the user meets | Change | Effort | Shots |
|---|---|---|---|---|---|---|
| E1 | slows the user | Step 1, strip drawing | Each of the 28 nozzles is a tab stop, so 28 presses pass the drawing before the band field. Step 1 with stripes has 108 focusable elements (62 after grouping radios). | One tab stop for the drawing, arrow keys inside. | medium | `E03-step1-focus-deep-desktop.png` |
| E2 | slows the user | Set-up result | 150 tab stops, 68 of them chart points. | Same: one stop per chart. | medium | `E05-result-focus-desktop.png` |
| E3 | slows the user | Focus after an action | Choosing a picture with Space redraws the step and drops focus to the page start; closing "Previous runs" with Escape does the same instead of returning to its button. | Restore focus to the control used. | small | `E02-step1-focus-picture-desktop.png` |
| E4 | polish | Pass buttons | They are marked up as tabs but arrow keys do nothing; Tab and Enter work. | Arrow keys, or plain buttons. | small | `E06-result-tab-focus-desktop.png` |
| E5 | polish | Contrast | An automated check of every text node found one item under 4.5 : 1: the badge "computed, no limit" at 4.32 : 1 (12.8 px, phone, light theme). Dark theme: none. | Darken that blue by one step. | small | `C13-along-card-top-phone.png` |
| E6 | slows the user | Tap size, phone | Under 24 px: the provenance radio labels (20 px high), nozzles (9 x 9 px; the typed list is the fallback), "details" (19 px), the pass links S1 to F2 in the summary (21 x 30 px), chart points (8 x 8 px). Chips are 36 px, buttons 40 px. | See findings 6, B2, C2; give the pass links 44 px rows. | small | `P07-step2-pass-phone.png`, `P11-step3-header-phone.png` |

---

## 3. What works well and should be kept

- **The front screen.** One question, two picture cards, nothing to read first. Tab reaches the first card in one press.
- **Step 1.** Pictures for the direction of the marks; every question starts at "Don't know"; a short "ask first" set with the rest folded; about 210 characters of text before the first control.
- **The strip drawing.** It has a real phone version (fewer ticks, stacked legend, 14 px text), and its tooltips work on hover, on tap and on keyboard focus (`P04-step1-drawing-phone.png`, `C21-chart-tip-phone.png`). Glossary words with a dotted underline open on tap (`P20-glossary-tap-phone.png`).
- **Blocking errors.** Pressing run with a missing or wrong answer jumps to the step, scrolls to the field, puts focus in it, shows the message in red under it and repeats it in the bar; the required product carries a "needed" tag before any error (`D10-setup-run-blank-error-desktop.png`).
- **The status marks.** Word, icon and colour always together, the same six on the table, the pass buttons and the coil rows; the margin bar with its limit line; the small tags "entered", "published", "computed by the tool" (`B16-setup-rows-mill-desktop.png`).
- **The add-on cards.** Their pattern is the model for the rest of the result: one headline sentence, the chart, one line on how to read it, one caveat, then "Details, and the chart as a list" (`A51-addon-flatness-open-desktop.png`, `A53-addon-control-open-phone.png`).
- **The "Along the coil" charts.** Speed against time with the start and end magnified, phase names on the chart, limit lines labelled on the line, 14 px text on both sizes (`C15-along-chart-speed-desktop.png`).
- **Fold summaries that say their state.** "○ not filled in: "Along the coil" is not computed" and "● 11 values entered; enough for the timeline".
- **"Needs: ..." with "Go to this question"** in a coil row: it opens the right step and fold and focuses the field.
- **"Change what you want to solve"** keeps the answers and says so: "Your answers are kept: choose a card to go on."
- **Dark theme.** Complete, including charts and badges; no contrast failures (`F05-cause-shortlist-desktop-dark.png`, `F10-setup-table-desktop-dark.png`, `F12-along-bending-desktop-dark.png`).
- **Phone layouts.** Short step names ("1. See, 2. Rolling, 3. Mill"), the route as one block per pass, table rows stacked with the bar under the name, the run-bar text hidden unless it is an error, no sideways scrolling on any page.
- **The visible focus ring** (3 px, on every control tested), and focus placed on the result heading when a result opens.
- **The time figure on the second-step button**: "Compute what moves it (roughly 75 s to 4 minutes)".

### Conflicts between findings, and how I would settle them

- **Less text against the statement that a result is not a verdict.** Keep exactly these: the one-line statement at the top of each result (the boxed line on the cause path, the orange-bar line on the set-up path), the one line at the head of each card that shows a ranking or a margin, and "Always true". Remove the repeats around them: the cause result says it six times, three of them in the first 300 px (the headline clause "This is a shortlist from a screening model, not a finding.", the boxed line, the header subtitle). Drop the clause from the headline; the boxed line directly under it stays. The header subtitle is hidden on the phone already, so the in-card line must not be the one removed.
- **Folding the trust notes against "must stay visible".** The statement stays; the case notes fold. A note that changes how one shown number should be read belongs next to that number (the chatter note beside the chatter row), not in a list at the end.
- **A shorter screen against a complete printout.** Fold on screen, open in print; the print style sheet already opens folds.
- **Fewer tab stops against keyboard access to every chart point.** One tab stop per drawing with arrow keys inside keeps every point reachable.
- **Examples on the front screen against "one question and nothing else".** One line of text links under the cards, no third card.
- **A fixed result bar against screen space on the phone.** One 44 px row; if that is too much, a single "Contents" button that opens the list.
- **Short row sentences against the conditions the engine attaches** ("at a held screw position, no gauge control credited"). The condition stays, on its own small line under the value, as the table rows already do; it leaves the headline.

---

## 4. Plain bugs

1. **Stale "where this value comes from" radio.** After typing a new value the radio still shows "Left at the typical value" while the side panel already counts "0 values measured, 1 estimated". It corrects itself when the step is drawn again (leave and return). `D31-value-changed-desktop.png`, `D33-provenance-after-return-desktop.png`.
2. **Alloy shows the word "placeholder".** On a blank start from the typical foil mill the alloy field holds the literal value "placeholder". `A06-step2-route-blank-desktop.png`.
3. **Band position silently changed.** Typing 5000 mm on a 1,200 mm strip adds a band at 1200 with no message. `D20-band-out-of-range-desktop.png`.
4. **Cut-off chart label.** "not credi" in all four "Thinner or thicker" charts, desktop and phone. `A34-result-thinner-or-thicker-desktop.png`.
5. **Temperature chart on the phone.** Text 6 to 8 px high; value labels overlap the limit line; pass labels mix mm and µm with no unit (the mix is also in "Thinner or thicker"). `F08-cause-temperature-phone.png`, `F08-cause-temperature-desktop-dark.png`.
6. **Cause-path field names on the set-up path.** "Entry/Exit gauge of the pass where the bands show" under "The pass under study", also inside the error text. `B01-setup-step1-blank-desktop.png`.
7. **"Not computed yet" after it was computed.** The table run keeps offering the second step although its computed run exists. `B21-setup-second-step-offer-desktop.png`, `B33-previous-runs-with-sens-desktop.png`.
8. **Raw values in the shortlist details.** "This cause expects: False (same place).", "multiples [7]". The band the user entered at 473 mm from the strip edge is quoted as "You saw: Bands at 623 mm" (a different origin, 150 mm apart) while the drawing on the same page uses 473. `A40-shortlist-bar-open-desktop.png`.
9. **Internal source keys in user text.** "read as full_text", "read as EX", "read as VP", "PQF-TZZB1203", "[PT-T1, PT-T2]"; "(limitations.md)" is named but cannot be opened from the page. `B17-setup-row-details-desktop.png`, `A21-result-top-desktop.png`.
10. **Focus dropped.** After choosing a picture by keyboard and after closing "Previous runs" with Escape, focus goes to the page start.
11. **"Loaded ..." notice off screen on the phone** when an example is chosen (drawn 341 px above the visible area). `CP03-setup-example-picked-phone.png`.

---

## 5. What I could not check, and why

- **Detailed runs.** Only the quick profile was run; "Run in detail" takes minutes and was not pressed.
- **"What if" > "Try it"**: the card was looked at, the what-if result was not run. (One what-if was produced through "Update the result".)
- **Print and exports.** "Print a one-page summary", "Open the full engineering report", "Download the case file" and "Download the result" were not opened.
- **"Open a case file".** Needs a file dialog; not exercised.
- **The queue.** "Waiting to start", the place in the queue and "Cancel this run" need two runs at once; not exercised. That a running job has no stop control is read from the page source and from the waiting views seen.
- **A failed run.** The internal-error and "summary could not be built" screens were not provoked.
- **Real devices and other browsers.** Touch was emulated in Chromium at 390 px; no real phone, no Safari or Firefox, no tablet widths (600 to 860 px), no 200 % zoom.
- **Screen readers.** Only roles, labels and focus were inspected; nothing was listened to.
- **The route table in depth**, as instructed (it is being reworked).
- **Contrast inside drawings.** The contrast check covered page text; text and marks inside SVG drawings were judged by eye only.

**Note on how the app was run.** The server was started as instructed and was stopped twice from outside my session while I worked ("Stopping the band app." in its log; another process on the machine was running band-app tests at the time). I then started it through a four-line launcher, `scripts/uxsrv.py`, which calls `physicroll.band_app.main` from the worktree with `--runs-dir`, `--no-browser` and `--port 8791`. It is stopped; `pgrep -af "spawn_main|band_app|uxsrv"` shows nothing of mine left. Runs are in `runs/`; the Playwright scripts are in `scripts/`. The worktree is unchanged (`git status` clean).

---

## 6. What was done about it (status on 1 December 2026)

The review was worked through in five packages on the work branch. Each package was checked on
desktop (1366 px) and on a 390 px phone before it was accepted, and no committed result changed
in any of them (the page and the plain-language layer changed; the engine's results did not).

| Finding | Done in | What stands now |
|---|---|---|
| 1. Long result pages, way back at the end | 22eec10 | A fixed bar on both results: "Change the answers", jump chips, "Report". The set-up example went from 7,119 to 3,987 px on desktop. |
| 2. Wall of trust notes | 22eec10, 5ef9156 | Five notes shown, chosen by rank (unreliable or rough results first); the rest behind one fold in two groups. |
| 3. No response to a "check next" answer | 22eec10 | Update and discard under the answer; a line above the shortlist says what changed. |
| 4. Waiting for a run | 859ca56 | Expected time from the last run of the same kind, a mark on "Previous runs", "Done" in the tab title. **Stopping a started run is not built** (see below). |
| 5. Worked examples hidden, answers replaced without asking | 859ca56 | Three links on the front screen; "Start from" is one select; a question before answers are replaced. |
| 6. One field per row, three radios each | 2c8d3a2 | Paired fields two across on desktop; one origin control; "More details" in ten folds. |
| 7. Report sentences on screen | 22eec10, 5ef9156 | Short headlines with the conditions below; comparisons and units in words; passes in µm. |
| 8. Two unreadable charts | 656ca72, d0f2276 | Both redrawn; no chart text under 12 px on screen anywhere. |
| 9. Set-up check speaking like find-causes | 656ca72 | Its own wordings, title and run name; product first. |
| 10. Answers not protected, Back leaves the app | 859ca56, 22eec10 | History entries per screen; unsent answers kept over a reload; "Back to the result". |

Section 2: A1, A3, A5, D1, D3, E1 in 2c8d3a2; A2, A10, A11, D2 in 859ca56; A4, E3 in 656ca72;
A8, B3, C1 in 22eec10; A6, A7, A9, B1, B2, B4, B5, B6, C2, C3, E2, E4, E5, E6 in d0f2276.
Section 4, bugs 1 to 11: 656ca72. The README's app images were retaken in 3c864c6.

**Still open.**
- **Stopping a started run.** The engine runs in a thread of the server and starts its own
  worker processes, so a run cannot be cut off safely without passing a cancel check into the
  engine (or running each run in its own process group, which makes set-up runs slower). The
  owner decided on 1 December 2026 not to build it now. The guide says a started run cannot be
  stopped from the page.
- **Trust-note ranking by words.** The engine gives its notes no severity, so
  `band_plain.note_rank` matches words in each note. A new note whose wording matches no
  pattern lands in the middle rank; give it a pattern when one is added.
- **Not measured for text size:** the compact strip in the what-if comparison and the
  spray-rows view (no worked example shows them).
- **The points of section 5** (detailed runs, print and exports, the queue, a failed run, real
  devices and other browsers, screen readers) are as unchecked as before.

One thing that looks like an error and is not: on a blank set-up check the page's input check
answers with HTTP 400 and "Choose the product: the limits come from it." until a product is
chosen. That is the check's normal answer for a missing required value, and the browser console
lists it.
