"""Issue 88, family 9: the help of a question, held to 20 visible words, with nothing lost.

The visible help says what to enter and where to find it, in the order of the fields; the rest
stands in the fold directly under it ("More about this question"). ``fixtures/question_help/
before-cd35aa6.json.gz`` holds every help as it was at commit cd35aa6, over both ways in, the kinds
of fault and the recipe questions. Each sentence of it must still stand word for word in the help
or its fold, or be in ``REWORDED`` with the texts that say it now. Made from an untouched checkout
of the commit, this file copied into its ``tests``: ``BAND_QUESTION_HELP_WRITE=<file> python -m
unittest tests.test_band_app_issue88_question_help``. The drawn fold is checked in
``tests_browser/test_question_help.py``. Software verification of the interface only."""
import gzip
import json
import os
from pathlib import Path
import re
import unittest

from physicroll import band_plain as bpl
from physicroll import band_sheet as sheet

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / 'tests' / 'fixtures' / 'question_help' / 'before-cd35aa6.json.gz'
WRITE = os.environ.get('BAND_QUESTION_HELP_WRITE')
WORDS, FOLD_SENTENCE = 20, 45
BAD = re.compile(r'\b(?:verdict|rejected)\b|\b[a-z]+_[a-z_]+\b|\b[A-Z]+_[A-Z_]+\b|—|→', re.I)
# the questions whose visible help is still over the budget: this list only shrinks
OVER_BUDGET = ()


def questions():
    return bpl.QUESTIONS + bpl.RECIPE_QUESTIONS


def helps():
    """{name: (visible help, the text of its fold)} for every way a question is asked:
    ``id``, ``id@kind of fault`` and ``id@setup``."""
    words, out = bpl.SETUP_WORDS, {}
    for q in questions():
        out[q.id] = (q.help, getattr(q, 'help_more', ''))
        for kind, _, text in q.kind_words:
            out[f'{q.id}@{kind}'] = (text, dict(getattr(q, 'kind_more', ())).get(kind, ''))
    for qid, text in words['helps'].items():
        out[f'{qid}@setup'] = (text, words.get('helps_more', {}).get(qid, ''))
    out['product@setup'] = (words['product_help'], words.get('product_help_more', ''))
    out['route@setup'] = (words['route_help'], '')
    return out


def count(text):
    return len(text.split())


def sentences(text):
    return [s for s in re.split(r'(?<=[.!?]) ', text) if s]


# the one published figure of both questions on softening, with its alloy, temper and condition
SOFTENING = ('Published for 1100-H18 held long at temperature: about 0.15 to 0.19 % per kelvin up to '
             '150 °C')
# name -> {a sentence of before: the texts of now that say it, each found in the help or its fold}
REWORDED = {
    # the process review: today's names, units and signs
    'ac_entry_core': {
        '"Don\'t know": the core of the entry reel under gauge control, if you entered it, '
        'and the result says so; else the coil run is not computed.':
            ('"Don\'t know": the core of the unwind reel under gauge control, if you entered '
             'it, and the result says so; else the coil run is not computed.',),
    },
    'ac_exit_core': {
        '"Don\'t know": the core of the exit reel under gauge control, if one is entered; '
        'else the coil run is not computed.':
            ('"Don\'t know": the core of the rewind reel under gauge control, if one is '
             'entered; else the coil run is not computed.',),
    },
    'agc_gain': {
        'From the gauge-control commissioning sheet, 0 to 1.':
            ('The mill-stretch compensation gain, from the gauge-control commissioning '
             'sheet, 0 to 1.',),
    },
    'coil_inner': {
        'Sleeve or mandrel radius.':
            ('Sleeve or mandrel: the radius, not the diameter.',),
    },
    'coil_outer': {
        'Full coil radius.':
            ('Full coil: the radius, not the diameter.',),
    },
    'drive_inertias': {
        'Motor to roll, in order.':
            ('Motor to roll, in order, all referred to one shaft: the tool applies no gear '
             'ratio.',),
    },
    'exit_speed': {
        'Steady exit speed of the pass.':
            ('Steady speed of the strip leaving the pass, not the roll speed.',),
    },
    'flatness_display_filter': {
        'From the shapemeter settings (0 if the reading is not filtered).':
            ('From the flatness roll settings (0 if the reading is not filtered).',),
    },
    'grinding_rotation': {
        'Turns per second.':
            ('Turns per second, not turns per minute.',),
    },
    'grinding_traverse': {
        'From the grinder settings.':
            ('From the grinder settings, in mm per second, not mm per minute.',),
    },
    'interface_conductance': {
        'Models use 25-40 kW/(m²·K); measured values span 7-800.':
            ('Models use 25,000 to 40,000 W/(m²·K); measured values span 7,000 to 800,000.',),
    },
    'ironing_roll_load': {
        'From the winder settings: the force per metre of roll width.':
            ('From the rewind reel settings: the force per metre of roll width.',),
    },
    'lateral_stress': {
        'Needed for the trough check; negative is compression.':
            ('Needed for the trough check.',
             'Enter the size of the compression as a positive number.',),
    },
    'rv_screw_run': {
        'The screw position when the run speed is reached, against its run position.':
            ('The gap position when the run speed is reached, against its run position.',),
    },
    'rv_screw_threading': {
        'The screw position at threading against its run position (negative: closed further).':
            ('The gap position at threading against its run position (negative: closed '
             'further).',),
    },
    'shapemeter_zone_count': {
        'From the shapemeter data sheet or its configuration.':
            ('From the flatness roll (shapemeter) data sheet or its configuration.',),
    },
    'shapemeter_zone_width': {
        'From the shapemeter data sheet or its configuration.':
            ('From the flatness roll (shapemeter) data sheet or its configuration.',),
    },
    'step_test_filter': {
        'From the shapemeter settings at the time of the test.':
            ('From the flatness roll settings at the time of the test.',),
    },
    'winding_taper': {
        'From the winder settings: the winding tension at two or more coil radii.':
            ('From the rewind reel settings: the winding tension at two or more coil radii.',),
    },
    # the metallurgy review of 2026-12-23: what each material value is and is not
    'flow_stress': {
        'From the setup model; the as-rolled tensile strength is a usable indicator.':
            ('Uniaxial, as in a tensile test, not the plane-strain value',
             'Take it from the set-up model, as the uniaxial value.',
             'The as-rolled tensile strength at the exit gauge is a usable indicator.'),
    },
    'temper': {'For example H18 or O.': ('for example H18, or O after a final anneal.',)},
    # a metallurgist's review of the yield-point rule: whose state the test piece must be in
    'luders_strain': {
        'Length of the yield plateau in a tensile test; 0 or unknown for cold-worked strip.':
            ('Length of the yield plateau in a tensile test of the strip as it is where the marks '
             'first appear.', '0 or unknown for cold-worked strip.')},
    'yield_stress': {
        'Proof stress of the strip.': ('0.2 % proof stress of the strip in this pass',)},
    'magnesium': {'Weight per cent.': ('Enter it in weight per cent.',)},
    'grain_size': {'Mean grain size.': ('Mean grain size of annealed stock',)},
    'hardening_prior_strain': {
        'Equivalent strain already in the strip at the reference (annealed) gauge.':
            ('0 after a full anneal; otherwise 1.155 × ln(annealed gauge ÷ reference gauge).',)},
    'hardening_reference_gauge': {
        'Gauge at which the strip was last annealed.':
            ('Gauge at the last full anneal, or any gauge where the strain is known',)},
    'power_n': {'Dimensionless.': ('(dimensionless).',)},
    'voce_strain': {'Dimensionless.': ('(dimensionless).',)},
    'tome_rate': {'MPa.': ('in MPa per unit of strain.',)},
    'incoming_hardness_variation': {
        'Relative variation of the flow stress along the incoming coil.':
            ('Relative variation of the flow stress along the incoming coil, plus or minus.',)},
    'use_rate_temperature': {
        'Yes needs "Use the computed flow stress" of the hardening law as well.':
            ('Yes also needs Yes at "Use the hardening law instead of the flow stresses typed '
             'in?".',)},
    'corona_treated': {
        'Chooses which published lines on the wetting value the result shows.':
            ('Chooses which published lines on the wetting tension the result shows.',)},
    'days_to_coating': {
        'The wetting value falls in store.': ('The wetting tension falls in store.',)},
    'worse_outer_wraps': {'Compare inner and outer wraps.': ('Compare inner and outer laps.',)},
    'positions_repeat': {
        'Bands that stay put point to the mill (nozzle, roll); bands that follow the mother coil '
        'point to the incoming strip.':
            ('bands that follow the incoming coil point to the incoming strip.',)},
    'band_positions': {
        'Place each band on the drawing of the strip or type its position.':
            ('Place each band on the drawing, or type its distance from the strip edge',),
    },
    'pitch_observations@holes': {
        'Measure the distance between holes that repeat along the rolling direction, with the '
        'speed it was rolled at.':
            ('The rolling speed, then the distance between holes that repeat.',
             'Measure the distance along the rolling direction.'),
    },
    'pitch_observations@thickness': {
        'From the exit gauge trace: strip speed times the time of one repeat.':
            ('From the exit gauge trace: the strip speed, then that speed times the time of '
             'one repeat.',),
    },
    'pitch_observations@scratch': {
        'Measure from one mark to the next along the strip.':
            ('the distance from one mark to the next.',
             'Measure along the strip.'),
    },
    'pitch_observations@spots': {
        'Measure from one spot to the next along the strip.':
            ('the distance from one spot to the next.',
             'Measure along the strip.'),
    },
    'product': {
        'The thin-gauge catalogue.':
            ('From the thin-gauge catalogue.',),
        'With a product the tool checks the pass against the published range for it (a '
        'literature check that never changes the shortlist) and can suggest typical values to '
        'start from.':
            ('The tool then checks the pass against the published range for it.',
             'This is a literature check that never changes the shortlist.',
             'With a product the tool can also suggest typical values to start from.'),
    },
    'incoming_ridges': {
        'From an entry profile scan.':
            ('From an entry profile scan:',),
    },
    'nozzle_levels': {
        'Click a nozzle on the drawing to cycle healthy, weak and blocked, or type each flow '
        'level (1 = full flow, 0 = blocked).':
            ('Click a nozzle on the drawing to cycle healthy, weak, blocked, or type its flow '
             '(1 full, 0 blocked).',),
    },
    'coverage_blocked_nozzles': {
        'Only a case whose coverage header differs needs its own numbers here; 1 = first nozzle.':
            ('Only when its header differs from the spray header drawn above: the nozzle '
             'numbers (1 = first nozzle).',),
    },
    'valve_events': {
        'A valve closed or a nozzle blocking for a while: when it started, how long, which '
        'nozzles (numbers from 1) and the flow level during the event.':
            ('An event is a valve closed or a nozzle blocking for a while.',
             'When it started, how long it lasted, which nozzles (numbers from 1) and the flow '
             'level during the event.'),
    },
    # SPEC29 A12, the foil science review: friction by entry gauge, the half-space foil model, the
    # range of the spray coefficient, the ordinary tolerance class and the computed heat share
    'bite_model': {
        'The reduced half-space foil model is an option, not checked on a mill: on the one '
        'published foil case it gives a load of 89 and the standard foil model 50; the published '
        '118 depends on a numerical detail the paper does not state.':
            ('No foil model here is checked on a mill.',
             'On the one published foil case the half-space model gives a load of 89 and the '
             'mattress foil model 50; the published 118 depends on a numerical detail the paper '
             'does not state.')},
    'spray_htc': {
        'Not pinned down in the literature: 2500-4300 W/(m²·K) simulated for kerosene on a work '
        'roll.':
            ('Not pinned down in the literature: 500-2000 W/(m²·K) from the oil flow of a foil '
             'mill, 2500-4300 simulated.',
             '2500-4300 W/(m²·K) was simulated for kerosene on a work roll.'),
        'The stripe heights fall as it rises.':
            ('The stripe heights and the roll crown fall as it rises.',)},
    'use_computed_heat_partition': {
        'Normally no: the computed share comes from an unvalidated interface model.':
            ('Yes on foil: the strip then leaves the roll gap with the warmth of the roll and the '
             'oil.',
             'The computed share comes from an interface model that is not checked on a mill.')},
    'friction': {
        'The demos use 0.03.':
            ('Published foil passes give about 0.045 at an entry gauge of 0.12 to 0.45 mm',),
        'No catalogue value exists; back-calculated from roll force and forward slip, or from '
        'the setup model.':
            ('No catalogue value exists.',
             'Back-calculated from roll force and forward slip, or from the setup model.'),
    },
    'grinder_marks': {
        'Either the number of marks counted around the roll, or how fast the grinding wheel '
        'turned and how fast the roll turned in the last grinding pass (both from the '
        'grinder\'s program sheet).':
            ('the marks counted around it, or the wheel and roll speeds of the last grinding '
             'pass.',
             'How fast the grinding wheel turned and how fast the roll turned in the last '
             'grinding pass are both on the grinder\'s program sheet.'),
    },
    'nozzle_pitch': {
        'Enter the blocks under \'Rows of the spray header\' (for example 18 at 26 mm, then 22 '
        'at 35 mm).':
            ('Enter the blocks under \'Rows of the spray header\'.',
             'For example 18 at 26 mm, then 22 at 35 mm.'),
    },
    'oil_viscosity_table': {
        'Points from the oil supplier sheet, coldest first.':
            ('From the oil supplier sheet: temperature, then viscosity, coldest point first.',),
    },
    'closure_model': {
        'The standard choice is the placeholder law.':
            ('Keep the standard choice (the placeholder law)',),
        'The other law follows how much of the roll touches the strip on one published foil '
        'pass and needs your contact friction below.':
            ('The other law follows how much of the roll touches the strip on one published '
             'foil pass.',
             'or take the other law and enter your contact friction below.'),
    },
    'closure_contact_friction': {
        'Take it from your measured roll force or forward slip, or from a strip-drawing test '
        'with your oil and roll finish.':
            ('From your measured roll force or forward slip, or a strip-drawing test with your '
             'oil and roll finish.',),
    },
    'buckling_model': {
        'Slower (a second or two).':
            ('Slower (a second or two)',),
        'Adds the band height at which the strip would start to wave, the wavelength, a rough '
        'wave height and whether the band would lie flat on a table, beside the standard '
        'result; the standard result is unchanged.':
            ('Adds the band height at which the strip would start to wave, the wavelength, a '
             'rough wave height and whether the band would lie flat on a table, beside the '
             'standard result.',
             'the standard result is unchanged.'),
    },
    'shapemeter_spreading': {
        'Only if your vendor states it (one vendor quotes at most 12.5 % to each side).':
            ('Only if your vendor states it.',
             'One vendor quotes at most 12.5 % to each side.'),
        'Leave it empty or at 0 otherwise: the tool then assumes no spreading.':
            ('Leave it empty or at 0 otherwise.',
             'Without a value the tool assumes no spreading.'),
    },
    'gauge_time_constant': {
        'The time constant of its signal (foil gauges respond in under about 10 ms, a vendor '
        'figure).':
            ('The time constant of its signal',
             'Foil gauges respond in under about 10 ms, a vendor figure.'),
        'From the data sheet or the gauge settings.':
            ('from the data sheet or the gauge settings.',),
    },
    'strip_temperature_scan': {
        'A line-scan pyrometer or contact probe reading across the strip (aluminium is hard to '
        'read with a pyrometer: check the emissivity setting).':
            ('from a line-scan pyrometer or contact probe',
             'Aluminium is hard to read with a pyrometer: check the emissivity setting.'),
        'At least three points.':
            ('at least three points.',),
    },
    'roll_profile_scan': {
        'From the grinder report of the work roll: the deviation of the RADIUS from the '
        'intended shape (half of a diameter deviation; positive = a larger roll), at least five '
        'points.':
            ('From the work roll\'s grinder report, at least five points:',
             'The deviation of the RADIUS from the intended shape is half of a diameter '
             'deviation; positive = a larger roll.'),
    },
    'friction_stripes': {
        'For example a worn or coated band of the roll, or a blocked oil nozzle: where it is, '
        'how wide (half-peak width), and how much higher (+) or lower (-) the friction is '
        'there, as a share of the friction of the pass.':
            ('For example a worn or coated band of the roll, or a blocked oil nozzle.',
             'Where it is, how wide, and how much higher (+) or lower (-) the friction is '
             'there.',
             'The width is the half-peak width; the friction change is a share of the friction '
             'of the pass.'),
    },
    'spray_feed_fall': {
        'From two pressure gauges or the header maker: the drop from the fed point to the '
        'farthest nozzle, in % of the fed pressure.':
            ('From two pressure gauges or the header maker: the drop from the fed point to the '
             'farthest nozzle.',
             'The drop is in % of the fed pressure.'),
    },
    'pass_records': {
        'From the mill log of this pass (up to 8 coils): the rolling force, and if you have '
        'them the forward slip (strip speed over roll speed, minus 1) and the torque of one '
        'work roll.':
            ('From the mill log of this pass: the rolling force, then forward slip, torque and '
             'strip speed if known.',
             'Up to 8 coils.',
             'Forward slip is strip speed over roll speed, minus 1; the torque is that of one '
             'work roll.'),
    },
    'rate_sensitivity': {
        'One laboratory measurement on 16 µm foil gives 0.027, at speeds about five decades '
        'below rolling; two other published sources disagree with it by a factor of three to '
        'seven, and none was measured on hard foil alloys at rolling rates, so the effect is an '
        'extrapolation.':
            ('One laboratory measurement on 16 µm foil gives 0.027, at speeds about five '
             'decades below rolling.',
             # corrected in the metallurgy review: one source is 3 to 7 times lower, the other
             # brackets the cited value (literature-second-pass.md, G-MAT-01)
             'A second source, at rates up to 1000 /s, finds a third to a seventh of it.',
             'Another, on foil stock, gives 0.017 and 0.031.',
             'None was measured on foil alloys in a hard temper (H18 or H19) at rolling rates, '
             'so the effect is an extrapolation.'),
        'From tensile tests at two or more speeds or temperatures of your alloy.':
            ('From tensile tests of your alloy at two or more speeds.',),
        'Enter it with the temperature softening below, or not at all: one without the other '
        'biases every roll force.':
            ('Enter it only with the temperature softening below.',
             'Enter both, or neither: one without the other biases every roll force.'),
    },
    'temperature_softening': {
        'Published hot strengths of foil alloys fall by about 0.15 to 0.19 % per kelvin between '
        'room temperature and 150 °C.':
            (SOFTENING,),
        'From tensile tests at two or more speeds or temperatures of your alloy.':
            ('From tensile tests of your alloy at two or more temperatures.',),
        'Enter it with the temperature softening below, or not at all: one without the other '
        'biases every roll force.':
            ('Enter it only with the rate exponent above.',
             'Enter both, or neither: one without the other biases every roll force.'),
    },
    'spray_arcs': {
        'Each spray band around the roll: where it starts, in degrees after the roll gap in the '
        'direction of rotation, and how long it is.':
            ('where each spray band starts, in degrees after the roll gap, and how long it is.',
             'The degrees are counted in the direction of rotation.'),
        'From the header drawing.':
            ('From the header drawing:',),
    },
    'valve_levels_kind': {
        'From the flatness control settings: valves that are only on or off, valves with three '
        'steps, or valves set in 5 % steps.':
            ('From the flatness control settings: only on or off, three steps, or 5 % steps.',),
        'Needs a flatness roll (the loop reads its zones).':
            ('Needs a flatness roll.',
             'The control loop the tool computes reads the zones of the flatness roll.'),
    },
    'step_test_nozzles': {
        'Needs a flatness roll (the loop reads its zones).':
            ('Needs a flatness roll.',
             'The control loop the tool computes reads the zones of the flatness roll.'),
    },
    'softening_per_kelvin': {
        'From tensile tests of your alloy at two temperatures (published: about 0.15 % per K '
        'for a 1100 alloy, derived from two strengths).':
            ('From tensile tests of your alloy at two temperatures.',
             SOFTENING, 'worked out from published strengths.'),
    },
    'event_oil_supply': {
        'If you do not know, leave it: the tool then keeps the oil as before and still shows '
        'both answers for the valve events; with rows of the spray bar entered (under the spray '
        'nozzles) the rows that stay on decide it.':
            ('If you do not know, leave it.',
             'Left open, the tool keeps the oil as before and still shows both answers for the '
             'valve events.',
             'With rows of the spray bar entered (under the spray nozzles) the rows that stay '
             'on decide it.'),
    },
    'stack_law_kind': {
        'Or choose "The published law for 13 µm foil": the one measured stack law for wound '
        'aluminium foil (13 µm oily foil, on loading), valid from 0.4 to 3.8 MPa of coil '
        'pressure, one measurement at one gauge; outside that range or gauge the result says so.':
            ('or choose the published law for 13 µm foil.',
             '"The published law for 13 µm foil" is the one measured stack law for wound '
             'aluminium foil (13 µm oily foil, on loading).',
             'It is valid from 0.4 to 3.8 MPa of coil pressure, one measurement at one gauge; '
             'outside that range or gauge the result says so.'),
    },
    # the stretch test gives the modulus of the whole stand, asked under its own name now
    'mill_modulus': {
        'From the mill-modulus (stretch) test or the gauge-control setup.':
            ('Leave it when you enter the mill modulus of the whole stand.',),
    },
    'gap_mill_stiffness': {
        'The force needed to open the loaded roll gap by 1 mm.':
            ('The force needed to open the loaded roll gap by 1 mm',),
        'From the mill builder\'s data or a stiffness test of your mill.':
            ('the mill builder\'s data or a stiffness test.',
             'The stiffness test is one of your own mill.'),
    },
    'ml_drive_power': {
        'One row for one value (the motor power up to the top roll speed), or a short table of '
        'roll speed and power from the drive\'s data sheet, speeds rising.':
            ('One row for one value: the motor power up to the top roll speed.',
             'From the drive\'s data sheet: roll speed and motor power, one row or a short '
             'table, speeds rising.'),
        'From the mill\'s data sheet.':
            ('From the drive\'s data sheet',),
    },
    'ml_unwind_range': {
        'The tension force over the whole strip width.':
            ('The force over the whole strip width.',),
        'Enter the lowest and the highest value, separated by a comma.':
            ('From the mill\'s data sheet, lowest then highest, separated by a comma.',),
        'From the mill\'s data sheet.':
            ('From the mill\'s data sheet',),
    },
    'ml_rewind_range': {
        'The tension force over the whole strip width.':
            ('The force over the whole strip width.',),
        'Enter the lowest and the highest value, separated by a comma.':
            ('From the mill\'s data sheet, lowest then highest, separated by a comma.',),
        'From the mill\'s data sheet.':
            ('From the mill\'s data sheet',),
    },
    'ml_bending_range': {
        'Enter the lowest and the highest value, separated by a comma.':
            ('From the mill\'s data sheet, lowest then highest, separated by a comma.',),
        'From the mill\'s data sheet.':
            ('From the mill\'s data sheet',),
    },
    'ml_tilt_range': {
        'Far side minus near side (the near side is the barrel end where nozzle 1 is); positive '
        'opens the far end.':
            ('Far side minus near side.',
             'The near side is the barrel end where nozzle 1 is; positive opens the far end.'),
        'Enter the lowest and the highest value, separated by a comma.':
            ('From the mill\'s data sheet, lowest then highest, separated by a comma.',),
        'From the mill\'s data sheet.':
            ('From the mill\'s data sheet',),
    },
    'ml_work_roll_range': {
        'New and fully reground work rolls.':
            ('Fully reground and new work rolls.',),
        'Enter the lowest and the highest value, separated by a comma.':
            ('From the mill\'s data sheet, lowest then highest, separated by a comma.',),
        'From the mill\'s data sheet.':
            ('From the mill\'s data sheet',),
    },
    'ml_backup_roll_range': {
        'New and fully reground backup rolls.':
            ('Fully reground and new backup rolls.',),
        'Enter the lowest and the highest value, separated by a comma.':
            ('From the mill\'s data sheet, lowest then highest, separated by a comma.',),
        'From the mill\'s data sheet.':
            ('From the mill\'s data sheet',),
    },
    'ml_width_range': {
        'Enter the lowest and the highest value, separated by a comma.':
            ('From the mill\'s data sheet, lowest then highest, separated by a comma.',),
        'From the mill\'s data sheet.':
            ('From the mill\'s data sheet',),
    },
    'rs_bearing_centres': {
        'From the roll drawing or the stand drawing: centre to centre of the two backup-roll '
        'bearings, which carry the load into the housing.':
            ('From the roll or stand drawing: centre to centre of the two backup-roll bearings.',
             'These bearings carry the load into the housing.'),
    },
    'rs_backup_diameter': {
        'Only if it differs from the backup-roll diameter under "More details" of your mill '
        '(for example a reground roll).':
            ('Only if it differs from the backup-roll diameter under "More details" of your '
             'mill.',
             'For example a reground roll.'),
    },
    'rs_work_crown': {
        'From the grinding sheet: centre minus barrel end, on the RADIUS (half of a crown on '
        'the diameter); positive = thicker in the middle.':
            ('From the grinding sheet: centre minus barrel end, on the RADIUS; positive = '
             'thicker in the middle.',
             'The crown on the RADIUS is half of a crown on the diameter.'),
    },
    'rs_bending_in_use': {
        'Per chock, from the pass log or the level-2 setting; positive opens the roll gap at '
        'the barrel ends.':
            ('From the pass log or the level-2 setting; positive opens the roll gap at the '
             'barrel ends.',
             'Per chock.'),
    },
    'rs_tilt_in_use': {
        'The screw position of the far side minus the near side (the near side is the barrel '
        'end where nozzle 1 is); positive opens the far end.':
            ('Gap position of the far side minus the near side (at nozzle 1); positive opens '
             'the far end.',
             'The near side is the barrel end where nozzle 1 is.'),
    },
    'rs_entry_flatness': {
        'A flatness reading of the incoming strip (a shapemeter record of the previous pass), '
        'from the strip centre to the edge; longer fibres positive.':
            ('Position from the strip centre, then flatness (longer fibres positive), from the '
             'previous pass\'s record',
             'The record is a flatness roll reading of the incoming strip, from the strip centre '
             'to the edge.'),
        'At least two points.':
            ('at least two points.',),
    },
    're_end_loss': {
        'A heat transfer coefficient at both barrel end faces (sprayed ends lose more).':
            ('A heat transfer coefficient at both barrel end faces.',
             'Sprayed ends lose more.'),
    },
    're_edge_heaters': {
        'Each heated zone along the barrel, measured from the barrel end where nozzle 1 is, and '
        'the power it puts into one work roll.':
            ('Each heated zone: where it starts and ends from nozzle 1\'s barrel end, and its '
             'power into one work roll.',),
    },
    'spray_rows': {
        'From the spray bar drawing: one entry per row of nozzles, with its kind, its share of '
        'the header\'s flow (the shares add up to 100 %), whether it stays on when a flatness '
        'zone closes, and its own coolant temperature if it differs.':
            ('From the spray bar drawing: one entry per row of nozzles, with its kind and its '
             'share of the flow.',
             'The shares of the header\'s flow add up to 100 %.',
             'Also enter whether the row stays on when a flatness zone closes, and its own '
             'coolant temperature if it differs.'),
        'A header whose nozzles are not all the same distance apart is entered as one row (its '
        'share 100 %) with its blocks: the nozzles of each block from nozzle 1, and the spacing '
        'of each block (for example 18 and 22 nozzles at 26 and 35 mm).':
            ('A header whose nozzles are not all the same distance apart is entered as one row '
             '(its share 100 %) with its blocks.',
             'For each block, from nozzle 1: how many nozzles it has and their spacing (for '
             'example 18 and 22 nozzles at 26 and 35 mm).'),
    },
    'bending_in_loop': {
        'It needs the bending range (under "The mill\'s data sheet") and the roll drawings.':
            ('Yes needs the bending range (under "The mill\'s data sheet") and the roll '
             'drawings.',),
    },
    'thickness_class': {
        '"Don\'t know": the tool compares with the tightest class that applies at the final gauge '
        'and names it.':
            ('"Don\'t know": the tool compares with the class the standard supplies when the order '
             'names none (battery collector foil: ordinary, ±5 %), else with the tightest class '
             'that applies at the final gauge, and names it.',),
        'The tolerance classes the catalogue gives for the product you chose, each with its '
        'standard and how the source was read.':
            ('the list holds those of the product you chose.',
             'The tolerance classes are the catalogue\'s, each with its standard and how the '
             'source was read.'),
    },
    'thickness_tolerance': {
        'Only if the order gives its own number instead of a class above: plus or minus, as a '
        'share of the gauge.':
            ('Only if the order gives its own number instead of a class above, as a share of '
             'the gauge.',
             'The number is plus or minus.'),
    },
    'flatness_measured_as': {
        'Needed with the flatness limit: the tool compares its in-mill flatness only with a '
        'limit measured in the mill, on line or free on a table; a limit after levelling is '
        'listed, not compared.':
            ('Needed with the flatness limit.',
             'The tool compares its in-mill flatness only with a limit measured in the mill, '
             'on line or free on a table.',
             'A limit after levelling is listed, not compared.'),
    },
    'disturbance_hardness': {
        'How much the flow stress (hardness) of the incoming coil varies, once per turn of the '
        'entry coil.':
            ('How much the flow stress of the incoming coil varies per turn of that coil',),
        'In per cent of the value, plus or minus.':
            ('plus or minus.',
             'In per cent of the value.'),
        '"Don\'t know": the tool uses the typical size of its sources, 2 % (a cyclic hardness '
        'variation of 2 %, once per revolution of the entry coil, reported for aluminium alloys '
        'from uneven cooling; from a vendor page; for every product), and says so.':
            ('"Don\'t know": the tool uses the typical size of its sources, 2 %, and says so.',
             'That size is a cyclic hardness variation of 2 %, once per revolution of the '
             'entry coil, reported for aluminium alloys from uneven cooling; from a vendor '
             'page; for every product.'),
    },
    'disturbance_friction': {
        'How much the friction in the roll gap varies along the coil.':
            ('How much the friction in the roll gap varies along the coil',),
        'In per cent of the value, plus or minus.':
            ('plus or minus.',
             'In per cent of the value.'),
    },
    'disturbance_entry_tension': {
        'How much the entry (back) tension varies along the coil.':
            ('How much the entry (back) tension varies along the coil',),
        'In per cent of the value, plus or minus.':
            ('plus or minus.',
             'In per cent of the value.'),
    },
    'disturbance_exit_tension': {
        'How much the exit (front) tension varies along the coil.':
            ('How much the exit (front) tension varies along the coil',),
        'In per cent of the value, plus or minus.':
            ('plus or minus.',
             'In per cent of the value.'),
    },
    'disturbance_speed': {
        'How much the rolling speed changes, as at the head and tail of the coil.':
            ('How much the rolling speed changes, as at the head and tail of the coil',),
        'In per cent of the value, plus or minus.':
            ('plus or minus.',
             'In per cent of the value.'),
    },
    'disturbance_stock_gauge': {
        'How much the gauge of the stock varies along its length at the entry of the first pass.':
            ('How much the stock\'s gauge varies along its length at the entry of the first '
             'pass',),
        'In per cent of the value, plus or minus.':
            ('plus or minus.',
             'In per cent of the value.'),
        '"Don\'t know": the tool uses the typical size of its sources, 5 % (a foil stock '
        'thickness variation of 5 % along the length, reported by one foil producer for its '
        'stock; from the full text; for foil products only), and says so.':
            ('"Don\'t know": the tool uses the typical size of its sources, 5 %, and says so.',
             'That size is a foil stock thickness variation of 5 % along the length, reported '
             'by one foil producer for its stock; from the full text; for foil products only.'),
    },
    'stock_crown': {
        'How much the thickness differs across the width of the coil you start from, the larger '
        'of crown and wedge.':
            ('The thickness difference across the width of the coil you start from: the larger '
             'of crown and wedge.',),
    },
    'tensile_strength': {
        'Measured in a tensile test after the last pass (after the pass before it when the last '
        'one is doubled).':
            ('From a tensile test after the last pass (after the pass before it when the last '
             'one is doubled).',),
    },
    'oil_end_point': {
        'The temperature at which the rolling oil has fully distilled, from its data sheet '
        '("distillation end point" or "final boiling point").':
            ('The temperature at which the rolling oil has fully distilled, from its data '
             'sheet.',
             'The sheet calls it "distillation end point" or "final boiling point".'),
    },
    'ac_passes': {
        'The last pass of the route (the final pass), or every checked pass: each pass then '
        'takes its own run, and the check takes longer.':
            ('The last pass of the route (the final pass), or every checked pass.',
             'With every checked pass, each takes its own run, and the check takes longer.'),
    },
    'ac_ramp_up_rate': {
        'The acceleration of the exit strip from thread speed to the run speed.':
            ('The exit strip\'s acceleration from thread speed to run speed.',),
        'Enter the rate or the time below, not both.':
            ('Enter this rate or the time below, not both.',),
    },
    'ac_ramp_down_rate': {
        'The deceleration of the exit strip from the run speed to the tail speed.':
            ('The exit strip\'s deceleration from run speed to tail speed.',),
        'Enter the rate or the time below, not both.':
            ('Enter this rate or the time below, not both.',),
    },
    'rd_entry_loss_static': {
        'The loss torque is counted only with both loss values; "Don\'t know": not included, '
        'and the result says so.':
            ('The loss torque is counted only with both loss values.',
             '"Don\'t know": not included, and the result says so.'),
    },
    'rd_exit_loss_static': {
        'The loss torque is counted only with both loss values; "Don\'t know": not included, '
        'and the result says so.':
            ('The loss torque is counted only with both loss values.',
             '"Don\'t know": not included, and the result says so.'),
    },
    'idle_rolls': {
        'Give each its inertia, or its mass and construction.':
            ('Give each its mass and construction, or its inertia.',),
    },
    'sl_form': {
        'A law you state for your mill: the set-up check then shows one more friction end, '
        '"friction from the law you entered", beside the tool\'s own two.':
            ('The form of a law you state for your mill.',
             'The set-up check then shows one more friction end, "friction from the law you '
             'entered", beside the tool\'s own two.'),
    },
    'recipe_product_gauge': {
        'Filled in from the product you chose (its typical final gauge in the catalogue); '
        'change it to your order\'s gauge.':
            ('Filled in from the product you chose (its typical final gauge in the catalogue).',
             'Change it to your order\'s gauge.'),
    },
    'recipe_transfer': {
        'A gauge the coil must pass through, for example where it goes from one mill to the '
        'next.':
            ('A gauge the coil must pass through',
             'For example where the coil goes from one mill to the next.'),
        'Up to four, each between the stock and the product gauge.':
            ('up to four, each between the stock and the product gauge.',),
    },
    'recipe_max_reduction': {
        'It is not your mill\'s value; enter yours if you have one (5 to 65 %).':
            ('It is not your mill\'s value.',
             'Your mill\'s value, if you have one (5 to 65 %).'),
    },
    # SPEC29 A14: the limits of the product are the exit temperature limits, which can be entered
    'recipe_block_model_range': {
        'Your mill\'s limits and the product\'s published limits always stop a pass.':
            ('Your mill\'s limits and the exit temperature limits always stop a pass.',),
    },
    'recipe_split': {
        'Among the routes with the fewest passes.':
            ('among the routes with the fewest passes.',),
    },
    'recipe_block_herringbone': {
        '"Don\'t know" or No: the tool\'s choice, a pass above the published herringbone band (a '
        'screen for hard aluminium-magnesium alloys) is marked, not stopped.':
            ('"Don\'t know" or No: the tool\'s choice, such a pass is marked, not stopped.',
             'Yes stops a pass above the band (40 % reduction, the tool\'s reading of one '
             'laboratory series).',
             'It acts only for Al-Mg alloys with 2 % Mg or more'),
    },
    'ac_thread_length': {
        'The gap from the roll gap to the rewind reel plus the first wraps.':
            ('The gap from the roll gap to the rewind reel plus the first laps on the rewind '
             'spool.',),
    },
    'ac_heel_wraps': {
        'The wraps of the entry coil left on its spool, not rolled.':
            ('The laps of the entry coil left on its spool, not rolled.',),
    },
    'rv_heel_wraps': {
        'The wraps of the entry coil left on its spool, not rolled.':
            ('The laps of the entry coil left on its spool, not rolled.',),
    },
    'rv_bending_threading': {
        'Per chock; positive opens the roll gap at the barrel ends, negative closes it.':
            ('Positive opens the roll gap at the barrel ends.',
             'Per chock; negative closes it (the roll gap at the barrel ends).'),
    },
    'rv_bending_ramp_up': {
        'Per chock; positive opens the roll gap at the barrel ends, negative closes it.':
            ('Positive opens the roll gap at the barrel ends.',
             'Per chock; negative closes it (the roll gap at the barrel ends).'),
    },
    'rv_bending_run': {
        'Per chock; positive opens the roll gap at the barrel ends, negative closes it.':
            ('Positive opens the roll gap at the barrel ends.',
             'Per chock; negative closes it (the roll gap at the barrel ends).'),
    },
    'rv_bending_slow_down': {
        'Per chock; positive opens the roll gap at the barrel ends, negative closes it.':
            ('Positive opens the roll gap at the barrel ends.',
             'Per chock; negative closes it (the roll gap at the barrel ends).'),
    },
    # the council review of 2026-12-29, finding 7: a check by hand names the stopped mill
    'wiper_cleaning': {
        'Clean the wipers and watch the bands.':
            ('Clean the wipers with the mill stopped, then watch the bands.',),
    },
    'wiper_cleaning@spots': {
        'Clean the wipers and look again.':
            ('Clean the wipers with the mill stopped, then look again.',),
    },
}


if WRITE:
    class MakeTheFixture(unittest.TestCase):
        def test_write(self):
            old = {k: ' '.join(x for x in v if x) for k, v in helps().items()}
            text = json.dumps(old, ensure_ascii=False, sort_keys=True, indent=0)
            Path(WRITE).write_bytes(gzip.compress(text.encode('utf-8'), mtime=0))


def before():
    return json.loads(gzip.decompress(FIXTURE.read_bytes()).decode('utf-8'))


class VisibleHelp(unittest.TestCase):
    def test_at_most_twenty_words(self):
        over = sorted(k for k, (text, _) in helps().items() if count(text) > WORDS)
        self.assertEqual(over, sorted(OVER_BUDGET))
        self.assertEqual(len(OVER_BUDGET), 0)             # 162 of 473 before
        self.assertEqual(bpl.HELP_WORDS, WORDS)

    def test_plain_words_and_no_long_sentence_in_a_fold(self):
        for name, texts in helps().items():
            with self.subTest(question=name):
                for text in texts:
                    self.assertIsNone(BAD.search(text), text)
                    self.assertFalse(text != text.strip() or '  ' in text, text)
                for s in sentences(texts[1]):
                    self.assertLessEqual(count(s), FOLD_SENTENCE, s)

    def test_the_fold_repeats_no_sentence_of_the_help(self):
        for name, (text, more) in helps().items():
            with self.subTest(question=name):
                self.assertEqual(set(sentences(text)) & set(sentences(more)), set())

    def test_the_order_of_the_fields(self):
        """The words of a list's help stand in the order its columns are filled in."""
        for name, words in {
                'pitch_observations': ('speed', 'distance'),
                'pitch_observations@holes': ('speed', 'distance'),
                'pitch_observations@thickness': ('the strip speed', 'time of one repeat'),
                'pitch_observations@scratch': ('speed', 'distance'),
                'pitch_observations@spots': ('speed', 'distance'),
                'spray_rows': ('kind', 'share'), 'ml_drive_power': ('roll speed', 'motor power'),
                'friction_stripes': ('Where', 'how wide', 'how much'),
                'pass_records': ('rolling force', 'forward slip', 'torque', 'strip speed'),
                'roll_profile_scan': ('position', 'deviation'),
                'incoming_ridges': ('position', 'height', 'width'),
                'strip_temperature_scan': ('Position', 'temperature'),
                'grinder_marks': ('The roll', 'marks', 'wheel', 'roll speeds'),
                'spray_arcs': ('starts', 'how long'),
                'rs_entry_flatness': ('Position', 'flatness'),
                're_edge_heaters': ('starts', 'ends', 'power'),
                'valve_events': ('started', 'how long', 'which nozzles', 'flow level'),
                'oil_viscosity_table': ('temperature', 'viscosity'),
                'idle_rolls': ('mass', 'construction', 'inertia')}.items():
            with self.subTest(question=name):
                at = [helps()[name][0].find(w) for w in words]
                self.assertNotIn(-1, at)
                self.assertEqual(at, sorted(at))


class NothingLost(unittest.TestCase):
    def test_every_sentence_of_before_is_said(self):
        old, now = before(), helps()
        self.assertLessEqual(set(old), set(now))
        for name, text in old.items():
            for s in sentences(text):
                with self.subTest(question=name, sentence=s):
                    if any(s in t for t in now[name]):
                        self.assertNotIn(s, REWORDED.get(name, {}))        # no idle row
                        continue
                    for new in REWORDED[name][s]:
                        self.assertTrue(any(new in t for t in now[name]), new)

    def test_every_number_of_before_is_still_there(self):
        now = helps()
        for name, text in before().items():
            if name == 'friction':        # the one 0.03 for all gauges is gone (SPEC29 A12)
                text = text.replace('The demos use 0.03.', '')
            with self.subTest(question=name):
                self.assertLessEqual(set(re.findall(r'\d+(?:\.\d+)?', text)),
                                     set(re.findall(r'\d+(?:\.\d+)?', ' '.join(now[name]))))

    def test_the_table_names_sentences_of_before(self):
        old = before()
        for name, rows in REWORDED.items():
            self.assertLessEqual(set(rows), set(sentences(old[name])), name)


class PageAndSheet(unittest.TestCase):
    def test_what_the_page_reads(self):
        for q in questions():
            d = q.to_dict()
            with self.subTest(question=q.id):
                self.assertEqual((d['help'], d.get('help_more', '')), (q.help, q.help_more))
                self.assertEqual('help_more' in d, bool(q.help_more))
                self.assertEqual({k: w.get('help_more', '') for k, w in d['kind_words'].items()},
                                 {k: q.more_of(k) for k, _, _ in q.kind_words})

    def test_the_data_sheet_has_the_whole_help(self):
        """A sheet has no folds: the rest of a help follows the short one in the same cell."""
        now = helps()
        for q in questions():
            whole = bpl.help_text(*now[q.id])
            with self.subTest(question=q.id):
                self.assertEqual(sheet._help(q, 'causes'), whole)
                self.assertEqual(sheet._help(q, 'setup'),
                                 bpl.help_text(*now.get(f'{q.id}@setup', now[q.id])))
                for kind, _, _ in q.kind_words:
                    self.assertEqual(sheet._kind_text(q, {'fault_kind': kind}, 'help'),
                                     bpl.help_text(*now[f'{q.id}@{kind}']))


if __name__ == '__main__':
    unittest.main()
