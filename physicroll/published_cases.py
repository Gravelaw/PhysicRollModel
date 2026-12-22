"""Published cases as data: measured passes and mill numbers (family N) and faults with a
confirmed cause (family F), from public papers, theses and trade pages about OTHER mills.

Data only. ``published_check`` runs the entered cases through the engine and writes
``docs/validation/published-cases.md``. Nothing here is read by the engine or the app, and nothing
in the engine was chosen from it.

Rules the data keep:

- every number is the source's, with where it was read (table, text, figure) and at what read
  level; a number computed from printed ones says so;
- whatever the source does not give and the engine needs is a named ``Assumption`` with its value,
  its two ends, why, and where it came from. They were fixed before the first run and are not
  changed to make a case pass. Two set-ups were completed after it, both said in the document: N-04
  is run as wide strip because the engine refuses the 25 mm of the test, and N-07 has a second
  comparison with the offset its authors print, beside the first. Later two sources were read
  again: N-05 was withdrawn, and N-02 got its strip width as an assumption in place of the 100 mm
  and the number of rolls, its force and torque were set to "not decisive", and the comparisons
  that need no width were added;
- a case is ``entered``, ``to_obtain`` (what is missing is named) or ``not_usable`` (why is named);
- a quantity on the warning list (``WARNED``) is never entered;
- an observation the source does not give stays unanswered; it is named in ``not_entered``.

Read levels: FT full text or the part named, read at first hand; EX extract; VP vendor or trade
page; ``note`` a research note of this repository, which read the source itself.
"""
from dataclasses import dataclass

ENTERED, TO_OBTAIN, NOT_USABLE = 'entered', 'to_obtain', 'not_usable'
STATUSES = (ENTERED, TO_OBTAIN, NOT_USABLE)
READ_LEVELS = ('FT', 'EX', 'VP', 'AB', 'note')
ORIGINS = ('source', 'research notes', 'tool default', 'our choice')
# stands in for a measurement uncertainty the source does not state: the agreement band of
# ``benchmarks`` (ratio 0.9 to 1.1)
BAND = 0.10
NOT_STATED = 'not stated by the source; the 10 % agreement band of the benchmarks stands in'


@dataclass(frozen=True)
class Assumption:
    key: str
    what: str
    value: float
    low: float
    high: float
    unit: str
    why: str
    origin: str


@dataclass(frozen=True)
class Quantity:
    key: str
    name: str
    unit: str            # as shown
    scale: float         # shown value = SI value * scale
    kind: str            # 'measured' or 'published model value'
    uncertainty: float   # relative
    uncertainty_words: str
    undecided: str = ''  # why the source itself leaves this comparison open, whatever the ratio
    side_by_side: tuple = ()   # (assumption key, ((value, words), ...)): readings shown together


@dataclass(frozen=True)
class Row:
    label: str
    series: str
    inputs: dict
    published: dict      # quantity key -> value in the shown unit


@dataclass(frozen=True)
class NumberCase:
    id: str
    title: str
    source_id: str       # the repository's id, '' when it has none
    reference: str
    read_level: str
    read_words: str
    status: str
    reason: str          # why entered / what is missing / why not usable
    metal: str
    where: str = ''
    quantities: tuple = ()
    rows: tuple = ()
    assumptions: tuple = ()
    not_entered: str = ''
    run_note: str = ''   # what the run does differently from the test, and why
    carry_over: bool = False


@dataclass(frozen=True)
class FaultRun:
    label: str
    kind: str
    observation: dict
    observed: str        # the same in words
    causes: tuple        # the tool's id(s) of the confirmed cause; () = no entry in the tool
    nearest: tuple = ()  # nearest entries when there is none
    not_entered: str = ''


@dataclass(frozen=True)
class FaultCase:
    id: str
    title: str
    source_id: str
    reference: str
    read_level: str
    read_words: str
    product: str
    metal: str
    cause: str
    confirmed: str
    grade: str           # A a change was made and it went; B measured; C stated
    fair: str
    mill: str            # 'foil_mill' or 'sheet_mill' of band_plain.presets()
    runs: tuple
    printed: tuple = ()  # (dotted case key, value, words) the source prints
    status: str = ENTERED
    carry_over: bool = False


# --------------------------------------------------------------------------- N-01
# AS-SUT89, Table 5.1c (thesis p. 134 ff., PDF page 149), read on the page image: smooth roll and
# strip (0.11 um), soft aluminium. entry mm, exit mm, roll speed m/s, temperature C, measured mean
# film at the bite entry um, the thesis's own theoretical film um. The rows the author rejected
# (marked * in the table) are left out.
_N01_ROWS = (
    (2.38, 2.08, 0.300, 21.8, 1.69, 1.47), (2.38, 2.10, 0.920, 21.8, 3.65, 3.56),
    (2.40, 2.09, 0.540, 21.8, 2.77, 2.37), (2.38, 2.10, 0.070, 21.8, 0.48, 0.38),
    (2.39, 2.36, 0.503, 17.6, 5.62, 6.52), (2.38, 2.35, 0.252, 17.6, 3.54, 4.06),
    (2.39, 2.35, 0.923, 17.6, 8.15, 9.22), (2.40, 2.36, 0.104, 17.6, 2.00, 1.89),
    (2.38, 2.34, 0.060, 17.6, 1.49, 1.09),
    (0.447, 0.429, 0.241, 19.2, 2.63, 4.67), (0.443, 0.423, 0.924, 19.2, 4.45, 9.22),
    (0.429, 0.385, 0.529, 17.8, 4.15, 6.10), (0.432, 0.392, 0.123, 17.8, 1.28, 2.08),
    (0.428, 0.390, 0.095, 17.8, 1.04, 1.57), (0.432, 0.370, 0.071, 17.8, 1.04, 1.3),
    (0.438, 0.385, 0.280, 17.8, 2.13, 4.19), (0.435, 0.360, 0.629, 19.0, 3.07, 5.47),
    (0.428, 0.355, 0.425, 19.0, 2.40, 4.14), (0.430, 0.365, 0.079, 19.0, 0.61, 1.01),
    (0.432, 0.375, 0.112, 19.0, 0.82, 1.49), (0.428, 0.375, 0.223, 19.0, 1.34, 2.81),
    (0.445, 0.390, 0.920, 17.8, 4.94, 9.02), (0.428, 0.350, 0.920, 19.0, 3.87, 6.75),
    (0.428, 0.350, 0.920, 19.0, 4.03, 6.39), (0.428, 0.368, 0.920, 19.0, 3.98, 7.00),
    (0.428, 0.368, 0.920, 19.0, 4.01, 7.30), (0.428, 0.370, 0.920, 19.0, 4.00, 7.96),
    (0.432, 0.385, 0.920, 19.0, 4.88, 8.22), (0.432, 0.375, 0.920, 19.0, 3.62, 7.28),
)

N01 = NumberCase(
    'N-01', 'Oil film at the roll-gap entry, soft aluminium, thick oil, laboratory mill',
    'AS-SUT89',
    'Sutcliffe M.P.F. (1989) Friction and lubrication in metal rolling, PhD thesis, University of '
    'Cambridge, https://www.repository.cam.ac.uk/handle/1810/244874',
    'FT', 'Tables 4.1 and 5.1c on the page images, sections 5.1 to 5.3 in the text layer', ENTERED,
    'every input of the film formula is printed', 'aluminium 1200',
    'Table 5.1c (film, gauges, speed, temperature); Table 4.1 (oil, roll)',
    (Quantity('film', 'mean oil film at the bite entry', 'µm', 1e6, 'measured', BAND,
              NOT_STATED + ' (two specimens rolled together differ by up to 4 % in the rows kept)'),
     Quantity('theory', "the same film by the thesis's own theory", 'µm', 1e6,
              'published model value', BAND, NOT_STATED)),
    tuple(Row(f'{h0:g} to {h1:g} mm, {u:g} m/s, {t:g} °C',
              'strip of 2.4 mm' if h0 > 1 else 'strip of 0.43 mm',
              {'entry_m': h0 / 1e3, 'exit_m': h1 / 1e3, 'roll_speed_m_s': u, 'temperature_c': t},
              {'film': hm, 'theory': th})
          for h0, h1, u, t, hm, th in _N01_ROWS),
    (Assumption('temperature_offset_k', 'oil temperature at the inlet minus the printed roll '
                'temperature', 0.0, -1.0, 1.0, 'K',
                'the table prints one temperature per row (rolls, contact thermocouple); the oil '
                'thins by 7.9 % per K', 'our choice'),
     Assumption('radius_ratio', 'arc radius over the roll radius', 1.0, 1.0, 1.1, '',
                'the thesis works with the round roll; flattening estimated below 10 %',
                'our choice'),
     Assumption('thermal', 'inlet heating factor of the tool (0 off, 1 on)', 0.0, 0.0, 1.0, '',
                "the tool's case default is off; the thesis finds its own factor mostly above 0.95",
                'tool default'),
     Assumption('yield_pa', 'plane-strain yield stress', 85e6, 76.5e6, 93.5e6, 'Pa',
                'printed as 1.15 times the 0.2 % proof stress; ±10 % because no scatter is given',
                'source')),
    'Tables 5.1a and 5.1b (rough roll or rough strip, lead): the tool\'s formula is for smooth '
    'surfaces. Eight rows of 5.1c with a second specimen: the ones marked * were rejected by the '
    'author.')

# --------------------------------------------------------------------------- N-02
# AS-LIU02, figures 5.12 and 5.13 (p. 137, 138): pressure through the roll bite for the two tests,
# read by us off the page images to within 20 MPa: (place from entry 0 to exit 1, MPa).
# "pin": the radial pin of the sensor roll; "theory": the author's calculation with the friction
# of the velocimeter.
_LUB_X = (0, 73, 125, 201, 253, 327, 376, 455, 502, 576, 630, 702, 755, 829, 881, 955, 1041, 1082)
_LUB_PIN = (228, 266, 274, 285, 294, 304, 308, 316, 325, 330, 332, 330, 340, 333, 326, 308, 273, 242)
_LUB_THEORY = (231, 248, 290, 301, 313, 319, 326, 337, 345, 355, 363, 371, 378, 390, 387, 373, 363,
               353)
_DRY_PIN = (261, 299, 303, 345, 348, 359, 355, 358, 366, 358, 353, 346, 339, 258)
_DRY_THEORY = (231, 285, 306, 328, 345, 361, 381, 402, 420, 444, 422, 398, 373, 357)
N02_CURVES = {
    ('lubricated', 'pin'): tuple((x / 1082, p) for x, p in zip(_LUB_X, _LUB_PIN)),
    ('lubricated', 'theory'): tuple((x / 1082, p) for x, p in zip(_LUB_X, _LUB_THEORY)),
    ('dry', 'pin'): tuple((i / 13, p) for i, p in enumerate(_DRY_PIN)),
    ('dry', 'theory'): tuple((i / 13, p) for i, p in enumerate(_DRY_THEORY)),
}
N02_RADIUS_M = 0.1125


def curve_mean(points):
    """Mean height of a curve given as (place, value), straight between the points."""
    return (sum((b[0] - a[0]) * (a[1] + b[1]) / 2 for a, b in zip(points, points[1:]))
            / (points[-1][0] - points[0][0]))


def _n02_row(label, series, h0, h1, friction, force_kn, torque_knm):
    pin, theory = (N02_CURVES[series, k] for k in ('pin', 'theory'))
    length = (N02_RADIUS_M * (h0 - h1) / 1e3) ** 0.5
    return Row(label, series, {'entry_m': h0 / 1e3, 'exit_m': h1 / 1e3, 'radius_m': N02_RADIUS_M,
                               'friction': friction},
               {'force': force_kn, 'torque': torque_knm, 'lever': torque_knm / (force_kn * length),
                'mean_pressure': curve_mean(pin), 'top_pressure': max(p for _, p in pin),
                'entry_pressure': pin[0][1], 'mean_pressure_theory': curve_mean(theory),
                'top_pressure_theory': max(p for _, p in theory)})


_N02_OPEN = 'the source does not fix the width or which load cell the table reports'
_N02_BOTH = ('strip_width_m', ((0.1, 'at 100 mm'), (0.05, 'at 50 mm')))
_N02_READ = ('pressures read off the page images to within 20 MPa (4 to 9 %), the error of the pin '
             'not stated; the 10 % agreement band of the benchmarks stands in')
N02 = NumberCase(
    'N-02', 'Roll force, torque and bite pressure at a measured friction, 5052-H34, two-high '
    'laboratory mill', 'AS-LIU02',
    'Liu Y.J. (2002) Friction at strip-roll interface in cold rolling, PhD thesis, University of '
    'Wollongong, https://ro.uow.edu.au/theses/1827',
    'FT', 'Tables 5.1 and 5.2 and figures 5.12 and 5.13 on the page images; the text on widths and '
    'load cells (sections 4.4, 4.5) by the notes', ENTERED,
    'gauges, speed, three measured frictions and the pressure through the bite are given; the '
    'printed force and torque are kept as an open comparison', 'aluminium 5052-H34',
    'Tables 5.1 and 5.2, p. 138; figures 5.12 and 5.13, p. 137 and 138; flow law eq. 5-3, p. 124',
    (Quantity('force', 'roll force', 'kN', 1e-3, 'measured', BAND, NOT_STATED, _N02_OPEN, _N02_BOTH),
     Quantity('torque', 'roll torque, both rolls', 'kN m', 1e-3, 'measured', BAND, NOT_STATED,
              _N02_OPEN, _N02_BOTH),
     Quantity('lever', 'torque over force times contact length (needs no width)', '', 1.0,
              'measured', BAND, NOT_STATED),
     Quantity('mean_pressure', 'mean pressure in the bite, by the pin', 'MPa', 1e-6, 'measured',
              BAND, _N02_READ),
     Quantity('top_pressure', 'highest pressure in the bite, by the pin', 'MPa', 1e-6, 'measured',
              BAND, _N02_READ),
     Quantity('entry_pressure', 'pressure at the bite entry, by the pin', 'MPa', 1e-6, 'measured',
              BAND, _N02_READ),
     Quantity('mean_pressure_theory', "mean pressure in the bite, the author's calculation", 'MPa',
              1e-6, 'published model value', BAND, _N02_READ),
     Quantity('top_pressure_theory', "highest pressure in the bite, the author's calculation", 'MPa',
              1e-6, 'published model value', BAND, _N02_READ)),
    (_n02_row('lubricated, 3.080 to 2.172 mm', 'lubricated', 3.080, 2.172,
              (0.0658, 0.0725, 0.0808), 179.00, 1.492),
     _n02_row('dry, 3.094 to 2.546 mm', 'dry', 3.094, 2.546,
              (0.1027, 0.114, 0.1314), 160.00, 1.232)),
    (Assumption('strip_width_m', 'width of strip the printed force and torque belong to', 0.1, 0.05,
                0.1, 'm', 'not printed for these tests: 100 mm is the general description of the '
                "specimens, about 50 mm is inferred from the thesis's own pressure curves",
                'research notes'),
     Assumption('friction_choice', 'which of the three measured frictions (0 roll marks, 1 '
                'velocimeter, 2 sensor roll)', 1.0, 0.0, 2.0, '',
                'the thesis measured friction three ways', 'source'),
     Assumption('flow_factor', 'flow stress over the printed law', 1.0, 0.95, 1.05, '',
                'the author took the law from an earlier paper, not from this strip', 'our choice'),
     Assumption('roll_modulus_pa', 'Young modulus of the rolls', 210e9, 200e9, 220e9, 'Pa',
                'steel rolls, constants not found', 'research notes')),
    'The speed series of 6060-T5: the exit gauge per test is not printed.',
    'The model is worked out per metre of width and scaled, because it refuses a 50 mm strip of this '
    'gauge (it asks for at least 20 gauges). "At 50 mm" is also what a 100 mm strip gives if the '
    'table reports one of the two load cells and the torque of one roll: the numbers cannot tell the '
    'two apart. Force and torque read "not decisive" because of the source, whatever their ratios. '
    'The torque over force times contact length is the same on either reading; the contact length is '
    'that of a round roll, for the table and for the model.')

# --------------------------------------------------------------------------- N-04
_N04_N, _N04_R = (23.4, 62.35, 101.3), (20.0, 40.0, 60.0)


def n04_force_n_per_mm(n, r):
    """Printed regression eq. 3 of AS-SKL18: force per width, n rpm, r reduction in %."""
    return 2355.81 + 0.083 * n + 6.093 * r + 0.046 * n * n + 1.285 * r * r - 0.342 * n * r


def n04_torque_nm_per_mm(n, r):
    """Printed regression eq. 4 of AS-SKL18: torque of both rolls per width."""
    return (5.85 - 0.00285 * n + 0.16 * r + 2.607e-5 * n * n + 0.0078 * r * r
            - 7.974e-4 * n * r)


N04 = NumberCase(
    'N-04', 'Torque at the friction that gives the measured force, 6061-T6, thin oil, three speeds',
    'AS-SKL18',
    'Szűcs M., Krállics G., Lenard J. (2018) A comparative evaluation of predictive models of the '
    'flat rolling process, Period. Polytech. Mech. Eng. 62(2):165-172, '
    'https://doi.org/10.3311/PPme.11847',
    'FT', 'text, equations 3 and 4 and the flow law', ENTERED,
    'force, torque and flow law printed; friction is worked out from the force and the torque is '
    'then compared', 'aluminium 6061-T6',
    'equations 3 and 4 (surfaces fitted by the authors to their tests, R² 0.985 and 0.995), p. 167',
    (Quantity('torque', 'torque of both rolls per width', 'N m/mm', 1e-3, 'measured', 0.05,
              'the printed surface goes through eight tests; ±5 % proposed by the notes'),),
    tuple(Row(f'{r:g} % reduction, {n:g} rpm ({n * 0.15 * 3.141592653589793 / 60:.2f} m/s)',
              f'{r:g} % reduction',
              {'entry_m': 1.6e-3, 'exit_m': 1.6e-3 * (1 - r / 100), 'width_m': 1.0,
               'radius_m': 0.075, 'force_n_per_m': n04_force_n_per_mm(n, r) * 1e3},
              {'torque': n04_torque_nm_per_mm(n, r)}) for r in _N04_R for n in _N04_N),
    (Assumption('force_factor', 'force over the printed surface', 1.0, 0.95, 1.05, '',
                'the friction comes from this force; the surface is a fit', 'research notes'),
     Assumption('spread', 'widening of the 25 mm strip in the pass', 0.0, 0.0, 0.05, '',
                'narrow strip, widening not reported', 'our choice'),
     Assumption('flow_factor', 'flow stress over the printed law', 1.0, 0.95, 1.05, '',
                'compression test of the same alloy, no scatter given', 'our choice'),
     Assumption('roll_modulus_pa', 'Young modulus of the rolls', 210e9, 200e9, 220e9, 'Pa',
                "the authors' own model value", 'source')),
    'Friction: the paper prints no measured curve, so force alone tests nothing here.',
    'The roll-gap model refuses the real width (25 mm is 15.6 gauges; it asks for at least 20). The '
    'row is run per metre of width, as wide strip.')

# --------------------------------------------------------------------------- N-05
# Tables 2 and 3 of the paper (mass in a line: upper housing, backup roll, work roll, work roll,
# backup roll, lower housing; a spring at each end and between) and its Table 4. Kept so that the
# finding can be worked out again (``published_check.chain_modes``); nothing is compared with it.
N05_MASSES_KG = (159.8e3, 93.6e3, 9.8e3, 9.8e3, 93.6e3, 56.8e3)
N05_STIFFNESSES_N_M = (8.91e10, 5.36e10, 8.59e10, 5.13e10, 8.59e10, 6.76e10, 12.66e10)
N05_PRINTED_HZ = (73.9, 285.8, 372.3, 556.7, 624.6, 714.7)

N05 = NumberCase(
    'N-05', 'Vibration frequency of an 1850 mm four-high aluminium cold mill', '',
    'Wang Q., Zhang Q., Cui M., Wang H. (2021) dynamic characteristics and mechanism of a 1850 '
    'four-high aluminium strip cold mill (in Chinese), J. Vibration, Measurement & Diagnosis '
    '41(5), https://zdcs.nuaa.edu.cn/zdcsyzd/article/pdf/202105023',
    'FT', 'Tables 1 to 5 and sections 1 to 3 in the text layer', NOT_USABLE,
    'the source is inconsistent with itself: its tables do not give its own frequencies. Its printed '
    'masses and stiffnesses, six masses in a line, give 86.9, 132.8, 182.0, 306.3, 497.1 and '
    '706.0 Hz; it prints 73.9, 285.8, 372.3, 556.7, 624.6 and 714.7 Hz. The same calculation gives '
    'the six printed frequencies of a second paper (2006, a 2030 mm mill). So the stand model of the '
    'tool is not checked by any case here. The measured 290 Hz stays as an observation in F-03',
    'aluminium 3A21, 5B05')

# --------------------------------------------------------------------------- N-06
_N06_P = (0.5, 1.0, 2.0, 3.0, 3.8)


def n06_modulus_mpa(gauge_um, p):
    """Table 1 of the ICAA16 paper: radial modulus of the stack in MPa at a pressure in MPa."""
    if gauge_um == 10:
        return 68.66 * (p + 1.012) if p > 1.0 else 140.0
    if gauge_um == 35:
        return 259.3 * (p - 0.346) if p > 1.0 else 170.0
    raise ValueError('the table has 10 and 35 um')


N06 = NumberCase(
    'N-06', 'Stiffness of a stack of 8011 foil, 10 µm and 35 µm', '',
    'Materna A., Ondráček J., Karlík M., Cieslar M. (2018) A numerical investigation of the effect '
    'of aluminum sheet thickness on wound roll stresses, 16th Int. Aluminum Alloys Conference, '
    'ISBN 978-1-926872-41-4',
    'FT', 'whole paper; Table 1 checked, its operators are as the notes placed them', ENTERED,
    'the law is printed for two gauges the tool has no law for', 'aluminium 8011',
    'Table 1 (laws fitted by the authors to stack compression tests)',
    (Quantity('modulus', 'radial stack modulus', 'MPa', 1e-6, 'measured', BAND, NOT_STATED),),
    tuple(Row(f'{g} µm at {p:g} MPa', f'{g} µm foil', {'gauge_m': g * 1e-6, 'pressure_pa': p * 1e6},
              {'modulus': n06_modulus_mpa(g, p)}) for g in (10, 35) for p in _N06_P),
    (Assumption('thick_stack', "which fit of the tool's 13 µm source (0 the 5.7 mm stack the tool "
                'uses, 1 the 54 mm stack)', 0.0, 0.0, 1.0, '',
                'the same source gives a softer law for its thicker stack; the stack height of '
                'this paper is not given', 'tool default'),),
    'The winding stresses of the paper: curves only, and computed, not measured.')

# --------------------------------------------------------------------------- N-07
_N07_SCREW = (1.24, 1.1625, 1.085, 1.0075, 0.934, 0.8525, 0.775, 0.6975, 0.62, 0.5425, 0.465,
              0.3875)
_N07_GAUGE = (1.36, 1.31, 1.27, 1.24, 1.20, 1.15, 1.12, 1.07, 1.03, 0.99, 0.95, 0.91)
_N07_FORCE = (16, 23, 32, 41, 49, 58, 71, 81, 93, 105, 120, 136)
_N07_UNC = ('not stated: gauge printed to 0.01 mm, the four dry runs differ by up to 0.05 mm; the '
            '10 % agreement band of the benchmarks stands in')
# appendix 2: rolls pressed together without strip, screw travel mm and total force kN
N07_PRESSED = ((0.0, 0.0), (0.1, 16.3), (0.2, 38.0), (0.3, 62.7), (0.4, 92.1), (0.5, 125.3),
               (0.6, 161.7), (0.7, 200.2), (0.8, 240.9), (0.9, 284.5), (1.0, 330.7),
               (1.1, 380.6), (1.2, 433.5))

N07 = NumberCase(
    'N-07', 'Stretch of a four-high pilot mill under load', 'BM-DALARNA-2011',
    'Eriksson G., Waltersson E. (2011) Undersökning av steady state valsning och utvärdering av '
    'valskraft och friktion vid kallvalsning av aluminium (in Swedish), degree project, Högskolan '
    'Dalarna, https://du.diva-portal.org/smash/get/diva2:519236/FULLTEXT01',
    'FT', 'section 4.3, appendices 1, 2, 3 and 6', ENTERED,
    'set gap, exit gauge and force are printed for each step', 'aluminium, clad strip 1.55 mm',
    'appendix 6 (dry run 4: screw position, exit gauge, force); appendix 2 (rolls pressed together)',
    (Quantity('stretch', 'exit gauge above the set gap, against force / modulus', 'mm', 1e3,
              'measured', BAND, _N07_UNC),
     Quantity('stretch_offset', "the same, with the authors' 0.2 mm added (they write exit gauge = "
              '0.2 mm + screw position + force / modulus)', 'mm', 1e3, 'measured', BAND, _N07_UNC)),
    tuple(Row(f'{f} kN', 'dry run 4', {'force_n': f * 1e3, 'offset_m': 0.2e-3},
              {'stretch': round(h - s, 4), 'stretch_offset': round(h - s, 4)})
          for s, h, f in zip(_N07_SCREW, _N07_GAUGE, _N07_FORCE)),
    (Assumption('mill_modulus_n_m', 'the one mill modulus the tool takes', 417e6, 417e6, 529e6,
                'N/m', 'the authors read 417 kN/mm off their curve (printed as N/mm); its last '
                'step gives 529 kN/mm', 'source'),),
    'Forward slip of appendix 14 and the force against reduction (warning list: the strip width is '
    'not in the text).',
    'The gauge equations of the tool take changes only and have no offset; the first comparison is '
    'its straight line from zero, the second adds what the authors print.')


def _open(cid, title, source_id, reference, level, words, status, reason, metal, carry=False):
    return NumberCase(cid, title, source_id, reference, level, words, status, reason, metal,
                      carry_over=carry)


NUMBER_CASES = (
    N01, N02,
    _open('N-03', 'Force and torque of three passes, Al-Fe-Mn strip 6.8 to 2.74 mm',
          'BM-SZUCS-2020-028', 'Szűcs M. et al. (2020) Materials Science and Engineering (Miskolc) '
          '45(1):271-283, https://doi.org/10.32974/mse.2020.028', 'FT',
          'text and tables by the notes; the file was refused to us', TO_OBTAIN,
          'a friction measured on its own (the 0.2 was worked out from the same force and torque), '
          'the strain the hot-rolled strip already had, and the reference rate of the flow law',
          'aluminium'),
    N04, N05, N06, N07,
    _open('N-08', 'Force of three industrial passes, AA3102 6 to 1.1 mm', 'BM-YANG-2012',
          'Yang et al. (2012) Advances in Tribology 734510, https://doi.org/10.1155/2012/734510',
          'note', 'an earlier audit of the repository; the publisher refused the file to us',
          TO_OBTAIN, 'the roll diameter, and speed and tension per pass (given as ranges)',
          'aluminium'),
    _open('N-09', 'Friction against an oil-film number, aluminium sheet', 'AS-MIZ68',
          'Mizuno T., Matsubara K., Kimura H. (1968) J. Japan Soc. Mech. Eng. 71(595):1037-1044, '
          'https://doi.org/10.1299/jsmemag.71.595_1037', 'note', "the repository's note",
          TO_OBTAIN, 'the roughness as an rms value, the flow curve, and gauge and reduction per '
          'point', 'aluminium'),
    _open('N-10', 'Forward slip with kerosene at two speeds', 'AS-DOM82',
          'Domermuth D.H. (1982) MSc thesis, Virginia Polytechnic Institute, '
          'https://vtechworks.lib.vt.edu/items/413ecd17-a8aa-4585-ae84-c712194878e3', 'note',
          "the repository's note", TO_OBTAIN, 'a force, a torque or a friction beside the slip: '
          'with slip alone the friction can be set to give any answer', 'aluminium'),
    _open('N-11', 'Strip and roll temperature at five speeds, AW-1050', 'L2-STA23',
          'Stachowicz F. (2023) Acta Metallurgica Slovaca 29(4):206-209, '
          'https://doi.org/10.36547/ams.29.4.1954', 'EX', 'search extract, by the notes', TO_OBTAIN,
          'the reduction of the pass (the heat follows it one for one), and the temperatures from '
          'the figures themselves', 'aluminium'),
    _open('N-12', 'Raised coil edge against draft and winding tension', 'PG-LI19',
          'Li Z. (2019) https://doi.org/10.33142/aem.v1i5.1151', 'EX', 'search extract, by the notes',
          TO_OBTAIN, 'the thickness profile and edge flatness of the strip that was wound',
          'aluminium 1235'),
    _open('N-13', 'Strip temperature under a closed cooling zone', 'L2-YIN03',
          'registered record of the repository (band_thermal.CLOSED_ZONE_RECORD)', 'note',
          "the repository's note", TO_OBTAIN, 'which nozzle rows were closed, the roll diameter and '
          'the tensions', 'aluminium 3A21'),
    _open('C-1', 'Force drop once per backup-roll turn', '',
          'Widmaier T. et al. (2007) Proc. Estonian Acad. Sci. Eng. 13(2):168-179, '
          'https://doi.org/10.3176/eng.2007.2.09', 'EX', 'extract of the text, by the notes',
          NOT_USABLE, 'steel on a hot mill: the size does not carry over (used as fault case F-14)',
          'steel', True),
    _open('C-2', 'Fast vibration with a printed mark spacing', 'LC13',
          'Kim Y. et al. (2012) ISIJ Int. 52:2042, https://doi.org/10.2355/isijinternational.52.2042',
          'EX', 'extract, by the notes', NOT_USABLE,
          'a six-high steel mill the stand model does not describe; the authors call the 12 mm marks '
          '"very indistinct" and confirm no cause', 'steel', True),
)

# (case or source, quantity key as it would be entered, why) - never entered
WARNED = (
    ('N-05', 'force', 'Roll force of the 1850 mm mill paper: three to four times what such a pass '
     'needs; the unit or the quantity is not what it seems.'),
    ('N-07', 'forward_slip', 'Forward slip of the pilot-mill thesis: 22.6 to 70 %, while the logged '
     'strip speed is below the roll speed.'),
    ('N-07', 'force', 'Roll force of the same thesis: the strip width is not in the text, and the '
     'force follows it one for one.'),
    ('N-11', 'temperature', 'Strip temperatures: no reduction, and two figures of the same data '
     'disagree by 1 to 2 °C.'),
    ('N-08', 'force', 'Industrial passes of AA3102: tensions and speeds as ranges, no roll diameter.'),
    ('C-2', 'pitch', 'Mark spacing of the six-high steel mill: "very indistinct", no cause '
     'confirmed.'),
    ('AS-SZU20', 'force', 'AA5754 at two speeds: force and torque only in figures with doubtful '
     'units; the gauge rows are not tied to the speeds.'),
    ('PK-S16, L2-EP152 and other patent and thesis foil forces', 'force', 'Targets or single values '
     'without roll diameter or width: right as bounds, wrong as comparisons.'),
    ('PLOS ONE 0259810', 'thickness', 'Eccentricity compensation on a 300/600 mm mill: no roll '
     'run-out and no force.'),
    ('6063 flat bars (2018)', 'forward_slip', 'Computed from textbook formulas, not measured; bars, '
     'not strip.'),
    ('AA1100 pieces of 12.6 mm (2011)', 'force', 'Bar-like pieces, not strip.'),
    ('PG-KROT', 'pitch', 'Five-stand steel mill: properties over many events, not one diagnosed '
     'case.'),
    ('a consultancy note on roll-mark spacing (2026)', 'pitch', 'A how-to with a made-up example.'),
    ('OD-D1', 'force', 'Open data set of aluminium cold rolling: no units, gauge, alloy or roll '
     'sizes.'),
)

# --------------------------------------------------------------------------- family F
_VIB = ('https://www.vibremo.com/post/marked-rolls-in-cold-rolling-mill and its two follow-up pages '
        '(2024-12 to 2025-04)')
_PKS16 = ('Mansell M. (2007) PhD thesis, University of Technology Sydney, '
          'http://hdl.handle.net/10453/44028')
_ACROSS = {'orientation': 'transverse'}

FAULT_CASES = (
    FaultCase(
        'F-01', 'Chatter marks, six-high mill: rolls marked in the roll grinder', 'PG-VIB', _VIB,
        'VP', 'all three pages, by the notes', 'aluminium strip, six-high cold mill', 'aluminium',
        'intermediate rolls already marked by vibration in the roll grinder',
        'flat steady rests in place of curved ones: rolls ground afterwards showed no marks', 'A',
        'fair as a story; no number is published (no spacing, frequency or roll size)', 'sheet_mill',
        (FaultRun('', 'bands', dict(_ACROSS, disappears_after_backup_roll_change=False),
                  'marks across the strip; back from the first coil after a change of all rolls',
                  (), ('work_roll_borne_marks', 'backup_roll_borne_marks'),
                  'spacing, faces and frequency are not given'),)),
    FaultCase(
        'F-02', 'Marks across the strip, cluster mill: worn side support rolls', '',
        'Papini S., Valigi M.C. (2016) Diagnostyka 17(4), and companion paper, '
        'https://bibliotekanauki.pl/articles/329438.pdf', 'EX', 'both papers, by the notes',
        'metal strip, S6-high cluster mill', 'not stated', 'worn (faceted) side support rolls',
        'the marks went when the cassettes were replaced; the spectra show no peak afterwards', 'A',
        'fair for the rule "spacing fixed when the speed changes"; the mill type is outside the tool',
        'sheet_mill',
        (FaultRun('', 'bands', dict(_ACROSS, pitch_observations=[
            {'exit_speed_m_s': 40 / 60, 'pitch_m': 40 / 60 / 124.5},
            {'exit_speed_m_s': 80 / 60, 'pitch_m': 80 / 60 / 249.0}], measured_vibration_hz=124.5),
            'marks across the strip, 5.35 mm apart at 40 and at 80 m/min; 124.5 Hz at 40 m/min',
            (), ('backup_roll_borne_marks',), 'the spacing is computed from the two printed '
            'frequencies; the roll diameters are not given'),),
        (('pass.exit_speed_m_s', 40 / 60, 'strip speed 40 m/min'),)),
    FaultCase(
        'F-03', 'Vertical vibration of an aluminium four-high mill at 290 Hz', '', N05.reference,
        'FT', N05.read_words, '3A21 and 5B05 strip, 1680 mm, 1850 mm four-high cold mill',
        'aluminium', 'self-excited vibration of the work rolls, gap opening and closing',
        'the paper measures a peak at 290 Hz, reports it at every speed, and finds it stronger with '
        'speed and entry tension and weaker with oil. The match with a stand model '
        'that the paper also gives is not counted: that model '
        'does not follow from its own tables (N-05). No remedy was tried', 'B', 'fair', 'sheet_mill',
        (FaultRun('', 'bands', dict(_ACROSS, measured_vibration_hz=290.0, worse_at_higher_speed=True,
                                    worse_at_thinner_gauge=True, changes_with_tension=True),
                  'across the strip; 290 Hz at every speed; worse faster, thinner and with more '
                  'entry tension', ('third_octave_self_excited_chatter',), (),
                  'thickness variation is stated, not measured; no mark spacing is given; the printed '
                  'masses and stiffnesses of the stand are not used (N-05)'),),
        (('pass.entry_thickness_m', 1.76e-3, 'entry gauge 1.76 mm (Table 1, first row)'),
         ('pass.exit_thickness_m', 1.36e-3, 'exit gauge 1.36 mm'),
         ('pass.width_m', 1.68, 'width 1680 mm'),
         ('pass.exit_speed_m_s', 12.5, '750 m/min, the middle test speed'))),
    FaultCase(
        'F-04', 'Mill lines along the strip after going from narrow to wide', 'PK-S16', _PKS16,
        'note', "the repository's note", '1145 foil, foil mill', 'aluminium',
        'step left on the work roll at the edges of the narrower strip',
        'plant practice (roll change, wide-to-narrow order), no documented trial', 'C',
        'weak: the decisive answers are nearly the cause itself', 'foil_mill',
        (FaultRun('', 'bands', {'orientation': 'longitudinal', 'follows_previous_strip_edges': True,
                                'appeared_after_narrower_coil': True,
                                'positions_repeat_across_coils': True,
                                'disappears_after_work_roll_change': True},
                  'lines along the strip at fixed places, at the edges of the narrower strip; gone '
                  'after a roll change', ('roll_surface_band',), (),
                  'positions and widths are not given'),)),
    FaultCase(
        'F-05', 'Herringbone when the oil runs warm', 'PK-S16', _PKS16, 'note',
        "the repository's note", '1145 foil, foil mill', 'aluminium',
        'oil too warm for its film strength',
        'the plant\'s temperature window (38 to 42 °C), which moved when the additive was raised',
        'C', 'partly: the plant\'s main clue, oil temperature, is not a question of the tool',
        'foil_mill',
        (FaultRun('', 'bands', {'orientation': 'chevron'}, 'herringbone marks',
                  ('herringbone_lubricant_film_breakdown',), (),
                  'the notes write "transverse, chevron": the tool has one field with one value for '
                  'it, chevron; oil temperature cannot be answered as an observation'),)),
    FaultCase(
        'F-06', 'Pinholes in battery pouch foil', 'TM-LB15',
        'Zhang K. et al. (2025) Coatings 15(4):472, https://doi.org/10.3390/coatings15040472', 'EX',
        'abstract, methods, sections 3.1 and 4.2, by the notes', '8021 foil, tens of µm', 'aluminium',
        'foreign particles: melt inclusions, filter aid, dust',
        'better melt filters, oil filter cloth and mill enclosure: 70 down to at most 1 per '
        '10⁴ m²', 'A', 'weak: the one answer, a particle at the hole, is nearly the cause',
        'foil_mill',
        (FaultRun('', 'holes', {'particle_at_hole': True}, 'holes with a particle at them',
                  ('inclusion',), (), 'hole size, gauge trend and doubling are not given'),)),
    FaultCase(
        'F-07', 'Pinholes, breaks and roll marks that followed the casting filter', 'PK-S16', _PKS16,
        'note', "the repository's note", '1145 foil, foil plant', 'aluminium',
        'inclusions in metal cast through a foam filter',
        'trial against deep-bed filtered metal: breaks halved, pinholes 170 to 50-60 per m², '
        'passes per roll change 11 to 28', 'A',
        'fair; one cause behind two kinds, a link the tool does not make', 'foil_mill',
        (FaultRun('holes', 'holes', {'follows_mother_coil': True},
                  'pinholes that follow the stock lot', ('inclusion',), (),
                  'a particle at each hole is not stated; "follows the coil" is not a question of '
                  'the holes kind, so it speaks for nothing'),
         FaultRun('roll marks', 'bands', dict(_ACROSS, disappears_after_work_roll_change=True),
                  'marks across the strip that go with a work-roll change',
                  ('work_roll_borne_marks',), (), 'the spacing is not given'))),
    FaultCase(
        'F-08', 'White stain at the strip side, one mill of three', 'PG-ALC26',
        'https://www.alcircle.com/blog/aluminium-coil-surface-defects-investigating-white-stain-'
        'formation-causes (2026-04)', 'VP', 'a page reader\'s summary, by the notes',
        'can sheet, cold mill', 'aluminium',
        'esters built up in the rolling oil after a filter part was removed and the distillation '
        'was reset', 'electron microscope and oil analysis; no result of the remedy in numbers', 'B',
        'fair: seen before the cause was known', 'sheet_mill',
        (FaultRun('', 'spots', {'spot_look': 'white_stain', 'faces': 'one',
                                'follows_mother_coil': False},
                  'white stain, mostly on the upper face, not tied to the stock',
                  ('oil_residue',), (),
                  '"only this mill" and "after the second pass" have no field; "after a change to '
                  'the oil system" can be ticked under "Before it started", which ranks no cause; '
                  'the place across the width has no number'),)),
    FaultCase(
        'F-09', 'Stains and tears in lanes 50 or 100 mm apart', 'PK-S16', _PKS16, 'note',
        "the repository's note", '6.5 µm foil, slitter', 'aluminium',
        'particles from fraying spacer rolls of a slitter', 'as told in the thesis', 'C',
        'fair for the spacing; the look of the spots is not stated, so both readings are run',
        'foil_mill',
        (FaultRun('read as pressed points', 'spots', {'spot_look': 'pressed_points',
                                                      'band_spacing_m': 0.05},
                  'spots in lanes 50 mm apart', (), ('machine_debris', 'rolled_in'),
                  'whether they wipe off is not given'),
         FaultRun('read as black spots', 'spots', {'spot_look': 'black_spots',
                                                   'band_spacing_m': 0.05},
                  'spots in lanes 50 mm apart', (), ('machine_debris', 'rolled_in'),
                  'whether they wipe off is not given'))),
    FaultCase(
        'F-10', 'Raised edge on coils of foil stock', 'PG-LI19',
        'Li Z. (2019) https://doi.org/10.33142/aem.v1i5.1151', 'EX',
        'sections 1 to 2.4 and both tables, by the notes', '1235 foil stock, 0.24 mm', 'aluminium',
        'first-pass draft too heavy; winding tension too high',
        'draft 2.0 / 1.8 / 1.6 mm gave 4.0 / 2.6 mm / none; tension 1300 / 1100 / 900 kg gave '
        '2 / 1.5 mm / none', 'A', 'fair', 'sheet_mill',
        (FaultRun('', 'edge', {'edge_fault_type': 'raised_edge', 'edge_trimmed_since_anneal': True,
                               'changes_with_tension': True},
                  'raised edge on the coil, trimmed strip, worse with more winding tension',
                  ('raised_edge',), (), 'one or both edges, and seen on the coil or only after '
                  'unwinding: the source gives both'),)),
    FaultCase(
        'F-11', 'Coil collapse on fibre cores: V-buckle and sag', 'SS-S51',
        'Becker B.J. (1997) Proc. Int. Conf. on Web Handling, '
        'https://hdl.handle.net/20.500.14446/321716', 'EX', 'text of the paper, by the notes',
        'coated can-end sheet, slitter', 'aluminium',
        'V-buckle: tension too high for the core; sag: tension and grip between the laps too low',
        'trials with stiffer cores and ironing rolls; collapse rate down by over 60 %', 'A',
        'fair; a plant-wide summary, not one event', 'sheet_mill',
        (FaultRun('V-buckle', 'coil', {'coil_look': 'v_or_bulge', 'damage_near_core': True},
                  'a sharp V at the bore', ('hoop_compression',), (),
                  'when it happens, and a stop before it, are not given'),
         FaultRun('sag', 'coil', {'coil_look': 'out_of_round', 'damage_near_core': True,
                                  'worse_at_higher_speed': True,
                                  'changes_with_ironing_roll_pressure': True},
                  'bore gone oval; worse at higher speed; the ironing roll helps', ('collapse',), (),
                  'when it happens is not given'))),
    FaultCase(
        'F-12', 'Wrinkles at the rewind of a foil cleaning line', 'TR-ZUO24',
        'Zuo X., Lv Z. (2024) Metals 14(9):1073, https://doi.org/10.3390/met14091073', 'EX',
        'abstract, problem, results and conclusions, by the notes', '4N6 foil, cleaning line',
        'aluminium', 'ironing-roll force and position, and winding tension',
        'mostly simulation, with some measurements at line stops', 'B',
        'fair but weak', 'foil_mill',
        (FaultRun('', 'wrinkle', {'fold_direction': 'along_strip',
                                  'changes_with_ironing_roll_pressure': True,
                                  'changes_with_tension': True},
                  'folds along the strip; they change with the ironing roll and with tension',
                  ('fine_wrinkles',), (), 'ironed bright, or only after annealing: not given'),)),
    FaultCase(
        'F-13', 'Regular thickness ripple: eccentric backup roll', '',
        'Yang K., Zheng G., Yang Z. (2023) https://pmc.ncbi.nlm.nih.gov/articles/PMC10458943/', 'EX',
        'section 5, by the notes', 'steel strip, six-high reversing mill', 'steel',
        'eccentric upper backup roll',
        'the ripple frequency equals the turning frequency of that roll at three speeds', 'B',
        'fair', 'sheet_mill',
        (FaultRun('', 'thickness', {'thickness_pattern': 'regular',
                                    'repeat_changes_through_coil': False},
                  'a regular repeat that does not change through the coil', ('roll_eccentricity',),
                  (), 'the entry gauge trace is not given'),), carry_over=True),
    FaultCase(
        'F-14', 'Force and thickness drop once per backup-roll turn', '',
        'Widmaier T. et al. (2007) Proc. Estonian Acad. Sci. Eng. 13(2):168-179, '
        'https://doi.org/10.3176/eng.2007.2.09', 'EX', 'text, by the notes',
        'steel strip, hot mill', 'steel', 'key groove of the backup-roll bearing sleeve',
        'a compensating grind removed the drop on one roll and cut it by 40 % on the other', 'A',
        'fair', 'sheet_mill',
        (FaultRun('', 'thickness', {'thickness_pattern': 'regular',
                                    'repeat_changes_through_coil': False},
                  'a regular repeat, once per roll turn', (), ('roll_eccentricity',),
                  'the entry gauge trace is not given'),), carry_over=True),
    FaultCase(
        'F-15', 'Dark streaks along tread plate from the rolling oil', 'PG-MAK',
        "Makhanya L., master's treatise, Nelson Mandela University, "
        'https://hdl.handle.net/10948/2015443', 'EX', 'abstract, problem, part of the results, by '
        'the notes', '3003 tread plate 7 to 1.47 mm (a pattern product the tool does not cover)',
        'aluminium', 'oil additive and viscosity outside a window',
        'mill trials; surface losses fell from 70 % to just below 5 %', 'A',
        'weak: only the streak look fits the tool', 'sheet_mill',
        (FaultRun('', 'bands', {'orientation': 'longitudinal'}, 'streaks along the strip',
                  ('heat_streak_or_film_variation',), (),
                  'the notes map no other field; the entry is the nearest one, it names the film but '
                  'not the additive'),)),
)

FAULTS_TO_OBTAIN = (
    ('Vines D. (PG-VIN), steel tandem mill chatter', 'bands', 'the open file holds page 1 only'),
    ('Vaidya et al. 2021 (LC15), aluminium tandem mill chatter', 'bands', 'abstract only'),
    ('Zhong and Yang 1986 (L2-ZHO86), 600 Hz marks from the electrical supply, aluminium mill',
     'bands', 'abstract only'),
    ('Xiang 2003 (L2-XIA03), vibration marks on aluminium foil', 'bands', 'abstract only'),
    ('Cao 2006 (PG-CAO06), herringbone in foil rolling', 'bands', 'abstract only'),
    ('Williams 1992, annealing of coiled light-gauge foil (thesis, UNSW)', 'after the anneal',
     'record only; open, worth reading first'),
    ('Gao et al. 2012, dirty surface of untrimmed foil', 'spots', 'abstract only'),
    ('Zhang 2008, Wang 2005, Wang 2003, oil stain and sticking', 'after the anneal',
     'abstracts only'),
    ('Keleş and Dündar 2007, quality problems of foil', 'several', 'behind a paywall'),
    ('Yang and Li 2025 (PG-YANG25), Wu et al. 2023 (PG-WU23), edge cracks', 'edge',
     'extracts only'),
    ('Lorenzino and Casanovas 2007 (PG-LOR07), a foil defect manual', 'several',
     'in Spanish; one chapter read by the repository\'s note'),
)

NO_ENTRY_CAUSES = (
    'A roll other than work or backup roll that carries the marks (F-01, F-02). Outside the '
    'four-high mill the tool describes.',
    '"Only this mill" as a question for any kind of fault (F-08). A change to the oil, the filter '
    'or the stock can be ticked under "Before it started", which ranks no cause (F-06, F-07, F-08).',
    'Lanes whose spacing across the strip equals the spacing of a machine part (F-09).',
    'Oil temperature as an observation for herringbone and for punctures (F-05); it is asked for '
    'bright spots only.',
    'The backup-roll bearing sleeve as a source once per turn that regrinding does not cure (F-14).',
    'Vibration forced by the electrical supply (to obtain: L2-ZHO86).',
)

NOT_TESTED = (
    'A pass at foil gauge with force, width, roll diameter, tensions and friction together, or a '
    'measured forward slip at foil gauge.',
    'Flatness measured together with the settings that produced it.',
    'Thermal crown measured on an aluminium cold or foil mill.',
    'The speed at which chatter starts on an aluminium mill, with the pass inputs.',
    'The vibration frequencies of a stand against its own masses and stiffnesses: the one aluminium '
    'case (N-05) is withdrawn.',
    'Winding stress or pressure between laps measured in an aluminium coil.',
    'Residual oil on the strip, and oil film at foil speed in a kerosene-type oil.',
    'Exit gauge response on a production mill.',
    'Strip temperature with complete settings.',
    'Scratches, and the matt side of doubled foil: no confirmed case.',
    'Faults after the anneal (stain, poor wetting, sticking): abstracts only.',
    'Edge cracks, and thickness faults on an aluminium mill.',
)

MARKS_PER_TURN = (
    ('1', 'one damaged place printing once per turn; a force drop once per turn from the bearing '
     'sleeve key (C-1); first-harmonic eccentricity (F-13)',
     'confirmed; the last two are force or thickness ripple, not visible marks'),
    ('2', 'a second harmonic of one backup roll in the thickness of a steel hot strip mill',
     'thickness ripple only'),
    ('3 to 11', 'nothing found, neither marks nor thickness', 'none'),
    ('about 36', 'a 140 mm spacing on a five-stand steel mill with backup rolls of about 1600 mm '
     '(PG-KROT)', 'worked out from two statements of the paper'),
    ('about 80 to 500', 'marks at 10 to 40 mm on backup rolls of 1.0 to 1.6 m',
     'worked out from published spacings and roll sizes'),
)


def number_case(cid):
    return next(c for c in NUMBER_CASES if c.id == cid)


def fault_case(cid):
    return next(c for c in FAULT_CASES if c.id == cid)


def validate():
    """Raise ValueError when a case breaks the rules of this module."""
    ids = [c.id for c in NUMBER_CASES + FAULT_CASES]
    if len(ids) != len(set(ids)):
        raise ValueError('case ids must be unique')
    warned = {(c, q) for c, q, _ in WARNED}
    for c in NUMBER_CASES:
        if c.status not in STATUSES or c.read_level not in READ_LEVELS or not (
                c.reference and c.read_words and c.reason):
            raise ValueError(f'{c.id}: status, read level, source and reason are required')
        if (c.status == ENTERED) != bool(c.rows and c.quantities and c.assumptions and c.where):
            raise ValueError(f'{c.id}: rows, quantities and assumptions go with "entered" only')
        for a in c.assumptions:
            if a.origin not in ORIGINS or not (a.what and a.why) or not (
                    min(a.low, a.high) <= a.value <= max(a.low, a.high) and a.low != a.high):
                raise ValueError(f'{c.id}: assumption {a.key} needs a range, a why and an origin')
        for q in c.quantities:
            if (c.id, q.key) in warned:
                raise ValueError(f'{c.id}: {q.key} is on the warning list')
            if not q.uncertainty > 0 or not q.uncertainty_words:
                raise ValueError(f'{c.id}: {q.key} needs an uncertainty')
        for r in c.rows:
            if set(r.published) != {q.key for q in c.quantities}:
                raise ValueError(f'{c.id}: row {r.label} does not match the quantities')
    for c in FAULT_CASES:
        if c.status != ENTERED or c.read_level not in READ_LEVELS or c.grade not in 'ABC' or not (
                c.reference and c.read_words and c.cause and c.confirmed and c.fair and c.runs):
            raise ValueError(f'{c.id}: incomplete')
        if c.carry_over != (c.metal == 'steel'):
            raise ValueError(f'{c.id}: steel cases are carry-overs')
        for r in c.runs:
            if not r.observation or bool(r.causes) == bool(r.nearest):
                raise ValueError(f'{c.id}: a run has its cause or, with no entry, the nearest ones')


validate()
