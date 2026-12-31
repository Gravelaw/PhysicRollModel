"""Issue 88: nothing a user could read on a result before the shorter first screen is lost.

``tests/fixtures/page_text/before-b207915.json.gz`` holds every sentence readable on the result
pages of the eleven worked examples and of one run per rule-based kind, every fold open, as the
app drew them at commit b207915 (before the first screen was shortened). Each must still be on
the page with every fold open, or be named in ``REPEATS`` with the text that still says it. Two
changes are told apart from a loss by the test itself: a number shown in the unit it is entered
in (``in_entered_units``), and a long sentence that is several lines of a fold (``in_parts``).

It is a browser test because the page's text is formed in the page: the adapter's summary holds
the parts, but the joins, the units, the counts and what a fold holds are written by the page's
script, so a test on the summary would not see a part the page stopped drawing.

Made from an untouched checkout of the commit, this file copied into its ``tests_browser``:
``BAND_PAGE_TEXT_WRITE=<file> python -m unittest tests_browser.test_nothing_lost``. A later
change that rewords a sentence on purpose adds it to ``REPEATS``; the fixture is not remade.
"""
from decimal import Decimal
import gzip
import json
import os
from pathlib import Path
import re
import shutil
import unittest
from unittest import mock

from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from tests import before_a12
from tests_browser import fixtures
from tests_browser.base import BrowserCase

FIXTURE = (Path(__file__).resolve().parents[1] / 'tests' / 'fixtures' / 'page_text'
           / 'before-b207915.json.gz')
# issue 88, family 2 (the rows): the results of the new kind and of the looks of issue 101, read
# before the rows were shortened (``fixtures.fault_runs``)
FIXTURE_ROWS = FIXTURE.with_name('before-3f65a2d.json.gz')
WRITE = os.environ.get('BAND_PAGE_TEXT_WRITE')
OLD_RESULTS = tuple(n for n in fixtures.DEMOS
                    if (before_a12.RESULTS / f'{n}.result.json.gz').exists())
# one run per rule-based kind: the kind and the answers given (question, value of the choice)
KIND_RUNS = {
    'holes': [('particle_at_hole', 'true'), ('holes_larger', 'false'),
              ('gone_after_wr_change', 'false')],
    'edge': [('edge_fault_type', '"burr"'), ('burr_same_face', 'true'), ('edge_sides', '"one"')],
    'coil': [('coil_look', '"soft_loose"'), ('worse_at_higher_speed', 'true')],
    'thickness': [('thickness_pattern', '"regular"'), ('repeat_changes', 'false')],
    'scratch': [('scratch_look', '"short_dashes"'), ('mirror_image', 'true')],
    'spots': [('spot_look', '"black_spots"'), ('wiper_cleaning', 'true')],
    'wrinkle': [('fold_direction', '"at_angle"'), ('fold_ironed', 'true')],
    'matt_side': [('matt_look', '"two_gloss"'), ('follows_oil_applicator', 'true')],
    'after_anneal': [('anneal_look', '"stuck_laps"'), ('anneal_place', '"in_lane"')],
}
# what depends on the run and not on the result: its time and its place in the list
RUN_DEPENDENT = re.compile(r'\(\d+ s\)|\b\d\d:\d\d\b|\b20\d\d-\d\d-\d\d\b'
                           # the offer of "What moves it" is timed from how long this run took
                           r'|\broughly \d+ (?:s\b|to \d)|\bjust took \d')
# {sentence no longer drawn: the text on the same page that still says it, or a tuple of them}
REPEATS = {
    # the title of the marks, a heading now
    'Closest to an entered or published limit, per checked pass:':
        'Closest entered or published limit, per checked pass',
    # said behind every pass, now once under the marks (and in each pass's own table)
    'friction 0.0300, as entered': 'Friction on every checked pass: 0.0300, as entered.',
    # issue 101: thickness and spots have computed lines beside their rules now
    'Published rules, no model;': 'Published rules; the computed lines decide nothing.',
    'nothing compared with plant data.': 'Nothing compared with plant data.',
    'it runs no model.': 'no model decides which cause fits.',
    # issue 101: one more look, and one more pattern, speak against these causes
    'the catalogue defines it as a dark film, so a white stain speaks against it.':
        'so a white stain or bright spots speak against it.',
    'That another pattern (head and tail, slow drift) speaks against it is our reading:':
        'That another pattern (head and tail, slow drift, irregular) speaks against it is our '
        'reading:',
    # issue 88, family 3: a set-up row's tags stand on its line, its full words in its fold
    'outside the limit for each estimate Thickness against the tolerance closest on '
    'this pass':
        'outside the limit for each estimate Thickness against the tolerance',
    'outside the limit for each estimate Thickness against the tolerance closest on '
    'this pass rests on the flow stress':
        'outside the limit for each estimate Thickness against the tolerance',
    "within the limit Drive power against the mill's maximum rests on the flow stress":
        "within the limit Drive power against the mill's maximum",
    "within the limit Roll and strip speed against the mill's maximum rests on the "
    'flow stress':
        "within the limit Roll and strip speed against the mill's maximum",
    'depends on the friction within the range your force allows Bending for a flat '
    'strip against the bending range rests on the flow stress':
        'depends on the friction within the range your force allows Bending for a '
        'flat strip against the bending range',
    'outside the limit for each estimate Work rolls touching outside the strip rests '
    'on the flow stress':
        'touching Work rolls outside the strip rests on the flow stress',
    'no published limit or no model':
        'no limit that applies, or no model',
    # issue 88, family 8: a run whose values a person entered is not called synthetic
    'The inputs are synthetic or typical values, not your mill\'s measured values.':
        'The mill values are typical or example values, or are not marked as your own mill\'s.',
}
# Not lost: these said that three rows are within, close to or outside a limit that does not apply
# to them. The owner decided on 2026-12-22 that they are not compared; what the page says instead.
NOT_COMPARED = {
    'outside S3 Herringbone (pass reduction against the published bands):':
        'no comparison: the tool applies the band only to Al-Mg alloys with 2 % Mg or more '
        "Herringbone (pass reduction against the tool's band)",
    'outside 260 → 133 µm (proposed) Herringbone (pass reduction against the '
    'published bands):':
        'no comparison: the tool applies the band only to Al-Mg alloys with 2 % Mg or more '
        "Herringbone (pass reduction against the tool's band)",
    'outside 133 → 68.4 µm (proposed) Herringbone (pass reduction against the '
    'published bands):':
        'no comparison: the tool applies the band only to Al-Mg alloys with 2 % Mg or more '
        "Herringbone (pass reduction against the tool's band)",
    'outside 68.4 → 35.1 µm (proposed) Herringbone (pass reduction against the '
    'published bands):':
        'no comparison: the tool applies the band only to Al-Mg alloys with 2 % Mg or more '
        "Herringbone (pass reduction against the tool's band)",
    'outside by 1.18 percentage points (2.94 % of the limit)':
        'no comparison: the tool applies the band only to Al-Mg alloys with 2 % Mg or more '
        "Herringbone (pass reduction against the tool's band)",
    'outside by 8.71 percentage points (21.8 % of the limit)':
        'no comparison: the tool applies the band only to Al-Mg alloys with 2 % Mg or more '
        "Herringbone (pass reduction against the tool's band)",
    'Outside the limit by 8.71 percentage points, 21.8 % of the limit.':
        'no comparison: the tool applies the band only to Al-Mg alloys with 2 % Mg or more '
        "Herringbone (pass reduction against the tool's band)",
    'at the limit, which counts as within it Herringbone (pass reduction against the '
    'published bands)':
        'no comparison: the tool applies the band only to Al-Mg alloys with 2 % Mg or more '
        "Herringbone (pass reduction against the tool's band)",
    'outside the limit Herringbone (pass reduction against the published bands)':
        'no comparison: the tool applies the band only to Al-Mg alloys with 2 % Mg or more '
        "Herringbone (pass reduction against the tool's band)",
    'none:':
        'no comparison: the tool applies the band only to Al-Mg alloys with 2 % Mg or more '
        "Herringbone (pass reduction against the tool's band)",
    'at the limit':
        'no comparison: the tool applies the band only to Al-Mg alloys with 2 % Mg or more '
        "Herringbone (pass reduction against the tool's band)",
    'At the limit, which counts as within it.':
        'no comparison: the tool applies the band only to Al-Mg alloys with 2 % Mg or more '
        "Herringbone (pass reduction against the tool's band)",
    '40 % against at most 40 % published':
        '40 % beside band 40 to 45 %',
    '48.7 % against at most 40 % published':
        '48.7 % beside band 40 to 45 %',
    'limit at most 40 %, published:':
        'the onset band, 40 to 45 % reduction (our reading of one laboratory series), is applied '
        'only to Al-Mg alloys with 2 % Mg or more',
    'the published onset band of 0.40 to 0.45 reduction.':
        'the onset band, 40 to 45 % reduction (our reading of one laboratory series), is applied '
        'only to Al-Mg alloys with 2 % Mg or more',
    "within the limit Skidding (forward slip against the screen's threshold)":
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    "within the limit Skidding (forward slip against the screen's threshold) rests on"
    ' the flow stress':
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    'within the limit:':
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    'room 30.3 percentage points':
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    '30.3 percentage points.':
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    'room 42.7 percentage points':
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    '42.7 percentage points.':
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    'room 28.3 to 33.8 percentage points':
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    'at 0.0283, within the limit, 28.3 percentage points of room;':
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    'at 0.0334, within the limit, 33.8 percentage points of room.':
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    'limit at least 0.5 %, a threshold the tool sets, not published or checked.':
        'The threshold is at least 0.5 %, a threshold the tool sets, not published or'
        ' checked.',
    '30.8 %;':
        'gives a forward slip of 30.8 %',
    '43.2 %;':
        'gives a forward slip of 43.2 %',
    'within the limit, less than 10 % of the limit left Strength and elongation':
        'no comparison: enter the tensile strength Strength and elongation',
    'room 5 MPa (2.86 % of the limit)':
        'no comparison: enter the tensile strength Strength and elongation',
    '5 MPa, 2.86 % of the limit.':
        'no comparison: enter the tensile strength Strength and elongation',
    'limit at least 175 MPa, published:':
        'the minimum is 175 MPa, published:',
    'A check of the entered value, not a computed strength.':
        'The flow stress is not a tensile strength.',
    'lowering the exit gauge of the pass by about 5.31 µm (29.5 %) (with the work '
    'rolls touching outside the strip) brings it back (linear estimate, not checked),'
    ' but the same move first uses up herringbone (pass reduction against the '
    'published bands).':
        'but the same move first uses up bending for a flat strip against the bending'
        ' range',
    'at the limit, which counts as within it Herringbone (pass reduction against the '
    'published bands) on F2 none:':
        'Unwind reel tension against its range on F2',
    'more room, 1.2 percentage points':
        'Unwind reel tension against its range on F2',
    'the exit speed, the entry tension, the exit tension, the oil inlet temperature, '
    'the work-roll bending, an added parabolic work-roll camber (on radius), the '
    "spray level (as its heat-transfer coefficient, which the header's flow exponent "
    'links to the flow), the coolant temperature, the work-roll radius (regrind), the'
    ' work-roll roughness, the strip temperature at the entry coil.':
        'Unwind reel tension against its range on F2',
    '↓ down ends here (checked) none:':
        'lowered by about 1.58 µm (8.75 %)',
    'a margin is at its limit':
        'lowered by about 1.58 µm (8.75 %)',
    'it cannot fall without using up herringbone (pass reduction against the '
    'published bands), which is at its limit at the operating point.':
        'lowered by about 1.58 µm (8.75 %)',
    'Beside it, against a limit the tool computes itself:':
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    'raising it by about 6.59 µm (36.6 %) uses up skidding (forward slip against the '
    "screen's threshold) (linear estimate).":
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    '30.8 % against at least 0.5 % threshold set by the tool':
        'gives a forward slip of 30.8 %',
    '34.3 % against at least 0.5 % threshold set by the tool':
        'gives a forward slip of 34.3 %',
    '43.2 % against at least 0.5 % threshold set by the tool':
        'gives a forward slip of 43.2 %',
    '180 MPa against at least 175 MPa published':
        '180 MPa beside at least 175 MPa published',
}
REPEATS.update(NOT_COMPARED)
# issue 88, family 4: a "how to read" paragraph is a short text now, its marks are the lines of the
# fold under it
HOW_TO_READ = {
    'The bar is the margin as a share of the limit:':
        'The bar is the margin as a share of the limit.',
    'to the right of the middle line the room left, to the left how far the value is past it '
    '(a "›" marks more than the whole limit).':
        'A "‹" or "›" at the end of a bar marks more than the whole limit.',
    'For each margin at risk, the settings that move it most, each for the smaller step of the run '
    'with the other settings held.':
        'Each setting is moved by the smaller step of the run, with the other settings held.',
    'The arrow and the bar say what raising the setting by that step does:':
        'The arrow and the bar say what raising the setting by that step does.',
    'up and to the right more room to the limit, down and to the left less;':
        'Up and to the right: more room to the limit. Down and to the left: less.',
    'bars compare the settings of one margin.': 'Bars compare the settings of one margin.',
    'Solid to where a margin is used up (end mark), solid to the end of the range when none is '
    'used up there, light where it is used up by an amount not known;':
        'Light: a margin is used up by an amount not known.',
    'nothing is drawn where there is no window.': 'Nothing is drawn where there is no window.',
    'The exit strip speed against the time from the start of threading.':
        'The line is the exit strip speed against the time from the start of threading.',
    'Points are the phase boundaries of the table;':
        'Points are the phase boundaries of the table.',
    'between them the speed is a straight line (constant acceleration).':
        'Between them the speed is a straight line (constant acceleration).',
    'Start and End show the start and the end magnified, each with its own time axis;':
        'Start and End show the start and the end magnified, each with its own time axis.',
    'on paper they are printed under the whole coil.':
        'On paper they are printed under the whole coil.',
    'The dashed line is the end of the bender range you entered, where it is in sight;':
        'The dashed line is the end of the bender range you entered, where it is in sight.',
    'the small panel below is the roll crown.': 'The small panel below is the roll crown.',
    'Each friction end has its own chart;': 'Each friction end has its own chart.',
    'an end that is not formed is named, not drawn.':
        'An end that is not formed is named, not drawn.',
    'The exit gauge change at a held screw position as the entry tension falls from its run value '
    '(right) to zero (left), one line per gauge response;':
        'The line is the exit gauge change at a held screw position as the entry tension falls '
        'from its run value (right) to zero (left).',
    "the gauge budget's linear estimate;": "Dotted: the gauge budget's linear estimate.",
    'the dashed line:': "Dashed: the product's thickness tolerance.",
    'the settings and values that recur from state to state;':
        'the settings and values that recur from state to state.',
    'columns:': 'Columns: the states of the coil, threading to the heel.',
    'the tool has no model of it (the reason is in its tooltip).':
        'the tool has no model of it. The reason is in its tooltip.',
    'the setting does not belong to that state;': 'the setting does not belong to that state.',
    'a blank cell:': 'A blank cell: the record gives no value of it there.',
    'A comparison, not a verdict.': 'This is a comparison, not a judgement of your recipe.',
    'Each pass rises from its entry dot to its exit dot;': 'A pass rises from entry to exit dot.',
    "a dashed fall is a wait you entered, cooled by the tool's own coil model (not compared with "
    'a mill).':
        'A dashed fall is a wait you entered, cooled by a model not compared with a mill.',
    'the strip seen from above with the spray header over it.':
        'The strip is seen from above, with the spray header over it.',
    'Solid bars are the bands you saw;': 'Solid bars are the bands you saw.',
    'outlined boxes with a letter are where the model puts a candidate;':
        'Outlined boxes with a letter are where the model puts a candidate.',
    'the line above shows where the roll grows.': 'The line above shows where the roll grows.',
    'each bar is one possible cause of stripes along the strip (lengthwise bands).':
        'You described stripes along the strip (lengthwise bands).',
    'each bar is one possible cause of marks across the strip (transverse marks).':
        'You described marks across the strip (transverse marks).',
    'bars left of zero do not fit.': 'bars left of zero do not.',
    'Select a bar for the details.': 'Select one for the details.',
    'one small chart per quantity, passes from thickest (left) to thinnest (right).':
        'One small chart per quantity, passes from thickest (left) to thinnest (right).',
    'Hatched passes are not credible or have no roll-gap result and are left out.':
        'Hatched passes are left out: not credible, or no roll-gap result.',
    'Change one or two values of this run and see what the model says would change.':
        'Change one or two values of this run.',
    'This is what the model says would change, not what will happen on the mill.':
        'The result is what the model says would change, not what will happen on the mill.',
    'an answer speaks for it and none against.': 'an answer for it, none against.',
    'no answer speaks to it yet.': 'no answer yet.',
    'an answer speaks against it.': 'one against.',
}
HOW_TO_READ.update({f'each row is a cause published for {k}.': f'Causes published for {k}.'
                    for k in ('holes', 'edge faults', 'a badly wound coil', 'thickness that varies',
                              'scratches or rub marks', 'spots, dirt or stains',
                              'wrinkles or creases', 'the matt side of doubled foil',
                              'faults after annealing')})
REPEATS.update(HOW_TO_READ)
# issue 88, family 6: the checks of a band result are one list, by the standing of their cause; a
# check without a question says so on its own row, not under a heading "Other checks"
CHECKS = {
    'Other checks': 'No question in the form: note what you find.',
    'No question in the form for this one:': 'No question in the form: note what you find.',
}
# the mark "answered" stood before the long text; it stands after the cause's name now
# (``test_first_screen`` holds that every answered check has it), the long text in the fold
CHECKS.update({'✓ answered ' + x: x for x in (
    'Log the coolant valve states against the shapemeter zones and the band appearance times;',
    'Compare the online shapemeter flatness with the offline sag of a sample laid flat (front '
    'tension masks the true shape at foil gauge).',
    'Inspect the mark morphology (chevron);',
    'Measure the pitch at the start and end of the coil:',
    'Stone the strip and measure the mark pitch at two steady speeds:')})
# a foil mill is cooled with rolling oil (SPEC29 A8, below)
CHECKS['✓ answered Spray footprint check (pattern paper or water test) and header inspection;'] = (
    "Spray footprint check (pattern paper and the mill's own coolant, at standstill) and header "
    'inspection;')
REPEATS.update(CHECKS)
# issue 88, family 5: the computed blocks. A sentence of 40 to 90 words is two now, or its second
# half is a line of the fold; the names of the two estimates of the roll model are said in words
COMPUTED = {
    # the friction stripe's caveat and (below) the roll stack's said this of their own cards. Each
    # now says it of its own estimate only: entries of their groups in step 3 do reach the scores
    'it never changes the scores.': 'the stripe estimate itself never changes the scores.',
    'As the exit gauge falls (0.135 -> 0.018 mm, 260 → 135 µm, 135 → 85 µm, 85 → 50 µm, 50 → 30 '
    'µm, 50 → 25 µm (alternative route), 30 → 18 µm):':
        'As the exit gauge falls (0.135 to 0.018 mm, 260 → 135 µm, 135 → 85 µm, 85 → 50 µm, 50 → '
        '30 µm, 50 → 25 µm (alternative route), 30 → 18 µm):',
    'The net sign is not known (gap A2).': 'The net sign is not known.',
    "9 of the 41 checked values lie outside the mill's data sheet;":
        "9 of the 41 checked values lie outside the mill's data sheet.",
    'the furthest:': 'The furthest: on the pass',
    'torque per work roll, power at the rolls, strip speed, backup roll diameter, thickest entry '
    'gauge of the route, thinnest exit gauge of the route, exit coil mass, exit coil diameter, '
    'entry coil diameter, entry coil mass, exit coil core, tilt for a level strip (roll model).':
        'thinnest exit gauge of the route. Also not checked, no limit entered: exit coil mass, '
        'exit coil diameter, entry coil diameter, entry coil mass, exit coil core, tilt for a '
        'level strip (roll model).',
    'Depending on how strongly strip tension acts, which nobody has measured for this case, the '
    'gauge at the strip centre is between 0.055 and 0.52 µm thicker than 25 mm from the edge, and '
    'the work rolls touch outside the strip (the roll kiss) with 54.4 to 61.1 kN in total (both '
    'sides).':
        'Depending on how strongly strip tension acts, which nobody has measured for this case, '
        'the gauge at the strip centre is between 0.055 and 0.52 µm thicker than 25 mm from the '
        'edge. The work rolls touch outside the strip (the roll kiss) with 54.4 to 61.1 kN in '
        'total (both sides).',
    'The rolls stop touching above about 27.6 to 29.5 kN of bending per chock, or with about 12 to '
    '12.6 µm or more added work-roll crown (on the radius), or a strip wider than about 1.44 m.':
        'The rolls stop touching above about 27.6 to 29.5 kN of bending per chock. They also stop '
        'with about 12 to 12.6 µm or more added work-roll crown (on the radius), or with a strip '
        'wider than about 1.44 m.',
    'Nothing here changes the shortlist.':
        'The roll-stack result itself changes nothing in the shortlist.',
    '54.4 kN at the pointwise level (4.51 % of the screw load, over 130 mm at each side);':
        '54.4 kN if strip tension acts strongly on the gauge (4.51 % of the screw load, over 130 '
        'mm at each side);',
    '61.1 kN at the kernel level (4.98 % of the screw load, over 130 mm at each side).':
        '61.1 kN if strip tension acts weakly on the gauge (4.98 % of the screw load, over 130 mm '
        'at each side).',
    '+111 kN per chock at the pointwise level;':
        '+111 kN per chock if strip tension acts strongly on the gauge;',
    '+114 kN per chock at the kernel level.':
        '+114 kN per chock if strip tension acts weakly on the gauge.',
    'the last 25 mm come out longer than the mean by 143 to 1340 I-units at the two levels.':
        'the last 25 mm come out longer than the mean by 143 to 1340 I-units in the two estimates.',
    'A second estimate, not a corrected value:': 'A second estimate, not a corrected value.',
    'neither is checked on a mill;': 'Neither is checked on a mill;',
    'At the final gauge of 12 µm the standards allow at most 6 to 15 pinholes per m², by standard '
    'and grade:':
        'At the final gauge of 12 µm the standards allow at most 6 to 15 pinholes per m², by '
        'standard and grade.',
    'limits the product must meet;': 'Published limits the product must meet, not a model:',
    'the tool does not predict pinholes.': 'the tool does not predict pinholes, and a coil',
    'Computed figures, no limits:': ', no limits. Not counted in the marks above.',
    'A screening of one coil run from the values entered:': 'A screening of one coil run, computed',
    'not a record of the mill and not a verdict.':
        'not a record of the mill, and not counted in the marks above.',
    'largest motor speed"), the unwind reel motor\'s maximum torque at the motor shaft (the '
    'question "Unwind reel:':
        'the unwind reel motor\'s maximum torque at the motor shaft (the question "Unwind reel:',
    'largest motor speed"), the rewind reel motor\'s maximum torque at the motor shaft (the '
    'question "Rewind reel:':
        'the rewind reel motor\'s maximum torque at the motor shaft (the question "Rewind reel:',
    'torque per work roll 541 N m to 661 N m, motor power 27.8 kW at 4 m/s (240 m/min) to 61.3 kW '
    'at 10 m/s (600 m/min);':
        'torque per work roll 0.541 to 0.661 kN·m, motor power 27.8 kW at 240 m/min to 61.3 kW at '
        '600 m/min;',
    'torque per work roll 686 N m to 1.07 kN m, motor power 19.5 kW at 2 m/s (120 m/min) to 70.9 '
    'kW at 10 m/s (600 m/min);':
        'torque per work roll 0.686 kN·m to 1.07 kN·m, motor power 19.5 kW at 120 m/min to 70.9 kW '
        'at 600 m/min;',
    'Computed figures, if the control did not correct it:':
        ', if the control did not correct it. The tool has no gauge control over time',
    'the tool has no gauge control over time, and the screw is taken to stay at its run position.':
        'The tool has no gauge control over time, and the screw is taken to stay at its run '
        'position.',
    'not a set-up for a mill and not a verdict.': 'not a set-up for a mill and not a judgement.',
    'The tool proposes 4 passes from 260 µm to 18 µm, the fewest within the limits that stop a '
    'pass;':
        'The tool proposes 4 passes from 260 µm to 18 µm, the fewest within the limits that stop a '
        'pass.',
    'what binds (stops a pass going further):': 'What binds (stops a pass going further):',
    'the coil limit (80 °C) ends it.': 'What ends it: the coil limit (80 °C).',
    'Closest to a blocking limit:': 'Closest to a limit that stops a pass:',
    # SPEC29 A9: the herringbone band of the search is not for the example's AA1235, so no mark
    '4 marks outside a marking tier on the proposed passes (each pass says which);':
        'The reduction is shown beside the herringbone band of 40 % and is not compared:',
    'a marking tier does not block.': 'so the search does not judge it.',
    'Fewest passes, the entered mill limits and the published product limit blocking:':
        'Fewest passes, the entered mill limits and the published product limit stopping a pass:',
    "the entered mill limits, the published product limit, the roll-gap model's range and the "
    'herringbone band blocking:':
        "the entered mill limits, the published product limit and the roll-gap model's range "
        'stopping a pass:',
    '38 with no window, 8 outside the window the tool computes, 24 inside the window the tool '
    'computes (a comparison, not a verdict).':
        '42 with no window, 6 outside the window the tool computes, 21 inside the window the tool '
        'computes (a comparison, not a judgement).',
    "Your route is evaluated here at the search's level only (nominal roll-gap solves with the "
    "search's tiers).":
        "Your route is evaluated here at the search's level only (roll-gap runs at the values "
        "entered, with the search's limits).",
    'if the screw stays at its run position, the strip of 35.1 → 18 µm (proposed) would come out '
    '5.34 % thicker with the gap open (roll force 1.55 MN) and 3.68 % thicker with the work rolls '
    'touching outside the strip, if strip tension acts strongly on the gauge (roll force 1.61 '
    'MN).':
        '35.1 → 18 µm would come out 5.34 % thicker with the gap open (roll force 1550 kN) and '
        '3.68 % thicker with the work rolls touching outside the strip, if strip tension acts '
        'strongly on the gauge (roll force 1610 kN).',
}
COMPUTED.update({f'Up to {x} % was within the limits that stop a pass;':
                 f'Up to {x} % was within the limits that stop a pass. What ends it:'
                 for x in ('60', '59.1', '53')})
REPEATS.update(COMPUTED)
# issue 88, family 7: "What moves it" and the windows: a statement's first line is short, its full
# sentence and its conditions are its fold; a caveat of the card stands once at its head; a list is a
# list; one name for each friction end
_SPRAY = ("the spray level (as its heat-transfer coefficient, which the header's flow exponent links to "
          'the flow)')
MOVES = {
    'outside the limit for each estimate Thickness against the tolerance:':
        'outside the limit for each estimate Thickness against the tolerance',
    'outside the limit Rewind reel tension against its range:':
        'outside the limit Rewind reel tension against its range',
    'no setting of the list brings it back within its limit inside the range searched (linear '
    'estimates).':
        'No setting of the list brings it back within its limit inside the range searched (linear '
        'estimates).',
    # the friction as the rest of the page shows it, and the ends under their names of the windows
    'Friction at this pass is your value 0.03;': 'Friction at this pass is your value 0.0300;',
    '"friction does not change with speed";': '"friction held";',
    '"friction changes as the tool\'s unfitted placeholder law" (-0.00204 per m/s at this pass).':
        '"friction from the tool\'s unfitted placeholder law" (-0.00204 per m/s at this pass).',
    'Raising the exit gauge of the pass by +2 % (0.36 µm):':
        'Raising the exit gauge of the pass by 2 % (0.36 µm) lowers the margin by 0.0933',
    'less room, 0.0933 percentage points': 'lowers the margin by 0.0933 percentage points',
    'Raising the work-roll radius (regrind) by +2 % (2.7 mm):':
        'Raising the work-roll radius (regrind) by 2 % (2.7 mm) raises the margin by 0.0616',
    'more room, 0.0616 percentage points': 'raises the margin by 0.0616 percentage points',
    "Raising the oil inlet temperature by +2 K (friction from the tool's unfitted placeholder "
    'law):':
        'Raising the oil inlet temperature by 2 K raises the margin by 0.0535 percentage points '
        "(1.78 % of the limit) (the two steps agree) (with friction from the tool's unfitted "
        'placeholder law).',
    'more room, 0.0535 percentage points': 'raises the margin by 0.0535 percentage points',
    'Raising the exit tension by +2 % (0.84 MPa):':
        'Raising the exit tension by 2 % (0.84 MPa) raises the margin by 18.1 N',
    'more room, 0.0181 kN': 'raises the margin by 18.1 N',
    'Raising the entry tension by +2 % (0.76 MPa):':
        'Raising the entry tension by 2 % (0.76 MPa) raises the margin by 27.4 N',
    'more room, 0.0274 kN': 'raises the margin by 27.4 N',
    'more room, 22.8 kN per chock': 'raises the margin by 22.8 kN per chock',
    'less room, 17.9 kN per chock': 'lowers the margin by 17.9 kN per chock',
    'less room, 16.2 kN per chock': 'lowers the margin by 16.2 kN per chock',
    # the settings that do not move a margin: a list
    'no link in the model (a gap of the model that says nothing about the mill):':
        'No link in the model (a gap of the model that says nothing about the mill):',
    'no effect at this point (below what the model resolves):':
        'No effect at this point (below what the model resolves):',
    'the strip temperature at the entry coil;': 'the strip temperature at the entry coil',
    'the coolant temperature.': 'the coolant temperature',
    'the exit speed, the entry tension, the oil inlet temperature, the work-roll bending, an added '
    f'parabolic work-roll camber (on radius), {_SPRAY}, the coolant temperature, the work-roll radius '
    '(regrind), the work-roll roughness, the strip temperature at the entry coil.': _SPRAY,
    'the exit speed, the exit tension, the exit gauge of the pass, the oil inlet temperature, the '
    f'work-roll bending, an added parabolic work-roll camber (on radius), {_SPRAY}, the coolant '
    'temperature, the work-roll radius (regrind), the work-roll roughness, the strip temperature at '
    'the entry coil.': _SPRAY,
    'Every window below is among the other margins, ended only by a margin against an entered or '
    'published limit.':
        'Every window is among the other margins, ended only by a margin against an entered or '
        'published limit.',
    # the two friction ends, once at the head of each card
    'Two ends of friction, each an assumption of the tool:':
        'Two ends, each an assumption of the tool.',
    'see the box above.': 'see the friction ends above.',
    'Two ends, one row each:': 'Read the rows of one setting together:',
    "the tool's two assumptions on friction (see the box above).":
        'Two ends, each an assumption of the tool.',
    'Read them together.': 'Read the rows of one setting together: see the friction ends above.',
    'The exit gauge of the pass now 18 µm': 'The exit gauge now 18 µm changes the product gauge',
    'The work-roll camber (added, parabolic, on radius) now 0 µm':
        'The added work-roll camber (parabolic, on radius) now 0 µm',
    'The work-roll radius (regrind) now 135 mm':
        'The work-roll radius (regrind, half the diameter you enter) now 135 mm',
    'The strip temperature at the entry coil now 40 °C': 'The entry coil temperature now 40 °C',
    'it can rise or fall to either end of the range searched (1700 W/m2K to 5100 W/m2K, a search '
    'range of 50 % either way) without using up a margin against an entered or published limit, '
    'checked by one re-solved state at each end.':
        'it can rise or fall to either end of the range searched (1700 W/(m²·K) to 5100 W/(m²·K), a '
        'search range of 50 % either way) without using up a margin against an entered or published '
        'limit, checked by one re-solved state at each end.',
    # "not established" stood for two window statuses
    'not established a row that had a margin at the operating point cannot be assessed in the check '
    'state, so the window ends there.':
        'a limit drops out a row that had a margin at the operating point cannot be assessed in the '
        'check state, so the window ends there.',
}
REPEATS.update(MOVES)
# issue 88, family 10: the trust notes. A sentence that ended at a semicolon or a colon ends with a
# full stop now, word for word the same
CUT = (
    'At this foil gauge the roll gap comes from the experimental foil model, which has no '
    'benchmark:',
    'its numbers (roll force, forward slip and what is computed from them) are order of '
    'magnitude only.',
    'The oil film, friction, metal strength and strip temperature across the width were worked '
    'out as differences from a healthy spray header;',
    'they change no other result.',
    'The spray cooling value is an average around the roll;',
    'Do not read the spray comparison as agreement;',
    'a roll temperature scan or camber fixes the value for your mill.',
    'the shortlist uses the standard level.',
    'The fans overlap more than nozzle makers recommend (1.1 to 1.5 nozzle pitches);',
    'The page shows what each zone of the shapemeter you described would show for the modelled '
    'bands:',
    'The strip temperature scan you gave is used to show flatness as measured hot and after '
    'cooling;',
    'the scan is your input, not worked out by the tool.',
    'a match does not show what your mill measured.',
    'On the directly sprayed patch published oil values are 4 kW/m²K to 14 kW/m²K;',
    'your coefficient is an average around the roll and compares with them only through the '
    'wetted arc (the question "How much of the roll circumference do the sprays wet?"), which '
    'is not entered.',
    'The mark pitch fits no simple count of marks around the work roll, but it would fit a '
    'pattern left by a vibrating grinder;',
    "without the grinder's speeds that cannot be ruled out.",
    'Each nozzle cools more in the middle of its fan than at its edges;',
    'the shape used is a stand-in, because no measured fan profile is published.',
    'Whether the band after a spray zone closes is loose or tight depends on whether the oil on '
    'that lane stops with the cooling:',
    'the two bounds (oil held, oil following the valves) give opposite signs.',
    'The power of this foil pass comes from a roll-gap model that overstates the slip;',
    'with the strip tension included it changes a band little.',
    'Within a small step of load or bending, the length over which the work rolls touch changed;',
    'that value is an average over the step.',
    'The exit gauge is below 20 µm, outside the range where the foil roll-gap model was probed;',
    'its numbers are unvalidated.',
    'At this gauge the work rolls may touch outside the strip;',
    'that contact is not modelled and was taken as zero.',
    'A change of the roll gap setting moves the gauge by less than a tenth of itself:',
    'the strip, not the gap, sets the gauge here.',
    'A kiss stiffness from the roll stack is shown beside the gauge sensitivities;',
    'they still use the value entered or zero.',
    'Read the times and lengths as what follows from the speeds, ramps and coil sizes entered;',
    'nothing of the strip or the rolls is solved along them.',
    'The friction of at least one pass was worked out from the roll force you logged for it, in '
    'a screening roll-gap model;',
    'it depends on the flow stress you gave.',
    'Read that friction with its flow-stress dependence (shown per pass);',
    'where the work rolls touch outside the strip it is too high.',
    'The nozzles are not all the same distance apart:',
    'a band gap is compared with the distance between the real nozzles nearest its two ends, '
    'not with one spacing.',
)
REPEATS.update({s: s[0].upper() + s[1:-1] + ('.' if s[-1] in ';:' else s[-1]) for s in CUT})
REPEATS.update({s: v.replace('metal strength', 'flow stress') for s, v in REPEATS.items()
                if isinstance(v, str) and 'metal strength' in v})
# a sentence that is two or three now, or part of a note for several reasons: every one of them
REPEATS.update({
    'LOW if the inputs are synthetic, if any "ask first" mill value is left at the typical '
    'value or the mill values are not marked as your own, if fewer than half of the "ask first" '
    'observations are answered or no orientation is given, if nothing leads, if the roll-gap '
    'model could not compute the pass or its result is not credible, or if a part of the '
    'screening failed.':
        ('LOW if the inputs are synthetic.',
         'LOW if any "ask first" mill value is left at the typical value or the mill values are '
         'not marked as your own.',
         'LOW if fewer than half of the "ask first" observations are answered or no orientation '
         'is given.',
         'LOW if nothing leads.',
         'LOW if the roll-gap model could not compute the pass or its result is not credible.',
         'LOW if a part of the screening failed.'),
    'MODERATE if 50-79 % of the "ask first" observations are answered, if causes tie for the '
    'lead or the leader is less than 3 points ahead of the next cause of the same kind, or if '
    'the experimental foil roll-gap model, an extended roll-gap range, closed-gap rolling or a '
    'literature alloy suggestion is involved.':
        ('MODERATE if 50 to 79 % of the "ask first" observations are answered.',
         'MODERATE if causes tie for the lead or the leader is less than 3 points ahead of the '
         'next cause of the same kind.',
         'MODERATE if the experimental foil roll-gap model, an extended roll-gap range, '
         'closed-gap rolling or a literature alloy suggestion is involved.'),
    "The model's chatter frequency is above the limit where its strip-span model holds, so the "
    'chatter result is not reliable here.':
        ("The model's chatter frequency is above the limit where its strip-span model holds.",
         'The chatter result is therefore not reliable here.'),
    'At this gauge the work rolls may touch beside the strip (closed-gap rolling), which the '
    'tool does not model;':
        ('At this gauge the work rolls may touch beside the strip (closed-gap rolling).',
         'The tool does not model this: it assumes an open gap.'),
    'The page shows how much a local difference in friction across the width would mark the '
    'strip, as a rough linear estimate;':
        ('The page shows how much a local difference in friction across the width would mark '
         'the strip.',
         'It is a rough linear estimate and does not change the scores.'),
    'it does not change the scores.':
        ('It is a rough linear estimate and does not change the scores.',),
    'The second estimate gives less than half the tension effect the standard level uses, so '
    'the band would be larger than shown by the standard level.':
        ('The second estimate gives less than half the tension effect the standard level uses.',
         'With it, the band would be larger than the standard level shows.'),
    'Whether the sum makes the strip loose or tight depends on how much of the roll temperature '
    'reaches the oil, which nobody has measured.':
        ('Whether the sum makes the strip loose or tight depends on how much of the roll '
         'temperature reaches the oil.',
         'Nobody has measured that.'),
    'Besides the roll growth, the page shows what a hot roll stripe does through the oil film, '
    'the softer metal and the strip temperature, each on its own and summed;':
        ('Besides the roll growth, the page shows what a hot roll stripe does through the oil '
         'film, the softer metal and the strip temperature.',
         'Each is shown on its own and summed.'),
    'the published value is an average over the sprayed patch of one cooling zone, so the two '
    'are not comparable.':
        ('The spray cooling value is an average around the roll.',
         'The published value is an average over the sprayed patch of one cooling zone.',
         'The two are therefore not comparable.'),
    'Beside the standard flatness levels, the page shows a second estimate of how much the '
    'strip tension holds a band down, from a model of how the strip is held across the width;':
        ('Beside the standard flatness levels, the page shows a second estimate of how much the '
         'strip tension holds a band down.',
         'It comes from a model of how the strip is held across the width.'),
    'The page shows what a flatness control loop with the settings you entered would do on this '
    "model, with the tool's own control rule;":
        ('The page shows what a flatness control loop with the settings you entered would do on '
         'this model.',
         "The control rule is the tool's own."),
    'it is not what your controller did and changes no score.':
        ('The result is not what your controller did, and it changes no score.',),
    'a blocked nozzle is smoothed more than on such a header.':
        ('A blocked nozzle is smoothed more than on a header they recommend.',),
    'The roll surface temperature used for the oil and the strip is the average around the '
    'roll, not the value just before the roll gap.':
        ('The roll surface temperature used for the oil and the strip is the average around the '
         'roll.',
         'It is not the value just before the roll gap.'),
    'The page shows which response time a test that switches one spray zone would give on this '
    'model, with and without the strip temperature and oil film effects, beside the published '
    '20 s;':
        ('The page shows which response time a test that switches one spray zone would give on '
         'this model, beside the published 20 s.',
         'It shows it with and without the strip temperature and oil film effects.'),
    'No action.':
        ('No action needed (',),
    'Depending on how the strip is assumed to be held at the roll gap, the second estimate '
    'changes sign:':
        ('The second estimate changes sign with how the strip is assumed to be held at the roll '
         'gap.',),
    'the tension effect is not known even in direction for one of the assumptions.':
        ('For one of the assumptions the tension effect is not known even in direction.',),
    'it changes no score.':
        ('This changes no score.',),
    'The roll stack is also shown with the strip tension on the entry side holding the strip '
    'down as well as the exit side, as a third result beside the other two.':
        ('The roll stack is also shown with the strip tension holding the strip down on the '
         'entry side as well as the exit side.',
         'This is a third result beside the other two.'),
    'Beside the standard flatness, the page shows the band with sideways metal flow in the roll '
    'gap, from a published rule written for steel;':
        ('Beside the standard flatness, the page shows the band with sideways metal flow in the '
         'roll gap.',
         'The rule for it is published and was written for steel.'),
    'The coil temperature starts from the modelled strip temperature leaving the roll gap, '
    'which is an upper bound:':
        ('The coil temperature starts from the modelled strip temperature leaving the roll gap.',
         'That is an upper bound:'),
    'No verdict:':
        ('No row says whether a product is good or bad;',),
    'no row says whether a product is rejected;':
        ('No row says whether a product is good or bad;',),
    'A pass lies outside the published range for the chosen product.':
        ('At least one pass, the final pass among them, lies outside the published range for '
         'the chosen product.',),
    'The final pass lies outside the published range for the chosen product.':
        ('At least one pass, the final pass among them, lies outside the published range for '
         'the chosen product.',),
    'The roll stack was worked out over the whole barrel length, because a tilt, a wedge of the '
    'incoming strip or a strip off the mill centre was entered.':
        ('The roll stack was worked out over the whole barrel length.',
         'The reason is that a tilt, a wedge of the incoming strip or a strip off the mill '
         'centre was entered.'),
})
# two or three notes are one with a list of its reasons, so the counts are lower (the unit tests
# hold them: ``tests.test_band_plain``); the words around the count stay
REPEATS.update({s: re.sub(r'\d+(?= (?:more|ask)|\)$)', '', s, count=1).rstrip(')') for s in (
    '30 more notes on this case:',
    '25 ask for something, 5 need no action',
    'Ask for something (25)',
    '24 more notes on this case:',
    '19 ask for something, 5 need no action',
    'Ask for something (19)',
    '36 more notes on this case:',
    '29 ask for something, 7 need no action',
    'Ask for something (29)',
    '43 more notes on this case:',
    '37 ask for something, 6 need no action',
    'Ask for something (37)',
    '44 more notes on this case:',
    '38 ask for something, 6 need no action',
    'Ask for something (38)',
    '46 more notes on this case:',
    '40 ask for something, 6 need no action',
    'Ask for something (40)',
    '47 more notes on this case:',
    '39 ask for something, 8 need no action',
    'Ask for something (39)',
)})
# the metallurgy review of 2026-12-23: a corrected or completed sentence, and one name per thing
# (flow stress, wetting tension, laps, rolling oil); every number of before stays
NAMES = (("strip's strength", "strip's flow stress"), ('share of the strength',
         'share of the flow stress'),
         ('outer wraps', 'outer laps'), ('dyne level', 'wetting tension'), (' dyn ', ' mN/m '),
         ('wetting value', 'wetting tension'), ('viscous lubricant', 'viscous rolling oil'),
         ('the interface opens', 'the particle-to-metal interface opens'),
         ('iron-bearing', 'Al-Fe'), ('hard Al-Mg alloys', 'Al-Mg alloys with 2 % Mg or more'),
         ('hard aluminium-magnesium alloys', 'aluminium-magnesium alloys with 2 % Mg or more'),
         ('the standard minimum tensile strength of the above 15–20 µm band',
          'minimum tensile strength, GB/T 33143 Table 9, above 15 up to 20 µm'),
         ('at the hole', 'at the holes looked at'), ('Work out coil', 'Then work out coil'),
         ('the strip strength, the friction', 'the flow stress, the friction'),
         ('and the strip strength', 'and the yield stress'))


def named(s):
    for a, b in NAMES:
        s = s.replace(a, b)
    return s


# SPEC29 A9: the turns of a coil are laps, one name for them
REPEATS.update({s: s.replace('wraps', 'laps').replace('Wraps', 'Laps') for s in (
    *(f'The slow-down starts when the entry coil is down to a radius of {x} of the entry strip), at '
      f'{t};' for x, t in (('152 mm, 2.47 mm above the core (82.5 wraps', '4030 s (67.1 min)'),
                           ('153 mm, 2.52 mm above the core (71.9 wraps', '4020 s (67.1 min)'),
                           ('153 mm, 2.52 mm above the core (84.1 wraps', '3950 s (65.8 min)'))),
    'then 115 m of exit strip remain to the end of the tail and 10 wraps stay on the spool.',
    'The number of wraps left on the entry spool:', '10 wraps (entered)', '10 wraps', '5 wraps',
    'Wraps on the rewind before tension:', 'Wraps left on the entry spool:',
    'A coil wound with air between the wraps holds less strip than computed here (no packing '
    'factor);')})
# SPEC29 A9: the count with every limit stopping a pass, without the herringbone band (AA1235)
REPEATS.update({
    "Your mill's limits, the product's published limits, the roll-gap model's range and the "
    'herringbone band stop a pass':
        "Your mill's limits, the exit temperature limits and the roll-gap model's range stop a "
        'pass',
    '6 passes': '4 passes',
    # SPEC29 A14: the exit temperature limits of the passes, which can be entered
    "Your mill's limits and the product's published limits stop a pass":
        "Your mill's limits and the exit temperature limits stop a pass",
    'modelled strip temperature leaving each pass, against the published coil limit.':
        'modelled strip temperature leaving each pass, against its exit temperature limit.',
    'the herringbone band of 40 % reduction (a published screen for hard aluminium-magnesium '
    'alloys)': 'The reduction is shown beside the herringbone band of 40 % and is not compared:',
    '72 gauge steps (twice as fine, as the first grid found none)': '36 gauge steps',
    "pass 6, the roll-gap model's reported range of 0.9 to 2.3 kN/mm (the model's range)":
        'pass 4, the coil limit (80 °C, published)',
    'Reduction against the herringbone band (marks, does not block):':
        'Reduction against the herringbone band:',
    'Roll-gap model inside its range (marks, does not block):':
        'Roll-gap model inside its range (only marks):',
    # the herringbone band is the tool's reading, no longer called published
    'Herringbone (pass reduction against the published bands)':
        "Herringbone (pass reduction against the tool's band)",
    'Herringbone (pass reduction against the published bands) on F2, 30 → 18 µm:':
        "Herringbone (pass reduction against the tool's band) on F2, 30 → 18 µm:",
    'Herringbone (pass reduction against the published bands) on 35.1 → 18 µm (proposed):':
        "Herringbone (pass reduction against the tool's band) on 35.1 → 18 µm (proposed):",
    'the published onset band of 0.40 to 0.45 reduction;':
        'the onset band of 0.40 to 0.45 reduction, our reading of one laboratory series;',
    '2020 and Alcoa citing Schey;': '2020, 5754-O at sheet gauge;',
    'the bands are for hard Al-Mg alloys, seen only as a citation in another source.':
        'the tool applies the band only to Al-Mg alloys with 2 % Mg or more, from the full text.'})


REPEATS.update({s: named(s) for s in (
    'worse toward the outer wraps?).',
    'Measure the dyne level at 0 h and 24 h after rolling:',
    'it can fall from above 32 to below 30 dyn within 12-24 h as base oil evaporates.',
    'the interface opens above 38 % cumulative reduction (8021 pilot rolling).',
    "Share of the strip's strength:",
    'The tool does not predict the wetting value.',
    'the standard minimum tensile strength of the above 15–20 µm band.',
    "Entry tension 38 MPa, 21.1 % of the strip's strength:",
    "Exit tension 42 MPa, 23.3 % of the strip's strength:",
    'Tension at the strip edge, share of the strength:',
    'Highest tension in a speed change, share of the strength:',
    "Highest tension while speeding up or slowing down, 24 to 42.1 % of the strip's strength:",
    "Exit tension 86.8 MPa, 48.2 % of the strip's strength:",
    "Highest tension while speeding up or slowing down, 49.7 to 67 % of the strip's strength:",
    "Highest tension while speeding up or slowing down, 24 to 41.8 % of the strip's strength:",
    'a particle or dark rim at the hole.',
    'Work out coil width in m ÷ √(roughness Ra in µm × hours):')})
REPEATS.update({
    # a long line is cut into the lines of a fold after a semicolon or the comma nearest its middle
    'On 40 µm pouch foil (alloy 8021) the same study saw holes started by a silica particle of about '
    '10 µm, a filter-aid particle of about 32 µm and melt inclusions of 55 x 83 µm and 61 x 71 µm, '
    'while iron-bearing particles of 2 to 3 µm did not perforate;':
        ('On 40 µm pouch foil (alloy 8021) the same study saw holes started by a silica particle of '
         'about 10 µm,',
         'a filter-aid particle of about 32 µm and melt inclusions of 55 x 83 µm and 61 x 71 µm, while '
         'Al-Fe particles of 2 to 3 µm did not perforate;')})
# SPEC29 A10: no more viscous oil as a remedy on foil; the herringbone cause scores -5 on AA1235
REPEATS.update({
    'repeat the pass at lower reduction or with a more viscous lubricant.':
        'repeat the pass at lower reduction.',
    '-3': '-5'})
# SPEC29 A11 (council review of 2026-12-29): a slip that is not reliable no longer speaks against
# skidding (-8 to -6), the power of a foil pass is no upper estimate, checks by hand name the
# stopped mill
REPEATS.update({
    '-8': '-6',
    'read it as an upper estimate.':
        'It may be too high or too low: on one published foil pass the measured torque was higher '
        'than the model gives.',
    'Step the ironing-roll load, then the speed, one at a time, and feel the coil.':
        'Step the ironing-roll load, then the speed, one at a time; feel the coil once the reel '
        'stands still.',
    'Strike a straight line from core to outside on the coil end while winding;':
        'Stop the reel part-way, strike a straight line from core to outside on the coil end and '
        'wind on;',
    'Walk the line at that place across the width;':
        'With the mill stopped and locked out, walk the line at that place across the width;',
    'Look at the guides and wipers for black deposits, clean them, and look again.':
        'Look at the guides and wipers for black deposits, clean them with the mill stopped and '
        'locked out, and look again.'})
# only in the runs of ``fixtures.fault_runs``
REPEATS_ROWS = {'each row is a cause published for laps that stick before annealing.':
                'Causes published for laps that stick before annealing.'}
REPEATS_ROWS.update({s: named(s) for s in (
    "The gauges, the tensions, the strip strength, the friction and the speed are from the typical "
    "mill's values, not yours.",
    'The coil size, the winding tension and the strip strength are from the worked example\'s '
    'values, not yours.',
    'The coil size, the winding tension and the strip strength are from the typical mill\'s values, '
    'not yours.')})
REPEATS_ROWS.update({
    'A 2 % swing in hardness gives about 1.7 % in exit gauge (2 % is one supplier\'s example).':
        'A 2 % swing in flow stress gives about 2 % in exit gauge (2 % is one supplier\'s example '
        'of hardness variation).',
    'Work out the anneal time against coil width and roughness, as one patent gives it.':
        'Then work out coil width in m ÷ √(roughness Ra in µm × hours): above 0.6, one patent finds',
    'the standard for annealed foil allows 2 m of hanging foil to pull the laps apart;':
        'EN 546-4 passes fully annealed foil of 6 to 50 µm if at most 2 m of hanging foil unwinds it;',
    "That is at most 1.4 % of the strip's yield stress:":
        "That is at most 1.4 % of the strip's yield stress, far below",
    "That is at most 1.3 % of the strip's yield stress:":
        "That is at most 1.3 % of the strip's yield stress, far below",
    'pressure of this size does not weld laps, so look for heavy oil or sliding too.':
        'far below what joins aluminium cold (our reading), so look for heavy oil or sliding too.'})
REPEATS_ROWS.update({                       # SPEC29 A11: checks by hand with the mill stopped
    'Step the ironing-roll load and feel the coil.':
        'Step the ironing-roll load and feel the coil once the reel stands still.',
    'Strike a straight line across the coil end while winding:':
        'Strike a line across the stopped coil end:',
    'see later whether it bent.': 'see whether it bends as winding goes on.',
    'Feel each guide and each roll at that place across the width.':
        'Feel each guide and roll at that place with the mill stopped and locked out.',
    'Feel the coil edge;': 'Feel the edge of the standing coil;',
    'Feel the coil edge and measure the burr.':
        'Feel the edge of the standing coil and measure the burr.'})
REPEATS_ROWS.update({                       # SPEC29 A12: the typical mill's friction by gauge
    'A 1 % swing in entry gauge gives about 0.71 % at the exit.':
        'A 1 % swing in entry gauge gives about 0.6 % at the exit.',
    '10 % more speed makes the exit gauge about 3.7 % thinner.':
        '10 % more speed makes the exit gauge about 5.4 % thinner.',
    '1 MPa more entry tension makes the exit gauge about 0.18 % thinner.':
        '1 MPa more entry tension makes the exit gauge about 0.25 % thinner.',
    'Oil 1 °C warmer makes the exit gauge about 0.61 % thicker.':
        'Oil 1 °C warmer makes the exit gauge about 0.88 % thicker.'})
# SPEC29 A12: the foil models by their names, a forward slip judged as a range, and the chatter
# score of the thin-gauge example (its computed speed margin counts a little only)
A12 = {
    'The foil roll-gap model gives a large forward slip, as a model with one constant friction value '
    'does;': 'The foil roll-gap model gives more forward slip than a producer plans with at this '
             'thickness, as a model with one constant friction value can',
    'mill trials found less.': 'more forward slip than a producer plans with at this thickness',
    'the roll-mark spacing uses zero slip when it is very large.':
        'The roll-mark spacing is judged against a range.',
    'The roll-gap numbers of this pass come from the standard foil model.':
        'The roll-gap numbers of this pass come from the mattress foil model.',
    'standard foil model': 'mattress foil model',
    'On the one published foil case the half-space model gives a load of 89 and the standard foil '
    'model 50.': 'On the one published foil case the half-space model gives a load of 89 and the '
                 'mattress foil model 50.',
    'The reduced half-space foil model is an option under "Model choices";':
        'both can be chosen under "Model choices".',
    'the standard choice is what the shortlist was built with.':
        'The starting points use the reduced half-space foil model where the sheet model stops.',
    'fits (18) →': 'fits (16) →', '18': '16'}
REPEATS.update(A12)
# the text of each block (its own text nodes, in order), what is hidden and the drawn charts'
# hidden copies left out
BLOCKS_JS = r"""root => {
  const inline = new Set(['inline', 'inline-block', 'contents', 'inline-flex']);
  const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); const out = []; let n, last;
  while ((n = w.nextNode())) {
    let e = n.parentElement;
    if (!n.textContent.trim() || e.closest('script,style,template,option')) { continue; }
    if (!e.getClientRects().length || getComputedStyle(e).visibility === 'hidden') { continue; }
    const direct = e;
    e = e.closest('svg text') || e;
    while (e !== root && !e.matches('text') && inline.has(getComputedStyle(e).display)) {
      e = e.parentElement; }
    if (last && last.block === e) {
      last.text += (last.direct === direct ? '' : ' ') + n.textContent; last.direct = direct;
    } else { last = {block: e, direct: direct, text: n.textContent}; out.push(last); }
  }
  return out.map(x => x.text); }"""


NUM = r'[+−-]?\d+(?:\.\d+)?'
NUMS = rf'{NUM}(?:(?:, | and | to | or |–){NUM})*'


# the process review: what a number is, in the unit the form asks it in, and which numbers assume an
# open gap; the names alone are ``in_todays_names``
REVIEW = {
    **{f'thickness {a} to {b} % against at most 3 %:':
       f'modelled gauge variation ±{a} to ±{b} % against ±3 %:'
       for a, b in (('3.76', '6.64'), ('3.5', '6.27'), ('4.95', '7.58'), ('4.53', '6.55'))},
    'it assumes an open gap.': ('its roll force, torque, power and forward slip assume an open gap.',
                                'Where a roll stack is entered, its roll model includes the contact.'),
    'strip tension acts on the gauge, and nobody has measured how strongly for this case.':
        'strip tension evens out the gauge across the width, and nobody has measured how strongly '
        'for this case.',
    'The largest band lies between 25.1 and 9860 I-units depending on how much of a roll stripe the '
    'strip tension hides;':
        ('Other estimates of how much of a roll stripe the strip tension hides lie '
         'between 25.1 and 230.',
         'Passed on in full, the stripe would give 9860: an upper bound, not a flatness to expect.'),
    'the scores use 25.1.': 'The largest band is 25.1 I-units, the value the scores use.',
    "with friction from the tool's unfitted placeholder law, the roll force falls by 271 kN per m/s "
    'of exit speed, a gauge elasticity to speed of -0.496 with the gap open and -0.34 with the work '
    'rolls touching outside the strip.':
        'with friction falling with speed (assumed slope, not fitted), the roll force falls by 4.52 '
        'kN per m/min of exit speed, a gauge elasticity to speed of -0.496 with the gap open and '
        '-0.34 with the work rolls touching outside the strip.',
    '0.5 m/s2 (entered)': '0.5 m/s² (entered)',
    'The entry spool core radius:': 'The entry spool core diameter: 300 mm (entered)',
    '0.15 m (entered)': '300 mm (entered)',
    'The exit spool core radius:': 'The exit spool core diameter: 300 mm (entered)',
    'The entry coil radius:': 'The entry coil diameter: 1000 mm (entered)',
    '0.5 m (entered)': '1000 mm (entered)',
    'At this gauge the work rolls may touch beside the strip (closed-gap rolling), which the tool '
    'does not model;':
        ('At this gauge the work rolls may touch beside the strip (closed-gap rolling).',
         'The roll-gap model does not model this: its roll force, torque, power and forward slip '
         'assume an open gap.'),
    'that contact is not modelled and was taken as zero.':
        'The gauge sensitivities do not model that contact: it was taken as zero.',
    '"friction changes as the tool\'s unfitted placeholder law" (-0.00204 per m/s at this pass).':
        '"friction falling with speed (assumed slope, not fitted)" (-0.000034 per m/min at this '
        'pass).',
    'A camber changes the bending, the roll kiss and the flatness more than most inputs:':
        'A crown changes the bending, the roll contact and the flatness more than most inputs:',
}
REPEATS.update(REVIEW)
# engine texts corrected at the source (owner's decision of 2026-12-24, SPEC29 A8): the sentences the
# names above do not already say
CORRECTED = {
    'Wetting tension the product must have:':
        'Wetting tension asked for by one group standard for 10 to 16 µm foil (T/ZZB 1203, 6.4):',
    'at least 30 mN/m below 12 µm, at least 32 mN/m from 12 µm (T/ZZB 1203, 6.4).':
        'at least 30 mN/m below 12 µm and 32 mN/m from 12 µm.',
    '±2 % of nominal;': 'for 10 to 16 µm only: ±2 % of nominal and ±1.0 g/m² (T/ZZB 1203-2019, 6.3)',
    'Catalogue:': '±3 % (ultra-high precision), ±4 % (high) or ±5 % (ordinary), GB/T 33143;',
    '±3 to ±5 % (GB/T 33143).':
        '±3 % (ultra-high precision), ±4 % (high) or ±5 % (ordinary), GB/T 33143;'}
REPEATS.update(CORRECTED)
# two rows of the set-up check carry their own word and no pass or fail: the rolls touching outside
# the strip (normal at foil gauges) and the chatter onset speed (docs/limitations.md, L-SET-26)
_KINDS = 'within the limit within, less than 10 % of the limit left outside the limit depends on the estimate'
_STATE = ' what the model gives: not a fault by itself, so not counted as outside not assessed:'
_FRICTION = ', or on the friction within the range your logged roll force allows'
_EACH, _ONSET = 'outside the limit for each estimate ', "above the model's onset speed "
STATE_ROWS = {
    _KINDS + ' not assessed:': _KINDS + _STATE,
    _KINDS + _FRICTION + ' not assessed:': _KINDS + _FRICTION + _STATE,
    _EACH + 'Work rolls touching outside the strip': 'touching Work rolls touching outside the strip',
    _EACH + 'Work rolls touching outside the strip on F2 241 to 244 kN per chock short':
        'touching Work rolls touching outside the strip on F2 241 to 244 kN per chock short',
    **{_EACH + p + ':': _ONSET + p + ':' for p in (
        'S1', 'S2', 'S3', '260 → 133 µm (proposed)', '133 → 68.4 µm (proposed)')},
    _EACH + '68.4 → 35.1 µm (proposed):': 'touching 68.4 → 35.1 µm (proposed):',
    'Outside the limit for both estimates.': "Above the model's onset speed for both estimates.",
    **{f'Outside the limit by {a} m/s to {b} m/s.': f'Above it by {a} m/s to {b} m/s.' for a, b in (
        ('6.05', '8.94'), ('3.88', '8.5'), ('1.67', '6.4'), ('6.04', '8.94'), ('3.86', '8.49'),
        ('1.65', '6.37'), ('4.94', '8.69'), ('3.58', '8.45'))},
    **{f'Outside the limit by {a} kN per chock to {b} kN per chock.':
       f'Short by {a} kN per chock to {b} kN per chock.' for a, b in (
           ('241', '244'), ('160', '163'), ('4.37', '6.4'), ('176', '178'))},
    **{f'at {mu}, outside the limit for both estimates, by {a} kN per chock to {b} kN per chock{end}':
       f'at {mu}, touching for both estimates, short by {a} kN per chock to {b} kN per chock{end}'
       for mu, a, b, end in (('0.0283', '198', '201', ';'), ('0.0334', '345', '348', '.'))},
}
REPEATS.update(STATE_ROWS)
# the mill modulus of the whole stand is asked first, where the housing stiffness was asked under
# the name "Mill modulus (housing stiffness)" (docs/limitations.md, L-APP-55): the trust note that
# lists the values asked first names it
_FIRST = 'Which ones Work-roll diameter, Friction coefficient in the roll gap, '
STAND_ASKED_FIRST = {
    _FIRST + 'Mill modulus (housing stiffness)' + rest: _FIRST + 'Mill modulus of the whole stand' + rest
    for rest in (', Free strip length after the roll gap.',
                 ', Free strip length after the roll gap, Work-roll barrel length, Distance between '
                 'nozzles, Spray cooling strength (heat-transfer coefficient), Share of the roll-gap '
                 'heat that stays in the strip.')}
REPEATS.update(STAND_ASKED_FIRST)


def in_entered_units(text):
    """The ways ``text`` reads with its numbers in the units as they are entered (issue 88, family
    5: m/min, kN, N of a reel, kN·m of a roll): the same digits times 60 or a power of ten,
    exactly. Worked out here and not by the app, so a number that changed is a sentence gone."""
    def change(unit, factor, new):
        def one(m):
            t = format((Decimal(m.group(0).replace('−', '-')) * factor).normalize(), 'f')
            return t.replace('-', '−') if '−' in m.group(0) else t
        return lambda t: re.sub(rf'(?<![\d.])({NUMS}) {unit}(?![\w²³·/]| per)',
                                lambda m: re.sub(NUM, one, m.group(1)) + ' ' + new, t)
    speed = change('m/s', Decimal(60), 'm/min')
    out = [text]
    for step in (lambda t: speed(re.sub(r' m/s \([\d.]+ m/min\)', ' m/s', t)),
                 change('MN', Decimal(1000), 'kN'), lambda t: re.sub(r'\b(k?N) m\b', r'\1·m', t),
                 change('N m', Decimal('0.001'), 'kN·m'), change('kN', Decimal(1000), 'N'),
                 change('MW', Decimal(1000), 'kW')):
        out += [x for x in map(step, list(out)) if x not in out]
    return out


def in_todays_names(text):
    """``text`` as it was, and with the names the pages use since the process review: "stand load"
    for the screw load, "rewind reel" for the exit reel and so on (``band_plain.mill_words``, the
    table the app itself uses, pinned in ``tests/test_band_app_review_process.py``)."""
    return [text, *(x for x in [bpl.mill_words(text)] if x != text)]


def in_parts(text, now):
    """True for a sentence of over 30 words that stands as two or three lines of a fold now: cut
    after a comma or before a bracket, every part of at least six words, no word gone."""
    def rest(t, left):
        return len(t.split()) >= 6 and (t in now or left > 1 and any(
            len(t[:m.start()].split()) >= 6 and t[:m.start()] in now
            and rest(t[m.end():], left - 1) for m in re.finditer(r'(?<=,) | (?=\()', t)))
    return len(text.split()) > 30 and rest(text, 3)


def flat(text):
    """One line, the spaces an element's edge adds before a mark or inside a bracket removed."""
    t = re.sub(r'\s+', ' ', text).strip()
    return re.sub(r'([(\[]) ', r'\1', re.sub(r' ([.,;:!?)\]])', r'\1', t))


def sentences(blocks):
    """The sentences of the blocks, each once, without what depends on the run."""
    out = {}
    for b in blocks:
        for s in re.split(r'(?<=[.!?:;]) ', flat(b)):
            if re.search(r'[A-Za-z0-9]', s) and not RUN_DEPENDENT.search(s):
                out[s] = True
    return list(out)


class NothingLost(BrowserCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.server.store.engine = bd.diagnose      # the rules run in milliseconds

    @classmethod
    def prepare_runs(cls, root, ids):
        """The foil examples as they were before SPEC29 A12, which changed their numbers: what is
        compared here is the page, not the engine."""
        today = fixtures.committed

        def committed(name):
            if name not in OLD_RESULTS:
                return today(name)
            r = before_a12.result(name)
            return dict(r, path='setup') if fixtures.DEMOS[name][1] == 'setup' else r
        for x in Path(root).iterdir():
            shutil.rmtree(x) if x.is_dir() else x.unlink()
        with mock.patch.object(fixtures, 'committed', committed):
            ids.update(fixtures.build_runs(root))
        for name in OLD_RESULTS:
            (Path(root) / ids[name] / 'result.json').write_text(
                json.dumps(before_a12.result(name)), encoding='utf-8')
        ids.update(fixtures.add_fault_runs(root))

    def _read(self, page, run_id):
        self.open_run(page, run_id)
        self.open_every_fold(page)
        return page.locator('#app').evaluate(BLOCKS_JS)

    def _kind_run(self, page, kind):
        self.goto(page)
        page.click(f'[data-way-kind="{kind}"]')
        page.wait_for_selector('#f-q-fault_kind')
        page.wait_for_load_state('networkidle')
        for q, v in KIND_RUNS[kind]:
            box = page.locator(f'#f-q-{q}')
            box.wait_for()
            if box.locator('select').count():
                values = box.locator('option').evaluate_all('xs => xs.map(x => x.value)')
                box.locator('select').select_option(v if v in values else v.strip('"'))
            else:
                page.check(f'input[data-chip="{q}"][data-v=\'{v}\']')
            page.wait_for_load_state('networkidle')
        page.click('#runbtn')
        page.wait_for_selector('.result.faultres #shortlist')
        rid = page.url.split('run=')[1].split('&')[0]
        page.evaluate('sessionStorage.clear()')
        return rid

    def _pages(self):
        for demo in fixtures.DEMOS:
            yield demo, self._read(self.open_page(), self.ids[demo])
        page = self.open_page()
        for kind in KIND_RUNS:
            yield 'kind-' + kind, self._read(page, self._kind_run(page, kind))

    def _row_pages(self):
        page = self.open_page()
        for name in fixtures.fault_runs():
            yield name, self._read(page, self.ids[name])

    def _write(self, commit, pages):
        got = {name: sentences(blocks) for name, blocks in pages}
        pool = sorted({s for x in got.values() for s in x})
        at = {s: i for i, s in enumerate(pool)}
        text = json.dumps({'commit': commit, 'sentences': pool,
                           'pages': {n: [at[s] for s in x] for n, x in got.items()}},
                          ensure_ascii=False, separators=(',', ':'))
        Path(WRITE).write_bytes(gzip.compress(text.encode('utf-8'), 9, mtime=0))
        self.skipTest('the fixture was written, nothing compared')

    def test_every_sentence_is_still_on_the_page(self):
        if WRITE:
            self._write('b207915', self._pages())
        used = self._compare(FIXTURE, [*fixtures.DEMOS, *('kind-' + k for k in KIND_RUNS)],
                             self._pages())
        self.assertEqual(set(REPEATS) - used, set())        # no entry the page does not need

    def test_every_sentence_of_the_rows_is_still_on_the_page(self):
        if WRITE:
            self._write('3f65a2d', self._row_pages())
        used = self._compare(FIXTURE_ROWS, list(fixtures.fault_runs()), self._row_pages())
        self.assertEqual(set(REPEATS_ROWS) - used, set())

    def _compare(self, fixture, names, pages):
        before = json.loads(gzip.decompress(fixture.read_bytes()).decode('utf-8'))
        self.assertEqual(list(before['pages']), names)
        used, repeats = set(), {**REPEATS, **REPEATS_ROWS}
        for name, blocks in pages:
            now = '\n'.join(flat(b) for b in blocks)
            had = [s for s in (before['sentences'][i] for i in before['pages'][name])
                   if not RUN_DEPENDENT.search(s)]
            with self.subTest(result=name):
                self.assertGreater(len(had), 50)
                gone = [s for s in had if s not in now and not any(
                    y in now or in_parts(y, now) for x in in_entered_units(s)
                    for y in in_todays_names(x))]
                used.update(s for s in gone if s in repeats)
                self.assertEqual([s for s in gone if s not in repeats], [])
                self.assertEqual([s for s in gone if s in repeats and any(
                    all(y not in now for y in in_todays_names(x)) for x in ((repeats[s],) if isinstance(repeats[s], str)
                                           else repeats[s]))], [])
        return used


if __name__ == '__main__':
    unittest.main()
