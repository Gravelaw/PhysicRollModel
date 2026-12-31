"""Reject register (SPEC24 package 2): one list of reject classes per catalogue product.

For every class a product can be rejected on: the engine result that gives its value (dotted
paths into a ``diagnose`` result, ``<level>`` for every roll-stack feedback level, ``[]`` for
every list element, ``[key=value]`` for the list elements whose ``key`` equals ``value``), the
scope the engine has today (every pass, the case pass only, the final pass, the route, none),
where the limit comes from, where the reject arises, what the set-up check does with it (the
treatment) and which row statuses it may take. It is the single source for the set-up table,
the report, the app and the register of limitations: nothing here computes a value, a margin
or a status, and nothing says whether a product meets a limit.

Classes (``CLASS_IDS``): the product classes of the catalogue (``band_products.REJECT_CLASS_IDS``,
the ids the acceptance limits of the two product-requirements reports carry), the pass-and-mill
classes of P4R Part 6.3 and the mark classes of P4R Part 6.2 that have an engine result (both on
every product), and three mark classes of Part 6.2 without one that appear only where the
catalogue names them (``named_defects``, mapped by ``DEFECT_CLASS``). A product class that is also
shared (chatter marks of litho sheet) is one row: the product's limits with the shared engine
paths.

Treatment of a product's acceptance-limit record (the planner's rule of ``s40/p4a/
m02_classify.py`` written on the records as package 1 built them): thickness -> ``NEW_GAUGE``;
flatness with a limit in I-units -> ``NEW_FLAT_I``, else ``FLAT_OTHER``; profile ->
``EXIST_CASE``; pinholes -> ``RULE_LIMIT``; chatter marks, herringbone, softening in the coil,
coil build, and strength whose "tool today" cell says "per pass" or "input check" ->
``EXIST_EVERY``; cube texture, sag, torn surface, earing, corrosion rate -> ``ROUTE_WINDOW``; the
doubled pass's bright-spot class, or a record arising in the doubled pass and not in rolling ->
``DOUBLED``; a record whose ``arises_in`` holds no ``rolling`` -> ``OUTSIDE``; else ``NO_MODEL``.
A row with several records takes the first treatment of ``TREATMENTS`` among them (the one the
engine says most about); each record keeps its own.

Statuses (``ROW_STATUSES``, one plain sentence each in ``STATUS_SENTENCES``) are the vocabulary
of the set-up table: "no model" and "set before or after rolling" are statuses, never missing
rows (L2: one null, one meaning; a register row has no null field)."""
from dataclasses import dataclass
import re

from . import band_products as bp

GROUPS = ('product', 'pass_and_mill', 'marks')
SCOPES_TODAY = ('every_pass', 'every_pass_on_its_own', 'case_pass_only', 'final_pass', 'route',
                'none')
# SPEC24 package 5: the classes the engine computes for the pass under study only and the set-up
# check gives every other checked pass by computing that pass on its own (scope
# 'every_pass_on_its_own'); ``setup_check`` reads exactly these from a pass's own state (a test
# keeps the two equal)
OWN_STATE_CLASS_IDS = ('profile', 'bending_range', 'roll_kiss', 'edge_tension',
                       'off_gauge_speed_change', 'heat_stripes', 'troughs_creases',
                       'coil_ridges', 'coil_build', 'coil_locked_gauge_marks',
                       'profile_flatness_mismatch')
TREATMENTS = ('EXIST_EVERY', 'EXIST_CASE', 'NEW_GAUGE', 'NEW_FLAT_I', 'FLAT_OTHER',
              'RULE_LIMIT', 'ROUTE_WINDOW', 'NO_MODEL', 'OUTSIDE', 'DOUBLED')
# where a limit comes from; 'model' (beyond the brief's list): a limit the model computes itself
# (a critical speed, a critical ridge height, an onset height, a critical lateral stress)
LIMIT_FROM = ('catalogue', 'mill_limits', 'entered', 'published_rule', 'model', 'none')
# how a row came into a product's register
ORIGINS = ('catalogue_limit', 'catalogue_named_defect', 'shared')
LAST_PASS_DOUBLED = ('yes', 'no', 'not_known')

ROW_STATUSES = (
    'WITHIN_LIMIT', 'OUTSIDE_LIMIT', 'WITHIN_FOR_EVERY_ESTIMATE', 'OUTSIDE_FOR_EVERY_ESTIMATE',
    'DEPENDS_ON_THE_ESTIMATE', 'NO_PUBLISHED_LIMIT', 'LIMIT_ONLY_NO_MODEL', 'INFORMATION_ONLY',
    'NO_MODEL', 'SET_BEFORE_OR_AFTER_ROLLING', 'ARISES_IN_DOUBLED_PASS_NOT_MODELLED',
    'NOT_KNOWN_WHETHER_LAST_PASS_IS_DOUBLED', 'LIMIT_NOT_ENTERED', 'CASE_PASS_ONLY',
    'NOT_ASSESSABLE', 'LIMIT_IN_ANOTHER_UNIT_NOT_COMPARED', 'NOT_ASSESSED_NEEDS_YOUR_VALUE',
    'DEPENDS_ON_THE_FRICTION_RANGE',
    # owner's decision of 2026-12-22 (issue 88): a row whose limit does not apply is not compared
    'NO_COMPARISON_OTHER_ALLOY', 'NO_COMPARISON_NEEDS_TENSILE_STRENGTH', 'FORWARD_SLIP_NOT_USED')
STATUS_SENTENCES = {
    'DEPENDS_ON_THE_FRICTION_RANGE': 'The friction of this pass was backed out of the roll '
                                     'force you logged, and the work rolls touch outside the '
                                     'strip, so the force allows a range of friction; at one '
                                     'end of that range the value is within the limit and at '
                                     'the other it is not, so the tool cannot say which holds.',
    'WITHIN_LIMIT': 'The computed value is within the limit; the margin is the distance to it.',
    'OUTSIDE_LIMIT': 'The computed value is outside the limit; the margin says by how much.',
    'WITHIN_FOR_EVERY_ESTIMATE': 'The tool has more than one estimate of the value and each is '
                                 'within the limit.',
    'OUTSIDE_FOR_EVERY_ESTIMATE': 'The tool has more than one estimate of the value and each is '
                                  'outside the limit.',
    'DEPENDS_ON_THE_ESTIMATE': 'The tool has more than one estimate of the value and the limit '
                               'lies between them; which one holds has not been measured for '
                               'this case.',
    'NO_PUBLISHED_LIMIT': 'The value is computed, but no published limit was found for this '
                          'product.',
    'LIMIT_ONLY_NO_MODEL': 'A published limit applies at the final gauge, but the tool does not '
                           'predict this quantity.',
    'INFORMATION_ONLY': 'A source reports a window for this quantity of the route; it is shown '
                        'beside the route\'s value and is not an acceptance limit.',
    'NO_MODEL': 'This arises in rolling, but the tool has no model for it.',
    'SET_BEFORE_OR_AFTER_ROLLING': 'This is set before or after rolling (casting, hot rolling, '
                                   'annealing, slitting, coating); the tool cannot say whether '
                                   'the set-up meets it.',
    'ARISES_IN_DOUBLED_PASS_NOT_MODELLED': 'This arises in the doubled last pass, which the tool '
                                           'does not model; the passes before it are checked.',
    'NOT_KNOWN_WHETHER_LAST_PASS_IS_DOUBLED': 'Whether the last pass is doubled is not entered; '
                                              'set it under What are you rolling.',
    'LIMIT_NOT_ENTERED': 'The value is computed, but the mill limit it is compared with was not '
                         'entered, so it is not checked.',
    'CASE_PASS_ONLY': 'The tool computes this for the pass under study only, not for this pass.',
    'NOT_ASSESSABLE': 'The part of the tool that gives this value did not run or did not '
                      'finish for this pass.',
    'LIMIT_IN_ANOTHER_UNIT_NOT_COMPARED': 'The limit is given in another unit (a wave height in '
                                          'millimetres, a sag, an areal weight) or under another '
                                          'condition (after levelling, as a lot average) than '
                                          'the tool computes, and no sourced conversion exists, '
                                          'so the two are not compared.',
    'NOT_ASSESSED_NEEDS_YOUR_VALUE': 'The size of the disturbance behind this value is not '
                                     'published in the tool\'s sources; enter your own to have '
                                     'it assessed.',
    'NO_COMPARISON_OTHER_ALLOY': 'The published limit is for another kind of alloy than the one '
                                 'entered, so the two are shown side by side and not compared.',
    'NO_COMPARISON_NEEDS_TENSILE_STRENGTH': 'The limit is a tensile strength and none was '
                                            'entered; the flow stress of the pass is shown '
                                            'beside it for information and is not compared.',
    'FORWARD_SLIP_NOT_USED': 'The foil roll-gap model gives a larger forward slip than a '
                             'producer plans with at this gauge, so the slip is shown and not used to judge '
                             'skidding.',
}
# the statuses of a class whose limit applies only on its own basis, beside its treatment's
CLASS_STATUSES = {'herringbone': ('NO_COMPARISON_OTHER_ALLOY',),
                  'strength_elongation': ('NO_COMPARISON_NEEDS_TENSILE_STRENGTH',),
                  'skidding': ('FORWARD_SLIP_NOT_USED',)}
TREATMENT_SENTENCES = {
    'EXIST_EVERY': 'The tool computes a value for every pass of the route.',
    'EXIST_CASE': ('The engine computes a value for the pass under study; the set-up check '
                   'gives every other checked pass its own value by computing that pass on its '
                   'own.'),
    'NEW_GAUGE': ('The gauge variation the model expects from the stated disturbances is '
                  'compared with the product\'s tolerance class on the last checked pass.'),
    'NEW_FLAT_I': 'Flatness is compared with a limit in I-units on the last checked pass.',
    'FLAT_OTHER': 'The flatness limit is in another unit (a wave height, a sag) than the tool '
                  'computes.',
    'RULE_LIMIT': 'A published limit at the final gauge is shown; the tool has no model for the '
                  'quantity.',
    'ROUTE_WINDOW': 'A published window of the route (a reduction) is shown beside the route\'s '
                    'value.',
    'NO_MODEL': 'This arises in rolling; the tool has no model for it.',
    'OUTSIDE': 'This is set before or after rolling; the tool cannot say.',
    'DOUBLED': 'This arises in the doubled last pass, which the tool does not model.',
}
SCOPE_SENTENCES = {
    'every_pass': 'computed for every pass of the route',
    'every_pass_on_its_own': ('computed for every checked pass, each pass computed on its own '
                              'with the case\'s mill, rolls and coil sizes'),
    'case_pass_only': 'computed for the pass under study only',
    'final_pass': 'checked at the final pass or final gauge',
    'route': 'read from the route as a whole (its reductions)',
    'none': 'nothing computed',
}

_LEVELS = (('pointwise level', 'pointwise'), ('kernel level', 'kernel'))


@dataclass(frozen=True)
class RegisterClass:
    """One reject class: its engine result, scope and register rows (no limit; limits are the
    catalogue's ``RejectLimit`` records or the mill's entered limits)."""
    id: str
    name: str
    group: str
    engine_paths: tuple = ()     # result paths that give the value
    scope_today: str = 'none'
    scope_after_phase: str = 'none'   # 'every_pass' where a later step of the phase extends it
    limit_from: str = 'none'
    register_rows: tuple = ()    # L-ids of docs/limitations.md
    plain_name: str = ''         # what the app and report print
    treatment: str = 'NO_MODEL'  # of a row without catalogue records (shared or named only)
    estimates: tuple = ()        # ((name, path), ...) where the engine has two or more estimates
    estimates_of: str = ''       # what the estimates are, in plain words
    arises_in: tuple = ('rolling',)

    def validate(self):
        if not re.fullmatch(r'[a-z][a-z0-9_]*', self.id):
            raise ValueError(f'class id {self.id!r} must be lower_snake')
        if self.group not in GROUPS:
            raise ValueError(f'{self.id}: group must be one of {GROUPS}')
        for k in ('scope_today', 'scope_after_phase'):
            if getattr(self, k) not in SCOPES_TODAY:
                raise ValueError(f'{self.id}: {k} must be one of {SCOPES_TODAY}')
        if self.limit_from not in LIMIT_FROM:
            raise ValueError(f'{self.id}: limit_from must be one of {LIMIT_FROM}')
        if self.treatment not in TREATMENTS:
            raise ValueError(f'{self.id}: treatment must be one of {TREATMENTS}')
        if not self.register_rows or not all(re.fullmatch(r'L-[A-Z]+-\d{2}', r)
                                             for r in self.register_rows):
            raise ValueError(f'{self.id}: register_rows must be L-ids, at least one')
        if not self.plain_name or not self.name:
            raise ValueError(f'{self.id}: name and plain_name required')
        if (self.scope_today == 'none') != (not self.engine_paths):
            if not set(self.engine_paths) <= set(PATHS_FROM_LATER_PACKAGES):
                raise ValueError(f'{self.id}: scope "none" exactly when no engine path exists')
        for p in self.engine_paths + tuple(p for _, p in self.estimates):
            _split_path(p)
        if self.estimates and (len(self.estimates) < 2 or not self.estimates_of):
            raise ValueError(f'{self.id}: estimates need two or more and what they are')
        if not set(p for _, p in self.estimates) <= set(expand_levels(self.engine_paths)):
            raise ValueError(f'{self.id}: every estimate path must be an engine path')
        if not set(self.arises_in) <= set(bp.ARISES) or not self.arises_in:
            raise ValueError(f'{self.id}: arises_in must be entries of {bp.ARISES}')
        return self


def _levels(*paths):
    """The estimates of the two tension-feedback levels of the roll stack for each path (a path
    or a (plain name, path) pair; with several paths each estimate names its quantity)."""
    out = []
    for item in paths:
        what, p = item if isinstance(item, tuple) else ('', item)
        out.extend(((f'{name}, {what}' if what else name), p.replace('<level>', lvl))
                   for name, lvl in _LEVELS)
    return tuple(out)


_STACK = 'width.roll_stack.levels.<level>'
_SWEEP = 'schedule_sweep.rows[]'
_PASS_CHECK = 'mill_limits.passes[].checks[quantity={}]'
_TREND = 'width.gauge_trend.rows[]'
_LEVELS_OF = 'the two tension-feedback levels of the roll model (pointwise and kernel)'
_REDUCTIONS = (f'{_SWEEP}.entry_thickness_m', f'{_SWEEP}.exit_thickness_m',
               f'{_SWEEP}.reduction_fraction')

# paths a later step of this phase adds to the result (package number); never in a committed
# result before that step (package 6 added the last two: they are opt-in paths now)
PATHS_FROM_LATER_PACKAGES = {}
# paths of opt-in sections no committed result carries: the case input that switches the
# section on and the module whose result holds the key (a test reads the key there)
OPT_IN_PATHS = {
    'foil_gauge_control.sensitivities': ('foil_gauge_control', 'foil_gauge.py'),
    'foil_gauge_control.speed': ('foil_gauge_control', 'foil_gauge.py'),
    'foil_gauge_control.reels': ('foil_gauge_control', 'foil_gauge.py'),
    'width.coil_temperature.limit_rows': ('width_model.coil_thermal', 'band_width.py'),
    'setup_check.gauge_tolerance': ('setup_check', 'setup_check.py'),
    'setup_check.flatness': ('setup_check', 'setup_check.py'),
}

# paths the set-up path of ``diagnose`` does not compute (``band_diagnosis.SETUP_PATH_SKIPPED``:
# the gauge trend over the schedule); a test keeps this list equal to the skip lists
FULL_PATH_ONLY_PATHS = (
    'width.gauge_trend.rows[].critical_ridge_height_m',
    'width.gauge_trend.rows[].trough_critical_lateral_stress_pa',
)

# classes whose value is a term of the gauge-tolerance budget (SPEC24 package 6): the speed term
# for the speed change you state, against the product's thickness tolerance
GAUGE_BUDGET_IDS = ('off_gauge_speed_change',)
# the two gauge responses of the budget (open point O8), the estimates of its rows
_GAUGE_RESPONSES = (('with the gap open', 'setup_check.gauge_tolerance'),
                    ('with the work rolls touching outside the strip',
                     'setup_check.gauge_tolerance'))
_GAUGE_RESPONSES_OF = 'the gauge response with the gap open and with the work rolls touching'

_C = RegisterClass
_PRODUCT_CLASSES = (
    _C('thickness', 'Thickness', 'product',
       ('foil_gauge_control.sensitivities', 'setup_check.gauge_tolerance'),
       'every_pass', 'every_pass', 'catalogue',
       ('L-DATA-15', 'L-DATA-14', 'L-DYN-09', 'L-SET-06', 'L-SET-08'),
       'Thickness against the tolerance', 'NEW_GAUGE', _GAUGE_RESPONSES, _GAUGE_RESPONSES_OF),
    _C('flatness', 'Flatness', 'product',
       (f'{_STACK}.base.low_order', 'width.shape.steady.levels.with_feedback',
        'setup_check.flatness'),
       'every_pass', 'every_pass', 'catalogue',
       ('L-SHAPE-01', 'L-SHAPE-19', 'L-DATA-14', 'L-SET-07'),
       'Flatness', 'NEW_FLAT_I', _levels(f'{_STACK}.base.low_order'), _LEVELS_OF),
    _C('profile', 'Profile', 'product',
       (f'{_STACK}.base.crown_25_mm_m', f'{_STACK}.base.edge_drop_m'),
       'every_pass_on_its_own', 'every_pass_on_its_own', 'catalogue', ('L-SHAPE-23', 'L-SHAPE-15'),
       'Profile (crown and edge drop)', 'EXIST_CASE',
       _levels(('crown', f'{_STACK}.base.crown_25_mm_m'),
               ('edge drop', f'{_STACK}.base.edge_drop_m')), _LEVELS_OF),
    _C('pinholes', 'Pinholes', 'product', ('recipe_checks.pinholes',), 'final_pass',
       'final_pass', 'catalogue', ('L-DATA-13',), 'Pinholes', 'RULE_LIMIT'),
    _C('roll_holes', 'Roll holes', 'product', (), 'none', 'none', 'catalogue',
       ('L-GRIND-05', 'L-SET-12'), 'Holes from roll damage'),
    _C('strength_elongation', 'Strength and elongation', 'product',
       ('material_selection.comparison.final_pass.mean_flow_stress_pa',
        'material_selection.comparison.final_pass.standard_min_pa'),
       'final_pass', 'final_pass', 'catalogue', ('L-MAT-10', 'L-DATA-14'),
       'Strength and elongation', 'EXIST_EVERY'),
    _C('strength_after_heating', 'Strength after heating', 'product', (), 'none', 'none',
       'catalogue', ('L-MAT-10', 'L-SET-12'), 'Strength after bake or stoving'),
    _C('softening_in_coil', 'Softening in the coil', 'product',
       ('thermal_check.strip_exit_temperatures[].value', 'thermal_check.coil_limits_c',
        'recipe_checks.softening', 'width.coil_temperature.limit_rows'),
       'every_pass', 'every_pass', 'catalogue', ('L-MAT-11', 'L-COIL-07'),
       'Softening in the coil (coil temperature)', 'EXIST_EVERY'),
    _C('surface_oil_wettability', 'Residual oil and wettability', 'product', (), 'none',
       'none', 'catalogue', ('L-FRIC-08', 'L-SET-12'), 'Residual oil and wettability'),
    _C('surface_roughness', 'Surface roughness', 'product', (), 'none', 'none', 'catalogue',
       ('L-FRIC-06', 'L-GRIND-05'), 'Surface roughness'),
    _C('stripes_gloss', 'Stripes and gloss', 'product', (), 'none', 'none', 'catalogue',
       ('L-DATA-14', 'L-SET-12'), 'Stripes, bright lines and gloss difference'),
    _C('bright_spots_doubling', 'Bright spots of the doubled pass', 'product', (), 'none',
       'none', 'catalogue', ('L-BITE-16',),
       'Bright spots and gloss difference from the doubled pass', 'DOUBLED',
       arises_in=('doubled_pass',)),
    _C('surface_marks', 'Surface marks', 'product', (), 'none', 'none', 'catalogue',
       ('L-SET-12', 'L-DATA-14'), 'Splits, slivers, wrinkles and other surface marks'),
    _C('torn_surface', 'Torn surface', 'product', _REDUCTIONS, 'route', 'route', 'catalogue',
       ('L-SET-12', 'L-DATA-14'), 'Torn, streaky surface', 'ROUTE_WINDOW'),
    _C('roll_marks', 'Roll marks', 'product', (), 'none', 'none', 'catalogue',
       ('L-GRIND-01', 'L-GRIND-05'), 'Roll marks and grinding feed marks'),
    _C('pick_up_rolled_in', 'Pick-up and rolled-in particles', 'product', (), 'none', 'none',
       'catalogue', ('L-GRIND-05', 'L-SET-12'), 'Pick-up, black streaks and rolled-in dirt'),
    _C('chatter_marks', 'Chatter marks', 'marks',
       (f'{_SWEEP}.critical_exit_speed_m_s',
        f'{_SWEEP}.critical_exit_speed_without_bite_damping_m_s', f'{_SWEEP}.exit_speed_m_s'),
       'every_pass', 'every_pass', 'model', ('L-DYN-01', 'L-DYN-02', 'L-DYN-06'),
       'Chatter marks (operating speed against the critical speed)', 'EXIST_EVERY',
       (('with the roll-gap damping heuristic', f'{_SWEEP}.critical_exit_speed_m_s'),
        ('without the roll-gap damping heuristic',
         f'{_SWEEP}.critical_exit_speed_without_bite_damping_m_s')),
       'the critical speed with and without the roll-gap damping heuristic'),
    _C('herringbone', 'Herringbone', 'marks',
       ('screens.herringbone.reduction_thresholds', f'{_SWEEP}.reduction_fraction'),
       'every_pass', 'every_pass', 'published_rule', ('L-FRIC-06',),
       "Herringbone (pass reduction against the tool's band)", 'EXIST_EVERY'),
    _C('splices', 'Splices', 'product', (), 'none', 'none', 'catalogue',
       ('L-SET-12', 'L-DATA-14'), 'Splices'),
    _C('slit_edge', 'Slit edge', 'product', (), 'none', 'none', 'catalogue',
       ('L-SET-12', 'L-DATA-14'), 'Slit edge and burr'),
    _C('stickiness', 'Stickiness', 'product', (), 'none', 'none', 'catalogue',
       ('L-SET-12', 'L-DATA-14'), 'Stickiness of the layers'),
    _C('burst', 'Burst strength', 'product', (), 'none', 'none', 'catalogue',
       ('L-SET-12', 'L-DATA-14'), 'Burst strength'),
    _C('dead_fold', 'Dead fold', 'product', (), 'none', 'none', 'catalogue',
       ('L-SET-12', 'L-DATA-14'), 'Dead fold'),
    _C('forming', 'Forming', 'product', (), 'none', 'none', 'catalogue',
       ('L-SET-12', 'L-DATA-14'), 'Formability (cupping, deep drawing, bends)'),
    _C('earing', 'Earing', 'product', _REDUCTIONS, 'route', 'route', 'catalogue',
       ('L-SET-12', 'L-DATA-14'), 'Earing (total cold reduction of the route)',
       'ROUTE_WINDOW'),
    _C('clad_ratio', 'Clad ratio', 'product', (), 'none', 'none', 'catalogue',
       ('L-SET-12', 'L-DATA-14'), 'Clad ratio'),
    _C('sag', 'Sag in brazing', 'product', _REDUCTIONS, 'route', 'route', 'catalogue',
       ('L-SET-12', 'L-DATA-14'), 'Sag in brazing (last-pass reduction)', 'ROUTE_WINDOW'),
    _C('cube_texture', 'Cube texture', 'product', _REDUCTIONS, 'route', 'route', 'catalogue',
       ('L-SET-12', 'L-DATA-14'), 'Cube texture (last-pass reduction)', 'ROUTE_WINDOW'),
    _C('corrosion_rate', 'Corrosion rate', 'product', _REDUCTIONS, 'route', 'route',
       'catalogue', ('L-SET-12', 'L-DATA-14'),
       'Corrosion rate (total cold reduction of the route)', 'ROUTE_WINDOW'),
    _C('conductivity', 'Conductivity', 'product', (), 'none', 'none', 'catalogue',
       ('L-SET-12', 'L-DATA-14'), 'Electrical conductivity'),
    _C('coating_seal', 'Coating and seal', 'product', (), 'none', 'none', 'catalogue',
       ('L-SET-12', 'L-DATA-14'), 'Coating, lacquer and heat seal'),
    _C('coil_build', 'Coil build', 'product', (f'{_TREND}.critical_ridge_height_m',),
       'every_pass_on_its_own', 'every_pass_on_its_own', 'model', ('L-COIL-01', 'L-COIL-03'),
       'Coil build (ridge height in the coil)', 'EXIST_EVERY'),
    _C('side_camber', 'Side camber', 'product', (), 'none', 'none', 'catalogue',
       ('L-SET-12', 'L-DATA-14'), 'Side camber'),
    _C('temper', 'Temper', 'product', (), 'none', 'none', 'catalogue',
       ('L-MAT-10', 'L-SET-12'), 'Temper for die-cutting'),
    _C('core_erosion', 'Core erosion', 'product', (), 'none', 'none', 'catalogue',
       ('L-SET-12', 'L-DATA-14'), 'Core erosion in brazing'),
    _C('graining_streaks', 'Graining streaks', 'product', (), 'none', 'none', 'catalogue',
       ('L-SET-12', 'L-DATA-14'), 'Graining streaks', 'OUTSIDE', arises_in=('upstream',)),
)
_PASS_AND_MILL = (
    _C('mill_force', 'Roll force', 'pass_and_mill',
       (_PASS_CHECK.format('separating_force_n'),
        _PASS_CHECK.format('screw_load_from_roll_stack_n')),
       'every_pass', 'every_pass', 'mill_limits', ('L-LIM-01', 'L-LIM-02'),
       'Roll force against the mill\'s maximum', 'EXIST_EVERY',
       (('roll force of the roll-gap model', _PASS_CHECK.format('separating_force_n')),
        ('screw load of the roll model (pass under study)',
         _PASS_CHECK.format('screw_load_from_roll_stack_n'))),
       'the roll force of the roll-gap model and the screw load of the roll model'),
    _C('mill_torque', 'Torque per work roll', 'pass_and_mill',
       (_PASS_CHECK.format('torque_per_work_roll_nm'),), 'every_pass', 'every_pass',
       'mill_limits', ('L-LIM-01', 'L-LIM-03'), 'Torque per work roll against the mill\'s '
       'maximum', 'EXIST_EVERY'),
    _C('mill_power', 'Drive power', 'pass_and_mill',
       (_PASS_CHECK.format('motor_power_w'), _PASS_CHECK.format('roll_mechanical_power_w')),
       'every_pass', 'every_pass', 'mill_limits', ('L-LIM-01', 'L-LIM-03', 'L-LIM-04'),
       'Drive power against the mill\'s maximum', 'EXIST_EVERY'),
    _C('mill_speed', 'Speed', 'pass_and_mill',
       (_PASS_CHECK.format('roll_surface_speed_m_s'), _PASS_CHECK.format('exit_speed_m_s')),
       'every_pass', 'every_pass', 'mill_limits', ('L-LIM-01', 'L-LIM-02'),
       'Roll and strip speed against the mill\'s maximum', 'EXIST_EVERY'),
    _C('reel_tension_entry', 'Unwind reel tension', 'pass_and_mill',
       (_PASS_CHECK.format('entry_reel_tension_n'),), 'every_pass', 'every_pass',
       'mill_limits', ('L-LIM-01', 'L-LIM-02'), 'Unwind reel tension against its range',
       'EXIST_EVERY'),
    _C('reel_tension_exit', 'Rewind reel tension', 'pass_and_mill',
       (_PASS_CHECK.format('exit_reel_tension_n'),), 'every_pass', 'every_pass',
       'mill_limits', ('L-LIM-01', 'L-LIM-02'), 'Rewind reel tension against its range',
       'EXIST_EVERY'),
    _C('bending_range', 'Bending range', 'pass_and_mill',
       ('mill_limits.case_wide.checks[quantity=bending_force_n_per_chock]',
        f'{_STACK}.bending_for_flat_low_order'),
       'every_pass_on_its_own', 'every_pass_on_its_own', 'mill_limits', ('L-LIM-01', 'L-SHAPE-23'),
       'Bending for a flat strip against the bending range', 'EXIST_CASE',
       _levels(f'{_STACK}.bending_for_flat_low_order'), _LEVELS_OF),
    _C('roll_kiss', 'Roll kiss', 'pass_and_mill',
       (f'{_STACK}.base.kiss_force_n', f'{_STACK}.kiss_onset.bending'),
       'every_pass_on_its_own', 'every_pass_on_its_own', 'model', ('L-SHAPE-24', 'L-BITE-15'),
       'Work rolls touching outside the strip', 'EXIST_CASE',
       _levels(('force between the rolls', f'{_STACK}.base.kiss_force_n'),
               ('bending at which the rolls touch', f'{_STACK}.kiss_onset.bending')),
       _LEVELS_OF),
    _C('edge_tension', 'Strip-edge tension', 'pass_and_mill', (f'{_STACK}.edge_tension',),
       'every_pass_on_its_own', 'every_pass_on_its_own', 'entered', ('L-SHAPE-27',),
       'Tension at the strip edge (tight or slack edge)', 'EXIST_CASE',
       _levels(f'{_STACK}.edge_tension'), _LEVELS_OF),
    _C('fire', 'Fire', 'pass_and_mill', ('thermal_check.fire_limits',), 'every_pass',
       'every_pass', 'entered', ('L-HEAT-11',),
       'Strip exit temperature against the oil\'s flash point', 'EXIST_EVERY'),
    _C('model_domain', 'Roll-gap model range', 'pass_and_mill',
       ('bite_error', 'foil_regime.extended_bite_domain.passes[].bite_credibility'),
       'every_pass', 'every_pass', 'published_rule', ('L-BITE-13', 'L-BITE-14'),
       'Roll-gap model inside its range (a doubtful pass is marked, not blocked)',
       'EXIST_EVERY'),
    _C('off_gauge_speed_change', 'Off-gauge at a speed change', 'pass_and_mill',
       ('setup_check.gauge_tolerance',
        'gauge_control.speed_change_gauge_shift.exit_thickness_change_m',
        'foil_gauge_control.speed'),
       'every_pass_on_its_own', 'every_pass_on_its_own', 'catalogue',
       ('L-DYN-10', 'L-FRIC-01', 'L-SET-06', 'L-SET-08', 'L-SET-11'),
       'Thickness change at a speed change (head and tail of the coil)', 'EXIST_CASE',
       _GAUGE_RESPONSES, _GAUGE_RESPONSES_OF),
    _C('telescoping', 'Telescoping', 'pass_and_mill', (), 'none', 'none', 'none',
       ('L-SET-12', 'L-COIL-09'), 'Coil telescoping and V-buckle'),
    _C('threading_wrinkle_break', 'Threading wrinkle or break', 'pass_and_mill', (), 'none',
       'none', 'none', ('L-LIM-02', 'L-COIL-16', 'L-SET-14'),
       'Wrinkle or strip break at threading and tail-out'),
)
_MARKS = (
    _C('skidding', 'Skidding', 'marks',
       ('mill_limits.passes[].forward_slip_fraction', f'{_SWEEP}.forward_slip_fraction',
        'screens.forward_slip.marginal_threshold_fraction'),
       'every_pass', 'every_pass', 'published_rule', ('L-BITE-03',),
       'Skidding (forward slip against the screen\'s threshold)', 'EXIST_EVERY'),
    _C('heat_stripes', 'Heat stripes', 'marks',
       ('width.shape.steady.levels', 'width.thermal_steady.stripes'),
       'every_pass_on_its_own', 'every_pass_on_its_own', 'model', ('L-SHAPE-05', 'L-HEAT-12'),
       'Heat stripes (stripe height against the onset height)', 'EXIST_CASE'),
    _C('troughs_creases', 'Troughs and creases', 'marks',
       ('width.troughs.entry_span', 'width.troughs.exit_span',
        f'{_TREND}.trough_critical_lateral_stress_pa'),
       'every_pass_on_its_own', 'every_pass_on_its_own', 'model', ('L-COIL-04', 'L-COIL-14'),
       'Troughs and creases in the spans', 'EXIST_CASE'),
    _C('coil_ridges', 'Coil ridges', 'marks', (f'{_TREND}.critical_ridge_height_m',),
       'every_pass_on_its_own', 'every_pass_on_its_own', 'model', ('L-COIL-01', 'L-COIL-03'),
       'Ridges in the coil (critical ridge height)', 'EXIST_EVERY'),
    _C('coil_locked_gauge_marks', 'Coil-locked gauge marks', 'marks',
       ('foil_gauge_control.reels',), 'every_pass_on_its_own', 'every_pass_on_its_own', 'none',
       ('L-DYN-12',), 'Gauge marks locked to the coil or mandrel', 'EXIST_CASE'),
    _C('profile_flatness_mismatch', 'Profile and flatness mismatch', 'marks',
       (f'{_STACK}.base.low_order', f'{_STACK}.bending_for_flat_low_order',
        'width.shape.crown.shohet_townsend_window'),
       'every_pass_on_its_own', 'every_pass_on_its_own', 'published_rule',
       ('L-SHAPE-15', 'L-SHAPE-23'),
       'Edge waves or centre buckle from a profile mismatch', 'EXIST_CASE',
       _levels(f'{_STACK}.base.low_order'), _LEVELS_OF),
)
# mark classes of P4R Part 6.2 without an engine result: in a product's register only where its
# catalogue entry names them
_NAMED_ONLY = (
    _C('tension_lines', 'Tension lines', 'marks', (), 'none', 'none', 'none', ('L-COIL-06',),
       'Tension lines'),
    _C('rolling_stripes', 'Rolling stripes', 'marks', (), 'none', 'none', 'none',
       ('L-GRIND-05',), 'Rolling stripes from roll wear'),
    _C('grooves', 'Grooves', 'marks', (), 'none', 'none', 'none', ('L-SET-12',), 'Grooves'),
)
CLASSES = _PRODUCT_CLASSES + _PASS_AND_MILL + _MARKS + _NAMED_ONLY
CLASS_IDS = tuple(c.id for c in CLASSES)
SHARED_IDS = ('chatter_marks', 'herringbone') + tuple(c.id for c in _PASS_AND_MILL + _MARKS)
NAMED_ONLY_IDS = tuple(c.id for c in _NAMED_ONLY)
_BY_ID = {c.id: c for c in CLASSES}

# the catalogue's named band, streak and mark defects (``Product.named_defects``) -> class id
DEFECT_CLASS = {
    'Bright lines': 'stripes_gloss', 'White streaks': 'stripes_gloss',
    'Matte-side colour difference': 'stripes_gloss', 'Stripes': 'stripes_gloss',
    'Herringbone': 'herringbone', 'Ridges': 'coil_ridges', 'Tension lines': 'tension_lines',
    'Rolling stripes': 'rolling_stripes', 'Heat stripes': 'heat_stripes',
    'Gloss difference': 'bright_spots_doubling', 'Broken matt': 'bright_spots_doubling',
    'Chatter marks': 'chatter_marks', 'Grooves': 'grooves',
    'Rolled-in dirt and black streaks': 'pick_up_rolled_in', 'Smut': 'pick_up_rolled_in',
    'Grain streaks': 'graining_streaks', 'Texture bands': 'graining_streaks',
    'Ingot-origin streaks': 'graining_streaks', 'Torn, streaky surface': 'torn_surface',
    'Roll-grinding imprints': 'roll_marks', 'Un-grained plateaux': 'surface_oil_wettability',
}
_ROUTE_WINDOW_IDS = ('cube_texture', 'sag', 'torn_surface', 'earing', 'corrosion_rate')
_EVERY_IDS = ('chatter_marks', 'herringbone', 'softening_in_coil', 'coil_build')
_PER_PASS = ('EXIST_EVERY', 'EXIST_CASE', 'NEW_GAUGE', 'NEW_FLAT_I', 'FLAT_OTHER')
_ESTIMATE_STATUSES = ('WITHIN_FOR_EVERY_ESTIMATE', 'OUTSIDE_FOR_EVERY_ESTIMATE',
                      'DEPENDS_ON_THE_ESTIMATE')


def register_class(class_id):
    """The ``RegisterClass`` of an id; ``ValueError`` for an unknown id."""
    if class_id not in _BY_ID:
        raise ValueError(f'unknown reject class {class_id!r}')
    return _BY_ID[class_id]


def record_treatment(rec):
    """Treatment of one ``RejectLimit`` record (the rule in the module docstring)."""
    cls, tool = rec.reject_class, rec.tool_today.lower()
    if cls == 'bright_spots_doubling':
        return 'DOUBLED'
    if cls == 'thickness':
        return 'NEW_GAUGE'
    if cls == 'flatness':
        return 'NEW_FLAT_I' if any(r.unit == 'I_units' for r in rec.limits) else 'FLAT_OTHER'
    if cls == 'profile':
        return 'EXIST_CASE'
    if cls == 'pinholes':
        return 'RULE_LIMIT'
    if cls in _EVERY_IDS:
        return 'EXIST_EVERY'
    if cls == 'strength_elongation' and ('per pass' in tool or 'input check' in tool):
        return 'EXIST_EVERY'
    if cls in _ROUTE_WINDOW_IDS:
        return 'ROUTE_WINDOW'
    if 'rolling' not in rec.arises_in:
        return 'DOUBLED' if 'doubled_pass' in rec.arises_in else 'OUTSIDE'
    return 'NO_MODEL'


def line_treatment(line):
    """Treatment of one matrix line of ``band_products.REJECT_MATRIX`` (its first product's
    record); ``'NO_CLASS'`` for the lines that name no class."""
    if line['no_class']:
        return 'NO_CLASS'
    pid = line['products'][0]
    rec = next(r for r in bp.REJECT_LIMITS[pid]
               if r.name == line['name'] and r.limit_text == line['limit_text'])
    return record_treatment(rec)


def last_pass_doubled(product_id, case=None):
    """('yes' | 'no' | 'not_known', where from): the case's ``material.final_pass_doubled`` when
    entered (true or false), else the catalogue's ``final_pass_doubled`` (``either``,
    ``inferred_yes`` and ``not_published`` are not known)."""
    p = bp.product(product_id)
    entered = ((case or {}).get('material') or {}).get('final_pass_doubled')
    if entered is not None:
        return ('yes' if entered else 'no'), 'material.final_pass_doubled'
    word = {'yes': 'yes', 'no': 'no'}.get(p.final_pass_doubled, 'not_known')
    return word, 'catalogue'


def statuses_allowed(cls, treatment, doubled):
    """The row statuses a class may take under a treatment and a doubled-pass state."""
    if treatment == 'NO_MODEL':
        out = ['NO_MODEL']
    elif treatment == 'OUTSIDE':
        out = ['SET_BEFORE_OR_AFTER_ROLLING']
    elif treatment == 'DOUBLED':
        out = ['ARISES_IN_DOUBLED_PASS_NOT_MODELLED']
    elif treatment == 'RULE_LIMIT':
        out = ['LIMIT_ONLY_NO_MODEL', 'NOT_ASSESSABLE']
    elif treatment == 'ROUTE_WINDOW':
        out = ['INFORMATION_ONLY', 'NOT_ASSESSABLE']
    elif treatment in ('NEW_GAUGE', 'NEW_FLAT_I', 'FLAT_OTHER'):
        # SPEC24 package 6: a comparison on the last checked pass, the value on the others
        out = ['WITHIN_LIMIT', 'OUTSIDE_LIMIT', 'NO_PUBLISHED_LIMIT', 'NOT_ASSESSABLE',
               'LIMIT_IN_ANOTHER_UNIT_NOT_COMPARED', 'CASE_PASS_ONLY'] + list(_ESTIMATE_STATUSES)
    else:
        out = ['WITHIN_LIMIT', 'OUTSIDE_LIMIT', 'NO_PUBLISHED_LIMIT', 'NOT_ASSESSABLE']
        if cls.estimates:
            out += list(_ESTIMATE_STATUSES)
        if cls.limit_from in ('mill_limits', 'entered'):
            out.append('LIMIT_NOT_ENTERED')
        if treatment != 'EXIST_EVERY' and cls.scope_today != 'final_pass':
            out.append('CASE_PASS_ONLY')
        # SPEC24 A5 and package 5: a class the set-up check gives the other passes from their
        # own states (the coil ridge and coil build too, whose gauge-trend path is full path
        # only) reads "computed for the pass under study only" with per_pass 'case_pass_only'
        if (treatment == 'EXIST_EVERY' and cls.scope_today == 'every_pass_on_its_own'
                and 'CASE_PASS_ONLY' not in out):
            out.append('CASE_PASS_ONLY')
        if cls.id in GAUGE_BUDGET_IDS:
            out.append('NOT_ASSESSED_NEEDS_YOUR_VALUE')
        out += CLASS_STATUSES.get(cls.id, ())
    if doubled == 'not_known' and treatment in _PER_PASS + ('RULE_LIMIT', 'DOUBLED'):
        out.append('NOT_KNOWN_WHETHER_LAST_PASS_IS_DOUBLED')
    if 'WITHIN_LIMIT' in out and treatment in _PER_PASS:
        out.append('DEPENDS_ON_THE_FRICTION_RANGE')   # SPEC26: a pass on a logged force
    return tuple(s for s in ROW_STATUSES if s in out)


def _named_classes(product):
    out = []
    for d in product.named_defects:
        cid = DEFECT_CLASS[d.name]
        if cid not in out:
            out.append(cid)
    return out


def register(product_id, case=None):
    """The register of one catalogue product: one dict per class, in ``CLASS_IDS`` order.

    Each row: ``id``, ``name``, ``plain_name``, ``group``, ``origin`` (``ORIGINS``),
    ``treatment`` and its sentence, ``limits`` (the product's ``RejectLimit`` records as dicts,
    each with its own ``treatment``), ``catalogue_names`` (the report's class names and named
    defects), ``arises_in``, ``engine_paths`` and ``estimates`` (empty where the treatment reads no
    value), ``scope_today`` and its sentence, ``scope_after_phase``, ``limit_from``,
    ``full_path_only_paths`` (named paths the set-up path does not compute), ``register_rows``,
    ``statuses_allowed``. ``case`` (optional) supplies
    ``material.final_pass_doubled``. JSON-safe; no null field."""
    p = bp.product(product_id)
    doubled, _ = last_pass_doubled(product_id, case)
    by_class = {}
    for rec in p.reject_limits:
        by_class.setdefault(rec.reject_class, []).append(rec)
    named = {}
    for d in p.named_defects:
        named.setdefault(DEFECT_CLASS[d.name], []).append(d.name)
    rows = []
    for cls in CLASSES:
        recs = by_class.get(cls.id, [])
        if recs:
            origin = 'catalogue_limit'
            treatments = [record_treatment(r) for r in recs]
            treatment = min(treatments, key=TREATMENTS.index)
            arises = tuple(a for a in bp.ARISES if any(a in r.arises_in for r in recs))
        elif cls.id in SHARED_IDS:
            origin, treatment, arises = 'shared', cls.treatment, cls.arises_in
            treatments = []
        elif cls.id in named:
            origin, treatments = 'catalogue_named_defect', []
            # a named defect has no limit: no model, unless the class arises only outside rolling
            # or only in a doubled pass the product may have
            if 'rolling' in cls.arises_in:
                treatment = 'NO_MODEL'
            elif 'doubled_pass' in cls.arises_in:
                treatment = 'NO_MODEL' if doubled == 'no' else 'DOUBLED'
            else:
                treatment = 'OUTSIDE'
            arises = ('rolling',) if treatment == 'NO_MODEL' else cls.arises_in
        else:
            continue
        reads = treatment not in ('NO_MODEL', 'OUTSIDE', 'DOUBLED')
        lims = []
        for r, t in zip(recs, treatments):
            d = r.to_dict()
            d['treatment'] = t
            lims.append(d)
        rows.append({
            'id': cls.id, 'name': cls.name, 'plain_name': cls.plain_name, 'group': cls.group,
            'origin': origin, 'treatment': treatment,
            'treatment_sentence': TREATMENT_SENTENCES[treatment],
            'limits': lims,
            'catalogue_names': [r.name for r in recs] + named.get(cls.id, []),
            'arises_in': list(arises),
            'engine_paths': list(cls.engine_paths) if reads else [],
            'estimates': ([{'name': n, 'path': q} for n, q in cls.estimates] if reads else []),
            'estimates_of': cls.estimates_of if reads else '',
            'scope_today': cls.scope_today if reads else 'none',
            'scope_sentence': SCOPE_SENTENCES[cls.scope_today if reads else 'none'],
            'scope_after_phase': cls.scope_after_phase if reads else 'none',
            'full_path_only_paths': ([q for q in cls.engine_paths if q in FULL_PATH_ONLY_PATHS]
                                     if reads else []),
            'limit_from': cls.limit_from, 'register_rows': list(cls.register_rows),
            'statuses_allowed': list(statuses_allowed(cls, treatment, doubled)),
        })
    return rows


# ---------------------------------------------------------------- engine paths in a result
_SEG = re.compile(r'^([A-Za-z_][A-Za-z0-9_]*|<level>)(\[\]|\[[a-z_]+=[A-Za-z0-9_.]+\])?$')


def _split_path(path):
    segs = path.split('.')
    for s in segs:
        if not _SEG.match(s):
            raise ValueError(f'engine path {path!r}: segment {s!r} is not a key, <level>, key[] '
                             'or key[k=v]')
    return segs


def expand_levels(paths):
    """Paths with ``<level>`` replaced by the pointwise and kernel levels (others unchanged)."""
    out = []
    for p in paths:
        out.extend([p.replace('<level>', lvl) for _, lvl in _LEVELS] if '<level>' in p else [p])
    return out


def resolve(result, path):
    """Every (concrete path, value) the path names in a result: ``<level>`` expands to every key
    of the dict at that point, ``[]`` to every list element, ``[k=v]`` to the elements whose
    ``k`` equals ``v``. A key present with a null value counts; an empty list gives nothing."""
    found = [('', result)]
    for seg in _split_path(path):
        m = _SEG.match(seg)
        key, sel = m.group(1), m.group(2)
        nxt = []
        for where, node in found:
            if not isinstance(node, dict):
                continue
            keys = sorted(node) if key == '<level>' else ([key] if key in node else [])
            for k in keys:
                q, v = (f'{where}.{k}' if where else k), node[k]
                if sel is None:
                    nxt.append((q, v))
                elif isinstance(v, list):
                    want = None if sel == '[]' else sel[1:-1].split('=', 1)
                    for i, x in enumerate(v):
                        if want is None or (isinstance(x, dict) and str(x.get(want[0])) == want[1]):
                            nxt.append((f'{q}[{i}]', x))
        found = nxt
    return found


def path_status(result, path):
    """How a path stands against one result: ``'RESOLVES'`` (found; with ``<level>``, in every
    level the result holds), ``'FROM_LATER_PACKAGE'``, ``'OPT_IN_NOT_IN_RESULT'`` or
    ``'MISSING'``."""
    if path in PATHS_FROM_LATER_PACKAGES:
        return 'FROM_LATER_PACKAGE'
    if path in OPT_IN_PATHS:
        return 'RESOLVES' if resolve(result, path) else 'OPT_IN_NOT_IN_RESULT'
    if '<level>' in path:
        head = path.split('.<level>')[0]
        holders = [v for _, v in resolve(result, head)]
        levels = sorted({k for h in holders if isinstance(h, dict) for k in h})
        ok = levels and all(resolve(result, path.replace('<level>', lvl, 1)) for lvl in levels)
        return 'RESOLVES' if ok else 'MISSING'
    return 'RESOLVES' if resolve(result, path) else 'MISSING'


def all_engine_paths():
    """Every engine path the register names, once, in class order."""
    out = []
    for c in CLASSES:
        for p in c.engine_paths:
            if p not in out:
                out.append(p)
    return out


# ---------------------------------------------------------------- register of limitations
def render_limitations_block():
    """The generated block ``reject-classes`` of docs/limitations.md: per class its group,
    engine paths, scope today and after this phase, and register rows."""
    L = ['| class | group | where the value comes from | scope today | after this phase | '
         'limit from | register rows |', '|---|---|---|---|---|---|---|']
    for c in CLASSES:
        paths = []
        for p in c.engine_paths:
            if p in PATHS_FROM_LATER_PACKAGES:
                paths.append(f'`{p}` (added by package {PATHS_FROM_LATER_PACKAGES[p]})')
            elif p in OPT_IN_PATHS:
                paths.append(f'`{p}` (with `{OPT_IN_PATHS[p][0]}`)')
            elif p in FULL_PATH_ONLY_PATHS:
                paths.append(f'`{p}` (full path only)')
            else:
                paths.append(f'`{p}`')
        where = '; '.join(paths) if paths else 'none (no model)'
        if c.estimates:
            where += f'; estimates: {c.estimates_of}'
        only = ' (only where the catalogue names it)' if c.id in NAMED_ONLY_IDS else ''
        L.append(f'| `{c.id}` | {c.group}{only} | {where} | {c.scope_today} | '
                 f'{c.scope_after_phase} | {c.limit_from} | {", ".join(c.register_rows)} |')
    return '\n'.join(L)


# ---------------------------------------------------------------- links (SPEC24 package 7)
# Which per-pass class each setting of the sensitivity run can reach through the engine (P4R
# 3.4, the structural zeros of house 3, read from the code paths): a class not named for a
# setting has no path from it in the model. A structural zero is a missing link of the model,
# not of the mill (register L-SET-10). The sensitivity run confirms every declared zero by
# exactly equal re-solved values and says so when one is contradicted.
_ROLL_GAP = ('mill_force', 'mill_torque', 'mill_power', 'mill_speed', 'skidding',
             'model_domain', 'chatter_marks')
_GAUGE = ('thickness', 'off_gauge_speed_change')
_STACK = ('bending_range', 'roll_kiss', 'edge_tension', 'profile', 'flatness',
          'profile_flatness_mismatch')
_ROLL_HEAT = ('heat_stripes',)
_STRIP_TEMPERATURE = ('fire', 'softening_in_coil')
_TENSIONS = ('reel_tension_entry', 'reel_tension_exit', 'troughs_creases')
_COIL = ('coil_ridges', 'coil_build', 'coil_locked_gauge_marks')
LINK_CLASS_IDS = (_ROLL_GAP + _GAUGE + _STACK + _ROLL_HEAT + _STRIP_TEMPERATURE + _TENSIONS
                  + _COIL + ('herringbone',))
_ROLL_GAP_ALL = _ROLL_GAP + _GAUGE + _STACK + _ROLL_HEAT + _STRIP_TEMPERATURE
LINKS = {
    # speed with friction held: the roll speed, the power, the chatter margin and the heat
    # going with it (roll temperatures, thermal crown, and through it the roll stack and the
    # kiss stiffness of the gauge budget); the reel frequencies; not the roll gap, not the
    # strip temperature
    'exit_speed': ('mill_speed', 'mill_power', 'chatter_marks') + _GAUGE + _STACK
                  + _ROLL_HEAT + ('coil_locked_gauge_marks',),
    'entry_tension': _ROLL_GAP_ALL + ('reel_tension_entry', 'troughs_creases',
                                      'coil_locked_gauge_marks'),
    'exit_tension': _ROLL_GAP_ALL + ('reel_tension_exit', 'troughs_creases',
                                     'coil_locked_gauge_marks'),
    # the exit gauge of the pass; the next pass starts from it (``NEXT_PASS_LINKS``)
    'reduction': tuple(c for c in LINK_CLASS_IDS if c != 'reel_tension_entry'),
    # with friction held the oil film reaches only the friction slope of the speed term
    'oil_inlet_temperature': _GAUGE,
    'roll_roughness': _GAUGE,
    # the roll stack is computed beside the roll gap and feeds nothing back (L-SHAPE-23); the
    # gauge budget reads its kiss stiffness and edge drop
    'bending': _STACK + _GAUGE,
    'work_roll_camber': _STACK + _GAUGE,
    'spray_level': _STACK + _ROLL_HEAT + _GAUGE,
    # P4R 3.4 found the coolant temperature to reach nothing but the computed heat share; in
    # the code it enters the roll temperature field, from which the thermal camber of the roll
    # stack is formed (relative to it, so the change is at the solver's accuracy)
    'coolant_temperature': _STACK + _GAUGE,
    'work_roll_radius': _ROLL_GAP_ALL + ('coil_locked_gauge_marks',),
    # added on to the strip temperature; no effect on flow stress or film
    'coil_start_temperature': _STRIP_TEMPERATURE,
}
# the next pass, whose entry gauge the exit gauge of this pass moves: everything but its own
# exit gauge (the rewind reel tension, the coil it winds)
NEXT_PASS_LINKS = {'reduction': tuple(c for c in LINK_CLASS_IDS if c not in (
    'reel_tension_exit', 'coil_ridges', 'coil_build'))}
# with ``tribology.use_computed_friction`` the oil film sets the friction: these settings reach
# the roll gap and everything that reads it
FILM_SETTINGS = ('exit_speed', 'oil_inlet_temperature', 'roll_roughness')
_FILM_REACH = _ROLL_GAP_ALL + ('coil_locked_gauge_marks',)
# with ``tribology.use_computed_heat_partition`` (SPEC29 A12 fix 3) the strip's share of the heat
# follows the roll surface temperature, the time in the roll gap and the oil film, so these
# settings reach the strip temperature, and through the heat to the rolls the thermal crown
HEAT_SHARE_SETTINGS = ('exit_speed', 'oil_inlet_temperature', 'spray_level',
                       'coolant_temperature', 'coil_start_temperature')
_HEAT_SHARE_REACH = _STRIP_TEMPERATURE + _ROLL_HEAT + _STACK + _GAUGE
# with friction held the oil film reaches the gauge budget only through the speed term, which
# counts only with a stated size of the speed change
_SPEED_TERM_ONLY = ('oil_inlet_temperature', 'roll_roughness')


# SPEC25 package 1: ``entered_law``, friction from the law entered under
# ``tribology.speed_law`` (a law end: friction follows the speed)
FRICTION_ENDS = ('friction_held', 'placeholder_law', 'load_sharing_law', 'entered_law')


def linked(setting, class_id, case=None, next_pass=False, end=None):
    """Whether the engine has a path from ``setting`` to the value of ``class_id`` on the pass
    whose setting moves (``next_pass``: on the pass after it, for the settings of
    ``NEXT_PASS_LINKS``; any other setting reaches nothing there). A class outside
    ``LINK_CLASS_IDS`` counts as linked: nothing is declared for it. ``end`` (SPEC24 package
    8, the settings of ``FILM_SETTINGS``): ``'friction_held'`` reads the links with friction
    held, a law end (``'placeholder_law'``, ``'load_sharing_law'``, ``'entered_law'``) those
    with friction following the oil film (the entered law: the speed); None reads the case as
    it is."""
    if class_id not in LINK_CLASS_IDS:
        return True
    if next_pass:
        return class_id in NEXT_PASS_LINKS.get(setting, ())
    reach = LINKS[setting]
    case = case or {}
    trib = case.get('tribology') or {}
    law = (end in FRICTION_ENDS[1:]) if end is not None else bool(
        trib.get('use_computed_friction'))
    if setting in FILM_SETTINGS and law:
        return class_id in tuple(reach) + _FILM_REACH
    if setting in HEAT_SHARE_SETTINGS and trib.get('use_computed_heat_partition') and \
            class_id in _HEAT_SHARE_REACH:
        return True
    if setting in _SPEED_TERM_ONLY:
        dist = (case.get('setup_check') or {}).get('disturbances') or {}
        if dist.get('exit_speed_fraction') is None:
            return False
    return class_id in reach


def _validate_all():
    if CLASS_IDS[:len(bp.REJECT_CLASS_IDS)] != bp.REJECT_CLASS_IDS:
        raise ValueError('the product class ids must come first, in catalogue order')
    if len(set(CLASS_IDS)) != len(CLASS_IDS):
        raise ValueError('duplicate class id')
    for c in CLASSES:
        c.validate()
    for cid in DEFECT_CLASS.values():
        register_class(cid)
    for cid in LINK_CLASS_IDS:
        register_class(cid)
    for reach in tuple(LINKS.values()) + tuple(NEXT_PASS_LINKS.values()):
        for cid in reach:
            register_class(cid)
    if set(ROW_STATUSES) != set(STATUS_SENTENCES) or set(TREATMENTS) != set(
            TREATMENT_SENTENCES):
        raise ValueError('every status and treatment needs its sentence')


_validate_all()
