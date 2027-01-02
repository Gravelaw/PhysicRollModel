"""The recipe's pass search (SPEC27 package 2): from the stock gauge to the product gauge, the pass
count and the gauge split, and per pass the run speed and the tensions, each with what binds it
and the margin. A screening proposal within the limits the tool knows of, from a screening
model on the rules stated below; never "the right set-up", never a set-up for a mill.

Input ``setup_check.recipe`` (``validate``; kept in the validated case only when entered, so the
inputs of every result without it are unchanged). Result block ``setup_check.recipe``
(``section``; ``not_supplied`` without the input), formed last by ``setup_check.section`` in
its own guard (L6): an error here is this block's FAILED status, the set-up table stands.

Rules (each a named function below, all stated in the result's ``rules``; none is a mill's):

- flow stress of a pass (``flow_stress_of``): ``'route'`` linear in ln(exit gauge) through the
  route's flow stresses (as the engine uses them: entered, estimated or from the hardening law),
  constant outside them [P4R R1]; an entered list the same way; ``'hardening'`` the case's law
  as the mean over the pass, strain from ``hardening.reference_thickness_m``
  (``bite_tribology.schedule_flow_stress``; rate and temperature factors not applied);
- friction (``friction_of``): linear in ln(ENTRY gauge) through the frictions of the pass under
  study and the route rows (entered, or backed out of a logged force, SPEC26), constant outside
  them (SPEC29 A12: the friction falls as the foil gets thinner); one value for every pass where
  the route gives only one, or where the tool's friction law is used [P4R R2];
- speed (``speed_of``): the exit speed of the route row (or of the entered point) with the
  nearest exit gauge, log distance, the faster on a tie; reported with its window per friction
  end, never moved by it (O1, O7);
- tensions (``tensions_of``): shares of the pass's flow stress, those of the route row with
  the nearest exit gauge (or the entered pair), then with ``reel_range`` 'move_tension' moved
  onto the entered reel end they leave (one part in 1e9 inside it, so the moved value reads
  within), with 'report_minimum' onto the maximum only (O4); a moved tension is said with its
  share of the flow stress;
- reduction: between ``min_reduction`` (0.02, the roll-gap models' lower end, P4R 4.1) and
  ``max_reduction`` (0.60 [D, SPEC27: analyst choice], the per-pass maximum of two mill
  listings, P3 1.6 VP, not your mill).

Tiers of limits per candidate pass (L28): the roll gap gives a state (always blocks, no state no
value); E the entered mill limits (``mill_limits.pass_checks`` on ``pass_quantities``; a check
without an entered limit blocks nothing); P the exit temperature limit of the pass
(``exit_temperature.limits``, SPEC29 A14: 110 °C on every pass before the last of a foil route,
80 °C on the last pass of a collector foil, published, or the limits you entered) against the
strip exit temperature of the nominal state's power balance (``band_process.nominal_heating``); M the roll-gap model's reported range for a
foil-model pass below 20 µm (0.9 to 2.3 kN/mm, ``band_diagnosis.bite_credibility``); H the
herringbone onset band (0.40 reduction, our reading of one laboratory series, applied by the tool to
Al-Mg alloys with 2 % Mg or more), a tier only where the case's alloy is one
(``setup_check.herringbone_scope``, the rule of the set-up
row); for another alloy, or one not known, the reduction stands beside the band, not compared. E
and P block, M and H mark unless ``blocking`` names them. NOT a tier: the thickness tolerance
(gauge budget), flatness, chatter, roll contact, bending and every other row of the set-up table
(checked after, by the set-up check on a route; O14).

Search: a log gauge grid (``schedule_search.log_gauge_grid``, exact endpoints and transfer
gauges); a dynamic programme over pass counts keeps, for each gauge, the route reaching it in k
passes with the largest smallest margin of the blocking tiers (a max-min path, exact); the first
k reaching the product gauge is the fewest passes [derived in SPEC27]. The split: equal
reductions per segment between transfer gauges when every pass of them is within the blocking
tiers, else that grid route (O2). A product gauge not reached is tried once more on a grid twice
as fine. Margins compared across tiers: the margin fraction of a check (margin over the limit);
for a temperature its room in K over the room from the strip entry temperature to the limit
(a ranking share only; the result shows a temperature's margin in K) [D, SPEC27: analyst choice].

Nominal roll-gap solves only (``band_diagnosis.NominalPassStates``, the engine's model rule);
no engine run per candidate. Frames and units: gauges m, stresses Pa, speeds m/s of the strip
at exit, forces N, powers W, temperatures K; a reduction is 1 - exit/entry.
NOT modelled here: everything the set-up check adds (L26); a profile hand-over between passes
(O9); a rate term of the flow stress; a friction-against-speed law for aluminium in kerosene
(the speed windows are per friction end).

Propose, then check (SPEC27 package 3). In ``band_diagnosis.diagnose`` a ``propose`` run calls
``prepare`` after ``validate_case`` and before the process inputs: the search runs once on the
case as the engine would use it (``processed``: the flow stress and friction of the process
models where the case asks for them), and when it proposes, ``proposed_case`` writes the proposed
passes as the route of the effective case (``schedule``, ``setup_check.route_labels``; the pass
under study is the last proposed pass). The set-up check then runs unchanged on that route,
every pass its own lean sub-state; nothing of the search replaces a row (L26). ``section``
finishes the block from the stored search: the identity of the search's values with the check's
(``check_identity``: roll force, main-drive power and reel forces equal, the same arithmetic on
the same nominal state; the strip exit temperature of the power balance within
``TEMPERATURE_TOLERANCE_K`` of the engine's pass heating; the same roll-gap model) and the rows
of the check that find a proposed pass outside a limit the search blocks on
(``CHECK_DISAGREES_WITH_THE_SEARCH``; the search is not run again). The entered route is kept in
``entered_route`` and evaluated at the search's level only (O8). A product whose last pass is
doubled (``reject_register.last_pass_doubled`` 'yes') is proposed to the gauge before doubling,
the entry gauge of the doubled last pass of the route, which stays the last pass of the proposed
route (named, not checked); without such a route the block needs input (``_doubled_end``)."""
import copy
import json
import math

from . import band_diagnosis as bd
from . import band_process as bproc
from . import band_products as bpr
from . import band_signatures as bsig
from . import bite_tribology as bt
from . import exit_temperature as etl
from . import friction_start as fstart
from . import mill_limits as ml
from . import reject_register as rr
from . import schedule_search as sch
from . import setup_check as sc
from . import setup_sensitivity as se
from . import thin_gauge as tg

STATUS = 'RECIPE_SCREENING_NOT_A_VERDICT'
SECTION = 'setup_check.recipe'
KEYS = ('mode', 'stock_thickness_m', 'final_thickness_m', 'transfer_thickness_m',
        'max_reduction', 'min_reduction', 'max_passes', 'flow_stress', 'speed_by_gauge',
        'tension_share', 'reel_range', 'blocking', 'split', 'grid_steps', 'friction_levels',
        'states_for', 'plant', 'provenance',
        # SPEC27 package 4: the record (recipe_record)
        'roll_starts', 'stop_time_s',
        # SPEC29 package 12: the reduction of the doubled pass (kept only when entered)
        'doubled_reduction',
        # SPEC29 A14: the exit temperature limits (kept only when entered, R3)
        'exit_temperature_limit_k', 'last_pass_exit_temperature_limit_k')
MODES = ('check_entered', 'propose')
FLOW_STRESS_RULES = ('route', 'hardening')
REEL_RANGES = ('move_tension', 'report_minimum')
SPLITS = ('equal_reductions_else_margin', 'largest_smallest_margin')
STATES_FOR = ('last', 'all')
SEARCH_STATUSES = ('PROPOSED', 'NOT_FOUND_ON_THE_GRID', 'NO_PASS_FROM_THE_STOCK',
                   'NOT_PROPOSED_NEEDS_INPUT')
CHECK_DISAGREES = 'CHECK_DISAGREES_WITH_THE_SEARCH'
SUB_STATUSES = ('NOT_PROPOSED_NEEDS_INPUT', CHECK_DISAGREES)
IDENTITY_STATUSES = ('AGREES', 'DIFFERS', 'NOT_COMPARED')
# SPEC27 package 3 (L13): the strip exit temperature of the power balance against the engine's
# pass heating; measured on the mill-data proposal 7.0e-5 and 8.4e-5 K on the sheet passes and
# below 1e-8 K on the foil passes (SPEC27 section 0 item 5); ten times the largest, rounded up
TEMPERATURE_TOLERANCE_K = 1e-3
PRE_KEY = '_proposal'           # the stored search of a propose run in the effective case only
# the rows of the set-up check that check what a blocking tier of the search checks
BLOCKING_ROWS = {'entered_mill_limits': ('mill_force', 'mill_torque', 'mill_power',
                                         'mill_speed', 'reel_tension_entry',
                                         'reel_tension_exit'),
                 'model_range': ('model_domain',), 'herringbone_band': ('herringbone',)}
WINDOW_STATUSES = ('FOUND', 'NO_LIMIT_UP_TO_THE_END_OF_THE_RANGE', 'NONE_WITHIN',
                   'NOT_FORMED_LAW_REFUSED')
DOUBLED_NOT_PROPOSED = 'DOUBLED_PASS_NOT_PROPOSED'   # the search stops at the gauge before doubling
PROPOSED_FLAG = 'RECIPE_PROPOSED'
NEEDS_INPUT_FLAG = 'RECIPE_NOT_PROPOSED_NEEDS_INPUT'
FLAGS = (PROPOSED_FLAG, NEEDS_INPUT_FLAG)

DEFAULT_MAX_REDUCTION = 0.60    # [D, SPEC27: analyst choice] per-pass maximum of two mill listings
MIN_REDUCTION = 0.02            # the roll-gap models' lower end (P4R 4.1); the default minimum
MODEL_MAX_REDUCTION = 0.65      # the roll-gap models stop here (the input's upper end)
# SPEC29 package 12 (O5): without a route that ends with the doubled pass, the gauge before
# doubling is proposed as product per sheet / (1 - DOUBLED_REDUCTION); a hard doubled pass
# takes at most 50 % [LG-CN45B EX]; the same value for other tempers is the tool's rule
DOUBLED_REDUCTION = 0.5         # [D, SPEC29: analyst choice for tempers other than hard; rule: at most 50 % for a hard doubled pass, LG-CN45B EX]
DOUBLED_REDUCTION_SOURCE = ('the tool\'s rule: at most 50 % for a hard doubled pass [LG-CN45B EX], '
                            'the same 50 % for other tempers [D, SPEC29: analyst choice]; not '
                            'your mill')
DEFAULT_MAX_PASSES = 10
DEFAULT_GRID_STEPS = 36         # [D, SPEC27: analyst choice] log steps (refinement measured)
GRID_STEPS_RANGE = (18, 72)
HEADROOM_SCAN_POINTS = 30       # [D, SPEC27: analyst choice] scan from the maximum reduction down
HEADROOM_BISECTIONS = 12        # [D, SPEC27: analyst choice] refinement of the headroom
WINDOW_BISECTIONS = 10          # [D, SPEC27: analyst choice] refinement of a speed window's top
SPEED_GRID_M_S = (0.3, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0,  # [D, SPEC27: analyst choice]
                  10.0, 13.0, 16.0, 20.0, 25.0, 30.0, 35.0, 40.0)
PLANT_TENSION_SHARE = (0.18, 0.44)   # one plant's table, share of the strength [PK-S16 FT, derived]
FRICTION_FACTOR_RANGE = (0.5, 2.0)
MAX_TRANSFERS = 4
MAX_SPEED_POINTS = 12
MAX_FLOW_STRESS_POINTS = 12
SNAP_REL = 1e-12        # a fine-grid gauge equal to a coarse one within this is the coarse one
REDUCTION_TOL = 1e-12   # reduction bounds compared with this slack (grid rounding)

# the band and the alloys it is applied to are the tool's own (L-RECIPE-04), not a published limit
HERRINGBONE_ORIGIN = ('our reading of one laboratory series, applied by the tool to Al-Mg alloys '
                      'with 2 % Mg or more')
# tiers (L28): id, short letter, plain name, origin word, default blocking, source
TIERS = (
    {'id': 'roll_gap', 'letter': '-', 'name': 'the roll-gap models give a state',
     'origin': 'the model', 'blocks_by_default': True, 'blockable': False,
     'source': 'L-BITE-11 (no state, no value)'},
    {'id': 'entered_mill_limits', 'letter': 'E', 'name': 'the entered mill limits',
     'origin': 'entered', 'blocks_by_default': True, 'blockable': False,
     'source': 'the mill data sheet (mill_limits)'},
    {'id': 'published_product_limit', 'letter': 'P',
     'name': 'the exit temperature limit of the pass, published or entered by you',
     'origin': 'published', 'blocks_by_default': True, 'blockable': False,
     'source': 'PT-T40 (110 °C leaving any pass before the last, foil); PT-T1, PT-T2 (80 °C for a '
               'battery collector foil leaving the final pass)'},
    {'id': 'model_range', 'letter': 'M', 'name': 'the roll-gap model\'s reported range',
     'origin': 'the model\'s reported range', 'blocks_by_default': False, 'blockable': True,
     'source': 'V S3, S4 (0.9 to 2.3 kN/mm for foil-model passes below 20 µm, as model_domain)'},
    {'id': 'herringbone_band', 'letter': 'H', 'name': 'the herringbone onset band',
     'origin': HERRINGBONE_ORIGIN,
     'blocks_by_default': False, 'blockable': True,
     'source': 'our reading of one laboratory series on 5754-O at sheet gauge (Szucs 2020); a '
               'patent (US 5,508,119, Alcoa) says passes on "hard" alloys, by which it means all '
               'alloys other than 1100, are usually held to about 45 %, and that 55 % or more '
               'with ground rolls brings herringbone'},
)
TIER = {t['id']: t for t in TIERS}
DEFAULT_BLOCKING = ('entered_mill_limits', 'published_product_limit')
ALL_TIERS = DEFAULT_BLOCKING + ('model_range', 'herringbone_band')
# what the search says once about the band, by the alloy. The numbers: product-requirements-strip.md
# on HX-S33 (US 5,508,119). The foil sentence: plant-gaps-changes-breaks-yield.md (PK-S16 on oil
# temperature and additive, PG-CAO06 on additive and a lower reduction), phase4-literature.md (local
# lubrication breakdown), process-temperatures.md (T4, T28 on the heat load)
HERRINGBONE_BASIS = (
    'The herringbone band of 40 % reduction is our reading of one laboratory series on 5754-O at '
    'sheet gauge; one patent gives, for alloys other than 1100, about 45 % per pass as the usual '
    'limit and herringbone at 55 % or more with ground rolls. Applying the band to every Al-Mg '
    'alloy with 2 % Mg or more is the tool\'s own step.')
HERRINGBONE_NOT_APPLIED = (
    'One patent says passes on all alloys other than 1100 are usually held to about 45 %, and that '
    '55 % or more with ground rolls brings herringbone; the tool does not apply that.')
HERRINGBONE_ON_FOIL = (
    'No comparison is not a finding of no herringbone risk. On foil, herringbone is published as a '
    'breakdown of the oil film: with the rolling oil (its temperature and additive level) and the '
    'heat load of the pass, and a lower reduction is one of the published remedies. No published '
    'limit on the reduction per pass was found for foil alloys, so the search does not judge it.')
FOIL_GAUGE_M = etl.FOIL_GAUGE_M   # foil: this gauge or thinner (0.2 mm)
NOT_A_TIER = ('The product\'s thickness tolerance (the gauge budget), flatness, chatter, the roll '
              'contact outside the strip, the bending range and every other row of the set-up '
              'table are not tiers of the search: the set-up check checks them on a route (the '
              'gauge budget needs the force derivatives of every pass of the route).')
# mill-limit check -> the key a limit is entered under
E_KEYS = {('separating_force_n', 'maximum'): 'max_separating_force_n',
          ('torque_per_work_roll_nm', 'maximum'): 'max_torque_per_work_roll_nm',
          ('roll_mechanical_power_w', 'maximum'): 'max_roll_mechanical_power_w',
          ('motor_power_w', 'power_curve'): 'main_drive_power_curve',
          ('roll_surface_speed_m_s', 'maximum'): 'max_roll_surface_speed_m_s',
          ('exit_speed_m_s', 'maximum'): 'max_exit_speed_m_s',
          ('entry_reel_tension_n', 'minimum'): 'entry_reel_tension_range_n',
          ('entry_reel_tension_n', 'maximum'): 'entry_reel_tension_range_n',
          ('exit_reel_tension_n', 'minimum'): 'exit_reel_tension_range_n',
          ('exit_reel_tension_n', 'maximum'): 'exit_reel_tension_range_n'}
E_WORDS = {'separating_force_n': 'roll force', 'torque_per_work_roll_nm': 'torque per work roll',
           'roll_mechanical_power_w': 'roll power', 'motor_power_w': 'main-drive power',
           'roll_surface_speed_m_s': 'roll surface speed', 'exit_speed_m_s': 'exit speed',
           'entry_reel_tension_n': 'unwind (entry reel) force',
           'exit_reel_tension_n': 'rewind (exit reel) force'}
E_UNITS = {'separating_force_n': 'N', 'torque_per_work_roll_nm': 'N m',
           'roll_mechanical_power_w': 'W', 'motor_power_w': 'W', 'roll_surface_speed_m_s': 'm/s',
           'exit_speed_m_s': 'm/s', 'entry_reel_tension_n': 'N', 'exit_reel_tension_n': 'N'}
E_EVALUATED = (ml.WITHIN, ml.OUTSIDE, ml.BELOW)
STATE_MODEL_WORDS = {'hitchcock': 'the sheet model',
                     'experimental_mattress': 'the experimental foil model',
                     'reduced_half_space': 'the reduced half-space foil model'}
SPEED_END_WORDS = dict(se.END_WORDS)

BASIS = (
    'A screening proposal: the passes are within the limits the tool knows of (the limits that '
    'stop a pass), from nominal roll-gap solves on the rules stated; not a set-up for a mill and '
    'not a verdict on any route.',
    'Grid search [derived in SPEC27]: gauges on a log grid (schedule_search.log_gauge_grid, exact '
    'endpoints and transfer gauges); for each pass count k = 1, 2, ... a dynamic programme keeps '
    'for each gauge the route reaching it in k passes with the largest smallest margin of the '
    'limits that stop a pass (a max-min path); the first k that reaches the product gauge is the '
    'fewest passes. Routes between grid gauges are not seen; a product gauge not reached is tried '
    'once more on a grid twice as fine.',
    'Margins compared across tiers: margin over the limit (SPEC24 R.5); a temperature by its '
    'room in K over the room from the strip entry temperature to the limit, for ranking only '
    '[D, SPEC27: analyst choice]; a temperature is shown with its room in K. A tension the rule '
    'moved onto a reel end has no margin by construction and is left out of every margin.',
    'The split among routes with the fewest passes (O2): equal reductions per segment between '
    'transfer gauges when every pass of them is within the limits that stop a pass, else the grid '
    'route '
    'with the largest smallest margin.',
    'Strip exit temperature: the power balance of the nominal state (band_process.'
    'nominal_heating: friction power = roll power + net tension power - plastic power, with the '
    'entered strip heat share); the engine\'s pass heating forms it from the slip dissipation; '
    'the two agree within the power-balance tolerance where the balance holds (L-RECIPE-01).',
    'Speed windows per friction end (setup_sensitivity.friction_ends): the friction at speed u '
    'from band_process.offset_friction_law anchored at the pass\'s reference speed and the case '
    'friction, gauge, tensions and flow stress held; speeds 0.3 to 40 m/s [D, SPEC27: analyst '
    'choice] and the reference speed, the top refined by 10 bisections. A window is reported, '
    'never used to move the proposed speed (O7).',
)
LIMITATIONS = (
    'The rules are the tool\'s, not a mill\'s: the flow stress interpolated in ln(gauge) through '
    'the route (or the entered law), the friction of the route by entry gauge, tension shares of the route, '
    'at most 0.60 reduction from two mill listings (L-RECIPE-02).',
    'A gauge grid: a route between grid gauges is not seen; the count held at 24, 36 and 48 '
    'steps on the worked example, the smallest margin of the grid route moved (L-RECIPE-03).',
    'Entered mill limits and the exit temperature limit of the pass (published, or entered by '
    'you) stop a pass; the roll-gap model\'s range '
    'and, for an Al-Mg alloy with 2 % Mg or more, the herringbone band only mark it unless you '
    'make them stop it (for another alloy, or one the tool does not know, the herringbone band is '
    'not compared); the count under '
    'each set of limits the search ran is shown (L-RECIPE-04).',
    'Speed windows are per friction end at a held gauge and tension; the placeholder law\'s end '
    'rests on an unfitted law; a window does not move the proposed speed and says nothing about '
    'plant speeds (L-RECIPE-05).',
    'In a run of the tool the proposal is checked by the set-up check like an entered route; '
    'the search\'s own values are nominal states, and where the check disagrees the result says '
    'so; the route you entered is evaluated at the search\'s level only unless you check it as '
    'your passes (L-RECIPE-06).',
)


# ============================================================================== validation
def _num(key, v, lo=None, hi=None, lo_open=False, hi_open=False, words=''):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError(f'setup_check.recipe.{key} must be a number{words}')
    v = float(v)
    if lo is not None and (v < lo or (lo_open and v <= lo)):
        raise ValueError(f'setup_check.recipe.{key} must be '
                         f'{_range_words(lo, hi, lo_open, hi_open)}{words}')
    if hi is not None and (v > hi or (hi_open and v >= hi)):
        raise ValueError(f'setup_check.recipe.{key} must be '
                         f'{_range_words(lo, hi, lo_open, hi_open)}{words}')
    return v


def _range_words(lo, hi, lo_open, hi_open):
    a = '(' if lo_open else '['
    b = ')' if hi_open else ']'
    return f'in {a}{lo:g}, {hi:g}{b}' if hi is not None else f'above {lo:g}'


def _gauge_points(key, v, value_key, value_words, lo, hi, n_max):
    if (not isinstance(v, list) or not 1 <= len(v) <= n_max
            or not all(isinstance(x, dict) for x in v)):
        raise ValueError(f'setup_check.recipe.{key} must be null or a list of 1 to {n_max} '
                         f'objects {{exit_thickness_m, {value_key}}}')
    out = []
    for i, x in enumerate(v):
        extra = sorted(set(x) - {'exit_thickness_m', value_key})
        if extra or 'exit_thickness_m' not in x or value_key not in x:
            raise ValueError(f'setup_check.recipe.{key}[{i}] must have exactly the keys '
                             f'exit_thickness_m and {value_key}')
        h = _num(f'{key}[{i}].exit_thickness_m', x['exit_thickness_m'], 0.0, 0.01, True)
        y = _num(f'{key}[{i}].{value_key}', x[value_key], lo, hi, True, False,
                 f' ({value_words})')
        out.append({'exit_thickness_m': h, value_key: y})
    hs = [p['exit_thickness_m'] for p in out]
    if len(set(hs)) != len(hs):
        raise ValueError(f'setup_check.recipe.{key} must give each exit gauge once')
    return out


def validate(section, case=None):
    """Strict keys; defaults applied where they do not depend on the rest of the case (those
    are resolved by ``resolve`` and stated in ``inputs_used``). Messages read
    "setup_check.recipe.<key> must be ..."."""
    if not isinstance(section, dict):
        raise ValueError('setup_check.recipe must be an object or null')
    extra = sorted(set(section) - set(KEYS))
    if extra:
        raise ValueError(f'setup_check.recipe has unknown keys {extra}; allowed: {list(KEYS)}')
    prov = section.get('provenance')
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError('setup_check.recipe.provenance must be a non-empty text')
    out = {'provenance': prov}
    mode = section.get('mode', 'check_entered')
    if mode not in MODES:
        raise ValueError(f'setup_check.recipe.mode must be one of {list(MODES)}')
    out['mode'] = mode
    stock = section.get('stock_thickness_m')
    out['stock_thickness_m'] = (None if stock is None else _num(
        'stock_thickness_m', stock, 0.0, 0.01, True, False, ' (the incoming stock gauge, m)'))
    final = section.get('final_thickness_m')
    # SPEC29 package 2: from the lowest floor of any kind of last pass (4.0 µm per sheet,
    # doubled); resolve applies the floors of the product's kind of last pass
    out['final_thickness_m'] = (None if final is None else _num(
        'final_thickness_m', final, tg.lowest_floor_m(), 0.01, False, True,
        ' (the product gauge per sheet, m; below 4.0 µm no kind of last pass is rolled: '
        + tg.FLOORS['doubled'][0]['sentence'] + ')'))
    if out['stock_thickness_m'] is not None and out['final_thickness_m'] is not None \
            and not out['final_thickness_m'] < out['stock_thickness_m']:
        raise ValueError('setup_check.recipe.final_thickness_m must be below '
                         'stock_thickness_m (the product gauge is thinner than the stock)')
    tr = section.get('transfer_thickness_m', [])
    if tr is None:
        tr = []
    if not isinstance(tr, list) or len(tr) > MAX_TRANSFERS:
        raise ValueError(f'setup_check.recipe.transfer_thickness_m must be a list of 0 to '
                         f'{MAX_TRANSFERS} gauges')
    tr = [_num(f'transfer_thickness_m[{i}]', x, 0.0, 0.01, True) for i, x in enumerate(tr)]
    if len(set(tr)) != len(tr):
        raise ValueError('setup_check.recipe.transfer_thickness_m must give each gauge once')
    for x in tr:
        if (out['stock_thickness_m'] is not None and not x < out['stock_thickness_m']) or \
                (out['final_thickness_m'] is not None and not x > out['final_thickness_m']):
            raise ValueError('setup_check.recipe.transfer_thickness_m must lie strictly between '
                             'the stock gauge and the product gauge')
    out['transfer_thickness_m'] = sorted(tr, reverse=True)
    mx = section.get('max_reduction')
    out['max_reduction'] = (None if mx is None else _num(
        'max_reduction', mx, 0.05, MODEL_MAX_REDUCTION, False, False,
        ' (the largest reduction of one pass; the roll-gap models stop at 0.65)'))
    mn = section.get('min_reduction')
    out['min_reduction'] = (None if mn is None else _num(
        'min_reduction', mn, MIN_REDUCTION, 1.0, False, True,
        ' (the smallest reduction of one pass; the roll-gap models start at 0.02)'))
    top = out['max_reduction'] if out['max_reduction'] is not None else DEFAULT_MAX_REDUCTION
    if out['min_reduction'] is not None and not out['min_reduction'] < top:
        raise ValueError(f'setup_check.recipe.min_reduction must be below max_reduction '
                         f'({top:g}): otherwise no pass is possible')
    mp = section.get('max_passes')
    if mp is not None and (isinstance(mp, bool) or not isinstance(mp, int)
                           or not 1 <= mp <= sc.MAX_ROUTE_PASSES):
        raise ValueError(f'setup_check.recipe.max_passes must be null or a whole number from 1 '
                         f'to {sc.MAX_ROUTE_PASSES}')
    out['max_passes'] = mp
    fs = section.get('flow_stress')
    if fs is None or (isinstance(fs, str) and fs in FLOW_STRESS_RULES):
        out['flow_stress'] = fs
    elif isinstance(fs, list):
        if not 2 <= len(fs) <= MAX_FLOW_STRESS_POINTS:
            raise ValueError(f'setup_check.recipe.flow_stress must be "route", "hardening" or a '
                             f'list of 2 to {MAX_FLOW_STRESS_POINTS} points')
        out['flow_stress'] = _gauge_points('flow_stress', fs, 'mean_flow_stress_pa',
                                           'a flow stress in Pa above 0', 0.0, 2e9,
                                           MAX_FLOW_STRESS_POINTS)
    else:
        raise ValueError('setup_check.recipe.flow_stress must be null, "route", "hardening" or '
                         'a list of {exit_thickness_m, mean_flow_stress_pa}')
    if section.get('doubled_reduction') is not None:   # SPEC29 package 12 (key only then, R3)
        out['doubled_reduction'] = _num(
            'doubled_reduction', section['doubled_reduction'], MIN_REDUCTION,
            MODEL_MAX_REDUCTION, False, False,
            ' (the reduction of the doubled last pass, used for the gauge before doubling when '
            'no route ends with the doubled pass)')
    for k, what in ((etl.KEYS[etl.EARLIER], 'the passes before the last'),
                    (etl.KEYS[etl.LAST], 'the last pass')):
        if section.get(k) is not None:      # SPEC29 A14 (key only then, R3)
            out[k] = _num(k, section[k], *etl.RANGE_K, words=(
                f' (the strip exit temperature limit of {what}, K: 40 to 200 °C)'))
    sp = section.get('speed_by_gauge')
    out['speed_by_gauge'] = (None if sp is None else _gauge_points(
        'speed_by_gauge', sp, 'exit_speed_m_s', 'an exit speed in m/s above 0', 0.0, 100.0,
        MAX_SPEED_POINTS))
    ts = section.get('tension_share')
    if ts is not None:
        if not isinstance(ts, dict) or sorted(ts) != ['entry', 'exit']:
            raise ValueError('setup_check.recipe.tension_share must be null or {entry, exit}')
        ts = {k: _num(f'tension_share.{k}', ts[k], 0.0, 0.9, True, True,
                      ' (a share of the pass\'s flow stress)') for k in ('entry', 'exit')}
    out['tension_share'] = ts
    rr_ = section.get('reel_range', 'move_tension')
    if rr_ not in REEL_RANGES:
        raise ValueError(f'setup_check.recipe.reel_range must be one of {list(REEL_RANGES)}')
    out['reel_range'] = rr_
    bl = section.get('blocking', [])
    if bl is None:
        bl = []
    if not isinstance(bl, list) or any(x not in ('model_range', 'herringbone_band') for x in bl):
        raise ValueError('setup_check.recipe.blocking must be a list from "model_range", '
                         '"herringbone_band"')
    if len(set(bl)) != len(bl):
        raise ValueError('setup_check.recipe.blocking must name each tier once')
    out['blocking'] = [x for x in ('model_range', 'herringbone_band') if x in bl]
    split = section.get('split', SPLITS[0])
    if split not in SPLITS:
        raise ValueError(f'setup_check.recipe.split must be one of {list(SPLITS)}')
    out['split'] = split
    gs = section.get('grid_steps')
    if gs is not None and (isinstance(gs, bool) or not isinstance(gs, int)
                           or not GRID_STEPS_RANGE[0] <= gs <= GRID_STEPS_RANGE[1]):
        raise ValueError(f'setup_check.recipe.grid_steps must be null or a whole number from '
                         f'{GRID_STEPS_RANGE[0]} to {GRID_STEPS_RANGE[1]}')
    out['grid_steps'] = gs
    fl = section.get('friction_levels')
    if fl is not None:
        if not isinstance(fl, list) or not 1 <= len(fl) <= 4:
            raise ValueError('setup_check.recipe.friction_levels must be null or a list of 1 to '
                             '4 factors')
        fl = [_num(f'friction_levels[{i}]', x, *FRICTION_FACTOR_RANGE,
                   words=' (a factor on the case friction)') for i, x in enumerate(fl)]
        if len(set(fl)) != len(fl):
            raise ValueError('setup_check.recipe.friction_levels must give each factor once')
    out['friction_levels'] = fl
    st = section.get('states_for', 'last')
    if st not in STATES_FOR:
        raise ValueError(f'setup_check.recipe.states_for must be one of {list(STATES_FOR)}')
    out['states_for'] = st
    # SPEC27 package 5: the plant's own recipe values (null or an object; strict keys)
    from . import recipe_record
    out['plant'] = recipe_record.validate_plant(section.get('plant'), case)
    # SPEC27 package 4 (O10, O7): a second roll start for the crown part; the time of a quick
    # stop at the slow-down (null: that cell needs the input)
    rs_ = section.get('roll_starts', 'as_entered')
    if rs_ not in recipe_record.ROLL_STARTS:
        raise ValueError('setup_check.recipe.roll_starts must be one of '
                         f'{list(recipe_record.ROLL_STARTS)}')
    out['roll_starts'] = rs_
    t = section.get('stop_time_s')
    out['stop_time_s'] = None if t is None else _num(
        'stop_time_s', t, 0.0, recipe_record.STOP_TIME_MAX_S, True, False,
        words=' (seconds from the run speed to standstill), or null')
    return {k: out[k] for k in KEYS if k in out}     # the optional keys only when entered


# ============================================================================== rules
def _route_rows(checked):
    """The route's schedule rows (the checked passes of the set-up check); none with an empty
    schedule (the route is then the pass under study alone, which is not a plant route)."""
    return [p for p in checked if p['row_index'] >= 1]


def _nearest(points, h1):
    """The point (exit gauge first) with the nearest exit gauge in log distance; the faster
    (larger second value) on a tie, then the first."""
    best = None
    for i, pt in enumerate(points):
        key = (abs(math.log(h1 / pt[0])), -pt[1], i)
        if best is None or key < best[0]:
            best = (key, pt)
    return best[1]


def _interp_ln(points, h1):
    """Linear in ln(exit gauge) through ``points`` ((h, y) sorted by h), constant outside."""
    pts = sorted(points)
    if h1 <= pts[0][0]:
        return pts[0][1]
    if h1 >= pts[-1][0]:
        return pts[-1][1]
    for (ha, ya), (hb, yb) in zip(pts, pts[1:]):
        if ha <= h1 <= hb:
            if hb == ha:
                return ya
            t = math.log(h1 / ha) / math.log(hb / ha)
            return ya + t * (yb - ya)
    return pts[-1][1]


def _doubled_end(case, rc, pid, d_from, missing):
    """The end of the search for a product whose last pass is doubled (``last_pass_doubled``
    'yes'; SPEC24 decision 2 and R.5): the entry gauge of the doubled last pass of the route,
    the gauge before doubling. The tool does not model the doubled pass, so it does not propose
    it; without a route that ends with the doubled pass the gauge before doubling is not known
    and is asked for (no default for a mill value, L20). The catalogue's published final-pass
    entry span is quoted, not used."""
    from_words = ('you entered material.final_pass_doubled true'
                  if d_from == 'material.final_pass_doubled'
                  else 'the catalogue gives the product\'s last pass as doubled')
    out = {'status': DOUBLED_NOT_PROPOSED, 'last_pass_doubled': 'yes',
           'last_pass_doubled_from': d_from, 'doubled_label': None,
           'entry_thickness_m': None, 'exit_thickness_m': None,
           'catalogue_entry_span_m': None}
    fp = getattr(bpr.product(pid), 'final_pass', None)
    span = getattr(fp, 'entry_gauge_m', None)
    cat = ''
    if span is not None:
        out['catalogue_entry_span_m'] = [span.low, span.high]
        rng = (sc.q(span.low, 'm') if span.low == span.high
               else f'{sc.q(span.low, "m")} to {sc.q(span.high, "m")}')
        cat = (f' The catalogue publishes {rng} as this product\'s final-pass entry gauge; that '
               'is not your mill\'s and is not used.')
    passes = []
    if case.get('schedule'):
        passes, _, _ = sc.route(case, {'route_labels': (case.get('setup_check') or {})
                                       .get('route_labels')})
    # a product gauge below the last pass of the route: the doubled pass comes after the route
    # you entered, which is set beside the proposal and does not end with it
    fin = rc['final_thickness_m']
    after = bool(passes) and fin is not None and \
        fin < passes[-1]['src']['exit_thickness_m'] * (1 - 1e-9)
    if not passes or after:
        if fin is None:
            missing.append((f'the gauge entering the doubled last pass ({from_words}; the tool '
                            'stops at the gauge before doubling): the product gauge per sheet, '
                            'or a schedule whose route ends with the doubled pass',
                            'setup_check.recipe.final_thickness_m'))
            out['sentence'] = (f'The product\'s last pass is doubled ({from_words}); without a '
                               'product gauge or a route that ends with the doubled pass, the '
                               'tool does not know the gauge before doubling.' + cat)
            return out
        # SPEC29 package 12 (O5): the gauge before doubling by the rule, or the entered
        # reduction of the doubled pass
        red = rc.get('doubled_reduction')
        red_from = 'entered (setup_check.recipe.doubled_reduction)' if red is not None else \
            DOUBLED_REDUCTION_SOURCE
        red = DOUBLED_REDUCTION if red is None else red
        h0 = fin / (1 - red)
        out.update(entry_thickness_m=h0, exit_thickness_m=fin, doubled_reduction=red,
                   doubled_reduction_from=red_from,
                   gauge_before_doubling_from=f'product gauge per sheet / (1 - {red:g})')
        out['sentence'] = (f'The product\'s last pass is doubled ({from_words}); '
                           + (f'your route ends at {sc.q(passes[-1]["src"]["exit_thickness_m"], "m")}'
                              ', above the product gauge, so ' if after else
                              'no route ends with the doubled pass, so ') +
                           f' the gauge before doubling is '
                           f'{sc.q(h0, "m")}: the product gauge {sc.q(fin, "m")} per sheet at a '
                           f'reduction of {red:.0%} of the doubled pass ({red_from}). The tool '
                           'does not propose the doubled pass itself: the proposal ends at the '
                           'gauge before doubling, and the doubled pass is shown after it as an '
                           'estimate (one strip of twice the gauge).' + cat)
        return out
    last = passes[-1]
    h0, h1 = last['src']['entry_thickness_m'], last['src']['exit_thickness_m']
    out.update(doubled_label=last['label'], entry_thickness_m=h0, exit_thickness_m=h1)
    if fin is not None and not abs(fin - h1) <= 1e-9 * max(fin, h1):
        missing.append((f'a product gauge equal to the exit gauge of the doubled last pass '
                        f'{last["label"]} ({sc.q(h1, "m")}; you entered {sc.q(fin, "m")})',
                        'setup_check.recipe.final_thickness_m'))
    out['sentence'] = (f'The product\'s last pass is doubled ({from_words}); the tool does not '
                       f'propose the doubled pass: the proposal ends at {sc.q(h0, "m")}, the '
                       f'gauge entering the doubled pass {last["label"]} of your route '
                       f'({sc.q(h0, "m")} → {sc.q(h1, "m")}), which the set-up check names and '
                       'does not check.' + cat)
    return out


def _floor_lines(out, rc, doubled, b, missing):
    """SPEC29 package 2: the product gauge against the floors of its kind of last pass
    (``thin_gauge.FLOORS``). Refused below the refuse floor (the floors' sentence as the
    missing line); below 8 µm with the kind not known, the kind is asked for; a single sheet of
    6 to below 8 µm is covered with a mark and not proposed (the roll gap reaches a strip of
    8 µm today, ``thin_gauge.ROLL_GAP_REACH_M``). A doubled product is searched to the gauge
    before doubling (``_doubled_end``), which must be one the roll gap reaches; its gauge per
    sheet takes the doubled floors."""
    key = 'setup_check.recipe.final_thickness_m'
    kind = tg.kind_from_word(doubled)
    if kind == 'doubled':
        d = out['doubled']
        prod = d['exit_thickness_m'] if d['exit_thickness_m'] is not None else \
            rc['final_thickness_m']
        if b < tg.ROLL_GAP_REACH_M - tg.GAUGE_TOL_M:
            missing.append((f'a gauge before doubling the roll gap reaches (now {sc.q(b, "m")}): '
                            + tg.REACH_SENTENCE, 'schedule'))
        if prod is None:
            return
        level, sentence, _ = tg.floor_level(prod, kind)
        if level == 'refuse':
            missing.append((f'a gauge per sheet of the doubled last pass at or above '
                            f'{sc.q(tg.floor_m(kind, "cover_marked"), "m")} (now '
                            f'{sc.q(prod, "m")}). {sentence}', key))
        elif level == 'cover_marked':
            d['sentence'] += (f' The product gauge of {sc.q(prod, "m")} per sheet is covered '
                              f'with a mark: {sentence}')
        return
    level, sentence, _ = tg.floor_level(b, kind)
    if level == 'refuse':
        missing.append((f'a product gauge at or above the floor of a single-sheet last pass, '
                        f'{sc.q(tg.floor_m("single_sheet", "cover_marked"), "m")} (now '
                        f'{sc.q(b, "m")}). {sentence}', key))
    elif level == tg.NEEDS_KIND:
        missing.append((f'whether the last pass is doubled, for a product gauge of '
                        f'{sc.q(b, "m")}. {sentence}', 'material.final_pass_doubled'))
    elif level == 'cover_marked':
        missing.append((f'a product gauge the roll gap reaches: {sc.q(b, "m")} single sheet is '
                        'covered with a mark, not proposed: the roll gap reaches 8 µm of strip '
                        f'today (ROLL_GAP_REACH_M). {sentence}', key))


def doubled_block(rules, case=None):
    """``doubled_pass`` of the block and the search: present when the product's last pass is
    doubled (status ``DOUBLED_PASS_NOT_PROPOSED``). With ``case`` and a known gauge before
    doubling, SPEC29 package 12 adds ``estimate``: the doubled pass as one strip of twice the
    gauge (``thin_gauge.one_strip``), the route's doubled pass, or without a route the pass under
    study's flow stress, friction, tensions and speed at the doubled pass's gauges (said)."""
    d = rules.get('doubled')
    if d is None:
        return None
    out = dict(d)
    if case is not None and d.get('entry_thickness_m') is not None:
        if d.get('doubled_label') is None:
            out['friction'] = pack_friction(case, rules, d['entry_thickness_m'])
        out['estimate'] = doubled_estimate(case, d, out.get('friction'))
    return out


def pack_friction(case, rules, h0):
    """The friction of a proposed doubled pass (``h0``: the entry gauge per sheet) by the entry
    gauge of the PACK, the strip in the roll gap. Where every friction of the route (or of the
    pass under study) is still the tool's starting value for a single sheet, the starting value of
    published double passes (``friction_start.pack_start``); else the route's frictions by entry
    gauge, or the friction entered for the pass under study."""
    f = rules.get('friction') or {}
    p = case['pass']
    points = f.get('points') or [(p['entry_thickness_m'], p['friction_coefficient'])]
    mu = fstart.pack_start(2 * h0)
    if (mu is not None and case['model_options']['bite_model'] == 'auto_half_space'
            and all(fstart.is_start_value(y, x) for x, y in points)):
        return {'value': mu, 'source': 'published_double_passes',
                'range': list(fstart.pack_range(2 * h0)),
                'words': 'the starting value for a double pass of this gauge: '
                         + fstart.PACK_BASIS}
    if f.get('points'):
        return {'value': friction_of(rules, 2 * h0), 'source': 'route_by_entry_gauge',
                'words': 'from the frictions of your route, at the entry gauge of the two sheets '
                         'together'}
    return {'value': p['friction_coefficient'], 'source': 'pass_under_study',
            'words': 'the friction entered for the pass under study'}


def doubled_estimate(case, d, friction=None):
    """The doubled pass of a recipe block as one strip of twice the gauge (an estimate); its
    error is its own status. ``friction``: ``pack_friction``'s record for a proposed pass."""
    try:
        row = next((r for r in case.get('schedule') or []
                    if d.get('doubled_label') is not None and r['label'] == d['doubled_label']),
                   None)
        if row is not None:
            src, label, src_words = row, row['label'], 'the doubled pass of your route'
        else:
            src = dict(case['pass'], entry_thickness_m=d['entry_thickness_m'],
                       exit_thickness_m=d['exit_thickness_m'])
            label = 'doubled pass (proposed gauges)'
            src_words = ('the gauges before and after doubling, with the flow stress, friction, '
                         'tensions and speed of the pass under study (as entered, not proposed)')
            if friction is not None and friction['source'] != 'pass_under_study':
                src['friction_coefficient'] = friction['value']
                src_words = ('the gauges before and after doubling, with the flow stress, '
                             'tensions and speed of the pass under study (as entered, not '
                             f'proposed) and a friction of {friction["value"]:.3g}, '
                             + friction['words'])
        est = tg.one_strip(case, src, 'doubled', label=label,
                           kind_from=d.get('last_pass_doubled_from') or 'not entered')
        est['pass_from'] = src_words
        return est
    except (ValueError, KeyError, TypeError, ArithmeticError) as exc:
        return {'status': 'FAILED', 'error': f'doubled estimate: {exc}'}


def resolve(case, rc, checked, result=None):
    """The rules of one search from the validated input ``rc`` and the effective case: a dict
    of the values used with their sources, or ``missing`` (plain names and keys). ``checked``:
    the set-up check's checked route passes (``setup_check.route``)."""
    rows = _route_rows(checked)
    missing = []
    out = {'missing': missing, 'route_labels': [p['label'] for p in rows]}
    # gauges
    if rc['stock_thickness_m'] is not None:
        out['stock'] = (rc['stock_thickness_m'], 'entered')
    elif rows:
        out['stock'] = (rows[0]['src']['entry_thickness_m'],
                        f'the entry gauge of the first route row ({rows[0]["label"]})')
    else:
        missing.append(('the stock gauge', 'setup_check.recipe.stock_thickness_m'))
    pid = (case.get('setup_check') or {}).get('product') or case['material'].get('product')
    doubled, d_from = rr.last_pass_doubled(pid, case) if pid else ('not_known', None)
    if doubled == 'yes':
        # SPEC27 scope: the search stops at the gauge before doubling and says so
        out['doubled'] = _doubled_end(case, rc, pid, d_from, missing)
        if out['doubled']['entry_thickness_m'] is not None:
            out['final'] = (out['doubled']['entry_thickness_m'],
                            f'the entry gauge of the doubled last pass of your route '
                            f'({out["doubled"]["doubled_label"]}): the gauge before doubling'
                            if out['doubled']['doubled_label'] is not None else
                            'the gauge before doubling: '
                            + out['doubled']['gauge_before_doubling_from'] + ' ('
                            + out['doubled']['doubled_reduction_from'] + ')')
    elif rc['final_thickness_m'] is not None:
        out['final'] = (rc['final_thickness_m'], 'entered')
    elif rows:
        out['final'] = (rows[-1]['src']['exit_thickness_m'],
                        f'the exit gauge of the last checked route row ({rows[-1]["label"]})')
    else:
        missing.append(('the product gauge', 'setup_check.recipe.final_thickness_m'))
    if 'stock' in out and 'final' in out:
        a, b = out['stock'][0], out['final'][0]
        if not b < a:
            missing.append(('a product gauge below the stock gauge (now '
                            f'{sc.q(b, "m")} against {sc.q(a, "m")})',
                            'setup_check.recipe.final_thickness_m'))
        else:
            _floor_lines(out, rc, doubled, b, missing)
        for x in rc['transfer_thickness_m']:
            if not b < x < a:
                missing.append((f'a transfer gauge between the stock and the product gauge '
                                f'({sc.q(x, "m")} is not)',
                                'setup_check.recipe.transfer_thickness_m'))
    out['transfers'] = list(rc['transfer_thickness_m'])
    out['max_reduction'] = (rc['max_reduction'] if rc['max_reduction'] is not None
                            else DEFAULT_MAX_REDUCTION)
    out['max_reduction_source'] = ('entered' if rc['max_reduction'] is not None else
                                   'the tool\'s rule: the per-pass maximum of two mill listings '
                                   '(P3 1.6 VP), not your mill')
    out['min_reduction'] = (rc['min_reduction'] if rc['min_reduction'] is not None
                            else MIN_REDUCTION)
    out['min_reduction_source'] = ('entered' if rc['min_reduction'] is not None else
                                   'the roll-gap models\' lower end (P4R 4.1)')
    if not out['min_reduction'] < out['max_reduction']:
        missing.append(('a smallest reduction below the largest',
                        'setup_check.recipe.min_reduction'))
    out['max_passes'] = rc['max_passes'] or DEFAULT_MAX_PASSES
    out['grid_steps'] = rc['grid_steps'] or DEFAULT_GRID_STEPS
    # flow stress
    fs = rc['flow_stress']
    hard = case.get('hardening')
    if fs is None:
        fs = 'hardening' if hard is not None else ('route' if rows else None)
        fs_from = 'default'
    else:
        fs_from = 'entered'
    if fs == 'hardening':
        if hard is None:
            missing.append(('a work-hardening law for the flow stress', 'hardening'))
        else:
            out['flow_stress'] = {'rule': 'hardening', 'from': fs_from,
                                  'law': bproc.hardening_law(hard, case['material']),
                                  'reference_m': hard['reference_thickness_m'],
                                  'prior': hard['prior_equivalent_strain'],
                                  'words': ('the case\'s work-hardening law, the mean over each '
                                            'pass from the reference gauge '
                                            f'{sc.q(hard["reference_thickness_m"], "m")} '
                                            '(rate and temperature factors not applied)')}
            if hard.get('anneals'):      # SPEC29 package 16: the law with its anneals
                out['flow_stress']['anneals'] = hard['anneals']
                out['flow_stress']['words'] += (' with the anneal steps you entered '
                                                '(hardening.anneals)')
    elif fs == 'route':
        if not rows:
            missing.append(('the flow stress of the passes (a route, a work-hardening law or '
                            'a list of flow stresses by gauge)', 'setup_check.recipe.flow_stress'))
        else:
            pts = [(p['src']['exit_thickness_m'], p['src']['mean_flow_stress_pa']) for p in rows]
            out['flow_stress'] = {'rule': 'route', 'from': fs_from, 'points': pts,
                                  'words': ('linear in ln(exit gauge) through the route\'s flow '
                                            'stresses, constant outside them (P4R R1)')}
    elif isinstance(fs, list):
        pts = [(p['exit_thickness_m'], p['mean_flow_stress_pa']) for p in fs]
        out['flow_stress'] = {'rule': 'entered', 'from': 'entered', 'points': pts,
                              'words': ('linear in ln(exit gauge) through the flow stresses '
                                        'you entered, constant outside them')}
    else:
        missing.append(('the flow stress of the passes (a route, a work-hardening law or a list '
                        'of flow stresses by gauge)', 'setup_check.recipe.flow_stress'))
    # speed
    if rc['speed_by_gauge'] is not None:
        out['speed'] = {'rule': 'entered', 'points': [
            (p['exit_thickness_m'], p['exit_speed_m_s'], None) for p in rc['speed_by_gauge']],
            'words': 'the speed you entered at the nearest exit gauge (log distance)'}
    elif rows:
        out['speed'] = {'rule': 'route', 'points': [
            (p['src']['exit_thickness_m'], p['src']['exit_speed_m_s'], p['label'])
            for p in rows], 'words': ('the exit speed of the route row with the nearest exit '
                                      'gauge (log distance, the faster on a tie)')}
    else:
        missing.append(('a run speed by gauge (a route or speed_by_gauge)',
                        'setup_check.recipe.speed_by_gauge'))
    # tensions
    if rc['tension_share'] is not None:
        out['tension'] = {'rule': 'entered', 'entry': rc['tension_share']['entry'],
                          'exit': rc['tension_share']['exit'],
                          'words': 'the shares of the flow stress you entered'}
    elif rows:
        pts = []
        for p in rows:
            y = p['src']['mean_flow_stress_pa']
            pts.append((p['src']['exit_thickness_m'], p['src']['entry_tension_pa'] / y,
                        p['src']['exit_tension_pa'] / y, p['label']))
        out['tension'] = {'rule': 'route', 'points': pts,
                          'words': ('the entry and exit tension shares of the flow stress of the '
                                    'route row with the nearest exit gauge')}
    else:
        missing.append(('tensions (a route or tension_share)', 'setup_check.recipe.tension_share'))
    out['reel_range'] = rc['reel_range']
    # H is a limit of the search only for the alloys the tool applies the band to
    applies, why = sc.herringbone_scope(case['material'])
    out['herringbone'] = {'applies': applies, 'why': why,
                          'asked': 'herringbone_band' in rc['blocking'],
                          'foil': (out.get('final') or (math.inf,))[0]
                          <= FOIL_GAUGE_M * (1 + 1e-9)}
    out['tiers'] = tuple(t for t in ALL_TIERS if t != 'herringbone_band' or applies == 'yes')
    out['blocking'] = tuple(t for t in DEFAULT_BLOCKING + tuple(rc['blocking'])
                            if t in out['tiers'])
    out['split'] = rc['split']
    out['friction_levels_factors'] = rc['friction_levels']
    out['width'] = case['pass']['width_m']
    # friction: the pass under study's, and by entry gauge where the route gives more than one
    mu = case['pass']['friction_coefficient']
    rf = sc.route_friction_rows(result or {}, case).get(0) if result is not None else None
    closure = bool((case.get('tribology') or {}).get('use_computed_friction'))
    if rf is not None:
        src = rf.get('friction_source', 'entered')
    else:
        src = 'computed_closure' if closure else 'entered'
    words = {'entered': 'as you entered it for the pass under study',
             'backed_out_of_logged_force': 'backed out of the roll force logged for the pass '
                                           'under study',
             'computed_closure': 'from the tool\'s friction law for the pass under study (the '
                                 'law is not fitted)'}.get(src, src)
    out['friction'] = {'value': mu, 'source': src, 'words': words,
                       'rule': 'one_value_for_every_pass'}
    pts = [] if closure else friction_points(case, result, rows, mu)
    if len(pts) > 1 and any(y != pts[0][1] for _, y in pts):
        out['friction'].update(rule='route_by_entry_gauge', points=pts, words=(
            'linear in ln(entry gauge) through the frictions of the pass under study and of the '
            'route rows, constant outside them'))
    out['product'] = case['setup_check']['product'] or case['material'].get('product')
    # SPEC29 A14: the exit temperature limits; before a doubled pass every pass is "before the
    # last" (the doubled pass is not checked)
    out['exit_limits'] = etl.limits(out['product'], (out.get('final') or (None,))[0],
                                    etl.entered_k(case))
    out['last_exit_gauge_m'] = (None if out.get('doubled') or 'final' not in out
                                else out['final'][0])
    lim = case.get('mill_limits')
    out['mill_limits'] = lim
    out['eta'] = (lim['drive_efficiency'] if lim is not None
                  and lim['drive_efficiency'] is not None else 1.0)
    return out


def flow_stress_of(rules, h0, h1):
    """(flow stress Pa, words) of a pass h0 -> h1 by the rule."""
    f = rules['flow_stress']
    if f['rule'] == 'hardening':
        ref = max(f['reference_m'], h0)
        anneals = f.get('anneals')
        gauges = bproc.schedule_gauges(ref, h0, h1, anneals)
        res = bt.schedule_flow_stress(gauges, f['law'], prior_equivalent_strain=f['prior'],
                                      anneals=anneals)
        return res['passes'][-1]['mean_flow_stress_pa'], f['words']
    return _interp_ln(f['points'], h1), f['words']


def speed_of(rules, h1):
    """(exit speed m/s, words) of a pass by its exit gauge."""
    s = rules['speed']
    h, u, label = _nearest(s['points'], h1)
    if label is not None:
        return u, (f'the exit speed of the route row {label.split(" ")[0]} (exit gauge '
                   f'{sc.q(h, "m")}, the nearest)')
    return u, f'the speed you entered at {sc.q(h, "m")} (the nearest exit gauge)'


def friction_points(case, result, rows, mu):
    """[(entry gauge m, friction)] of the pass under study and the route rows, one per gauge (the
    pass under study first, then the rows in order): the entered friction, or the one backed out
    of the row's logged force (``process.route_friction``)."""
    found = {case['pass']['entry_thickness_m']: mu}
    used = sc.route_friction_rows(result, case) if result is not None else {}
    for p in rows:
        rf = used.get(p.get('row_index'))
        y = (rf.get('friction_used') if rf is not None
             else p['src'].get('friction_coefficient'))
        h0 = p['src']['entry_thickness_m']
        if y is not None and not any(abs(h - h0) <= 1e-9 * h0 for h in found):
            found[h0] = y
    return sorted(found.items())


def friction_of(rules, h0, factor=1.0):
    """The friction of a proposed pass by its entry gauge ``h0``."""
    f = rules['friction']
    return (_interp_ln(f['points'], h0) if f.get('points') else f['value']) * factor


def tension_shares_of(rules, h1):
    t = rules['tension']
    if t['rule'] == 'entered':
        return t['entry'], t['exit'], t['words']
    h, s_e, s_x, label = _nearest([(p[0], p[1], p[2], p[3]) for p in t['points']], h1)
    return s_e, s_x, (f'the shares of the route row {label.split(" ")[0]} (exit gauge '
                      f'{sc.q(h, "m")}, the nearest): {_g(s_e)} and {_g(s_x)} of its flow stress')


def tensions_of(rules, h0, h1, y):
    """(entry Pa, exit Pa, moved list, words) by the share rule and the reel range."""
    s_e, s_x, words = tension_shares_of(rules, h1)
    te, tx = s_e * y, s_x * y
    moved = []
    lim = rules['mill_limits']
    w = rules['width']
    if lim is not None:
        for side, h, key in (('entry', h0, 'entry_reel_tension_range_n'),
                             ('exit', h1, 'exit_reel_tension_range_n')):
            rng = lim.get(key)
            if not rng:
                continue
            lo, hi = rng[0] / (w * h), rng[1] / (w * h)
            t = te if side == 'entry' else tx
            # one part in 1e9 inside the end, so the moved value reads within (L11)
            if t > hi:
                new, end, force = hi * (1 - 1e-9), 'maximum', rng[1]
            elif t < lo and rules['reel_range'] == 'move_tension':
                new, end, force = lo * (1 + 1e-9), 'minimum', rng[0]
            else:
                continue
            share = new / y
            moved.append({'side': side, 'rule_pa': t, 'used_pa': new, 'reel_end': end,
                          'reel_force_n': force, 'share_of_flow_stress': share,
                          'outside_plant_band': not (PLANT_TENSION_SHARE[0] <= share
                                                     <= PLANT_TENSION_SHARE[1]),
                          'words': _moved_words(side, end, force, share)})
            if side == 'entry':
                te = new
            else:
                tx = new
    return te, tx, moved, words


def _moved_words(side, end, force, share):
    reel = 'unwind' if side == 'entry' else 'rewind'
    s = (f'moved onto the {reel}\'s entered {end} of {sc.q(force, "N")}: {_g(share)} of the '
         'flow stress')
    lo, hi = PLANT_TENSION_SHARE
    if share > hi:
        s += f', above the {_g(lo)} to {_g(hi)} of one plant\'s practice'
    elif share < lo:
        s += f', below the {_g(lo)} to {_g(hi)} of one plant\'s practice'
    return s


def _g(x):
    return sc._g(x)


# ============================================================================== one pass
class PassEvaluator:
    """One candidate pass through every tier, memoised (one nominal solve per distinct pass)."""

    def __init__(self, case, rules, nominal=None, friction_factor=1.0):
        self.case = case
        self.rules = rules
        self.nom = nominal if nominal is not None else bd.NominalPassStates(case)
        self.factor = friction_factor
        # the pass under study's friction times the factor (the headline of a friction level)
        self.mu = rules['friction']['value'] * friction_factor
        self.memo = {}
        self.tried = 0
        trib = case.get('tribology')
        self.entry_k = trib['strip_entry_temperature_k'] if trib else None

    # ---- the pass
    def src(self, h0, h1, u=None, mu=None):
        y, y_words = flow_stress_of(self.rules, h0, h1)
        te, tx, moved, t_words = tensions_of(self.rules, h0, h1, y)
        if u is None:
            u, u_words = speed_of(self.rules, h1)
        else:
            u_words = 'the speed of the window scan'
        src = {'entry_thickness_m': h0, 'exit_thickness_m': h1, 'mean_flow_stress_pa': y,
               'friction_coefficient': (friction_of(self.rules, h0, self.factor) if mu is None
                                        else mu),
               'entry_tension_pa': te, 'exit_tension_pa': tx, 'exit_speed_m_s': u}
        return src, {'flow_stress': y_words, 'tension': t_words, 'speed': u_words,
                     'tension_moved': moved}

    def evaluate(self, h0, h1, u=None, mu=None, src=None, moved=None):
        """The candidate pass h0 -> h1 (by the rules; ``u``, ``mu`` override the speed and
        the friction; ``src`` a pass as entered, ``moved`` its moved tensions)."""
        if src is None:
            src, words = self.src(h0, h1, u, mu)
        else:
            words = {'flow_stress': 'as entered', 'tension': 'as entered',
                     'speed': 'as entered', 'tension_moved': moved or []}
        key = tuple(src[k] for k in ('entry_thickness_m', 'exit_thickness_m',
                                     'mean_flow_stress_pa', 'friction_coefficient',
                                     'entry_tension_pa', 'exit_tension_pa', 'exit_speed_m_s'))
        if key in self.memo:
            return self.memo[key]
        self.tried += 1
        ev = {'src': src, 'words': words, 'reduction': 1 - src['exit_thickness_m']
              / src['entry_thickness_m'], 'tension_moved': words['tension_moved'],
              'refused': None, 'checks': []}
        try:
            st = self.nom.state(src)
            if tg.fallback_not_used(self.case['model_options']['bite_model'], st['model'],
                                    src['exit_thickness_m'], st.get('flags'),
                                    st['force_n'] / self.case['pass']['width_m']):
                # SPEC29 package 11 (ruling B): a not-credible thin fallback is shown in the
                # engine's blocks, never used here: the candidate reads as before the package,
                # a pass with no roll gap
                raise ValueError(tg.FALLBACK_NOT_USED_REASON)
        except ValueError as exc:
            ev['refused'] = str(exc)
            ev['checks'] = self._checks(ev, None, None, None)
            self.memo[key] = ev
            return ev
        q, _ = ml.pass_quantities(self.case, src, st, self.rules['eta'])
        heat, heat_error = None, None
        if self.case.get('tribology') is not None:
            try:
                heat = bproc.nominal_heating(self.case, src, st)
            except ValueError as exc:
                heat_error = str(exc)
        fpw = st['force_n'] / self.case['pass']['width_m']
        ev.update(model=bproc.STATE_MODEL_NAME.get(st['model'], st['model']),
                  force_n=st['force_n'], force_per_width_n_m=fpw,
                  forward_slip_fraction=st['forward_slip_fraction'],
                  motor_power_w=q['motor_power_w'],
                  roll_mechanical_power_w=q['roll_mechanical_power_w'],
                  roll_surface_speed_m_s=q['roll_surface_speed_m_s'],
                  torque_per_work_roll_nm=q['torque_per_work_roll_nm'],
                  strip_exit_temperature_k=None if heat is None else heat['exit_temperature_k'],
                  state=st)
        ev['checks'] = self._checks(ev, st, q, (heat, heat_error))
        self.memo[key] = ev
        return ev

    def _checks(self, ev, st, q, heat):
        out = []
        r = ev['reduction']
        lim = self.rules['mill_limits']
        blocking = set(self.rules['blocking'])
        # E: the entered mill limits
        if st is not None:
            if lim is None:
                out.append(_check('entered_mill_limits', 'mill_limits', None, None, None,
                                  None, False, 'NOT_CHECKED_NEEDS_INPUT',
                                  'not checked: needs the mill data sheet (mill_limits)'))
            else:
                regen = (q['torque_per_work_roll_nm'] or 0) < 0
                for c in ml.pass_checks(lim, q, None, regen):
                    qty, kind = c['quantity'], c['check']
                    name = f'{qty}.{kind}'
                    key = E_KEYS.get((qty, kind), qty)
                    if c['status'] == ml.NOT_ENTERED:
                        out.append(_check('entered_mill_limits', name, c['value'],
                                          E_UNITS.get(qty), None, kind, False,
                                          'NOT_CHECKED_NEEDS_INPUT',
                                          'not checked: needs the mill data sheet\'s '
                                          f'{kind.replace("_", " ")} for the '
                                          f'{E_WORDS.get(qty, qty)} (mill_limits.{key})'))
                        continue
                    if c['status'] not in E_EVALUATED:
                        out.append(_check('entered_mill_limits', name, c['value'],
                                          E_UNITS.get(qty), c['limit'], kind, False,
                                          'NOT_CHECKED', c['reason']))
                        continue
                    reported_only = (kind == 'minimum' and 'reel' in qty
                                     and self.rules['reel_range'] == 'report_minimum')
                    row = _check('entered_mill_limits', name, c['value'], E_UNITS.get(qty),
                                 c['limit'], kind, c['status'] not in ml.NOT_MET,
                                 c['status'], c['reason'], margin=c['margin'],
                                 fraction=c['margin_fraction'])
                    # a tension the rule moved onto this reel end: zero margin by
                    # construction, left out of every margin criterion
                    row['set_by_rule'] = any(m['side'] + '_reel_tension_n' == qty
                                             and m['reel_end'] == kind
                                             for m in ev['tension_moved'])
                    if reported_only:
                        row['blocks'] = False
                        row['reported_only'] = True
                        row['words'] += (' Reported only: the reel minimum is not a limit of '
                                         'the search (reel_range "report_minimum").')
                    row['limit_key'] = f'mill_limits.{key}'
                    out.append(row)
        # P: the exit temperature limit of the pass, published or entered
        limit = None if st is None else self.exit_limit(ev['src']['exit_thickness_m'])
        if limit is not None:
            h, err = heat
            if self.case.get('tribology') is None:
                out.append(_check('published_product_limit', 'strip_exit_temperature', None,
                                  'K', None, 'maximum', False, 'NOT_CHECKED_NEEDS_INPUT',
                                  'not checked: the strip exit temperature needs tribology '
                                  '(the strip heat share and entry temperature)'))
            elif h is None:
                row = _check('published_product_limit', 'strip_exit_temperature', None, 'K',
                             None, 'maximum', False, 'NOT_FORMED',
                             f'the strip exit temperature could not be formed: {err}')
                row['blocks_when_not_formed'] = True
                out.append(row)
            else:
                t_k = h['exit_temperature_k']
                lim_k = limit['limit_c'] + 273.15
                within = not etl.exceeds(t_k - 273.15, limit)
                margin = lim_k - t_k
                room = lim_k - self.entry_k
                rank = margin / room if room > 0 else (0.0 if within else -1.0)
                row = _check('published_product_limit', 'strip_exit_temperature', t_k, 'K',
                             lim_k, 'maximum', within,
                             'WITHIN_LIMIT' if within else 'OUTSIDE_LIMIT',
                             f'strip exit temperature {sc.q(t_k, "K")} against '
                             f'{etl.words(limit, sc.q(lim_k, "K"))} '
                             f'({sc.q(margin, "K difference")} of room)', margin=margin,
                             fraction=None)
                row.update(limit_name=etl.words(limit, sc.q(lim_k, 'K')),
                           origin=limit['origin'])
                row.update(margin_unit='K', rank_fraction=rank,
                           margin_fraction_status='TEMPERATURE_MARGIN_IN_KELVIN_ONLY')
                out.append(row)
        # M: the roll-gap model's reported range
        if st is not None:
            fpw = ev['force_per_width_n_m']
            mark, _ = bd.bite_credibility(st.get('flags'), fpw)
            if mark is not None:
                lo, hi = bd.FOIL_LOAD_RANGE_N_M
                m, frac, fs, ref = sc.margin_of(fpw, (lo, hi), 'window')
                within = sc.is_within(m, ref)
                out.append(_check('model_range', 'force_per_width', fpw, 'N/m', [lo, hi],
                                  'window', within,
                                  'WITHIN_LIMIT' if within else 'OUTSIDE_LIMIT',
                                  f'force per width {sc.q(fpw, "N/m")} against the 0.9 to 2.3 '
                                  'kN/mm reported for foil-model passes below 20 µm',
                                  margin=m, fraction=frac))
        # H: the herringbone onset band (needs no solve)
        out.append(self.herringbone(r))
        for c in out:
            c.setdefault('blocks', c['tier'] in blocking)
            c.setdefault('set_by_rule', False)
            c.setdefault('origin', TIER[c['tier']]['origin'])
        return out

    def exit_limit(self, exit_gauge_m):
        """The exit temperature limit of a pass by its exit gauge: the pass that makes the
        product gauge is the last (``exit_temperature``); None where there is no limit."""
        last = self.rules['last_exit_gauge_m']
        return self.rules['exit_limits'][
            etl.LAST if last is not None and exit_gauge_m <= last * (1 + 1e-9) else etl.EARLIER]

    def herringbone(self, r):
        lim_h = bsig.HERRINGBONE_ELEVATED_REDUCTION
        applies, why = sc.herringbone_scope(self.case['material'])
        if applies != 'yes':             # beside the band, as the row of the set-up table
            return dict(_check(
                'herringbone_band', 'reduction', r, 'fraction', lim_h, 'maximum', None,
                'NO_COMPARISON_OTHER_ALLOY',
                f'reduction {sc.q(r, "fraction")} beside the herringbone onset band of '
                f'{sc.q(lim_h, "fraction")}; no comparison: the tool applies the band only '
                f'to Al-Mg alloys with 2 % Mg or more (its own reading), and {why}'), blocks=False)
        m, frac, fs, ref = sc.margin_of(r, lim_h, 'maximum')
        within = sc.is_within(m, ref)
        return _check('herringbone_band', 'reduction', r, 'fraction', lim_h, 'maximum',
                      within, 'WITHIN_LIMIT' if within else 'OUTSIDE_LIMIT',
                      f'reduction {sc.q(r, "fraction")} against the herringbone onset band of '
                      f'{sc.q(lim_h, "fraction")}', margin=m, fraction=frac)

    # ---- tiers
    def violations(self, ev, tiers):
        """Plain words of what a pass breaks among ``tiers`` (the roll gap always)."""
        if ev['refused']:
            return [('roll_gap', 'the roll gap gives no state: ' + _short(ev['refused']))]
        out = []
        for c in ev['checks']:
            if c['tier'] not in tiers or c.get('reported_only'):
                continue
            if c.get('blocks_when_not_formed'):
                out.append((c['tier'], c['words']))
            elif c['evaluated'] and not c['within']:
                out.append((c['tier'], limit_words(c)))
        return out

    def margin(self, ev, tiers):
        """The smallest ranking margin among the evaluated checks of ``tiers`` (a tension
        moved onto a reel end and a reported-only minimum left out), with that check."""
        best = None
        for c in ev['checks']:
            if c['tier'] not in tiers or not c['evaluated'] or c.get('set_by_rule') \
                    or c.get('reported_only'):
                continue
            f = c.get('rank_fraction', c.get('margin_fraction'))
            if f is None:
                continue
            if best is None or f < best[0]:
                best = (f, c)
        return best


def _check(tier, check, value, unit, limit, kind, within, status, words, margin=None,
           fraction=None):
    evaluated = status in ('WITHIN_LIMIT', 'OUTSIDE_LIMIT') or status in E_EVALUATED
    out = {'tier': tier, 'check': check, 'value': value, 'unit': unit, 'limit': limit,
           'limit_kind': kind, 'evaluated': evaluated, 'within': bool(within) if evaluated
           else None, 'status': status, 'margin': margin, 'margin_fraction': fraction,
           'words': words}
    if fraction is not None:
        out['rank_fraction'] = fraction
    return out


def _short(text, n=200):
    t = ' '.join(str(text).split())
    return t if len(t) <= n else t[:n - 3] + '...'


def limit_words(c):
    """The limit a check names, with its origin."""
    t = c['tier']
    if t == 'entered_mill_limits':
        qty = c['check'].split('.')[0]
        w = E_WORDS.get(qty, qty.replace('_', ' '))
        lim = c['limit']
        kind = c['limit_kind']
        what = ('maximum' if kind in ('maximum', 'power_curve') else 'minimum')
        tail = '' if lim is None else f' of {sc.q(lim, E_UNITS.get(qty, ""))}'
        if kind == 'power_curve':
            return f'the entered main-drive power curve{tail} at that roll speed (entered)'
        return f'the entered {what} {w}{tail} (entered)'
    if t == 'published_product_limit':
        return c.get('limit_name', 'the exit temperature limit')
    if t == 'model_range':
        return 'the roll-gap model\'s reported range of 0.9 to 2.3 kN/mm (the model\'s range)'
    if t == 'herringbone_band':
        return f'the herringbone band of 40 % reduction ({HERRINGBONE_ORIGIN})'
    return c.get('words', '')


def _tier_set_words(tiers):
    names = {'entered_mill_limits': 'the entered mill limits',
             'published_product_limit': 'the exit temperature limits',
             'model_range': 'the roll-gap model\'s range',
             'herringbone_band': 'the herringbone band'}
    ws = [names[t] for t in ALL_TIERS if t in tiers]
    return ws[0] if len(ws) == 1 else ', '.join(ws[:-1]) + ' and ' + ws[-1]


# ============================================================================== the search
class GridSearch:
    """The dynamic programme over a log gauge grid for one blocking set."""

    def __init__(self, ev, rules):
        self.ev = ev
        self.rules = rules

    def _grid(self, steps, coarse=None):
        r = self.rules
        # interior gauges to 13 significant digits, so that grids whose steps divide one
        # another (12, 24, 48; 18, 36, 72) share their gauges exactly and every pass is solved
        # once; the endpoints and transfer gauges stay exact
        exact = {r['stock'][0], r['final'][0]} | set(r['transfers'])
        g = [x if x in exact else float(f'{x:.13g}') for x in sch.log_gauge_grid(
            r['stock'][0], r['final'][0], steps, tuple(r['transfers']))]
        if coarse:
            for i, x in enumerate(g):
                for c in coarse:
                    if abs(x - c) <= SNAP_REL * c:
                        g[i] = c
                        break
        # an interior gauge that rounds (or snaps) onto a transfer gauge is that gauge, once
        return list(dict.fromkeys(g))

    def edge(self, a, b, block, marking):
        """(marks, margin, check) of the pass a -> b within the blocking tiers, else None
        (and the words of what ended it)."""
        r = 1 - b / a
        if r < self.rules['min_reduction'] - REDUCTION_TOL or \
                r > self.rules['max_reduction'] + REDUCTION_TOL:
            return None, 'outside the reduction rule'
        if 'herringbone_band' in block:          # needs no solve
            hb = self.ev.herringbone(r)
            if hb['evaluated'] and not hb['within']:
                return None, limit_words(hb)
        e = self.ev.evaluate(a, b)
        v = self.ev.violations(e, block)
        if v:
            return None, '; '.join(w for _, w in v)
        marks = len(self.ev.violations(e, marking)) if marking else 0
        m = self.ev.margin(e, block)
        return (marks, math.inf if m is None else m[0], None if m is None else m[1]), None

    def route(self, steps, block, marking, retry=True, coarse=None):
        grid = self._grid(steps, coarse)
        n = len(grid)
        tr = self.rules['transfers']

        def skips(i, j):
            return any(grid[i] > c * (1 + 1e-9) and grid[j] < c * (1 - 1e-9) for c in tr)
        best = {0: (-math.inf, [0], 0)}
        tried = 0
        first_ends = []
        no_first = False
        for k in range(1, self.rules['max_passes'] + 1):
            nxt = {}
            for i, (nb, path, mk) in best.items():
                for j in range(i + 1, n):
                    if 1 - grid[j] / grid[i] > self.rules['max_reduction'] + REDUCTION_TOL \
                            or skips(i, j):
                        break
                    res, why = self.edge(grid[i], grid[j], block, marking)
                    tried += 1
                    if res is None:
                        if k == 1:
                            first_ends.append((grid[j], why))
                        continue
                    lab = (max(nb, -res[1]), path + [j], mk + res[0])
                    if j not in nxt or lab[0] < nxt[j][0]:
                        nxt[j] = lab
            if n - 1 in nxt:
                nb, path, mk = nxt[n - 1]
                return {'status': 'PROPOSED', 'passes': k,
                        'gauges_m': [grid[x] for x in path], 'marks_outside': mk,
                        'smallest_margin': None if nb == -math.inf or -nb == math.inf
                        else -nb, 'grid_steps': steps, 'grid_points': n,
                        'candidates_tried': tried, 'grid': grid}
            if not nxt:
                no_first = k == 1
                break
            best = nxt
        if retry:
            r2 = self.route(2 * steps, block, marking, retry=False, coarse=grid)
            r2['retried_from_steps'] = steps
            r2['candidates_tried'] += tried
            return r2
        status = 'NO_PASS_FROM_THE_STOCK' if no_first else 'NOT_FOUND_ON_THE_GRID'
        out = {'status': status, 'passes': None, 'gauges_m': [], 'grid_steps': steps,
               'grid_points': n, 'candidates_tried': tried, 'grid': grid}
        if status == 'NO_PASS_FROM_THE_STOCK':
            out['first_pass_ends'] = [{'exit_thickness_m': h, 'ended_by': w}
                                      for h, w in first_ends]
        return out

    def equal_split(self, gauges):
        """Equal reductions per segment between transfer gauges, with the segment counts of
        ``gauges`` (a grid route)."""
        r = self.rules
        bounds = [r['stock'][0]] + list(r['transfers']) + [r['final'][0]]
        eq = [bounds[0]]
        for a, b in zip(bounds, bounds[1:]):
            n_seg = sum(1 for x, y in zip(gauges, gauges[1:])
                        if x <= a * (1 + 1e-9) and y >= b * (1 - 1e-9))
            ratio = (b / a) ** (1.0 / n_seg)
            seg = [a * ratio ** i for i in range(n_seg + 1)]
            seg[-1] = b
            eq += seg[1:]
        return eq

    def route_values(self, gauges, block, marking):
        """(within, marks outside, smallest margin and its check, what breaks) of a route."""
        bad, marks, best = [], 0, None
        for i, (a, b) in enumerate(zip(gauges, gauges[1:]), 1):
            rr_ = 1 - b / a
            if rr_ < self.rules['min_reduction'] - REDUCTION_TOL or \
                    rr_ > self.rules['max_reduction'] + REDUCTION_TOL:
                bad.append((i, 'the reduction rule'))
                continue
            e = self.ev.evaluate(a, b)
            v = self.ev.violations(e, block)
            if v:
                bad.append((i, '; '.join(w for _, w in v)))
                continue
            marks += len(self.ev.violations(e, marking)) if marking else 0
            m = self.ev.margin(e, block)
            if m is not None and (best is None or m[0] < best[0]):
                best = (m[0], m[1], i)
        return not bad, marks, best, bad


def tier_sets(chosen, tiers=ALL_TIERS):
    """The tier sets a search runs (L28): the chosen one, and, where they differ, the default
    one and every tier blocking (``tiers``: those that apply to the case's alloy)."""
    out = [tuple(chosen)]
    for s in (DEFAULT_BLOCKING, tiers):
        if set(s) != set(chosen) and all(set(s) != set(x) for x in out):
            out.append(tuple(s))
    return out


def run_set(gs, rules, block):
    marking = tuple(t for t in rules['tiers'] if t not in block)
    solves0 = gs.ev.nom.solves
    route = gs.route(rules['grid_steps'], block, marking)
    out = {'blocking': list(block), 'marking': list(marking), 'status': route['status'],
           'passes': route['passes'], 'grid_route_gauges_m': route['gauges_m'],
           'grid_steps': route['grid_steps'],
           'retried_from_steps': route.get('retried_from_steps'),
           'candidates_tried': route['candidates_tried']}
    if route['status'] == 'NO_PASS_FROM_THE_STOCK':
        out['first_pass_ends'] = route['first_pass_ends']
    if route['status'] != 'PROPOSED':
        out.update(proposal_gauges_m=[], split_used=None, marks_outside=None,
                   smallest_margin=None, grid_route_smallest_margin=None,
                   solves_added=gs.ev.nom.solves - solves0)
        out['_grid'] = route['grid']
        return out
    g = route['gauges_m']
    _, mk_g, best_g, _ = gs.route_values(g, block, marking)
    out['grid_route_smallest_margin'] = None if best_g is None else best_g[0]
    out['grid_route_marks_outside'] = mk_g
    chosen, split_used, why = g, 'grid_route', None
    if rules['split'] == 'equal_reductions_else_margin':
        eq = gs.equal_split(g)
        ok, _, _, bad = gs.route_values(eq, block, marking)
        if ok:
            chosen, split_used = eq, 'equal_reductions'
        else:
            why = bad
    ok, mk, best, _ = gs.route_values(chosen, block, marking)
    out.update(proposal_gauges_m=chosen, split_used=split_used, marks_outside=mk,
               smallest_margin=None if best is None else best[0],
               smallest_margin_pass=None if best is None else best[2],
               smallest_margin_check=None if best is None else _check_ref(best[1]),
               equal_split_outside=None if why is None else [
                   {'pass': i, 'ended_by': w} for i, w in why],
               solves_added=gs.ev.nom.solves - solves0)
    out['_grid'] = route['grid']
    return out


def _check_ref(c):
    return {'tier': c['tier'], 'check': c['check'], 'limit_words': limit_words(c),
            'margin': c['margin'], 'margin_unit': c.get('margin_unit', c['unit'])}


# ============================================================================== per pass
def headroom(ev, h0, block):
    """The largest reduction within the blocking tiers from entry gauge ``h0``: a scan from the
    maximum reduction down (``HEADROOM_SCAN_POINTS``), then ``HEADROOM_BISECTIONS`` (the
    feasibility is not monotone in the reduction, P4R 4.1). Returns a ``binds`` record."""
    r_max, r_min = ev.rules['max_reduction'], ev.rules['min_reduction']

    def bad(r):
        return ev.violations(ev.evaluate(h0, h0 * (1 - r)), block)
    v_top = bad(r_max)
    rule = ('the rule you set' if ev.rules['max_reduction_source'] == 'entered'
            else 'the reduction rule')
    if not v_top:
        return {'value': r_max, 'status': 'AT_THE_REDUCTION_RULE', 'by': 'rule',
                'what': f'{rule} (at most {_g(r_max)})',
                'origin': 'entered' if rule == 'the rule you set' else 'the tool\'s rule',
                'words': f'Up to {sc.q(r_max, "fraction")} reduction from this entry gauge is '
                         f'within the limits that stop a pass; {rule} (at most {_g(r_max)}) '
                         'ends it.'}
    grid = [r_max - (r_max - r_min) * i / HEADROOM_SCAN_POINTS
            for i in range(1, HEADROOM_SCAN_POINTS + 1)]
    lo, hi = None, r_max
    for r in grid:
        if not bad(r):
            lo = r
            break
        hi = r
    if lo is None:
        w = '; '.join(x for _, x in v_top)
        return {'value': None, 'status': 'NONE_WITHIN', 'by': 'limit', 'what': w,
                'origin': _origin_of(v_top),
                'words': f'No reduction from {sc.q(r_min, "fraction")} to '
                         f'{sc.q(r_max, "fraction")} from this entry gauge is within the '
                         f'limits that stop a pass: {w}.'}
    for _ in range(HEADROOM_BISECTIONS):
        mid = 0.5 * (lo + hi)
        if bad(mid):
            hi = mid
        else:
            lo = mid
    v = bad(hi)
    w = '; '.join(x for _, x in v)
    below, above = ev.evaluate(h0, h0 * (1 - lo)), ev.evaluate(h0, h0 * (1 - hi))
    if below.get('model') and above.get('model') and below['model'] != above['model']:
        w += (f' (the roll-gap model changes here: {STATE_MODEL_WORDS.get(below["model"])} '
              f'below, {STATE_MODEL_WORDS.get(above["model"])} above)')
    return {'value': lo, 'status': 'FOUND', 'by': 'limit', 'what': w, 'origin': _origin_of(v),
            'words': f'Up to {sc.q(lo, "fraction")} reduction from this entry gauge is within '
                     f'the limits that stop a pass; {w} ends it.'}


def _origin_of(v):
    return '; '.join(dict.fromkeys(
        'entered' if t == 'published_product_limit' and w.endswith('entered)')
        else TIER[t]['origin'] for t, w in v))


def _law_of(ev, base, end):
    """mu(u) of one friction end for the pass ``base`` (its nominal state), or (None, reason)."""
    case = ev.case
    trib = case.get('tribology')
    mu0 = base['src']['friction_coefficient']
    u0 = base['src']['exit_speed_m_s']
    if end == 'friction_held':
        return (lambda u: (mu0, None)), None
    if trib is None:
        return None, 'no friction law: the case has no tribology'
    if end == 'entered_law':
        ec = se.entered_context(trib['speed_law'], mu0, u0)
        if ec['status'] != 'FORMED':
            return None, ec['reason']

        def f(u):
            mu, why = se.entered_friction(ec, u)
            return mu, (None if why is None else why[1])
        return f, None
    try:
        case_p = dict(case, **{'pass': dict(case['pass'], **base['src'])})
        law, _ = bproc.offset_friction_law(se.end_tribology(trib, end), case_p,
                                           bproc.state_bite_view(base['state']))
    except bproc.SECTION_ERRORS as exc:
        return None, str(exc)

    def g(u):
        try:
            return law(u, grouped=True)[0], None
        except bproc.SECTION_ERRORS as exc:
            return None, str(exc)
    return g, None


def speed_window(ev, h0, h1, block, ends=None):
    """The speed window of one proposed pass per friction end (gauge, tensions and flow
    stress held): the lowest and highest grid speed within the blocking tiers, the top refined
    by ``WINDOW_BISECTIONS``, and what ends each side. ``ends``: the friction ends (default
    ``setup_sensitivity.friction_ends(case, 'exit_speed')``)."""
    base = ev.evaluate(h0, h1)
    u_ref = base['src']['exit_speed_m_s']
    if ends is None:
        ends = se.friction_ends(ev.case, 'exit_speed')
    out = {'reference_speed_m_s': u_ref, 'ends': {}, 'end_order': list(ends)}
    top_end = SPEED_GRID_M_S[-1]
    lim_missing = ev.rules['mill_limits'] is None
    if base['refused']:
        for end in ends:
            out['ends'][end] = {'status': 'NOT_FORMED_LAW_REFUSED',
                                'reason': 'the pass has no roll-gap state at its reference '
                                          'speed', 'words': ''}
        return out
    for end in ends:
        f, why = _law_of(ev, base, end)
        if f is None:
            out['ends'][end] = {'status': 'NOT_FORMED_LAW_REFUSED', 'reason': why,
                                'words': f'At {SPEED_END_WORDS[end]}: no window, the friction '
                                         f'law is not formed ({_short(why, 160)}).'}
            continue

        def row_at(u, f=f):
            mu, w = f(u)
            if mu is None:
                return None, [('roll_gap', 'the friction law gives no friction the roll gap '
                                           'accepts: ' + _short(w, 160))]
            src = dict(base['src'], exit_speed_m_s=u, friction_coefficient=mu)
            e = ev.evaluate(h0, h1, src=src, moved=base['tension_moved'])
            return e, ev.violations(e, block)
        pts = []
        for u in sorted(set(SPEED_GRID_M_S + (u_ref,))):
            e, v = row_at(u)
            pts.append((u, not v, v))
        inside = [u for u, good, _ in pts if good]
        res = {'speeds_within_m_s': inside}
        if not inside:
            res.update(status='NONE_WITHIN', lowest_m_s=None, highest_m_s=None,
                       below_ends='', above_ends='; '.join(
                           dict.fromkeys(w for _, _, v in pts for _, w in v)),
                       words=f'At {SPEED_END_WORDS[end]}: no speed from '
                             f'{_g(SPEED_GRID_M_S[0])} to {_g(top_end)} m/s is within the '
                             'limits that stop a pass.')
            out['ends'][end] = res
            continue
        top = max(inside)
        above = [p for p in pts if p[0] > top]
        if not above:
            ends_w = 'no entered or published limit up to ' + f'{_g(top_end)} m/s, the end of ' \
                                                              'the search range'
            if lim_missing:
                ends_w += ' (the mill limits are not entered: the window needs them)'
            res.update(status='NO_LIMIT_UP_TO_THE_END_OF_THE_RANGE', highest_m_s=top,
                       above_ends=ends_w)
        else:
            lo, hi = top, above[0][0]
            for _ in range(WINDOW_BISECTIONS):
                mid = 0.5 * (lo + hi)
                if row_at(mid)[1]:
                    hi = mid
                else:
                    lo = mid
            res.update(status='FOUND', highest_m_s=lo,
                       above_ends='; '.join(w for _, w in row_at(hi)[1]))
        low = min(inside)
        below = [p for p in pts if p[0] < low]
        res['lowest_m_s'] = low
        res['below_ends'] = ('; '.join(w for _, w in below[-1][2]) if below else
                             f'no entered or published limit down to {_g(SPEED_GRID_M_S[0])} '
                             'm/s, the start of the search range')
        res['friction_at_reference'] = f(u_ref)[0]
        res['words'] = (f'At {SPEED_END_WORDS[end]}: within the limits that stop a pass from '
                        f'{_g(low)} m/s ({res["below_ends"]} below it) up to '
                        f'{_g(res["highest_m_s"])} m/s exit speed ({res["above_ends"]}).')
        if end in ('placeholder_law', 'load_sharing_law'):
            res['words'] += ' This end rests on an unfitted friction law.'
        out['ends'][end] = res
    return out


def _value_binds(by, what, origin, margin=None, unit=None):
    out = {'by': by, 'what': what, 'origin': origin}
    if margin is not None:
        out.update(margin=margin, margin_unit=unit)
    return out


def describe_pass(ev, i, h0, h1, block, split_words, transfers, details=True):
    """One proposed pass (``search.passes[]``)."""
    e = ev.evaluate(h0, h1)
    src = e['src']
    w = e['words']
    marking = tuple(t for t in ev.rules['tiers'] if t not in block)
    tight = {}
    for t in ALL_TIERS:
        m = ev.margin(e, (t,))
        if m is not None:
            tight[t] = _check_ref(m[1])
            tight[t]['rank_fraction'] = m[0]
    marks = [limit_words(c) for c in e['checks'] if c['tier'] in marking and c['evaluated']
             and not c['within']]
    gauge_binds = split_words + (
        f'; the transfer gauge you entered ({sc.q(h1, "m")})' if any(
            abs(h1 - t) <= 1e-9 * t for t in transfers) else '')
    out = {'pass': i, 'entry_thickness_m': h0, 'exit_thickness_m': h1,
           'reduction': e['reduction'],
           'gauges_binds': _value_binds('split', gauge_binds, 'the split rule'),
           'model': e.get('model'), 'model_words': STATE_MODEL_WORDS.get(e.get('model'),
                                                                        'no roll-gap state'),
           'refused': e['refused'],
           'friction': {'value': src['friction_coefficient'],
                        'source': ev.rules['friction']['source'],
                        'binds': _value_binds('rule', (
                            'one friction for every pass: ' if not
                            ev.rules['friction'].get('points') else '')
                                              + ev.rules['friction']['words'],
                                              'the tool\'s rule')},
           'flow_stress': {'value_pa': src['mean_flow_stress_pa'],
                           'source': ev.rules['flow_stress']['rule'],
                           'binds': _value_binds('rule', w['flow_stress'], 'the tool\'s rule'
                                                 if ev.rules['flow_stress']['rule'] != 'entered'
                                                 else 'entered')},
           'force_n': e.get('force_n'), 'force_per_width_n_m': e.get('force_per_width_n_m'),
           'motor_power_w': e.get('motor_power_w'),
           'roll_surface_speed_m_s': e.get('roll_surface_speed_m_s'),
           'strip_exit_temperature_k': e.get('strip_exit_temperature_k'),
           'checks': [_public_check(c) for c in e['checks']],
           'tightest': tight, 'marks_outside': marks}
    for side, key in (('entry', 'entry_tension_pa'), ('exit', 'exit_tension_pa')):
        mv = [m for m in e['tension_moved'] if m['side'] == side]
        h = h0 if side == 'entry' else h1
        force = src[key] * ev.case['pass']['width_m'] * h
        if mv:
            b = _value_binds('reel_end', mv[0]['words'], 'entered', 0.0, 'N')
            b['set_by_rule'] = True
        else:
            b = _value_binds('rule', w['tension'], 'the tool\'s rule'
                             if ev.rules['tension']['rule'] == 'route' else 'entered')
            c = next((c for c in e['checks'] if c['check'].startswith(f'{side}_reel_tension_n')
                      and c['evaluated']), None)
            if c is not None:
                cs = [c for c in e['checks'] if c['check'].startswith(f'{side}_reel_tension_n')
                      and c['evaluated'] and c['margin_fraction'] is not None]
                c = min(cs, key=lambda x: x['margin_fraction'])
                b['nearest_limit'] = limit_words(c)
                b.update(margin=c['margin'], margin_unit='N')
        out[f'{side}_tension'] = {'value_pa': src[key], 'reel_force_n': force,
                                  'share_of_flow_stress': src[key] / src['mean_flow_stress_pa'],
                                  'tension_moved': mv[0] if mv else None, 'binds': b}
    spd = {'value_m_s': src['exit_speed_m_s'], 'source': ev.rules['speed']['rule'],
           'binds': _value_binds('rule', w['speed'], 'the tool\'s rule'
                                 if ev.rules['speed']['rule'] == 'route' else 'entered')}
    if details:
        out['reduction_binds'] = headroom(ev, h0, block)
        spd['window'] = speed_window(ev, h0, h1, block)
    out['exit_speed'] = spd
    out['sentences'] = pass_sentences(out)
    return out


def _public_check(c):
    out = {k: c[k] for k in ('tier', 'check', 'value', 'unit', 'limit', 'limit_kind',
                             'evaluated', 'within', 'status', 'margin', 'margin_fraction',
                             'origin', 'blocks', 'set_by_rule', 'words')}
    for k in ('margin_unit', 'margin_fraction_status', 'limit_key'):
        if k in c:
            out[k] = c[k]
    out['limit_words'] = limit_words(c) if c['evaluated'] else None
    return out


def entered_route(ev, checked, block):
    """The entered route through the same evaluation (``search.entered_route``): each checked
    route pass with its own values (gauges, flow stress, friction, tensions, speed)."""
    out = []
    for p in checked:
        s = p['src']
        src = {k: s[k] for k in ('entry_thickness_m', 'exit_thickness_m', 'mean_flow_stress_pa',
                                 'friction_coefficient', 'entry_tension_pa', 'exit_tension_pa',
                                 'exit_speed_m_s')}
        e = ev.evaluate(src['entry_thickness_m'], src['exit_thickness_m'], src=src, moved=[])
        outside = {t: [limit_words(c) for c in e['checks'] if c['tier'] == t and c['evaluated']
                       and not c['within']] for t in ALL_TIERS}
        name = sc.route_pass_name(p)
        within_blocking = not ev.violations(e, block)
        row = {'label': p['label'], 'pass_name': name, 'reduction': e['reduction'],
               'model': e.get('model'), 'refused': e['refused'], 'force_n': e.get('force_n'),
               'motor_power_w': e.get('motor_power_w'),
               'strip_exit_temperature_k': e.get('strip_exit_temperature_k'),
               'within_blocking_tiers': within_blocking,
               'outside': {t: v for t, v in outside.items() if v},
               'checks': [_public_check(c) for c in e['checks']]}
        if e['refused']:
            row['sentence'] = (f'{name}: the roll gap gives no state at the values entered '
                               f'({_short(e["refused"], 160)}).')
        else:
            out_w = [w for t in ALL_TIERS for w in outside[t]]
            row['sentence'] = (f'{name}: {sc.q(e["reduction"], "fraction")} reduction, roll '
                               f'force {sc.q(e["force_n"], "N")}'
                               + ('' if e.get('strip_exit_temperature_k') is None else
                                  f', strip exit {sc.q(e["strip_exit_temperature_k"], "K")}')
                               + ('; within every tier the search knows of.' if not out_w else
                                  '; outside ' + '; '.join(out_w) + '.')
                               + ' At the search\'s level only.')
        out.append(row)
    return out


# ============================================================================== sentences
def _count(n, one, many):
    return f'{n} {one if n == 1 else many}'


def pass_sentences(p):
    s = []
    head = (f'Pass {p["pass"]}: {sc.q(p["entry_thickness_m"], "m")} to '
            f'{sc.q(p["exit_thickness_m"], "m")}, {sc.q(p["reduction"], "fraction")} reduction')
    if p['refused']:
        s.append(head + f'; the roll gap gives no state ({_short(p["refused"], 160)}).')
        return s
    temp = p['strip_exit_temperature_k']
    s.append(head + f', {p["model_words"]}: roll force {sc.q(p["force_n"], "N")} '
             f'({sc.q(p["force_per_width_n_m"], "N/m")}), main-drive power '
             f'{sc.q(p["motor_power_w"], "W")}'
             + ('' if temp is None else f', strip exit {sc.q(temp, "K")}')
             + f' at {sc.q(p["exit_speed"]["value_m_s"], "m/s")} exit speed.')
    for side in ('entry', 'exit'):
        t = p[f'{side}_tension']
        if t['tension_moved']:
            s.append(f'The {side} tension, {sc.q(t["value_pa"], "Pa")} '
                     f'({sc.q(t["reel_force_n"], "N")}), was '
                     f'{t["tension_moved"]["words"]}; the rule gave '
                     f'{sc.q(t["tension_moved"]["rule_pa"], "Pa")}.')
    rb = p.get('reduction_binds')
    if rb:
        s.append(rb['words'])
    if p['marks_outside']:
        s.append('Outside a limit that only marks (it does not stop a pass): '
                 + '; '.join(p['marks_outside']) + '.')
    return s


def exit_temperature_sentence(rules):
    """The exit temperature limits the search used, where each comes from, and that the coil is
    taken to cool between passes (once per result)."""
    early, last = rules['exit_limits'][etl.EARLIER], rules['exit_limits'][etl.LAST]
    doubled = rules['last_exit_gauge_m'] is None

    def one(x):
        t = sc.q(x['limit_c'] + 273.15, 'K')
        return f'{t} (entered by you)' if x['origin'] == etl.ENTERED else f'{t} (published)'
    if early is None and (last is None or doubled):
        return 'No exit temperature limit stops a pass: none is entered and none is published ' \
               'for this product and gauge.'
    if doubled:
        s = f'Exit temperature limit: {one(early)} on every proposed pass; the doubled last pass ' \
            'is not compared.'
    elif early is None:
        s = f'Exit temperature limit: {one(last)} on the last pass, none on the others.'
    elif last['limit_c'] == early['limit_c'] and last['origin'] == early['origin']:
        s = f'Exit temperature limit: {one(early)} on every pass.'
    else:
        s = f'Exit temperature limits: {one(early)} on every pass before the last, {one(last)} ' \
            'on the last.'
    if early is not None and early['origin'] == etl.PUBLISHED:
        s += (' The value for the passes before the last is from one patent on Al-Fe foil; for '
              'other foil alloys using it is the tool\'s own step.' if not doubled and
              last is not early else ' The value is from one patent on Al-Fe foil; for other '
              'foil alloys using it is the tool\'s own step.')
    return f'{s} {etl.COOLED_BETWEEN} {etl.NOT_FIRE}'


def herringbone_sentence(h):
    """What the search did with the herringbone band, once per result: its basis where the tool
    applies it to the alloy; else that nothing is compared, what a patent says of such alloys, and,
    for a product of foil gauge, what is published on foil."""
    if h['applies'] == 'yes':
        return HERRINGBONE_BASIS
    s = ('The reduction is shown beside the herringbone band of 40 % and is not compared: the tool '
         'applies the band only to Al-Mg alloys with 2 % Mg or more (its own reading), and '
         f'{h["why"]}.')
    if h['asked']:
        s += ' So it does not stop a pass here, though you asked for it.'
    return f'{s} {HERRINGBONE_NOT_APPLIED}' + (f' {HERRINGBONE_ON_FOIL}' if h['foil'] else '')


def search_sentences(search, rules):
    s = []
    st = search['status']
    a, b = rules['stock'][0], rules['final'][0]
    by = {tuple(c['blocking']): c for c in search['counts_by_tiers']}
    chosen = by[tuple(search['blocking'])]
    if st == 'PROPOSED':
        g = search['gauges_m']
        split = ('equal reductions' if chosen['split_used'] == 'equal_reductions'
                 else 'the grid route with the largest smallest margin')
        s.append(f'The tool proposes {_count(len(g) - 1, "pass", "passes")} from '
                 f'{sc.q(a, "m")} to {sc.q(b, "m")}: '
                 + ' → '.join(sc.q(x, 'm') for x in g) + f' ({split}), within '
                 f'{_tier_set_words(search["blocking"])} it knows of. A screening proposal '
                 'from a model on the rules stated, not a set-up for a mill.')
        sm = chosen['smallest_margin_check']
        if sm is not None:
            mu = sm['margin_unit']
            room = (sc.q(sm['margin'], 'K difference') if mu == 'K' else
                    sc.q(sm['margin'], mu) if sm['margin'] is not None else '')
            s.append('Closest to a limit that stops a pass: '
                     f'pass {chosen["smallest_margin_pass"]}, '
                     f'{sm["limit_words"]}, with {room} of room.')
        if chosen['marks_outside']:
            n = chosen['marks_outside']
            s.append(f'On the proposed passes, {_count(n, "value lies", "values lie")} outside a '
                     'limit that only marks and does not stop a pass (each pass says which).')
    elif st == 'NOT_FOUND_ON_THE_GRID':
        s.append(f'No route of at most {_count(rules["max_passes"], "pass", "passes")} was '
                 f'found on a grid of '
                 f'{chosen["grid_steps"]} steps from {sc.q(a, "m")} to {sc.q(b, "m")} within '
                 f'{_tier_set_words(search["blocking"])}; a route between grid gauges is not '
                 'seen.')
    elif st == 'NO_PASS_FROM_THE_STOCK':
        ends = chosen.get('first_pass_ends') or []
        w = '; '.join(dict.fromkeys(x['ended_by'] for x in ends)) or 'no candidate'
        s.append(f'No first pass from the stock gauge {sc.q(a, "m")} is within '
                 f'{_tier_set_words(search["blocking"])} on the grid: {w}.')
    s.append(exit_temperature_sentence(rules))
    s.append(herringbone_sentence(rules['herringbone']))
    parts = []
    for c in search['counts_by_tiers']:
        n = (f'{c["passes"]}' if c['passes'] is not None else
             f'none found on a grid of {c["grid_steps"]} steps')
        parts.append(f'{_tier_set_words(c["blocking"])} stopping a pass: {n}')
    s.append('Fewest passes, ' + '; '.join(parts) + '.')
    fl = search.get('friction_levels')
    if isinstance(fl, dict) and fl.get('levels'):
        s.append(fl['sentence'])
    if rules.get('doubled') is not None:
        s.insert(1, rules['doubled']['sentence'])
    return s


NOT_CHECKED_HERE = ('The search alone: the proposed passes are not run through the set-up check '
                    'here (a run of the tool checks them).')


# ============================================================================== the block
def section(case, result, passes, checked, out_passes=None):
    """The ``setup_check.recipe`` block (``case``: the effective case of ``diagnose``;
    ``passes``, ``checked``: the set-up check's route and checked passes; ``out_passes``: the
    set-up check's ``passes`` with their rows, None where the table did not finish). In a
    ``propose`` run of ``diagnose`` the search has already run (``prepare``) and is stored in
    the effective case: the block is finished from it with the check of the proposal
    (``finish``). Called without that (the search alone), the search runs here and says that
    its passes are not checked here."""
    rc = (case.get('setup_check') or {}).get('recipe')
    if rc is None:
        return bproc.not_supplied('setup_check.recipe is null or absent')
    pre = rc.get(PRE_KEY)
    if pre is not None:
        return finish(result, out_passes, pre)
    out = _block(case, result, rc, checked)
    s = out.get('search') or {}
    if s.get('status') == 'PROPOSED':
        s['sentences'].append(NOT_CHECKED_HERE)
    json.dumps(out, allow_nan=False)
    return out


def _block(case, result, rc, checked):
    """The block of package 2 (the search on ``case``), without the words on which route the
    set-up check's tables are for."""
    out = {'status': STATUS, 'not_supplied': False, 'mode': rc['mode'], 'sub_status': None,
           'search': None, 'inputs_used': None, 'missing': [], 'flags': [],
           'limitations': list(LIMITATIONS), 'provenance': rc['provenance']}
    if rc['mode'] != 'propose':
        out['search'] = bproc.not_supplied('the pass search runs with setup_check.recipe.mode '
                                           '"propose"')
        json.dumps(out, allow_nan=False)
        return out
    rules = resolve(case, rc, checked, result)
    out['inputs_used'] = inputs_used(rules, rc)
    if rules.get('doubled') is not None:
        out['doubled_pass'] = doubled_block(rules, case)
    if rules['missing']:
        out.update(sub_status='NOT_PROPOSED_NEEDS_INPUT',
                   missing=[{'what': w, 'key': k} for w, k in rules['missing']],
                   flags=[NEEDS_INPUT_FLAG])
        names = '; '.join(f'{w} ({k})' for w, k in rules['missing'])
        out['search'] = {'status': 'NOT_PROPOSED_NEEDS_INPUT', 'missing': out['missing'],
                         'sentences': [f'The tool did not propose passes: it needs {names}. '
                                       'The set-up check runs on the route you entered.']}
        if rules.get('doubled') is not None:
            out['search']['sentences'].append(rules['doubled']['sentence'])
        json.dumps(out, allow_nan=False)
        return out
    out['search'] = search(case, rules, checked)
    out['flags'] = [PROPOSED_FLAG] if out['search']['status'] == 'PROPOSED' else []
    json.dumps(out, allow_nan=False)
    return out


def search(case, rules, checked, nominal=None):
    """The search block (``setup_check.recipe.search``) from resolved ``rules``."""
    nom = nominal if nominal is not None else bd.NominalPassStates(case)
    ev = PassEvaluator(case, rules, nom)
    gs = GridSearch(ev, rules)
    block = tuple(rules['blocking'])
    sets = []
    grid_of_chosen = None
    for tiers in tier_sets(block, rules['tiers']):
        r = run_set(gs, rules, tiers)
        if set(tiers) == set(block):
            grid_of_chosen = r['_grid']
        r.pop('_grid')
        sets.append(r)
    chosen = sets[0]
    out = {'status': chosen['status'], 'rules': rules_block(rules), 'tiers': tiers_block(block),
           'blocking': list(block), 'marking': [t for t in rules['tiers'] if t not in block],
           'counts_by_tiers': sets, 'gauges_m': list(chosen['proposal_gauges_m']),
           'passes': [], 'not_a_tier': NOT_A_TIER}
    if chosen['status'] == 'PROPOSED':
        g = chosen['proposal_gauges_m']
        split_words = ('equal reductions per segment between transfer gauges, within the '
                       'limits that stop a pass (the split rule)'
                       if chosen['split_used'] == 'equal_reductions' else
                       'the grid route with the largest smallest margin of the limits that stop a '
                       'pass' + (' (equal reductions are outside one of them)'
                          if rules['split'] == 'equal_reductions_else_margin' else ''))
        out['passes'] = [describe_pass(ev, i, a, b, block, split_words, rules['transfers'])
                         for i, (a, b) in enumerate(zip(g, g[1:]), 1)]
    out['entered_route'] = entered_route(ev, checked, block)
    out['friction_levels'] = friction_levels(case, rules, nom, block)
    out['grid'] = {'steps': chosen['grid_steps'], 'gauges': grid_of_chosen,
                   'candidates_tried': ev.tried, 'solves': nom.solves}
    out['basis'] = list(BASIS)
    if rules.get('doubled') is not None:
        out['doubled_pass'] = doubled_block(rules, case)
    out['sentences'] = search_sentences(out, rules)
    return out


def friction_levels(case, rules, nom, block):
    """The pass count at the case friction times each factor (P4R 4.4), blocking set as
    chosen; each level a search of its own (``rules['friction_levels']``)."""
    factors = rules.get('friction_levels_factors')
    if not factors:
        return bproc.not_supplied('setup_check.recipe.friction_levels is null or absent (each '
                                  'level is one more search)')
    levels = []
    for f in factors:
        ev = PassEvaluator(case, rules, nom, friction_factor=f)
        gs = GridSearch(ev, rules)
        marking = tuple(t for t in rules['tiers'] if t not in block)
        r = gs.route(rules['grid_steps'], block, marking)
        levels.append({'factor': f, 'friction': ev.mu, 'status': r['status'],
                       'passes': r['passes'], 'grid_route_gauges_m': r['gauges_m'],
                       'grid_steps': r['grid_steps'],
                       'retried_from_steps': r.get('retried_from_steps'),
                       'smallest_margin': r.get('smallest_margin')})
    mu = rules['friction']['value']
    parts = [f'at {_g(x["friction"])} it is ' + (str(x['passes']) if x['passes'] is not None
                                                  else f'not found on a grid of '
                                                       f'{x["grid_steps"]} steps')
             for x in levels]
    by = ('; every friction of the route is moved by the same factor'
          if rules['friction'].get('points') else '')
    sentence = (f'The pass count rests on the friction of the pass under study, {_g(mu)} '
                f'({rules["friction"]["words"]}{by}); ' + ', '.join(parts) + '.')
    return {'status': 'COMPUTED', 'not_supplied': False, 'levels': levels,
            'sentence': sentence}


def rules_block(rules):
    f = rules['flow_stress']
    out = [
        {'id': 'flow_stress', 'rule': f['rule'], 'words': f['words']},
        {'id': 'friction', 'rule': rules['friction']['rule'], 'value': rules['friction']['value'],
         'source': rules['friction']['source'], 'words': rules['friction']['words']},
        {'id': 'speed', 'rule': rules['speed']['rule'], 'words': rules['speed']['words']},
        {'id': 'tension', 'rule': rules['tension']['rule'], 'words': rules['tension']['words'],
         'reel_range': rules['reel_range']},
        {'id': 'reduction', 'max_reduction': rules['max_reduction'],
         'max_reduction_source': rules['max_reduction_source'],
         'min_reduction': rules['min_reduction'],
         'min_reduction_source': rules['min_reduction_source'],
         'tag': '[D, SPEC27: analyst choice]' if rules['max_reduction_source'] != 'entered'
         else 'entered'},
        {'id': 'split', 'rule': rules['split']},
        # SPEC29 A14: °C and origin of each limit, None where there is none
        {'id': 'exit_temperature', 'coil_cools_between_passes': True,
         **{w: None if x is None else {'limit_c': x['limit_c'], 'origin': x['origin'],
                                       'sources': x['sources']}
            for w, x in rules['exit_limits'].items()},
         'last_pass_compared': rules['last_exit_gauge_m'] is not None,
         'words': exit_temperature_sentence(rules)},
    ]
    if f['rule'] in ('route', 'entered'):
        out[0]['points'] = [{'exit_thickness_m': h, 'mean_flow_stress_pa': y}
                            for h, y in f['points']]
    return out


def tiers_block(block):
    return [dict({k: v for k, v in t.items() if k != 'letter'}, blocks=(t['id'] == 'roll_gap'
                                                                       or t['id'] in block))
            for t in TIERS]


def inputs_used(rules, rc):
    def v(x):
        return None if x is None else x
    out = {'mode': rc['mode']}
    if 'stock' in rules:
        out['stock_thickness_m'] = {'value': rules['stock'][0], 'source': rules['stock'][1]}
    if 'final' in rules:
        out['final_thickness_m'] = {'value': rules['final'][0], 'source': rules['final'][1]}
    out['transfer_thickness_m'] = list(rules['transfers'])
    out['max_reduction'] = {'value': rules['max_reduction'],
                            'source': rules['max_reduction_source']}
    out['min_reduction'] = {'value': rules['min_reduction'],
                            'source': rules['min_reduction_source']}
    out['max_passes'] = {'value': rules['max_passes'],
                         'source': 'entered' if rc['max_passes'] else 'default'}
    out['grid_steps'] = {'value': rules['grid_steps'],
                         'source': 'entered' if rc['grid_steps'] else
                         'default [D, SPEC27: analyst choice]'}
    out['flow_stress'] = v((rules.get('flow_stress') or {}).get('rule'))
    out['speed_by_gauge'] = v((rules.get('speed') or {}).get('rule'))
    out['tension_share'] = v((rules.get('tension') or {}).get('rule'))
    out['reel_range'] = rules['reel_range']
    out['blocking'] = list(rules['blocking'])
    out['split'] = rules['split']
    out['friction_levels'] = rc['friction_levels']
    out['friction'] = dict(rules['friction'])
    out['product'] = rules['product']
    return out


def search_case(case, checked, **recipe):
    """The search block for a validated case and its checked route with the recipe keys given
    (the tests' and the prototypes' entry point; ``diagnose`` calls ``section``)."""
    rc = validate(dict({'mode': 'propose', 'provenance': 'search_case'}, **recipe))
    eff = copy.copy(case)
    eff['setup_check'] = dict(case.get('setup_check') or {'product': None}, recipe=rc)
    rules = resolve(eff, rc, checked)
    inputs_used(rules, rc)
    if rules['missing']:
        out = {'status': 'NOT_PROPOSED_NEEDS_INPUT', 'missing': rules['missing']}
        if rules.get('doubled') is not None:
            out['doubled_pass'] = doubled_block(rules, eff)
        return out
    return search(eff, rules, checked)


# ============================================================================== propose, then check
def needs_processing(case):
    """True when the process models change the flow stress or the friction the engine uses
    (``hardening.use_computed_flow_stress``, ``tribology.use_computed_friction``, a logged roll
    force on the pass under study or a schedule row): the search then runs on the case as the
    engine would use it (``band_diagnosis`` processes a copy before ``prepare``)."""
    h, t = case.get('hardening'), case.get('tribology')
    rows = [case['pass']] + list(case.get('schedule') or [])
    return bool((h is not None and h.get('use_computed_flow_stress'))
                or (t is not None and t.get('use_computed_friction'))
                or any(r.get('measured_roll_force_n') is not None for r in rows))


def proposed_doubled_label(h0, h1):
    """'D1 2 × 11→2 × 5.5 µm (double pass, proposed)': the doubled pass after a proposal whose
    route has none (gauges per sheet)."""
    return f'D1 2 × {h0 * 1e6:.3g}→2 × {h1 * 1e6:.3g} µm (double pass, proposed)'


def proposed_label(i, src):
    """'P1 260→133 µm (proposed)': the pass number and the gauges in the words of
    ``setup_check.pass_name``."""
    return f'P{i} {sc.pass_name(None, src).replace(" → ", "→")} (proposed)'


def _route_of(case):
    """(route passes, checked passes) of a validated case: ``setup_check.route`` and the
    doubled-pass rule of the set-up check (SPEC24 R.5)."""
    s = case['setup_check']
    passes, _, _ = sc.route(case, s)
    return passes, sc.checked_passes(case, s, passes)[0]


def proposed_case(case, search, doubled_row=None, friction=None):
    """The effective case of a ``propose`` run: ``case`` (validated, as entered; not changed)
    with the proposed passes as its route. ``schedule`` is the proposed passes (labels by
    ``proposed_label``), each row with the search's gauges, flow stress, friction, tensions and
    reference speed, exactly the values the search solved; ``pass`` is the last proposed pass
    (the pass under study; the inputs entered for the pass under study stay with it, SPEC24 A7);
    ``setup_check.route_labels`` the proposed labels; every pass its own sub-state
    (``per_pass`` 'all'); ``along_coil.passes`` per ``states_for``. A logged roll force
    described the entered pass under study and is left out; a computed flow stress or friction
    is not applied again (the proposed rows carry the values the search used, which came from
    those models). Returns (case, changes): ``changes`` the plain words of each change beyond
    the route."""
    if (case.get('model_options') or {}).get('bite_response_override') is not None:
        raise ValueError('the roll-gap values supplied from outside (model_options.'
                         'bite_response_override) describe the pass under study you entered, '
                         'not a proposed pass')
    eff = copy.deepcopy(case)
    rc = eff['setup_check']['recipe']
    rows = []
    for p in search['passes']:
        src = {'entry_thickness_m': p['entry_thickness_m'],
               'exit_thickness_m': p['exit_thickness_m'],
               'mean_flow_stress_pa': p['flow_stress']['value_pa'],
               'friction_coefficient': p['friction']['value'],
               'entry_tension_pa': p['entry_tension']['value_pa'],
               'exit_tension_pa': p['exit_tension']['value_pa'],
               'exit_speed_m_s': p['exit_speed']['value_m_s']}
        rows.append(dict({'label': proposed_label(p['pass'], src)}, **src))
    changes = []
    eff['schedule'] = rows + ([doubled_row] if doubled_row is not None else [])
    if doubled_row is not None and doubled_row['label'] in {r['label'] for r in rows}:
        raise ValueError(f'the doubled last pass {doubled_row["label"]} has the label of a '
                         'proposed pass')
    eff['pass'] = dict(eff['pass'], **{k: rows[-1][k] for k in sc.SUB_PASS_KEYS})
    if any(eff['pass'].pop(k, None) is not None for k in bproc.LOGGED_FORCE_KEYS):
        changes.append('The roll force logged for the pass under study describes the pass you '
                       'entered, not the last proposed pass: it is not used in the check of '
                       'the proposal.')
    s = eff['setup_check']
    s['route_labels'] = [r['label'] for r in eff['schedule']]
    if doubled_row is not None and doubled_row['label'] == proposed_doubled_label(
            doubled_row['entry_thickness_m'], doubled_row['exit_thickness_m']):
        changes.append(f'The double pass, {doubled_row["label"]}, is the last pass of the route '
                       'after the proposed passes, with the flow stress, friction, tensions and '
                       'speed of the pass under study'
                       + (', and the friction of published double passes'
                          if (friction or {}).get('source') == 'published_double_passes' else '')
                       + ': the set-up check shows it apart, as an estimate.')
    elif doubled_row is not None:
        changes.append(f'The doubled last pass of your route, {doubled_row["label"]}, stays the '
                       'last pass of the route after the proposed passes: the set-up check '
                       'shows it apart, as an estimate.')
    if s['per_pass'] != 'all':
        changes.append('Every proposed pass is computed on its own (per_pass is "all" for the '
                       'check of the proposal).')
        s['per_pass'] = 'all'
    want = 'last_checked' if rc['states_for'] == 'last' else 'all'
    if s.get('along_coil') is not None and s['along_coil']['passes'] != want:
        changes.append('Along the coil: ' + ('the last proposed pass' if want == 'last_checked'
                                             else 'every proposed pass')
                       + ' (setup_check.recipe.states_for).')
        s['along_coil']['passes'] = want
    if s.get('sensitivity') is not None and isinstance(s['sensitivity']['passes'], list):
        changes.append('The sensitivity run names passes of the route you entered: it runs on '
                       'the last proposed pass.')
        s['sensitivity']['passes'] = 'last_checked'
    h = eff.get('hardening')
    if h is not None and h.get('use_computed_flow_stress'):
        h['use_computed_flow_stress'] = False
        changes.append('The work-hardening law is not applied again to the proposed passes: '
                       'each carries the flow stress the search used.')
    t = eff.get('tribology')
    if t is not None and t.get('use_computed_friction'):
        t['use_computed_friction'] = False
        changes.append('The friction law is not applied again to the proposed passes: each '
                       'carries the one friction the search used (the pass under study\'s, from '
                       'the law).')
    return eff, changes


def entered_route_record(checked):
    """``recipe.entered_route``: the labels and values of the route you entered."""
    return {'labels': [p['label'] for p in checked],
            'rows': [dict({'label': p['label']}, **{k: p['src'].get(k) for k in sc.SUB_PASS_KEYS})
                     for p in checked]}


def prepare(case, processed=None, route_friction=None):
    """A ``propose`` run before the check (``band_diagnosis.diagnose``, after ``validate_case``
    and before the process inputs): the search on ``processed`` (the case with the process
    models applied, ``needs_processing``; else ``case``) and, when it proposes, the effective
    case of ``proposed_case``. ``route_friction``: the processed case's backed-out frictions
    (``process.route_friction``), for the friction's source. Returns (effective case, block);
    the block is stored in the effective case (``PRE_KEY``) for ``section``. Nothing of
    ``case`` is changed (R6)."""
    work = processed if processed is not None else copy.deepcopy(case)
    passes, checked = _route_of(work)
    res = None if route_friction is None else {'process': {'route_friction': route_friction}}
    block = _block(work, res, work['setup_check']['recipe'], checked)
    block['entered_route'] = entered_route_record(checked)
    eff, checked_ok, changes, reason = copy.deepcopy(case), False, [], None
    if (block.get('search') or {}).get('status') == 'PROPOSED':
        try:
            eff, changes = proposed_case(case, block['search'],
                                         _doubled_row(case, block, passes),
                                         (block.get('doubled_pass') or {}).get('friction'))
            checked_ok = True
        except bproc.SECTION_ERRORS as exc:
            reason = bproc.failed('the check of the proposal', exc)['error']
    pre = {'block': block, 'checked': checked_ok, 'changes': changes, 'reason': reason}
    eff['setup_check']['recipe'] = dict(eff['setup_check']['recipe'], **{PRE_KEY: pre})
    return eff, block


def _doubled_row(case, block, passes):
    """The doubled last pass as the last schedule row of the proposal's route: the row of the
    route you entered that is the doubled pass (the keys you entered, the values as the engine
    uses them in ``passes``), else the pass from the gauge before doubling to the product gauge
    with the values of the pass under study and the friction of ``pack_friction``; None where the last pass
    is not doubled. Without this row the set-up check would take the last proposed pass for the
    doubled one."""
    d = block.get('doubled_pass')
    if d is None or d.get('entry_thickness_m') is None:
        return None
    if d.get('doubled_label') is None:
        h0, h1 = d['entry_thickness_m'], d['exit_thickness_m']
        src = dict({k: case['pass'][k] for k in sc.SUB_PASS_KEYS}, entry_thickness_m=h0,
                   exit_thickness_m=h1)
        if d.get('friction') is not None:         # by the gauge of the pack, not of the sheet
            src['friction_coefficient'] = d['friction']['value']
        return dict({'label': proposed_doubled_label(h0, h1)}, **src)
    orig = next(r for r in case['schedule'] if r['label'] == d['doubled_label'])
    src = next(p['src'] for p in passes if p['label'] == d['doubled_label'])
    return {k: src.get(k, v) for k, v in orig.items()}


def failed_pre(case, exc):
    """The effective case of a ``propose`` run whose search failed: the route you entered, and
    the block FAILED (L6)."""
    eff = copy.deepcopy(case)
    pre = {'block': bproc.failed('setup_check.recipe', exc), 'checked': False, 'changes': [],
           'reason': None}
    eff['setup_check']['recipe'] = dict(eff['setup_check']['recipe'], **{PRE_KEY: pre})
    return eff


def _row_check(row, quantity):
    for c in (row or {}).get('checks') or []:
        if c.get('quantity') == quantity and c.get('value') is not None:
            return c['value']
    return None


def _by(items, label):
    return next((x for x in items or [] if isinstance(x, dict) and x.get('label') == label), None)


def _compare(quantity, words, unit, a, b, tol, path, missing_words):
    out = {'quantity': quantity, 'words': words, 'unit': unit, 'search': a, 'check': b,
           'check_from': path, 'tolerance': tol}
    if a is None or b is None:
        out.update(status='NOT_COMPARED', difference=None,
                   reason=missing_words if b is None else 'the search has no value for this '
                                                          'pass')
        return out
    d = a - b
    out.update(difference=d, status='AGREES' if (d == 0 if tol == 0 else abs(d) <= tol)
               else 'DIFFERS', reason='')
    return out


def check_identity(search, result, out_passes):
    """``recipe.check_identity`` (L9, L26): per proposed pass the search's roll force,
    main-drive power and reel forces against the check's ``mill_force``, ``mill_power`` and
    ``reel_tension_*`` rows (equal: the same nominal state and the same ``pass_quantities``
    arithmetic), the strip exit temperature against ``thermal_check.strip_exit_temperatures``
    (within ``TEMPERATURE_TOLERANCE_K``: the power balance against the engine's pass heating)
    and the roll-gap model against the per-pass scan's (``schedule_sweep``)."""
    sp = {p['label']: p for p in out_passes or []}
    temps = (result.get('thermal_check') or {}).get('strip_exit_temperatures') or []
    sweep = (result.get('schedule_sweep') or {}).get('rows') or []
    passes = []
    for p in search['passes']:
        src = {'entry_thickness_m': p['entry_thickness_m'],
               'exit_thickness_m': p['exit_thickness_m']}
        label = proposed_label(p['pass'], src)
        entry = sp.get(label)
        rows = {r['class_id']: r for r in (entry or {}).get('rows') or []}
        if entry is None:
            why = ('the set-up check did not finish' if out_passes is None else
                   'the set-up check has no rows for this pass')
        else:
            why = 'the set-up check has no value for it (no mill data sheet entered)'
        q = [_compare('roll_force', 'roll force', 'N', p.get('force_n'),
                      _row_check(rows.get('mill_force'), 'separating_force_n'), 0,
                      'setup_check.passes[].rows mill_force', why),
             _compare('main_drive_power', 'main-drive power', 'W', p.get('motor_power_w'),
                      _row_check(rows.get('mill_power'), 'motor_power_w'), 0,
                      'setup_check.passes[].rows mill_power', why),
             _compare('entry_reel_force', 'unwind (entry reel) force', 'N',
                      p['entry_tension']['reel_force_n'],
                      _row_check(rows.get('reel_tension_entry'), 'entry_reel_tension_n'), 0,
                      'setup_check.passes[].rows reel_tension_entry', why),
             _compare('exit_reel_force', 'rewind (exit reel) force', 'N',
                      p['exit_tension']['reel_force_n'],
                      _row_check(rows.get('reel_tension_exit'), 'exit_reel_tension_n'), 0,
                      'setup_check.passes[].rows reel_tension_exit', why)]
        t = _by(temps, label)
        tk = p.get('strip_exit_temperature_k')
        tc = None if t is None or t.get('value') is None else t['value'] + 273.15
        q.append(_compare('strip_exit_temperature', 'strip exit temperature', 'K', tk, tc,
                          TEMPERATURE_TOLERANCE_K,
                          'thermal_check.strip_exit_temperatures',
                          'the engine has no strip exit temperature for this pass'))
        sw = _by(sweep, label)
        m_chk = None if sw is None or 'rejected' in sw else sw.get('bite_model')
        m = {'quantity': 'roll_gap_model', 'words': 'roll-gap model', 'search': p.get('model'),
             'check': m_chk, 'check_from': 'schedule_sweep.rows[].bite_model'}
        if p.get('model') is None or m_chk is None:
            m.update(status='NOT_COMPARED', reason='the per-pass scan has no roll-gap model '
                                                   'for this pass')
        else:
            m.update(status='AGREES' if m_chk == p['model'] else 'DIFFERS', reason='')
        q.append(m)
        st = ('DIFFERS' if any(x['status'] == 'DIFFERS' for x in q) else
              'AGREES' if any(x['status'] == 'AGREES' for x in q) else 'NOT_COMPARED')
        passes.append({'pass': p['pass'], 'label': label, 'status': st, 'quantities': q})
    st = ('DIFFERS' if any(x['status'] == 'DIFFERS' for x in passes) else
          'AGREES' if any(x['status'] == 'AGREES' for x in passes) else 'NOT_COMPARED')
    return {'status': st, 'passes': passes,
            'tolerances': {'roll_force': 'equal', 'main_drive_power': 'equal',
                           'entry_reel_force': 'equal', 'exit_reel_force': 'equal',
                           'strip_exit_temperature_k': TEMPERATURE_TOLERANCE_K,
                           'roll_gap_model': 'the same'},
            'basis': ['The search and the check solve the same nominal state of each pass and '
                      'form force, power and reel forces with the same arithmetic '
                      '(mill_limits.pass_quantities): equal (L13).',
                      'The search forms the strip exit temperature from the power balance of the '
                      'nominal state, the engine from the slip dissipation of its pass heating: '
                      'measured 8.4e-5 K at most on the mill-data proposal (SPEC27 section 0 '
                      'item 5); the tolerance is 1e-3 K.'],
            'sentence': identity_sentence(st, passes)}


def identity_sentence(status, passes):
    """One plain sentence per identity status (L2)."""
    if status == 'AGREES':
        return ('On every proposed pass the set-up check computed the roll-gap values the search '
                'did (the same model, roll force, main-drive power and reel forces where the '
                'check has them, the strip exit temperature within 0.001 K): the proposal and '
                'its check describe the same passes.')
    if status == 'DIFFERS':
        bad = [f'pass {p["pass"]}: ' + ', '.join(
            f'{x["words"]} ({_q_id(x["search"], x.get("unit"))} in the search, '
            f'{_q_id(x["check"], x.get("unit"))} in the check)'
            for x in p['quantities'] if x['status'] == 'DIFFERS')
            for p in passes if p['status'] == 'DIFFERS']
        return ('The set-up check computed other values than the search on ' + '; '.join(bad)
                + '. The check\'s values hold for every row of the check; the search\'s are from '
                  'its nominal solve.')
    return ('The search\'s values could not be compared with the check\'s: the set-up check has '
            'no value for them on any proposed pass.')


def _q_id(v, unit):
    if isinstance(v, str):
        return STATE_MODEL_WORDS.get(v, v)
    return sc.q(v, unit)


def disagreements(search, result, out_passes):
    """The rows of the set-up check that find a proposed pass outside a limit the search blocks
    on (the search's blocking tiers; the engine's strip exit temperature against the exit
    temperature limit of the pass): ``CHECK_DISAGREES_WITH_THE_SEARCH``, never hidden."""
    block = set(search['blocking'])
    sp = {p['label']: p for p in out_passes or []}
    temps = (result.get('thermal_check') or {}).get('strip_exit_temperatures') or []
    out = []
    for p in search['passes']:
        src = {'entry_thickness_m': p['entry_thickness_m'],
               'exit_thickness_m': p['exit_thickness_m']}
        label = proposed_label(p['pass'], src)
        entry = sp.get(label) or {}
        for r in entry.get('rows') or []:
            tier = next((t for t, ids in BLOCKING_ROWS.items() if r['class_id'] in ids), None)
            if tier in block and r.get('status') in sc.OUTSIDE_STATUSES:
                out.append({'pass': p['pass'], 'label': label, 'tier': tier,
                            'class_id': r['class_id'], 'plain_name': r.get('plain_name')
                            or r['class_id'].replace('_', ' '), 'status': r['status'],
                            'sentence': r.get('sentence') or ''})
        t = _by(temps, label)
        if 'published_product_limit' in block and t is not None and \
                t.get('value') is not None and etl.row_limit(t)[0] is not None and \
                bpr.exceeds_published_maximum(t['value'], etl.row_limit(t)[0]):
            out.append({'pass': p['pass'], 'label': label, 'tier': 'published_product_limit',
                        'class_id': 'strip_exit_temperature',
                        'plain_name': 'strip exit temperature', 'status': 'OUTSIDE_LIMIT',
                        'sentence': f'The engine\'s strip exit temperature of '
                                    f'{sc.q(t["value"] + 273.15, "K")} is above '
                                    + etl.row_words(t, sc.q(etl.row_limit(t)[0] + 273.15, 'K'))
                                    + '.'})
    return out


def disagree_sentence(rows):
    names = '; '.join(dict.fromkeys(
        f'pass {r["pass"]}, {r["plain_name"]}' for r in rows))
    return (f'The set-up check finds {_count(len(rows), "row", "rows")} of the proposed passes '
            f'outside a limit the search blocks on ({names}): the check\'s rows hold, they are '
            'shown in its table, and the search was not run again.')


def finish(result, out_passes, pre):
    """The block of a ``propose`` run from the stored search (``prepare``) and the check of
    the proposal (``out_passes``: the set-up check's passes; None where the table did not
    finish)."""
    out = copy.deepcopy(pre['block'])
    if out.get('status') == 'FAILED':
        return out
    search_ = out.get('search') or {}
    proposed = search_.get('status') == 'PROPOSED'
    er = out['entered_route']
    er['checked_by_the_set_up_check'] = not pre['checked']
    out['proposal_checked'] = pre['checked']
    out['check_case_changes'] = list(pre['changes'])
    sentences = []
    if pre['checked']:
        result = result or {}
        out['check_identity'] = check_identity(search_, result, out_passes)
        out['disagreements'] = disagreements(search_, result, out_passes)
        if out['disagreements']:
            out['sub_status'] = CHECK_DISAGREES
        out['flags'] = [PROPOSED_FLAG]
        sentences.append('The set-up check in this result checks the proposed passes, exactly '
                         'as it checks a route you enter (every pass its own state); nothing of '
                         'the search replaces a row of it.')
        er['sentence'] = ('The route you entered is evaluated at the search\'s level only (each '
                          'row with the search\'s tiers); to check it with the set-up check, run '
                          'it as your passes.')
        sentences.append(out['check_identity']['sentence'])
        if out['disagreements']:
            sentences.append(disagree_sentence(out['disagreements']))
        sentences.extend(pre['changes'])
    else:
        out['check_identity'] = bproc.not_supplied(
            'the proposed passes are not checked in this result')
        out['disagreements'] = []
        out['flags'] = [f for f in out.get('flags') or [] if f != PROPOSED_FLAG]
        if proposed:
            sentences.append('The proposed passes could not be put through the set-up check ('
                             + _short(pre['reason'] or '', 200) + '); the set-up check in this '
                             'result is of the route you entered.')
        else:
            sentences.append('No passes were proposed, so the set-up check in this result is of '
                             'the route you entered.')
        er['sentence'] = 'The route you entered is the route the set-up check checks here.'
    out['sentences'] = sentences
    json.dumps(out, allow_nan=False)
    return out
