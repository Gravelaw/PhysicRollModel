"""Bounds that catch a slip of the unit in an entered value (issue 100), as data.

They are wide on purpose: a value outside them is not a set-up anyone rolls, it is most likely a
number typed in another unit (0.018 for 18 µm, 1.2 for 1200 mm). They say nothing about good
practice, and a value inside them is not thereby right. Zero and negative values are left to the
engine's own checks (except where a quantity has two directions, the roll bending). Each bound
says what it rests on: a source of the project's notes with how it was read, or "tool's own" where the number is the project's choice (``docs/limitations.md``,
L-APP-48). A value the check already refuses in its own words by another answer (the coil at the
start against its core, the backup-roll barrel against the strip, the coil's temperature after
rolling) has no bound here. Checked where an answer is taken (``band_plain.answer_to_si``), in
the review of a data sheet and on every case the app builds or opens, so an opened case file
meets the same rule."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Bound:
    id: str
    lo_si: float
    hi_si: float
    low: str            # "<value> is <low>."
    high: str           # '' where the form's own upper limit refuses a value above
    reason: str         # what the two numbers rest on
    keys: tuple         # case keys, "[]" for the entries of a list


NOTES = 'docs/research/band-screening-2026-11/'
_K = 273.15
_THICK = 'thicker than any strip cold rolled in coil'
_NO_ROLL = 'smaller than any roll of a strip mill'

BOUNDS = (
    Bound('strip_thickness', 1e-6, 0.015, 'thinner than any foil', _THICK,
          'Low: no foil below 4 µm per sheet is reported from a foil mill (' + NOTES
          + 'thin-foil-lowest-gauge.md; TF-GB3198 EX, LG-CN45B EX); 1 µm leaves room below it. '
          'High: tool\'s own; hot-rolled stock for cold rolling is a few millimetres.',
          ('pass.entry_thickness_m', 'pass.exit_thickness_m', 'schedule[].entry_thickness_m',
           'schedule[].exit_thickness_m', 'hardening.reference_thickness_m',
           'mill_limits.max_entry_thickness_m', 'mill_limits.min_exit_thickness_m',
           'setup_check.stock.trim_thickness_m', 'setup_check.recipe.stock_thickness_m',
           'setup_check.recipe.final_thickness_m')),
    Bound('strip_width', 0.005, 3.5, 'narrower than any rolled strip',
          'wider than any foil or sheet mill',
          'High: strip on the foil mills listed is 600 to 1700 mm wide (' + NOTES
          + 'phase3-roll-stack-and-closed-gap.md, 1.6; P3-M1 to M8 VP, IHI09 FT); 3.5 m leaves '
          'room for the widest sheet mills. Low: tool\'s own, below the strip of a laboratory '
          'mill.', ('pass.width_m',)),
    Bound('barrel_length', 0.02, 10.0, 'shorter than any roll barrel of a strip mill',
          'longer than any roll barrel of a strip mill',
          'Barrels of 1100 to 2000 mm (' + NOTES + 'phase3-roll-stack-and-closed-gap.md, 1.6 VP '
          'and FT); the room on both sides is the tool\'s own.',
          ('width_model.roll.barrel_length_m',)),
    Bound('work_roll_diameter', 0.01, 1.5, _NO_ROLL, 'larger than any work roll of a strip mill',
          'Work rolls of 140 to 280 mm on foil mills, 50 mm on a laboratory mill (' + NOTES
          + 'phase3-roll-stack-and-closed-gap.md, 1.6 VP and FT; literature-reread-steps.md) and '
          '860 mm on a sheet mill (phase4-literature.md, BF-S52 EX); the room is the tool\'s own.',
          ('mill_limits.work_roll_diameter_range_m[]', 'roll_set.work_roll_diameters_m[]')),
    Bound('work_roll_radius', 0.005, 0.75, _NO_ROLL, 'larger than any work roll of a strip mill',
          'The work-roll diameter\'s bounds, stored as a radius.', ('pass.work_roll_radius_m',)),
    Bound('backup_roll_diameter', 0.03, 2.5, _NO_ROLL,
          'larger than any backup roll of a strip mill',
          'Backup rolls of 440 to 1000 mm on foil mills (' + NOTES
          + 'phase3-roll-stack-and-closed-gap.md, 1.6 VP and FT); the room is the tool\'s own.',
          ('kinematics.backup_roll_diameter_m', 'kinematics.backup_roll_diameter_other_m',
           'mill_limits.backup_roll_diameter_range_m[]', 'roll_set.backup_roll_diameters_m[]',
           'width_model.roll_stack.backup_roll_diameter_m')),
    Bound('coil_diameter', 0.03, 4.0, 'smaller than any coil or spool',
          'larger than any coil a mill winds',
          'Coils to 1810 mm outside on spools of 505 and 565 mm (' + NOTES
          + 'phase3-roll-stack-and-closed-gap.md, 1.6 VP); the room is the tool\'s own.',
          ('kinematics.entry_coil_diameter_m', 'kinematics.exit_coil_diameter_m',
           'mill_limits.max_coil_outer_diameter_m', 'mill_limits.spool_diameters_m[]')),
    Bound('coil_radius', 0.015, 2.0, 'smaller than any coil or spool',
          'larger than any coil a mill winds',
          'The coil diameter\'s bounds, stored as a radius.',
          ('width_model.coil.inner_radius_m', 'width_model.coil.outer_radius_m',
           'foil_gauge_control.reels.entry.core_radius_m',
           'setup_check.along_coil.entry_coil_radius_m',
           'setup_check.along_coil.entry_core_radius_m',
           'setup_check.along_coil.exit_core_radius_m')),
    Bound('strip_speed', 0.1 / 60, 5000 / 60, 'slower than any mill runs',
          'faster than any mill runs',
          'Foil mills to 1500 m/min, threading at 10 to 20 m/min (' + NOTES
          + 'phase3-roll-stack-and-closed-gap.md, 1.6 VP), sheet mills above 2000 m/min '
          '(product-requirements-strip.md); the room on both sides is the tool\'s own.',
          ('pass.exit_speed_m_s', 'schedule[].exit_speed_m_s',
           'observation.onset_above_exit_speed_m_s',
           'observation.pitch_observations[].exit_speed_m_s',
           'mill_limits.max_roll_surface_speed_m_s', 'mill_limits.max_exit_speed_m_s',
           'mill_limits.main_drive_power_curve[].roll_surface_speed_m_s',
           'setup_check.along_coil.thread_speed_m_s', 'setup_check.along_coil.tail_speed_m_s')),
    Bound('strip_tension', 0.05e6, 500e6, 'less than any reel pulls',
          'more than rolled aluminium strip carries',
          'Tension stresses of 18 to 98 MPa in use (' + NOTES
          + 'phase3-roll-stack-and-closed-gap.md, 1.6 FT); 500 MPa is above the strength of the '
          'hard products of the tool\'s catalogue. The room on both sides is the tool\'s own.',
          ('pass.entry_tension_pa', 'pass.exit_tension_pa', 'schedule[].entry_tension_pa',
           'schedule[].exit_tension_pa', 'width_model.coil.winding_tension_pa')),
    Bound('roll_force', 10e3, 100e6, 'less than any strip mill presses',
          'more than any strip mill presses',
          'Foil mills to 8000 kN (' + NOTES + 'phase3-roll-stack-and-closed-gap.md, 1.6 VP), a '
          'sheet mill of 25 000 kN (phase4-literature.md, BF-S52 EX); the room on both sides is '
          'the tool\'s own.',
          ('pass.measured_roll_force_n', 'schedule[].measured_roll_force_n',
           'measurement.pass_records[].separating_force_n',
           'mill_limits.max_separating_force_n')),
    Bound('oil_temperature', _K - 10, _K + 150, 'colder than any rolling oil in use',
          'hotter than any rolling oil or coolant is supplied',
          'Oil supplied at 30 to 60 °C, a hot edge spray to 120 °C (' + NOTES
          + 'process-temperatures.md, T5 T6 EX, T21 VP); the room is the tool\'s own.',
          ('width_model.coolant_temperature_k', 'tribology.inlet_temperature_k',
           'tribology.oil_supply_temperature_cap_k',
           'width_model.spray_rows.rows[].coolant_temperature_k')),
    Bound('strip_temperature', _K - 10, _K + 300, 'colder than any strip in a mill',
          'hotter than any strip in a cold mill',
          'Strip in cold rolling at 20 to 200 °C (' + NOTES + 'process-temperatures.md, T4 EX); '
          'the room is the tool\'s own.',
          ('tribology.strip_entry_temperature_k', 'tribology.temperature_limit_k')),
    Bound('hall_temperature', _K - 40, _K + 80, 'colder than any mill hall',
          'hotter than any mill hall', 'Tool\'s own: the air a coil stands in.',
          ('width_model.coil_thermal.ambient_temperature_k',)),
    Bound('friction', 0.001, 0.5, 'lower than any friction in a roll gap',
          'higher than any friction in a roll gap',
          'Low: 0.002 is the lowest value found, calculated for foil in kerosene at 5 m/s (' + NOTES
          + 'aluminium-friction-speed-data.md; AS-SUT89 FT); the lowest measured is 0.013 '
          '(AS-MIZ68 FT). High: tool\'s own; between 0.5 and 0.58 the friction stress reaches the '
          'shear strength of the strip, which then sticks to the roll and shears (a textbook '
          'limit, not from the notes).',
          ('pass.friction_coefficient', 'schedule[].friction_coefficient')),
    Bound('mill_modulus', 1e8, 2e10, 'softer than any rolling stand',
          'stiffer than any rolling stand',
          'Low: a published stretch test of a four-high pilot mill rolling aluminium gives '
          '417 kN/mm (docs/validation/published-cases.md, N-07); 100 is the tool\'s own and '
          'leaves room for a laboratory mill. High: tool\'s own, about four times the tool\'s '
          'typical sheet mill.',
          ('stand.stretch_mill_modulus_n_m',)),
    Bound('reel_tension', 20.0, 5e5, 'less than any mill reel holds',
          'more than any mill reel pulls',
          'Reels of foil mills hold 550 N to 22 kN (' + NOTES
          + 'phase3-roll-stack-and-closed-gap.md, 1.6 VP). The room is the tool\'s own: 20 N is '
          '6 µm by 300 mm of foil at 11 MPa; 500 kN is 6 mm by 2.5 m of sheet at 33 MPa.',
          ('mill_limits.entry_reel_tension_range_n[]', 'mill_limits.exit_reel_tension_range_n[]')),
    Bound('roll_bending', -3e6, 3e6, 'more than any bending cylinder gives',
          'more than any bending cylinder gives',
          'A computed foil-mill case uses bending of -40 to +20 tf (' + NOTES
          + 'phase3-roll-stack-and-closed-gap.md, P3-MAS83 FT; per chock or in total is not '
          'stated). Listings and mills in use give -250 to +608 kN per chock (the same note, 1.6: '
          'P3-M1 VP; P3-IHI09 FT, assignment uncertain). The room for a sheet mill is the tool\'s '
          'own.',
          ('mill_limits.bending_force_range_n_per_chock[]',
           'width_model.roll_stack.bending_n_per_chock',
           'setup_check.recipe.plant.cells.threading.bending_cold',
           'setup_check.recipe.plant.cells.ramp_up.bending_cold',
           'setup_check.recipe.plant.cells.run.bending_hot',
           'setup_check.recipe.plant.cells.slow_down.bending_hot')),
    Bound('drive_efficiency', 0.015, 1.0, 'less than any drive passes on',
          'more than a drive can pass on',
          'Low: tool\'s own; it catches a share typed as 0.9 or 1 for 90 or 100 %.',
          ('mill_limits.drive_efficiency',)),
    Bound('strip_heat_share', 0.015, 1.0, 'less heat than any strip keeps',
          'more than all of the heat',
          'Measured on one foil mill: 11 to 33 %, a net balance after cooling (' + NOTES
          + 'literature-second-pass.md, L2-YIN03 FT; register L-HEAT-02). Low: tool\'s own; it '
          'catches a share typed as 0.2 for 20 %.', ('tribology.strip_heat_fraction',)),
    Bound('roll_heat_share', 0.006, 1.0, 'less heat than any work roll takes',
          'more than all of the heat',
          'Low: tool\'s own; one roll takes at most half, so it catches a share typed as 0.4 or '
          '0.5 for 40 or 50 %.', ('width_model.roll_heat_fraction_per_roll',)),
    Bound('flow_stress', 10e6, 2000e6, 'softer than any aluminium strip', '',
          'Low: tool\'s own. This is the mean over the pass, not the yield point: annealed 1350 '
          'strip has a proof stress of 20 MPa or more (' + NOTES
          + 'product-requirements-strip.md, PQS-EN14121 FT) and hardens in the pass. High: the '
          'limit of the product check (``band_products.MAX_FLOW_STRESS_PA``), refused in its own '
          'words.',
          ('pass.mean_flow_stress_pa', 'schedule[].mean_flow_stress_pa')),
    # council review of 2026-12-29 (finding 11): the stand and the spans, which set the chatter
    # speed; a span typed as 4 for 4 m gave a critical speed about 35 times too low, unsaid
    Bound('free_span', 0.1, 50.0, 'shorter than any free strip length at a mill',
          'longer than any free strip length at a mill',
          'Tool\'s own; the examples use 3 to 4 m.',
          ('spans.entry_span_length_m', 'spans.exit_span_length_m')),
    Bound('work_roll_mass', 5.0, 60e3, 'lighter than any work roll of a strip mill',
          'heavier than any work roll of a strip mill',
          'Computed from solid steel: 50 mm by 0.3 m weighs 5 kg, 1.5 m by 4 m 55 t. Tool\'s own.',
          ('stand.work_roll_mass_kg',)),
    Bound('backup_roll_mass', 20.0, 400e3, 'lighter than any backup roll of a strip mill',
          'heavier than any backup roll of a strip mill',
          'Computed from solid steel: 0.1 m by 0.3 m weighs 18 kg, 2.5 m by 5 m with its necks and '
          'chocks up to 400 t. Tool\'s own.', ('stand.backup_roll_mass_kg',)),
    # the housing stiffness has no bound: the app backs it out of the mill modulus, which has one,
    # and it grows without end as the modulus nears half the contact stiffness
    Bound('contact_stiffness', 1e8, 1e12, 'softer than any roll contact',
          'stiffer than any roll contact',
          'Tool\'s own: the low end is that of the mill modulus, which is softer; the examples use '
          '20 000 to 40 000 kN/mm.', ('stand.work_backup_contact_stiffness_n_m',)),
    Bound('stand_damping', 0.0005, 0.5, 'less damping than any stand has',
          'more damping than any stand has',
          'Tool\'s own; it catches a share typed as 3 for 3 %.', ('stand.modal_damping_ratio',)),
    Bound('roll_modulus', 50e9, 800e9, 'softer than any metal or carbide roll',
          'stiffer than any metal or carbide roll',
          'Steel about 210 GPa, tungsten carbide 550 to 700 GPa (handbook values, not from the '
          'notes); the room is the tool\'s own.', ('stand.roll_youngs_modulus_pa',)),
    Bound('strip_modulus', 20e9, 120e9, 'softer than any aluminium strip',
          'stiffer than any aluminium strip',
          'Aluminium alloys 69 to 73 GPa (handbook values, not from the notes); a foil pulled with '
          'its waves reads lower. The room is the tool\'s own.',
          ('spans.strip_youngs_modulus_pa',)),
    Bound('poisson_ratio', 0.1, 0.499, 'lower than any roll material has',
          'higher than any solid has',
          'High: 0.5 is the limit for a solid that keeps its volume. Low: tool\'s own, below '
          'tungsten carbide at about 0.2.', ('stand.roll_poisson_ratio',)),
    Bound('deflector_diameter', 0.01, 2.5, 'smaller than any roll the strip wraps',
          'larger than any roll the strip wraps', 'Tool\'s own; the examples use 250 to 300 mm.',
          ('kinematics.deflector_roll_diameters_m[]',)),
    Bound('deflector_radius', 0.005, 1.25, 'smaller than any roll the strip wraps',
          'larger than any roll the strip wraps',
          'The deflector diameter\'s bounds, stored as a radius.',
          ('width_model.deflector_roll_radius_m',)),
)
BY_KEY = {k: b for b in BOUNDS for k in b.keys}

# the name and unit of a case key the form has no question for (in an opened case file only)
FILE_ONLY = {'pass.measured_roll_force_n': ('Roll force (measured)', 'kn'),
             'roll_set.work_roll_diameters_m[]': ('Work-roll diameters', 'mm'),
             'roll_set.backup_roll_diameters_m[]': ('Backup-roll diameters', 'mm')}

# the units a number may have been typed in, by the unit of the field: (label, SI per unit, offset)
SLIPS = {
    'um': (('mm', 1e-3, 0.0), ('m', 1.0, 0.0)),
    'mm': (('m', 1.0, 0.0),),
    'mm_dia': (('m', 0.5, 0.0),),
    'm_min': (('m/s', 1.0, 0.0),),
    'mpa': (('GPa', 1e9, 0.0), ('kPa', 1e3, 0.0), ('Pa', 1.0, 0.0)),
    'kn': (('MN', 1e6, 0.0), ('N', 1.0, 0.0)),
    'degc': (('K', 1.0, 0.0),),
    'ratio': (('%', 0.01, 0.0),),
    'percent': (('as a fraction', 1.0, 0.0),),
    'kn_mm': (('MN/mm', 1e9, 0.0), ('N/mm', 1e3, 0.0), ('N/m', 1.0, 0.0)),
    'n': (('kN', 1e3, 0.0),),
    'kg': (('t', 1e3, 0.0),),
    'gpa': (('MPa', 1e6, 0.0), ('Pa', 1.0, 0.0)),
    'kn_per_chock': (('N per chock', 1.0, 0.0),),
}


def bound_of(key):
    """The bound of a case key ("schedule[].exit_thickness_m"), or None."""
    return BY_KEY.get(key)


def outside(bound, si):
    """-1 below the bound, 1 above it, 0 inside. Zero and negative lengths, speeds, stresses and
    forces are not judged here (the engine says what they must be), except where the bound itself
    reaches below zero."""
    if si <= 0 <= bound.lo_si:
        return 0
    return (-1 if si < bound.lo_si - 1e-9 * abs(bound.lo_si) else
            1 if si > bound.hi_si * (1 + 1e-9) else 0)


def slip(bound, value, unit):
    """(label, SI value) of the first other unit in which the typed number is inside the bounds."""
    for label, factor, offset in SLIPS.get(unit, ()):
        si = value * factor + offset
        if (si > 0 or bound.lo_si < 0) and not outside(bound, si):
            return label, si
    return None


def values_at(case, key):
    """The numbers a case holds under a key; "[]" goes through a list."""
    here = [case]
    for part in key.split('.'):
        name, many = (part[:-2], True) if part.endswith('[]') else (part, False)
        here = [x.get(name) for x in here if isinstance(x, dict)]
        if many:
            here = [y for x in here if isinstance(x, list) for y in x]
    return [x for x in here if isinstance(x, (int, float)) and not isinstance(x, bool)]
