"""Plain-language layer of the PhysicRoll app (SPEC16 Part 1; standard library only).

Pure functions, no file or network I/O and no server. The band app (``physicroll.band_app``)
uses this module to (1) ask the questions of the guided form, (2) turn the answers into a
``physicroll.band_case.v2`` case for the engine (``physicroll.band_diagnosis``), and (3) turn
the engine's result into a JSON summary the page draws from. Nothing here adds physics: every
number in a summary is read from the engine result, and every word about a cause is written
from ``docs/band-diagnosis.md`` (sections 3.7, 6.2, 6.3) and the hypotheses' own mechanism
texts.

Status: the summaries describe a SCREENING result that has not been compared with plant data
(``SCREENING_RESULT_NOT_PLANT_VALIDATED``). A shortlist is a ranked tally of how well each
candidate fits what was entered; it never names a single cause.

Questions (``QUESTIONS``). One frozen ``Question`` per case-file key the form can set: every
one of the 31 ``observation`` keys of ``scenarios/band_diagnosis_template.json``, the four
optional history fields of issue 95 (``band_history.OBS_KEYS``, recorded only) and the
machine, pass and material keys of section 5.3 of the guide (``model_options.
bite_response_override`` excepted: it is a plant-model bite, not a value a person types).
Each question carries its plain wording, help text, answer kind, the dotted case key, the unit
shown in the form and its conversion to SI (``UNITS``). Enumerated answers use the engine's own
lists (``band_diagnosis.ORIENTATIONS``, ``FIRST_SEEN``, ``band_width.CONTINUITY``,
``APPEARANCES``, ...); the two the engine validates against literals only (``faces`` and the
bearing / grinder-mark roll) are typed here and checked by a test.

"Don't know / not checked" is the default for every question and is ``None`` in the answers:
- an observation, a known nozzle fault or another case-specific fact then becomes ``null`` (or
  an empty list), which the engine always scores ``NOT_OBSERVED`` and never against a cause;
- a mill, pass or material value then stays at the starting point's value and is recorded as
  ``preset`` (a required engine input cannot be null).
Every mill, pass and material value is recorded as ``measured``, ``estimated`` or ``preset``
(``value_origins``); the case's ``provenance`` and a ``notes`` line say which is which.

Positions across the width are entered in millimetres from the strip edge on the side where
the coolant header starts (nozzle 1); the engine works on the header's barrel coordinate
(0 = header start, the convention of the case template). The conversion uses the engine's own
convention for where the strip runs: centred on the barrel unless
``width_model.strip_centre_m`` says otherwise (``strip_edge_m``).

Trust level (``trust`` in a summary) — a RULE, not a statistic:
  start at FAIR, then apply every cap below; the level is the lowest cap reached.
  - LOW when the inputs are synthetic (flag ``SYNTHETIC_INPUTS``) or any "ask first" mill
    value is left at the typical (preset) value or the person did not mark the mill values as
    their own: a result built on preset mill values is never above LOW;
  - LOW when fewer than half of the "ask first" observations for the observed kind of band
    are answered, or when no orientation is recorded;
  - LOW when nothing leads (no ``CONSISTENT_LEADING`` hypothesis);
  - LOW when the case pass has no roll bite (``bite_error``) or its bite is not credible
    (``CASE_BITE_FORCE_OUTSIDE_REPORTED_RANGE_MODEL_NOT_CREDIBLE``) or any part of the
    screening failed (a flag ending in ``_FAILED``);
  - MODERATE when 50-79 % of the "ask first" observations are answered;
  - MODERATE when two or more causes tie for the lead, or the leader is less than 3 points
    ahead of the next cause of the same kind;
  - MODERATE for each of: ``EXPERIMENTAL_MATTRESS_FOIL_MODEL``, the extended-domain flags
    (``EXIT_GAUGE_BELOW_20_UM_EXTENDED_MATTRESS_DOMAIN``,
    ``REDUCTION_ABOVE_50_PERCENT_EXTENDED_BITE_DOMAIN``),
    ``CLOSED_GAP_ROLLING_LIKELY_ROLL_KISSING_NOT_MODELLED``, ``MATERIAL_NOT_STATED_...``,
    (``USER_SUPPLIED_INPUTS_NOT_VERIFIED`` is not a cap: the engine sets it for every case
    marked as the person's own values).
  The level is never "high": nothing in the tool has been compared with plant data.

NOT done here: any physics, any re-scoring, any plant validation. The engine owns all of it.
"""
from dataclasses import dataclass, field
import copy
import decimal
import json
import math
import re
import types

from . import band_diagnosis as bd
from . import band_faults as bfault
from . import band_history as bhist
from . import benchmarks as bbench
from . import bite_tribology as bt
from . import band_process as bproc
from . import band_signatures as bsig
from . import band_products as bprod
from . import band_sensors as bsensors
from . import band_survey as bsurvey
from . import band_thermal as bthermal
from . import band_width as bw
from . import between_passes as bpw
from . import break_indicators as brk
from . import coil_course as ccourse
from . import mill_limits as mlim
from . import output_energy as outen
from . import band_roll_stack as brs
from . import spray_rows as bsr
from . import recipe_record as rrec
from . import recipe_rules as rrules
from . import recipe_search as rsearch
from . import reject_register as rreg
from . import roll_thermal as rt
from . import band_report as breport
from . import thin_gauge as tg
from . import wound_roll as wr
from . import setup_check as scheck
from . import setup_sensitivity as ssens
from . import setup_targets as stg

SCHEMA = 'physicroll.band_plain.v1'
# SPEC28 package 3, the version rule of the plain summary (written also in each
# ``physicroll/_resources/schemas/band-app-*-v1.schema.json``): adding a key raises
# SCHEMA_REVISION by one and keeps SCHEMA; removing, renaming or retyping a key makes a new name
# (``...v2``), which the page must be taught before this layer writes it. A summary stored
# without ``schema_revision`` (made before the key existed) is revision 1. The page reads the
# names and revisions it knows (``01_core.js``, ``SUMMARY_READS``) and offers the report and the
# files of any other summary (L-APP-21).
# Revision 2 (SPEC28 package 8): typed values, ids and complete chart descriptions, added keys
# only (``TYPED_KEYS``); every key of revision 1 keeps its name, type and value.
# Revision 3 (SPEC28 package 9): ``room_share`` in the numbers of "How far each setting can go"
# (a direction's room as a share of the range searched; a setting's smallest), for its sort, and
# ``friction_ends`` of "The recipe, state by state", for its friction-end switch.
# Revision 4 (SPEC28 package 10): ``chart_points`` of the two tail tables of "Along the coil"
# (``chart_ids`` by friction end and ``x`` per row: the point of the tail chart each row is), so
# a row and its chart point mark each other; in the chart descriptions, zoom_hint, the crown
# chart's zoom_presets, a phase's tip, toggle_with and key_notes.
# Revision 5 (SPEC29 packages 18 and 19): ``spray_bands`` (top level, both ways in); in the
# set-up view ``thin`` and ``noise`` on each row, ``thin_apart`` and ``noise_apart`` on each pass,
# ``doubled_part``; in the recipe view ``doubled_row`` and ``pinholes``. A stored summary of an
# older revision lacks them and opens as before.
# Revision 6 (SPEC30 package 10): ``roll_set_view`` (top level, the cause-finding path); on a
# cause ``roll_lines``, on an evidence item ``roll_used``, ``roll_used_words``, ``per_roll`` and
# ``per_roll_words`` (only where a mark rule names the roll it used); in the roll-stack view
# ``flat_rolls`` (line, tip) and ``ground_camber`` (and ``flat_rolls`` on its card); in the
# set-up view ``flat_rolls`` and ``camber_basis`` on a row that read a roll stack made with flat
# rolls. ``roll_set_view`` carries ``cause_lines`` and ``card_lines``.
# Revision 7 (SPEC30 package 11): ``between_passes_view`` (top level, the set-up path); in the
# set-up view ``with_waits`` on a row read after the waits entered; in the along-coil view the
# line ``idle_rolls`` and ``recipe_states.waits_line``.
# Revision 8 (SPEC30 package 12): in the set-up view ``one_sided`` (the one-sided part under the
# table: per pass a line and its tooltip, or one line for a symmetric entered header; null
# otherwise) and ``off_centre`` on a thickness row of a strip off the barrel centre.
# Revision 9 (issue 95): ``history_view`` (top level, the cause-finding path; null when nothing
# was ticked or answered yes under "What changed before it started") and ``from_history`` on an
# item of ``next_checks`` that is the separating check of a change named there.
# Revision 10 (issue 95, rank 2): a summary of holes or edge faults (``fault_summary``) carries
# ``fault_kind``, ``fault_kind_words`` and ``fault_view`` (the rule rows; ranks 6 and 8: more kinds
# in the same shape, so the revision stays) and none of the band
# views; a band summary is as before.
SCHEMA_REVISION = 10
STATUS = bd.STATUS
ORIGINS = ('measured', 'estimated', 'preset')
STEPS = (('see', 'What do you see?'), ('rolling', 'What are you rolling?'),
         ('mill', 'Your mill'))
# 'ticks' (issue 95): several of the listed answers may be ticked; the answer is the list of
# the ticked values in the listed order (None, never [], when nothing is ticked)
KINDS = ('choice', 'yesno', 'number', 'positions', 'list', 'numbers', 'text', 'nozzles', 'ticks')
UNKNOWN_RULES = ('null', 'empty', 'preset')
FAMILIES = ('lengthwise', 'transverse', 'foil', 'both')
WEAK_NOZZLE_LEVEL = 0.5     # analyst choice for the page's "weak" nozzle (demos use 0.45)
# Issue 93: the check's bounds of a spray header. The engine has no smallest nozzle spacing and
# no largest nozzle count; the coverage screen's time grows with the square of the count (each
# of its zones counts every nozzle), so a spacing of a fraction of a millimetre never returned.
# Real headers space their nozzles tens of millimetres apart (26 to 52 mm in this repository's
# data); 2.5 m of barrel at 5 mm is 500 nozzles.
MIN_NOZZLE_SPACING_M = 0.005    # analyst choice (issue 93): the smallest nozzle spacing checked
MAX_NOZZLE_COUNT = 1000         # analyst choice (issue 93): the most nozzles of one header
NOTE_PREFIX = 'Band app: '
ORIGIN_NOTE = NOTE_PREFIX + 'value origins'

# ============================================================================= units
# id -> (label, multiply, divide, offset): SI = value * multiply / divide + offset. Exact powers
# of ten are divided (correctly rounded), so 18 um -> 18 / 1e6 gives the same double as 1.8e-05.
UNITS = {
    'um': ('µm', 1.0, 1e6, 0.0), 'mm': ('mm', 1.0, 1e3, 0.0),
    'mm_dia': ('mm', 1.0, 2e3, 0.0),           # a diameter shown, a radius stored
    'm': ('m', 1.0, 1.0, 0.0), 'm_min': ('m/min', 1.0, 60.0, 0.0),
    'mm_s': ('mm/s', 1.0, 1e3, 0.0),
    'mpa': ('MPa', 1e6, 1.0, 0.0), 'gpa': ('GPa', 1e9, 1.0, 0.0),
    'degc': ('°C', 1.0, 1.0, 273.15), 'kelvin': ('K', 1.0, 1.0, 0.0),
    's': ('s', 1.0, 1.0, 0.0), 'hz': ('Hz', 1.0, 1.0, 0.0), 'kg': ('kg', 1.0, 1.0, 0.0),
    'kn_mm': ('kN/mm', 1e6, 1.0, 0.0), 'deg': ('°', math.pi, 180.0, 0.0),
    'mpa_s': ('mPa·s', 1.0, 1e3, 0.0), 'per_gpa': ('1/GPa', 1.0, 1e9, 0.0),
    'per_k': ('1/K', 1.0, 1.0, 0.0), 'um_per_mk': ('µm/(m·K)', 1.0, 1e6, 0.0),
    'w_m2k': ('W/(m²·K)', 1.0, 1.0, 0.0), 'w_mk': ('W/(m·K)', 1.0, 1.0, 0.0),
    'kg_m3': ('kg/m³', 1.0, 1.0, 0.0), 'j_kgk': ('J/(kg·K)', 1.0, 1.0, 0.0),
    'kg_m2': ('kg·m²', 1.0, 1.0, 0.0), 'knm_rad': ('kN·m/rad', 1e3, 1.0, 0.0),
    'percent': ('%', 1.0, 100.0, 0.0), 'ratio': ('', 1.0, 1.0, 0.0),
    'count': ('', 1.0, 1.0, 0.0), 'nozzle_no': ('', 1.0, 1.0, -1.0),
    'kw_m': ('kW/m', 1e3, 1.0, 0.0), 'n_m_pa': ('m', 1.0, 1.0, 0.0),
    'pos_mm': ('mm from the strip edge', 1.0, 1e3, 0.0),
    'i_units': ('I-units', 1.0, 1.0, 0.0), 'ms': ('ms', 1.0, 1e3, 0.0),
    'um_radius': ('µm on radius', 1.0, 1e6, 0.0),
    'kn': ('kN', 1e3, 1.0, 0.0), 'knm': ('kN·m', 1e3, 1.0, 0.0),
    'percent_per_k': ('% per K', 1.0, 100.0, 0.0), 'per_s': ('1/s', 1.0, 1.0, 0.0),
    'r_min': ('r/min', 1.0, 60.0, 0.0),
    'l_min': ('l/min', 1.0, 6e4, 0.0), 'mm_per_m': ('mm/m', 1.0, 1e3, 0.0),
    'kn_per_m': ('kN/m', 1e3, 1.0, 0.0), 'w_m2k': ('W/(m²·K)', 1.0, 1.0, 0.0),
    'w_mk': ('W/(m·K)', 1.0, 1.0, 0.0), 'kg_m2': ('kg·m²', 1.0, 1.0, 0.0),
    'm_s2': ('m/s²', 1.0, 1.0, 0.0), 'kpa': ('kPa', 1e3, 1.0, 0.0),
    # SPEC23 package 11: the mill's data sheet and the roll drawings
    'n': ('N', 1.0, 1.0, 0.0), 'kn_per_chock': ('kN per chock', 1e3, 1.0, 0.0),
    'kw': ('kW', 1e3, 1.0, 0.0), 'h': ('h', 3600.0, 1.0, 0.0),
    'mm_from_centre': ('mm from the strip centre', 1.0, 1e3, 0.0),
    # SPEC24 package 10: a share of the gauge (a thickness tolerance, plus or minus)
    'pct_of_gauge': ('% of gauge', 1.0, 100.0, 0.0),
    # SPEC25 package 9: the coil run, the reel drives and the speed law
    'm_s': ('m/s', 1.0, 1.0, 0.0), 'nm': ('N·m', 1.0, 1.0, 0.0),
    'rpm_rad': ('r/min', 2.0 * math.pi, 60.0, 0.0),           # shown in r/min, stored in rad/s
    'nm_per_rpm': ('N·m per r/min', 60.0, 2.0 * math.pi, 0.0),  # stored per rad/s
    # SPEC30 package 11: how long the mill stood (shown in minutes, stored in seconds)
    'min': ('min', 60.0, 1.0, 0.0),
}
INTEGER_UNITS = ('count', 'nozzle_no')


def _r12(x):
    """Round to 12 significant digits (display values free of binary noise)."""
    return float(f'{x:.12g}')


def to_si(value, unit):
    """Display value -> SI value."""
    _, mul, div, off = UNITS[unit]
    if unit in INTEGER_UNITS:
        return int(round(value)) + int(off)
    out = value * mul / div + off if mul != 1.0 else value / div + off
    return out


def from_si(value, unit):
    """SI value -> display value (12 significant digits; integers for counts)."""
    _, mul, div, off = UNITS[unit]
    if unit in INTEGER_UNITS:
        return int(round(value - off))
    if off:
        return _r12(round(value - off, 9))        # offset units: keep 1e-9 K, drop noise
    return _r12(value * div / mul if mul == 1.0 else value * div / mul)


def unit_label(unit):
    return UNITS[unit][0] if unit else ''


# ============================================================================= questions
@dataclass(frozen=True)
class Field:
    """One field of an item of a list question (e.g. one pass of the route)."""
    name: str
    label: str
    kind: str = 'number'            # number | text | choice | yesno | numbers
    unit: str | None = None
    choices: tuple = ()
    optional: bool = False              # a number that may stay empty ("Don't know")
    hint: str = ''                      # SPEC26 package 3: what it is, where a plant gets it

    def validate(self):
        if self.kind not in ('number', 'text', 'choice', 'yesno', 'numbers'):
            raise ValueError(f'field {self.name}: unknown kind {self.kind!r}')
        if self.kind in ('number', 'numbers') and self.unit not in UNITS:
            raise ValueError(f'field {self.name}: unknown unit {self.unit!r}')
        if self.kind == 'choice' and not self.choices:
            raise ValueError(f'field {self.name}: a choice needs choices')

    def to_dict(self):
        return {'name': self.name, 'label': self.label, 'kind': self.kind, 'unit': self.unit,
                'unit_label': unit_label(self.unit),
                'choices': [{'value': v, 'label': lab} for v, lab in self.choices],
                'optional': self.optional, 'hint': self.hint}


@dataclass(frozen=True)
class Question:
    """One question of the guided form, mapped to one case-file key."""
    id: str
    step: str
    group: str
    key: str
    kind: str
    wording: str
    help: str
    unit: str | None = None
    ask_first: bool = False
    choices: tuple = ()
    fields: tuple = ()
    unknown: str = 'preset'
    family: str = 'both'
    also_keys: tuple = ()
    lo_si: float | None = None
    hi_si: float | None = None
    show_if: tuple = ()                 # (question id, values): shown only when that answer is one
    # issue 95 (rank 2): ((fault kind, wording, help), ...) where a reused question of step 1 is
    # asked for another kind of fault in that kind's words (one stored answer)
    kind_words: tuple = ()
    # rank 8: ((fault kind, field name, label), ...), a list's column in that kind's words
    kind_fields: tuple = ()

    def validate(self):
        if not re.fullmatch(r'[a-z][a-z0-9_]*', self.id):
            raise ValueError(f'question id {self.id!r} is not snake case')
        if self.step not in dict(STEPS):
            raise ValueError(f'{self.id}: unknown step {self.step!r}')
        if self.kind not in KINDS:
            raise ValueError(f'{self.id}: unknown kind {self.kind!r}')
        if self.unknown not in UNKNOWN_RULES or self.family not in FAMILIES:
            raise ValueError(f'{self.id}: bad unknown rule or family')
        if self.kind in ('number', 'positions', 'numbers') and self.unit not in UNITS:
            raise ValueError(f'{self.id}: unknown unit {self.unit!r}')
        if self.kind in ('choice', 'ticks') and not self.choices:
            raise ValueError(f'{self.id}: a choice needs choices')
        if self.kind == 'list':
            if not self.fields:
                raise ValueError(f'{self.id}: a list needs fields')
            for f in self.fields:
                f.validate()
        if not self.wording.strip() or not self.help.strip():
            raise ValueError(f'{self.id}: wording and help are required')
        return self

    @property
    def origin_tracked(self):
        """Mill, pass and material values carry a measured / estimated / preset mark."""
        return self.unknown == 'preset'

    def to_dict(self):
        return {'id': self.id, 'step': self.step, 'group': self.group, 'key': self.key,
                'kind': self.kind, 'wording': self.wording, 'help': self.help,
                'unit': self.unit, 'unit_label': unit_label(self.unit),
                'ask_first': self.ask_first,
                'choices': [{'value': v, 'label': lab} for v, lab in self.choices],
                'fields': [f.to_dict() for f in self.fields], 'unknown': self.unknown,
                'family': self.family, 'origin_tracked': self.origin_tracked,
                'also_keys': list(self.also_keys), 'lo_si': self.lo_si, 'hi_si': self.hi_si,
                'show_if': ({'question': self.show_if[0], 'values': list(self.show_if[1])}
                            if self.show_if else None),
                'addon_group': ADDON_BY_QUESTION.get(self.id),
                # issue 95 (rank 2): the kinds of fault step 1 asks it for (null outside step 1)
                'fault_kinds': (list(fault_kinds_of(self)) if self.step == 'see' else None),
                'fault_order': {k: ids.index(self.id) for k, ids in FAULT_KIND_ORDER.items()
                                if self.id in ids},
                'kind_words': {k: {'wording': w, 'help': h, **self._field_words(k)}
                               for k, w, h in self.kind_words},
                # rank 8: the headings over the kinds of fault ("What kind of fault is it?")
                **({'choice_groups': [{'title': t, 'values': list(vs)}
                                      for t, vs in bfault.KIND_GROUPS]}
                   if self.id == 'fault_kind' else {})}

    def field_label(self, f, kind):
        """The label of a list's column for a kind of fault (its own where it has one)."""
        return next((lab for k, n, lab in self.kind_fields if (k, n) == (kind, f.name)), f.label)

    def _field_words(self, kind):
        out = {n: lab for k, n, lab in self.kind_fields if k == kind}
        return {'fields': out} if out else {}


def _q(id_, step, group, key, kind, wording, help_, **kw):
    return Question(id_, step, group, key, kind, wording, help_, **kw)


def _obs(id_, key, kind, wording, help_, **kw):
    kw.setdefault('unknown', 'empty' if kind in ('positions', 'list', 'numbers') else 'null')
    kw.setdefault('group', 'More details')
    return _q(id_, 'see', kw.pop('group'), 'observation.' + key, kind, wording, help_, **kw)


ORIENTATION_WORDS = {
    'longitudinal': 'Stripes along the strip (lengthwise bands at fixed places across the width)',
    'transverse': 'Marks straight across the strip, repeating along its length',
    'diagonal': 'Marks running at an angle across the strip',
    'chevron': 'V-shaped (herringbone) marks',
    'irregular': 'Irregular marks with no clear direction'}
FIRST_SEEN_WORDS = {
    'bite_exit': 'Straight out of the roll gap',
    'incoming_strip': 'Already on the incoming coil',
    'after_bending_or_levelling': 'Only after a deflector roll, coiler or leveller'}
CONTINUITY_WORDS = {
    'continuous': 'Always there, along the whole coil',
    'intermittent': 'Come and go (short-lived bands)',
    'both': 'Some always there, some come and go'}
APPEARANCE_WORDS = {
    'gloss_or_shade': 'A bright or dull stripe (gloss or shade)',
    'loose_or_buckle': 'A loose, wavy band (buckle)',
    'tight': 'A tight stripe',
    'stain': 'An oil or coolant stain (often seen after annealing)',
    'crease_or_flute': 'A sharp fold or flute (crease)'}
FACES_WORDS = {'both': 'On both faces', 'one': 'On one face only'}
FACES_VALUES = ('both', 'one')            # literal in band_diagnosis.validate_case
ROLL_VALUES = ('work_roll', 'backup_roll')  # literal in band_signatures (bearings, grinder marks)
ROLL_WORDS = {'work_roll': 'Work roll', 'backup_roll': 'Backup roll'}
BITE_MODEL_WORDS = {'hitchcock': 'Sheet roll-gap model (Hitchcock flattening)',
                    'mattress': 'Experimental foil roll-gap model (mattress)',
                    'auto': 'Choose by gauge (sheet model, foil model where it fails)',
                    'half_space': 'Half-space foil roll-gap model (reduced)',
                    'auto_half_space': 'Standard model, half-space model where it stops'}
NULL_WHEN_EMPTY_LISTS = ('tribology.lubricant.viscosity_table',
                         'tribology.friction_closure.contact_ratio_curve',
                         'tribology.friction_closure.valley_film_curve')
CLOSURE_MODEL_WORDS = {'placeholder_exponential': 'Placeholder law (default, not fitted)',
                       'load_sharing_curve': 'Share of touching surface from a published foil '
                                             'pass, with your contact friction'}
VALLEY_MODEL_WORDS = {'constant': 'Constant (default)',
                      'eyring': 'From the oil\'s shear data (needs its Eyring stress)',
                      'newtonian_capped': 'Simple liquid, capped (needs its largest shear '
                                          'stress)'}
PRESSURE_LAW_WORDS = {'barus': 'Standard rule (exponential rise, default)',
                      'roelands': 'Textbook rule (Roelands; did worse on the only data)'}
BUCKLING_MODEL_WORDS = {'sine_mode': 'Standard',
                        'sine_mode_and_fe': 'Standard plus wavelength search'}
FAN_PATTERN_WORDS = {'tophat': 'Even across the fan',
                     'parabolic': 'Stronger in the middle of the fan'}
# SPEC30 package 12: where the spray header is fed (``spray_rows.FEED_ENDS``; short enough for a
# select at 390 px) and where its pressure is lowest, for the drawing's label
FEED_END_CHOICE_WORDS = {'near': 'At the end of nozzle 1', 'far': 'At the other end',
                         'centre': 'In the middle', 'both': 'At both ends'}
FEED_LOW_SHORT = {'near': 'far end', 'far': 'nozzle 1 end', 'centre': 'ends', 'both': 'middle'}
THERMAL_SENS_WORDS = {'off': 'Off', 'partition': 'Heat share only (default)',
                      'full': 'Heat share and spray coefficient (slow)'}
CONSTRAINT_WORDS = {'axially_free': 'Free to expand along the barrel',
                    'plane_strain': 'Held along the barrel (plane strain)'}
HARDENING_WORDS = {'power': 'Power law', 'voce': 'Voce law',
                   'tome_voce': 'Voce law with late slope (Tome form)'}


def _choices(values, labels):
    missing = [v for v in values if v not in labels]
    if missing or set(labels) - set(values):
        raise ValueError(f'plain words do not match the engine list: {values} vs '
                         f'{sorted(labels)}')
    return tuple((v, labels[v]) for v in values)


def _product_choices():
    fam = {'battery_electronics': 'Battery and electronics',
           'packaging_household': 'Packaging and household',
           'heat_exchanger': 'Heat exchanger', 'litho': 'Lithographic',
           'other_strip': 'Other strip'}
    return tuple((p.id, f'{fam.get(p.family, p.family)}: {p.name}') for p in bprod.products())


# the help of a yes/no question whose help says nothing else (interface review A1: the three chips
# already say it, so the sentence is not repeated under every other yes/no question)
YESNO_HELP = ' Answer yes, no, or leave it at "Don\'t know / not checked".'
EDGE_HELP = ('Measure across the strip, in millimetres, from the strip edge nearest the first '
             'coolant nozzle (nozzle 1). If the strip does not run in the middle of the roll, set '
             '"Strip centre on the barrel" under Your mill.')

HISTORY_GROUP = 'Before it started'     # issue 95: the last sub-group of "More details"
# issue 95 (rank 2): "What kind of fault is it?", the first question of step 1; the groups of
# the questions of the other kinds; which kinds a reused question of step 1 is asked for
FAULT_GROUP = 'The fault'
FAULT_KIND_GROUPS = {'holes': 'Holes', 'edge': 'Edge faults', 'coil': 'A badly wound coil',
                     'thickness': 'Thickness that varies', 'scratch': 'Scratches or rub marks',
                     'spots': 'Spots, dirt or stains', 'wrinkle': 'Wrinkles or creases',
                     'matt_side': 'Matt side of doubled foil', 'after_anneal': 'After annealing'}
FAULT_KINDS_REUSED = {'pitch_observations': ('bands', 'holes', 'thickness', 'scratch'),
                      'gone_after_wr_change': ('bands', 'holes'),
                      'worse_at_thinner_gauge': ('bands', 'holes'),
                      'only_after_release': ('bands', 'edge'),
                      'worse_at_higher_speed': ('bands', 'coil'),
                      'ironing_roll': ('bands', 'coil', 'wrinkle', 'after_anneal'),
                      'first_seen': ('bands', 'scratch'),
                      'wiper_cleaning': ('bands', 'spots'),
                      'faces': ('bands', 'spots'),
                      'changes_with_tension': ('bands', 'wrinkle'),
                      'worse_outer_wraps': ('bands', 'wrinkle'),
                      'tracks_speed': ('bands', 'matt_side')}
OBSERVATION_QUESTIONS = (
    _obs('fault_kind', bfault.KIND_KEY, 'choice', 'What kind of fault is it?',
         'Bands, stripes and repeating marks go to the band questions. Every other kind has a few '
         'questions of its own, answered from published rules.',
         choices=bfault.KINDS, group=FAULT_GROUP),
    _obs('orientation', 'orientation', 'choice', 'Which way do the marks run?',
         'Look at a sample under raking light. Lengthwise stripes run along the rolling '
         'direction; transverse marks run across the strip and repeat along it.',
         choices=_choices(bd.ORIENTATIONS, ORIENTATION_WORDS), ask_first=True,
         group='The marks'),
    # ---- lengthwise, ask first (section 5.1 and 3.8)
    _obs('band_positions', 'band_positions_across_width_m', 'positions',
         'Where across the width are the bands?',
         'Place each band on the drawing of the strip or type its position. ' + EDGE_HELP,
         unit='pos_mm', ask_first=True, family='lengthwise', group='The marks'),
    _obs('positions_repeat', 'positions_repeat_across_coils', 'yesno',
         'Do the bands sit at the same places on the next coils?',
         'Compare three consecutive coils. Bands that stay put point to the mill (nozzle, roll); '
         'bands that follow the mother coil point to the incoming strip.',
         ask_first=True, family='lengthwise', group='The marks'),
    _obs('positions_move_after_wr_change', 'positions_change_after_work_roll_change', 'yesno',
         'Did the bands move or go away after a work-roll change?',
         'Moving or vanishing points to the roll surface; staying put points to the coolant '
         'header.', ask_first=True, family='lengthwise', group='The marks'),
    _obs('zone_switching', 'changes_with_coolant_zone_switching', 'yesno',
         'Do the bands come and go when cooling zones switch?',
         'Log the flatness-control valve states against the times the bands appear and fade. '
         'This is the strongest single test for short-lived bands.',
         ask_first=True, family='lengthwise', group='The marks'),
    _obs('only_after_release', 'visible_only_after_tension_release', 'yesno',
         'Are the bands invisible in the mill and only seen on the coil, at the slitter or on '
         'the table?',
         'A band that is flat under strip tension and buckles once tension is removed is called '
         'latent. Compare the strip in the mill with a sample laid flat.',
         ask_first=True, family='lengthwise', group='The marks',
         kind_words=(('edge', 'Is the edge fault seen only on the coil, at the slitter or on '
                      'the table, not in the mill?',
                      'Compare the strip edge in the mill with the coil and a sample laid '
                      'flat.'),)),
    _obs('continuity', 'lengthwise_continuity', 'choice',
         'Are the bands always there or do they come and go?',
         'Watch a coil being rolled: some bands run along the whole coil, others last only a '
         'while.', choices=_choices(bw.CONTINUITY, CONTINUITY_WORDS), ask_first=True,
         family='lengthwise', group='The marks'),
    _obs('appearance', 'appearance', 'choice', 'What does a band look like?',
         'Pick the closest description of one band.',
         choices=_choices(bw.APPEARANCES, APPEARANCE_WORDS), ask_first=True,
         family='lengthwise', group='The marks'),
    # ---- foil, ask first (section 3.8)
    _obs('worse_at_lower_tension', 'worse_at_lower_tension', 'yesno',
         'Do the bands fade when the exit tension is raised?',
         'Step the exit tension and note at which tension the bands fade. A latent heat stripe '
         'also behaves like this, so the answer is useful but not decisive.',
         ask_first=True, family='foil', group='Foil'),
    _obs('wiper_cleaning', 'changes_after_roll_wiper_cleaning', 'yesno',
         'Did the bands change or go after the roll wipers were cleaned?',
         'Clean the wipers and watch the bands. "No" means they stayed.',
         ask_first=True, family='foil', group='Foil',
         kind_words=(('spots', 'Did it change or go after the roll wipers were cleaned?',
                      'Clean the wipers and look again. "No" means it stayed.'),)),
    _obs('tracks_speed', 'tracks_speed_changes', 'yesno',
         'Do the bands appear, move or fade when the mill speed changes?',
         'Note what the bands do during a speed change. "No" means they ignore it.',
         ask_first=True, family='foil', group='Foil',
         kind_words=(('matt_side', 'Does the fault change when the mill speed changes?',
                      'Compare the matt side at two speeds of the doubled pass.'),)),
    # ---- transverse, ask first (section 5.2)
    _obs('pitch_observations', 'pitch_observations', 'list',
         'How far apart are the marks along the strip, and at what speed?',
         'Stone or etch a sample and measure the distance between marks along the rolling '
         'direction, with the steady speed it was rolled at. Do it at two speeds at least 20 % '
         'apart: if the spacing grows with speed the source vibrates at a fixed frequency; if '
         'it stays the same the source turns with a roll, bearing, gear or coil.',
         fields=(Field('exit_speed_m_s', 'Exit speed', unit='m_min'),
                 Field('pitch_m', 'Mark spacing', unit='mm')),
         ask_first=True, family='transverse', group='The marks',
         kind_words=(('holes', 'If the holes repeat, how far apart are they along the strip, '
                      'and at what speed?',
                      'Measure the distance between holes that repeat along the rolling '
                      'direction, with the speed it was rolled at. Leave it empty if the holes '
                      'are random. The tool compares the spacing with the roll circumferences '
                      'under "Your mill".'),
                     ('thickness', 'If it repeats, how long is one repeat along the strip, and at '
                      'what speed?',
                      'From the exit gauge trace: strip speed times the time of one repeat. The '
                      'tool compares it with the turn of each roll and coil under "Your mill".'),
                     ('scratch', 'If the scratch repeats, how far apart along the strip, and at '
                      'what speed?',
                      'Measure from one mark to the next along the strip. Leave it empty if it '
                      'does not repeat. The tool compares it with the rolls under "Your '
                      'mill".')),
         kind_fields=(('thickness', 'pitch_m', 'Repeat length'),)),
    _obs('gauge_variation', 'gauge_variation_detected', 'yesno',
         'Does the exit thickness gauge show a repeating thickness change at the mark '
         'frequency?',
         'Check the exit gauge or X-ray trace. "No" means the gauge is clean at that '
         'frequency.', ask_first=True, family='transverse', group='The marks'),
    _obs('gone_after_wr_change', 'disappears_after_work_roll_change', 'yesno',
         'Did the marks disappear after a work-roll change?', 'From a roll-change test.', ask_first=True, family='transverse', group='The marks',
         kind_words=(('holes', 'Did the holes disappear after a work-roll change?',
                      'From a roll-change test.'),)),
    _obs('gone_after_bur_change', 'disappears_after_backup_roll_change', 'yesno',
         'Did the marks or bands disappear after a backup-roll change?', 'From a roll-change test.', ask_first=True, group='The marks'),
    _obs('faces', 'faces', 'choice', 'Are the marks on both strip faces or only one?',
         'Look at the top and bottom faces of the same sample.',
         choices=_choices(FACES_VALUES, FACES_WORDS), ask_first=True, family='transverse',
         group='The marks',
         kind_words=(('spots', 'Is it on both strip faces or only one?',
                      'Look at the top and bottom faces of the same sample.'),)),
    # ---- more details
    _obs('band_width', 'band_width_m', 'number', 'How wide is one band across the strip?',
         'Typical width of one band.', unit='mm', family='lengthwise', hi_si=10.0),
    _obs('band_spacing', 'band_spacing_m', 'number',
         'If the bands are roughly evenly spaced, how far apart are they?',
         'Distance between neighbouring bands. Leave unknown if they are not regular.',
         unit='mm', family='lengthwise', hi_si=10.0),
    _obs('intermittent_duration', 'intermittent_duration_s', 'number',
         'How long does a short-lived band last?', 'Seconds of rolling from appearing to '
         'fading.', unit='s', family='lengthwise'),
    _obs('worse_outer_wraps', 'worse_toward_outer_wraps', 'yesno',
         'Is the band stronger toward the outside of the wound coil?', 'Compare inner and outer '
         'wraps.', family='lengthwise',
         kind_words=(('wrinkle', 'Are the wrinkles stronger toward the outside of the coil?',
                      'Compare the outer laps with those near the core.'),)),
    _obs('changes_with_tension', 'changes_with_tension', 'yesno',
         'Does changing the strip tension change the bands?', 'Vary the span tension and watch.', family='lengthwise',
         kind_words=(('wrinkle', 'Does changing the strip tension change the wrinkles?',
                      'Change the tension alone, before and after the roll gap in turn.'),)),
    _obs('follows_previous_edges', 'follows_previous_strip_edges', 'yesno',
         'Do the band edges line up with the edges of narrower strip rolled earlier on the '
         'same rolls?', 'Check the rolling sequence since the last roll change.',
         family='lengthwise'),
    _obs('worse_at_higher_speed', 'worse_at_higher_speed', 'yesno',
         'Do the bands get worse as the mill speeds up?', YESNO_HELP.strip(),
         family='lengthwise',
         kind_words=(('coil', 'Does the coil get worse as the mill speeds up?',
                      'Compare coils wound at two speeds with the same settings.'),)),
    _obs('ironing_roll', 'changes_with_ironing_roll_pressure', 'yesno',
         'Do the bands change when the ironing-roll pressure is changed?',
         'Change the pressure one side at a time.', family='foil',
         kind_words=(('coil', 'Does the coil change when the ironing-roll pressure is changed?',
                      'The ironing roll presses on the coil as it winds. Change its pressure '
                      'alone.'),
                     ('wrinkle', 'Do the wrinkles change when the ironing-roll pressure is '
                      'changed?', 'Change the ironing-roll pressure alone.'),
                     ('after_anneal', 'Does the fault change when the ironing-roll pressure is '
                      'changed?', 'Compare coils wound at two pressures and annealed '
                      'together.'))),
    _obs('air_blowoff', 'changes_with_exit_air_blowoff', 'yesno',
         'Do the bands change when the exit air blow-off is reduced or redirected?',
         'Change the blow-off alone.', family='foil'),
    _obs('after_narrower_coil', 'appeared_after_narrower_coil', 'yesno',
         'Did the bands start when a wider coil followed a narrower one?',
         'Without a backup-roll change in between.', family='foil'),
    _obs('worse_at_thinner_gauge', 'worse_at_thinner_gauge', 'yesno',
         'Are the marks more frequent or stronger at thinner exit gauge?', YESNO_HELP.strip(),
         kind_words=(('holes', 'Are there more holes at thinner exit gauge?',
                      'Count them on coils of one cast rolled to different gauges, if you '
                      'can.'),)),
    _obs('first_seen', 'first_seen', 'choice', 'Where do the marks first appear?',
         'Follow the strip from the incoming coil to the coiler.',
         choices=_choices(bd.FIRST_SEEN, FIRST_SEEN_WORDS), family='transverse',
         kind_words=(('scratch', 'Where do the scratches first appear?',
                      'Follow the strip from the incoming coil to the coiler.'),)),
    _obs('onset_speed', 'onset_above_exit_speed_m_s', 'number',
         'Above what exit speed do the marks start?', 'Only if there is such a threshold.',
         unit='m_min', family='transverse'),
    _obs('vibration_hz', 'measured_vibration_hz', 'number',
         'Dominant stand vibration frequency, if measured', 'From a chock accelerometer at the '
         'operating speed.', unit='hz', family='transverse'),
    _obs('gauge_variation_size', 'gauge_variation_amplitude_m', 'number',
         'Size of the thickness variation (peak to peak), if known',
         'Recorded only; it does not change the shortlist.', unit='um', family='transverse'),
    # ---- issue 95 (rank 1): what changed before it started, at the end of "More details";
    # recorded only: the result lists the published cases of each answer, no score moves
    _obs('changed_before', bhist.CHANGES_KEY, 'ticks', 'What changed before it started?',
         'Tick every change you know of from before the problem began. It does not change the '
         'shortlist; the result lists what is published for each change.',
         choices=bhist.CHANGE_CHOICES, group=HISTORY_GROUP),
    _obs('after_break', 'started_after_break_or_pickup', 'yesno',
         'Did it start after a strip break, a wrap on the roll or a pick-up?',
         'Recorded only; it does not change the shortlist.', group=HISTORY_GROUP),
    _obs('worse_with_roll_hours', 'worse_the_longer_rolls_in', 'yesno',
         'Does it get worse the longer the rolls are in?',
         'Recorded only; it does not change the shortlist.', group=HISTORY_GROUP),
    _obs('swing_after_stop', 'thickness_swing_after_change_or_stop', 'yesno',
         'Did a thickness swing appear after a roll change or a stop, and fade over a few coils?',
         'Recorded only; it does not change the shortlist.', group=HISTORY_GROUP),
)
HISTORY_IDS = ('changed_before', 'after_break', 'worse_with_roll_hours', 'swing_after_stop')
# issue 95 (ranks 2, 6 and 8): the questions of the other kinds (the rules in ``band_faults``),
# after "Before it started" in the list; the form shows them under the kind chosen
FAULT_KIND_QUESTIONS = (
    _obs('particle_at_hole', 'particle_at_hole', 'yesno',
         'Under a magnifier, is there a particle or a dark rim at the hole?',
         'Look at a few holes under a magnifier or a microscope.', group='Holes'),
    _obs('holes_larger', 'holes_larger_than_0_2_mm', 'yesno',
         'Are the holes larger than 0.2 mm?',
         '0.2 mm is the published line between a pinhole and a larger hole.', group='Holes'),
    _obs('holes_both_sheets', 'holes_same_place_both_sheets', 'yesno',
         'Are the holes at the same place on both sheets?',
         'Lay the two sheets of the doubled pass on each other and compare.', group='Holes',
         show_if=('doubled', (True,))),
    _obs('edge_fault_type', 'edge_fault_type', 'choice',
         'Which is it: cracks, burr, or a raised edge on the coil?',
         'Pick the one you see most.', choices=bfault.EDGE_TYPES, group='Edge faults'),
    _obs('edge_sides', 'edge_fault_sides', 'choice', 'On one edge or both?',
         'Look at both edges of the same coil.', choices=bfault.EDGE_SIDES, group='Edge faults'),
    _obs('edge_trimmed', 'edge_trimmed_since_anneal', 'yesno',
         'Was the edge trimmed since the last anneal?',
         'From the route card of the coil.', group='Edge faults'),
    _obs('burr_same_face', 'burr_same_face_whole_coil', 'yesno',
         'Is the burr on the same face along the whole coil?',
         'Check the burr at the head, the middle and the tail of the coil.', group='Edge faults',
         show_if=('edge_fault_type', ('burr',))),
    # rank 6: the coil, thickness that varies, scratches; two questions serve two kinds
    _obs('coil_look', 'coil_look', 'choice', 'What does the coil look like?',
         'Look at the coil end first, then press the outside. Pick the one you see most.',
         choices=bfault.COIL_LOOKS, group='A badly wound coil'),
    _obs('coil_when', 'coil_fault_when', 'choice', 'Did it happen while winding, or later?',
         'Compare the coil as it leaves the mill with the same coil later.',
         choices=bfault.COIL_WHEN, group='A badly wound coil'),
    _obs('followed_stop', 'followed_stop_or_break', 'yesno',
         'Did it follow a stop or a strip break?', 'From the mill log of that coil.',
         group='A badly wound coil',
         kind_words=(('thickness', 'Did it start at a stop?',
                      'Find the stop in the mill log and the place in the gauge trace.'),)),
    _obs('near_core', 'damage_near_core', 'yesno', 'Is the damage near the core?',
         'Look at the coil end, or note how much strip is left when it appears.',
         group='A badly wound coil',
         kind_words=(('scratch', 'Are the marks mostly near the core of the coil?',
                      'Note how much strip is left on the coil when they appear.'),)),
    _obs('thickness_pattern', 'thickness_pattern', 'choice',
         'How does the thickness vary along the coil?', 'From the exit gauge trace.',
         choices=bfault.THICKNESS_PATTERNS, group='Thickness that varies'),
    _obs('repeat_changes', 'repeat_changes_through_coil', 'yesno',
         'Does the repeat length change through the coil at steady speed?',
         'Compare the trace early and late in the coil.', group='Thickness that varies',
         show_if=('thickness_pattern', ('regular',))),
    _obs('in_entry_trace', 'in_entry_gauge_trace', 'yesno',
         'Is it already in the entry gauge trace?',
         'Or in the exit trace of the pass before.', group='Thickness that varies'),
    _obs('scratch_look', 'scratch_look', 'choice', 'What do the scratches look like?',
         'Pick the one you see most.', choices=bfault.SCRATCH_LOOKS,
         group='Scratches or rub marks'),
    _obs('mirror_image', 'mirror_image_facing_lap', 'yesno',
         'Is there a mirror image on the facing lap?',
         'Unwind one lap and compare the two faces that touched.',
         group='Scratches or rub marks'),
    _obs('ladder_inside', 'ladder_inside_scratch', 'yesno',
         'Is there a ladder pattern inside the scratch?',
         'Fine greyish white rungs across the groove, under a magnifier.',
         group='Scratches or rub marks'),
    # rank 8: spots, wrinkles, the matt side, after annealing; two questions serve two kinds
    _obs('spot_look', 'spot_look', 'choice', 'What does it look like?',
         'Pick the one you see most.', choices=bfault.SPOT_LOOKS,
         group='Spots, dirt or stains'),
    _obs('wipes_off', 'wipes_off', 'yesno', 'Does it wipe off?',
         'Rub it with a clean white cloth.', group='Spots, dirt or stains'),
    _obs('under_drip', 'under_drip_point', 'yesno',
         'Is it at one place across the width, under something above the strip?',
         'For example the gauge head, the mill housing or a pipe.',
         group='Spots, dirt or stains',
         kind_words=(('after_anneal', 'Is it under a known drip?',
                      'A place across the width where oil or water drips on the strip in the '
                      'mill or on the slitter.'),)),
    _obs('follows_mother', 'follows_mother_coil', 'yesno',
         'Does it follow the mother coil?',
         'It is there again in the next pass, or on the next coil of the same cast.',
         group='Spots, dirt or stains',
         kind_words=(('matt_side', 'Does it follow the mother coil?',
                      'It comes with some stock coils or casts and not with others.'),)),
    _obs('fold_direction', 'fold_direction', 'choice',
         'Does the fold run along, across or at an angle?', 'Seen from above the strip.',
         choices=bfault.FOLD_DIRECTIONS, group='Wrinkles or creases'),
    _obs('fold_ironed', 'fold_ironed_bright', 'yesno',
         'Is the fold ironed bright (rolled over)?',
         'A fold that went through the roll gap has a bright line.',
         group='Wrinkles or creases'),
    _obs('only_after_anneal', 'only_after_annealing', 'yesno',
         'Is it there only after annealing?',
         'Answer "no" if it is there before the furnace, or the coil is not annealed.',
         group='Wrinkles or creases'),
    _obs('matt_look', 'matt_look', 'choice', 'What does the matt side look like?',
         'Separate the two sheets and look at the matt faces.', choices=bfault.MATT_LOOKS,
         group='Matt side of doubled foil'),
    _obs('matt_both_sheets', 'matt_same_place_both_sheets', 'yesno',
         'Is it at the same place on both sheets?',
         'Compare the two matt faces that touched.', group='Matt side of doubled foil'),
    _obs('follows_oil_applicator', 'follows_doubling_oil_applicator', 'yesno',
         'Does it follow the pattern of the doubling-oil applicator?',
         'Compare its places across the width with the nozzles or the roll that put the oil on.',
         group='Matt side of doubled foil'),
    _obs('anneal_look', 'anneal_look', 'choice', 'What do you see after annealing?',
         'Pick the one you see most.', choices=bfault.ANNEAL_LOOKS, group='After annealing'),
    _obs('anneal_place', 'anneal_place', 'choice', 'Where across the width?',
         'Unwind a few laps and compare the edges with the middle.',
         choices=bfault.ANNEAL_PLACES, group='After annealing'),
    _obs('coil_tightness', 'coil_tightness', 'choice', 'How was the coil wound?',
         'Compare it with coils of the same foil that had no fault.',
         choices=bfault.COIL_TIGHTNESS, group='After annealing'),
)
FAULT_KIND_IDS = tuple(q.id for q in FAULT_KIND_QUESTIONS)
# the kinds' questions before "Before it started", which stays the end of step 1
if tuple(q.id for q in OBSERVATION_QUESTIONS[-4:]) != HISTORY_IDS:
    raise RuntimeError('"Before it started" must close step 1')
OBSERVATION_QUESTIONS = (OBSERVATION_QUESTIONS[:-4] + FAULT_KIND_QUESTIONS
                         + OBSERVATION_QUESTIONS[-4:])
FAULT_KIND_OF = {q.id: bfault.KIND_QUESTIONS[q.key.split('.', 1)[1]][0]
                 for q in FAULT_KIND_QUESTIONS}


# the order a kind asks its questions in (the research note's order)
FAULT_KIND_ORDER = {'holes': ('pitch_observations', 'gone_after_wr_change', 'particle_at_hole',
                              'holes_larger', 'worse_at_thinner_gauge', 'holes_both_sheets'),
                    'edge': ('edge_fault_type', 'edge_sides', 'edge_trimmed', 'burr_same_face',
                             'only_after_release'),
                    'coil': ('coil_look', 'coil_when', 'ironing_roll', 'worse_at_higher_speed',
                             'followed_stop', 'near_core'),
                    'thickness': ('thickness_pattern', 'repeat_changes', 'pitch_observations',
                                  'in_entry_trace', 'followed_stop'),
                    'scratch': ('scratch_look', 'first_seen', 'mirror_image', 'ladder_inside',
                                'near_core', 'pitch_observations'),
                    'spots': ('spot_look', 'wipes_off', 'under_drip', 'wiper_cleaning', 'faces',
                              'follows_mother'),
                    'wrinkle': ('fold_direction', 'fold_ironed', 'changes_with_tension',
                                'ironing_roll', 'worse_outer_wraps', 'only_after_anneal'),
                    'matt_side': ('matt_look', 'matt_both_sheets', 'follows_oil_applicator',
                                  'tracks_speed', 'follows_mother'),
                    'after_anneal': ('anneal_look', 'anneal_place', 'coil_tightness',
                                     'under_drip', 'ironing_roll')}


def fault_kinds_of(q):
    """The kinds of fault step 1 asks a question for (issue 95, ranks 2, 6 and 8)."""
    if q.id == 'fault_kind' or q.group == HISTORY_GROUP:
        return bfault.KIND_IDS
    return FAULT_KIND_OF.get(q.id) or FAULT_KINDS_REUSED.get(q.id) or (bfault.BANDS,)


def _m(id_, key, kind, wording, help_, **kw):
    kw.setdefault('group', 'More details')
    return _q(id_, 'mill', kw.pop('group'), key, kind, wording, help_, **kw)


def _p(id_, key, kind, wording, help_, **kw):
    kw.setdefault('group', 'More details')
    return _q(id_, 'rolling', kw.pop('group'), key, kind, wording, help_, **kw)


# SPEC26 package 3: the route's fields with a hint each (what it is, where a plant gets it; a
# typical figure is shown and never filled). The catalogue's published as-rolled tensile
# strengths, read from the product survey at import (the figure the estimate action offers).
def _published_strength_range():
    vals, tags = [], []
    for prod in bprod.products():
        est = bprod.estimated_flow_stress(prod.id)
        if est['origin'] == 'published':
            vals.append(est['value_pa'])
            tags.append(est['read_tag'])
    return min(vals), max(vals), tuple(dict.fromkeys(sorted(tags, key=ROUTE_TAG_ORDER.index)))


ROUTE_TAG_ORDER = ('vendor_or_trade_page', 'excerpt', 'abstract_or_snippet')
ROUTE_TAG_WORDS = {'vendor_or_trade_page': 'vendor pages', 'excerpt': 'excerpts',
                   'abstract_or_snippet': 'abstracts'}
STRENGTH_LO_PA, STRENGTH_HI_PA, STRENGTH_TAGS = _published_strength_range()


def _and_words(parts):
    parts = list(parts)
    return parts[0] if len(parts) == 1 else ', '.join(parts[:-1]) + ' and ' + parts[-1]


ROUTE_HINTS = {
    'label': 'Your name for the pass, for example F2.',
    'entry_thickness_m': 'From the pass schedule or the gauge readings before and after the '
                         'stand.',
    'exit_thickness_m': 'From the pass schedule or the gauge readings before and after the '
                        'stand.',
    'mean_flow_stress_pa': (
        'The strip\'s resistance to rolling in this pass, as your set-up model (level 2) uses it; '
        'not the roll force. Leave it empty if a work-hardening law is entered and used for '
        'every pass. For orientation: the product list\'s as-rolled tensile strengths, where '
        f'published, are {STRENGTH_LO_PA / 1e6:g} to {STRENGTH_HI_PA / 1e6:g} MPa '
        f'({_and_words(ROUTE_TAG_WORDS[t] for t in STRENGTH_TAGS)}); tensile strength is an '
        'indicator, not the flow stress.'),
    'friction_coefficient': (
        'The friction coefficient in the roll gap. No catalogue value exists; the demos use 0.03 '
        '(assumed, not measured). Leave it empty if you enter the roll force you logged: the '
        'tool then backs the friction out of it.'),
    'measured_roll_force_n': (
        'The total roll force the mill displays for this pass (load cells), from the mill log. '
        'With it the friction may be left empty.'),
    'entry_tension_pa': 'The reel or bridle tension divided by width and gauge; the mill\'s '
                        'tension display.',
    'exit_tension_pa': 'The reel or bridle tension divided by width and gauge; the mill\'s '
                       'tension display.',
    'exit_speed_m_s': 'The strip speed at the exit of the stand; the mill\'s speed display.'}
ROUTE_FIELDS = (
    Field('label', 'Pass name', kind='text', hint=ROUTE_HINTS['label']),
    Field('entry_thickness_m', 'Entry gauge', unit='um', hint=ROUTE_HINTS['entry_thickness_m']),
    Field('exit_thickness_m', 'Exit gauge', unit='um', hint=ROUTE_HINTS['exit_thickness_m']),
    Field('mean_flow_stress_pa', 'Flow stress', unit='mpa', optional=True,
          hint=ROUTE_HINTS['mean_flow_stress_pa']),
    Field('friction_coefficient', 'Friction', unit='ratio', optional=True,
          hint=ROUTE_HINTS['friction_coefficient']),
    Field('measured_roll_force_n', 'Roll force (measured)', unit='kn', optional=True,
          hint=ROUTE_HINTS['measured_roll_force_n']),
    Field('entry_tension_pa', 'Entry tension', unit='mpa', hint=ROUTE_HINTS['entry_tension_pa']),
    Field('exit_tension_pa', 'Exit tension', unit='mpa', hint=ROUTE_HINTS['exit_tension_pa']),
    Field('exit_speed_m_s', 'Exit speed', unit='m_min', hint=ROUTE_HINTS['exit_speed_m_s']))
# keys a route row carries beside its fields, kept as they are (SI) through the answers: the
# marker of the estimate action (SPEC26 A3 (b)) and the logged reading's other keys, which only
# a case file enters (O7)
ROUTE_ROW_EXTRAS = (bproc.ESTIMATE_MARKER, 'measured_provenance',
                    'measured_forward_slip_fraction', 'measured_torque_per_work_roll_n_m')
ROUTE_EXTRA_WORDS = {'measured_forward_slip_fraction': 'logged forward slip',
                     'measured_torque_per_work_roll_n_m': 'logged torque'}


PASS_QUESTIONS = (
    _p('product', 'material.product', 'choice', 'Which product is it?',
       'The thin-gauge catalogue. With a product the tool checks the pass against the published '
       'range for it (a literature check that never changes the shortlist) and can suggest '
       'typical values to start from.', choices=_product_choices(), group='The product'),
    _p('entry_gauge', 'pass.entry_thickness_m', 'number',
       'Entry gauge of the pass where the bands show', 'Thickness going into the roll gap.',
       unit='um', ask_first=True, group='The pass'),
    _p('exit_gauge', 'pass.exit_thickness_m', 'number',
       'Exit gauge of the pass where the bands show', 'Thickness coming out of the roll gap.',
       unit='um', ask_first=True, group='The pass'),
    _p('strip_width', 'pass.width_m', 'number', 'Strip width', 'Width of the strip rolled.',
       unit='mm', ask_first=True, group='The pass'),
    _p('exit_speed', 'pass.exit_speed_m_s', 'number', 'Exit speed',
       'Steady exit speed of the pass.', unit='m_min', ask_first=True, group='The pass',
       hi_si=bsig.MAX_EXIT_SPEED_M_S),
    _p('flow_stress', 'pass.mean_flow_stress_pa', 'number', 'Mean flow stress in the pass',
       'From the setup model; the as-rolled tensile strength is a usable indicator.',
       unit='mpa', hi_si=bprod.MAX_FLOW_STRESS_PA),
    _p('entry_tension', 'pass.entry_tension_pa', 'number', 'Entry tension (stress)',
       'Back tension divided by the strip cross-section.', unit='mpa'),
    _p('exit_tension', 'pass.exit_tension_pa', 'number', 'Exit tension (stress)',
       'Front tension divided by the strip cross-section.', unit='mpa'),
    _p('alloy', 'material.alloy', 'text', 'Alloy', 'For example 1235 or 8011. A prefix such as '
       'AA or EN AW- is fine.', group='Material'),
    _p('temper', 'material.temper', 'text', 'Temper', 'For example H18 or O.', group='Material'),
    _p('alloy_stated', 'material.alloy_temper_stated', 'yesno',
       'Are alloy and temper the plant\'s own statement?',
       '"No" means they are the literature suggestion for this product and gauge, still to be '
       'checked with the plant.', group='Material'),
    _p('yield_stress', 'material.yield_stress_pa', 'number', 'Yield stress', 'Proof stress of '
       'the strip.', unit='mpa', group='Material'),
    _p('youngs_modulus', 'material.youngs_modulus_pa', 'number', 'Elastic modulus of the strip',
       'About 70 GPa for aluminium.', unit='gpa', group='Material'),
    _p('luders_strain', 'material.luders_strain', 'number', 'Yield-point (Lüders) strain',
       'Length of the yield plateau in a tensile test; 0 or unknown for cold-worked strip.',
       unit='percent', group='Material'),
    _p('magnesium', 'material.magnesium_wt_pct', 'number', 'Magnesium content',
       'Weight per cent.', unit='ratio', group='Material'),
    _p('grain_size', 'material.grain_size_m', 'number', 'Grain size', 'Mean grain size.',
       unit='um', group='Material'),
    _p('doubled', 'material.final_pass_doubled', 'yesno',
       'Is the thinnest pass rolled doubled (two sheets in one roll gap)?',
       'The tool estimates a doubled pass as one strip of twice the gauge (an estimate, '
       'marked). Gauges are per sheet.',
       group='Material'),
    _p('route', 'schedule', 'list', 'The other passes of the route',
       'Add the other passes of the route. The tool uses them for the "thinner or thicker" '
       'pictures and the per-pass checks.',
       fields=ROUTE_FIELDS, group='The route'),
    _p('hardening_law', 'hardening.law', 'choice', 'Work-hardening law',
       'Only if you have a fitted hardening law for this alloy.',
       choices=_choices(tuple(bproc.HARDENING_LAW_KEYS), HARDENING_WORDS), group='Hardening'),
    _p('hardening_source', 'hardening.provenance', 'text', 'Where the hardening law comes from',
       'Paper, test report or supplier.', group='Hardening'),
    _p('hardening_prior_strain', 'hardening.prior_equivalent_strain', 'number',
       'Strain before the reference gauge', 'Equivalent strain already in the strip at the '
       'reference (annealed) gauge.', unit='ratio', group='Hardening'),
    _p('hardening_reference_gauge', 'hardening.reference_thickness_m', 'number',
       'Reference (annealed) gauge', 'Gauge at which the strip was last annealed.', unit='um',
       group='Hardening'),
    _p('hardening_use', 'hardening.use_computed_flow_stress', 'yesno',
       'Use the hardening law instead of the flow stresses typed in?', YESNO_HELP.strip(),
       group='Hardening'),
    _p('power_yield', 'hardening.yield_stress_pa', 'number', 'Power law: yield stress', 'MPa.',
       unit='mpa', group='Hardening'),
    _p('power_k', 'hardening.strength_coefficient_pa', 'number',
       'Power law: strength coefficient', 'MPa.', unit='mpa', group='Hardening'),
    _p('power_n', 'hardening.exponent', 'number', 'Power law: exponent', 'Dimensionless.',
       unit='ratio', group='Hardening'),
    _p('voce_initial', 'hardening.initial_stress_pa', 'number', 'Voce law: initial stress',
       'MPa.', unit='mpa', group='Hardening'),
    _p('voce_saturation', 'hardening.saturation_stress_pa', 'number',
       'Voce law: saturation stress', 'MPa.', unit='mpa', group='Hardening'),
    _p('voce_strain', 'hardening.characteristic_strain', 'number',
       'Voce law: characteristic strain', 'Dimensionless.', unit='ratio', group='Hardening'),
    _p('voce_slope', 'hardening.stage_iv_slope_pa', 'number',
       'Voce law: late hardening slope (negative for work softening)',
       'MPa. Also the late slope of the Tome form.', unit='mpa', group='Hardening'),
    _p('tome_scale', 'hardening.saturation_scale_pa', 'number',
       'Voce law, Tome form: saturation scale', 'MPa.', unit='mpa', group='Hardening',
       show_if=('hardening_law', ('tome_voce',))),
    _p('tome_rate', 'hardening.initial_hardening_rate_pa', 'number',
       'Voce law, Tome form: initial hardening rate', 'MPa.', unit='mpa', group='Hardening',
       show_if=('hardening_law', ('tome_voce',))),
    _p('incoming_hardness_variation', 'incoming_variation.flow_stress_variation_fraction',
       'number', 'Hardness variation of the incoming coil',
       'Relative variation of the flow stress along the incoming coil.', unit='percent',
       group='Incoming coil', hi_si=0.5),
    _p('incoming_once_per_turn', 'incoming_variation.coil_synchronous', 'yesno',
       'Does that variation repeat once per decoiler turn?', YESNO_HELP.strip(),
       group='Incoming coil'),
    _p('bite_heat', 'width_model.bite_heat_per_width_w_m', 'number',
       'Heat made in the roll gap per metre of width',
       'Normally computed. Needed only when no roll-gap model solves the pass (foil).',
       unit='kw_m', group='Case-specific width inputs'),
    _p('gap_crown', 'width_model.gap_crown_m', 'number', 'Roll-gap crown',
       'Thickness difference centre to edge set by the roll gap.', unit='um',
       group='Case-specific width inputs'),
    _p('entry_crown', 'width_model.entry_crown_m', 'number', 'Entry strip crown',
       'Thickness difference centre to edge of the incoming strip.', unit='um',
       group='Case-specific width inputs'),
    _p('incoming_ridges', 'width_model.incoming_ridges', 'list',
       'Ridges (local high spots) in the incoming strip',
       'From an entry profile scan. ' + EDGE_HELP,
       fields=(Field('position_m', 'Position', unit='pos_mm'),
               Field('height_m', 'Height', unit='um'), Field('width_m', 'Width', unit='mm')),
       group='Case-specific width inputs'),
    _p('previous_widths', 'width_model.previous_strip_widths_m', 'numbers',
       'Widths of narrower strip rolled earlier on the same work rolls',
       'Since the last work-roll change.', unit='mm', group='Case-specific width inputs'),
    _p('lateral_stress', 'width_model.lateral_compressive_stress_pa', 'number',
       'Sideways compressive stress in the span', 'Needed for the trough check; negative is '
       'compression.', unit='mpa', group='Case-specific width inputs'),
    _p('shape_stiffness', 'width_model.shape_inputs.strip_stiffness_per_width_pa', 'number',
       'Plant model: strip stiffness per width',
       'From a plant foil model, when no roll-gap model solves the pass.', unit='gpa',
       group='Plant foil model'),
    _p('shape_sensitivity',
       'width_model.shape_inputs.exit_tension_force_sensitivity_per_width_m', 'number',
       'Plant model: force sensitivity to exit tension per width', 'Metres.', unit='n_m_pa',
       group='Plant foil model'),
    _p('shape_half_length', 'width_model.shape_inputs.bite_half_length_m', 'number',
       'Plant model: half the contact length in the roll gap', 'Millimetres.', unit='mm',
       group='Plant foil model'),
    _p('shape_source', 'width_model.shape_inputs.provenance', 'text',
       'Plant model: where these values come from', 'Model name and version.',
       group='Plant foil model'),
)

FAULT_QUESTIONS = (
    _q('nozzle_levels', 'mill', 'Spray header', 'width_model.nozzle_levels', 'nozzles',
       'Which nozzles are weak or blocked?',
       'Click a nozzle on the drawing to cycle healthy, weak and blocked, or type each flow '
       'level (1 = full flow, 0 = blocked). Leave it at "Don\'t know" if nobody has checked. '
       'The drawing shows the nozzle state the model will use.',
       unit='ratio', ask_first=True, unknown='null'),
    _q('blocked_nozzles', 'mill', 'Spray header', 'width_model.blocked_nozzle_indices',
       'numbers', 'Blocked nozzles (by number)', 'Nozzle numbers counted from the first nozzle '
       '(1 = first nozzle). The same nozzles as the blocked ones on the drawing: a number typed '
       'here is marked blocked there, and a number removed here is marked healthy again.',
       unit='nozzle_no', unknown='empty'),
    _q('coverage_blocked_nozzles', 'mill', 'Spray header', 'coolant.blocked_nozzle_indices',
       'numbers', 'Blocked nozzles for the simple coverage check (by number)',
       'The simple coverage check only knows on and off. When its header is the spray header '
       'drawn above, it uses the drawing: every nozzle marked weak or blocked there counts as '
       'not spraying. Only a case whose coverage header differs needs its own numbers here; '
       '1 = first nozzle.', unit='nozzle_no',
       unknown='empty'),
    _q('valve_events', 'mill', 'Spray header', 'width_model.events', 'list',
       'Cooling valve switching events you know of',
       'A valve closed or a nozzle blocking for a while: when it started, how long, which '
       'nozzles (numbers from 1) and the flow level during the event.',
       fields=(Field('start_s', 'Start', unit='s'), Field('duration_s', 'Duration', unit='s'),
               Field('nozzle_indices', 'Nozzles', kind='numbers', unit='nozzle_no'),
               Field('level', 'Flow level', unit='ratio'),
               Field('label', 'Note', kind='text')), unknown='empty'),
)

# SPEC30 package 10: the other backup roll's diameter is asked under an app-only key of
# ``kinematics``; the app turns it into the case's ``roll_set`` (the answered backup-roll diameter
# is the top roll) and writes the mean of the two where the case carries one backup roll (one
# source, SPEC30 R5)
BUR_OTHER_KEY = 'backup_roll_diameter_other_m'
ROLL_SET_PROVENANCE = 'entered in the band app'
ROLL_SET_ONE_PLACE = 'Enter the backup rolls under Rolls and stand only'
MILL_QUESTIONS = (
    _m('wr_diameter', 'pass.work_roll_radius_m', 'number', 'Work-roll diameter',
       'The current ground diameter, not the new-roll size.', unit='mm_dia', ask_first=True,
       group='Rolls and stand'),
    _m('friction', 'pass.friction_coefficient', 'number', 'Friction coefficient in the roll gap',
       'No catalogue value exists; back-calculated from roll force and forward slip, or from '
       'the setup model. The demos use 0.03. The result depends strongly on it.', unit='ratio',
       ask_first=True, group='Rolls and stand'),
    _m('mill_modulus', 'stand.housing_stiffness_n_m', 'number', 'Mill modulus (housing stiffness)',
       'From the mill-modulus (stretch) test or the gauge-control setup.', unit='kn_mm',
       ask_first=True, group='Rolls and stand', lo_si=1e-9),
    _m('roll_contact_stiffness', 'stand.work_backup_contact_stiffness_n_m', 'number',
       'Work-roll to backup-roll contact stiffness',
       'Stand designer\'s data or a roll-contact calculation.', unit='kn_mm',
       group='Rolls and stand', lo_si=1e-9),
    _m('wr_mass', 'stand.work_roll_mass_kg', 'number', 'Work-roll assembly mass',
       'Roll, necks, chocks and bearings of one work roll.', unit='kg', group='Rolls and stand',
       lo_si=1e-9),
    _m('bur_mass', 'stand.backup_roll_mass_kg', 'number', 'Backup-roll assembly mass',
       'Roll, necks, chocks and bearings of one backup roll.', unit='kg',
       group='Rolls and stand', lo_si=1e-9),
    _m('stand_damping', 'stand.modal_damping_ratio', 'number', 'Damping of the stand vibration',
       'From a modal or tap test; 0.03 is the demo value.', unit='ratio',
       group='Rolls and stand'),
    _m('roll_modulus', 'stand.roll_youngs_modulus_pa', 'number', 'Roll elastic modulus',
       'Forged steel about 210 GPa.', unit='gpa', group='Rolls and stand'),
    _m('roll_poisson', 'stand.roll_poisson_ratio', 'number', 'Roll Poisson ratio',
       'Forged steel about 0.3.', unit='ratio', group='Rolls and stand'),
    _m('bur_diameter', 'kinematics.backup_roll_diameter_m', 'number', 'Backup-roll diameter',
       'Current ground diameter (the top roll, when the two backup rolls differ).', unit='mm',
       group='Rolls and stand'),
    # SPEC30 package 10: the other backup roll (an app-only key, turned into ``roll_set``)
    _m('bur_diameter_other', 'kinematics.' + BUR_OTHER_KEY, 'number',
       'The other backup roll\'s diameter, if the two differ',
       'From the roll shop record. Marks once per turn of a backup roll fit one roll only: with '
       'both diameters the tool tests each.', unit='mm', group='Rolls and stand',
       unknown='null'),
    _m('entry_span', 'spans.entry_span_length_m', 'number', 'Free strip length before the roll gap',
       'From the roll gap to the first roll on the entry side. A span is the free length of '
       'strip between two rolls.', unit='mm', group='Spans'),
    _m('exit_span', 'spans.exit_span_length_m', 'number', 'Free strip length after the roll gap',
       'From the roll gap to the first roll on the exit side.', unit='mm', ask_first=True,
       group='Spans'),
    _m('strip_modulus_spans', 'spans.strip_youngs_modulus_pa', 'number',
       'Strip modulus used for the spans', '70 GPa for aluminium.', unit='gpa', group='Spans'),
    _m('gear_meshes', 'kinematics.gear_meshes', 'list', 'Gear meshes in the drive',
       'Teeth and speed ratio to the work roll; needed to check gear-borne marks.',
       fields=(Field('name', 'Name', kind='text'), Field('teeth', 'Teeth', unit='count'),
               Field('shaft_speed_ratio_to_work_roll', 'Speed ratio to work roll',
                     unit='ratio')), group='Drive and bearings'),
    _m('bearings', 'kinematics.bearings', 'list', 'Roll bearings',
       'Rolling elements, element and pitch diameters, contact angle; needed to check '
       'bearing-borne marks.',
       fields=(Field('name', 'Name', kind='text'),
               Field('shaft', 'Roll', kind='choice', choices=_choices(ROLL_VALUES, ROLL_WORDS)),
               Field('elements', 'Rolling elements', unit='count'),
               Field('element_diameter_m', 'Element diameter', unit='mm'),
               Field('pitch_diameter_m', 'Pitch diameter', unit='mm'),
               Field('contact_angle_rad', 'Contact angle', unit='deg')),
       group='Drive and bearings'),
    _m('grinder_marks', 'kinematics.grinder_marks', 'list',
       'Grinder or chatter marks on a roll',
       'Either the number of marks counted around the roll, or how fast the grinding wheel '
       'turned and how fast the roll turned in the last grinding pass (both from the '
       "grinder's program sheet). Left empty, the tool cannot rule a grinder pattern in or "
       'out.',
       fields=(Field('roll', 'Roll', kind='choice', choices=_choices(ROLL_VALUES, ROLL_WORDS)),
               Field('marks_per_circumference', 'Marks counted around the roll',
                     unit='count', optional=True),
               Field('wheel_rotation_hz', 'How fast the grinding wheel turned', unit='r_min',
                     optional=True),
               Field('roll_rotation_hz', 'How fast the roll turned in the last grinding pass',
                     unit='r_min', optional=True)),
       group='Drive and bearings'),
    _m('deflector_diameters', 'kinematics.deflector_roll_diameters_m', 'numbers',
       'Deflector roll diameters', 'Every deflector or idler roll the strip wraps.', unit='mm',
       group='Drive and bearings'),
    _m('entry_coil_diameter', 'kinematics.entry_coil_diameter_m', 'number',
       'Entry coil diameter', 'Typical diameter of the coil being unwound.', unit='mm',
       group='Drive and bearings'),
    _m('exit_coil_diameter', 'kinematics.exit_coil_diameter_m', 'number',
       'Exit coil diameter', 'Typical diameter of the coil being wound.', unit='mm',
       group='Drive and bearings'),
    _m('drive_inertias', 'drive.inertias_kg_m2', 'numbers', 'Drive-train inertias',
       'Motor to roll, in order.', unit='kg_m2', group='Drive and bearings'),
    _m('drive_stiffnesses', 'drive.stiffnesses_n_m_rad', 'numbers', 'Drive shaft stiffnesses',
       'One fewer than the inertias.', unit='knm_rad', group='Drive and bearings'),
    _m('barrel_length', 'width_model.roll.barrel_length_m', 'number', 'Work-roll barrel length',
       'Length of the roll face.', unit='mm', ask_first=True, group='Spray header',
       also_keys=('coolant.barrel_length_m',)),
    _m('nozzle_pitch', 'width_model.spray_header.nozzle_pitch_m', 'number',
       'Distance between nozzles', 'Nozzle pitch along the header. Not all the same? Enter the '
       'blocks under \'Rows of the spray header\' (for example 18 at 26 mm, then 22 at 35 mm).',
       unit='mm', ask_first=True, lo_si=MIN_NOZZLE_SPACING_M,
       group='Spray header', also_keys=('coolant.nozzle_pitch_m',)),
    _m('nozzle_standoff', 'width_model.spray_header.standoff_m', 'number',
       'Nozzle distance from the roll', 'Stand-off of the nozzle tips.', unit='mm',
       group='Spray header', also_keys=('coolant.standoff_m',)),
    _m('spray_angle', 'width_model.spray_header.spray_angle_rad', 'number', 'Spray fan angle',
       'Full fan angle of one nozzle.', unit='deg', group='Spray header',
       also_keys=('coolant.spray_angle_rad',)),
    _m('offset_angle', 'width_model.spray_header.offset_angle_rad', 'number',
       'Nozzle offset angle', 'Twist of the fan against the header.', unit='deg',
       group='Spray header', also_keys=('coolant.offset_angle_rad',)),
    _m('spray_htc', 'width_model.spray_header.spray_mean_htc_w_m2k', 'number',
       'Spray cooling strength (heat-transfer coefficient)',
       'Not pinned down in the literature: 2500-4300 W/(m²·K) simulated for kerosene on a work '
       'roll. The stripe heights fall as it rises.', unit='w_m2k', ask_first=True,
       group='Spray header'),
    _m('background_htc', 'width_model.spray_header.background_htc_w_m2k', 'number',
       'Cooling between the sprays', 'Background heat-transfer coefficient.', unit='w_m2k',
       group='Spray header'),
    _m('coolant_temperature', 'width_model.coolant_temperature_k', 'number',
       'Coolant temperature', 'At the nozzles.', unit='degc', group='Spray header'),
    _m('cooling_zone_pitch', 'width_model.cooling_zone_pitch_m', 'number',
       'Width of one cooling zone', 'From the flatness-controller zone map.', unit='mm',
       group='Spray header'),
    _m('strip_centre', 'width_model.strip_centre_m', 'number', 'Strip centre on the barrel',
       'Leave unknown when the strip runs centred on the roll.', unit='mm',
       group='Spray header'),
    _m('roll_heat_fraction', 'width_model.roll_heat_fraction_per_roll', 'number',
       'Share of the roll-gap heat into each work roll',
       'Usually left empty: it then follows from the strip share below.', unit='percent',
       group='Heat'),
    _m('strip_heat_share', 'tribology.strip_heat_fraction', 'number',
       'Share of the roll-gap heat that stays in the strip',
       'An assumption unless measured; the only measured foil-mill value is 11-33 %. The stripe '
       'heights scale with the heat going into the rolls.', unit='percent', ask_first=True,
       group='Heat'),
    _m('rolls_carrying_stripe', 'width_model.rolls_carrying_stripe', 'choice',
       'How many work rolls carry the stripe?', '1 if one header is affected, 2 if both.',
       choices=((1, 'One work roll'), (2, 'Both work rolls')), group='Heat'),
    _m('shape_coefficient', 'width_model.shape_disturbing_coefficient', 'number',
       'Shape-disturbing coefficient', 'Analyst value; leave unknown for the default.',
       unit='ratio', group='Heat'),
    _m('heredity_coefficient', 'width_model.heredity_coefficient', 'number',
       'Profile heredity coefficient', 'Analyst value; leave unknown for the default.',
       unit='ratio', group='Heat'),
    _m('roll_conductivity', 'width_model.roll.conductivity_w_mk', 'number',
       'Roll thermal conductivity', 'From the roll supplier.', unit='w_mk', group='Roll material'),
    _m('roll_density', 'width_model.roll.density_kg_m3', 'number', 'Roll density',
       'From the roll supplier.', unit='kg_m3', group='Roll material'),
    _m('roll_specific_heat', 'width_model.roll.specific_heat_j_kgk', 'number',
       'Roll specific heat', 'From the roll supplier.', unit='j_kgk', group='Roll material'),
    _m('roll_expansion', 'width_model.roll.expansion_coefficient_per_k', 'number',
       'Roll thermal expansion', 'From the roll supplier.', unit='um_per_mk',
       group='Roll material'),
    _m('roll_poisson_thermal', 'width_model.roll.poisson_ratio', 'number',
       'Roll Poisson ratio (thermal model)', 'About 0.3.', unit='ratio', group='Roll material'),
    _m('roll_constraint', 'width_model.roll.expansion_constraint', 'choice',
       'How the roll expands along the barrel', 'Analyst choice.',
       choices=_choices(rt.EXPANSION_CONSTRAINTS, CONSTRAINT_WORDS), group='Roll material'),
    _m('coverage_expansion', 'coolant.roll_expansion_coefficient_per_k', 'number',
       'Roll expansion for the simple coverage check', 'Used by the spray coverage screen.',
       unit='um_per_mk', group='Roll material'),
    _m('coverage_excess_temperature', 'coolant.assumed_excess_temperature_k', 'number',
       'Assumed extra roll temperature under a blocked nozzle', 'For the simple coverage '
       'check.', unit='kelvin', group='Roll material'),
    _m('oil_viscosity_simple', 'lubrication.viscosity_pa_s', 'number',
       'Rolling-oil viscosity (simple film check)', 'At the inlet temperature.', unit='mpa_s',
       group='Rolling oil'),
    _m('oil_pv_simple', 'lubrication.pressure_viscosity_coefficient_per_pa', 'number',
       'Oil pressure-viscosity coefficient (simple film check)', 'From the oil supplier.',
       unit='per_gpa', group='Rolling oil'),
    _m('roll_roughness_simple', 'lubrication.roll_roughness_rq_m', 'number',
       'Work-roll roughness Rq (simple film check)', 'Measured on the roll.', unit='um',
       group='Rolling oil'),
    _m('strip_roughness_simple', 'lubrication.strip_roughness_rq_m', 'number',
       'Strip roughness Rq (simple film check)', 'Measured on the strip.', unit='um',
       group='Rolling oil'),
    _m('oil_viscosity', 'tribology.lubricant.viscosity_ref_pa_s', 'number',
       'Rolling-oil viscosity at the reference temperature', 'From the oil supplier sheet.',
       unit='mpa_s', group='Rolling oil'),
    _m('oil_reference_temperature', 'tribology.lubricant.reference_temperature_k', 'number',
       'Reference temperature of that viscosity', 'From the oil supplier sheet.', unit='degc',
       group='Rolling oil'),
    _m('oil_temperature_coefficient',
       'tribology.lubricant.temperature_viscosity_coefficient_per_k', 'number',
       'How fast the viscosity falls with temperature', 'Per kelvin.', unit='per_k',
       group='Rolling oil'),
    _m('oil_pv', 'tribology.lubricant.pressure_viscosity_coefficient_per_pa', 'number',
       'Oil pressure-viscosity coefficient', 'From the oil supplier.', unit='per_gpa',
       group='Rolling oil'),
    _m('oil_conductivity', 'tribology.lubricant.conductivity_w_mk', 'number',
       'Oil thermal conductivity', 'Leave unknown for the default.', unit='w_mk',
       group='Rolling oil'),
    _m('oil_name', 'tribology.lubricant.name', 'text', 'Rolling-oil name', 'For the record.',
       group='Rolling oil'),
    _m('oil_viscosity_table', 'tribology.lubricant.viscosity_table', 'list',
       'Rolling-oil viscosity at several temperatures',
       'Points from the oil supplier sheet, coldest first. With two or more points the '
       'viscosity follows them instead of the single value and the rate above.',
       fields=(Field('temperature_k', 'Temperature', unit='degc'),
               Field('viscosity_pa_s', 'Viscosity', unit='mpa_s')),
       unknown='null', group='Rolling oil'),
    _m('oil_pressure_law', 'tribology.lubricant.pressure_law', 'choice',
       'How the oil viscosity rises with pressure',
       'Keep the standard rule. The other textbook rule did worse on the only foil oil with '
       'published measurements.', choices=_choices(bt.PRESSURE_LAWS, PRESSURE_LAW_WORDS),
       unknown='null', group='Rolling oil'),
    _m('oil_roelands_z', 'tribology.lubricant.roelands_z', 'number',
       'Pressure index of the textbook rule (if chosen)',
       'Only with the textbook rule; leave unknown to take it from the pressure value above.',
       unit='ratio', group='Rolling oil'),
    _m('oil_eyring_stress', 'tribology.lubricant.eyring_stress_pa', 'number',
       'Oil shear stress where it stops behaving like a simple liquid',
       'From oil tests at high pressure only; no default. One published base oil gives 4.5 to '
       '11.7 MPa.', unit='mpa', group='Rolling oil'),
    _m('oil_eyring_coefficient', 'tribology.lubricant.eyring_stress_pressure_coefficient',
       'number', 'Rise of that shear stress with pressure',
       'A share of the pressure; from oil tests only, no default.', unit='ratio',
       group='Rolling oil'),
    _m('oil_limiting_shear', 'tribology.lubricant.limiting_shear_stress_pa', 'number',
       'Largest shear stress the oil film can carry',
       'No published value exists for rolling oils; enter one only from your own tests.',
       unit='mpa', group='Rolling oil'),
    _m('oil_limiting_shear_coefficient',
       'tribology.lubricant.limiting_shear_pressure_coefficient', 'number',
       'Largest oil shear stress as a share of the pressure',
       'From your own tests only. One published base oil showed no limit up to 0.045.',
       unit='ratio', group='Rolling oil'),
    _m('roll_roughness', 'tribology.surface_finish.roll_roughness_rq_m', 'number',
       'Work-roll roughness Rq', 'Measured on the roll.', unit='um', group='Rolling oil'),
    _m('strip_roughness', 'tribology.surface_finish.strip_roughness_rq_m', 'number',
       'Strip roughness Rq', 'Measured on the strip.', unit='um', group='Rolling oil'),
    _m('closure_mu_b', 'tribology.friction_closure.mu_b', 'number',
       'Placeholder friction law: boundary friction', 'The friction law is a placeholder and '
       'not fitted; leave unknown unless you have a fit.', unit='ratio', group='Rolling oil'),
    _m('closure_mu_v', 'tribology.friction_closure.mu_v', 'number',
       'Placeholder friction law: film friction', 'See above.', unit='ratio',
       group='Rolling oil'),
    _m('closure_lambda0', 'tribology.friction_closure.lambda0', 'number',
       'Placeholder friction law: transition film ratio', 'See above.', unit='ratio',
       group='Rolling oil'),
    _m('closure_model', 'tribology.friction_closure.model', 'choice',
       'Which friction law to use with the oil film',
       'The standard choice is the placeholder law. The other law follows how much of the roll '
       'touches the strip on one published foil pass and needs your contact friction below.',
       choices=_choices(bt.CLOSURE_MODELS, CLOSURE_MODEL_WORDS), unknown='null',
       group='Rolling oil'),
    _m('closure_contact_friction', 'tribology.friction_closure.contact_friction', 'number',
       'Friction where roll and strip touch (needed for the second friction law)',
       'There is no published value for your mill: published values run from 0.013 to 0.1. '
       'Take it from your measured roll force or forward slip, or from a strip-drawing test '
       'with your oil and roll finish. The second law cannot run without it.', unit='ratio',
       group='Rolling oil'),
    _m('closure_valley_model', 'tribology.friction_closure.valley_model', 'choice',
       'Friction of the oil between the contacts',
       'Keep the constant value unless you entered the oil\'s high-pressure shear data.',
       choices=_choices(bt.VALLEY_MODELS, VALLEY_MODEL_WORDS), unknown='null',
       group='Rolling oil'),
    _m('closure_contact_ratio_curve', 'tribology.friction_closure.contact_ratio_curve', 'list',
       'Your own curve of touching share against film ratio',
       'Leave empty to use the published curve of one foil pass.',
       fields=(Field('film_ratio', 'Film ratio', unit='ratio'),
               Field('contact_ratio', 'Share of the surface touching', unit='ratio')),
       unknown='null', group='Rolling oil'),
    _m('closure_valley_film_curve', 'tribology.friction_closure.valley_film_curve', 'list',
       'Your own curve of oil film in the valleys against film ratio',
       'Leave empty to use the published curve of one foil pass.',
       fields=(Field('film_ratio', 'Film ratio', unit='ratio'),
               Field('valley_film_over_roughness', 'Valley film / roughness', unit='ratio')),
       unknown='null', group='Rolling oil'),
    _m('oil_inlet_temperature', 'tribology.inlet_temperature_k', 'number',
       'Oil temperature at the roll gap inlet', 'Battery foil plants report 40-45 °C.',
       unit='degc', group='Rolling oil'),
    _m('strip_entry_temperature', 'tribology.strip_entry_temperature_k', 'number',
       'Strip temperature entering the pass', 'Coil temperature before the pass.', unit='degc',
       group='Rolling oil'),
    _m('temperature_limit', 'tribology.temperature_limit_k', 'number',
       'Strip temperature limit to check against', 'For example a coil limit.', unit='degc',
       group='Rolling oil'),
    _m('oil_flash_point', 'tribology.oil_flash_point_k', 'number',
       'Flash point of the rolling oil', 'From the oil data sheet.', unit='degc',
       group='Rolling oil'),
    _m('oil_supply_temperature_cap', 'tribology.oil_supply_temperature_cap_k', 'number',
       'Highest oil supply temperature your site allows',
       'A site or insurer limit, if there is one.', unit='degc', group='Rolling oil'),
    _m('thermal_correction', 'tribology.thermal_correction', 'yesno',
       'Correct the oil film for inlet heating?', YESNO_HELP.strip(), group='Rolling oil'),
    _m('interface_conductance', 'tribology.interface_conductance_w_m2k', 'number',
       'Heat-transfer coefficient between strip and work roll in the roll gap',
       'Usually left empty: the tool then uses the oil film (oil conductivity over film '
       'thickness). Models use 25-40 kW/(m²·K); measured values span 7-800.', unit='w_m2k',
       group='Heat', lo_si=1e3, hi_si=1e9),
    _m('use_computed_heat_partition', 'tribology.use_computed_heat_partition', 'yesno',
       'Use the heat share the tool computes instead of the entered one?',
       'Normally no: the computed share comes from an unvalidated interface model.',
       group='Heat'),
    _m('use_computed_friction', 'tribology.use_computed_friction', 'yesno',
       'Replace the friction typed in by the placeholder friction law?',
       'Normally no: the law is not fitted.', group='Rolling oil'),
    _m('agc_gain', 'gauge_control.compensation_gain', 'number', 'Gauge-control compensation gain',
       'From the gauge-control commissioning sheet, 0 to 1.', unit='ratio',
       group='Gauge control'),
    _m('agc_bandwidth', 'gauge_control.bandwidth_hz', 'number', 'Cylinder bandwidth',
       'From the gauge-control commissioning sheet.', unit='hz', group='Gauge control'),
    _m('agc_filter', 'gauge_control.force_filter_hz', 'number', 'Force filter',
       'Leave unknown if there is none.', unit='hz', group='Gauge control'),
    _m('coil_inner', 'width_model.coil.inner_radius_m', 'number', 'Wound coil inner radius',
       'Sleeve or mandrel radius.', unit='mm', group='Coil and deflector'),
    _m('coil_outer', 'width_model.coil.outer_radius_m', 'number', 'Wound coil outer radius',
       'Full coil radius.', unit='mm', group='Coil and deflector'),
    _m('winding_tension', 'width_model.coil.winding_tension_pa', 'number',
       'Winding tension (stress)',
       'Rewind tension divided by the strip cross-section.', unit='mpa',
       group='Coil and deflector'),
    _m('coil_compaction', 'width_model.coil.compaction_factor', 'number', 'Coil compaction factor',
       'Analyst choice; leave unknown for the default 0.5.', unit='ratio',
       group='Coil and deflector'),
    _m('deflector_radius', 'width_model.deflector_roll_radius_m', 'number',
       'Deflector (or ironing) roll diameter after the gap', 'For the wrinkle check.',
       unit='mm_dia', group='Coil and deflector'),
    _m('grinding_traverse', 'width_model.grinding.traverse_speed_m_s', 'number',
       'Roll grinder traverse speed', 'From the grinder settings.', unit='mm_s',
       group='Coil and deflector'),
    _m('grinding_rotation', 'width_model.grinding.roll_rotation_hz', 'number',
       'Roll rotation on the grinder', 'Turns per second.', unit='hz', group='Coil and deflector'),
    _m('bite_model', 'model_options.bite_model', 'choice', 'Roll-gap model',
       'Keep the starting point\'s choice unless you know why. The reduced half-space foil '
       'model is an option, not checked on a mill: on the one published foil case it gives a '
       f'load of {round(bbench.RECORDED["BT-V1-HS"]["w_bar_rigid_strip"])} and the standard '
       f'foil model {round(bbench.RECORDED["BT-V1"]["w_bar"])}; the published 118 depends on a '
       'numerical detail the paper does not state.',
       choices=_choices(bd.BITE_MODELS, BITE_MODEL_WORDS), group='Model settings'),
    _m('shear_cap_factor', 'model_options.shear_cap_factor', 'number',
       'Largest friction stress as a share of the metal\'s shear strength',
       'Only used by the half-space foil model. 1 means friction can reach the shear strength.',
       unit='ratio', group='Model settings'),
    _m('bite_damping', 'model_options.bite_damping_transit_fraction', 'number',
       'Roll-gap damping fraction', 'A heuristic; the results without it are always shown.',
       unit='ratio', group='Model settings'),
    _m('max_radius_ratio', 'model_options.max_radius_ratio', 'number',
       'Flattening limit', 'Keep the default.', unit='ratio', group='Model settings'),
    _m('cells', 'model_options.cells', 'number', 'Roll-gap cells', 'Keep the default.',
       unit='count', group='Model settings'),
    _m('buckling_model', 'model_options.buckling_model', 'choice',
       'Also compute waves with a wavelength search?',
       'Slower (a second or two). Adds the band height at which the strip would start to wave, '
       'the wavelength, a rough wave height and whether the band would lie flat on a table, '
       'beside the standard result; the standard result is unchanged.',
       choices=_choices(bd.BUCKLING_MODELS, BUCKLING_MODEL_WORDS), group='Model settings'),
    _m('thermal_sensitivity', 'model_options.thermal_sensitivity', 'choice',
       'Heat-share sensitivity table', 'How much is recomputed for the sensitivity table. The '
       'quick run turns it off.', choices=_choices(bthermal.MODES, THERMAL_SENS_WORDS),
       group='Model settings'),
    _m('numerics_cell', 'width_model.numerics.axial_cell_m', 'number',
       'Roll temperature grid: cell along the barrel', 'Keep the default.', unit='mm',
       group='Model settings'),
    _m('numerics_radial', 'width_model.numerics.radial_cells', 'number',
       'Roll temperature grid: radial cells', 'Keep the default.', unit='count',
       group='Model settings'),
    _m('numerics_step', 'width_model.numerics.time_step_s', 'number',
       'Roll temperature grid: time step', 'Keep the default.', unit='s',
       group='Model settings'),
)

MEASURE_GROUP = 'Flatness and gauge measurement'


EVENT_OIL_WORDS = {
    'held': 'No, the oil keeps coming (a lubrication row stays on, or oil stays on the roll)',
    'follows_valves': 'Yes, the oil on that lane stops at once with the cooling'}


def _meas(id_, key, kind, wording, help_, **kw):
    kw.setdefault('unknown', 'null')
    return _q(id_, 'mill', MEASURE_GROUP, key, kind, wording, help_, **kw)


SHAPEMETER_HELP = (' From the shapemeter data sheet or its configuration. Published examples: '
                   'flatness rolls with zones of 26 or 52 mm, rotors of 25 to 100 mm (vendor '
                   'figures, not checked by the tool).')
MEASUREMENT_QUESTIONS = (
    _meas('shapemeter_zone_width', 'measurement.shapemeter.zone_width_m', 'number',
          'How wide is one measuring zone of your flatness roll?',
          'The width of one zone across the strip.' + SHAPEMETER_HELP, unit='mm'),
    _meas('shapemeter_zone_count', 'measurement.shapemeter.zone_count', 'number',
          'How many zones does it have?',
          'All zones across the roll, edge zones included. The zones are centred where the '
          'tool puts the strip centre.' + SHAPEMETER_HELP, unit='count'),
    _meas('shapemeter_edge_zone_width', 'measurement.shapemeter.edge_zone_width_m', 'number',
          'Narrower zones at the strip edges: their width',
          'Only if the zones at both ends are narrower than the others. Leave it at "Don\'t '
          'know" when all zones are the same.', unit='mm'),
    _meas('shapemeter_edge_zone_count', 'measurement.shapemeter.edge_zone_count_per_side',
          'number', 'Narrower zones at the strip edges: how many at each side',
          'The number of narrower zones at each end (0 when all zones are the same).',
          unit='count'),
    _meas('shapemeter_spreading', 'measurement.shapemeter.neighbour_spreading_fraction',
          'number', "Share of a zone's signal that spreads to each neighbour",
          'Only if your vendor states it (one vendor quotes at most 12.5 % to each side). Leave '
          'it empty or at 0 otherwise: the tool then assumes no spreading.', unit='percent'),
    _meas('shapemeter_resolution', 'measurement.shapemeter.resolution_i_units', 'number',
          'Smallest flatness difference your system shows',
          'From the vendor or your level-2 settings. Without it the tool uses its own 2 I-unit '
          'level for a band (a vendor figure of about 0.5 I-units is quoted in the guide, never '
          'used as a default).', unit='i_units'),
    _meas('shapemeter_temperature_compensated', 'measurement.shapemeter.temperature_compensated',
          'yesno', 'Does it correct for strip temperature?',
          'Some flatness systems remove the effect of a temperature difference across the '
          'strip. Only matters when you also give a strip temperature scan.'),
    _meas('gauge_spot_length', 'measurement.thickness_gauge.spot_length_m', 'number',
          'The thickness gauge: spot length along the strip',
          'The length of strip the gauge looks at, along the rolling direction. From the gauge '
          'data sheet. With the gauge control it can be at most twice the distance from the '
          'roll gap to the gauge (the spot is centred on the gauge).', unit='mm'),
    _meas('gauge_time_constant', 'measurement.thickness_gauge.time_constant_s', 'number',
          'The thickness gauge: response time',
          'The time constant of its signal (foil gauges respond in under about 10 ms, a vendor '
          'figure). From the data sheet or the gauge settings.', unit='ms'),
    _meas('gauge_sample_interval', 'measurement.thickness_gauge.sample_interval_s', 'number',
          'The thickness gauge: time between readings',
          'How often the recorded gauge signal is stored. Leave it at "Don\'t know" if not '
          'known.', unit='ms'),
    _meas('gauge_position', 'measurement.thickness_gauge.position_m', 'number',
          'The thickness gauge: where it sits across the strip',
          'Measured from the strip edge nearest the first coolant nozzle. "Don\'t know" means '
          'the strip centre.', unit='pos_mm'),
    _meas('gauge_spot_width', 'measurement.thickness_gauge.spot_width_m', 'number',
          'The thickness gauge: spot width across the strip',
          'The width the gauge looks at across the strip. "Don\'t know" treats it as a point.',
          unit='mm'),
    _meas('strip_temperature_scan', 'width_model.strip_temperature', 'list',
          'Strip temperature across the width, measured after the roll gap',
          'A line-scan pyrometer or contact probe reading across the strip (aluminium is hard '
          'to read with a pyrometer: check the emissivity setting). At least three points. The '
          'tool uses it as you give it; it does not work out the strip temperature itself.',
          fields=(Field('position', 'Position', unit='pos_mm'),
                  Field('temperature', 'Temperature', unit='degc'))),
    _meas('roll_profile_scan', 'width_model.roll_ground_profile', 'list',
          'Measured roll profile from the grinder',
          'From the grinder report of the work roll: the deviation of the RADIUS from the '
          'intended shape (half of a diameter deviation; positive = a larger roll), at least '
          'five points. Positions from the barrel end where nozzle 1 is. The tool removes the '
          'smooth crown and keeps the local marks.',
          fields=(Field('position', 'Position from the barrel end at nozzle 1', unit='mm'),
                  Field('deviation', 'Radius deviation', unit='um_radius'))),
    _meas('friction_stripes', 'width_model.friction_stripe_screen.stripes', 'list',
          'A place where the oil film or roll surface is known to differ',
          'For example a worn or coated band of the roll, or a blocked oil nozzle: where it is, '
          'how wide (half-peak width), and how much higher (+) or lower (-) the friction is '
          'there, as a share of the friction of the pass. A rough estimate only; it never '
          'changes the scores.',
          fields=(Field('position_m', 'Position', unit='pos_mm'),
                  Field('half_peak_width_m', 'Width', unit='mm'),
                  Field('friction_change_fraction', 'Friction change', unit='percent'),
                  Field('label', 'Note', kind='text')), unknown='empty'),
    _meas('spray_wetted_arc', 'width_model.spray_wetted_arc_rad', 'number',
          'How much of the roll circumference do the sprays wet?',
          'The angle of the roll surface the coolant sprays cover, from the header drawing. '
          'Used only to state what kind of spray cooling value you entered.', unit='deg'),
    # SPEC22: the nozzle data sheet (minimum; refined in the Phase 2 app package)
    _meas('nozzle_fan_pattern', 'width_model.spray_header.footprint_profile', 'choice',
          'How is the spray spread across the fan?',
          'From the nozzle data sheet. "Stronger in the middle" uses a stand-in shape: no '
          'measured fan profile is published.',
          choices=_choices(rt.FOOTPRINT_PROFILES, FAN_PATTERN_WORDS)),
    _meas('nozzle_pattern_width', 'width_model.spray_header.footprint_width_m', 'number',
          'Pattern width along the roll at the nozzle\'s distance',
          'From the nozzle maker\'s table (spray width at your spray distance). Leave it empty '
          'to use the width worked out from the spray angle and distance.', unit='mm',
          hi_si=5.0),
    _meas('nozzle_flow_exponent', 'width_model.spray_header.htc_flow_exponent', 'number',
          'How does cooling follow the flow of a nozzle?',
          'Leave it empty ("in proportion", power 1) unless you know. Published values are a '
          'power of 0.5 to 1.0 of the flow, for water sprays and one oil simulation.',
          unit='ratio', lo_si=0.5, hi_si=1.0),
    # SPEC30 package 12: a header fed from one end (the engine's package 7), kept only when
    # answered; the far end's pressure turns into the flow of each nozzle
    _meas('spray_feed_end', 'width_model.spray_header.feed.end', 'choice',
          'Where is the spray header fed?',
          'From the header drawing: where the coolant pipe joins the header. Nozzle 1 is at the '
          'barrel end the drawing counts from.',
          choices=_choices(bsr.FEED_ENDS, FEED_END_CHOICE_WORDS)),
    _meas('spray_feed_fall', 'width_model.spray_header.feed.pressure_fall_fraction', 'number',
          'How much lower is the pressure at the far end?',
          'From two pressure gauges or the header maker: the drop from the fed point to the '
          'farthest nozzle, in % of the fed pressure.',
          unit='percent', show_if=('spray_feed_end', bsr.FEED_ENDS)),
)
RATE_HELP = (' From tensile tests at two or more speeds or temperatures of your alloy. Enter it '
             'with the temperature softening below, or not at all: one without the other biases '
             'every roll force.')
PHASE1_QUESTIONS = (
    _meas('pass_records', 'measurement.pass_records', 'list',
          'Rolling force and forward slip you have logged for this pass',
          'From the mill log of this pass (up to 8 coils): the rolling force, and if you have '
          'them the forward slip (strip speed over roll speed, minus 1) and the torque of one '
          'work roll. The tool works out which friction each one corresponds to; it changes '
          'nothing in the case.',
          fields=(Field('label', 'Coil or note', kind='text'),
                  Field('separating_force_n', 'Rolling force', unit='kn'),
                  Field('forward_slip_fraction', 'Forward slip', unit='percent', optional=True),
                  Field('torque_per_work_roll_nm', 'Torque per work roll', unit='knm',
                        optional=True),
                  Field('exit_speed_m_s', 'Strip speed', unit='m_min', optional=True))),
    _meas('rate_sensitivity', 'hardening.rate_temperature.rate_sensitivity', 'number',
          'How much the metal\'s strength rises with rolling speed (rate exponent)',
          'One laboratory measurement on 16 µm foil gives 0.027, at speeds about five decades '
          'below rolling; two other published sources disagree with it by a factor of three to '
          'seven, and none was measured on hard foil alloys at rolling rates, so the effect is '
          'an extrapolation.' + RATE_HELP,
          unit='ratio'),
    _meas('rate_reference', 'hardening.rate_temperature.reference_strain_rate_per_s', 'number',
          'Strain rate of the tests that exponent comes from',
          'The deformation speed of those tensile tests (1/s); one published set ends at 0.01.',
          unit='per_s'),
    _meas('temperature_softening', 'hardening.rate_temperature.temperature_coefficient_per_k',
          'number', 'How much the strength falls per degree of temperature',
          'Published hot strengths of foil alloys fall by about 0.15 to 0.19 % per kelvin '
          'between room temperature and 150 °C.' + RATE_HELP, unit='percent_per_k'),
    _meas('rate_reference_temperature', 'hardening.rate_temperature.reference_temperature_k',
          'number', 'Temperature of the tests those values come from',
          'Usually room temperature.', unit='degc'),
    _meas('use_rate_temperature', 'hardening.rate_temperature.use_rate_temperature', 'yesno',
          'Apply the speed and temperature factor to the roll forces?',
          'Normally no: the factor is then shown beside the forces only. Yes needs "Use the '
          'computed flow stress" of the hardening law as well.'),
    _meas('spray_arcs', 'width_model.circumferential_layout.spray_arcs', 'list',
          'Where around the roll the sprays hit',
          'Each spray band around the roll: where it starts, in degrees after the roll gap in '
          'the direction of rotation, and how long it is. From the header drawing. With it the '
          'tool shows the roll surface temperature within one turn.',
          fields=(Field('start_rad', 'Start after the roll gap', unit='deg'),
                  Field('arc_rad', 'Length', unit='deg'))),
)
MEASUREMENT_SECTIONS = ('measurement.shapemeter', 'measurement.thickness_gauge')
# optional sub-objects the add-on questions fill: all their questions "Don't know" -> null;
# otherwise their required answers are needed and unanswered optional keys take the defaults
PHASE2_SECTIONS = ('width_model.coil_winding.radial_law', 'width_model.coil_winding.ironing_roll',
                   'width_model.span_alignment.entry_span', 'width_model.span_alignment.exit_span',
                   'foil_gauge_control.speed', 'foil_gauge_control.reels.entry',
                   'foil_gauge_control.reels', 'width_model.flatness_control',
                   'width_model.zone_step_test', 'width_model.local_coupling',
                   'width_model.coil_winding', 'width_model.coil_thermal',
                   'width_model.span_alignment', 'foil_gauge_control')
# SPEC23 package 11: sub-objects first (a crown or entry profile without answers is not described)
PHASE3A_SECTIONS = ('width_model.roll_stack.work_roll_ground_camber',
                    'width_model.roll_stack.backup_roll_ground_camber',
                    'width_model.roll_stack.entry_profile', 'width_model.roll_stack',
                    'width_model.roll_ends', 'width_model.spray_rows', 'width_model.lateral_flow',
                    'mill_limits')
OPTIONAL_SECTIONS = MEASUREMENT_SECTIONS + ('hardening.rate_temperature',
                                            'width_model.circumferential_layout') \
    + PHASE2_SECTIONS + PHASE3A_SECTIONS
# list questions stored as parallel arrays of one case object: key -> ({field: array}, defaults)
PARALLEL_LISTS = {
    'width_model.strip_temperature': ({'position': 'positions_m', 'temperature': 'temperature_k'},
                                      {'expansion_coefficient_per_k': None,
                                       'provenance': 'entered in the band app'}),
    'width_model.roll_ground_profile': ({'position': 'positions_m',
                                         'deviation': 'radius_deviation_m'},
                                        {'detrend_order': 4, 'rolls_carrying': 1,
                                         'provenance': 'entered in the band app'}),
    'width_model.roll_stack.entry_flatness_i_units': ({'x_m': 'x_m', 'i_units': 'i_units'}, {}),
}

# ============================================================================= add-on groups
# What a person may have beyond the three steps, one group each (the owner's standing
# requirement: grouped by what the person has, not by model). id, title, one-line help, questions.
# ================================================================ Phase 2 inputs (SPEC19 pkg 15)
# All optional, all "Don't know" by default, none ask-first, none moves the trust level. A
# section whose questions are all unknown stays null; the stack law and the contact friction of
# the second friction law have NO preset value: the question says what to measure.
ZONE_SIZE_KEY = 'nozzles_per_valve'     # app-only key, turned into control_zone_nozzles
VALVE_LEVELS = {'on_off': [0.0, 1.0], 'three': [0.0, 0.5, 1.0],
                'five_percent': [round(i * 0.05, 2) for i in range(21)]}
IRONING_COVER_WORDS = {'steel': 'Steel', 'rubber': 'Rubber-covered'}       # issue 95
STACK_LAW_WORDS = {'constant': 'One stiffness at every pressure (from a press test)',
                   'ratio_of_hoop_modulus': 'A fraction of the foil\'s own stiffness',
                   'pfeiffer': 'Stiffening with pressure (two numbers from a press test)',
                   # SPEC29 package 19: the one published law (wound_roll.PUBLISHED_STACK_LAWS)
                   'published_law': 'The published law for 13 µm foil (one measurement)'}
STACK_PUBLISHED_HELP = (' Or choose "The published law for 13 µm foil": the one measured stack '
                        'law for wound aluminium foil (13 µm oily foil, on loading), valid from '
                        '0.4 to 3.8 MPa of coil pressure, one measurement at one gauge; outside '
                        'that range or gauge the result says so.')
STACK_HELP = (' One measured law for oily aluminium foil is published (13 µm foil, 0.4 to 3.8 '
              'MPa, one measurement); for other foil use your own press test of a stack of your '
              'foil. The tool never fills in a number of a press test.')
FC_NEEDS = ' Needs a flatness roll (the loop reads its zones).'
# issue 95: the flatness target. The first answer is an app-only key: "Loose edges" with its number
# becomes ``target_edge_i_units``, the other answers leave the case without a target
TARGET_SHAPE_KEY = 'target_shape'
TARGET_SHAPE_WORDS = {'flat': 'Flat', 'loose_edges': 'Loose edges'}
PHASE2_QUESTIONS = (
    # the flatness control on the sprays, and a zone step test (both read the shapemeter)
    _meas('valve_levels_kind', 'width_model.flatness_control.valve_levels', 'choice',
          'How your spray valves are switched by the flatness control',
          'From the flatness control settings: valves that are only on or off, valves with three '
          'steps, or valves set in 5 % steps.' + FC_NEEDS,
          choices=((VALVE_LEVELS['on_off'], 'On or off'),
                   (VALVE_LEVELS['three'], 'Off, half or full'),
                   (VALVE_LEVELS['five_percent'], 'In 5 % steps'))),
    _meas('valve_min_on', 'width_model.flatness_control.minimum_on_time_s', 'number',
          'Shortest time a valve stays on', 'From the valve or control settings (the dwell '
          'time).', unit='s'),
    _meas('valve_min_off', 'width_model.flatness_control.minimum_off_time_s', 'number',
          'Shortest time a valve stays off', 'From the valve or control settings.', unit='s'),
    _meas('flatness_dead_band', 'width_model.flatness_control.dead_band_i_units', 'number',
          'Flatness error the control leaves alone (its dead band)',
          'From the flatness control settings, in I-units.', unit='i_units'),
    _meas('flatness_target', 'width_model.flatness_control.' + TARGET_SHAPE_KEY, 'choice',
          'Is the flatness target flat, or set for loose edges?',
          'Foil is often rolled with loose edges on purpose, against edge cracks and strip '
          'breaks. From the target curve of the flatness control.',
          choices=_choices(('flat', 'loose_edges'), TARGET_SHAPE_WORDS)),
    _meas('flatness_target_edge', 'width_model.flatness_control.' + bw.FC_TARGET_EDGE, 'number',
          'How loose are the edges in the target?',
          'The edge against the middle of the strip, in I-units. One foil mill used 30 on two '
          'layers of 6.5 µm. The tool draws a smooth curve from the middle to the edges.',
          unit='i_units', lo_si=1e-9, hi_si=200.0,
          show_if=('flatness_target', ('loose_edges',))),
    _meas('control_zone_size', 'width_model.flatness_control.' + ZONE_SIZE_KEY, 'number',
          'Nozzles switched together by one valve',
          'Leave it at "Don\'t know" when each nozzle has its own valve. The drawing shows the '
          'valves as brackets over the nozzle row.', unit='count', lo_si=1, hi_si=12),
    _meas('flatness_control_interval', 'width_model.flatness_control.control_interval_s',
          'number', 'How often the flatness control acts',
          'The control cycle time from the control settings (the tool uses 2 s if unknown).',
          unit='s'),
    _meas('shapemeter_distance', 'width_model.flatness_control.shapemeter_distance_m', 'number',
          'Distance from the roll gap to the flatness roll',
          'Measured along the strip. The reading then lags behind the roll gap by the time the '
          'strip needs for it.', unit='m'),
    _meas('flatness_display_filter', 'width_model.flatness_control.display_time_constant_s',
          'number', 'Filter time of the flatness reading',
          'From the shapemeter settings (0 if the reading is not filtered).', unit='s'),
    _meas('step_test_nozzles', 'width_model.zone_step_test.nozzle_indices', 'numbers',
          'A test you ran: the nozzles of the spray zone you closed',
          'Nozzle numbers (1 = first nozzle). The tool then shows what the flatness roll would '
          'read when that zone is closed, and the response time a fit would give.' + FC_NEEDS,
          unit='nozzle_no', unknown='empty'),
    _meas('step_test_hold', 'width_model.zone_step_test.hold_s', 'number',
          'How long the zone stayed closed', 'From the test record.', unit='s'),
    _meas('step_test_filter', 'width_model.zone_step_test.display_time_constant_s', 'number',
          'Filter time of the flatness reading during the test',
          'From the shapemeter settings at the time of the test.', unit='s'),
    # the oil and the metal across the width (in the oil group)
    _meas('inlet_weight', 'width_model.local_coupling.inlet_roll_temperature_weight', 'number',
          'How much the roll warms the oil entering the roll gap',
          '0 = the oil enters at the strip temperature, 1 = at the roll temperature. Nobody '
          'has measured it; the tool shows both ends of the range beside its result.',
          unit='ratio', lo_si=0.0, hi_si=1.0),
    _meas('softening_per_kelvin', 'width_model.local_coupling.'
          'flow_stress_temperature_coefficient_per_k', 'number',
          'How much softer your foil gets per degree warmer',
          'From tensile tests of your alloy at two temperatures (published: about 0.15 % per K '
          'for a 1100 alloy, derived from two strengths).', unit='percent_per_k'),
    _meas('oil_flow_per_nozzle', 'width_model.local_coupling.oil_flow_per_nozzle_m3_s', 'number',
          'Oil flow of one spray nozzle', 'From the spray header data or the pump flow divided '
          'by the number of nozzles.', unit='l_min'),
    _meas('event_oil_supply', 'width_model.local_coupling.event_oil_supply', 'choice',
          'When a spray zone closes, does the oil on that lane stop too?',
          'If you do not know, leave it: the tool then keeps the oil as before and still shows '
          'both answers for the valve events; with rows of the spray bar entered (under the '
          'spray nozzles) the rows that stay on decide it. It matters only with an oil flow per '
          'nozzle.',
          choices=_choices(('held', 'follows_valves'), EVENT_OIL_WORDS)),
    # the coil: build-up, stack press test, ironing roll, cooling
    _meas('stack_law_kind', 'width_model.coil_winding.radial_law.kind', 'choice',
          'How stiff a stack of your foil is (from a press test)',
          'Press a stack of your foil, as it comes off the mill, and record how much it '
          'compresses.' + STACK_PUBLISHED_HELP + ' The tool never fills in a number of a press '
          'test.',
          choices=_choices(('constant', 'ratio_of_hoop_modulus', 'pfeiffer', 'published_law'),
                           STACK_LAW_WORDS)),
    _meas('stack_modulus', 'width_model.coil_winding.radial_law.radial_modulus_pa', 'number',
          'Stiffness of the stack', 'From your press test.' + STACK_HELP, unit='mpa',
          show_if=('stack_law_kind', ('constant',))),
    _meas('stack_ratio', 'width_model.coil_winding.radial_law.ratio', 'number',
          'How many times softer the stack is than the foil itself',
          'From your press test.' + STACK_HELP, unit='ratio', lo_si=1.0,
          show_if=('stack_law_kind', ('ratio_of_hoop_modulus',))),
    _meas('stack_k1', 'width_model.coil_winding.radial_law.k1_pa', 'number',
          'Press test: the pressure scale of the stiffening', 'From your press test.'
          + STACK_HELP, unit='kpa', show_if=('stack_law_kind', ('pfeiffer',))),
    _meas('stack_k2', 'width_model.coil_winding.radial_law.k2', 'number',
          'Press test: how fast the stack stiffens', 'From your press test.' + STACK_HELP,
          unit='ratio', show_if=('stack_law_kind', ('pfeiffer',))),
    _meas('core_stiffness', 'width_model.coil_winding.core_stiffness_pa', 'number',
          'Stiffness of the winding core', 'From the core maker; leave it unknown for a steel '
          'core (taken as rigid).', unit='gpa'),
    _meas('winding_taper', 'width_model.coil_winding.tension_taper', 'list',
          'Winding tension against coil size (taper)',
          'From the winder settings: the winding tension at two or more coil radii.',
          fields=(Field('radius_m', 'Coil radius', unit='mm'),
                  Field('tension_pa', 'Winding tension', unit='mpa'))),
    _meas('ironing_roll_load', 'width_model.coil_winding.ironing_roll.load_per_width_n_m',
          'number', 'Load of the ironing roll on the coil', 'From the winder settings: the '
          'force per metre of roll width.', unit='kn_per_m'),
    # issue 95: the published rule takes the friction between laps, not roll and foil
    _meas('ironing_roll_traction', 'width_model.coil_winding.ironing_roll.traction_coefficient',
          'number', 'Friction between one lap of foil and the next, under the ironing roll',
          'Not published for oily foil; 0.1 is a common first guess.', unit='ratio'),
    _meas('ironing_roll_diameter', 'width_model.coil_winding.ironing_roll.diameter_m', 'number',
          'Diameter of the ironing roll',
          'From the roll drawing. With it the tool estimates the air the roll lets into the '
          'coil, and checks the roll as a source of a repeating mark.', unit='mm'),
    _meas('ironing_roll_cover', 'width_model.coil_winding.ironing_roll.cover', 'choice',
          'Surface of the ironing roll', 'Steel, or covered with rubber.',
          choices=_choices(('steel', 'rubber'), IRONING_COVER_WORDS)),
    _meas('ironing_roll_cover_modulus', 'width_model.coil_winding.ironing_roll.cover_modulus_pa',
          'number', 'Stiffness (modulus) of the roll cover',
          'From the roll maker.', unit='mpa',
          show_if=('ironing_roll_cover', ('rubber',))),
    _meas('coil_surface_htc', 'width_model.coil_thermal.surface_htc_w_m2k', 'number',
          'How fast the coil surface gives off heat',
          'About 5 to 15 for a coil standing in still air (a textbook range).', unit='w_m2k'),
    _meas('coil_ambient', 'width_model.coil_thermal.ambient_temperature_k', 'number',
          'Temperature where the coil stands', 'The hall or store temperature.', unit='degc'),
    _meas('strip_conductivity', 'width_model.coil_thermal.strip_conductivity_w_mk', 'number',
          'Heat conductivity of your alloy', 'From the alloy data sheet (about 220 for '
          'aluminium of the 1xxx series).', unit='w_mk'),
    _meas('coil_gap_medium', 'width_model.coil_thermal.gap_medium', 'choice',
          'What fills the gap between the laps', 'Rolling oil, or air in a dry coil.',
          choices=(('oil', 'Rolling oil'), ('air', 'Air'))),
    _meas('coil_gap', 'width_model.coil_thermal.interlayer_gap_m', 'number',
          'Gap between the laps', 'About the roughness of the foil; leave unknown only when the '
          'winding above is computed with air.', unit='um'),
    # a roller alignment survey
    _meas('entry_misalignment', 'width_model.span_alignment.entry_span.misalignment_m_per_m',
          'number', 'Entry side: misalignment of the roller before the mill',
          'From your last alignment survey, in mm per metre of roller length.',
          unit='mm_per_m'),
    _meas('entry_taper', 'width_model.span_alignment.entry_span.taper_radius_difference_m',
          'number', 'Entry side: difference in roller radius from end to end',
          'From the survey or a diameter check of the roller.', unit='um'),
    _meas('entry_roller_radius', 'width_model.span_alignment.entry_span.roller_radius_m',
          'number', 'Entry side: roller diameter', 'From the drawing.', unit='mm_dia'),
    _meas('exit_misalignment', 'width_model.span_alignment.exit_span.misalignment_m_per_m',
          'number', 'Exit side: misalignment of the roller after the mill',
          'From your last alignment survey.', unit='mm_per_m'),
    _meas('exit_taper', 'width_model.span_alignment.exit_span.taper_radius_difference_m',
          'number', 'Exit side: difference in roller radius from end to end',
          'From the survey or a diameter check of the roller.', unit='um'),
    _meas('exit_roller_radius', 'width_model.span_alignment.exit_span.roller_radius_m',
          'number', 'Exit side: roller diameter', 'From the drawing.', unit='mm_dia'),
    # gauge control and coil run-out
    _meas('gap_mode', 'foil_gauge_control.gap_mode', 'choice',
          'How the roll gap is held on this pass',
          'From the mill\'s gauge control: constant rolling force, a held gap position, or a '
          'mill stiffness you enter.',
          choices=(('constant_force', 'Constant rolling force'),
                   ('position', 'Held gap position'),
                   ('supplied_modulus', 'With a mill stiffness I enter'))),
    # issue 65: the stiffness of the choice "With a mill stiffness I enter", asked only with it
    _meas('gap_mill_stiffness', 'foil_gauge_control.effective_mill_modulus_n_m', 'number',
          'Mill stiffness for the gauge control',
          'The force needed to open the loaded roll gap by 1 mm. From the mill builder\'s data '
          'or a stiffness test of your mill. Needed when the gap is held with a mill stiffness '
          'you enter; it is not filled in for you.', unit='kn_mm', lo_si=0.0, hi_si=1e12,
          show_if=('gap_mode', ('supplied_modulus',))),
    _meas('gauge_distance', 'foil_gauge_control.gauge_distance_m', 'number',
          'Distance from the roll gap to the thickness gauge', 'Measured along the strip, to '
          'the centre of the gauge spot (at least half the spot length).',
          unit='m'),
    _meas('gauge_response', 'foil_gauge_control.gauge_time_constant_s', 'number',
          'Response time of the gauge signal used by the control',
          'Leave it unknown when you described the thickness gauge above.', unit='ms'),
    _meas('tension_loop_bandwidth', 'foil_gauge_control.tension_loop_bandwidth_hz', 'number',
          'How fast the entry tension follows its set value', 'From the tension controller '
          'settings (its bandwidth).', unit='hz'),
    _meas('tension_trim_limit', 'foil_gauge_control.tension_trim_limit_fraction', 'number',
          'Largest tension trim the gauge control may use', 'As a share of the set tension.',
          unit='percent'),
    _meas('smith_predictor', 'foil_gauge_control.smith_predictor', 'yesno',
          'Does the gauge control allow for the gauge distance (a Smith predictor)?',
          'From the control description.'),
    _meas('speed_ramp_limit', 'foil_gauge_control.speed.ramp_limit_m_s2', 'number',
          'Fastest speed change the gauge control may ask for', 'From the drive settings.',
          unit='m_s2'),
    _meas('reel_coil_radius', 'foil_gauge_control.reels.entry.coil_radius_m', 'number',
          'Entry coil: diameter at the start', 'Of the coil being unwound.', unit='mm_dia'),
    _meas('reel_core_radius', 'foil_gauge_control.reels.entry.core_radius_m', 'number',
          'Entry coil: core diameter', 'Of the coil being unwound.', unit='mm_dia'),
    _meas('reel_motor_inertia', 'foil_gauge_control.reels.entry.motor_inertia_kg_m2', 'number',
          'Entry reel: motor and mandrel inertia', 'From the drive data sheet, at the motor '
          'shaft (the mandrel\'s own inertia divided by the gear ratio squared).',
          unit='kg_m2'),
    _meas('reel_runout', 'foil_gauge_control.reels.entry.runout_m', 'number',
          'Entry coil: run-out', 'How far the coil surface moves in and out per turn, from a '
          'dial gauge.', unit='mm'),
    _meas('reel_regulator', 'foil_gauge_control.reels.entry.regulator', 'choice',
          'Entry reel: does a tension regulator act on the reel?', 'From the drive settings.',
          choices=(('none', 'No'), ('direct', 'Yes'))),
    _meas('reel_regulator_bandwidth', 'foil_gauge_control.reels.entry.regulator_bandwidth_hz',
          'number', 'Entry reel: how fast the tension regulator acts',
          'From the drive settings (its bandwidth).', unit='hz',
          show_if=('reel_regulator', ('direct',))),
    _meas('ripple_pitches', 'foil_gauge_control.ripple_pitches_m', 'numbers',
          'Gauge ripple pitches you measured', 'Distances between gauge marks along the strip, '
          'from the gauge record.', unit='mm', unknown='empty'),
)

# ================================================================ Phase 3a inputs (SPEC23 pkg 11)
# All optional, all "Don't know" by default, none ask-first, none moves the trust level. Nothing
# without a published value is filled in: a required value the tool needs (the bearing and
# bending centres of the roll model) is asked with where to look it up, never preset.
ML_HELP = (' From the mill\'s data sheet. "Don\'t know" leaves it unchecked: an unknown limit is '
           'not taken as unlimited.')
RANGE_HELP = ' Enter the lowest and the highest value, separated by a comma.'
DRAWING_HELP = (' No typical value is filled in: the tool needs your drawing for it.')
ROW_ROLE_WORDS = {'basic': 'Basic row (stays on, follows the strip width)',
                  'selective': 'Selective row (switched by the flatness zones)',
                  'edge': 'Edge row (narrow nozzles at the strip edges)',
                  'hot_edge': 'Hot-edge row (outside the strip edge)'}
ROW_SIDE_WORDS = {'not_stated': 'Not stated', 'entry': 'Entry side', 'exit': 'Exit side'}
ROW_STAYS_ON = (('by_role', 'As its kind of row'), ('yes', 'Yes, stays on'),
                ('no', 'No, closes with its zone'))
HELD_WORDS = {'screw_load': 'The load (the screws hold the force)',
              'screw_position': 'The screw position',
              'centre_gauge': 'The gauge (the gauge control holds it)'}
BENDING_REACTION_WORDS = {'housing': 'On the mill housing (the published model\'s layout)',
                          'backup_chock': 'On the backup-roll chocks'}
CAMBER_FORM_WORDS = {'parabolic': 'A ground crown (enter it below; 0 for a roll ground flat)',
                     'roll_ground_profile': 'The measured roll profile of the grinder report '
                                            '(under "A roll grinder report")'}
ENTRY_FORM_WORDS = {'parabolic': 'A crown I enter below',
                    'from_entry_crown': 'The entry strip crown I gave under "What are you '
                                        'rolling?"'}
PINHOLE_GRADE_WORDS = {'ultra_high': 'Ultra-high grade', 'high': 'High grade',
                       'ordinary': 'Ordinary grade'}
PHASE3A_QUESTIONS = (
    # the mill's data sheet (mill_limits)
    _meas('ml_max_force', 'mill_limits.max_separating_force_n', 'number',
          'Largest rolling force of the mill',
          'The total roll force over both sides.' + ML_HELP, unit='kn'),
    _meas('ml_max_torque', 'mill_limits.max_torque_per_work_roll_nm', 'number',
          'Largest torque per work roll',
          'At one work roll, on the roll shaft (not the motor shaft).' + ML_HELP, unit='knm'),
    _meas('ml_drive_power', 'mill_limits.main_drive_power_curve', 'list',
          'Main drive power against roll speed',
          'One row for one value (the motor power up to the top roll speed), or a short table '
          'of roll speed and power from the drive\'s data sheet, speeds rising. Motor power on '
          'the motor shaft; the tool never extends the table beyond its last speed.' + ML_HELP,
          fields=(Field('roll_surface_speed_m_s', 'Up to roll speed', unit='m_min'),
                  Field('max_motor_power_w', 'Motor power', unit='kw'))),
    _meas('ml_drive_efficiency', 'mill_limits.drive_efficiency', 'number',
          'Efficiency of the main drive (motor to roll)',
          'From the drive\'s data sheet. "Don\'t know": the tool counts no drive losses and says '
          'so beside the power check.', unit='percent', lo_si=1e-6, hi_si=1.0),
    _meas('ml_max_roll_speed', 'mill_limits.max_roll_surface_speed_m_s', 'number',
          'Highest roll surface speed',
          'A data sheet\'s "rolling speed" may mean either the roll surface speed or the strip '
          'speed: enter it here when it is the roll speed, below when it is the strip '
          'speed.' + ML_HELP, unit='m_min'),
    _meas('ml_max_strip_speed', 'mill_limits.max_exit_speed_m_s', 'number',
          'Highest strip speed after the mill',
          'A data sheet\'s "rolling speed" may mean either the roll surface speed or the strip '
          'speed: enter it here when it is the strip speed.' + ML_HELP, unit='m_min'),
    _meas('ml_unwind_range', 'mill_limits.entry_reel_tension_range_n', 'numbers',
          'Unwind reel: lowest and highest steady tension',
          'The tension force over the whole strip width. The lowest steady tension matters most '
          'for foil. Many listings give tension in kgf: multiply by 9.81 for N.' + RANGE_HELP
          + ML_HELP, unit='n'),
    _meas('ml_rewind_range', 'mill_limits.exit_reel_tension_range_n', 'numbers',
          'Rewind reel: lowest and highest steady tension',
          'The tension force over the whole strip width. The lowest steady tension matters most '
          'for foil. Many listings give tension in kgf: multiply by 9.81 for N.' + RANGE_HELP
          + ML_HELP, unit='n'),
    _meas('ml_bending_range', 'mill_limits.bending_force_range_n_per_chock', 'numbers',
          'Work-roll bending: most negative and most positive force per chock',
          'Positive bending pushes the work-roll ends apart and opens the roll gap at the barrel '
          'ends; negative bending closes it. A listing\'s "per side" usually means per chock: '
          'check with the bender drawing.' + RANGE_HELP + ML_HELP, unit='kn_per_chock'),
    _meas('ml_tilt_range', 'mill_limits.screw_position_difference_range_m', 'numbers',
          'Tilt: smallest and largest screw position difference',
          'Far side minus near side (the near side is the barrel end where nozzle 1 is); '
          'positive opens the far end.' + RANGE_HELP + ML_HELP, unit='um'),
    _meas('ml_work_roll_range', 'mill_limits.work_roll_diameter_range_m', 'numbers',
          'Work roll diameter: smallest and largest the mill takes',
          'New and fully reground work rolls.' + RANGE_HELP + ML_HELP, unit='mm'),
    _meas('ml_backup_roll_range', 'mill_limits.backup_roll_diameter_range_m', 'numbers',
          'Backup roll diameter: smallest and largest the mill takes',
          'New and fully reground backup rolls.' + RANGE_HELP + ML_HELP, unit='mm'),
    _meas('ml_width_range', 'mill_limits.strip_width_range_m', 'numbers',
          'Strip width: narrowest and widest the mill rolls', RANGE_HELP.strip() + ML_HELP,
          unit='mm'),
    _meas('ml_max_entry_gauge', 'mill_limits.max_entry_thickness_m', 'number',
          'Thickest strip the mill takes in', 'Entry gauge.' + ML_HELP, unit='um'),
    _meas('ml_min_exit_gauge', 'mill_limits.min_exit_thickness_m', 'number',
          'Thinnest strip the mill rolls', 'Exit gauge.' + ML_HELP, unit='um'),
    _meas('ml_max_coil_mass', 'mill_limits.max_coil_mass_kg', 'number',
          'Heaviest coil', 'The exit coil the rewind reel takes.' + ML_HELP, unit='kg'),
    _meas('ml_max_coil_diameter', 'mill_limits.max_coil_outer_diameter_m', 'number',
          'Largest coil diameter', 'Outer diameter of a coil the reels take.' + ML_HELP,
          unit='mm'),
    _meas('ml_spools', 'mill_limits.spool_diameters_m', 'numbers',
          'Spool (core) diameters the rewind reel takes',
          'One or more core diameters, separated by commas.' + ML_HELP, unit='mm'),
    # roll drawings and grinding (width_model.roll_stack, width_model.roll_ends)
    _meas('rs_bearing_centres', 'width_model.roll_stack.bearing_centre_distance_m', 'number',
          'Distance between the backup-roll bearing centres',
          'From the roll drawing or the stand drawing: centre to centre of the two backup-roll '
          'bearings, which carry the load into the housing. Needed for the roll model.'
          + DRAWING_HELP, unit='mm'),
    _meas('rs_bending_centres', 'width_model.roll_stack.bending_centre_distance_m', 'number',
          'Distance between the work-roll bending cylinders',
          'From the stand or chock drawing: centre to centre of the bending cylinders of one '
          'work roll. Needed for the roll model.' + DRAWING_HELP, unit='mm'),
    _meas('rs_backup_barrel', 'width_model.roll_stack.backup_barrel_length_m', 'number',
          'Backup roll barrel length',
          'From the backup-roll drawing. "Don\'t know": the same as the work roll barrel.',
          unit='mm'),
    _meas('rs_backup_diameter', 'width_model.roll_stack.backup_roll_diameter_m', 'number',
          'Backup roll diameter for the roll model',
          'Only if it differs from the backup-roll diameter under "More details" of your mill '
          '(for example a reground roll). From the roll shop record.', unit='mm'),
    _meas('rs_work_camber', 'width_model.roll_stack.work_roll_ground_camber.form', 'choice',
          'How the work rolls are ground',
          'From the grinding sheet. "Don\'t know": the tool takes the rolls as ground flat and '
          'the result says so. A published crown for foil work rolls is 40 to 90 µm, basis not '
          'stated (it is shown beside the result as a reference, never filled in).',
          choices=_choices(('parabolic', 'roll_ground_profile'), CAMBER_FORM_WORDS)),
    _meas('rs_work_crown', 'width_model.roll_stack.work_roll_ground_camber.radius_amplitude_m',
          'number', 'Ground crown of the work roll, on the radius',
          'From the grinding sheet: centre minus barrel end, on the RADIUS (half of a crown on '
          'the diameter); positive = thicker in the middle.', unit='um_radius',
          show_if=('rs_work_camber', ('parabolic',))),
    _meas('rs_backup_crown',
          'width_model.roll_stack.backup_roll_ground_camber.radius_amplitude_m', 'number',
          'Ground crown of the backup roll, on the radius',
          'From the grinding sheet: centre minus barrel end, on the radius; positive = thicker '
          'in the middle. "Don\'t know": ground flat.', unit='um_radius'),
    _meas('rs_bending_reaction', 'width_model.roll_stack.bending_reaction', 'choice',
          'Where the bending cylinders push back',
          'From the stand drawing. "Don\'t know": on the housing, as in the published model the '
          'tool follows.', choices=_choices(('housing', 'backup_chock'), BENDING_REACTION_WORDS)),
    _meas('rs_bending_in_use', 'width_model.roll_stack.bending_n_per_chock', 'number',
          'Work-roll bending in use on this pass',
          'Per chock, from the pass log or the level-2 setting; positive opens the roll gap at '
          'the barrel ends. "Don\'t know": no bending.', unit='kn_per_chock'),
    _meas('rs_tilt_in_use', 'width_model.roll_stack.screw_position_difference_m', 'number',
          'Tilt in use on this pass',
          'The screw position of the far side minus the near side (the near side is the barrel '
          'end where nozzle 1 is); positive opens the far end. A tilt needs the full-length '
          'roll model, about 1 s more per roll state.', unit='um'),
    _meas('rs_held', 'width_model.roll_stack.held_when_actuator_moves', 'choice',
          'When you move the bender, what stays the same: the load, the screw position, or the '
          'gauge?',
          'How the mill answers a bending change. "Don\'t know": the tool takes it from how the '
          'roll gap is held (under "Gauge control"), otherwise the load, and says which.',
          choices=_choices(('screw_load', 'screw_position', 'centre_gauge'), HELD_WORDS)),
    _meas('rs_entry_profile', 'width_model.roll_stack.entry_profile.form', 'choice',
          'Thickness profile of the incoming strip',
          'From an entry thickness scan or the previous pass. "Don\'t know": an incoming strip '
          'of even thickness.', choices=_choices(('parabolic', 'from_entry_crown'),
                                                  ENTRY_FORM_WORDS)),
    _meas('rs_entry_crown', 'width_model.roll_stack.entry_profile.crown_m', 'number',
          'Crown of the incoming strip (centre minus edge)',
          'Thicker in the middle is positive.', unit='um',
          show_if=('rs_entry_profile', ('parabolic',))),
    _meas('rs_entry_flatness', 'width_model.roll_stack.entry_flatness_i_units', 'list',
          'Flatness of the incoming strip across the width',
          'A flatness reading of the incoming strip (a shapemeter record of the previous pass), '
          'from the strip centre to the edge; longer fibres positive. At least two points.',
          fields=(Field('x_m', 'Position', unit='mm_from_centre'),
                  Field('i_units', 'Flatness', unit='i_units'))),
    _meas('rs_entry_wedge', 'width_model.roll_stack.entry_wedge_m', 'number',
          'Wedge of the incoming strip',
          'Entry thickness at the far strip edge minus the near edge (the near edge is nearest '
          'nozzle 1). A wedge needs the full-length roll model.', unit='um'),
    _meas('re_end_loss', 'width_model.roll_ends.end_htc_w_m2k', 'number',
          'How fast the roll end faces give off heat',
          'A heat transfer coefficient at both barrel end faces (sprayed ends lose more). '
          '"Don\'t know": no heat through the ends, the tool\'s standard model.', unit='w_m2k'),
    _meas('re_edge_heaters', 'width_model.roll_ends.heaters', 'list',
          'Edge heaters on the work roll',
          'Each heated zone along the barrel, measured from the barrel end where nozzle 1 is, '
          'and the power it puts into one work roll.',
          fields=(Field('start_m', 'From', unit='mm'), Field('end_m', 'To', unit='mm'),
                  Field('power_w', 'Power', unit='kw'))),
    _meas('re_edge_tension_limit', 'width_model.roll_ends.edge_tension_limit_pa', 'number',
          'Largest strip edge tension you accept above the mean',
          'From your process rules (an edge that pulls too hard can crack). "Don\'t know": the '
          'edge is reported, not judged.', unit='mpa'),
    # questions of existing groups
    _meas('spray_rows', 'width_model.spray_rows.rows', 'list',
          'Rows of the spray header per work roll',
          'From the spray bar drawing: one entry per row of nozzles, with its kind, its share of '
          'the header\'s flow (the shares add up to 100 %), whether it stays on when a flatness '
          'zone closes, and its own coolant temperature if it differs. The rows use the nozzle '
          'spacing of the header above. A header whose nozzles are not all the same distance '
          'apart is entered as one row (its share 100 %) with its blocks: the nozzles of each '
          'block from nozzle 1, and the spacing of each block (for example 18 and 22 nozzles at '
          '26 and 35 mm). Blank block fields: the equal spacing of the header.',
          fields=(Field('role', 'Kind of row', kind='choice',
                        choices=tuple(ROW_ROLE_WORDS.items())),
                  Field('flow_share', 'Share of the flow', unit='percent'),
                  Field('stays_on_when_zone_closes', 'Stays on when its zone closes',
                        kind='choice', choices=ROW_STAYS_ON),
                  Field('coolant_temperature_k', 'Coolant temperature', unit='degc',
                        optional=True),
                  # SPEC29 package 19: blocks of spacing (blank: the header's equal spacing)
                  Field('block_counts', 'Nozzles in each block, from nozzle 1', kind='numbers',
                        unit='count', optional=True,
                        hint='The number of nozzles of each block in turn, from nozzle 1, for '
                             'example 18, 22. Blank: all nozzles at the header\'s spacing.'),
                  Field('block_spacings_m', 'Spacing in each block', kind='numbers', unit='mm',
                        optional=True,
                        hint='The distance between nozzles in each block, in the same order, for '
                             'example 26, 35. Two blocks meet at the mean of their spacings.'),
                  Field('first_nozzle_position_m', 'First nozzle from the barrel end',
                        unit='mm', optional=True,
                        hint='From the spray bar drawing. Blank: the nozzles centred on the '
                             'barrel.'),
                  Field('block_widths_m', 'Pattern width in each block, if not all the same',
                        kind='numbers', unit='mm', optional=True,
                        hint='The spray pattern width on the roll of each block\'s nozzle type. '
                             'Blank: the header\'s.'),
                  Field('side', 'Side of the roll', kind='choice', optional=True,
                        choices=tuple(ROW_SIDE_WORDS.items()),
                        hint='Recorded and reported; the model does not read it. "Not stated": '
                             'the default.'))),
    _meas('bending_in_loop', 'width_model.flatness_control.bending_from_roll_stack', 'yesno',
          'Does the flatness control also move the bender?',
          'Yes lets the simulated loop use the work-roll bending as well as the sprays. It needs '
          'the bending range (under "The mill\'s data sheet") and the roll drawings.'),
    _meas('coil_hold_temperature', 'recipe_checks.coil_temperature_k', 'number',
          'Temperature of the coil after rolling',
          'Measured on the coil, or the highest you expect. It is checked against the published '
          'limits for softening; without it the tool uses the coil cooling, if you described it.',
          unit='degc'),
    _meas('coil_hold_time', 'recipe_checks.hold_time_s', 'number',
          'How long the coil stays at that temperature', 'From the coil store records.',
          unit='h'),
    _meas('pinhole_standard', 'recipe_checks.pinhole_standard', 'choice',
          'Product standard for pinholes',
          'The standard your customer orders to. "Don\'t know": the tool lists every standard '
          'that applies to the product.',
          choices=tuple((v, v) for v in bprod.PINHOLE_STANDARDS)),
    _meas('pinhole_grade', 'recipe_checks.pinhole_grade', 'choice',
          'Pinhole grade ordered',
          'The grade on the order. "Don\'t know": every grade is listed.',
          choices=_choices(bprod.PINHOLE_GRADES, PINHOLE_GRADE_WORDS)),
    _meas('lateral_flow_beta', 'width_model.lateral_flow.beta', 'number',
          'Sideways metal flow in the roll gap (a factor)',
          'The one published value is 0.05, for steel; nothing is published for aluminium foil. '
          'Leave it empty unless you want to compare.', unit='ratio', lo_si=1e-9, hi_si=1.0),
    _meas('entry_tension_feedback', 'width_model.roll_stack.include_entry_tension_feedback',
          'yesno', 'Show the roll model also with the entry-tension term?',
          'A third estimate beside the two the roll model always shows; it needs the roll '
          'drawings.'),
)


# SPEC24 package 10: the set-up path. One add-on group "What the product must meet" (shown on
# the set-up path only; the cause-finding path does not ask it). Every answer is optional and
# stays "Don't know" (null): the tool then uses the catalogue's classes of the product and the
# typical disturbance sizes of its sources, or says that it needs your value.
SETUP_GROUP = 'What the product must meet'
MEASURED_AS_WORDS = {'in_mill': 'In the mill (the flatness roll under tension)',
                     'on_line_under_tension': 'On line, under tension',
                     'off_line_unlevelled': 'Off line, free on a table, not levelled',
                     'off_line_levelled': 'Off line, after tension levelling'}
DISTURBANCE_HELP = ' In per cent of the value, plus or minus. "Don\'t know":'


def _target(id_, key, kind, wording, help_, **kw):
    kw.setdefault('unknown', 'null')
    return _q(id_, 'mill', SETUP_GROUP, key, kind, wording, help_, **kw)


# where a figure was read, in plain words (the catalogue's read status and its short tag, as
# ``setup_check.READ_TAGS`` writes it); the source ids stay in the report and in the JSON
READ_WORDS = {'full_text': 'from the full text', 'FT': 'from the full text',
              'excerpt': 'from an excerpt', 'EX': 'from an excerpt',
              'abstract_or_snippet': 'from an abstract', 'AB': 'from an abstract',
              'vendor_or_trade_page': 'from a vendor page', 'VP': 'from a vendor page',
              'memory_unverified': 'from memory, not checked',
              'from memory': 'from memory, not checked', 'computed': 'computed by the tool',
              'entered': 'as entered', 'F': 'from the full text',
              'SN': 'from a search snippet', 'LP': 'from a landing page',
              'CIT': 'seen only as a citation in another source', 'V': 'from a cited source',
              'D': 'worked out in this tool', 'M': 'from memory, not checked'}
def _read_words(tag):
    return READ_WORDS.get(tag.replace(' ', '_') if tag == 'full text' else tag, '')


def _dist(id_, dkey, wording, help_):
    d = stg.DISTURBANCE_DEFAULTS.get(dkey)
    if d is None:
        tail = ' the tool says that it needs your value (no typical size is published in its ' \
               'sources).'
    else:
        what = 'every product' if d['products'] == 'every' else 'foil products only'
        tail = (f' the tool uses the typical size of its sources, {_pct_words(d["value"])} '
                f'({d["what"]}; {_read_words(d["read_tag"]) or "published"}; for '
                f'{what}), and says so.')
    return _target(id_, 'setup_check.disturbances.' + dkey, 'number', wording,
                   help_ + DISTURBANCE_HELP + tail, unit='percent', lo_si=1e-9,
                   hi_si=stg.DISTURBANCE_MAX)


def _pct_words(f):
    return f'{f * 100:g} %'


SETUP_QUESTIONS = (
    _target('thickness_class', 'setup_check.targets.thickness_class', 'text',
            'Thickness tolerance class on the order',
            'The tolerance classes the catalogue gives for the product you chose, each with its '
            'standard and how the source was read. "Don\'t know": the tool compares with the '
            'tightest class that applies at the final gauge and names it.'),
    _target('thickness_tolerance', 'setup_check.targets.thickness_tolerance.plus_minus',
            'number', 'Your own thickness tolerance (plus or minus)',
            'Only if the order gives its own number instead of a class above: plus or minus, as '
            'a share of the gauge. The tool reads it as a local limit and adds the roll model\'s '
            'edge drop, and says so.', unit='pct_of_gauge', lo_si=1e-9,
            hi_si=stg.RELATIVE_MAX),
    _target('flatness_limit', 'setup_check.targets.flatness_limit.value_i_units', 'number',
            'Flatness limit on the order',
            'The largest flatness the order allows, in I-units. "Don\'t know": the catalogue\'s '
            'flatness classes of the product are used where they are in I-units.',
            unit='i_units', lo_si=1e-9, hi_si=1.0e4),
    _target('flatness_measured_as', 'setup_check.targets.flatness_limit.measured_as', 'choice',
            'How that flatness limit is measured',
            'Needed with the flatness limit: the tool compares its in-mill flatness only with a '
            'limit measured in the mill, on line or free on a table; a limit after levelling is '
            'listed, not compared.',
            choices=_choices(stg.MEASURED_AS, MEASURED_AS_WORDS)),
    _target('weighed_piece_length', 'setup_check.targets.weighed_piece_length_m', 'number',
            'Length of the piece that is weighed',
            'Only for a tolerance judged by weight: the length of strip the weighing covers. The '
            'tool then compares the mean gauge over that length.', unit='m', lo_si=1e-9,
            hi_si=stg.PIECE_LENGTH_MAX_M),
    _dist('disturbance_hardness', 'flow_stress_fraction', 'Hardness variation of the strip',
          'How much the flow stress (hardness) of the incoming coil varies, once per turn of '
          'the entry coil.'),
    _dist('disturbance_friction', 'friction_fraction', 'Friction variation in the roll gap',
          'How much the friction in the roll gap varies along the coil.'),
    _dist('disturbance_entry_tension', 'entry_tension_fraction', 'Entry tension variation',
          'How much the entry (back) tension varies along the coil.'),
    _dist('disturbance_exit_tension', 'exit_tension_fraction', 'Exit tension variation',
          'How much the exit (front) tension varies along the coil.'),
    _dist('disturbance_speed', 'exit_speed_fraction', 'Speed change at the head and tail',
          'How much the rolling speed changes, as at the head and tail of the coil.'),
    _dist('disturbance_stock_gauge', 'stock_thickness_fraction', 'Stock gauge variation',
          'How much the gauge of the stock varies along its length at the entry of the first '
          'pass.'),
    # issue 95 rank 5 (package B2): the stock beside the producers' printed requirements, and its
    # edge trim, for the strip break indicators (the thickness tolerance is the question above)
    _target('stock_flatness', 'setup_check.stock.flatness_i_units', 'number',
            'Flatness of the stock',
            'The largest flatness error of the coil you start from, in I-units. "Don\'t know": '
            'it is not set beside what foil producers ask of their stock.',
            unit='i_units', lo_si=0.0, hi_si=1.0e4),
    _target('stock_crown', 'setup_check.stock.crown_fraction', 'number',
            'Crown or wedge of the stock',
            'How much the thickness differs across the width of the coil you start from, the '
            'larger of crown and wedge. "Don\'t know": it is not set beside what foil producers '
            'ask of their stock.', unit='pct_of_gauge', lo_si=0.0, hi_si=0.5),
    _target('stock_trim', 'setup_check.stock.trim_per_side_m', 'number',
            'Edge trim per side',
            'The width cut off each side at the last edge trim. "Don\'t know": it is left out.',
            unit='mm', lo_si=0.0, hi_si=1.0),
    _target('stock_trim_thickness', 'setup_check.stock.trim_thickness_m', 'number',
            'Thickness when the edge was last trimmed',
            'The result then shows, pass by pass, the reduction since that trim. "Don\'t know": '
            'it is left out.', unit='mm', lo_si=1e-9, hi_si=0.1),
    # issue 95 rank 7: the time the mill stands between two coils, for the output with handling
    _target('handling_time', 'setup_check.handling.time_s', 'number',
            'Handling time between coils',
            'How long the mill stands between two coils: coil change and threading. With "How a '
            'coil is run" entered, leave out the threading, it is counted there. "Don\'t know": '
            'the output with handling is not shown.',
            unit='min', lo_si=0.0, hi_si=outen.HANDLING_MAX_S),
)


ADDON_GROUPS = (
    ('flatness_roll', 'A flatness roll (shapemeter)',
     'Zone width and count of your flatness roll: the result then shows what each zone would '
     'read.', ('shapemeter_zone_width', 'shapemeter_zone_count', 'shapemeter_edge_zone_width',
               'shapemeter_edge_zone_count', 'shapemeter_spreading', 'shapemeter_resolution',
               'shapemeter_temperature_compensated')),
    ('thickness_gauge', 'A thickness gauge',
     'Spot size and response time of your gauge: the result shows how much of each mark it '
     'keeps.', ('gauge_spot_length', 'gauge_time_constant', 'gauge_sample_interval',
                'gauge_position', 'gauge_spot_width')),
    ('temperature_scan', 'A strip temperature scan',
     'A temperature reading across the strip after the roll gap: the result shows flatness '
     'measured hot and after cooling.', ('strip_temperature_scan',)),
    ('grinder_report', 'A roll grinder report',
     'The measured roll profile, and the marks counted around the roll or the wheel and roll '
     'speeds of the last grinding pass: the result shows the bands the profile would make and '
     'whether a grinder pattern fits the mark pitch.',
     ('roll_profile_scan', 'grinder_marks')),
    ('mill_data_sheet', 'The mill\'s data sheet',
     'The limits your mill\'s data sheet gives (force, torque, drive power, speeds, reel '
     'tensions, bending, roll and strip sizes, coils): the result checks every pass of the route '
     'against them. Only what you enter is checked.',
     ('ml_max_force', 'ml_max_torque', 'ml_drive_power', 'ml_drive_efficiency',
      'ml_max_roll_speed', 'ml_max_strip_speed', 'ml_unwind_range', 'ml_rewind_range',
      'ml_max_coil_mass', 'ml_max_coil_diameter', 'ml_spools', 'ml_bending_range',
      'ml_tilt_range', 'ml_work_roll_range', 'ml_backup_roll_range', 'ml_width_range',
      'ml_max_entry_gauge', 'ml_min_exit_gauge')),
    ('roll_drawings', 'Roll drawings and grinding',
     'The bearing and bender centres from the roll drawings, the ground crowns from the grinding '
     'sheet, the bending and tilt in use, the incoming strip and the roll ends: the result shows '
     'the gauge across the width, where the work rolls touch outside the strip, and the bending '
     'for a flat strip.',
     ('rs_bearing_centres', 'rs_bending_centres', 'rs_backup_barrel', 'rs_backup_diameter',
      'rs_bending_reaction', 'rs_work_camber', 'rs_work_crown', 'rs_backup_crown',
      'rs_bending_in_use', 'rs_tilt_in_use', 'rs_held', 'rs_entry_profile', 'rs_entry_crown',
      'rs_entry_flatness', 'rs_entry_wedge', 're_end_loss', 're_edge_heaters',
      're_edge_tension_limit')),
    ('pass_records', 'Pass records (force, torque, slip)',
     'Logged rolling force, torque or forward slip: the result shows which friction each one '
     'corresponds to.', ('pass_records',)),
    ('oil_data', 'Oil data and the oil film across the width',
     'Oil laboratory data, how the oil and the metal respond to a hot roll stripe, and a place '
     'where the oil film is known to differ: the result shows what each would do across the '
     'width.',
     ('oil_viscosity_table', 'oil_pressure_law', 'oil_roelands_z', 'oil_eyring_stress',
      'oil_eyring_coefficient', 'oil_limiting_shear', 'oil_limiting_shear_coefficient',
      'oil_flash_point', 'oil_supply_temperature_cap', 'inlet_weight', 'softening_per_kelvin',
      'oil_flow_per_nozzle', 'event_oil_supply', 'friction_stripes', 'lateral_flow_beta')),
    ('sprays', 'The spray nozzles: data sheet and where they hit the roll',
     'The nozzle maker\'s data (fan pattern, pattern width, how cooling follows flow), where '
     'the header is fed, where around the roll the sprays hit, and the rows of the spray bar: '
     'the header drawing, the roll surface within one turn and the cooling of each row use '
     'them.',
     ('nozzle_fan_pattern', 'nozzle_pattern_width', 'nozzle_flow_exponent', 'spray_feed_end',
      'spray_feed_fall', 'spray_wetted_arc', 'spray_arcs', 'spray_rows')),
    ('flatness_control', 'A flatness control on the sprays, or a zone step test',
     'How the flatness control switches the spray valves, or a test with one zone closed: the '
     'result shows what such a loop would do and the response time a test would give.',
     ('valve_levels_kind', 'valve_min_on', 'valve_min_off', 'flatness_dead_band',
      'flatness_target', 'flatness_target_edge', 'control_zone_size', 'flatness_control_interval', 'shapemeter_distance',
      'flatness_display_filter', 'step_test_nozzles', 'step_test_hold', 'step_test_filter',
      'bending_in_loop')),
    ('coil', 'The coil: build-up, stack press test, ironing roll, cooling, product rules',
     'How the coil is wound, how stiff a stack of your foil is, the ironing roll and how the '
     'coil cools: the result shows the coil lane by lane and its temperature. The coil '
     'temperature, the pinhole standard and grade: the result checks them against the '
     'published limits.',
     ('stack_law_kind', 'stack_modulus', 'stack_ratio', 'stack_k1', 'stack_k2',
      'core_stiffness', 'winding_taper', 'ironing_roll_load', 'ironing_roll_traction',
      'ironing_roll_diameter', 'ironing_roll_cover', 'ironing_roll_cover_modulus',
      'coil_surface_htc', 'coil_ambient', 'strip_conductivity', 'coil_gap_medium', 'coil_gap',
      'coil_hold_temperature', 'coil_hold_time', 'pinhole_standard', 'pinhole_grade')),
    ('alignment', 'A roller alignment survey',
     'Misalignment and taper of the rollers before and after the mill: the result shows the '
     'sideways stress they put into the strip.',
     ('entry_misalignment', 'entry_taper', 'entry_roller_radius', 'exit_misalignment',
      'exit_taper', 'exit_roller_radius')),
    ('gauge_control', 'Gauge control and coil run-out',
     'How gauge is held on this pass (tension and speed) and the run-out of the entry coil: '
     'the result shows the gauge loop and the gauge ripple a coil makes.',
     ('gap_mode', 'gap_mill_stiffness', 'gauge_distance', 'gauge_response',
      'tension_loop_bandwidth',
      'tension_trim_limit', 'smith_predictor', 'speed_ramp_limit', 'reel_coil_radius',
      'reel_core_radius', 'reel_motor_inertia', 'reel_runout', 'reel_regulator',
      'reel_regulator_bandwidth', 'ripple_pitches')),
    ('model_choices', 'Model choices',
     'Leave these alone unless you want to compare models: which roll-gap model, which friction '
     'law, and a speed and temperature factor on the metal\'s strength. Each changes the '
     'numbers on purpose; the standard choices are what the shortlist was built with.',
     ('bite_model', 'shear_cap_factor', 'closure_model', 'closure_contact_friction',
      'closure_valley_model', 'closure_contact_ratio_curve', 'closure_valley_film_curve',
      'interface_conductance', 'use_computed_heat_partition', 'rate_sensitivity',
      'rate_reference', 'temperature_softening', 'rate_reference_temperature',
      'use_rate_temperature', 'buckling_model', 'entry_tension_feedback')),
)
# SPEC23 package 11: plain sub-headings of the two long groups (dividers only; each question
# under exactly one, in the group's order)
ADDON_SUBHEADINGS = {
    'mill_data_sheet': (('Force and drive', ('ml_max_force', 'ml_max_torque', 'ml_drive_power',
                                             'ml_drive_efficiency')),
                        ('Speeds', ('ml_max_roll_speed', 'ml_max_strip_speed')),
                        ('Reels and coil', ('ml_unwind_range', 'ml_rewind_range',
                                            'ml_max_coil_mass', 'ml_max_coil_diameter',
                                            'ml_spools')),
                        ('Bending and tilt', ('ml_bending_range', 'ml_tilt_range')),
                        ('Sizes', ('ml_work_roll_range', 'ml_backup_roll_range', 'ml_width_range',
                                   'ml_max_entry_gauge', 'ml_min_exit_gauge'))),
    'roll_drawings': (('The stand', ('rs_bearing_centres', 'rs_bending_centres',
                                     'rs_backup_barrel', 'rs_backup_diameter',
                                     'rs_bending_reaction')),
                      ('The grinding card: how the rolls in the mill today are ground',
                       ('rs_work_camber', 'rs_work_crown', 'rs_backup_crown')),
                      ('In use on this pass', ('rs_bending_in_use', 'rs_tilt_in_use', 'rs_held')),
                      ('The incoming strip', ('rs_entry_profile', 'rs_entry_crown',
                                              'rs_entry_flatness', 'rs_entry_wedge')),
                      ('Roll ends and edges', ('re_end_loss', 're_edge_heaters',
                                               're_edge_tension_limit')))}
# a group whose data needs another group says so in its line (instead of failing later)
GROUP_NEEDS = {'flatness_control': ('flatness_roll',)}
ADDON_BY_QUESTION = {q: g[0] for g in ADDON_GROUPS for q in g[3]}
# SPEC24 package 10: the one add-on group of the set-up path. The pinhole standard and grade are
# the coil group's own questions (same keys), shown in this group on the set-up path only, so
# each question stays in exactly one group of ``ADDON_GROUPS`` and the cause-finding path is
# unchanged.
SETUP_ADDON_GROUPS = (
    ('product_targets', SETUP_GROUP,
     'What the order asks of the product: the thickness class or your own tolerance, the '
     'flatness limit, the pinhole standard and grade, and how large the disturbances along the '
     'coil are. Without them the tool uses the catalogue\'s classes of the product and says '
     'which. The stock and its edge trim are only set beside published figures, and the '
     'handling time only gives the output.',
     ('thickness_class', 'thickness_tolerance', 'flatness_limit', 'flatness_measured_as',
      'pinhole_standard', 'pinhole_grade', 'weighed_piece_length', 'disturbance_hardness',
      'disturbance_friction', 'disturbance_entry_tension', 'disturbance_exit_tension',
      'disturbance_speed', 'disturbance_stock_gauge',
      'stock_flatness', 'stock_crown', 'stock_trim', 'stock_trim_thickness',
      'handling_time')),
)
SETUP_ADDON_SUBHEADINGS = {
    'product_targets': (('The stock and its edge trim',
                         ('stock_flatness', 'stock_crown', 'stock_trim',
                          'stock_trim_thickness')),
                        ('Between two coils', ('handling_time',)))}
for _q_ in SETUP_ADDON_GROUPS[0][3]:
    ADDON_BY_QUESTION.setdefault(_q_, 'product_targets')

# SPEC25 package 9: the inputs of a coil run, on the set-up path only, in three folds of their
# own outside the add-on group list (as "What the product must meet", SPEC24 A12 (c)), so the
# cause-finding path keeps its steps and question counts. Every answer is optional and stays
# "Don't know" (null); a typical figure from a listing may be named in the help, never filled in.
COIL_RUN_GROUP = 'How a coil is run'
REEL_DRIVE_GROUP = 'The reel drives'
SPEED_LAW_GROUP = 'How friction changes with speed'
NOT_FILLED = ' It is not filled in for you.'
ROLL_START_WORDS = {'cold': 'Rolls cold (the first coil after a roll change)',
                    'steady': 'Rolls already warm (coils rolled back to back)',
                    # SPEC30 package 11 (the engine's third start, package 5)
                    'after_standstill': 'After a stop (the rolls stood for a while)'}
STANDSTILL_COOLANT_WORDS = {'on': 'Yes, the sprays ran', 'off': 'No, they were off'}
_AFTER_STOP = ('ac_roll_start', ('after_standstill',))
# SPEC30 package 11: the weight of a full entry coil is asked under an app-only key of the coil
# run; the app turns it into ``packing.weighed_coil`` with the fold's entry coil and core
# diameters (the lap-gap and packing-factor forms: case file and data sheet only)
COIL_MASS_KEY = 'coil_mass_kg'
IDLE_SIDE_WORDS = {'entry': 'Entry (unwind)', 'exit': 'Exit (rewind)'}
IDLE_FORM_WORDS = {'solid': 'Solid', 'thin_shell': 'Thin shell', 'tube': 'Tube'}
AC_PASS_WORDS = {'last_checked': 'The last pass of the route', 'all': 'Every checked pass'}
COMPENSATION_WORDS = {'on': 'On', 'off': 'Off'}
SPEED_LAW_WORDS = {'plateau_exponential': 'Falls with speed and levels off (plateau plus '
                                          'exponential)',
                   'power': 'A power of the speed'}


def _ac(id_, key, kind, wording, help_, **kw):
    kw.setdefault('unknown', 'null')
    return _q(id_, 'mill', COIL_RUN_GROUP, 'setup_check.along_coil.' + key, kind, wording, help_,
              **kw)


def _rd(id_, side, key, kind, wording, help_, **kw):
    kw.setdefault('unknown', 'null')
    reel = 'Unwind reel' if side == 'entry' else 'Rewind reel'
    return _q(id_, 'mill', REEL_DRIVE_GROUP, f'mill_limits.{side}_reel_drive.{key}', kind,
              f'{reel}: {wording}', help_, **kw)


def _sl(id_, key, kind, wording, help_, **kw):
    kw.setdefault('unknown', 'null')
    return _q(id_, 'mill', SPEED_LAW_GROUP, 'tribology.speed_law.' + key, kind, wording, help_,
              **kw)


COIL_RUN_QUESTIONS = (
    _ac('ac_passes', 'passes', 'choice', 'Which passes to follow along the coil',
        'The last pass of the route (the final pass), or every checked pass: each pass then '
        'takes its own run, and the check takes longer. "Don\'t know": the last pass.',
        choices=_choices(('last_checked', 'all'), AC_PASS_WORDS)),
    _ac('ac_thread_speed', 'thread_speed_m_s', 'number', 'Speed while threading',
        'The exit strip speed while the strip head is threaded to the rewind reel. One foil-mill '
        'listing gives 10 to 20 m/min (from a vendor page).' + NOT_FILLED, unit='m_min',
        lo_si=1e-9, hi_si=5.0),
    _ac('ac_thread_length', 'thread_length_m', 'number',
        'Strip run at thread speed before the tension comes on',
        'The gap from the roll gap to the rewind reel plus the first wraps.',
        unit='m', lo_si=1e-9, hi_si=1000.0),
    _ac('ac_tension_on_time', 'tension_on_time_s', 'number',
        'Time at thread speed while the tension builds',
        'From the head on the reel to the set tension, still at thread speed.',
        unit='s', lo_si=0.0, hi_si=600.0),
    _ac('ac_ramp_up_rate', 'ramp_up_m_s2', 'number', 'How fast the mill speeds up (a rate)',
        'The acceleration of the exit strip from thread speed to the run speed. Enter the rate '
        'or the time below, not both.', unit='m_s2', lo_si=1e-9, hi_si=10.0),
    _ac('ac_ramp_up_time', 'ramp_up_time_s', 'number', 'How long the mill takes to speed up',
        'The time from thread speed to the run speed, instead of the rate above.',
        unit='s', lo_si=1e-9, hi_si=1000.0),
    _ac('ac_ramp_down_rate', 'ramp_down_m_s2', 'number', 'How fast the mill slows down (a rate)',
        'The deceleration of the exit strip from the run speed to the tail speed. Enter the rate '
        'or the time below, not both.', unit='m_s2', lo_si=1e-9, hi_si=10.0),
    _ac('ac_ramp_down_time', 'ramp_down_time_s', 'number', 'How long the mill takes to slow down',
        'The time from the run speed to the tail speed, instead of the rate above.',
        unit='s', lo_si=1e-9, hi_si=1000.0),
    _ac('ac_tail_speed', 'tail_speed_m_s', 'number', 'Speed at the tail',
        'The exit strip speed after the slow-down, while the end of the coil runs out.',
        unit='m_min', lo_si=1e-9, hi_si=5.0),
    _ac('ac_tail_length', 'tail_length_m', 'number', 'Strip run at tail speed',
        'The exit strip rolled at the tail speed.', unit='m', lo_si=0.0,
        hi_si=5000.0),
    _ac('ac_heel_wraps', 'heel_wraps', 'number', 'Wraps left on the spool at the tail',
        'The wraps of the entry coil left on its spool, not rolled.',
        unit='count', lo_si=0, hi_si=1000),
    _ac('ac_entry_coil', 'entry_coil_radius_m', 'number', 'Entry coil diameter',
        'The full entry coil of the first pass followed. "Don\'t know": the entry coil diameter '
        'of the pass under study, when that pass is the first one followed, and the result '
        'says so.', unit='mm_dia', lo_si=1e-9),
    _ac('ac_entry_core', 'entry_core_radius_m', 'number', 'Entry spool core diameter',
        '"Don\'t know": the core of the entry reel under gauge control, if you entered it, and '
        'the result says so; else the coil run is not computed.', unit='mm_dia', lo_si=1e-9),
    _ac('ac_exit_core', 'exit_core_radius_m', 'number', 'Exit spool core diameter',
        '"Don\'t know": the core of the exit reel under gauge control, if one is entered; else '
        'the coil run is not computed.', unit='mm_dia', lo_si=1e-9),
    # SPEC30 package 11: the coil's weight gives its packing (the share shown under the field)
    _ac('ac_coil_mass', COIL_MASS_KEY, 'number', 'Weight of a full entry coil, from the scale',
        'With the entry coil and core diameters above, it gives how much of the coil is metal.',
        unit='kg', lo_si=1e-9),
    _ac('ac_roll_start', 'roll_start', 'choice', 'How warm the rolls are at the start',
        'Sets where the roll temperature starts for crown and bending along the coil. "Don\'t '
        'know": rolls cold.', choices=_choices(ccourse.ROLL_STARTS, ROLL_START_WORDS)),
    # SPEC30 package 11: a coil after a stop (the engine's package 5)
    _ac('ac_standstill', 'standstill_s', 'number', 'How long the mill stood before this coil',
        'From the end of the last coil to the start of this one, 1 min to one week.',
        unit='min', lo_si=ccourse.STANDSTILL_RANGE_S[0], hi_si=ccourse.STANDSTILL_RANGE_S[1],
        show_if=_AFTER_STOP),
    _ac('ac_standstill_coolant', 'coolant_during_standstill', 'choice',
        'Did the sprays run during the stop?',
        'It decides how fast the rolls cool, so the tool takes no default.',
        choices=_choices(ccourse.STANDSTILL_COOLANT, STANDSTILL_COOLANT_WORDS),
        show_if=_AFTER_STOP),
)
_REEL = []
for _s in ('entry', 'exit'):
    _REEL += [
        _rd(f'rd_{_s}_gear_ratio', _s, 'gear_ratio', 'number', 'gear ratio (motor over reel speed)',
            'From the drive\'s data sheet; 1 for a motor on the reel shaft. Without it the reel '
            'reads "not computed": the tool never takes a gear ratio for you.', unit='ratio',
            lo_si=1e-9),
        _rd(f'rd_{_s}_motor_inertia', _s, 'motor_inertia_kg_m2', 'number', 'motor inertia',
            'At the motor shaft, from the motor data sheet. "Don\'t know": the motor inertia of '
            'the reels under gauge control, if entered.', unit='kg_m2', lo_si=0.0),
        _rd(f'rd_{_s}_max_torque', _s, 'max_motor_torque_n_m', 'number', 'largest motor torque',
            'At the motor shaft, from the drive\'s data sheet. "Don\'t know": not checked.',
            unit='nm', lo_si=1e-9),
        _rd(f'rd_{_s}_min_torque', _s, 'min_motor_torque_n_m', 'number',
            'lowest torque the drive holds steadily',
            'At the motor shaft, from the drive\'s data sheet. "Don\'t know": not checked.',
            unit='nm', lo_si=0.0),
        _rd(f'rd_{_s}_max_power', _s, 'max_motor_power_w', 'number', 'largest motor power',
            'From the drive\'s data sheet. "Don\'t know": not checked.', unit='kw', lo_si=1e-9),
        _rd(f'rd_{_s}_max_speed', _s, 'max_motor_speed_rad_s', 'number', 'largest motor speed',
            'At the motor shaft, from the drive\'s data sheet. "Don\'t know": not checked.',
            unit='rpm_rad', lo_si=1e-9),
        _rd(f'rd_{_s}_loss_static', _s, 'loss_torque_static_n_m', 'number',
            'loss torque at standstill',
            'At the motor shaft. The loss torque is counted only with both loss values; '
            '"Don\'t know": not included, and the result says so.', unit='nm', lo_si=0.0),
        _rd(f'rd_{_s}_loss_per_speed', _s, 'loss_torque_per_rad_s', 'number',
            'loss torque per motor speed',
            'How much the loss torque grows with the motor speed, at the motor shaft.',
            unit='nm_per_rpm', lo_si=0.0),
        _rd(f'rd_{_s}_compensation', _s, 'inertia_compensation', 'choice',
            'inertia compensation',
            'Whether the drive adds the torque that speeds the coil up or slows it down. Off: '
            'only the tension error without compensation is shown.',
            choices=_choices(('on', 'off'), COMPENSATION_WORDS)),
    ]
REEL_DRIVE_QUESTIONS = tuple(_REEL) + (
    _ac('ac_compensation_error', 'inertia_compensation_error_fraction', 'number',
        'Both reels: tension error left by the inertia compensation while the speed changes',
        'As a share of the set tension. "Don\'t know": the band one foil-mill listing states, '
        '3 % of the set tension (from a vendor page), shown as that listing\'s figure, not '
        'your mill. Used when the coil run is filled in.', unit='percent', lo_si=0.0,
        hi_si=1.0),
    # SPEC30 package 11: the rolls the strip turns (the engine's package 4), one list
    _q('idle_rolls', 'mill', REEL_DRIVE_GROUP, 'setup_check.along_coil.idle_rolls', 'list',
       'Rolls the strip turns between a reel and the roll gap',
       'Deflector, measuring and guide rolls that only the strip drives. Give each its inertia, '
       'or its mass and construction.', unknown='null',
       fields=(Field('name', 'Name', kind='text'),
               Field('side', 'Side', kind='choice',
                     choices=_choices(ccourse.IDLE_ROLL_SIDES, IDLE_SIDE_WORDS)),
               Field('diameter_m', 'Diameter', unit='mm'),
               Field('mass_kg', 'Mass', unit='kg', optional=True),
               Field('form', 'Construction', kind='choice', optional=True,
                     choices=_choices(ccourse.IDLE_ROLL_FORMS, IDLE_FORM_WORDS)),
               Field('wall_m', 'Wall', unit='mm', optional=True, hint='For a tube only.'),
               Field('inertia_kg_m2', 'Inertia', unit='kg_m2', optional=True,
                     hint='Instead of mass and construction.'),
               Field('drag_torque_n_m', 'Drag torque', unit='nm', optional=True,
                     hint='From a spin-down test; empty: no drag.'))),
)
# SPEC30 package 11: "Between the passes", the wait before each route pass after the first
BETWEEN_PASSES_GROUP = 'Between the passes'
BP_MAX_WAIT_H = 2777                       # the engine's 1e7 s, in whole hours below it
BETWEEN_PASSES_QUESTIONS = (
    _q('bp_waits', 'mill', BETWEEN_PASSES_GROUP, 'setup_check.between_passes', 'list',
       'How long each coil waits before its next pass',
       'From the production log: from the end of the pass before to the start of this one. '
       'Left empty, the pass enters at the strip temperature you entered.',
       unknown='null',
       fields=(Field('pass', 'Pass', kind='text'),
               Field('wait_before_s', 'Wait before this pass', unit='h', optional=True))),
)
SPEED_LAW_QUESTIONS = (
    _sl('sl_form', 'form', 'choice', 'How friction changes with speed',
        'A law you state for your mill: the set-up check then shows one more friction end, '
        '"friction from the law you entered", beside the tool\'s own two.',
        choices=_choices(bt.SPEED_LAW_FORMS, SPEED_LAW_WORDS)),
    _sl('sl_e_folding', 'e_folding_speed_m_s', 'number', 'Speed over which the excess fades',
        'The speed (strip exit speed) over which the friction above its plateau falls to about a '
        'third.', unit='m_s', lo_si=1e-9, hi_si=100.0,
        show_if=('sl_form', ('plateau_exponential',))),
    _sl('sl_standstill_excess', 'standstill_excess', 'number',
        'Friction at standstill above the plateau',
        'The friction coefficient at standstill minus the one at high speed, from 0 to 0.3.',
        unit='ratio', lo_si=0.0, hi_si=0.3, show_if=('sl_form', ('plateau_exponential',))),
    _sl('sl_exponent', 'exponent', 'number', 'Exponent of the speed',
        'Friction falls as the speed to minus this power, from 0 to 2.', unit='ratio',
        lo_si=0.0, hi_si=2.0, show_if=('sl_form', ('power',))),
    _sl('sl_valid_from', 'valid_from_m_s', 'number', 'Lowest speed the law holds at',
        'Below it the law is not used (strip exit speed). "Don\'t know": every speed.',
        unit='m_s', lo_si=1e-9, show_if=('sl_form', ('power',))),
    _sl('sl_provenance', 'provenance', 'text', 'Where the coefficients come from',
        'For example a test on your mill or a paper; it is shown beside every value of this '
        'end.'),
)
SETUP_MILL_QUESTIONS = (COIL_RUN_QUESTIONS + BETWEEN_PASSES_QUESTIONS + REEL_DRIVE_QUESTIONS
                        + SPEED_LAW_QUESTIONS)
SETUP_MILL_FOLDS = (
    ('coil_run', COIL_RUN_GROUP,
     'How a coil runs through this mill: threading, the ramps, the run, the slow-down and the '
     'tail. With it the set-up result shows "Along the coil": the timeline, the roll gap at '
     'lower speed, the reels, crown and bending, and the tail. No value is filled in for you: '
     '"Don\'t know" leaves what needs it not computed, and the result says what it needs. The '
     'bearing oil film is not asked here: a case file can enter it.',
     tuple(q.id for q in COIL_RUN_QUESTIONS)),
    # SPEC30 package 11
    ('between_passes', BETWEEN_PASSES_GROUP,
     'How long each coil waits between the passes of your route. The tool cools the coil with '
     'its own model, from the inputs under "The coil" (surface coefficient, surroundings, gap '
     'between the laps).',
     tuple(q.id for q in BETWEEN_PASSES_QUESTIONS)),
    ('reel_drives', REEL_DRIVE_GROUP,
     'The unwind and rewind reel drives, for the reel torque and tension through the ramps. The '
     'gear ratio comes first: without it a reel reads "not computed". Each limit is optional; '
     'a limit left at "Don\'t know" is not checked.',
     tuple(q.id for q in REEL_DRIVE_QUESTIONS)),
    ('speed_law', SPEED_LAW_GROUP,
     'Friction against speed is not known for a mill: the tool shows its own two assumptions. '
     'Here you can state a law for your mill, the form and its coefficients. '
     + bbench.steel_law_sentence().replace(' You can enter a law of this form under Tribology; '
                                           'it takes the strip exit speed.',
                                           ' The law you enter takes the strip exit speed.'),
     tuple(q.id for q in SPEED_LAW_QUESTIONS)),
)
SETUP_MILL_SUBHEADINGS = {
    'reel_drives': (('Unwind reel (entry strip)', tuple(q.id for q in REEL_DRIVE_QUESTIONS[:9])),
                    ('Rewind reel (exit strip)', tuple(q.id for q in REEL_DRIVE_QUESTIONS[9:18])),
                    ('Both reels', (REEL_DRIVE_QUESTIONS[18].id,)),
                    ('Rolls the strip turns', ('idle_rolls',)))}
for _g_ in SETUP_MILL_FOLDS:
    for _q_ in _g_[3]:
        ADDON_BY_QUESTION.setdefault(_q_, _g_[0])
# the questions the cause-finding path never shows (the pinhole order is the coil group's own)
SETUP_ONLY_IDS = tuple(q.id for q in SETUP_QUESTIONS) + tuple(q.id for q in SETUP_MILL_QUESTIONS)

QUESTIONS = tuple(q.validate() for q in OBSERVATION_QUESTIONS + PASS_QUESTIONS + FAULT_QUESTIONS
                  + MILL_QUESTIONS + MEASUREMENT_QUESTIONS + PHASE1_QUESTIONS
                  + PHASE2_QUESTIONS + PHASE3A_QUESTIONS + SETUP_QUESTIONS
                  + SETUP_MILL_QUESTIONS)
QUESTION_BY_ID = {q.id: q for q in QUESTIONS}
if len(QUESTION_BY_ID) != len(QUESTIONS):
    raise RuntimeError('duplicate question id')
QUESTION_BY_KEY = {k: q for q in QUESTIONS for k in (q.key,) + q.also_keys}

# SPEC27 package 7: "Propose passes for me" and "Your recipe values", on the set-up path only.
# These questions are kept OUT of ``QUESTIONS`` (their own table, sent to the page apart): the
# cause-finding path, its steps and every pinned count stay as they are, and nothing of the
# recipe is ever asked there. Every answer is optional and stays "Don't know" (null); a default
# of the pass search is stated in the help as the tool's choice, never as a mill value.
RECIPE_CHOICE_GROUP = 'The route'
RECIPE_CHOOSE_GROUP = 'How the tool chooses'
RECIPE_VALUES_GROUP = 'Your recipe values'
RECIPE_MODE_WORDS = {'mine': 'Use my passes',
                     'propose': 'Propose passes for me (stock gauge to product gauge)'}
RECIPE_SPLIT_WORDS = {'equal_reductions_else_margin': 'Equal reductions where the limits allow, '
                                                      'else the largest smallest margin',
                      'largest_smallest_margin': 'The largest smallest margin to the limits'}
RECIPE_REEL_WORDS = {'move_tension': 'Move the tension onto the reel\'s limit and say so',
                     'report_minimum': 'Keep the tension and only report it'}
RECIPE_ORIGIN_WORDS = {'measured': 'Measured or read from the recipe sheet',
                       'estimated': 'Estimated'}
RECIPE_ROUTE_WORDING = 'Your passes (optional: the tool compares them with its proposal)'
_PROPOSE = ('recipe_mode', ('propose',))


def _rq(id_, step, group, key, kind, wording, help_, **kw):
    kw.setdefault('unknown', 'null')
    return _q(id_, step, group, key, kind, wording, help_, **kw)


RECIPE_INPUT_QUESTIONS = (
    _rq('recipe_mode', 'rolling', RECIPE_CHOICE_GROUP, 'setup_check.recipe.mode', 'choice',
        'Where the passes come from',
        '"Use my passes": the tool checks the route you enter, as before. "Propose passes for '
        'me": the tool proposes the passes from the stock gauge to the product gauge within the '
        'limits it knows of, checks them as a route, and compares them with your passes where '
        'you enter them. A proposal takes longer to run.',
        choices=_choices(('mine', 'propose'), RECIPE_MODE_WORDS)),
    _rq('recipe_stock', 'rolling', RECIPE_CHOICE_GROUP, 'setup_check.recipe.stock_thickness_m',
        'number', 'Stock gauge',
        'The gauge of the coil that enters the first pass. "Don\'t know": the entry gauge of '
        'the first of your passes, when you enter them.', unit='um', lo_si=1e-9, hi_si=0.01,
        show_if=_PROPOSE),
    _rq('recipe_product_gauge', 'rolling', RECIPE_CHOICE_GROUP,
        'setup_check.recipe.final_thickness_m', 'number', 'Product gauge',
        'The gauge the last pass makes, per sheet. Filled in from the product you chose (its '
        'typical final gauge in the catalogue); change it to your order\'s gauge. When the last '
        'pass is rolled doubled, the tool proposes the passes up to the gauge before doubling '
        'and shows the doubled pass after them as an estimate. Below 8 µm the lowest gauge '
        'depends on whether the last pass is rolled doubled: single sheet from 6 µm, doubled '
        'from 4 µm per sheet.', unit='um', lo_si=1e-9, hi_si=0.01,
        show_if=_PROPOSE),
    _rq('recipe_transfer', 'rolling', RECIPE_CHOICE_GROUP,
        'setup_check.recipe.transfer_thickness_m', 'numbers',
        'Transfer gauges, if your mill has one',
        'A gauge the coil must pass through, for example where it goes from one mill to the '
        'next. Up to four, each between the stock and the product gauge. "Don\'t know": none.',
        unit='um', unknown='empty', show_if=_PROPOSE),
)
RECIPE_CHOOSE_QUESTIONS = (
    _rq('recipe_max_reduction', 'rolling', RECIPE_CHOOSE_GROUP,
        'setup_check.recipe.max_reduction', 'number', 'Largest reduction in one pass',
        '"Don\'t know": the tool\'s choice, 60 %, the per-pass largest of two published mill '
        'listings. It is not your mill\'s value; enter yours if you have one (5 to 65 %).',
        unit='percent', lo_si=0.05, hi_si=0.65, show_if=_PROPOSE),
    _rq('recipe_split', 'rolling', RECIPE_CHOOSE_GROUP, 'setup_check.recipe.split', 'choice',
        'How the reduction is split among the passes',
        'Among the routes with the fewest passes. "Don\'t know": the tool\'s choice, equal '
        'reductions where every pass stays within the limits that block, else the route that '
        'keeps the largest smallest margin to them.',
        choices=_choices(rsearch.SPLITS, RECIPE_SPLIT_WORDS), show_if=_PROPOSE),
    _rq('recipe_reel_range', 'rolling', RECIPE_CHOOSE_GROUP, 'setup_check.recipe.reel_range',
        'choice', 'When a tension falls outside the reel\'s range',
        'The reel\'s range is the one you enter for the reels in Your mill. "Don\'t know": the '
        'tool\'s choice, the tension is moved onto the reel\'s limit and the result says so.',
        choices=_choices(rsearch.REEL_RANGES, RECIPE_REEL_WORDS),
        show_if=_PROPOSE),
    _rq('recipe_block_model_range', 'rolling', RECIPE_CHOOSE_GROUP,
        'setup_check.recipe.blocking', 'yesno',
        'Let the roll-gap model\'s range stop a pass',
        'Your mill\'s limits and the product\'s published limits always stop a pass. "Don\'t '
        'know" or No: the tool\'s choice, a pass outside the roll-gap model\'s range is marked, '
        'not stopped.', show_if=_PROPOSE),
    _rq('recipe_block_herringbone', 'rolling', RECIPE_CHOOSE_GROUP,
        'setup_check.recipe.blocking', 'yesno',
        'Let the herringbone band stop a pass',
        '"Don\'t know" or No: the tool\'s choice, a pass above the published herringbone band '
        '(a screen for hard aluminium-magnesium alloys) is marked, not stopped. Yes usually '
        'needs more passes.', show_if=_PROPOSE),
)
# "Your recipe values": the cells a plant has on its recipe sheet (SPEC27 package 5's plant
# cells, the pass being the last pass followed along the coil): (id, state, quantity id, unit,
# wording, help)
# the sign of a bending force, as the bending questions of "Your mill" say it
RV_BENDING_SIGN = (' Per chock; positive opens the roll gap at the barrel ends, negative closes '
                   'it.')
RECIPE_PLANT_CELLS = (
    ('rv_thread_speed', 'threading', 'thread_speed', 'm_min', 'Thread speed',
     'The exit strip speed while the head is threaded.'),
    ('rv_wraps_before_tension', 'tension_on', 'wraps_before_tension', 'count',
     'Wraps on the rewind before tension',
     'The tool has no model of it: your value is shown, not compared.'),
    ('rv_ramp_up_rate', 'ramp_up', 'ramp_rate.rate_m_s2', 'm_s2', 'Speed-up rate',
     'The acceleration of the exit strip from thread speed to the run speed.'),
    ('rv_ramp_down_rate', 'ramp_down', 'ramp_rate.rate_m_s2', 'm_s2', 'Slow-down rate',
     'The deceleration of the exit strip from the run speed to the tail speed.'),
    ('rv_trigger_radius', 'slow_down', 'trigger_radius', 'mm_dia',
     'Entry coil diameter at the slow-down trigger',
     'The diameter of the entry coil when the mill starts to slow down.'),
    ('rv_tail_speed', 'tail', 'tail_speed_length.speed_m_s', 'm_min', 'Tail speed',
     'The exit strip speed while the end of the coil runs out.'),
    ('rv_heel_wraps', 'heel', 'heel_wraps', 'count', 'Wraps left on the entry spool',
     'The wraps of the entry coil left on its spool, not rolled.'),
    ('rv_screw_threading', 'threading', 'screw_move', 'um', 'Screw move at threading',
     'The screw position at threading against its run position (negative: closed further).'),
    ('rv_screw_run', 'reach_run', 'screw_move', 'um', 'Screw move at the run speed',
     'The screw position when the run speed is reached, against its run position.'),
    ('rv_bending_threading', 'threading', 'bending_cold', 'kn_per_chock',
     'Bending at threading', 'The work-roll bending force set while threading.' + RV_BENDING_SIGN),
    ('rv_bending_ramp_up', 'ramp_up', 'bending_cold', 'kn_per_chock',
     'Bending at the end of speeding up',
     'The work-roll bending force when the run speed is reached.' + RV_BENDING_SIGN),
    ('rv_bending_run', 'run', 'bending_hot', 'kn_per_chock', 'Bending in the run',
     'The work-roll bending force at the run speed, rolls warm.' + RV_BENDING_SIGN),
    ('rv_bending_slow_down', 'slow_down', 'bending_hot', 'kn_per_chock',
     'Bending at the slow-down trigger',
     'The work-roll bending force when the mill starts to slow down.' + RV_BENDING_SIGN),
)
RECIPE_PLANT_BY_ID = {c[0]: c for c in RECIPE_PLANT_CELLS}
RECIPE_PLANT_UNIT = {'m_min': 'm/s', 'count': 'wraps', 'm_s2': 'm/s²', 'mm_dia': 'm', 'um': 'm',
                     'kn_per_chock': 'N per chock'}
RECIPE_VALUE_QUESTIONS = tuple(
    _rq(i, 'mill', RECIPE_VALUES_GROUP, f'setup_check.recipe.plant.cells.{st}.{qid}', 'number',
        w, h + ' Leave it at "Don\'t know" when you have no value: nothing is filled in for you.',
        unit=u, lo_si=(None if u in ('um', 'kn_per_chock') else 0), hi_si=None)
    for i, st, qid, u, w, h in RECIPE_PLANT_CELLS) + (
    _rq('rv_origin', 'mill', RECIPE_VALUES_GROUP, 'setup_check.recipe.plant.provenance',
        'choice', 'Where these values come from',
        'Measured on the mill or read from its recipe sheet, or estimated. "Don\'t know": the '
        'values are marked estimated.',
        choices=_choices(('measured', 'estimated'), RECIPE_ORIGIN_WORDS)),
)
RECIPE_QUESTIONS = tuple(q.validate() for q in RECIPE_INPUT_QUESTIONS + RECIPE_CHOOSE_QUESTIONS
                         + RECIPE_VALUE_QUESTIONS)
RECIPE_QUESTION_BY_ID = {q.id: q for q in RECIPE_QUESTIONS}
if set(RECIPE_QUESTION_BY_ID) & set(QUESTION_BY_ID) or \
        len(RECIPE_QUESTION_BY_ID) != len(RECIPE_QUESTIONS):
    raise RuntimeError('duplicate recipe question id')
RECIPE_FOLDS = (
    ('recipe_choose', RECIPE_CHOOSE_GROUP,
     'How the tool picks the passes it proposes: the fewest passes within the limits that '
     'block (your mill\'s limits and the product\'s published limits), each pass at most the '
     'largest reduction, the reduction split among them, tensions moved onto a reel\'s limit '
     'where needed. Each "Don\'t know" is the tool\'s own choice, stated in its help; none is '
     'a value of your mill.',
     tuple(q.id for q in RECIPE_CHOOSE_QUESTIONS)),
    ('recipe_values', RECIPE_VALUES_GROUP,
     'The values on your mill\'s recipe sheet for the last pass, state by state. Each is shown '
     'beside the tool\'s value in "The recipe, state by state" (in "Along the coil", so fill '
     'in "How a coil is run" too), with its window where the tool has one: a comparison, not a '
     'verdict.',
     ('rv_origin',) + tuple(c[0] for st in (s_ for s_, _, _ in rrec.STATES)
                            for c in RECIPE_PLANT_CELLS if c[1] == st)),
)
# the fold "Your recipe values": one sub-heading per state, in the coil's order
RECIPE_FOLD_SUBHEADINGS = {'recipe_values': tuple(
    (rrec.STATE_WORDS[st][:1].upper() + rrec.STATE_WORDS[st][1:],
     tuple(c[0] for c in RECIPE_PLANT_CELLS if c[1] == st))
    for st in (s_ for s_, _, _ in rrec.STATES) if any(c[1] == st for c in RECIPE_PLANT_CELLS))}
RECIPE_ORIGINS = ('product',)                # the product gauge filled in from the product

# ============================================================================= display choices
# SPEC28 package 9 (A4): how the set-up result is shown. A display preference, not a case
# question: it has its own table (as RECIPE_QUESTIONS has), is sent as ``meta.display_questions``,
# never enters QUESTIONS, ``case_from_answers``, the data sheet or a case, and changes nothing
# the engine computes (L-APP-25). The page sends the choice as ``display.setup_view`` beside the
# answers; the app keeps it in the run's ``meta.json`` as ``view_pref``; a run stored without it
# opens as the default.
SETUP_VIEWS = ('pass', 'route', 'both')
SETUP_VIEW_DEFAULT = 'both'                  # O26: both, the whole route first
DISPLAY_QUESTIONS = (
    {'id': 'setup_view', 'way_in': 'setup', 'kind': 'choice',
     'wording': 'Show the set-up result',
     'help': ('How the result shows the margins: one pass at a time, the whole route at once '
              '(checks as rows, passes as columns), or both. A display choice only: it changes '
              'nothing the tool computes, and you can change it on the result.'),
     'choices': [{'value': 'pass', 'label': 'Pass by pass', 'short': 'Pass by pass'},
                 {'value': 'route', 'label': 'The whole route (all passes)',
                  'short': 'The whole route'},
                 {'value': 'both', 'label': 'Both', 'short': 'Both'}],
     'default': SETUP_VIEW_DEFAULT},
)
DISPLAY_QUESTION_BY_ID = {q['id']: q for q in DISPLAY_QUESTIONS}
if set(DISPLAY_QUESTION_BY_ID) & (set(QUESTION_BY_ID) | set(RECIPE_QUESTION_BY_ID)) or \
        len(DISPLAY_QUESTION_BY_ID) != len(DISPLAY_QUESTIONS) or \
        [c['value'] for c in DISPLAY_QUESTION_BY_ID['setup_view']['choices']] != \
        list(SETUP_VIEWS):
    raise RuntimeError('display question ids or choices')


def display_choice(display):
    """The set-up view of a start request's ``display`` object: one of ``SETUP_VIEWS``, or None
    when none is given. Anything else is a ValueError (the app answers 400)."""
    if display is None:
        return None
    if not isinstance(display, dict) or set(display) - {'setup_view'}:
        raise ValueError('display must be an object with "setup_view" only')
    v = display.get('setup_view')
    if v is None:
        return None
    if v not in SETUP_VIEWS:
        raise ValueError('setup_view must be one of ' + ', '.join(SETUP_VIEWS))
    return v


# SPEC28 package 9 (A5): the interactive tables of the results and the controls each shows. The
# page draws a control on a table only when the control's row lists that table, so a control the
# owner finds noise is dropped by deleting its row (or one table from its row); nothing else
# changes. Package 10 adds the rows of its chart controls: a row names the chart families
# (``RESULT_CHARTS``) it is drawn on under ``charts``, as it names tables under ``tables``. Sent as
# ``meta.result_tables``, ``meta.result_charts`` and ``meta.result_controls``.
RESULT_TABLES = (
    ('limits', 'T1', 'How close each limit is (the set-up result)'),
    ('limits_grid', 'T2', 'Can the mill do these passes? (the mill data sheet card)'),
    ('recipe_states', 'T3', 'The recipe, state by state'),
    ('along_tables', 'T4', 'The tables of "Along the coil"'),
    ('windows', 'T5', 'How far each setting can go'),
    ('moves', 'T6', 'What moves the closest limits'),
    ('proposed_passes', 'T7', 'The proposed passes: what binds, pass by pass'),
    ('runs', 'T8', 'Previous runs'),
    ('shortlist', 'T9', 'The shortlist'),
    ('notes', 'T10', 'How far to trust this: the notes'),
    ('next_checks', 'T11', 'What to check next'),
    ('between_passes', 'T12', 'Between the passes: the passes'),          # SPEC30 package 11
)
RESULT_CONTROLS = (
    {'id': 'route_view', 'tables': ['limits'],
     'words': 'Pass by pass, the whole route, or both: the three choices at the top of the card '
              '(remembered for the run)'},
    {'id': 'sort', 'tables': ['limits', 'limits_grid', 'windows', 'moves', 'proposed_passes',
                              'shortlist'],
     'words': 'Sort the rows by a value the result carries (closest margin, worst share, room, '
              'effect, gauge, score); a second press goes back to the app\'s order'},
    {'id': 'filter_status', 'tables': ['limits', 'limits_grid', 'recipe_states', 'windows',
                                       'moves', 'runs', 'shortlist', 'notes', 'next_checks',
                                       'between_passes'],
     'words': 'Chips that keep only the rows of one kind (a status, a standing, a setting, '
              'outside only, asks for something, open or answered)'},
    {'id': 'search', 'tables': ['runs', 'notes'],
     'words': 'A search box over the words of a list'},
    {'id': 'columns', 'tables': ['limits_grid'],
     'words': 'Show or hide a column (a limit of the mill data sheet)'},
    {'id': 'pin_pass', 'tables': ['limits'], 'charts': ['recipe', 'pass_views', 'cards'],
     'words': 'Pin a pass: its column is marked in the whole route and its tab opens below; '
              'a click or Enter on a pass in a chart pins it too, and every chart with passes '
              'marks it'},
    {'id': 'pin_state', 'tables': ['recipe_states'],
     'words': 'Pin a state of the coil: its column is marked and "Copy" copies it'},
    {'id': 'end_switch', 'tables': ['recipe_states', 'along_tables', 'windows'],
     'words': 'Show one friction end or both'},
    {'id': 'copy', 'tables': ['limits', 'recipe_states', 'shortlist'],
     'words': 'Copy the rows shown as text (for a mail or the recipe sheet)'},
    {'id': 'csv', 'tables': ['limits', 'limits_grid', 'along_tables', 'proposed_passes',
                             'between_passes'],
     'words': 'Download the rows shown as a CSV file (each value with its SI number and unit)'},
    {'id': 'compare_two', 'tables': ['runs'],
     'words': 'Select two runs of the cause-finding path and compare them'},
    # SPEC28 package 10.4: the controls of the charts
    {'id': 'readout', 'tables': [], 'charts': ['along_coil', 'recipe', 'pass_views', 'cards',
                                               'between_passes'],
     'words': 'A read-out beside a chart: the arrow keys go from point to point and it says the '
              'value of every line shown there, in the words of the tooltip'},
    {'id': 'series_toggle', 'tables': [], 'charts': ['along_coil', 'recipe', 'cards'],
     'words': 'Show or hide one line of a chart (its key is a row of buttons); kept when the '
              'chart is drawn again'},
    {'id': 'zoom', 'tables': [], 'charts': ['along_coil', 'cards'],
     'words': 'Zoom in time: "Zoom in", "Zoom out", "Whole coil" (or "Whole time"), and on '
              '"Along the coil" the magnified start and end as "Start" and "End"'},
    {'id': 'export_png', 'tables': [], 'charts': ['along_coil', 'recipe', 'pass_views', 'cards',
                                                  'between_passes'],
     'words': 'Save a chart as a picture (PNG)'},
    {'id': 'export_svg', 'tables': [], 'charts': ['along_coil', 'recipe', 'pass_views', 'cards',
                                                  'between_passes'],
     'words': 'Save a chart as a drawing (SVG)'},
    {'id': 'export_csv', 'tables': [], 'charts': ['along_coil', 'recipe', 'pass_views', 'cards',
                                                  'between_passes'],
     'words': 'Save the points of a chart as a CSV file (each with its tooltip words)'},
)
# SPEC28 package 10: the chart families a chart control is drawn on
RESULT_CHARTS = (
    ('along_coil', 'The charts of "Along the coil" (speed, crown and bending, the tail)'),
    ('recipe', 'The proposed passes'),
    ('pass_views', 'Thinner or thicker, and Temperature'),
    ('cards', 'The charts of the add-on cards'),
    ('between_passes', 'The chart of "Between the passes"'),             # SPEC30 package 11
)
RESULT_TABLE_IDS = tuple(t[0] for t in RESULT_TABLES)
RESULT_CHART_IDS = tuple(t[0] for t in RESULT_CHARTS)
if any(t not in RESULT_TABLE_IDS for c in RESULT_CONTROLS for t in c['tables']) or \
        any(t not in RESULT_CHART_IDS for c in RESULT_CONTROLS for t in c.get('charts', ())) or \
        any(not c['tables'] and not c.get('charts') for c in RESULT_CONTROLS) or \
        len({c['id'] for c in RESULT_CONTROLS}) != len(RESULT_CONTROLS):
    raise RuntimeError('result control rows')

# nullable sub-objects the form may create when the starting point has none:
# path -> (plain name, required keys, defaults)
APP_PROV = {'provenance': 'entered in the band app'}
SECTIONS = {
    'gauge_control': ('gauge control', ('compensation_gain', 'bandwidth_hz'),
                      {'force_filter_hz': None}),
    'incoming_variation': ('the incoming-coil variation',
                           ('flow_stress_variation_fraction', 'coil_synchronous'), {}),
    'drive': ('the drive train', ('inertias_kg_m2', 'stiffnesses_n_m_rad'), {}),
    'hardening': ('the hardening law', ('law', 'prior_equivalent_strain',
                                        'reference_thickness_m', 'use_computed_flow_stress'),
                  {'provenance': 'entered in the band app'}),
    'width_model.coil': ('the wound coil', ('inner_radius_m', 'outer_radius_m',
                                            'winding_tension_pa'), {'compaction_factor': None}),
    'width_model.grinding': ('the roll grinder', ('traverse_speed_m_s', 'roll_rotation_hz'), {}),
    'width_model.numerics': ('the roll temperature grid', (), dict(bw.DEFAULT_NUMERICS)),
    'width_model.shape_inputs': ('the plant foil-model inputs',
                                 ('strip_stiffness_per_width_pa',
                                  'exit_tension_force_sensitivity_per_width_m',
                                  'bite_half_length_m'),
                                 {'provenance': 'entered in the band app'}),
    # a friction law chosen on the page starts from the engine's own defaults of the
    # placeholder law (bite_tribology.FrictionClosure), so choosing the second law never asks
    # for the placeholder's three numbers
    'tribology.friction_closure': ('the friction law', (),
                                   {'mu_b': bt.FrictionClosure().mu_b,
                                    'mu_v': bt.FrictionClosure().mu_v,
                                    'lambda0': bt.FrictionClosure().lambda0}),
    'width_model.flatness_control': ('the flatness control', ('valve_levels',
                                     'minimum_on_time_s', 'minimum_off_time_s',
                                     'dead_band_i_units'), APP_PROV),
    'width_model.zone_step_test': ('the zone step test', ('nozzle_indices',), APP_PROV),
    'width_model.local_coupling': ('the oil and metal across the width', (), APP_PROV),
    'width_model.coil_winding': ('the coil build-up', ('radial_law',), APP_PROV),
    'width_model.coil_winding.radial_law': ('the stack stiffness', ('kind',), {}),
    'width_model.coil_winding.ironing_roll': ('the ironing roll', ('load_per_width_n_m',
                                                                 'traction_coefficient'), {}),
    'width_model.coil_thermal': ('the coil cooling', ('surface_htc_w_m2k',
                                 'ambient_temperature_k', 'strip_conductivity_w_mk',
                                 'gap_medium'), {'provenance': 'entered in the band app'}),
    'width_model.span_alignment': ('the roller alignment', (), APP_PROV),
    'width_model.span_alignment.entry_span': ('the entry roller', (), {}),
    'width_model.span_alignment.exit_span': ('the exit roller', (), {}),
    'foil_gauge_control': ('the gauge control', ('gap_mode', 'gauge_distance_m',
                           'tension_loop_bandwidth_hz', 'tension_trim_limit_fraction'),
                           {'provenance': 'entered in the band app', 'smith_predictor': False}),
    'foil_gauge_control.speed': ('the speed limit', ('ramp_limit_m_s2',), {}),
    'foil_gauge_control.reels': ('the reels', (), {}),
    'foil_gauge_control.reels.entry': ('the entry coil', ('coil_radius_m', 'core_radius_m',
                                       'motor_inertia_kg_m2', 'runout_m', 'regulator'), {}),
    'measurement': ('a flatness or gauge measurement', (),
                    {'shapemeter': None, 'thickness_gauge': None, 'pass_records': None}),
    'measurement.shapemeter': ('the shapemeter', ('zone_width_m', 'zone_count'),
                               {'edge_zone_width_m': None, 'edge_zone_count_per_side': 0,
                                'centre_m': None, 'neighbour_spreading_fraction': 0.0,
                                'resolution_i_units': None, 'temperature_compensated': None,
                                'provenance': 'entered in the band app'}),
    'measurement.thickness_gauge': ('the thickness gauge', ('spot_length_m', 'time_constant_s'),
                                    {'sample_interval_s': None, 'position_m': None,
                                     'spot_width_m': None,
                                     'provenance': 'entered in the band app'}),
    'width_model.friction_stripe_screen': ('the friction stripe estimate', (),
                                           {'reference_half_peak_width_m': None, 'stripes': []}),
    'hardening.rate_temperature': ('the speed and temperature factor',
                                   ('rate_sensitivity', 'reference_strain_rate_per_s',
                                    'temperature_coefficient_per_k', 'reference_temperature_k'),
                                   {'rate_sensitivity_slope_per_k': 0.0,
                                    'provenance': 'entered in the band app',
                                    'use_rate_temperature': False}),
    'width_model.circumferential_layout': ('the spray layout around the roll', ('spray_arcs',),
                                           {'backup_contact': None,
                                            'provenance': 'entered in the band app'}),
    # SPEC23 package 11
    'mill_limits': ('the mill\'s data sheet', (), APP_PROV),
    'width_model.roll_stack': ('the roll model of your drawings',
                               ('bearing_centre_distance_m', 'bending_centre_distance_m'),
                               APP_PROV),
    'width_model.roll_stack.work_roll_ground_camber': ('the work-roll crown', ('form',), {}),
    'width_model.roll_stack.backup_roll_ground_camber': ('the backup-roll crown',
                                                         ('radius_amplitude_m',),
                                                         {'form': 'parabolic'}),
    'width_model.roll_stack.entry_profile': ('the profile of the incoming strip', ('form',), {}),
    'width_model.roll_ends': ('the roll ends', (), dict(APP_PROV, heaters=[])),
    'width_model.spray_rows': ('the rows of the spray bar', ('rows',), APP_PROV),
    # SPEC30 package 12: the header's feed (written only when answered; ``_feed_tidy``)
    'width_model.spray_header.feed': ('the header feed', ('end', 'pressure_fall_fraction'),
                                      APP_PROV),
    'width_model.lateral_flow': ('the sideways metal flow', ('beta',), APP_PROV),
    'recipe_checks': ('the product rules', (), APP_PROV),
    # SPEC24 package 10: the set-up check and what the product must meet
    'setup_check': ('the set-up check', (), dict(APP_PROV, per_pass='all')),
    'setup_check.targets': ('what the product must meet', (), dict(APP_PROV, confirmed=False)),
    'setup_check.targets.thickness_tolerance': ('your own thickness tolerance', ('plus_minus',),
                                                dict(APP_PROV, kind='relative',
                                                     judged_by='not_stated')),
    'setup_check.targets.flatness_limit': ('the flatness limit on the order',
                                           ('value_i_units', 'measured_as'), APP_PROV),
    'setup_check.disturbances': ('the disturbance sizes', (), APP_PROV),
    'setup_check.stock': ('the stock', (), APP_PROV),
    'setup_check.handling': ('the handling time', (), APP_PROV),
    # SPEC25 package 9: how a coil is run, the reel drives, the speed law
    'setup_check.along_coil': ('how a coil is run', (), APP_PROV),
    'mill_limits.entry_reel_drive': ('the unwind reel drive', (), APP_PROV),
    'mill_limits.exit_reel_drive': ('the rewind reel drive', (), APP_PROV),
    'tribology.speed_law': ('the law of friction against speed', ('form', 'provenance'), {}),
}
SECTION_NAMES = {'width_model': 'roll thermal model', 'tribology': 'rolling-oil data',
                 'lubrication': 'simple oil film check', 'coolant': 'simple spray coverage check'}


def questions(step=None):
    """The question table as JSON-ready dicts (optionally one step)."""
    return [q.to_dict() for q in QUESTIONS if step is None or q.step == step]


def ask_first_ids(family=None, exit_thickness_m=None):
    """Ids of the 'ask first' observation questions for a kind of band (None: both kinds)."""
    out = []
    for q in QUESTIONS:
        if q.step != 'see' or not q.ask_first:
            continue
        if q.family == 'foil':
            if family == 'transverse' or exit_thickness_m is None or \
                    exit_thickness_m >= bw.FOIL_GAUGE_M:
                continue
        elif q.family not in ('both', family) and family is not None:
            continue
        out.append(q.id)
    return out


# ============================================================================= case access
def _get(case, key):
    cur = case
    for part in key.split('.'):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def _has_path(case, key):
    cur = case
    for part in key.split('.')[:-1]:
        if not isinstance(cur, dict) or not isinstance(cur.get(part), dict):
            return False
        cur = cur[part]
    return isinstance(cur, dict)


def strip_edge_m(case):
    """Barrel coordinate [m] of the strip edge on the header-start side, by the engine's own
    convention (``band_width.Facts``): strip centre = ``width_model.strip_centre_m``, else half
    the width-model barrel, else half the coolant barrel; 0 when neither section exists."""
    w = case.get('width_model')
    width = case['pass']['width_m']
    if w is not None:
        centre = (w['strip_centre_m'] if w.get('strip_centre_m') is not None
                  else w['roll']['barrel_length_m'] / 2)
    elif case.get('coolant') is not None:
        centre = case['coolant']['barrel_length_m'] / 2
    else:
        return 0.0
    return centre - width / 2


def nozzle_layout(case):
    """Nozzle positions [m] on the barrel of the case's spray header (``roll_thermal.
    SprayHeader``, the engine's layout), or [] without a width model."""
    w = case.get('width_model')
    if w is None:
        return []
    if isinstance(w.get('spray_rows'), dict):
        # SPEC29 package 19: with rows (each with its own spacing or blocks) the nozzles are the
        # engine's flat list over the rows, as the drawing and the nozzle marks read them; a
        # header without rows is counted as before
        return list(bw.spray_layout(case)['nozzle_positions_m'])
    h = w['spray_header']
    header = rt.SprayHeader(nozzle_pitch_m=h['nozzle_pitch_m'], standoff_m=h['standoff_m'],
                            spray_angle_rad=h['spray_angle_rad'],
                            offset_angle_rad=h['offset_angle_rad'],
                            spray_mean_htc_w_m2k=h['spray_mean_htc_w_m2k'],
                            background_htc_w_m2k=h['background_htc_w_m2k'],
                            **bw.header_options(h))
    return list(header.nozzle_positions(w['roll']['barrel_length_m']))


def coverage_layout(case):
    """Nozzle positions [m] of the simple coverage check's header (``band_signatures.
    spray_coverage``, the engine's layout), or [] without a coolant section."""
    c = case.get('coolant')
    if c is None:
        return []
    return list(bsig.spray_coverage(c['barrel_length_m'], c['nozzle_pitch_m'], c['standoff_m'],
                                    c['spray_angle_rad'], c['offset_angle_rad'])
                ['nozzle_positions_m'])


def same_spray_header(case):
    """True when the width model's spray header and the coverage check's header have the same
    nozzles (count, and positions within 1 µm). Then they are one physical header and the band
    app keeps ONE set of nozzle marks for both (``canonical_nozzles``)."""
    try:
        a, b = nozzle_layout(case), coverage_layout(case)
    except (ValueError, ArithmeticError):
        return False
    return bool(a) and len(a) == len(b) and all(abs(x - y) <= 1e-6 for x, y in zip(a, b))


def effective_nozzle_levels(case):
    """The flow level of every nozzle that the width model simulates for this case, resolved
    by the engine itself (``band_width.spray_layout``: ``nozzle_levels``, else full flow, with
    every ``blocked_nozzle_indices`` entry at 0), or None without a width model."""
    if case.get('width_model') is None:
        return None
    return [float(x) for x in bw.spray_layout(case)['nozzle_levels']]


def coverage_blocked_from_levels(levels):
    """Coverage-check blocked nozzle indices for header levels: the check only knows on and
    off, so every nozzle below full flow (weak or blocked) counts as not spraying (the rule
    the worked examples follow)."""
    return [i for i, lv in enumerate(levels or []) if lv < 1.0]


def canonical_nozzles(case):
    """One set of nozzle marks (in place). A width model that marks nozzles at all keeps them
    as ``nozzle_levels`` = the engine's effective levels and no separate blocked list; when the
    coverage check has the same header, its blocked list is derived from those levels. The
    engine simulates exactly the same nozzle state before and after."""
    w = case.get('width_model')
    if w is None:
        return case
    if w.get('nozzle_levels') is not None or w.get('blocked_nozzle_indices'):
        w['nozzle_levels'] = effective_nozzle_levels(case)
        w['blocked_nozzle_indices'] = []
    if case.get('coolant') is not None and same_spray_header(case):
        case['coolant']['blocked_nozzle_indices'] = coverage_blocked_from_levels(
            w.get('nozzle_levels'))
    return case


def _num_si(q, label, value, unit, origin):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        lab = unit_label(unit)
        raise AnswerError(f'"{label}" must be a number' + (f' in {lab}.' if lab else '.'), q.id)
    if unit == 'pos_mm':
        return value / 1e3 + origin
    return to_si(value, unit)


def _num_display(value, unit, origin):
    if unit == 'pos_mm':
        return _r12(round((value - origin) * 1e3, 9))      # 1e-9 mm: drop binary noise
    return from_si(value, unit)


def _field_si(q, f, value, origin):
    label = f'{q.wording}: {f.label}'
    if value is None and f.optional:        # SPEC29 package 19: an optional field of any kind
        return None
    if f.kind == 'number':
        if value is None and f.optional:
            return None
        return _num_si(q, label, value, f.unit, origin)
    if f.kind == 'numbers':
        if not isinstance(value, list):
            raise AnswerError(f'"{label}" must be a list of numbers.', q.id)
        return [_num_si(q, label, v, f.unit, origin) for v in value]
    if f.kind == 'text':
        if value is None:
            return None
        if not isinstance(value, str):
            raise AnswerError(f'"{label}" must be text.', q.id)
        return value.strip() or None
    if f.kind == 'yesno':
        if value is not None and not isinstance(value, bool):
            raise AnswerError(f'"{label}" must be yes, no or unknown.', q.id)
        return value
    if value not in [c[0] for c in f.choices]:
        raise AnswerError(f'"{label}": choose one of the listed answers.', q.id)
    return value


def _field_display(f, value, origin):
    if value is None:
        return None
    if f.kind == 'number':
        return _num_display(value, f.unit, origin)
    if f.kind == 'numbers':
        return [_num_display(v, f.unit, origin) for v in value]
    return value


# a lower limit this small (SI) only keeps a value off 0 (the question's range)
TINY_LOWER_LIMIT_SI = 1e-8


def _outside_words(q):
    """Second audit of issue 73: an answer outside the question's own range, said with that
    range in the question's unit (a limit rounded into the range)."""
    hi = _si_number(q, q.hi_si, toward=-1) if q.hi_si is not None else None
    if q.lo_si is not None and 0 < q.lo_si <= TINY_LOWER_LIMIT_SI:
        low = 'more than 0'                      # a guard against 0, said as such
    elif q.lo_si == 0:
        low = 'from 0' if hi is not None else 'not negative'
    elif q.lo_si is not None:
        lo = _si_number(q, q.lo_si, unit=hi is None, toward=1)
        low = None if lo is None else f'from {lo}' if hi is not None else f'at least {lo}'
    else:
        low = ''
    if low is None or (q.hi_si is not None and hi is None):
        return f'{_head(q)} is outside the range the tool accepts.'
    if not low:
        return f'{_head(q)} must be at most {hi}.'
    if hi is None:
        return f'{_head(q)} must ' + ('not be negative.' if low == 'not negative'
                                       else f'be {low}.')
    join = ' to ' if low.startswith('from') else ' and at most '
    return f'{_head(q)} must be {low}{join}{hi}.'


def answer_to_si(q, value, origin_m=0.0):
    """One answer in display units -> the case value (SI). ``None`` means unknown."""
    if value is None:
        return None
    if q.kind == 'number':
        out = _num_si(q, q.wording, value, q.unit, origin_m)
        if q.lo_si is not None and out < q.lo_si or q.hi_si is not None and out > q.hi_si:
            raise AnswerError(_outside_words(q), q.id)
        return out
    if q.kind in ('positions', 'numbers', 'nozzles'):
        if not isinstance(value, list):
            raise AnswerError(f'{_head(q)} must be a list of numbers.', q.id)
        return [_num_si(q, q.wording, v, q.unit, origin_m) for v in value]
    if q.kind == 'yesno':
        if not isinstance(value, bool):
            raise AnswerError(f'{_head(q)} must be yes, no or unknown.', q.id)
        return value
    if q.kind == 'text':
        if not isinstance(value, str):
            raise AnswerError(f'{_head(q)} must be text.', q.id)
        return value.strip() or None
    if q.kind == 'choice':
        if value not in [c[0] for c in q.choices]:
            raise AnswerError(f'"{q.wording}": choose one of the listed answers.', q.id)
        return value
    if q.kind == 'ticks':                       # issue 95: several answers, in listed order
        ok = [c[0] for c in q.choices]
        if not isinstance(value, list) or any(v not in ok for v in value):
            raise AnswerError(f'"{q.wording}": tick the listed answers only.', q.id)
        if bhist.NOTHING in value and len(set(value)) > 1:
            raise AnswerError(bhist.NOTHING_ALONE, q.id)
        return [v for v in ok if v in value] or None
    # list of records
    if not isinstance(value, list) or not all(isinstance(x, dict) for x in value):
        raise AnswerError(f'{_head(q)} must be a list of entries.', q.id)
    if q.id == 'idle_rolls':                    # SPEC30 package 11
        return _idle_rolls_to_case(q, value)
    if q.id == 'bp_waits':                      # SPEC30 package 11
        return _waits_to_case(q, value)
    if q.key in PARALLEL_LISTS:                 # rows -> one object of parallel arrays
        if not value:
            return None
        arrays, defaults = PARALLEL_LISTS[q.key]
        rows = [{f.name: _field_si(q, f, item.get(f.name), origin_m) for f in q.fields}
                for item in value]
        return dict(defaults, **{arr: [r[name] for r in rows] for name, arr in arrays.items()})
    if (q.key in NULL_WHEN_EMPTY_LISTS or q.key in ('measurement.pass_records',
                                                    'mill_limits.main_drive_power_curve',
                                                    'width_model.spray_rows.rows',
                                                    'width_model.circumferential_layout.'
                                                    'spray_arcs')) and not value:
        return None                     # no points: the single viscosity value is used
    out = []
    for item in value:
        rec = {}
        for f in q.fields:
            rec[f.name] = _field_si(q, f, item.get(f.name), origin_m)
        if q.key == 'schedule' and not rec.get('label'):
            rec['label'] = f'pass {len(out) + 1}'
        if q.key == 'schedule':
            _route_row_extras(q, rec, item)
        if q.key == 'width_model.events' and rec.get('label') is None:
            rec.pop('label')
        if q.key == 'measurement.pass_records':
            rec['label'] = rec.get('label') or f'record {len(out) + 1}'
            rec['provenance'] = 'entered in the band app'
            for k in ('forward_slip_fraction', 'torque_per_work_roll_nm', 'exit_speed_m_s'):
                if rec.get(k) is None:
                    rec.pop(k, None)
        if q.key == 'width_model.spray_rows.rows':        # SPEC23 package 11
            rec.update(_row_to_case(rec))
        if q.key == 'kinematics.gear_meshes' and not rec.get('name'):
            rec['name'] = f'gear mesh {len(out) + 1}'
        if q.key == 'kinematics.bearings' and not rec.get('name'):
            rec['name'] = f'bearing {len(out) + 1}'
        if q.key == 'kinematics.grinder_marks':     # a count OR the grinder's speeds
            for k in ('marks_per_circumference', 'wheel_rotation_hz', 'roll_rotation_hz'):
                if rec.get(k) is None:
                    rec.pop(k, None)
        out.append(rec)
    return out


def answer_from_si(q, value, origin_m=0.0):
    """One case value (SI) -> the answer in display units (``None`` when null)."""
    if value is None:
        return None
    if q.kind == 'number':
        return _num_display(value, q.unit, origin_m)
    if q.kind in ('positions', 'numbers', 'nozzles'):
        return [_num_display(v, q.unit, origin_m) for v in value]
    if q.kind == 'ticks':
        return list(value) or None
    if q.id == 'idle_rolls':                    # SPEC30 package 11: {rolls, provenance}
        return [{f.name: _field_display(f, r.get(f.name), origin_m) for f in q.fields}
                for r in value.get('rolls') or []] or None
    if q.id == 'bp_waits':
        # SPEC30 package 11: the passes with a wait (``answers_from_case`` gives one row per
        # route pass after the first)
        f = q.fields[1]
        return [{'pass': lab, f.name: _field_display(f, s_, origin_m)}
                for lab, s_ in (value.get('wait_before_s') or {}).items()] or None
    if q.kind == 'list' and q.key in PARALLEL_LISTS:
        arrays = PARALLEL_LISTS[q.key][0]
        fields = {f.name: f for f in q.fields}
        n = len(value[next(iter(arrays.values()))])
        return [{name: _field_display(fields[name], value[arr][i], origin_m)
                 for name, arr in arrays.items()} for i in range(n)]
    if q.kind == 'list' and q.key == 'width_model.spray_rows.rows':
        # SPEC29 package 19: the block fields only where the row has them (a row without
        # blocks reads as before)
        return [dict({f.name: _field_display(f, item.get(f.name), origin_m) for f in q.fields
                      if f.name not in ROW_LAYOUT_ANSWER_FIELDS
                      or item.get(f.name) is not None},
                     stays_on_when_zone_closes=ROW_STAYS_ON_FROM_CASE[
                         item.get('stays_on_when_zone_closes')], **_row_layout_answers(item))
                for item in value]
    if q.kind == 'list' and q.key == 'schedule':
        # the logged force only where a row has one (a route without forces reads as before)
        return [dict({f.name: _field_display(f, item.get(f.name), origin_m) for f in q.fields
                      if f.name != 'measured_roll_force_n'
                      or item.get('measured_roll_force_n') is not None},
                     **{k: item[k] for k in ROUTE_ROW_EXTRAS if k in item}) for item in value]
    if q.kind == 'list':
        return [{f.name: _field_display(f, item.get(f.name), origin_m) for f in q.fields}
                for item in value]
    return value


def _idle_rolls_to_case(q, value):
    """SPEC30 package 11: the rows of "Rolls the strip turns" as the case's
    ``setup_check.along_coil.idle_rolls`` ({rolls, provenance}; None without a row). Each roll
    takes its inertia, or its mass with its construction (a tube with its wall); the wall of a
    roll that is not a tube is not used (the page hides it). Refused in plain words otherwise."""
    if not value:
        return None
    rolls = []
    for i, item in enumerate(value, 1):
        rec = {f.name: _field_si(q, f, item.get(f.name), 0.0) for f in q.fields}
        who = f'"{q.wording}", roll {i}'
        if rec.get('form') != 'tube':
            rec['wall_m'] = None
        d = rec['diameter_m']
        if not 0 < d <= ccourse.IDLE_ROLL_MAX_DIAMETER_M:
            raise AnswerError(f'{who}: the diameter must be more than 0 and at most '
                              f'{ccourse.IDLE_ROLL_MAX_DIAMETER_M * 1000:.0f} mm.', q.id)
        has_j = rec['inertia_kg_m2'] is not None
        has_m = rec['mass_kg'] is not None or rec['form'] is not None
        if has_j and has_m:
            raise AnswerError(f'{who}: give the inertia, or the mass with its construction, '
                              'not both.', q.id)
        if not has_j and not has_m:
            raise AnswerError(f'{who}: give its inertia, or its mass and construction.', q.id)
        if has_m and (rec['mass_kg'] is None or rec['form'] is None):
            raise AnswerError(f'{who}: give the mass and the construction together.', q.id)
        if rec['form'] == 'tube' and rec['wall_m'] is None:
            raise AnswerError(f'{who}: a tube needs its wall thickness.', q.id)
        if rec['wall_m'] is not None and not 0 < rec['wall_m'] < d / 2:
            raise AnswerError(f'{who}: the wall must be more than 0 and below half the '
                              'diameter.', q.id)
        for k, what in (('mass_kg', 'mass'), ('inertia_kg_m2', 'inertia')):
            if rec[k] is not None and not rec[k] > 0:
                raise AnswerError(f'{who}: the {what} must be more than 0.', q.id)
        if rec['drag_torque_n_m'] is not None and rec['drag_torque_n_m'] < 0:
            raise AnswerError(f'{who}: the drag torque must not be negative.', q.id)
        roll = {'name': rec.get('name') or f'roll {i}', 'side': rec['side'], 'diameter_m': d}
        roll.update({k: rec[k] for k in ccourse.IDLE_ROLL_KEYS[3:] if rec.get(k) is not None})
        rolls.append(roll)
    return {'rolls': rolls, 'provenance': APP_PROV['provenance']}


def _waits_to_case(q, value):
    """SPEC30 package 11: the rows of "Between the passes" as the case's
    ``setup_check.between_passes`` (None when no row has a wait)."""
    f = q.fields[1]
    waits = {}
    for item in value:
        h = item.get(f.name)
        if h is None:
            continue
        lab = item.get('pass')
        if not isinstance(lab, str) or not lab.strip():
            raise AnswerError(f'"{q.wording}": a wait needs its pass.', q.id)
        sec = _field_si(q, f, h, 0.0)
        if not 0 <= sec <= bpw.MAX_WAIT_S:
            raise AnswerError(f'"{q.wording}": the wait before {_short(lab)} must be from 0 to '
                              f'{BP_MAX_WAIT_H} h.', q.id)
        waits[lab] = sec
    return {'wait_before_s': waits, 'provenance': APP_PROV['provenance']} if waits else None


def bp_route(case):
    """SPEC30 package 11: the route passes after the first, [{label, name}], as the set-up
    check reads the route of ``case`` (``setup_check.route``); [] for a route of one pass or a
    case it cannot read."""
    sc_ = case.get('setup_check') if isinstance(case.get('setup_check'), dict) else {}
    try:
        passes, _, _ = scheck.route(case, {'route_labels': sc_.get('route_labels')})
    except (KeyError, TypeError, ValueError, IndexError, AttributeError):
        return []
    return [{'label': p['label'], 'name': bpw.short_name(p)} for p in passes[1:]]


def bp_waits_answer(case):
    """The answer of ``bp_waits`` for a case: one row per route pass after the first (the
    wait in h, or None), then any waited label the route does not have (the check refuses it);
    None without waits."""
    sc_ = case.get('setup_check') if isinstance(case.get('setup_check'), dict) else {}
    bp = sc_.get('between_passes')
    waits = (bp or {}).get('wait_before_s') if isinstance(bp, dict) else None
    if not isinstance(waits, dict) or not waits:
        return None
    f = QUESTION_BY_ID['bp_waits'].fields[1]
    labels = [r['label'] for r in bp_route(case)]
    return ([{'pass': lab, f.name: _field_display(f, waits.get(lab), 0.0)} for lab in labels]
            + [{'pass': lab, f.name: _field_display(f, w, 0.0)} for lab, w in waits.items()
               if lab not in labels])


def _route_row_extras(q, rec, item):
    """SPEC26 package 3: a route row's keys beside its fields. The logged force and its other
    keys are written only when a force is entered (R5: a row without one is as before); a force
    entered here reads "entered in the band app" unless the row carries its own provenance (a
    case file's). The estimate marker stays only with a flow stress (it records that the value
    came from the estimate action; the page drops it when the person types a value)."""
    if rec.get('measured_roll_force_n') is None:
        rec.pop('measured_roll_force_n', None)
    else:
        prov = item.get('measured_provenance')
        rec['measured_provenance'] = (prov.strip() if isinstance(prov, str) and prov.strip()
                                      else APP_PROV['provenance'])
        for k in ('measured_forward_slip_fraction', 'measured_torque_per_work_roll_n_m'):
            v = item.get(k)
            if v is not None:
                rec[k] = _num_si(q, f'{q.wording}: {ROUTE_EXTRA_WORDS[k]}', v, 'ratio', 0.0)
    if item.get(bproc.ESTIMATE_MARKER) is True and rec.get('mean_flow_stress_pa') is not None:
        rec[bproc.ESTIMATE_MARKER] = True


ROW_STAYS_ON_FROM_CASE = {None: 'by_role', True: 'yes', False: 'no'}


ROW_LAYOUT_FIELDS = ('block_counts', 'block_spacings_m', 'block_widths_m')
ROW_LAYOUT_ANSWER_FIELDS = ROW_LAYOUT_FIELDS + ('first_nozzle_position_m', 'side')


# Issue 93: the bounds of a spray header (``MIN_NOZZLE_SPACING_M``, ``MAX_NOZZLE_COUNT``),
# checked on the built case before the engine lays out its nozzles: the question's own range
# reaches only its answer; the coverage check's copy, the blocks of the rows and a case file
# carry spacings and counts of their own.
def _min_spacing_words():
    return _si_number(QUESTION_BY_ID['nozzle_pitch'], MIN_NOZZLE_SPACING_M, toward=1)


def _block_spacing_words(i):
    return ('Rows of the spray header: the spacing of a block must be at least '
            f'{_min_spacing_words()} (block {i + 1}).')


def _equal_nozzle_count(length, pitch, first=None):
    """The nozzles of an equal header, counted as ``roll_thermal.SprayHeader.nozzle_positions``
    and ``band_signatures.spray_coverage`` lay them out."""
    if first is None:
        return max(1, int(math.floor(length / pitch + 1e-9)))
    return max(0, int(math.floor((length - first) / pitch + 1e-9)) + 1)


def _header_nozzle_count(d, length, pitch):
    """The nozzles of a header or row dict ``d`` (its positions, its blocks, else its equal
    spacing ``pitch`` on the barrel ``length``); None when a value is not a usable number (the
    engine's validation then reports it)."""
    xs = d.get('nozzle_positions_m')
    if isinstance(xs, list):
        return len(xs)
    bl = d.get('blocks')
    if isinstance(bl, list) and bl:
        counts = [b.get('count') if isinstance(b, dict) else None for b in bl]
        if all(isinstance(c, int) and not isinstance(c, bool) for c in counts):
            return sum(counts)
        return None
    if not (_isnum(pitch) and pitch > 0 and _isnum(length) and length > 0):
        return None
    first = d.get('first_nozzle_position_m')
    return _equal_nozzle_count(length, pitch, first if _isnum(first) else None)


def spray_bounds_problem(case):
    """(text, question id) of the first spacing or nozzle count of the case's spray headers
    outside the check's bounds, or None."""
    q = QUESTION_BY_ID['nozzle_pitch']

    def small(v):
        return _isnum(v) and v < MIN_NOZZLE_SPACING_M

    def section(d, k):
        v = d.get(k) if isinstance(d, dict) else None
        return v if isinstance(v, dict) else None
    w, c = section(case, 'width_model'), section(case, 'coolant')
    hs, roll, sr = section(w, 'spray_header'), section(w, 'roll'), section(w, 'spray_rows')
    rows = [r for r in (sr or {}).get('rows') or [] if isinstance(r, dict)] \
        if isinstance((sr or {}).get('rows'), list) else []
    if hs is not None and not bsr.has_layout(hs) and small(hs.get('nozzle_pitch_m')):
        return _outside_words(q), q.id
    if c is not None and small(c.get('nozzle_pitch_m')):
        return _outside_words(q), q.id
    for d in ([hs] if hs is not None else []) + rows:
        bl = d.get('blocks')
        for i, b in enumerate(bl if isinstance(bl, list) else []):
            if isinstance(b, dict) and small(b.get('spacing_m')):
                if d is hs:                            # the header's own blocks (a case file)
                    return (f'{_head(q)}: the spacing of a block must be at least '
                            f'{_min_spacing_words()} (block {i + 1}).', q.id)
                return _block_spacing_words(i), 'spray_rows'
    for k, r in enumerate(rows):
        if small(r.get('nozzle_pitch_m')):
            return ('Rows of the spray header: the distance between nozzles of a row must be at '
                    f'least {_min_spacing_words()} (row {k + 1}).', 'spray_rows')
    most = MAX_NOZZLE_COUNT
    length = (roll or {}).get('barrel_length_m')
    pitch = (hs or {}).get('nozzle_pitch_m')
    if rows:
        counts = [_header_nozzle_count(r, length, r.get('nozzle_pitch_m', pitch)) for r in rows]
        if None not in counts and sum(counts) > most:
            return (f'Rows of the spray header: the rows would have {sum(counts)} nozzles '
                    f'together; the tool takes at most {most}. Check the distance between '
                    'nozzles and the blocks of each row.', 'spray_rows')
    header_words = ('The spray header would have {} nozzles; the tool takes at most '
                    f'{most}. Check the distance between nozzles and the barrel length.')
    if hs is not None and not rows:
        n = _header_nozzle_count(hs, length, pitch)
        if n is not None and n > most:
            return header_words.format(n), q.id
    if c is not None:
        n = _header_nozzle_count(c, c.get('barrel_length_m'), c.get('nozzle_pitch_m'))
        if n is not None and n > most:
            return header_words.format(n), q.id
    return None


def check_spray_bounds(case):
    """``spray_bounds_problem`` raised as the plain answer error."""
    got = spray_bounds_problem(case)
    if got is not None:
        raise AnswerError(*got)


def _route_flow_stress_bounds(case, way_in=None):
    """Issue 93: a flow stress of a route row is refused where the engine's pass check
    (``band_products.check_pass``) refuses it: more than 0, at most ``MAX_FLOW_STRESS_PA``."""
    q = QUESTION_BY_ID['flow_stress']
    top = _si_number(q, bprod.MAX_FLOW_STRESS_PA, toward=-1)
    for r in case.get('schedule') or []:
        v = r.get('mean_flow_stress_pa') if isinstance(r, dict) else None
        if _isnum(v) and not 0 < v <= bprod.MAX_FLOW_STRESS_PA:
            head = (SETUP_WORDS['route_wording'] if way_in == 'setup'
                    else QUESTION_BY_ID['route'].wording)
            raise AnswerError(f'{head}, pass "{r.get("label") or "unnamed"}": the flow stress '
                              f'must be more than 0 and at most {top}.', 'route')


def _row_layout(rec):
    """SPEC29 package 19: the block fields of a spray row (page) -> the engine's ``blocks``,
    ``first_nozzle_position_m`` and ``side`` (``spray_rows.validate_layout``), in place; blank
    fields leave the row as before (no key)."""
    counts, spacings, widths = (rec.pop(k, None) or [] for k in ROW_LAYOUT_FIELDS)
    qid = 'spray_rows'
    if counts or spacings:
        if len(counts) != len(spacings):
            raise AnswerError(f'Rows of the spray header: give one spacing for each block '
                              f'({len(counts)} blocks of nozzles, {len(spacings)} spacings).', qid)
        if widths and len(widths) != len(counts):
            raise AnswerError(f'Rows of the spray header: give one pattern width for each block '
                              f'({len(counts)} blocks), or leave it blank.', qid)
        blocks = []
        for i, (c, sp) in enumerate(zip(counts, spacings)):
            if not (isinstance(c, (int, float)) and float(c).is_integer() and c >= 1):
                raise AnswerError('Rows of the spray header: the nozzles of a block are a whole '
                                  f'number of 1 or more (block {i + 1}).', qid)
            if not sp >= MIN_NOZZLE_SPACING_M:           # issue 93
                raise AnswerError(_block_spacing_words(i), qid)
            b = {'count': int(c), 'spacing_m': sp}
            if widths:
                if not widths[i] > 0:
                    raise AnswerError('Rows of the spray header: a pattern width must be more than '
                                      f'0 (block {i + 1}).', qid)
                b['footprint_width_m'] = widths[i]
            blocks.append(b)
        rec['blocks'] = blocks
    elif widths:
        raise AnswerError('Rows of the spray header: a pattern width per block needs the blocks '
                          '(their nozzles and spacings).', qid)
    if rec.get('first_nozzle_position_m') is None:
        rec.pop('first_nozzle_position_m', None)
    side = rec.pop('side', None)
    if side in bsr.SIDES:
        rec['side'] = side


def _row_layout_answers(item):
    """The block fields of a spray row of the case (answers_from_case); blank without blocks."""
    bl = item.get('blocks') or []
    out = {}
    if bl:
        out['block_counts'] = [b['count'] for b in bl]
        out['block_spacings_m'] = [from_si(b['spacing_m'], 'mm') for b in bl]
        if all(b.get('footprint_width_m') is not None for b in bl):
            out['block_widths_m'] = [from_si(b['footprint_width_m'], 'mm') for b in bl]
    if item.get('side') in bsr.SIDES:
        out['side'] = item['side']
    return out


def _row_to_case(rec):
    """A spray row of the page -> the engine's row keys: "stays on" yes / no / as its kind; a
    row said to stay on is not switched by the zone valves (the engine refuses both). SPEC29
    package 19: its blocks of spacing, first nozzle and side (``_row_layout``)."""
    _row_layout(rec)
    so = {'by_role': None, 'yes': True, 'no': False}[rec['stays_on_when_zone_closes']]
    out = {'stays_on_when_zone_closes': so}
    if so:
        out['zone_controlled'] = False
    if rec.get('coolant_temperature_k') is None:
        out['coolant_temperature_k'] = None
    return out


def _empty(value):
    return value is None or value == []


# ============================================================================= presets
WORKED_EXAMPLES = (
    ('example_battery_foil', 'band_diagnosis_battery_foil.json', 'Worked example: battery foil',
     'Battery foil 50 -> 30 µm on the synthetic foil mill, lengthwise bands at two places. The '
     'observations were generated by the model, not seen on a plant.'),
    ('example_lengthwise_bands', 'band_diagnosis_lengthwise_bands.json',
     'Worked example: lengthwise bands on sheet',
     'Sheet 300 -> 210 µm on the synthetic sheet mill, bands along the strip at three places. '
     'The observations were generated by the model, not seen on a plant.'),
    ('example_thin_gauge_chatter', 'band_diagnosis_thin_gauge_chatter.json',
     'Worked example: marks across thin sheet',
     'Transverse marks whose spacing grows with speed. The observations were generated by the '
     'model, not seen on a plant.'),
    ('example_bearing_order', 'band_diagnosis_bearing_order.json',
     'Worked example: marks with a fixed spacing',
     'Transverse marks whose spacing stays the same at two speeds, modelled on a published '
     'case. The observations were generated by the model, not seen on a plant.'),
    ('example_realistic_header', 'band_diagnosis_realistic_header.json',
     'Worked example: battery foil with a typical spray header',
     'The battery-foil example with nozzles that overlap as nozzle makers recommend and a fan '
     'that is stronger in the middle (a stand-in shape). The observations were generated by '
     'the model for the battery-foil example\'s header, not seen on a plant.'),
    ('example_mill_data', 'band_diagnosis_mill_data.json',
     'Worked example: battery foil with the mill\'s data sheet and roll drawings',
     'The battery-foil example with a mill data sheet (a synthetic record from sales listings, '
     'not this mill), assumed bearing and bender centres, and the product rules: the result '
     'checks every pass against the data sheet and shows what the rolls do. The observations '
     'were generated by the model, not seen on a plant.'),
)
MILL_PRESETS = (
    ('foil_mill', 'foil', 'Typical foil mill',
     'The synthetic single-stand four-high foil mill of the battery-foil demo (barrel 1.5 m, '
     'work rolls 270 mm). Typical values, not your mill.'),
    ('sheet_mill', 'sheet', 'Typical sheet mill',
     'The synthetic single-stand four-high sheet mill of the lengthwise demo (barrel 1.7 m, '
     'work rolls 400 mm). Typical values, not your mill.'),
)


def as_v2(case):
    """A validated ``physicroll.band_case.v2`` copy of a v1 or v2 case (v1 gains null v2
    sections and observation fields, as ``band_diagnosis.validate_case`` normalises them)."""
    out = bd.validate_case(case)
    out['case_schema'] = bd.CASE_SCHEMA_V2
    for k in bw.OBS_V2_ALL:
        out['observation'].setdefault(k, None)
    out = json.loads(json.dumps(out, allow_nan=False))
    bd.validate_case(out)
    return out


def presets(worked_examples=None):
    """Named starting points: the two packaged mills of the product survey and, when the
    caller supplies them (``{example_id: case dict}``, read from ``scenarios/``), the four demo
    scenarios as worked examples. Each: id, label, description, kind, generated_by_model,
    case (a validated v2 case)."""
    out = []
    for pid, kind, label, desc in MILL_PRESETS:
        out.append({'id': pid, 'label': label, 'description': desc, 'kind': 'mill',
                    'mill_kind': kind, 'generated_by_model': False,
                    'case': as_v2(bsurvey.default_mill_case(kind))})
    for pid, filename, label, desc in WORKED_EXAMPLES:
        if worked_examples and pid in worked_examples:
            out.append({'id': pid, 'label': label, 'description': desc, 'kind': 'example',
                        'source_file': filename, 'generated_by_model': True,
                        'case': as_v2(worked_examples[pid]), 'way_in': 'causes'})
    # SPEC24 package 10: the worked example of the set-up path (its observations are the
    # mill-data example's; the set-up path does not read them)
    for pid, filename, label, desc in SETUP_EXAMPLES:
        if worked_examples and pid in worked_examples:
            out.append({'id': pid, 'label': label, 'description': desc, 'kind': 'example',
                        'source_file': filename, 'generated_by_model': True,
                        'case': as_v2(worked_examples[pid]), 'way_in': 'setup'})
    return out


def file_preset(case):
    """A starting point from an opened case file (validated by the engine; issue 93: its spray
    headers within the check's bounds first, so that a spacing of 0 or a fraction of a
    millimetre is refused in plain words before the engine lays out the nozzles)."""
    if isinstance(case, dict):
        check_spray_bounds(case)
    return {'id': 'case_file', 'label': f'Case file: {case.get("name", "unnamed")}',
            'description': 'Opened from a case file.', 'kind': 'file',
            'generated_by_model': False, 'case': as_v2(case)}


LITERATURE_LABEL = 'typical values from the literature, to confirm'


def product_defaults(product_id, exit_thickness_m=None, entry_thickness_m=None):
    """Starter values for a catalogue product (``band_survey`` starter case on the default mill
    of its gauge class; alloy and temper from ``band_products.proposed_material`` where the
    product has a grade table). Returns display-unit answers labelled as literature values."""
    case, row = bsurvey.product_starter_case(product_id, exit_thickness_m, entry_thickness_m,
                                             override_source='band app')
    ids = ('product', 'entry_gauge', 'exit_gauge', 'strip_width', 'exit_speed', 'flow_stress',
           'entry_tension', 'exit_tension', 'alloy', 'temper', 'alloy_stated', 'yield_stress',
           'doubled')
    origin = strip_edge_m(case)
    values = {i: answer_from_si(QUESTION_BY_ID[i], _get(case, QUESTION_BY_ID[i].key), origin)
              for i in ids}
    return {'product_id': product_id, 'mill_kind': row['mill'], 'label': LITERATURE_LABEL,
            'values': values,
            'suggested': ['alloy', 'temper'] if case['material'].get('alloy_temper_stated')
            is False else [],
            'notes': [n for n in case['notes'] if not n.startswith('Replace the pass')]}


# ============================================================================= answers <-> case
def _norm_answers(answers):
    if answers is None:
        answers = {}
    if not isinstance(answers, dict):
        raise ValueError('answers must be a JSON object')
    values = answers.get('values') or {}
    origins = answers.get('origins') or {}
    if not isinstance(values, dict) or not isinstance(origins, dict):
        raise ValueError('answers.values and answers.origins must be JSON objects')
    unknown = sorted(set(values) - set(QUESTION_BY_ID) - set(RECIPE_QUESTION_BY_ID))
    if unknown:
        raise ValueError(f'unknown question ids: {", ".join(unknown)}')
    for k, v in origins.items():
        if k in RECIPE_QUESTION_BY_ID and v in RECIPE_ORIGINS:
            continue                    # SPEC27 package 7: the product gauge from the product
        if k not in QUESTION_BY_ID or v not in ORIGINS:
            raise ValueError(f'origin of {k!r} must be one of {ORIGINS}')
    own = answers.get('own_mill', False)
    if not isinstance(own, bool):
        raise ValueError('own_mill must be true or false')
    name = answers.get('name')
    if name is not None and (not isinstance(name, str) or len(name) > 200):
        raise ValueError('name must be text of at most 200 characters')
    return values, origins, own, (name or '').strip()


def _preset_of(preset):
    if isinstance(preset, dict) and 'case' in preset and 'id' in preset:
        return preset
    if isinstance(preset, dict):
        return file_preset(preset)
    raise ValueError('preset must be a starting point from presets() or a case dict')


def _set(case, key, value, created, missing_section):
    parts = key.split('.')
    cur = case
    for i, part in enumerate(parts[:-1]):
        path = '.'.join(parts[:i + 1])
        if cur.get(part) is None:
            if path in SECTIONS:
                cur[part] = copy.deepcopy(SECTIONS[path][2])
                created.add(path)
            else:
                missing_section.add(path)
                return
        cur = cur[part]
    cur[parts[-1]] = value


def _decide(q, values, origins, base, base_origin, new_origin):
    """(use_answer, si_value, origin) for one question."""
    given = values.get(q.id)
    base_si = _get(base, q.key)
    base_disp = answer_from_si(q, base_si, base_origin)
    origin = origins.get(q.id)
    if q.unknown == 'preset':
        if given is None or origin == 'preset':
            return False, base_si, 'preset'
        if given == base_disp and base_origin == new_origin:
            return True, base_si, origin or 'preset'
        return True, answer_to_si(q, given, new_origin), origin or 'estimated'
    if given is None:
        return True, (None if q.unknown == 'null' else []), None
    if given == base_disp and base_origin == new_origin:
        return True, copy.deepcopy(base_si), None
    return True, answer_to_si(q, given, new_origin), None


def _origin_note(origins_by_key):
    parts = []
    for o in ORIGINS[:2]:
        ks = sorted(k for k, v in origins_by_key.items() if v == o)
        parts.append(f'{o}: {", ".join(ks) if ks else "none"}')
    return (f'{ORIGIN_NOTE} ({"; ".join(parts)}; every other mill, pass and material value: '
            'preset).')


def _parse_origin_note(notes):
    out = {}
    for n in notes or []:
        if n.startswith(ORIGIN_NOTE):
            body = n[len(ORIGIN_NOTE):].strip(' ().')
            for part in body.split('; '):
                o, _, ks = part.partition(': ')
                if o in ORIGINS[:2] and ks != 'none':
                    for k in ks.split(', '):
                        out[k.strip()] = o
    return out


def case_from_answers(answers, preset):
    """Build a validated ``physicroll.band_case.v2`` dict from form answers and a starting point
    (an entry of ``presets()``, ``file_preset(case)`` or a case dict).

    ``answers``: {'values': {question id: display value or None}, 'origins': {question id:
    'measured' | 'estimated' | 'preset'}, 'own_mill': bool ("these are my mill's real
    values"), 'name': text}. Raises ``ValueError`` naming the question in plain words."""
    values, origins, own, name = _norm_answers(answers)
    values = _feed_hidden(values)                 # SPEC30 package 12
    flat_target = values.get('flatness_target') == 'flat'
    if values.get('flatness_target') != 'loose_edges':     # issue 95: the case of before
        values = {k: v for k, v in values.items()
                  if k not in ('flatness_target', 'flatness_target_edge')}
    if values.get('fault_kind') == bfault.BANDS:  # issue 95 (rank 2): bands is "not chosen"
        values = dict(values, fault_kind=None)
    pre = _preset_of(preset)
    base = pre['case']
    case = copy.deepcopy(base)
    base_origin = strip_edge_m(base)
    created, missing = set(), set()
    origin_by_key, person_obs, example_obs, missing_q = {}, [], [], []
    # positions last: their conversion uses the strip edge of the new case
    order = sorted(QUESTIONS, key=lambda q: (q.unit == 'pos_mm' or any(
        f.unit == 'pos_mm' for f in q.fields)))
    for q in order:
        new_origin = strip_edge_m(case) if (q.unit == 'pos_mm' or any(
            f.unit == 'pos_mm' for f in q.fields)) else base_origin
        use, si, origin = _decide(q, values, origins, base, base_origin, new_origin)
        if q.origin_tracked:
            if _has_path(base, q.key) and _get(base, q.key) is not None or use:
                origin_by_key[q.key] = origin
        if not use:
            continue
        if not _has_path(case, q.key) and si in (None, []):
            continue
        before = len(missing)
        _set(case, q.key, si, created, missing)
        if len(missing) > before:
            missing_q.append(q.id)
        if q.also_keys and values.get(q.id) is not None and origin != 'preset' \
                and si != _get(base, q.key):
            for k in q.also_keys:
                if _has_path(case, k):
                    _set(case, k, si, created, missing)
        if q.step == 'see' and not _empty(values.get(q.id)):
            same = values.get(q.id) == answer_from_si(q, _get(base, q.key), base_origin)
            (example_obs if same and pre.get('generated_by_model') else person_obs).append(q.id)
    if missing:
        names = sorted({SECTION_NAMES.get(m.split('.')[0], m) for m in missing})
        raise AnswerError('Your starting point has no ' + ' or '.join(names) + ', so some '
                          'answers cannot be used. Start from the typical foil mill or sheet '
                          'mill to enter them.', missing_q[0] if missing_q else None)
    for path in sorted(created):
        label, required, _ = SECTIONS[path]
        sec = _get(case, path)
        lack = [r for r in required if sec.get(r) is None]
        if lack:
            qs = _required_questions(path, lack)
            raise AnswerError(f'To use {label}, also answer: ' + '; '.join(
                dict.fromkeys(q.wording.rstrip('?') for q in qs)) + '.',
                (qs[0] if qs else QUESTIONS[0]).id)
    _roll_set_tidy(case, base, values)           # SPEC30 package 10
    _phase2_to_case(case, flat_target)
    _tidy_optional(case, values)
    _phase2_tidy(case)
    _phase3a_tidy(case)
    _speed_law_tidy(case)
    if (answers or {}).get('way_in') == 'setup':
        _setup_tidy(case, values)
        _coil_run_tidy(case)
        _recipe_tidy(case, base, values, origins)       # SPEC27 package 7
    _spec30_tidy(case, base, values)              # SPEC30 package 11 (both ways in)
    _feed_tidy(case, base)                        # SPEC30 package 12 (both ways in)
    if (answers or {}).get('way_in') != 'setup' and sensitivity_asked(case):
        # SPEC24 package 10 review: a starting point (an opened case file, the set-up example)
        # that asks for the sensitivity run never runs it unannounced on the causes path either;
        # the page says that it is offered on the set-up path
        case['setup_check']['sensitivity'] = None
    if case.get('hardening') is not None:
        law = case['hardening'].get('law')
        if law not in bproc.HARDENING_LAW_KEYS:
            raise AnswerError('Choose the work-hardening law (power or Voce) or leave all '
                              'hardening answers unknown.', 'hardening_law')
        other = [k for lw, ks in bproc.HARDENING_LAW_KEYS.items() if lw != law for k in ks
                 if k not in bproc.HARDENING_LAW_KEYS[law]]      # stage_iv_slope_pa is shared
        for k in other:
            case['hardening'].pop(k, None)
        for k in ('provenance',) + bproc.HARDENING_LAW_KEYS[law]:
            case['hardening'].setdefault(k, None)
    # SPEC26 package 3: every route row checked as built (3.1), then the pass under study's
    # friction from its route row's logged force (3.2)
    _check_route_rows(case, (answers or {}).get('way_in'))
    _route_flow_stress_bounds(case, (answers or {}).get('way_in'))     # issue 93
    _pass_estimate_mark(case, base, answers or {})
    _pass_force_rule(case, base, origin_by_key, (answers or {}).get('way_in'))
    # the person's identity of the case
    # a set-up check without a name is named by its way in and product, never after the
    # typical mill it started from ("default foil mill")
    if not name and pre.get('kind') == 'mill' and (answers or {}).get('way_in') == 'setup':
        pid = (case.get('material') or {}).get('product')
        pname = next((p.name for p in bprod.products() if p.id == pid), None) if pid else None
        name = 'Set-up check' + (f', {sentence_name(pname)}' if pname else '')
    case['name'] = name or base.get('name') or 'band app case'
    case['synthetic'] = not own
    counts = {o: sum(1 for v in origin_by_key.values() if v == o) for o in ORIGINS}
    who = [f'{k} ({o})' for k, o in sorted(origin_by_key.items()) if o != 'preset']
    prov = [f'Built with the band app from the starting point "{pre["label"]}".',
            ('The person marked the mill values as their own mill\'s real values.' if own else
             'Not marked as the person\'s own mill values: the case is synthetic.'),
            f'Mill, pass and material values entered by the person: {counts["measured"]} '
            f'measured, {counts["estimated"]} estimated'
            + (f' ({", ".join(who[:12])}{", ..." if len(who) > 12 else ""})' if who else '')
            + f'; {counts["preset"]} left at the starting point\'s values.',
            f'Observations answered by the person: {len(person_obs)}.']
    if example_obs:
        prov.append(f'Observations kept from the worked example ({len(example_obs)}) were '
                    'generated by the model, not seen on a plant.')
    base_prov = base.get('provenance', '')
    if len(base_prov) > 400:
        cut = base_prov.rfind('. ', 0, 400)
        base_prov = base_prov[:cut + 1] if cut > 100 else base_prov[:400].rstrip() + '...'
    prov.append(f'Starting point provenance: {base_prov}')
    case['provenance'] = ' '.join(prov)
    notes = [n for n in base.get('notes', []) if not n.startswith(NOTE_PREFIX)]
    notes.append(_origin_note(origin_by_key))
    notes.append(NOTE_PREFIX + f'starting point {pre["id"]}; observations answered by the person: '
                 + (', '.join(person_obs) if person_obs else 'none') + '.')
    case['notes'] = notes
    # SPEC19 packages 4 and 5: the simulated flatness loop and the step test read the
    # shapemeter; without one (the person answered "don't know") their settings are left out
    wm = case.get('width_model')
    if isinstance(wm, dict) and not ((case.get('measurement') or {}).get('shapemeter')):
        for key in ('flatness_control', 'zone_step_test'):    # SPEC19 packages 4 and 5
            if wm.get(key) is not None:
                wm[key] = None
    # SPEC22: the optional header keys are written only when answered (defaults otherwise)
    sh = (wm or {}).get('spray_header') if isinstance(wm, dict) else None
    if isinstance(sh, dict):
        for key in bw.HEADER_OPTIONAL:
            if key in sh and sh[key] is None:
                del sh[key]
    # issue 95: the history answers are written only when given (the case of before otherwise)
    ob = case.get('observation')
    if isinstance(ob, dict):
        for key in bhist.OBS_KEYS:
            if key in ob and ob[key] in (None, []):
                del ob[key]
        # issue 95 (rank 2): the kind of fault and its answers likewise; "Bands" is the case
        # of before (no key)
        for key in bfault.OBS_KEYS:
            if key in ob and (ob[key] is None or (key == bfault.KIND_KEY
                                                  and ob[key] == bfault.BANDS)):
                del ob[key]
    case = json.loads(json.dumps(case, allow_nan=False))
    check_spray_bounds(case)                     # issue 93: before the engine lays out nozzles
    bd.validate_case(case)
    canonical_nozzles(case)                      # one set of nozzle marks, as the engine reads
    bd.validate_case(case)
    if (answers or {}).get('way_in') == 'setup':
        _recipe_doubled_check(bd.validate_case(copy.deepcopy(case)))     # SPEC27 A2
    return case


ROUTE_NEEDS_FRICTION = 'needs a friction, or the roll force you logged (kN)'
HARDENING_PLACE = 'What are you rolling?, More details, Hardening'
ESTIMATE_ACTION = 'Use an estimated figure'


def _route_flow_stress_need(case):
    """The words of a route row without a flow stress: the three ways out of SPEC26 A3 (b)."""
    est = (f'press "{ESTIMATE_ACTION}" in the route' if (case.get('material') or {}).get(
        'product') else f'choose the product, then press "{ESTIMATE_ACTION}" in the route')
    return (f'needs a flow stress (MPa): type it, {est}, or use a work-hardening law for every '
            f'pass ({HARDENING_PLACE})')


def _law_covers(case, row):
    """A route row may leave its flow stress empty only with a hardening law in use whose
    reference gauge is at or above the row's entry gauge (the engine's rule, SPEC26 A4 (a))."""
    h = case.get('hardening') or {}
    ref = h.get('reference_thickness_m')
    return bool(h.get('use_computed_flow_stress')) and isinstance(ref, (int, float)) and \
        row.get('entry_thickness_m') is not None and ref >= row['entry_thickness_m']


def _check_route_rows(case, way_in=None):
    """SPEC26 3.1: a route row with neither friction nor logged force, or without flow stress
    and no hardening law that covers it, is refused for the route question, naming each pass
    and what it needs (and the ways out)."""
    needs = {}
    for r in case.get('schedule') or []:
        n = []
        if r.get('friction_coefficient') is None and r.get('measured_roll_force_n') is None:
            n.append(ROUTE_NEEDS_FRICTION)
        if r.get('mean_flow_stress_pa') is None and not _law_covers(case, r):
            n.append(_route_flow_stress_need(case))
        if n:
            needs.setdefault(tuple(n), []).append(r.get('label') or 'unnamed')
    if not needs:
        return
    head = (SETUP_WORDS['route_wording'] if way_in == 'setup'
            else QUESTION_BY_ID['route'].wording)
    parts = []
    for k, (n, labels) in enumerate(needs.items()):
        who = ('pass ' if len(labels) == 1 else 'passes ') + ', '.join(f'"{x}"' for x in labels)
        parts.append((f'{head}, {who}' if k == 0 else who[:1].upper() + who[1:]) + ': '
                     + '; '.join(n) + '.')
    raise AnswerError(' '.join(parts), 'route')


PASS_ESTIMATE_ANSWER = 'pass_flow_stress_estimated'
PASS_ESTIMATE_WORDS = ('The estimated figure taken from the route (the finished strip\'s '
                       'strength), not your mill\'s value. Type your own to replace it.')


def _pass_estimate_mark(case, base, answers):
    """SPEC26 package 3 review: the pass under study's flow stress carries the estimate's marker
    (``mean_flow_stress_estimated``, as on a route row) when "Study this pass" took it from a
    route row whose flow stress is the estimated figure; the page sets
    ``answers['pass_flow_stress_estimated']`` true then and false when the person types a flow
    stress on the pass question. Without the key the pass is marked when it is the same pass as
    a route row whose flow stress is estimated (its route row), or when the starting point's
    pass was marked and its flow stress is unchanged."""
    p = case['pass']
    flag = answers.get(PASS_ESTIMATE_ANSWER)
    if flag not in (None, True, False):
        raise ValueError(f'{PASS_ESTIMATE_ANSWER} must be true or false')
    if flag is None:
        # not set by the page: the pass is an estimated route row (the same bite-defining
        # values), or the starting point's marked pass unchanged
        bp_ = base['pass']
        flag = any(r.get(bproc.ESTIMATE_MARKER) and _same_bite(p, r)
                   for r in case.get('schedule') or []) or (
            bool(bp_.get(bproc.ESTIMATE_MARKER))
            and p.get('mean_flow_stress_pa') == bp_.get('mean_flow_stress_pa'))
    if flag is True and p.get('mean_flow_stress_pa') is not None:
        p[bproc.ESTIMATE_MARKER] = True
    else:
        p.pop(bproc.ESTIMATE_MARKER, None)


PASS_FORCE_KEYS = ('entry_thickness_m', 'exit_thickness_m', 'mean_flow_stress_pa',
                   'entry_tension_pa', 'exit_tension_pa')
PASS_FRICTION_FROM_ROW = 'Backed out of the roll force you logged for route pass {name} (see the ' \
                         'result).'


def _same_bite(a, b):
    """The pass under study and a route row agree on the bite-defining values other than the
    friction (``band_width.is_case_pass``'s keys and tolerance, SPEC26 1.4)."""
    for k in PASS_FORCE_KEYS:
        x, y = a.get(k), b.get(k)
        if x is None or y is None:
            if x is not y:
                return False
            continue
        if abs(x - y) > bw.CASE_PASS_REL_TOL * max(abs(x), abs(y)):
            return False
    return True


def pass_force_row(case):
    """The route row whose logged force the pass under study takes (SPEC26 3.2), or None: the
    first row with the pass's bite-defining values, a logged force and no friction."""
    for r in case.get('schedule') or []:
        if r.get('measured_roll_force_n') is not None and r.get('friction_coefficient') is None \
                and _same_bite(case['pass'], r):
            return r
    return None


def _pass_force_rule(case, base, origin_by_key, way_in=None):
    """SPEC26 3.2. The app has no force question for the pass under study (O6): its force comes
    from its route row. When the matching route row has a force and no friction and the
    friction question is left at the typical value, the pass takes the row's force (and the
    row's provenance, "entered in the band app" for a force typed here) and its friction is
    left empty, to be backed out of that force; an entered friction (measured or estimated) is
    kept and the force is taken beside it, so the result compares the two (L24). Without such
    a row a force the starting point's pass carried stays only while the pass is the starting
    point's own (the same bite-defining values); a pass left with neither is refused."""
    p, bp_ = case['pass'], base['pass']
    row = pass_force_row(case)
    for k in bproc.LOGGED_FORCE_KEYS:
        p.pop(k, None)
    if row is not None:
        p['measured_roll_force_n'] = row['measured_roll_force_n']
        p['measured_provenance'] = row.get('measured_provenance') or APP_PROV['provenance']
        if origin_by_key.get('pass.friction_coefficient', 'preset') == 'preset':
            p['friction_coefficient'] = None
        return
    if bp_.get('measured_roll_force_n') is not None and _same_bite(p, bp_):
        for k in bproc.LOGGED_FORCE_KEYS:
            if k in bp_:
                p[k] = copy.deepcopy(bp_[k])
    if p.get('friction_coefficient') is None and p.get('measured_roll_force_n') is None:
        who = 'the pass under study' if way_in == 'setup' else 'the pass where the bands show'
        raise AnswerError(f'Friction coefficient in the roll gap: {who} takes its '
                          'friction from the roll force logged for its route pass, and no route '
                          'pass with a logged force and no friction has its gauges, flow stress '
                          'and tensions now. Enter a friction, or use "Study this pass" on that '
                          'route pass.', 'friction')


SETUP_SECTION_DEFAULTS = {'product': None, 'route_labels': None, 'targets': None,
                          'disturbances': None, 'per_pass': 'all', 'per_pass_workers': None,
                          'sensitivity': None, 'provenance': APP_PROV['provenance']}
PRODUCT_REQUIRED_TEXT = 'Choose the product: the limits come from it.'


def _product_name(pid):
    try:
        return bprod.product(pid).name
    except (KeyError, ValueError, AttributeError):
        return next((p.name for p in bprod.products() if p.id == pid), str(pid))


def setup_product_notice(answers, preset):
    """The set-up path's one product (SPEC24 package 10 review): a starting point whose set-up
    check names another product than its material's is told once, under the product question,
    which product the check uses now (the one chosen there). [] off the set-up path or when
    the starting point's set-up product is not set or is the material's."""
    if (answers or {}).get('way_in') != 'setup':
        return []
    try:
        base = _preset_of(preset)['case']
    except (ValueError, TypeError, KeyError):
        return []
    sc_ = base.get('setup_check')
    own = sc_.get('product') if isinstance(sc_, dict) else None
    mat = (base.get('material') or {}).get('product')
    if own is None or own == mat:
        return []
    chosen = ((answers or {}).get('values') or {}).get('product')
    now = (f'The check here uses the product chosen below: {_product_name(chosen)}.' if chosen
           else 'Choose the product below: the check here uses the product chosen there.')
    return [{'question': 'product', 'kind': 'check',
             'text': f'This case file checked the set-up against {_product_name(own)}, not '
                     'against the product of its material ('
                     + (_product_name(mat) if mat else 'none chosen') + '). ' + now}]


def _setup_tidy(case, values):
    """SPEC24 package 10: the case of the set-up path. The product is required (the limits come
    from it); the set-up check is described (``SETUP_SECTION_DEFAULTS`` when the starting point
    has none); the sensitivity run is left out (it is its own, announced step:
    ``with_sensitivity``); an own tolerance or flatness limit left at "Don't know" is not
    described; the pinhole standard and grade of the coil group are the targets' too; route
    labels of the starting point that the route no longer has are dropped (the route then
    follows the chain rule of the set-up check, and its result says which rule it used)."""
    sc_ = case.get('setup_check')
    if not isinstance(sc_, dict):
        sc_ = case['setup_check'] = dict(SETUP_SECTION_DEFAULTS)
    # one product on the app's set-up path: the one the product question shows
    # (material.product); a case file's own set-up product is not carried (the check then
    # follows the material, and the page says so where the product is chosen:
    # ``setup_product_notice``); a case file run from the command line keeps it
    sc_['product'] = None
    if case['material'].get('product') is None:
        raise AnswerError(PRODUCT_REQUIRED_TEXT, 'product')
    sc_['sensitivity'] = None
    t = sc_.get('targets')
    if isinstance(t, dict):
        tt = t.get('thickness_tolerance')
        if isinstance(tt, dict) and tt.get('plus_minus') is None:
            t['thickness_tolerance'] = None
        fl = t.get('flatness_limit')
        if isinstance(fl, dict) and fl.get('value_i_units') is None:
            if fl.get('measured_as') is not None and not _empty(values.get('flatness_measured_as')):
                raise AnswerError('To use the flatness limit on the order, also answer: '
                                  + QUESTION_BY_ID['flatness_limit'].wording + '.',
                                  'flatness_limit')
            t['flatness_limit'] = None
    rc = case.get('recipe_checks')
    if isinstance(rc, dict) and (rc.get('pinhole_standard') or rc.get('pinhole_grade')):
        if not isinstance(sc_.get('targets'), dict):
            sc_['targets'] = copy.deepcopy(SECTIONS['setup_check.targets'][2])
        sc_['targets']['pinhole_standard'] = rc.get('pinhole_standard')
        sc_['targets']['pinhole_grade'] = rc.get('pinhole_grade')
    labels = sc_.get('route_labels')
    have = {r.get('label') for r in case.get('schedule') or []}
    if isinstance(labels, list) and not set(labels) <= have:
        sc_['route_labels'] = None


AC_TIMELINE_KEYS = ('thread_speed_m_s', 'thread_length_m', 'tension_on_time_s', 'ramp_up_m_s2',
                    'ramp_down_m_s2', 'ramp_up_time_s', 'ramp_down_time_s', 'tail_speed_m_s',
                    'tail_length_m', 'heel_wraps', 'entry_coil_radius_m', 'entry_core_radius_m',
                    'exit_core_radius_m')


def along_coil_asked(case):
    """Whether a case asks for the block "Along the coil" (SPEC25 package 9)."""
    sc_ = case.get('setup_check') if isinstance(case, dict) else None
    return isinstance(sc_, dict) and sc_.get('along_coil') is not None


def _coil_run_tidy(case):
    """SPEC25 package 9, the set-up path: "How a coil is run" with no value of the coil run
    entered is not described (the block is not computed), and a reel drive with nothing entered
    is null; the bearing oil film of a case file is kept as it is."""
    ac = (case.get('setup_check') or {}).get('along_coil')
    if isinstance(ac, dict) and all(ac.get(k) is None for k in AC_TIMELINE_KEYS) and \
            ac.get('bearing_oil_film') is None and \
            ac.get('inertia_compensation_error_fraction') is None:
        case['setup_check']['along_coil'] = None
    ml_ = case.get('mill_limits')
    if isinstance(ml_, dict):
        for k in mlim.REEL_DRIVE_KEYS:
            d = ml_.get(k)
            if isinstance(d, dict) and all(d.get(x) is None for x in mlim.DRIVE_KEYS
                                           if x != 'provenance'):
                ml_[k] = None


# ----------------------------------------------------------------------------- the recipe
# SPEC27 package 7: the answers of "Propose passes for me" and "Your recipe values" <-> the
# case's ``setup_check.recipe`` (set-up path only). Keys the app does not ask (a case file's
# grid steps, friction levels, other plant cells) are kept as the starting point has them.
RECIPE_FROM_PRODUCT = 'the product gauge filled in from the product'
RECIPE_CHOOSE_KEYS = (('recipe_max_reduction', 'max_reduction'), ('recipe_split', 'split'),
                      ('recipe_reel_range', 'reel_range'))
RECIPE_BLOCKING = (('recipe_block_model_range', 'model_range'),
                   ('recipe_block_herringbone', 'herringbone_band'))
MAX_TRANSFERS_ASKED = 4


def _recipe_cell_of(cells, st, qid):
    return next((c for c in cells if isinstance(c, dict) and c.get('pass') == rrec.LAST
                 and c.get('state') == st and c.get('quantity_id') == qid), None)


def _recipe_cell_origin(c):
    prov = (c or {}).get('provenance') or ''
    for o in ('measured', 'estimated'):
        if prov.endswith(f'({o})'):
            return o
    return None


def _recipe_plant(values, base_rc, route):
    """``setup_check.recipe.plant`` from the answers of "Your recipe values": the starting
    point's cells the app does not ask are kept in their place; an asked cell answered with the
    value it already had (and the same origin) keeps its own provenance."""
    base_plant = base_rc.get('plant') if isinstance(base_rc.get('plant'), dict) else {}
    base_cells = [c for c in base_plant.get('cells') or [] if isinstance(c, dict)]
    origin = values.get('rv_origin')
    prov = f'{APP_PROV["provenance"]} ({origin or "estimated"})'
    asked = {(st, qid): i for i, st, qid, *_ in RECIPE_PLANT_CELLS}
    answered = {}
    for i, st, qid, u, *_ in RECIPE_PLANT_CELLS:
        v = values.get(i)
        if v is None:
            continue
        q = RECIPE_QUESTION_BY_ID[i]
        old = _recipe_cell_of(base_cells, st, qid)
        if old is not None and isinstance(old.get('value'), (int, float)) and \
                answer_from_si(q, old['value']) == v and _recipe_cell_origin(old) in (None, origin):
            answered[(st, qid)] = copy.deepcopy(old)
        else:
            answered[(st, qid)] = {'pass': rrec.LAST, 'state': st, 'quantity_id': qid,
                                   'value': answer_to_si(q, v), 'unit': RECIPE_PLANT_UNIT[u],
                                   'provenance': prov}
    cells = []
    for c in base_cells:
        key = (c.get('state'), c.get('quantity_id'))
        if c.get('pass') == rrec.LAST and key in asked:
            if key in answered:
                cells.append(answered.pop(key))
        else:
            cells.append(copy.deepcopy(c))
    cells += [answered[k] for k in sorted(answered, key=lambda k: list(asked).index(k))]
    if not cells and route is None:
        return None
    return {'route': route, 'cells': cells,
            'provenance': base_plant.get('provenance') or APP_PROV['provenance']}


def _recipe_tidy(case, base, values, origins):
    """The case's ``setup_check.recipe`` from the answers of the set-up path. "Use my passes"
    with no recipe value entered leaves the case as before (no recipe block); with recipe values
    the passes are checked as entered and the values compared ("check_entered"). "Propose passes
    for me" asks for a stock and a product gauge, each of which may come from the passes you
    entered instead. Answers that hold no recipe question at all leave the starting point's."""
    if not any(k in values for k in RECIPE_QUESTION_BY_ID):
        return
    sc_ = case['setup_check']
    base_rc = (base.get('setup_check') or {}).get('recipe') if isinstance(
        base.get('setup_check'), dict) else None
    base_rc = base_rc if isinstance(base_rc, dict) else {}
    propose = values.get('recipe_mode') == 'propose'
    has_route = bool(case.get('schedule'))
    if not propose:
        keep = base_rc.get('mode', 'check_entered') == 'check_entered' and bool(base_rc)
        base_route = (base_rc.get('plant') or {}).get('route') if keep else None
        plant = _recipe_plant(values, base_rc if keep else
                              {'plant': base_rc.get('plant')}, base_route)
        if not keep and plant is None:
            if sc_.get('recipe') is not None:
                sc_['recipe'] = None
            return
        rc = copy.deepcopy(base_rc) if keep else {}
        rc.update(mode='check_entered', provenance=rc.get('provenance') or APP_PROV['provenance'],
                  plant=plant)
        sc_['recipe'] = rc
        return
    rc = copy.deepcopy(base_rc) if base_rc.get('mode') == 'propose' else {}
    rc['mode'] = 'propose'
    prov = rc.get('provenance') or APP_PROV['provenance']
    if origins.get('recipe_product_gauge') == 'product' and RECIPE_FROM_PRODUCT not in prov:
        prov += '; ' + RECIPE_FROM_PRODUCT
    elif origins.get('recipe_product_gauge') != 'product':
        prov = prov.replace('; ' + RECIPE_FROM_PRODUCT, '')
    rc['provenance'] = prov
    g = {}
    for qid in ('recipe_stock', 'recipe_product_gauge'):
        v = values.get(qid)
        g[qid] = None if v is None else answer_to_si(RECIPE_QUESTION_BY_ID[qid], v)
    tv = values.get('recipe_transfer')
    tr = [] if not tv else answer_to_si(RECIPE_QUESTION_BY_ID['recipe_transfer'], tv)
    stock, final = g['recipe_stock'], g['recipe_product_gauge']
    if stock is None and not has_route:
        raise AnswerError('"Propose passes for me" needs the stock gauge, or your passes (the '
                          'tool then starts from the entry gauge of the first).', 'recipe_stock')
    if final is not None:
        fl = recipe_floor(case, final)
        if fl['refused']:
            raise AnswerError(fl['words'], 'recipe_product_gauge')
    if stock is not None and final is not None and not final < stock:
        raise AnswerError(f'The product gauge ({_um_words(final * 1e6)} µm) must be below the '
                          f'stock gauge ({_um_words(stock * 1e6)} µm).', 'recipe_product_gauge')
    if len(tr) > MAX_TRANSFERS_ASKED:
        raise AnswerError(f'Enter at most {MAX_TRANSFERS_ASKED} transfer gauges.',
                          'recipe_transfer')
    lo, hi = final, stock
    for x in tr:
        if not x > 0 or (lo is not None and not x > lo) or (hi is not None and not x < hi):
            raise AnswerError(f'Each transfer gauge must lie between the stock and the product '
                              f'gauge ({_um_words(x * 1e6)} µm does not).', 'recipe_transfer')
    rc.update(stock_thickness_m=stock, final_thickness_m=final, transfer_thickness_m=tr)
    for qid, key in RECIPE_CHOOSE_KEYS:
        v = values.get(qid)
        if v is None:
            # the search's own default: max_reduction null reads 0.60 (and the validated case
            # keeps it so); split and reel_range take theirs only when absent, null is refused
            if key != 'max_reduction':
                rc.pop(key, None)
            elif key in rc:
                rc[key] = None
        else:
            rc[key] = answer_to_si(RECIPE_QUESTION_BY_ID[qid], v)
    blocking = [key for qid, key in RECIPE_BLOCKING if values.get(qid) is True]
    if blocking or 'blocking' in rc:
        rc['blocking'] = blocking
    rc['plant'] = _recipe_plant(values, base_rc, 'entered' if has_route else None)
    sc_['recipe'] = rc


def _recipe_doubled_check(case):
    """SPEC27 A2 on the app's path: a product whose last pass is rolled doubled is proposed up
    to the gauge before doubling (the tool does not model the doubled pass); with a route its
    product gauge is the exit gauge of that doubled pass. SPEC29 package 18: without a route
    the engine takes the gauge before doubling from the product gauge per sheet and the
    doubled pass's reduction (its 50 % rule, or the value of the case file), so a product gauge
    per sheet is enough; with neither, the product gauge is asked for."""
    rc = (case.get('setup_check') or {}).get('recipe')
    if not isinstance(rc, dict) or rc.get('mode') != 'propose':
        return
    pid = case['material'].get('product')
    if not pid or rreg.last_pass_doubled(pid, case)[0] != 'yes':
        return
    passes = []
    if case.get('schedule'):
        passes, _, _ = scheck.route(case, case['setup_check'])
    if not passes:
        if rc.get('final_thickness_m') is None:
            raise AnswerError(DOUBLED_ROUTE_TEXT, 'recipe_product_gauge')
        return
    h1 = passes[-1]['src']['exit_thickness_m']
    fin = rc.get('final_thickness_m')
    if fin is not None and not abs(fin - h1) <= 1e-9 * max(fin, h1):
        raise AnswerError(f'The last pass of this product is rolled doubled: the product gauge is '
                          f'the exit gauge of your doubled last pass, {_um_words(h1 * 1e6)} µm '
                          f'(you entered {_um_words(fin * 1e6)} µm). Set it to that gauge or '
                          'leave it to be filled in.', 'recipe_product_gauge')


DOUBLED_ROUTE_TEXT = ('The last pass of this product is rolled doubled (two sheets in one roll '
                      'gap). The tool does not model that pass, so it proposes the passes up to '
                      'the gauge before doubling: enter the product gauge per sheet (the gauge '
                      'before doubling is then taken at the tool\'s rule of 50 % reduction for '
                      'the doubled pass), or your passes under "' + RECIPE_ROUTE_WORDING + '", '
                      'ending with the doubled pass.')
RECIPE_FLOOR_KIND_FIRST = ('Answer whether the thinnest pass is rolled doubled first (What are you '
                           'rolling?, More details, Material): below 8 µm the lowest gauge the '
                           'tool accepts depends on it (single sheet from 6 µm, doubled from 4 µm '
                           'per sheet).')
RECIPE_FLOOR_KIND_WORDS = {'single_sheet': 'single sheet', 'doubled': 'per sheet, rolled doubled'}


def recipe_floor(case, gauge_m):
    """SPEC29 package 18: the product gauge of "Propose passes for me" against the floors of
    its kind of last pass (``thin_gauge.floor_level``; the kind from the case's answer, else the
    catalogue, ``reject_register.last_pass_doubled``). Returns {'level', 'kind', 'refused',
    'words', 'mark'}: refused below the floor of its kind (or, below 8 µm, while the kind is
    not known), the floors' sentence in plain words; covered with a mark: accepted, the mark
    shown under the field."""
    pid = (case.get('material') or {}).get('product')
    entered = (case.get('material') or {}).get('final_pass_doubled')
    if entered is not None:
        word = 'yes' if entered else 'no'
    elif pid:
        try:
            word = rreg.last_pass_doubled(pid, case)[0]
        except (KeyError, ValueError):
            word = 'not_known'
    else:
        word = 'not_known'
    kind = tg.kind_from_word(word)
    level, sentence, _ = tg.floor_level(gauge_m, kind)
    g = f'{_um_words(gauge_m * 1e6)} µm'
    out = {'level': level, 'kind': kind, 'refused': False, 'mark': '', 'words': ''}
    if level == tg.NEEDS_KIND:
        out.update(refused=True, words=RECIPE_FLOOR_KIND_FIRST)
    elif level == 'refuse':
        lowest = tg.floor_m(kind if kind in tg.KINDS else 'doubled', 'cover_marked')
        kw = RECIPE_FLOOR_KIND_WORDS.get(kind, 'for any kind of last pass')
        out.update(refused=True, words=(f'The product gauge of {g} is below the lowest gauge the '
                                        f'tool accepts ({_um_words(lowest * 1e6)} µm {kw}). '
                                        + clean(sentence)))
    elif level == 'cover_marked':
        reach = (' The tool does not propose passes to it: its roll gap reaches a strip of 8 µm '
                 'today.' if kind == 'single_sheet' else '')
        out['mark'] = (f'{g} {RECIPE_FLOOR_KIND_WORDS[kind]}: covered with a mark, not built to. '
                       + clean(sentence) + reach)
    elif level == 'build' and kind == 'doubled':
        out['note'] = (f'{g} per sheet, rolled doubled: inside the floors the tool is built to. '
                       'The tool proposes the passes to the gauge before doubling and shows the '
                       'doubled pass after them as an estimate.')
    return out


def recipe_product_gauge(case):
    """The product gauge the app fills in (origin "from the product"): the catalogue's typical
    final gauge of the chosen product (``band_survey.survey_pass``: the last pass of a published
    schedule, else the geometric middle of the published final-gauge span); for a product whose
    last pass is rolled doubled (A2), the exit gauge of the doubled last pass of your route, or
    nothing until the route is entered. Returns {'gauge_m', 'words'} or None."""
    pid = case['material'].get('product')
    if not pid:
        return None
    try:
        if rreg.last_pass_doubled(pid, case)[0] == 'yes':
            passes = []
            if case.get('schedule'):
                v = bd.validate_case(copy.deepcopy(case))
                passes, _, _ = scheck.route(v, v['setup_check'])
            if not passes:
                return {'gauge_m': None, 'words': DOUBLED_ROUTE_TEXT}
            h1 = passes[-1]['src']['exit_thickness_m']
            return {'gauge_m': h1, 'words': f'{_um_words(h1 * 1e6)} µm, the exit gauge of your '
                                             'doubled last pass (the product is rolled doubled)'}
        p = bprod.product(pid)
        sp = bsurvey.survey_pass(p)
        fg = p.final_gauge_m
        span = (f'{_um_words(fg.low * 1e6)} to {_um_words(fg.high * 1e6)} µm'
                if fg is not None and fg.low is not None and fg.high is not None else '')
        how = ('the last pass of a published schedule' if sp.get('schedule') else
               'the middle of the catalogue\'s final gauges' + (f', {span}' if span else ''))
        return {'gauge_m': sp['exit_thickness_m'],
                'words': f'{_um_words(sp["exit_thickness_m"] * 1e6)} µm, the product\'s typical '
                         f'final gauge in the catalogue ({how})'}
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


def _recipe_prefill(answers, case, notices):
    """SPEC27 package 7 (O13, A2): with "Propose passes for me", a product gauge left at
    "Don't know" or still the one filled in from the product is (re)filled from the product
    (``recipe_product_gauge``), origin "from the product"; a value the person typed is theirs.
    Said in a notice when the value changes."""
    vals = answers.get('values') or {}
    if answers.get('way_in') != 'setup' or vals.get('recipe_mode') != 'propose':
        return
    origins = answers.setdefault('origins', {})
    if vals.get('recipe_product_gauge') is not None and \
            origins.get('recipe_product_gauge') != 'product':
        return
    got = recipe_product_gauge(case)
    if not got or got['gauge_m'] is None:
        if origins.get('recipe_product_gauge') == 'product':
            vals['recipe_product_gauge'] = None
            origins.pop('recipe_product_gauge', None)
        return
    v = answer_from_si(RECIPE_QUESTION_BY_ID['recipe_product_gauge'], got['gauge_m'])
    if vals.get('recipe_product_gauge') != v:
        vals['recipe_product_gauge'] = v
        notices.append({'question': 'recipe_product_gauge', 'kind': 'check',
                        'text': f'Filled in from the product: {got["words"]}. Change it to your '
                                'order\'s gauge if it differs.'})
    origins['recipe_product_gauge'] = 'product'


def _recipe_answers(case):
    """(values, origins) of the recipe questions from a case (``answers_from_case``)."""
    sc_ = case.get('setup_check') if isinstance(case.get('setup_check'), dict) else {}
    rc = sc_.get('recipe') if isinstance(sc_.get('recipe'), dict) else None
    values = {q.id: None for q in RECIPE_QUESTIONS}
    origins = {}
    if rc is None:
        return values, origins
    propose = rc.get('mode') == 'propose'
    values['recipe_mode'] = 'propose' if propose else 'mine'
    if propose:
        for qid, key in (('recipe_stock', 'stock_thickness_m'),
                         ('recipe_product_gauge', 'final_thickness_m')):
            values[qid] = answer_from_si(RECIPE_QUESTION_BY_ID[qid], rc.get(key))
        tr = rc.get('transfer_thickness_m') or []
        values['recipe_transfer'] = (answer_from_si(RECIPE_QUESTION_BY_ID['recipe_transfer'], tr)
                                     if tr else None)
        for qid, key in RECIPE_CHOOSE_KEYS:
            values[qid] = answer_from_si(RECIPE_QUESTION_BY_ID[qid], rc.get(key))
        for qid, key in RECIPE_BLOCKING:
            values[qid] = True if key in (rc.get('blocking') or []) else None
        if RECIPE_FROM_PRODUCT in (rc.get('provenance') or '') and \
                values['recipe_product_gauge'] is not None:
            origins['recipe_product_gauge'] = 'product'
    plant = rc.get('plant') if isinstance(rc.get('plant'), dict) else {}
    cells = plant.get('cells') or []
    found = []
    for i, st, qid, *_ in RECIPE_PLANT_CELLS:
        c = _recipe_cell_of(cells, st, qid)
        if c is not None and isinstance(c.get('value'), (int, float)) and \
                not isinstance(c.get('value'), bool):
            values[i] = answer_from_si(RECIPE_QUESTION_BY_ID[i], c['value'])
            found.append(_recipe_cell_origin(c))
    if found and len(set(found)) == 1 and found[0] is not None:
        values['rv_origin'] = found[0]
    return values, origins


SPEED_LAW_PATH = 'tribology.speed_law'


def _speed_law_tidy(case):
    """SPEC25 package 9: the keys of the other form of an entered speed law are left out (the
    page hides them); a law with no form and no coefficient is not described."""
    t = case.get('tribology')
    law = t.get('speed_law') if isinstance(t, dict) else None
    if not isinstance(law, dict):
        return
    coeffs = ('e_folding_speed_m_s', 'standstill_excess', 'exponent', 'valid_from_m_s')
    if law.get('form') is None and all(law.get(k) is None for k in coeffs):
        t.pop('speed_law')
        return
    keep = {'plateau_exponential': ('e_folding_speed_m_s', 'standstill_excess'),
            'power': ('exponent', 'valid_from_m_s')}.get(law.get('form'), coeffs)
    for k in coeffs:
        if k not in keep:
            law[k] = None
    # issue 73: the coefficients its form needs, asked in the questions' words
    lack = [QUESTION_BY_KEY[f'{SPEED_LAW_PATH}.{k}']
            for k in bproc.SPEED_LAW_REQUIRED.get(law.get('form'), ()) if law.get(k) is None]
    if lack:
        raise AnswerError('To use the law of friction against speed, also answer: '
                          + '; '.join(q.wording for q in lack) + '.', lack[0].id)


def sensitivity_asked(case):
    """Whether a case asks for the sensitivity run of a set-up check (the app never runs it with
    the first run: on the set-up path it is offered on the result, SPEC24 package 10)."""
    sc_ = case.get('setup_check') if isinstance(case, dict) else None
    return isinstance(sc_, dict) and sc_.get('sensitivity') is not None


def with_sensitivity(case, passes='last_checked'):
    """A copy of a set-up case with the sensitivity run asked for (SPEC24 packages 7 and 8): the
    passes of open point O9 (the last checked pass by default), every setting, the default
    number of processes."""
    out = copy.deepcopy(case)
    if not isinstance(out.get('setup_check'), dict):
        raise ValueError('the case has no set-up check')
    out['setup_check']['sensitivity'] = {'passes': passes, 'settings': None, 'workers': None}
    return out


def _section_questions(path):
    return [q for q in QUESTIONS if q.key == path or q.key.startswith(path + '.')]


def _required_questions(path, lack):
    """The questions that answer the required keys ``lack`` of the section ``path``: the key's
    own question, else (issue 73: a key that is an object, such as the stack law of the coil
    build-up) the first question inside it."""
    out = []
    for r in lack:
        q = QUESTION_BY_KEY.get(f'{path}.{r}') or next(
            (x for x in _section_questions(f'{path}.{r}')), None)
        if q is not None:
            out.append(q)
    return out


STACK_LAW_KEYS = {'constant': ('radial_modulus_pa',), 'ratio_of_hoop_modulus': ('ratio',),
                  'pfeiffer': ('k1_pa', 'k2'), 'published_law': ()}
# the app's choice 'published_law' is the engine's kind 'published' (a bare "published" is a
# word of the page's own texts, so the choice keeps a value of its own)
STACK_LAW_APP_KIND = {'published_law': 'published'}


def _nozzle_count(case):
    w = case.get('width_model')
    try:
        return len(bw._header(w).nozzle_positions(w['roll']['barrel_length_m']))
    except (TypeError, KeyError, ValueError):
        return None


# SPEC29 package 19 (O16): typical spray headers as a fill-in link in "Spray header"; not a
# question and outside the counts. The answers it fills come from ``spray_rows.typical_header``
# (only spray answers), each marked "typical (literature), not your mill's".
TYPICAL_HEADER_CLASSES = (('foil_mill', 'a foil mill'), ('four_high_cold', 'a four-high cold mill'))
TYPICAL_HEADER_ORIGIN = 'typical (literature), not your mill\'s'
TYPICAL_HEADER_LEAD = 'Fill in a typical header for'
TYPICAL_TAG_WORDS = {'published': 'a published value', 'assumed': 'assumed by the tool',
                     'derived': 'worked out from the published values', 'entered': 'entered'}
_TYPICAL_KEYS = (('nozzle_pitch', 'nozzle_pitch_m'), ('nozzle_standoff', 'standoff_m'),
                 ('spray_angle', 'spray_angle_rad'), ('offset_angle', 'offset_angle_rad'))
_TYPICAL_BARREL_M = 10.0          # the two classes offered have one spacing: any barrel will do


def _cap1(t):
    return t[:1].upper() + t[1:] if t else t


def typical_headers():
    """The fill-in link's headers: per class its words, the answers it fills (display units;
    spray questions only) and where each value comes from in plain words. Nothing is computed
    from a case."""
    out = []
    for cid, words_ in TYPICAL_HEADER_CLASSES:
        t = bsr.typical_header(cid, _TYPICAL_BARREL_M)
        h = t['width_model']['spray_header']
        values, where = {}, {}
        for qid, key in _TYPICAL_KEYS:
            values[qid] = answer_from_si(QUESTION_BY_ID[qid], h[key])
            tv = t['values'].get(key) or {}
            where[qid] = TYPICAL_TAG_WORDS.get(tv.get('tag'), 'typical') + (
                f' ({_read_words(tv.get("read_level") or "")})' if tv.get('read_level') else '')
        sr = t['width_model']['spray_rows']
        side = h.get('side') if h.get('side') in bsr.SIDES else 'not_stated'
        values['spray_rows'] = None           # the class's header without rows of its own
        if sr:
            values['spray_rows'] = [
                {'role': r['role'], 'flow_share': from_si(r['flow_share'], 'percent'),
                 'stays_on_when_zone_closes': 'by_role', 'coolant_temperature_k': None,
                 'block_counts': None, 'block_spacings_m': None, 'first_nozzle_position_m': None,
                 'block_widths_m': None, 'side': side} for r in sr['rows']]
            tv = t['values'].get('rows') or {}
            where['spray_rows'] = TYPICAL_TAG_WORDS.get(tv.get('tag'), 'typical')
        out.append({'id': cid, 'words': words_, 'label': clean(t['label']),
                    'values': values, 'where': where, 'origin_words': TYPICAL_HEADER_ORIGIN,
                    'note': _cap1(re.sub(r'\s*\(SH §[^)]*\)', '', clean(t['note'])))
                    + '. The spray cooling strength is not part of a '
                            'typical header: enter yours.'})
    return out


def _phase2_to_case(case, flat_target=False):
    """The valve size (nozzles per valve) becomes the engine's groups of nozzle indices; the
    flatness target (issue 95) one number for loose edges, or nothing."""
    fc = (case.get('width_model') or {}).get('flatness_control')
    if isinstance(fc, dict):
        loose = fc.pop(TARGET_SHAPE_KEY, None) == 'loose_edges'
        if loose and fc.get(bw.FC_TARGET_EDGE) is None:
            _need('flatness_target_edge', CHOICE_NEED_LABELS['flatness_target_edge'])
        if not loose:
            fc.pop(bw.FC_TARGET_EDGE, None)
        if (loose or flat_target) and fc.get('target_i_units') is not None:
            fc['target_i_units'] = None       # an opened case's curve, answered over
    if isinstance(fc, dict) and ZONE_SIZE_KEY in fc:
        n, count = fc.pop(ZONE_SIZE_KEY), _nozzle_count(case)
        if n is not None and count:
            n = int(n)
            fc['control_zone_nozzles'] = [list(range(i, min(i + n, count)))
                                          for i in range(0, count, n)]


def _phase2_tidy(case):
    """The stack law carries exactly the numbers of its kind (the engine checks the key set);
    unanswered optional keys of the new sections are left out."""
    law = ((case.get('width_model') or {}).get('coil_winding') or {}).get('radial_law')
    if isinstance(law, dict):
        need = STACK_LAW_KEYS.get(law.get('kind'), ())
        lack = [k for k in need if law.get(k) is None]
        if lack:
            qid = QUESTION_BY_KEY[f'width_model.coil_winding.radial_law.{lack[0]}'].id
            raise AnswerError('To use the stack stiffness, also answer: '
                              + QUESTION_BY_ID[qid].wording + '.', qid)
        for k in list(law):
            if k != 'kind' and k not in need:
                del law[k]
        if law.get('kind') in STACK_LAW_APP_KIND:   # SPEC29 package 19: the one published law
            law['kind'] = STACK_LAW_APP_KIND[law['kind']]
            law['name'] = wr.OND20_LAW
    ir = ((case.get('width_model') or {}).get('coil_winding') or {}).get('ironing_roll')
    if isinstance(ir, dict):
        # issue 95: the roll's size and surface are optional; the cover's modulus belongs to a
        # rubber-covered roll only (the page sends hidden answers too)
        if ir.get('cover') != 'rubber':
            ir.pop('cover_modulus_pa', None)
        for k in ('diameter_m', 'cover', 'cover_modulus_pa'):
            if k in ir and ir[k] is None:
                del ir[k]
    sa = (case.get('width_model') or {}).get('span_alignment')
    for side in ('entry_span', 'exit_span'):
        sp = sa.get(side) if isinstance(sa, dict) else None
        if isinstance(sp, dict):
            for k in [k for k, v in sp.items() if v is None]:
                del sp[k]
    fgc = case.get('foil_gauge_control')
    if isinstance(fgc, dict) and not fgc.get('ripple_pitches_m'):
        fgc['ripple_pitches_m'] = None
    if isinstance(fgc, dict):
        # issue 65: the mill stiffness belongs to the choice "With a mill stiffness I enter":
        # needed with it (the engine refuses the case without it), dropped with any other
        if fgc.get('gap_mode') == 'supplied_modulus':
            if fgc.get('effective_mill_modulus_n_m') is None:
                _need('gap_mill_stiffness', CHOICE_NEED_LABELS['gap_mill_stiffness'])
        elif fgc.get('effective_mill_modulus_n_m') is not None:
            fgc['effective_mill_modulus_n_m'] = None
        _gauge_response_tidy(fgc, (case.get('measurement') or {}).get('thickness_gauge'))
    reels = (case.get('foil_gauge_control') or {}).get('reels')
    if isinstance(reels, dict) and isinstance(reels.get('entry'), dict):
        entry = reels['entry']
        # issue 73: the regulator's speed belongs to the answer "Yes" (a regulator acts): needed
        # with it, dropped with "No" (the question is hidden then)
        if entry.get('regulator') == 'direct' and entry.get('regulator_bandwidth_hz') is None:
            _need('reel_regulator_bandwidth', CHOICE_NEED_LABELS['reel_regulator_bandwidth'])
        if entry.get('regulator') != 'direct' or entry.get('regulator_bandwidth_hz') is None:
            entry.pop('regulator_bandwidth_hz', None)


# issue 73: the answers a choice makes necessary that ``_need`` asks for (question id -> what
# the choice is called); with the other rules of ``needed_with_choice``
CHOICE_NEED_LABELS = {'gap_mill_stiffness': 'the gauge control with a mill stiffness you enter',
                      'flatness_target_edge': 'a flatness target with loose edges',
                      'rs_work_crown': 'a ground work-roll crown',
                      'rs_entry_crown': 'a crown of the incoming strip',
                      'reel_regulator_bandwidth': 'a tension regulator on the entry reel'}


def _need(qid, label):
    raise AnswerError(f'To use {label}, also answer: {QUESTION_BY_ID[qid].wording}.', qid)


def needed_with_choice():
    """Issue 73: {question id: (choice question id, choice values)} of the questions shown only
    with an answer of another (``show_if``) that the check then refuses to leave empty. From
    the rules that refuse them: the required keys of ``SECTIONS``, the keys of the stack law's
    kind (``STACK_LAW_KEYS``) and of the speed law's form (the engine's
    ``band_process.SPEED_LAW_REQUIRED``), the answers ``_need`` asks (``CHOICE_NEED_LABELS``)
    and the stop before the coil (``STANDSTILL_IDS``)."""
    need = set(CHOICE_NEED_LABELS) | set(STANDSTILL_IDS)
    for path, (_, required, _) in SECTIONS.items():
        need.update(QUESTION_BY_KEY[f'{path}.{r}'].id for r in required
                    if f'{path}.{r}' in QUESTION_BY_KEY)
    by_form = (('width_model.coil_winding.radial_law.', STACK_LAW_KEYS),
               (SPEED_LAW_PATH + '.', bproc.SPEED_LAW_REQUIRED))
    out = {}
    for q in QUESTIONS:
        if not q.show_if:
            continue
        if q.id in need:
            out[q.id] = q.show_if
            continue
        for path, keys_of in by_form:
            if q.key.startswith(path):
                kinds = tuple(k for k, keys in keys_of.items()
                              if q.key[len(path):] in keys and k in q.show_if[1])
                if kinds:
                    out[q.id] = (q.show_if[0], kinds)
    return out


def _gauge_response_tidy(fgc, gauge):
    """Issue 73: the response time of the gauge control's signal is needed unless the thickness
    gauge is described (the control then uses the gauge's own response time); given both, they
    must be the same. Said in the questions' words before the engine refuses the case."""
    own = fgc.get('gauge_time_constant_s')
    q, qg = QUESTION_BY_ID['gauge_response'], QUESTION_BY_ID['gauge_time_constant']
    if own is None and not isinstance(gauge, dict):
        raise AnswerError(f'To use the gauge control, also answer: {q.wording}. Or describe the '
                          f'thickness gauge under "{GROUP_TITLES["thickness_gauge"]}": the '
                          'control then uses its response time.', q.id)
    theirs = gauge.get('time_constant_s') if isinstance(gauge, dict) else None
    if _isnum(own) and _isnum(theirs) and own != theirs:
        a, b = _short_value(q, answer_from_si(q, own)), _short_value(qg, answer_from_si(qg, theirs))
        raise AnswerError(f'"{q.wording}" ({a}) differs from "{qg.wording}" ({b}). Give one of '
                          'them: with the thickness gauge described, leave the first empty.', q.id)


def _phase3a_tidy(case):
    """SPEC23 package 11: a crown or an entry profile carries exactly the keys of its form (the
    engine checks the key set); the heater list of the roll ends is a list."""
    rs_ = (case.get('width_model') or {}).get('roll_stack')
    if isinstance(rs_, dict):
        c = rs_.get('work_roll_ground_camber')
        if isinstance(c, dict):
            if c.get('form') == 'parabolic':
                if c.get('radius_amplitude_m') is None:
                    _need('rs_work_crown', CHOICE_NEED_LABELS['rs_work_crown'])
            else:
                c.pop('radius_amplitude_m', None)
        e = rs_.get('entry_profile')
        if isinstance(e, dict):
            if e.get('form') == 'parabolic':
                if e.get('crown_m') is None:
                    _need('rs_entry_crown', CHOICE_NEED_LABELS['rs_entry_crown'])
            else:
                e.pop('crown_m', None)
    w = case.get('width_model') or {}
    if (w.get('flatness_control') or {}).get('bending_from_roll_stack') and \
            (case.get('measurement') or {}).get('shapemeter'):
        lack = ([GROUP_TITLES['roll_drawings']] if w.get('roll_stack') is None else []) + (
            [GROUP_TITLES['mill_data_sheet'] + ': the bending range'] if (
                case.get('mill_limits') or {}).get('bending_force_range_n_per_chock') is None
            else [])
        if lack:
            raise AnswerError('The bender in the flatness loop needs ' + ' and '.join(
                f'"{x}"' for x in lack) + ': the bending effect comes from the roll model, and '
                'the loop must know the bending range.', 'bending_in_loop')
    sr = w.get('spray_rows')
    if isinstance(sr, dict) and sr.get('rows'):
        marks = [x for x, used in (
            ('the nozzle marks of the drawing', w.get('nozzle_levels') is not None
             or bool(w.get('blocked_nozzle_indices'))),
            ('the valve events', bool(w.get('events'))),
            ('the zone step test', w.get('zone_step_test') is not None),
            ('the nozzles one valve switches', bool((w.get('flatness_control') or {}).get(
                'control_zone_nozzles')))) if used]
        if len(sr['rows']) > 1 and marks:
            raise AnswerError('With more than one row of the spray bar, ' + _join_names(marks)
                              + ' would have to be given row by row, which the app does not '
                              'ask. Set them back to "Don\'t know", enter one row, or give the '
                              'rows in a case file.', 'spray_rows')
        total = math.fsum(r['flow_share'] for r in sr['rows'])
        if abs(total - 1.0) > rt.SPRAY_ROWS_SHARE_TOL:
            raise AnswerError('The shares of the flow of the rows must add up to 100 % (they add '
                              f'up to {_f3(total * 100)} %).', 'spray_rows')
    ml = case.get('mill_limits')
    for q in ADDON_QUESTIONS['mill_data_sheet']:
        v = _get(case, QUESTION_BY_ID[q].key) if isinstance(ml, dict) else None
        if q.endswith('_range') and v is not None and len(v) != 2:
            raise AnswerError(f'"{QUESTION_BY_ID[q].wording}": enter two numbers, the lowest '
                              'and the highest, separated by a comma.', q)
    re_ = w.get('roll_ends')
    if isinstance(re_, dict):
        if re_.get('heaters') is None:
            re_['heaters'] = []
        if 'end_htc_w_m2k' in re_ and re_['end_htc_w_m2k'] is None:
            del re_['end_htc_w_m2k']             # absent: the engine's adiabatic end


def _roll_set_tidy(case, base, values):
    """SPEC30 package 10: the other backup roll's answer (the app-only key ``BUR_OTHER_KEY``)
    becomes the case's ``roll_set``, the backup-roll diameter's answer being the top roll; the
    kinematics then carry the mean of the two, and the roll stack's own backup-roll diameter
    must be empty or that mean (one source). Left blank, nothing is written: the case is the
    one the answers made before (an opened case's roll set is dropped with the answer)."""
    kin = case.get('kinematics')
    other = kin.pop(BUR_OTHER_KEY, None) if isinstance(kin, dict) else None
    old = base.get('roll_set') if isinstance(base.get('roll_set'), dict) else None
    q = QUESTION_BY_ID['bur_diameter']
    given = values.get('bur_diameter')
    old_top = (old.get('backup_roll_diameters_m') or [None])[0] if old else None
    top = (answer_to_si(q, given) if not _empty(given) else
           old_top if old_top is not None else (kin or {}).get('backup_roll_diameter_m'))
    if other is None:
        if case.pop('roll_set', None) is not None and isinstance(kin, dict) and top is not None:
            kin['backup_roll_diameter_m'] = top     # one backup roll again: the answered one
        return
    if not isinstance(kin, dict) or top is None:
        _need('bur_diameter', 'the other backup roll')
    radius = (case.get('pass') or {}).get('work_roll_radius_m')
    for d in (top, other):
        if not 0.02 < d <= 10.0:
            raise AnswerError('A backup-roll diameter must be more than 20 mm and at most '
                              '10000 mm.',
                              'bur_diameter_other' if d is other else 'bur_diameter')
        if isinstance(radius, (int, float)) and d < 2 * radius:
            raise AnswerError(f'Each backup roll must be at least as large as the work roll '
                              f'({_f3(2 * radius * 1e3)} mm).',
                              'bur_diameter_other' if d is other else 'bur_diameter')
    mean = (top + other) / 2
    if old is not None and list(old.get('backup_roll_diameters_m') or []) == [top, other]:
        rs = copy.deepcopy(old)                      # an opened case's record, unchanged
    else:
        w = (old or {}).get('work_roll_diameters_m')
        keep = (w is not None and isinstance(radius, (int, float))
                and abs((w[0] + w[1]) / 4 - radius) <= 1e-9 * radius)
        rs = {'work_roll_diameters_m': list(w) if keep else None,
              'backup_roll_diameters_m': [top, other], 'provenance': ROLL_SET_PROVENANCE}
    case['roll_set'] = rs
    kin['backup_roll_diameter_m'] = mean
    stack = (case.get('width_model') or {}).get('roll_stack')
    if isinstance(stack, dict) and stack.get('backup_roll_diameter_m') is not None:
        if abs(stack['backup_roll_diameter_m'] - mean) > 1e-9 * mean:
            raise AnswerError(f'{ROLL_SET_ONE_PLACE}: with the other backup roll entered, '
                              f'"{QUESTION_BY_ID["rs_backup_diameter"].wording}" must be '
                              f'"Don\'t know" or the mean of the two, {_f3(mean * 1e3)} mm.',
                              'rs_backup_diameter')
        stack['backup_roll_diameter_m'] = mean


# SPEC30 package 11: the keys of the coil run the app writes only when answered (R3); a
# blank answer leaves the case as the starting point has it
AC_SPEC30_KEYS = ('standstill_s', 'coolant_during_standstill', 'idle_rolls')
STANDSTILL_IDS = ('ac_standstill', 'ac_standstill_coolant')


def _spec30_tidy(case, base, values):
    """SPEC30 package 11 (both ways in, after the other tidy steps): the waits between the
    passes, a stop before the coil, the coil's weight and the rolls the strip turns. A blank
    answer writes nothing (a key the starting point does not have is not added as null); an
    answer equal to the starting point's keeps its record (its provenance)."""
    sc_ = case.get('setup_check')
    if not isinstance(sc_, dict):
        return
    bsc = base.get('setup_check') if isinstance(base.get('setup_check'), dict) else {}
    if 'between_passes' in sc_:
        bp, old = sc_['between_passes'], bsc.get('between_passes')
        if bp is None and 'between_passes' not in bsc:
            del sc_['between_passes']
        elif isinstance(bp, dict):
            if isinstance(old, dict) and old.get('wait_before_s') == bp['wait_before_s']:
                sc_['between_passes'] = copy.deepcopy(old)
            route = [r['label'] for r in bp_route(case)]
            first = _route_first(case)
            for lab in bp['wait_before_s']:
                if lab == first:
                    raise AnswerError(f'The first pass of the route ({_short(lab)}) enters at '
                                      'the strip temperature you entered: it has no wait.',
                                      'bp_waits')
                if lab not in route:
                    raise AnswerError(f'The wait before {_short(lab)} cannot be used: that '
                                      'pass is not in the route now.', 'bp_waits')
    ac = sc_.get('along_coil')
    if not isinstance(ac, dict):
        return
    bac = bsc.get('along_coil') if isinstance(bsc.get('along_coil'), dict) else {}
    mass = ac.pop(COIL_MASS_KEY, None)
    for k in AC_SPEC30_KEYS:
        if k in ac and ac[k] is None and k not in bac:
            del ac[k]
    if isinstance(ac.get('idle_rolls'), dict) and isinstance(bac.get('idle_rolls'), dict) and \
            ac['idle_rolls']['rolls'] == bac['idle_rolls'].get('rolls'):
        ac['idle_rolls'] = copy.deepcopy(bac['idle_rolls'])
    if ac.get('roll_start') == 'after_standstill':
        lack = [i for i in STANDSTILL_IDS if ac.get(QUESTION_BY_ID[i].key.rsplit('.', 1)[1])
                is None]
        if lack:
            raise AnswerError('To start after a stop, also answer: ' + '; '.join(
                QUESTION_BY_ID[i].wording.rstrip('?') for i in lack) + '.', lack[0])
    else:
        for i in STANDSTILL_IDS:
            ac.pop(QUESTION_BY_ID[i].key.rsplit('.', 1)[1], None)    # hidden on the page
    _packing_tidy(case, ac, bac, mass, values)


def _packing_tidy(case, ac, bac, mass, values):
    """The coil's weight (``ac_coil_mass``) as ``packing.weighed_coil`` with the fold's entry
    coil and core diameters; blank: a weighed coil of the starting point is dropped, a packing
    factor or a lap gap of a case file is kept (they are not asked here)."""
    old = bac.get('packing') if isinstance(bac.get('packing'), dict) else None
    old_wc = (old or {}).get('weighed_coil')
    if mass is None:
        if isinstance(old_wc, dict):
            ac.pop('packing', None)
        return
    if isinstance(old_wc, dict) and old_wc.get('mass_kg') == mass:
        ac['packing'] = copy.deepcopy(old)
        return
    lack = [i for i, k in (('ac_entry_coil', 'entry_coil_radius_m'),
                           ('ac_entry_core', 'entry_core_radius_m')) if ac.get(k) is None]
    if lack:
        raise AnswerError('To use the coil weight, also answer: ' + '; '.join(
            QUESTION_BY_ID[i].wording for i in lack) + '.', lack[0])
    wc = {'mass_kg': mass, 'outer_diameter_m': 2 * ac['entry_coil_radius_m'],
          'inner_diameter_m': 2 * ac['entry_core_radius_m']}
    if not wc['outer_diameter_m'] > wc['inner_diameter_m']:
        return                                   # the coil run's own check refuses the radii
    phi = ccourse.weighed_factor(wc, case['pass']['width_m'])
    if phi > 1.0:
        raise AnswerError('The coil weighs more than a solid coil of these diameters and this '
                          f'strip width would ({_f3(mass / phi)} kg): check the weight, the '
                          'diameters and the strip width.', 'ac_coil_mass')
    if not phi > ccourse.PACKING_FACTOR_RANGE[0]:
        raise AnswerError(f'This weight makes the coil only {phi * 100:.0f} % metal, not '
                          'credible: check the weight, the diameters and the strip width.',
                          'ac_coil_mass')
    ac['packing'] = {'weighed_coil': wc, 'provenance': APP_PROV['provenance']}


FEED_IDS = ('spray_feed_end', 'spray_feed_fall')
FEED_FLOWS_GIVEN = ('Your case file already gives the flow of each nozzle, and the tool takes '
                    'the flow from one place only: leave the feed at "Don\'t know".')


def _feed_hidden(values):
    """SPEC30 package 12: the pressure drop is shown only with a feed end chosen; a drop left
    from before is not used (the page sends hidden answers too)."""
    if _empty(values.get('spray_feed_end')) and not _empty(values.get('spray_feed_fall')):
        values = dict(values, spray_feed_fall=None)
    return values


def _feed_tidy(case, base):
    """SPEC30 package 12 (both ways in): the header's feed, ``{end, pressure_fall_fraction,
    provenance}`` as ``spray_rows.validate_feed`` reads it. Blank: nothing is written (a feed of
    the starting point is dropped with its answers). An answer equal to the starting point's
    keeps its record (its provenance). A feed with entered nozzle flows is refused in plain
    words before the engine refuses it."""
    sh = (case.get('width_model') or {}).get('spray_header') if isinstance(
        case.get('width_model'), dict) else None
    if not isinstance(sh, dict) or 'feed' not in sh:
        return
    feed = sh['feed']
    if not isinstance(feed, dict) or (feed.get('end') is None
                                      and feed.get('pressure_fall_fraction') is None):
        del sh['feed']
        return
    dp = feed.get('pressure_fall_fraction')
    if dp is None or feed.get('end') is None:
        # issue 73: half of a feed of the starting point left (the other answer emptied)
        qid = 'spray_feed_fall' if dp is None else 'spray_feed_end'
        raise AnswerError('To use the header feed, also answer: '
                          f'{QUESTION_BY_ID[qid].wording.rstrip("?")}.', qid)
    if _isnum(dp) and not 0 < dp <= bsr.FEED_FALL_MAX:
        raise AnswerError(f'The pressure drop must be more than 0 % and at most '
                          f'{bsr.FEED_FALL_MAX * 100:.0f} %.', 'spray_feed_fall')
    if sh.get('flow_factors') is not None or any(
            isinstance(b, dict) and b.get('flow_factor') is not None
            for b in (sh.get('blocks') or [])):
        raise AnswerError(FEED_FLOWS_GIVEN, 'spray_feed_end')
    bsh = ((base.get('width_model') or {}).get('spray_header') or {}) if isinstance(
        base.get('width_model'), dict) else {}
    old = bsh.get('feed') if isinstance(bsh, dict) else None
    if isinstance(old, dict) and old.get('end') == feed.get('end') and \
            old.get('pressure_fall_fraction') == dp:
        sh['feed'] = copy.deepcopy(old)
    else:
        sh['feed'] = {'end': feed.get('end'), 'pressure_fall_fraction': dp,
                      'provenance': APP_PROV['provenance']}


def _route_first(case):
    sc_ = case.get('setup_check') if isinstance(case.get('setup_check'), dict) else {}
    try:
        passes, _, _ = scheck.route(case, {'route_labels': sc_.get('route_labels')})
    except (KeyError, TypeError, ValueError, IndexError, AttributeError):
        return None
    return passes[0]['label'] if passes else None


def _spec30_answers(case, values, origin):
    """SPEC30 package 11: the answers ``answers_from_case`` cannot read by key: the waits (one
    row per route pass after the first) and the coil's weight (from a weighed coil)."""
    values['bp_waits'] = bp_waits_answer(case)
    sc_ = case.get('setup_check') if isinstance(case.get('setup_check'), dict) else {}
    ac = sc_.get('along_coil') if isinstance(sc_.get('along_coil'), dict) else {}
    wc = (ac.get('packing') or {}).get('weighed_coil') if isinstance(ac.get('packing'),
                                                                     dict) else None
    values['ac_coil_mass'] = (answer_from_si(QUESTION_BY_ID['ac_coil_mass'], wc['mass_kg'],
                                             origin) if isinstance(wc, dict) else None)


def packing_share(case):
    """The share of a full entry coil that is metal (``coil_course.weighed_factor``) under the
    coil weight's field, from the BUILT case; None without a weighed coil."""
    sc_ = case.get('setup_check') if isinstance(case.get('setup_check'), dict) else {}
    ac = sc_.get('along_coil') if isinstance(sc_.get('along_coil'), dict) else {}
    wc = (ac.get('packing') or {}).get('weighed_coil') if isinstance(ac.get('packing'),
                                                                     dict) else None
    if not isinstance(wc, dict):
        return None
    try:
        phi = ccourse.weighed_factor(wc, case['pass']['width_m'])
    except (KeyError, TypeError, ZeroDivisionError):
        return None
    return {'answer': answer_from_si(QUESTION_BY_ID['ac_coil_mass'], wc['mass_kg']),
            'packing_factor': r6(phi), 'words': f'{phi * 100:.0f} % of a solid coil.'}


def between_passes_input_model(case):
    """SPEC30 package 11: the fold line of "Between the passes", the route passes the waits
    are entered for, and the coil weight's packing share (from the BUILT case)."""
    route = bp_route(case)
    sc_ = case.get('setup_check') if isinstance(case.get('setup_check'), dict) else {}
    bp = sc_.get('between_passes') if isinstance(sc_.get('between_passes'), dict) else None
    n = len((bp or {}).get('wait_before_s') or {})
    if n:
        miss = bpw._missing(case)
        line = {'filled': True, 'summary': f'{n} wait{"s" if n != 1 else ""} entered' + (
            '; the coil cooling inputs under "The coil" are missing' if miss else '')}
    elif not route:
        line = {'filled': False, 'summary': 'the route has one pass: no wait to enter'}
    else:
        line = {'filled': False, 'summary': 'not filled in: each pass enters at the strip '
                                            'temperature you entered'}
    return {'between_passes': line, 'bp_route': route, 'packing_share': packing_share(case)}


def _control_zone_size(case):
    groups = ((case.get('width_model') or {}).get('flatness_control') or {}).get(
        'control_zone_nozzles')
    if not groups:
        return None
    n = len(groups[0])
    flat = [i for g in groups for i in g]
    if flat == list(range(len(flat))) and all(len(g) == n for g in groups[:-1]):
        return n
    return None


def _tidy_optional(case, values):
    """An optional sub-object (a shapemeter, a thickness gauge, the speed and temperature factor,
    the spray layout around the roll, the roll scan) whose questions are all "Don't know" is not
    described: it becomes null (and ``measurement`` too when it is left empty). A described one
    needs its required answers; its unanswered optional keys take the engine defaults."""
    for path in OPTIONAL_SECTIONS:
        parent_path, name = path.rsplit('.', 1) if '.' in path else ('', path)
        parent = _get(case, parent_path) if parent_path else case
        if not isinstance(parent, dict) or not isinstance(parent.get(name), dict):
            continue
        sec = parent[name]
        if all(_empty(values.get(q.id)) for q in _section_questions(path)):
            parent[name] = None
            continue
        label, required, defaults = SECTIONS[path]
        lack = [r for r in required if _empty(sec.get(r))]
        if lack:
            qs = _required_questions(path, lack)
            names = list(dict.fromkeys(q.wording.rstrip('?') for q in qs))
            raise AnswerError(f'To use {label}, also answer: ' + '; '.join(names) + '.', qs[0].id)
        for k, d in defaults.items():
            if sec.get(k) is None and d is not None:
                sec[k] = d
    m = case.get('measurement')
    if isinstance(m, dict) and all(m.get(k) is None for k in m):
        case['measurement'] = None


def value_origins(case):
    """{dotted key: 'measured' | 'estimated' | 'preset'} for every mill, pass and material value
    of a case, from the band app's origin note (keys without a note: 'preset')."""
    noted = _parse_origin_note(case.get('notes'))
    out = {}
    for q in QUESTIONS:
        if q.origin_tracked and _get(case, q.key) is not None:
            out[q.key] = noted.get(q.key, 'preset')
    return out


def answers_from_case(case):
    """Form answers that reproduce a case (``case_from_answers(answers_from_case(c), c)``)."""
    case = as_v2(case) if case.get('case_schema') != bd.CASE_SCHEMA_V2 else case
    origin = strip_edge_m(case)
    noted = _parse_origin_note(case.get('notes'))
    values, origins = {}, {}
    for q in QUESTIONS:
        if not _has_path(case, q.key) and q.unknown == 'preset':
            continue
        v = answer_from_si(q, _get(case, q.key), origin)
        if q.unknown == 'empty' and v == []:
            v = None
        if q.id == 'alloy' and v == bsurvey.PLACEHOLDER_ALLOY:
            v = None       # a default mill's stand-in: the field stays empty (kept in the case)
        values[q.id] = v
        if q.origin_tracked and v is not None:
            origins[q.id] = noted.get(q.key, 'preset')
    _fold_nozzle_answers(case, values, origin)
    for app_kind, kind in STACK_LAW_APP_KIND.items():      # SPEC29 package 19
        if values.get('stack_law_kind') == kind:
            values['stack_law_kind'] = app_kind
    values['control_zone_size'] = _control_zone_size(case)
    if values.get('flatness_target_edge') is not None:                 # issue 95
        values['flatness_target'] = 'loose_edges'
    rs = case.get('roll_set')                     # SPEC30 package 10: the two backup rolls
    if isinstance(rs, dict) and rs.get('backup_roll_diameters_m'):
        top, other = rs['backup_roll_diameters_m']
        values['bur_diameter'] = answer_from_si(QUESTION_BY_ID['bur_diameter'], top, origin)
        values['bur_diameter_other'] = answer_from_si(QUESTION_BY_ID['bur_diameter_other'],
                                                      other, origin)
    _spec30_answers(case, values, origin)       # SPEC30 package 11
    rv, ro = _recipe_answers(case)              # SPEC27 package 7: set-up path only
    values.update(rv)
    origins.update(ro)
    out = {'name': case.get('name'), 'own_mill': not case.get('synthetic', True),
           'values': values, 'origins': origins}
    if case['pass'].get(bproc.ESTIMATE_MARKER):           # SPEC26 review: only when set
        out[PASS_ESTIMATE_ANSWER] = True
    return out


def _fold_nozzle_answers(case, values, origin):
    """The answers keep one set of nozzle marks: blocked nozzle numbers of the case are folded
    into the levels (the engine's effective levels); the coverage check's numbers are left out
    when they are what the drawing gives, and kept (for ``reconcile_answers`` to show) when an
    opened case disagrees."""
    w = case.get('width_model')
    if w is None:
        return
    if spray_bounds_problem(case) is not None:
        return                                     # issue 93: the check reports it
    try:
        eff = (effective_nozzle_levels(case) if w.get('nozzle_levels') is not None
               or w.get('blocked_nozzle_indices') else None)
    except (ValueError, TypeError, KeyError, IndexError, ArithmeticError):
        return                                     # an invalid case: validation reports it
    values['nozzle_levels'] = answer_from_si(QUESTION_BY_ID['nozzle_levels'], eff, origin)
    values['blocked_nozzles'] = None
    c = case.get('coolant')
    if c is not None and same_spray_header(case) and \
            sorted(set(c.get('blocked_nozzle_indices') or [])) == coverage_blocked_from_levels(eff):
        values['coverage_blocked_nozzles'] = None
    elif c is not None and same_spray_header(case):
        values['coverage_blocked_nozzles'] = [i + 1 for i in sorted(
            set(c.get('blocked_nozzle_indices') or []))]


class AnswerError(ValueError):
    """A plain-language error about one answer (``question`` = its id, or None)."""

    def __init__(self, text, question=None):
        super().__init__(text)
        self.question = question


_KEY_RE = re.compile(r'([a-z_]+(?:\[\d+\])?(?:(?:\.|: )[a-z_0-9]+(?:\[\d+\])?)+)')


def question_for_error(message):
    """The question id an engine ``ValueError`` concerns (or None), from the dotted key in it."""
    if isinstance(message, AnswerError):
        return message.question
    text = str(message)
    for m in _KEY_RE.finditer(text):
        key = re.sub(r'\[\d+\]', '', m.group(1)).replace(': ', '.')
        while key:
            if key in QUESTION_BY_KEY:
                return QUESTION_BY_KEY[key].id
            key = key.rpartition('.')[0]
    for q in QUESTIONS:
        if f'"{q.wording}' in text:
            return q.id
    for word, qid in (('exit_thickness', 'exit_gauge'), ('entry_thickness', 'entry_gauge'),
                      ('nozzle index', 'nozzle_levels'), ('nozzle_levels', 'nozzle_levels')):
        if word in text:
            return qid
    return None


def engine_message_words(text):
    """An engine validation message with its case keys replaced by the form's wording."""
    def key(m):
        k = re.sub(r'\[\d+\]', '', m.group(1)).replace(': ', '.')
        while k:
            if k in QUESTION_BY_KEY:
                return f'"{QUESTION_BY_KEY[k].wording.rstrip("?")}"'
            k = k.rpartition('.')[0]
        return m.group(1)
    return words(_KEY_RE.sub(key, str(text)))


def plain_error(message, way_in=None, values=None):
    """A validation message in plain words: what happened and what to do, and the question
    it concerns where that can be found (in the words of the way in, ``way_words``).
    ``values`` ({question id: answer in the form's units}, optional) lets a comparison with
    another answer name that answer's value ("below the entry gauge (50 µm)")."""
    out = _plain_error(message, values)
    return dict(out, text=way_words(out['text'], way_in))


# Interface review package 4 (D1): an engine check of one value said in one short sentence that
# names the field once: "<field> must not be negative", "... must be below the entry gauge
# (50 µm)"; the threshold in the field's own unit. Other engine messages keep the longer form.
_CHECK_RE = re.compile(r'^\s*(?P<key>[a-z_]+(?:\[\d+\])?(?:(?:\.|: )[a-z_0-9]+(?:\[\d+\])?)+) '
                       r'must be (?:(?P<op>>=|<=|>|<) (?P<num>-?[0-9.eE+-]+)'
                       r'|below (?P<other>[a-z_]+(?:\.[a-z_0-9]+)+))\s*$')
# the other answer of a comparison, as the sentence names it
_SHORT_NAMES = {'entry_gauge': 'the entry gauge', 'exit_gauge': 'the exit gauge'}


def _question_of_key(key):
    k = re.sub(r'\[\d+\]', '', key).replace(': ', '.')
    while k:
        if k in QUESTION_BY_KEY:
            return QUESTION_BY_KEY[k]
        k = k.rpartition('.')[0]
    return None


def _short_value(q, v):
    if not _isnum(v) or isinstance(v, bool):
        return None
    unit = unit_label(q.unit)
    return f'{v:.4g}' + (f' {unit}' if unit else '')


def _check_sentence(q, text, values):
    """The short sentence for an engine check of the question ``q`` (None: not a check of
    that form)."""
    m = _CHECK_RE.match(text)
    if m is None or _question_of_key(m.group('key')) is not q:
        return None
    head = _head(q)
    if m.group('other'):
        q2 = _question_of_key(m.group('other'))
        if q2 is None:
            return None
        name = _SHORT_NAMES.get(q2.id) or f'"{q2.wording.rstrip("?")}"'
        val = _short_value(q2, (values or {}).get(q2.id))
        return f'{head} must be below {name}' + (f' ({val})' if val else '') + '.'
    try:
        x = float(m.group('num'))
    except ValueError:
        return None
    if x == 0:
        rule = {'>=': 'must not be negative', '>': 'must be more than 0',
                '<=': 'must not be more than 0', '<': 'must be below 0'}[m.group('op')]
        return f'{head} {rule}.'
    if q.kind != 'number' or not q.unit:
        return None
    shown = _si_number(q, x, toward=1 if m.group('op') in ('>=', '>') else -1)
    if shown is None:
        return None
    rule = {'>=': 'must be at least', '>': 'must be more than', '<=': 'must be at most',
            '<': 'must be below'}[m.group('op')]
    return f'{head} {rule} {shown}.'


# Issue 73: engine checks that reached the page half translated (a case key, a bracket range in
# SI units, a Python word), each said in the question's words and its own unit. The key must be
# the question's own (a field of a list keeps the longer form). Other messages keep it.
_E_NUM = r'-?[0-9.]+(?:[eE][-+]?[0-9]+)?'
_E_KEY = r'[a-z_]+(?:(?:\.|: )[a-z_0-9]+)+'
_LEAD_KEY_RE = re.compile(rf'^\s*(?P<key>{_E_KEY})(?=[ \[])')
_RANGE_RE = re.compile(rf'^\s*(?P<key>{_E_KEY})(?:\[\d+\])? must be (?:null or |None or )?'
                       rf'(?:a number |an int |finite )?in (?P<lb>[\[(])(?P<lo>{_E_NUM}), '
                       rf'(?P<hi>{_E_NUM}|2\*pi|[a-z_]+)(?P<rb>[\])])(?: [^ ]+)?(?: or null)?\s*$')
_PAIR_RE = re.compile(rf'^\s*(?P<key>{_E_KEY}) must be \[min, max\] with (?P<rule>0 < min < max|'
                      r'0 <= min < max|min < max)\s*$')
_INDEX_RE = re.compile(rf'^\s*(?P<key>{_E_KEY})\[\d+\] must be an int >= 0\s*$')
_CLASS_RE = re.compile(rf'^\s*(?P<key>{_E_KEY}) must name a tolerance class of the product '
                       r'\(words of one of: \[(?P<names>.*)\]\)\s*$')
_EXCEED_RE = re.compile(rf'^\s*(?P<key>{_E_KEY}) must not exceed (?P<other>[a-z_0-9]+)\s*$')
_NOT_BELOW_RE = re.compile(rf'^\s*(?P<key>{_E_KEY}) must be at least (?P<other>[a-z_0-9]+)\s*$')
_BARREL_RE = re.compile(rf'work_barrel_length_m / backup_barrel_length_m: the strip '
                        rf'\((?P<w>{_E_NUM}) m\) is wider than a roll barrel')
_ALIGN_RE = re.compile(rf'^\s*(?P<key>{_E_KEY}) is the roller (?:misalignment in m per m|radius '
                       rf'difference across the strip width): (?P<lo>{_E_NUM}) to '
                       rf'(?P<hi>{_E_NUM})\b')
_NEEDS_RE = re.compile(rf'^\s*(?P<key>{_E_KEY})(?: "(?P<choice>[a-z_]+)")? needs '
                       rf'(?P<other>{_E_KEY})(?::.*)?\s*$')
_NOZZLE_RE = re.compile(r'^\s*(?P<key>[a-z_.]+?):? nozzle index \d+ out of range \(header has '
                        r'(?P<n>\d+) nozzles\)\s*$')
_CENTRE_RE = re.compile(rf'^\s*(?P<key>{_E_KEY}): a strip edge leaves the roll barrel for the roll '
                        rf'stack \(.*; the shorter barrel from (?P<lo>{_E_NUM}) to '
                        rf'(?P<hi>{_E_NUM}) m\)\s*$')
_DIFFER_RE = re.compile(rf'^\s*(?P<key>{_E_KEY}) and (?P<other>{_E_KEY}) differ; enter one\b')
_EDGE_COUNT_RE = re.compile(rf'^\s*(?P<key>{_E_KEY}) must be an int >= 0 with 2\*count <= '
                            r'(?P<count>[a-z_]+); 0 when (?P<width>[a-z_]+) is null')
# what the check says when a case key reached it unchanged (the generic fallback): code words
_CODE_WORDS = ((r'\bmust be a (?:finite )?number >= 0\b', 'must not be negative'),
               (r'\bmust be (?:a )?(?:finite )?number (?=[<>]=? )', 'must be '),
               (r'\bmust be a nonempty string\b', 'must not be empty'),
               (r'\bmust be positive\b', 'must be more than 0'),
               (r'\bmust be above\b', 'must be more than'), (r'\+/-\s*', '±'),
               (r'(?<=\d) x (?=the\b)', ' times '),
               (r'\s+or null\b', ''), (r'\b(?:null|None) or\s+', ''), (r'>=', 'at least'),
               (r'<=', 'at most'), (r'(?<=\s)>(?=\s)', 'more than'),
               (r'(?<=\s)<(?=\s)', 'below'), (r'\bnonempty string\b', 'text'),
               (r'\ba list of\s+', ''), (r'\bfinite number\b', 'number'))


def _own_question(key):
    """The question whose own key (not a parent's) is ``key`` ("a: b" read as "a.b"); a key
    the engine shortens to its section and name ("tribology: mu_b") is the one question of
    that section with that name."""
    k = re.sub(r'\[\d+\]', '', key).replace(': ', '.')
    if k in QUESTION_BY_KEY:
        return QUESTION_BY_KEY[k]
    head, _, name = k.partition('.')
    if '.' in name:
        return None
    hits = [q for q in QUESTIONS if q.key.startswith(head + '.') and q.key.endswith('.' + name)]
    return hits[0] if len(hits) == 1 else None


def _choice_label_of(q, value):
    return next((lab for v, lab in q.choices if v == value), value)


def _sibling(q, name):
    """The question of the key ``name`` in ``q``'s own section."""
    return QUESTION_BY_KEY.get(q.key.rpartition('.')[0] + '.' + name)


def _head(q):
    """How a sentence "X must ..." names the question: its words; in quotes when they hold a
    comma (the sentence would run on); "The answer to ..." for a question."""
    w = q.wording
    if w.endswith('?'):
        return f'The answer to "{w}"'
    return f'"{w}"' if ',' in w else w


def _si_number(q, x, unit=True, toward=0):
    """An SI number of ``q``'s key in the question's own unit ("1000 ms"), or None. Kept to 6
    digits; a limit is rounded into its range (``toward`` +1 up for a lower limit, -1 down for
    an upper one), so the number shown is itself accepted."""
    if q.kind not in ('number', 'numbers', 'positions') or not _isnum(x):
        return None
    try:
        v = _num_display(x, q.unit, 0.0)
    except (ValueError, TypeError, KeyError):
        return None
    lab = unit_label(q.unit) if (q.unit and unit) else ''
    v = float(f'{v:.12g}')                       # the unit change's last-digit noise
    g = float(f'{v:.6g}')
    if toward and g != v and (g > v) != (toward > 0):
        step = 10.0 ** (math.floor(math.log10(abs(v))) - 5)
        g = float(f'{g + toward * step:.6g}')
    num = f'{g:.0f}' if 1e4 <= abs(g) < 1e12 and g == int(g) else f'{g:.6g}'
    return num + (f' {lab}' if lab else '')


def _range_words(q, lb, lo, hi, rb, whole=False):
    a = _si_number(q, lo, unit=False, toward=1)
    b = (f'"{hi.wording.rstrip("?")}"' if isinstance(hi, Question)
         else _si_number(q, hi, toward=-1))
    if a is None or b is None:
        return None
    kind = 'a whole number ' if whole else ''
    if lb == '[' and rb == ']' and not isinstance(hi, Question):
        return f'{_head(q)} must be {kind}from {a} to {b}.'
    low = 'at least' if lb == '[' else 'more than'
    high = 'at most' if rb == ']' else 'below'
    return f'{_head(q)} must be {kind}{low} {a} and {high} {b}.'


def _engine_sentence(text, values):
    """(question id, plain sentence) for the engine checks of issue 73, or None."""
    m = _LEAD_KEY_RE.match(text)
    q = _own_question(m.group('key')) if m else None
    if q is not None and m.group('key') != q.key:
        # a shortened key ("tribology: mu_b"): the check read with the question's own key
        short = _check_sentence(q, q.key + text[m.end():], values)
        if short:
            return q.id, short
    m = _RANGE_RE.match(text)
    if m and _own_question(m.group('key')) is not None:
        q = _own_question(m.group('key'))
        h = m.group('hi')
        hi = (2 * math.pi if h == '2*pi' else _sibling(q, h) if re.fullmatch('[a-z_]+', h)
              else float(h))
        s = _range_words(q, m.group('lb'), float(m.group('lo')), hi, m.group('rb'),
                         whole=' an int in ' in text) if hi is not None else None
        return (q.id, s) if s else None
    m = _EXCEED_RE.match(text)
    if m and _own_question(m.group('key')) is not None:
        q = _own_question(m.group('key'))
        other = _sibling(q, m.group('other'))
        if other is not None:
            return q.id, f'{_head(q)} must not be more than "{other.wording.rstrip("?")}".'
    m = _NOT_BELOW_RE.match(text)
    if m and _own_question(m.group('key')) is not None:
        q = _own_question(m.group('key'))
        other = _sibling(q, m.group('other'))
        if other is not None:
            return q.id, f'{_head(q)} must be at least "{other.wording.rstrip("?")}".'
    m = _NEEDS_RE.match(text)
    if m and _own_question(m.group('key')) is not None and \
            _own_question(m.group('other')) is not None:
        q, other = _own_question(m.group('key')), _own_question(m.group('other'))
        what = f'"{q.wording.rstrip("?")}"'
        if m.group('choice'):
            lab = _choice_label_of(q, m.group('choice'))
            # a choice whose words quote another title is not quoted again
            what = (lab[0].lower() + lab[1:] if '"' in lab and lab.startswith('The ')
                    else f'"{lab}"')
        return other.id, f'To use {what}, also answer: {other.wording.rstrip("?")}.'
    m = _NOZZLE_RE.match(text)
    if m:
        n = int(m.group('n'))
        q = _own_question(m.group('key')) if '.' in m.group('key') else None
        if q is None:
            q = next((QUESTION_BY_ID[i] for i in ('blocked_nozzles', 'coverage_blocked_nozzles')
                      if any(_isnum(x) and not 1 <= x <= n
                             for x in ((values or {}).get(i) or []))),
                     QUESTION_BY_ID['nozzle_levels'])
        return q.id, f'"{q.wording}": the nozzles are numbered from 1 to {n}.'
    m = _CENTRE_RE.match(text)
    if m and _own_question(m.group('key')) is not None:
        q = _own_question(m.group('key'))
        length = _si_number(q, float(m.group('hi')) - float(m.group('lo')))
        return q.id, (f'"{q.wording}": both strip edges must stay on the shorter roll barrel '
                      f'({length} long).')
    m = _DIFFER_RE.match(text)
    if m and _own_question(m.group('key')) is not None:
        q, other = _own_question(m.group('key')), _own_question(m.group('other'))
        if other is not None:
            return q.id, (f'"{q.wording.rstrip("?")}" and "{other.wording.rstrip("?")}" differ. '
                          'Give the same value in both, or leave one empty.')
        return q.id, (f'"{q.wording.rstrip("?")}" differs from the value your starting point '
                      'gives for it elsewhere. Give that value, or leave it empty.')
    m = _ALIGN_RE.match(text)
    if m and _own_question(m.group('key')) is not None:
        q = _own_question(m.group('key'))
        s = _range_words(q, '[', float(m.group('lo')), float(m.group('hi')), ']')
        return (q.id, s) if s else None
    m = _PAIR_RE.match(text)
    if m and _own_question(m.group('key')) is not None:
        q = _own_question(m.group('key'))
        rule = {'0 < min < max': ', both more than 0', '0 <= min < max': ', neither negative',
                'min < max': ''}[m.group('rule')]
        return q.id, f'"{q.wording}": enter two different numbers, the lowest first{rule}.'
    m = _INDEX_RE.match(text)
    if m and _own_question(m.group('key')) is not None and \
            _own_question(m.group('key')).kind in ('numbers', 'nozzles'):
        q = _own_question(m.group('key'))
        return q.id, f'"{q.wording}": nozzle numbers are whole numbers from 1.'
    m = _EDGE_COUNT_RE.match(text)
    if m and _own_question(m.group('key')) is not None:
        q = _own_question(m.group('key'))
        count, width = _sibling(q, m.group('count')), _sibling(q, m.group('width'))
        if count is not None and width is not None:
            return q.id, (f'{_head(q)} must be a whole number, at most half of '
                          f'"{count.wording.rstrip("?")}"; 0 without "{width.wording}", at least 1 '
                          'with it.')
    m = _CLASS_RE.match(text)
    if m and _own_question(m.group('key')) is not None:
        q = _own_question(m.group('key'))
        names = re.findall(r"'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\"", m.group('names'))
        names = [a or b for a, b in names]
        return q.id, (f'"{q.wording}": write the words of one class of the product: '
                      + '; '.join(f'"{n}"' for n in names) + '.')
    m = _BARREL_RE.search(text)
    if m:
        w = float(m.group('w'))
        q = QUESTION_BY_ID['rs_backup_barrel']
        mine = (values or {}).get('rs_backup_barrel')
        qid = 'rs_backup_barrel' if _isnum(mine) and mine < w * 1e3 else 'barrel_length'
        return qid, (f'The strip ({_si_number(q, w)}) is wider than a roll barrel. '
                     f'"{QUESTION_BY_ID["barrel_length"].wording}" and "{q.wording}" must be at '
                     'least the strip width.')
    if 'gauge_time_constant_s is needed' in text or \
            'interlayer_gap_m is required unless' in text:
        q = QUESTION_BY_ID['gauge_response' if 'gauge_time' in text else 'coil_gap']
        what = 'the gauge control' if q.id == 'gauge_response' else 'the coil cooling'
        return q.id, f'To use {what}, also answer: {q.wording}.'
    if re.match(r'^\s*setup_check needs a product\b', text):
        return 'product', 'Choose the product: the limits come from it.'
    return None


def _code_free(text):
    for a, b in _CODE_WORDS:
        text = re.sub(a, b, text)
    return text


_LEAD_FIELD_RE = re.compile(r'^\s*(?P<list>[a-z_]+(?:\.[a-z_0-9]+)+)\[\d+\]\.(?P<f>[a-z_0-9]+)\b')
_FALLBACK_TAIL = ' Check the value and its unit, or set it back to "Don\'t know".'


def _fallback_sentence(q, text):
    """Second audit of issue 73: an engine message of the question ``q`` that no shorter form
    covers. When it starts with the field (a field of a list by its own name), the field is
    named once: "<field> <the engine's rule>."; the tail says what to do unless the rule does.
    Otherwise the longer form names the question first."""
    m = _LEAD_FIELD_RE.match(text)
    lq = QUESTION_BY_KEY.get(m.group('list')) if m else None
    f = next((x for x in (lq.fields or ()) if x.name == m.group('f')), None) if lq else None
    if f is not None and lq is q:
        name = f'{q.wording.rstrip("?")}: {f.label}'
        head, text = f'"{name}"', f'"{name}"' + text[m.end():]
    else:
        name, head = q.wording.rstrip('?'), _head(q)
    said = _code_free(engine_message_words(text))
    if not said.startswith(f'"{name}" '):
        return (f'The answer to "{q.wording}" is not accepted: {said}.{_FALLBACK_TAIL}')
    # the engine's own gloss of the key, after the field's name, is not said twice
    rest = re.sub(r'^ \([^()]*\)(?= must\b)', '', said[len(name) + 2:].rstrip('.'))
    tail = '' if re.search(r'\b(?:must|enter|leave|supply)\b', rest) else _FALLBACK_TAIL
    if not rest.startswith(' must '):
        head = f'"{name}"'                  # "<field> must ..." only; otherwise it stays quoted
    return f'{head}{rest}.{tail}'


# Issue 93: an arithmetic error of the engine's validation (a division by zero, an overflow)
ARITHMETIC_TEXT = ('The inputs are not accepted: a value is too small or too large for the tool '
                   'to compute with. Check the values you changed last.')


def _plain_error(message, values=None):
    if isinstance(message, ArithmeticError):
        return {'question': None, 'step': None, 'text': ARITHMETIC_TEXT}
    qid = question_for_error(message)
    q = QUESTION_BY_ID.get(qid) or RECIPE_QUESTION_BY_ID.get(qid)
    text = str(message)
    if isinstance(message, AnswerError):
        return {'question': qid, 'step': q.step if q else None, 'text': text}
    short = _check_sentence(q, text, values) if q is not None else None
    if short:
        return {'question': qid, 'step': q.step, 'text': short}
    eng = _engine_sentence(text, values)
    if eng is not None:
        q = QUESTION_BY_ID.get(eng[0]) or RECIPE_QUESTION_BY_ID.get(eng[0])
        return {'question': eng[0], 'step': q.step if q else None, 'text': eng[1]}
    if q is not None:
        return {'question': qid, 'step': q.step, 'text': _fallback_sentence(q, text)}
    return {'question': None, 'step': None,
            'text': f'The inputs are not accepted: {_code_free(engine_message_words(text))}. '
                    'Check the values you changed last.'}


# ============================================================================= dependent answers
NOZZLE_DEPENDENT = ('nozzle_levels', 'blocked_nozzles', 'valve_events', 'coverage_blocked_nozzles')


def _coverage_nozzle_count(case):
    """Nozzles of the simple coverage header (``band_signatures.spray_coverage`` layout)."""
    return len(coverage_layout(case)) if case.get('coolant') is not None else None


def _numbers_of(value):
    return [x for x in value if isinstance(x, (int, float)) and not isinstance(x, bool)] \
        if isinstance(value, list) else []


def _nozzle_numbers(value, count):
    """Indices of a list of nozzle numbers (1 = first), or None when it is not a clean list of
    whole numbers 1..count (validation then reports it)."""
    nums = _numbers_of(value)
    if not isinstance(value, list) or len(nums) != len(value) or \
            any(x != int(x) or not 1 <= x <= count for x in nums):
        return None
    return sorted({int(x) - 1 for x in nums})


def _numbers_words(indices):
    return ', '.join(str(i + 1) for i in indices)


def _fold_marks(vals, n, same, notices):
    """Blocked-nozzle numbers (and, for the same header, the coverage check's numbers) become
    marks in the one stored answer ``nozzle_levels``; every change comes with a notice."""
    if n is None:
        return
    levels = vals.get('nozzle_levels')
    cur = list(levels) if isinstance(levels, list) and len(levels) == n else None
    blocked = _nozzle_numbers(vals.get('blocked_nozzles'), n)
    if blocked:
        new = cur or [1.0] * n
        for i in blocked:
            new[i] = 0.0
        vals['nozzle_levels'], vals['blocked_nozzles'], cur = new, None, new
        notices.append({'question': 'nozzle_levels', 'kind': 'moved',
                        'text': f'Blocked nozzle number(s) {_numbers_words(blocked)} are now '
                                'marked blocked on the drawing: the drawing and its nozzle list '
                                'are the one place the nozzle state is kept.'})
    elif vals.get('blocked_nozzles') == []:
        vals['blocked_nozzles'] = None
    if not same:
        return
    cov = vals.get('coverage_blocked_nozzles')
    idx = _nozzle_numbers(cov, n) if isinstance(cov, list) else None
    if idx is None:
        return
    reduced = coverage_blocked_from_levels(cur)
    extra = [i for i in idx if i not in reduced]
    missing = [i for i in reduced if i not in idx]
    vals['coverage_blocked_nozzles'] = None
    if extra:
        new = cur or [1.0] * n
        for i in extra:
            new[i] = 0.0
        vals['nozzle_levels'] = new
        notices.append({'question': 'nozzle_levels', 'kind': 'reset',
                        'text': f'Nozzle(s) {_numbers_words(extra)} were marked blocked only for '
                                'the simple coverage check. It is the same spray header, so they '
                                'are now marked blocked on the drawing, and both checks use the '
                                'drawing.'})
    elif missing:
        notices.append({'question': 'coverage_blocked_nozzles', 'kind': 'moved',
                        'text': 'The simple coverage check now also counts nozzle(s) '
                                f'{_numbers_words(missing)} as not spraying, as they are marked '
                                'weak or blocked on the drawing (same spray header).'})


NOZZLE_EDITS = ('cycle', 'set_level', 'set_blocked', 'all_healthy', 'clear')


def apply_nozzle_edit(answers, preset, edit):
    """New answers after one nozzle edit from the page (the rule lives here, not in the page).

    ``edit``: {'op': 'cycle', 'index': i} (healthy -> weak -> blocked -> healthy), {'op':
    'set_level', 'index': i, 'level': x} (0..1), {'op': 'set_blocked', 'numbers': [...]}
    (exactly these nozzles blocked; a nozzle no longer listed is healthy again), {'op':
    'all_healthy'} or {'op': 'clear'} ("Don't know"). The edit starts from the nozzle state the
    engine would simulate for ``answers`` and stores the result as the one answer
    ``nozzle_levels`` (blocked numbers and, for the same header, the coverage numbers are views
    of it). "Don't know" stays "Don't know" until a nozzle is marked."""
    if not isinstance(edit, dict) or edit.get('op') not in NOZZLE_EDITS:
        raise AnswerError('Unknown nozzle change.', 'nozzle_levels')
    case = case_from_answers(answers, preset)
    n = len(nozzle_layout(case))
    if not n:
        raise AnswerError('This starting point has no spray header model, so nozzles cannot be '
                          'marked here.', 'nozzle_levels')
    cur = case['width_model']['nozzle_levels']
    cur = list(cur) if cur is not None else None
    op = edit['op']
    if op == 'clear':
        new = None
    elif op == 'all_healthy':
        new = [1.0] * n
    elif op in ('cycle', 'set_level'):
        i = edit.get('index')
        if isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < n:
            raise AnswerError(f'There is no nozzle {i if not isinstance(i, int) else i + 1} on '
                              f'this header (it has {n}).', 'nozzle_levels')
        new = cur or [1.0] * n
        if op == 'cycle':
            new[i] = WEAK_NOZZLE_LEVEL if new[i] >= 1 else 0.0 if new[i] > 0 else 1.0
        else:
            x = edit.get('level')
            if isinstance(x, bool) or not isinstance(x, (int, float)) or not 0 <= x <= 1:
                raise AnswerError('A nozzle flow level is a number from 0 (blocked) to 1 (full '
                                  'flow).', 'nozzle_levels')
            new[i] = float(x)
    else:
        nums = edit.get('numbers')
        nums = [] if nums is None else nums
        idx = _nozzle_numbers(nums, n)
        if idx is None:
            raise AnswerError(f'Blocked nozzles are whole nozzle numbers from 1 to {n}.',
                              'blocked_nozzles')
        if not idx and cur is None:
            new = None
        else:
            new = cur or [1.0] * n
            for i in range(n):
                if i in idx:
                    new[i] = 0.0
                elif new[i] <= 0:
                    new[i] = 1.0
    out = copy.deepcopy(answers)
    vals = out.setdefault('values', {})
    vals['nozzle_levels'] = new
    vals['blocked_nozzles'] = None
    if case.get('coolant') is not None and same_spray_header(case):
        vals['coverage_blocked_nozzles'] = None
    return out


def reconcile_answers(answers, preset):
    """Answers that depend on other answers, checked BEFORE the case is validated.

    Returns (answers, notices). Nozzle marks that no longer fit the spray header (nozzle levels,
    blocked nozzles, valve events, coverage-check blocked nozzles: their nozzle count depends on
    the barrel length and the nozzle pitch) are reset to "Don't know" — never re-mapped — with a
    notice of kind 'reset'. Values that are still accepted by the engine but now lie outside the
    strip or the roll (band positions, band width, incoming ridges, strip centre) are left as
    entered with a notice of kind 'check'; so is, on the set-up path, a starting point whose
    set-up product differs from its material's (``setup_product_notice``). Nothing is changed
    silently: the caller shows every notice, and a run is not started while a 'reset' notice
    is pending."""
    _norm_answers(answers)                         # the same checks as case_from_answers
    answers = answers or {}
    notices = []
    probe = copy.deepcopy(answers)
    probe.setdefault('values', {})
    for qid in NOZZLE_DEPENDENT + ('band_positions', 'incoming_ridges'):
        probe['values'][qid] = None                # geometry first, then what depends on it
    if 'recipe_mode' in probe['values']:
        probe['values']['recipe_mode'] = None      # SPEC27 package 7: the gauge is filled first
    probe['values']['bp_waits'] = None             # SPEC30 package 11: the route first
    try:
        case = case_from_answers(probe, preset)
    except (ValueError, TypeError, KeyError, ArithmeticError):
        # validation reports the real problem
        return answers, setup_product_notice(answers, preset)
    out = copy.deepcopy(answers)
    vals = out.setdefault('values', {})
    _recipe_prefill(out, case, notices)
    _waits_follow_route(vals, case, notices)       # SPEC30 package 11
    try:
        n_header = len(nozzle_layout(case)) if case.get('width_model') else None
        n_cover = _coverage_nozzle_count(case)
    except (ValueError, ArithmeticError):
        return answers, setup_product_notice(answers, preset)
    levels = vals.get('nozzle_levels')
    if n_header is not None and isinstance(levels, list) and len(levels) != n_header:
        vals['nozzle_levels'] = None
        notices.append({'question': 'nozzle_levels', 'kind': 'reset',
                        'text': f'The spray header now has {n_header} nozzles instead of '
                                f'{len(levels)}, so the nozzle marks were reset. Mark them again '
                                'if you know them.'})
    for qid, count, what in (('blocked_nozzles', n_header, 'spray header'),
                             ('coverage_blocked_nozzles', n_cover, 'simple coverage header')):
        nums = _numbers_of(vals.get(qid))
        if count is not None and nums and max(nums) > count:
            vals[qid] = None
            notices.append({'question': qid, 'kind': 'reset',
                            'text': f'The {what} now has {count} nozzles, so the blocked nozzle '
                                    f'numbers (up to {int(max(nums))}) were reset. Enter them '
                                    'again if you know them.'})
    same = case.get('coolant') is not None and same_spray_header(case)
    _fold_marks(vals, n_header, same, notices)
    events = vals.get('valve_events')
    if n_header is not None and isinstance(events, list):
        used = [x for e in events if isinstance(e, dict)
                for x in _numbers_of(e.get('nozzle_indices'))]
        if used and max(used) > n_header:
            vals['valve_events'] = None
            notices.append({'question': 'valve_events', 'kind': 'reset',
                            'text': f'The spray header now has {n_header} nozzles, so the valve '
                                    f'events (which name nozzle {int(max(used))}) were reset. '
                                    'Enter them again if you know them.'})
    width_mm = case['pass']['width_m'] * 1000
    pos = _numbers_of(vals.get('band_positions'))
    outside = [x for x in pos if x < 0 or x > width_mm]
    if outside:
        notices.append({'question': 'band_positions', 'kind': 'check',
                        'text': f'{len(outside)} band position(s) lie outside the '
                                f'{width_mm:.0f} mm wide strip. Check the positions or the strip '
                                'width.'})
    bw_mm = vals.get('band_width')
    if isinstance(bw_mm, (int, float)) and not isinstance(bw_mm, bool) and bw_mm > width_mm:
        notices.append({'question': 'band_width', 'kind': 'check',
                        'text': f'The band width ({bw_mm:g} mm) is larger than the strip width '
                                f'({width_mm:.0f} mm). Check one of them.'})
    ridges = vals.get('incoming_ridges')
    if isinstance(ridges, list):
        bad = [r for r in ridges if isinstance(r, dict) and isinstance(r.get('position_m'),
                                                                        (int, float))
               and not 0 <= r['position_m'] <= width_mm]
        if bad:
            notices.append({'question': 'incoming_ridges', 'kind': 'check',
                            'text': f'{len(bad)} ridge position(s) lie outside the strip. Check '
                                    'them or the strip width.'})
    w = case.get('width_model')
    if w is not None:
        edge = strip_edge_m(case)
        barrel = w['roll']['barrel_length_m']
        if edge < -1e-9 or edge + case['pass']['width_m'] > barrel + 1e-9:
            notices.append({'question': 'strip_centre' if w.get('strip_centre_m') is not None
                            else 'strip_width', 'kind': 'check',
                            'text': f'The strip ({width_mm:.0f} mm) does not fit on the roll '
                                    f'barrel ({barrel * 1000:.0f} mm) where it is placed. Check '
                                    'the strip width, the barrel length or the strip centre.'})
    return out, notices + setup_product_notice(out, preset)


def _waits_follow_route(vals, case, notices):
    """SPEC30 package 11: the rows of "Between the passes" follow the route: one per route pass
    after the first, in its order, each keeping its wait; a wait of a pass the route no longer
    has is dropped with a notice."""
    w = vals.get('bp_waits')
    if not isinstance(w, list) or not w:
        return
    name = QUESTION_BY_ID['bp_waits'].fields[1].name
    old = {r.get('pass'): r.get(name) for r in w if isinstance(r, dict)}
    route = bp_route(case)
    labels = [r['label'] for r in route]
    rows = [{'pass': lab, name: old.get(lab)} for lab in labels]
    vals['bp_waits'] = rows if any(r[name] is not None for r in rows) else None
    gone = [lab for lab, h in old.items() if h is not None and lab not in labels]
    if gone:
        notices.append({'question': 'bp_waits', 'kind': 'check',
                        'text': ('The wait before ' + ', '.join(_short(x) for x in gone)
                                 + (' was' if len(gone) == 1 else ' were') + ' dropped: the '
                                 'route no longer has ' + ('that pass.' if len(gone) == 1
                                                           else 'those passes.'))})


# ============================================================================= drawing model
def _nozzle_state(level):
    return 'blocked' if level <= 0 else 'healthy' if level >= 1 else 'weak'


# SPEC26 package 3 (A3 (d), A4 (d)): the estimate action of the route and what it costs, in two
# sentences, where it is offered (the figures are the measurement's, band_process
# ESTIMATE_SENTENCE: the first demo pass gave 0.0193 instead of 0.03; a test ties them)
ESTIMATE_COST = (
    'It is the finished strip\'s strength, the same figure for every pass. Earlier passes are '
    'softer, so for them it is too high and the friction worked out of the force comes out too '
    'low (on the example route 0.019 on the first pass against a true 0.030), and that can take '
    'the thickness check of the whole route with it.')
ESTIMATE_NO_PRODUCT = ('An estimated flow stress comes from the product: choose it under "Which '
                       'product is it?" to be offered one.')
ESTIMATE_ALL_ACTION = 'Use it for every pass without a flow stress'
# section 0 item 7: one back-out with its two flow-stress ends takes about 90 s per pass on the
# reduced half-space model (27 to 31 s a back-out) [D, SPEC26: analyst choice, measured once]
HALF_SPACE_BACKOUT_S = 90


def route_estimate(product_id):
    """The estimated flow stress the route offers for a product (``band_products.
    estimated_flow_stress``), with its origin in words; None without a product."""
    if not product_id:
        return None
    est = bprod.estimated_flow_stress(product_id)
    name = bprod.product(product_id).name
    mpa = from_si(est['value_pa'], 'mpa')
    if est['origin'] == 'published':
        origin = f'published, {_read_words(est["read_tag"]) or "from a published source"}'
        basis = plain_sources(f'{est["basis"][:1].upper()}{est["basis"][1:]}.')
    else:
        origin = 'assumed'
        basis = ('The catalogue publishes no as-rolled strength for this product: this is the '
                 'product survey\'s assumed figure.')
    return {'value_mpa': mpa, 'origin': est['origin'], 'basis': basis,
            'words': f'Estimated figure for {sentence_name(name)}: {mpa:g} MPa, {origin}.',
            'cost': ESTIMATE_COST, 'action': ESTIMATE_ACTION, 'all_action': ESTIMATE_ALL_ACTION}


def sentence_name(name):
    """A product name inside a sentence (as the page's ``sentenceName``)."""
    return re.sub(r'^([A-Z])([a-z]+)(?=[\s,]|$)', lambda m: m.group(1).lower() + m.group(2), name)


def _route_model(case):
    """Which route passes ARE the pass where the bands show (``band_width.is_case_pass``, the
    engine's own test), as entered; per row whether it is on a logged force and whether its
    flow stress is the estimated figure; the estimate the route offers (SPEC26 A3 (d)); the
    route pass whose force the pass under study takes (3.2); the time a back-out adds on the
    half-space model (section 0 item 7)."""
    rows = []
    for r in case.get('schedule') or []:
        try:
            same = bool(bw.is_case_pass(case, r))
        except (TypeError, KeyError):
            same = None
        rows.append({'label': r.get('label'), 'is_pass': same,
                     'logged_force': r.get('measured_roll_force_n') is not None,
                     'friction_from_force': r.get('measured_roll_force_n') is not None
                     and r.get('friction_coefficient') is None,
                     'estimated': bool(r.get(bproc.ESTIMATE_MARKER)),
                     'flow_stress_empty': r.get('mean_flow_stress_pa') is None})
    hard, trib = case.get('hardening') or {}, case.get('tribology') or {}
    p = case['pass']
    src = pass_force_row(dict(case, **{'pass': dict(p, friction_coefficient=None)}))
    from_row = (src.get('label') if src is not None and p.get('friction_coefficient') is None
                and p.get('measured_roll_force_n') is not None else None)
    n_back = sum(1 for r in rows if r['friction_from_force']) + (
        1 if from_row is None and p.get('friction_coefficient') is None
        and p.get('measured_roll_force_n') is not None else 0)
    bm = (case.get('model_options') or {}).get('bite_model')
    extra = ''
    if n_back and bm in ('half_space', 'auto_half_space') and not trib.get('use_computed_friction'):
        extra = (f'{n_back} pass{"es" if n_back > 1 else ""} take{"" if n_back > 1 else "s"} '
                 'the friction from a logged force on the half-space roll-gap model: about '
                 f'{n_back * HALF_SPACE_BACKOUT_S / 60:.0f} min more before the result (about '
                 f'{HALF_SPACE_BACKOUT_S} s a pass'
                 + (', where the standard model stops' if bm == 'auto_half_space' else '') + ').')
    return {'rows': rows, 'computed_replaces': bool(hard.get('use_computed_flow_stress'))
            or bool(trib.get('use_computed_friction')),
            'estimated': sum(1 for r in rows if r['estimated']),
            'logged_force': sum(1 for r in rows if r['logged_force']),
            'flow_stress_empty': sum(1 for r in rows if r['flow_stress_empty']),
            'estimate': route_estimate((case.get('material') or {}).get('product')),
            'estimate_no_product': ESTIMATE_NO_PRODUCT,
            'pass_estimated': bool(p.get(bproc.ESTIMATE_MARKER)),
            'pass_friction_from_row': (PASS_FRICTION_FROM_ROW.format(name=f'"{from_row}"')
                                       if from_row is not None else ''),
            'extra_time': extra}


SIDE_QUESTIONS = ('orientation', 'continuity', 'exit_gauge', 'exit_speed', 'product')


def _side_model(case, edge, starting_point):
    counts = {o: 0 for o in ORIGINS[:2]}
    for o in value_origins(case).values():
        if o in counts:
            counts[o] += 1
    vals = {q: answer_from_si(QUESTION_BY_ID[q], _get(case, QUESTION_BY_ID[q].key), edge)
            if _has_path(case, QUESTION_BY_ID[q].key) else None for q in SIDE_QUESTIONS}
    return dict(vals, band_count=len(case['observation'].get('band_positions_across_width_m')
                                     or []),
                starting_point=starting_point, own_mill=not case.get('synthetic', True),
                measured=counts['measured'], estimated=counts['estimated'])


def _control_zone_layout(case):
    """The spray valves of the flatness control as the engine groups them (its own grouping
    function, ``band_width._fc_groups``), with the barrel positions of their nozzles; None
    without a flatness control or a shapemeter (the engine then leaves the loop out)."""
    w = case.get('width_model')
    if not isinstance(w, dict) or not isinstance(w.get('flatness_control'), dict) or not (
            (case.get('measurement') or {}).get('shapemeter')):
        return None
    try:
        wn = bw.validate_width_model(w, case['pass'])
        hdr = bw._header(wn)
        pos = hdr.nozzle_positions(wn['roll']['barrel_length_m'])
        th = types.SimpleNamespace(header=hdr, count=len(pos))
        groups, basis = bw._fc_groups(wn['flatness_control'], th, wn)
    except (ValueError, TypeError, KeyError, AttributeError):
        return None
    return {'basis': basis, 'valves': [{'number': k + 1, 'nozzle_numbers': [i + 1 for i in g],
                                        'start_m': pos[g[0]], 'end_m': pos[g[-1]]}
                                       for k, g in enumerate(groups)]}


def drawing_model(case, starting_point=None):
    """Everything the page draws or states about a case, computed from the BUILT case the way
    the engine reads it: the spray header (positions, footprint, EFFECTIVE level per nozzle from
    ``effective_nozzle_levels``, valve events), the coverage check's header, the strip edges on
    the barrel (``band_width.spray_layout`` / ``strip_edge_m``), the bands in barrel and strip
    coordinates, which route passes are the pass, and the side panel. The page draws only from
    this and redraws whenever it differs from what is on screen."""
    w, co = case.get('width_model'), case.get('coolant')
    width = case['pass']['width_m']
    out = {'header': None, 'coverage': None, 'valve_events': []}
    if w is not None:
        lay = bw.spray_layout(case)                # the engine's own reading of the header
        wn = bw.validate_width_model(w, case['pass'])
        edge, barrel = lay['strip_start_m'], lay['barrel_length_m']
        by = {}
        for k, e in enumerate(wn['events']):
            for j in e['nozzle_indices']:
                by.setdefault(j, []).append(k)
        levels = [float(x) for x in lay['nozzle_levels']]
        out['header'] = {
            'pitch_m': lay['nozzle_pitch_m'],
            'footprint_width_m': lay['effective_footprint_width_m'],
            'levels_known': w.get('nozzle_levels') is not None
            or bool(w.get('blocked_nozzle_indices')),
            'nozzles': [{'index': i, 'number': i + 1, 'position_m': x, 'level': lv,
                         'state': _nozzle_state(lv), 'valve_events': by.get(i, [])}
                        for i, (x, lv) in enumerate(zip(lay['nozzle_positions_m'], levels))],
            'weak': sum(1 for lv in levels if 0 < lv < 1),
            'blocked': sum(1 for lv in levels if lv <= 0),
            # SPEC29 package 19: the spacing as the engine lays it out ("18 at 26 mm, 22 at
            # 35 mm" for blocks; one spacing for an equal header)
            'spacing_words': _spacing_words(wn, lay),
            # SPEC30 package 12: where the header is fed (None without a feed)
            'feed': header_feed_label(wn, lay)}
        out['valve_events'] = [{'start_s': e['start_s'], 'duration_s': e['duration_s'],
                                'level': e['level'], 'label': e.get('label'),
                                'numbers': [j + 1 for j in e['nozzle_indices']]}
                               for e in wn['events']]
    else:
        edge = strip_edge_m(case)
        barrel = co['barrel_length_m'] if co is not None else None
    if co is not None:
        out['coverage'] = {'count': len(coverage_layout(case)),
                           'barrel_length_m': co['barrel_length_m'],
                           'pitch_m': co['nozzle_pitch_m'],
                           'blocked_numbers': [i + 1 for i in
                                               sorted(set(co['blocked_nozzle_indices']))],
                           'same_header': w is not None and same_spray_header(case)}
    obs = case['observation']
    bands = list(obs.get('band_positions_across_width_m') or [])
    out['strip'] = {'edge_m': edge, 'width_m': width, 'end_m': edge + width,
                    'barrel_length_m': barrel}
    out['bands'] = {'positions_m': bands,
                    'from_edge_mm': [round((x - edge) * 1000, 6) for x in bands],
                    'band_width_m': obs.get('band_width_m')}
    out['route'] = _route_model(case)
    out['side'] = _side_model(case, edge, starting_point)
    out['shapemeter'] = _shapemeter_layout(case)
    out['addons'] = addon_status(case)
    out['setup'] = setup_input_model(case)
    out['control_zones'] = _control_zone_layout(case)
    out['spray_rows'] = _spray_rows_layout(case)
    out['roll_outline'] = _roll_outline(case)
    return out


def _spacing_words(wn, lay):
    """The drawing's spacing label: the blocks of the header or of its first row with a
    layout (``spray_rows.layout_words``), else the one spacing. SPEC30 package 12: the feed's
    words are not part of it (the drawing labels the feed itself), and a layout the feed alone
    made (no positions or blocks entered) is the one spacing as before."""
    rows = ((wn.get('spray_rows') or {}).get('rows') or []) if isinstance(wn, dict) else []
    for src in [wn.get('spray_header') or {}] + list(rows):
        if not isinstance(src, dict):
            continue
        lw = (src.get('layout') or {}).get('words')
        fd = (src.get('layout') or {}).get('feed')
        if lw and isinstance(fd, dict):
            if not any(src.get(k) is not None for k in bsr.LAYOUT_FORMS):
                continue
            lw = lw[:-len(f'; {fd["words"]}')] if lw.endswith(f'; {fd["words"]}') else lw
        if lw:
            return f'spacing {lw}'
    p = lay.get('nozzle_pitch_m')
    return f'spacing {js_sig(p * 1e3, 4)} mm' if _isnum(p) else ''


def header_feed_label(wn, lay):
    """SPEC30 package 12: the header drawing's label of a feed: where the arrows go (the fed
    nozzles, barrel positions), the short words ("fed here; far end −6.8 %") and the engine's
    sentence as a tooltip; None without a feed on the header."""
    sh = wn.get('spray_header') if isinstance(wn, dict) else None
    fd = sh.get('feed') if isinstance(sh, dict) else None
    xs = list(lay.get('nozzle_positions_m') or [])
    if not isinstance(fd, dict) or fd.get('end') not in bsr.FEED_ENDS or len(xs) < 2:
        return None
    end, dp = fd['end'], fd['pressure_fall_fraction']
    fall = f'{dp * 100:.3g} %'
    at = {'near': [xs[0]], 'far': [xs[-1]], 'centre': [(xs[0] + xs[-1]) / 2],
          'both': [xs[0], xs[-1]]}[end]
    tip = bsr.feed_words(fd)
    return {'end': end, 'at_m': r6(at), 'pressure_fall_fraction': dp,
            'words': f'fed here; {FEED_LOW_SHORT[end]} \u2212{fall}',
            'tip': tip[:1].upper() + tip[1:] + '.'}


ROW_SHORT_WORDS = {'basic': 'basic', 'selective': 'selective', 'edge': 'edge',
                   'hot_edge': 'hot edge'}


def _spray_rows_layout(case):
    """The rows of a header of rows (SPEC23 package 9) as the engine lays them out: each row's
    nozzle positions from ``spray_rows.row_header`` on the validated header (None without rows)."""
    w = case.get('width_model')
    if not isinstance(w, dict) or not isinstance(w.get('spray_rows'), dict):
        return None
    wn = bw.validate_width_model(w, case['pass'])
    sr = wn.get('spray_rows')
    if not sr:
        return None
    barrel = wn['roll']['barrel_length_m']
    rows = []
    for k, r in enumerate(sr['rows']):
        pos = bsr.row_header(r, wn['spray_header']).nozzle_positions(barrel)
        rows.append({'number': k + 1, 'role': r['role'], 'role_words': ROW_SHORT_WORDS[r['role']],
                     'flow_share': r['flow_share'], 'zone_controlled': r['zone_controlled'],
                     'stays_on': r['stays_on_when_zone_closes'],
                     'coolant_temperature_k': r['coolant_temperature_k'],
                     'positions_m': list(pos),
                     # SPEC29 package 19: the row's blocks in words, its side
                     'layout_words': (r.get('layout') or {}).get('words') or '',
                     'side': r.get('side')})
    return {'rows': rows}


def _roll_outline(case):
    """The roll outline of the roll model (SPEC23 packages 2, 3) as the engine reads it: barrels,
    bearing and bending centres about the mill centre, in barrel coordinates (None without
    ``width_model.roll_stack``)."""
    w = case.get('width_model')
    if not isinstance(w, dict) or not isinstance(w.get('roll_stack'), dict):
        return None
    barrel = w['roll']['barrel_length_m']
    v = brs.validate(w['roll_stack'], barrel, case['pass']['width_m'],
                     entry_thickness_m=case['pass']['entry_thickness_m'],
                     entry_crown_m=w.get('entry_crown_m'))
    lw = v['work_barrel_length_m'] or barrel
    lb = v['backup_barrel_length_m'] or lw
    return {'centre_m': barrel / 2.0, 'work_barrel_m': lw, 'backup_barrel_m': lb,
            'bearing_centres_m': v['bearing_centre_distance_m'],
            'bending_centres_m': v['bending_centre_distance_m'],
            'bending_reaction': v['bending_reaction'],
            'bending_n_per_chock': v['bending_n_per_chock']}


def _shapemeter_layout(case):
    """The shapemeter zones of a built case, placed by the engine's own measurement code
    (``band_sensors.shapemeter_section`` before any result exists: zone edges, coverage of the
    strip and the nozzles under each zone), or None when no shapemeter is described."""
    m = case.get('measurement')
    if not isinstance(m, dict) or not isinstance(m.get('shapemeter'), dict):
        return None
    norm = bsensors.validate_measurement(m)
    sec = bsensors.shapemeter_section(dict(case, measurement=norm), {})
    return {'zones': [{'index': z['index'], 'start_m': z['start_m'], 'end_m': z['end_m'],
                       'coverage_fraction': z['coverage_fraction'],
                       'nozzle_numbers': [i + 1 for i in z['nozzle_indices'] or []]}
                      for z in sec['zones']],
            'zone_count': sec['zone_layout']['zone_count'],
            'uncovered_strip_width_m': sec['zone_layout']['uncovered_strip_width_m']}


# ============================================================================= run profiles
QUICK_NUMERICS = {'axial_cell_m': 0.02, 'radial_cells': 6, 'time_step_s': 5.0}  # tests' COARSE
QUICK_CELLS = 128
# SPEC23 package 11: the roll stack's quick slices (tests/test_band_roll_stack.py QUICK; the edge
# zone keeps the engine default of 60 mm)
QUICK_STACK_NUMERICS = {'body_slice_m': 0.04, 'edge_zone_m': 0.06, 'edge_slice_m': 0.02,
                        'overhang_slice_m': 0.02}
PROFILES = {
    'quick': {'label': 'Quick', 'description': 'A faster run on a coarser grid, without the '
              'heat-share sensitivity table.',
              'left_out': ['the heat-share and spray-coefficient sensitivity table (how the '
                           'stripe heights change with the share of heat going into the rolls)',
                           'the fine roll-temperature grid: 20 mm cells along the barrel, 6 '
                           'radial cells and a 5 s time step instead of 5 mm, 16 and 1 s (only '
                           'when the case does not set its own grid)',
                           'the fine roll-gap grid: 128 cells instead of 256 (foil roll-gap '
                           'models keep at least 200)',
                           'the friction stripe estimate per pass; run in detail to see it',
                           'the wavelength search for waves (when it was switched on); run in '
                           'detail to see it',
                           'the effects of a hot stripe on the oil and the metal across the width '
                           '(they need the fine roll-temperature grid); run in detail to see '
                           'them',
                           'the fine roll-model slices: 40 mm across the strip body and 20 mm '
                           'at the strip edges and beyond them, instead of 20 and 10 mm (only '
                           'when the case does not set its own)',
                           'the sensitivity run of the set-up check on the other checked '
                           'passes: the quick run computes it for the last checked pass only '
                           '(when the case asks for more)']},
    'detailed': {'label': 'Detailed', 'description': 'The case as entered, with the engine\'s '
                 'own settings (slower: up to a few minutes).', 'left_out': []},
}


def apply_profile(case, profile):
    """(case for the engine, list of what the profile changed) for 'quick' or 'detailed'."""
    if profile not in PROFILES:
        raise ValueError(f'profile must be one of {tuple(PROFILES)}')
    out = copy.deepcopy(case)
    changed = []
    if profile == 'quick':
        if out['model_options'].get('thermal_sensitivity', bthermal.DEFAULT_MODE) != 'off':
            out['model_options']['thermal_sensitivity'] = 'off'
            changed.append(PROFILES['quick']['left_out'][0])
        if out.get('width_model') is not None and out['width_model'].get('numerics') is None:
            out['width_model']['numerics'] = dict(QUICK_NUMERICS)
            changed.append(PROFILES['quick']['left_out'][1])
        if out['model_options']['cells'] > QUICK_CELLS:
            out['model_options']['cells'] = QUICK_CELLS
            changed.append(PROFILES['quick']['left_out'][2])
        # the friction stripe estimate per pass (about 8 s of the battery-foil example) is left
        # out, unless the person entered stripes: the engine computes stripes only together with
        # the per-pass table, so then the whole estimate is kept and nothing is left out
        w = out.get('width_model')
        fs = w.get('friction_stripe_screen') if isinstance(w, dict) else None
        if isinstance(fs, dict) and not fs.get('stripes'):
            w['friction_stripe_screen'] = None
            changed.append(PROFILES['quick']['left_out'][3])
        # SPEC19 package 15: the wavelength search for waves is a detailed-run feature
        if out['model_options'].get('buckling_model') == 'sine_mode_and_fe':
            out['model_options']['buckling_model'] = 'sine_mode'
            changed.append(PROFILES['quick']['left_out'][4])
        # the hot-stripe effects need the fine roll-temperature grid: on the quick grid the
        # engine reports them as not assessable; the case itself is not changed
        if isinstance(w, dict) and isinstance(w.get('local_coupling'), dict) and \
                w.get('numerics') == QUICK_NUMERICS:
            changed.append(PROFILES['quick']['left_out'][5])
        # SPEC23 package 11: the roll model on coarser slices (the stack tests' layout)
        rs_ = w.get('roll_stack') if isinstance(w, dict) else None
        if isinstance(rs_, dict) and rs_.get('numerics') is None and \
                out['pass']['width_m'] > 2 * QUICK_STACK_NUMERICS['edge_zone_m']:
            rs_['numerics'] = dict(QUICK_STACK_NUMERICS)
            changed.append(PROFILES['quick']['left_out'][6])
        # SPEC24 package 10: the sensitivity run of the set-up check on the last checked pass
        # (open point O9); its states use the roll-model slices above, as every sub-state does
        scs = out.get('setup_check')
        sens = scs.get('sensitivity') if isinstance(scs, dict) else None
        if isinstance(sens, dict) and sens.get('passes') not in (None, 'last_checked'):
            sens['passes'] = 'last_checked'
            changed.append(PROFILES['quick']['left_out'][7])
    return out, changed


# ============================================================================= plain tables
STANDING_WORDS = {'CONSISTENT_LEADING': 'fits best', 'CONSISTENT': 'fits',
                  'WEAKENED': 'weakened', 'NOT_ASSESSABLE': 'cannot tell',
                  'CONTRADICTED': 'does not fit'}
STANDING_ORDER = tuple(STANDING_WORDS)            # SPEC28 package 8: the standing as a sort key
WEIGHT_WORDS = {'strong': 'counts strongly', 'moderate': 'counts', 'weak': 'counts a little'}
BASIS_WORDS = {'observation': 'what you saw', 'model': 'the model', 'input': 'the mill and pass '
               'data', 'model not assessable': 'the model (could not be computed)',
               'model not credible': 'the model (not credible here)'}
FAMILY_WORDS = {'lengthwise': 'stripes along the strip (lengthwise bands)',
                'transverse': 'marks across the strip (transverse marks)'}

# id -> (plain name, one-sentence description, pictogram key). Written from
# docs/band-diagnosis.md 3.7, 6.2, 6.3 and each hypothesis's mechanism text; no added physics.
CAUSES = {
    'third_octave_self_excited_chatter': (
        'Gauge chatter (self-excited roll vibration)',
        'Above a critical speed the roll stack starts to vibrate on its own at a fixed '
        'frequency, opening and closing the roll gap, which prints marks across the strip and '
        'makes the thickness vary.', 'chatter'),
    'fifth_octave_roll_stack_resonance': (
        'Roll-stack resonance (higher-pitched vibration)',
        'Both work rolls vibrate together between the backup rolls at a higher frequency '
        '(600-1200 Hz class), kept going by marks printed on a backup roll; the thickness '
        'hardly changes.', 'stack_resonance'),
    'work_roll_borne_marks': (
        'Mark on a work roll',
        'A flat, damage or grinder pattern on a work roll prints once (or a few times) per roll '
        'turn, so the marks repeat at the work-roll circumference.', 'work_roll_mark'),
    'backup_roll_borne_marks': (
        'Mark on a backup roll',
        'A mark or pattern on a backup roll passes to the work roll and then to the strip, so '
        'the marks repeat at the backup-roll circumference.', 'backup_roll_mark'),
    'order_locked_drive_or_bearing_excitation': (
        'Bearing, gear or spindle vibration',
        'A gear mesh, bearing defect or spindle shakes the rolls at a fixed multiple of the '
        'roll rotation, so the mark spacing stays the same when the speed changes.',
        'bearing_gear'),
    'torsional_or_low_frequency_drive_vibration': (
        'Drive-train twisting (low-frequency vibration)',
        'A twisting vibration of the drive train, or stick-slip, at about 5-30 Hz changes roll '
        'speed and tension and prints marks far apart along the strip.', 'drive_twist'),
    'coil_or_mandrel_locked_marks': (
        'Mark from the coil or mandrel',
        'A step, wrap or mandrel feature repeats once per coil turn, so the mark spacing equals '
        'the coil circumference and drifts as the coil grows or shrinks.', 'coil_mark'),
    'yield_point_bending_marks': (
        'Yield-point bending marks (Lüders lines, coil break)',
        'Annealed aluminium-magnesium strip with a yield plateau yields unevenly when bent over '
        'a roll or coil of an unlucky size, leaving lines or kinks.', 'yield_bend'),
    'herringbone_lubricant_film_breakdown': (
        'Herringbone (oil film breaking down)',
        'At heavy reduction the oil film fails again and again, about once per contact length, '
        'giving V-shaped marks.', 'herringbone'),
    'skidding_loss_of_forward_slip': (
        'Rolls skidding on the strip',
        'With a thick oil film, low friction or high speed the rolls slide on the strip, giving '
        'irregular skid marks and matte patches.', 'skid'),
    'nozzle_thermal_stripe': (
        'Blocked or weak coolant nozzle',
        'A blocked, partly blocked or mis-aimed nozzle leaves a less-cooled stripe; the work '
        'roll grows there and over-rolls the strip into a loose band, which may only show once '
        'the tension is released.', 'nozzle'),
    'cooling_zone_switching_transient': (
        'Cooling-zone switching (short-lived bands)',
        'When flatness-control valves switch a cooling zone off and on, the roll grows a stripe '
        'for tens of seconds that fades over about a minute: bands that come and go.',
        'zone_valve'),
    'roll_surface_band': (
        'Band on the work-roll surface',
        'A wear band, pick-up streak, wiper debris or a step at the edges of earlier narrower '
        'strip prints a band at a fixed place until the rolls are changed.', 'roll_band'),
    'grinding_feed_marks': (
        'Roll-grinding feed lines',
        'Fine spiral lines left by the roll grinder; their spacing is the grinder\'s travel per '
        'roll turn.', 'grinder'),
    'incoming_ridge_coil_buildup': (
        'Ridge in the incoming strip, built up in the coil',
        'A local high spot in the incoming strip stacks up wrap on wrap in the coil and '
        'stretches that band, leaving a tight-then-loose band that is worse toward the outer '
        'wraps.', 'coil_ridge'),
    'tension_troughs_or_creases': (
        'Tension troughs or creases',
        'Thin strip under tension buckles sideways into troughs in a free span between rolls; a '
        'roll can iron a trough into a crease.', 'troughs'),
    'profile_flatness_mismatch': (
        'Profile and flatness mismatch (edge wave, centre buckle)',
        'When the thickness profile changes too much between entry and exit, the strip gets '
        'smooth edge waves or a centre buckle rather than narrow stripes.', 'profile'),
    'heat_streak_or_film_variation': (
        'Heat streak or oil-film band',
        'Local differences in oil film or friction across the width give milky heat streaks '
        'or, in foil, a flatness band without a roll bump; such a band follows speed changes.',
        'oil_film'),
    'oil_carryover_drips_or_stain': (
        'Oil carry-over, drips or stain',
        'Coolant carried past the wipers, or drips, leave stains that often show after '
        'annealing.', 'drips'),
    'foil_tension_lines': (
        'Foil tension lines (published description, no model)',
        'Fine lengthwise lines 5-20 mm apart in very thin foil, more visible at low tension and '
        'gone above some tension; the tool only compares what you saw with a published '
        'description.', 'tension_lines'),
}

# engine evidence criterion -> (plain label, question ids that would answer it)
CRITERIA = {
    'Lueders susceptibility': ('whether the alloy and temper can show a yield point',
                               ['alloy', 'temper', 'luders_strain', 'magnesium', 'grain_size']),
    'appearance': ('what a band looks like', ['appearance']),
    'appeared after a narrower coil': ('whether the bands started after a narrower coil',
                                       ['after_narrower_coil']),
    'backup-roll change': ('what a backup-roll change did', ['gone_after_bur_change']),
    'band positions vs event nozzle positions': (
        'band positions against the nozzles of known valve events', ['band_positions',
                                                                     'valve_events']),
    'band positions vs model stripes / blocked or low-level nozzles': (
        'band positions against the model\'s stripes and the weak or blocked nozzles',
        ['band_positions', 'nozzle_levels']),
    'band positions vs supplied incoming ridges': (
        'band positions against known ridges in the incoming strip', ['incoming_ridges']),
    'band positions: edges or centre vs spread across the width': (
        'whether the bands sit at the edges or centre or spread across the width',
        ['band_positions']),
    'band spacing 5-20 mm, regular [BF-S21, excerpt]': (
        'band spacing against the published 5-20 mm', ['band_spacing', 'band_positions']),
    'band width': ('the width of one band', ['band_width']),
    'best gear / bearing / spindle source match': (
        'mark spacing against the gears, bearings and spindles', ['pitch_observations',
                                                                  'gear_meshes', 'bearings']),
    'changes after roll wiper cleaning': ('what cleaning the roll wipers did', ['wiper_cleaning']),
    'changes with coolant zone switching': ('whether the bands follow cooling-zone switching',
                                            ['zone_switching']),
    'changes with exit air blow-off': ('whether the exit air blow-off changes the bands',
                                       ['air_blowoff']),
    'changes with ironing-roll pressure': ('whether the ironing-roll pressure changes the bands',
                                           ['ironing_roll']),
    'changes with tension': ('whether changing the tension changes the bands',
                             ['changes_with_tension']),
    'continuity': ('whether the bands are always there or come and go', ['continuity']),
    'crown change vs Shohet-Townsend dead band': (
        'the change of strip crown against the allowed flatness window',
        ['gap_crown', 'entry_crown']),
    'deflector / coil in yield-point bending window': (
        'deflector roll and coil sizes against the yield-point bending range',
        ['deflector_diameters', 'entry_coil_diameter', 'exit_coil_diameter']),
    'disappears after backup-roll change': ('what a backup-roll change did',
                                            ['gone_after_bur_change']),
    'exit gauge (creasing possible below 50 um)': ('the exit gauge (creasing below 50 µm)',
                                                   ['exit_gauge']),
    'exit gauge (tension lines appear below 15 um [BF-S21, excerpt])': (
        'the exit gauge (tension lines below 15 µm)', ['exit_gauge']),
    'faces': ('whether the marks are on one face or both', ['faces']),
    'film ratio at the operating point (0.3-3: friction sensitive to local differences)': (
        'the oil film against the roughness at the operating point', ['oil_viscosity',
                                                                      'roll_roughness']),
    'film regime': ('the oil film regime', ['oil_viscosity', 'roll_roughness']),
    'first seen': ('where the marks first appear', ['first_seen']),
    'follows previous strip edges / two-tone position': (
        'whether band edges line up with earlier narrower strip', ['follows_previous_edges',
                                                                   'previous_widths']),
    'forward slip': ('how much faster the strip leaves than the roll surface (forward slip)',
                     ['friction']),
    'gauge variation': ('whether the exit gauge shows a thickness change', ['gauge_variation']),
    'intermittent band with partial affected coil length': (
        'short-lived bands over part of the coil', ['continuity']),
    'intermittent duration vs model visible time': (
        'how long a short-lived band lasts, against the model', ['intermittent_duration']),
    'loose / buckle appearance vs MANIFEST event peak band': (
        'a loose band against the model\'s short-lived band', ['appearance']),
    'loose / buckle appearance vs MANIFEST steady model band': (
        'a loose band against the model\'s steady band', ['appearance']),
    'model band at an observed position above the reporting threshold': (
        'whether the model has a band where you saw one', ['band_positions']),
    'model coil build-up of a supplied ridge': ('the model\'s build-up of a known ridge in the '
                                                'coil', ['incoming_ridges', 'coil_outer']),
    'model trough status (either span)': ('whether the model expects troughs in a span',
                                          ['lateral_stress']),
    'observed frequency u/p': ('the mark frequency (speed divided by spacing)',
                               ['pitch_observations', 'vibration_hz']),
    'onset speed': ('the speed where the marks start', ['onset_speed']),
    'order-locked source near the antisymmetric mode at u_op': (
        'a gear or bearing frequency near a roll-stack frequency', ['gear_meshes', 'bearings']),
    'orientation': ('which way the marks run', ['orientation']),
    'pass reduction': ('how much the pass reduces the gauge', ['entry_gauge', 'exit_gauge']),
    'pitch 0.1-3 m': ('mark spacing between 0.1 and 3 m', ['pitch_observations']),
    'pitch 10-40 mm': ('mark spacing between 10 and 40 mm', ['pitch_observations']),
    'pitch = pi*D_b*(1+f)/n': ('mark spacing against the backup-roll circumference',
                               ['pitch_observations', 'bur_diameter']),
    'pitch = pi*D_exit_coil or pi*D_entry_coil*h0/h1': (
        'mark spacing against the coil circumference', ['pitch_observations',
                                                        'exit_coil_diameter']),
    'pitch = pi*D_w*(1+f)/n': ('mark spacing against the work-roll circumference',
                               ['pitch_observations', 'wr_diameter']),
    'pitch vs contact length': ('mark spacing against the contact length in the roll gap',
                                ['pitch_observations']),
    'pitch-speed law': ('whether the mark spacing grows with speed', ['pitch_observations']),
    'positions change / band disappears after work-roll change': (
        'what a work-roll change did to the bands', ['positions_move_after_wr_change']),
    'positions change after work-roll change': ('what a work-roll change did to the bands',
                                                ['positions_move_after_wr_change']),
    'positions repeat across coils': ('whether the bands sit at the same places on the next '
                                      'coils', ['positions_repeat']),
    'regular fine spacing (CV < 0.15, spacing < 60 mm)': ('a regular fine spacing below 60 mm',
                                                          ['band_spacing', 'band_positions']),
    'roll-change test': ('what a roll change did', ['gone_after_wr_change',
                                                    'gone_after_bur_change']),
    'spacing vs cooling-zone (or nozzle) pitch': ('band spacing against the cooling zones',
                                                  ['band_positions', 'cooling_zone_pitch']),
    'spacing vs grinding feed pitch (1-3 x, within 10 %)': (
        'band spacing against the grinder feed', ['band_spacing', 'grinding_traverse']),
    'spacing vs nozzle pitch': ('band spacing against the nozzle pitch', ['band_positions']),
    'spacing vs trough wavelength': ('band spacing against the model\'s trough spacing',
                                     ['band_spacing', 'band_positions']),
    'speed margin': ('the operating speed against the model\'s critical speed', ['exit_speed']),
    'tracks speed changes': ('whether the bands follow speed changes', ['tracks_speed']),
    'tribology regime / exit strip temperature at the operating point': (
        'the oil regime and strip exit temperature at the operating point', []),
    'visible only after tension release': ('whether the bands show only after tension release',
                                           ['only_after_release']),
    'visible only after tension release vs event peak band': (
        'when the bands show, against the model\'s short-lived band', ['only_after_release']),
    'visible only after tension release vs steady model band': (
        'when the bands show, against the model\'s steady band', ['only_after_release']),
    'work-roll change': ('what a work-roll change did', ['gone_after_wr_change']),
    'worse at higher speed': ('whether the bands are worse at higher speed',
                              ['worse_at_higher_speed']),
    'worse at lower tension': ('whether the bands fade at higher tension',
                               ['worse_at_lower_tension']),
    'worse at thinner gauge': ('whether it is worse at thinner gauge', ['worse_at_thinner_gauge']),
    'worse toward outer wraps': ('whether the band is worse toward the outer wraps',
                                 ['worse_outer_wraps']),
}

# recommended next measurement (substring) -> question ids it would answer
NEXT_CHECK_MAP = (
    ('three consecutive coils', ['band_positions', 'positions_repeat']),
    ('band positions move after a work-roll change', ['positions_move_after_wr_change']),
    ('coolant valve states', ['zone_switching']),
    ('Spray footprint check', ['nozzle_levels']),
    ('outside-profile scan', ['worse_outer_wraps']),
    ('span tension', ['changes_with_tension']),
    ('Anneal a sample', ['appearance']),
    ('Step the exit tension', ['worse_at_lower_tension']),
    ('Raise the exit tension in steps', ['worse_at_lower_tension']),
    ('ironing-roll pressure', ['ironing_roll', 'air_blowoff']),
    ('Clean the roll wipers', ['wiper_cleaning']),
    ('mill speed changes', ['tracks_speed']),
    ('appear, move or fade with a speed change', ['tracks_speed']),
    ('wider coil followed a narrower one', ['after_narrower_coil']),
    ('online shapemeter flatness', ['only_after_release']),
    ('two clearly different steady speeds', ['pitch_observations']),
    ('two steady speeds', ['pitch_observations', 'gauge_variation']),
    ('exit thickness gauge / X-ray', ['gauge_variation']),
    ('both strip faces', ['faces']),
    ('roll-change test', ['gone_after_wr_change', 'gone_after_bur_change']),
    ('mark orientation', ['orientation']),
    ('band spacing and compare with the grinder', ['band_spacing']),
    ('start and end of the coil', ['pitch_observations']),
    ('mark morphology', ['orientation']),
    ('Entry and exit profile measurements', ['gap_crown', 'entry_crown']),
    ('Log the oil supply temperature', ['oil_inlet_temperature']),
    ('Log the coil temperature', ['strip_entry_temperature']),
)

# flag -> (plain sentence, what to do). A flag without an entry is shown by its raw name.
FLAGS = {
    # issue 95 (ranks 2, 6 and 8): every kind of fault but bands
    bfault.FLAG: (
        'This kind of fault is answered from published rules; no model decides which cause fits '
        'and nothing was compared with plant data.', ''),
    'SYNTHETIC_INPUTS': (
        'The inputs are synthetic or typical values, not your mill\'s measured values.',
        'Replace the mill values with your own and mark them as measured or estimated.'),
    'USER_SUPPLIED_INPUTS_NOT_VERIFIED': (
        'The values were entered by a person and have not been checked by the tool.',
        'Have a mill engineer look over the mill values before acting on the result.'),
    'EXPERIMENTAL_MATTRESS_FOIL_MODEL': (
        'At this foil gauge the roll gap comes from an experimental model with no benchmark; '
        'its numbers are order of magnitude only.',
        'Treat the model parts of the result as rough; lean on the observations.'),
    'BITE_FROM_EXPERIMENTAL_MATTRESS_MODEL': (
        'The roll-gap numbers come from the experimental foil model.',
        'Read roll force and forward slip as order of magnitude only.'),
    'DERIVED_BY_EXPERIMENTAL_MATTRESS_MODEL': (
        'A roll-gap result was computed by the experimental foil model.',
        'Read it as order of magnitude only.'),
    'MATTRESS_REGIME_FOIL': (
        'The pass is in the foil range where the experimental roll-gap model is used.',
        'No action; it explains why the model parts are rough.'),
    'BITE_MODEL_AUTO': (
        'The tool chose the roll-gap model by gauge (sheet model, foil model where it fails).',
        'No action.'),
    'BITE_MODEL_HALF_SPACE': (
        'The half-space foil roll-gap model (a reduced form of a published model) was chosen '
        'for every pass.',
        'Compare with the standard choice to see how far the conclusions depend on the '
        'roll-gap model.'),
    'BITE_MODEL_AUTO_HALF_SPACE': (
        'The tool used the sheet roll-gap model and the half-space foil model where the sheet '
        'model stops.', 'No action.'),
    'BITE_FROM_REDUCED_HALF_SPACE_MODEL': (
        'The roll-gap numbers come from the half-space foil model, a reduced form of a '
        'published model that has not been checked on a mill.',
        'Read roll force and forward slip as indicative; friction is the larger unknown.'),
    'DERIVED_BY_HALF_SPACE_FOIL_MODEL': (
        'A roll-gap result was computed by the half-space foil model.',
        'Read it as indicative only.'),
    'REDUCED_HALF_SPACE_FOIL_MODEL': (
        'The half-space foil model leaves out the stretching of strip and roll surface inside '
        'the contact.', 'No action; it explains a limit of the roll-gap numbers.'),
    'HALF_SPACE_REGIME_FOIL': (
        'The half-space model finds a zone where strip and roll move together (foil range).',
        'No action.'),
    'HALF_SPACE_REGIME_CONVENTIONAL': (
        'The half-space model finds the strip sliding over the whole contact (sheet range).',
        'No action.'),
    'STRIP_THICKNESS_SPRING_NOT_IN_PUBLISHED_MODEL': (
        'The half-space model lets the strip compress a little under the roll; the published '
        'model does not. It raises the roll force by a few per cent.', 'No action.'),
    'SHEAR_CAP_ACTIVE': (
        'Friction reached the shear strength of the metal somewhere in the contact; the model '
        'caps it there.',
        'Check the friction value: a mill running at that friction is unusual.'),
    'PEAK_PRESSURE_ABOVE_16_PLANE_STRAIN_YIELD': (
        'The highest roll pressure is above what published foil solutions show.',
        'Check the friction and gauges; the numbers are outside the published range.'),
    'LIGHT_REDUCTION_ELASTIC_STRIP_ZONES_NOT_MODELLED': (
        'The reduction is light (below 10 %), where the short elastic zones the model leaves '
        'out matter more.', 'Read the roll-gap numbers as rough.'),
    'ZONE_STRUCTURE_AT_REGIME_BOUNDARY': (
        'The pass sits between the sheet and the foil range; the half-space model used the '
        'sheet-type contact and reports the other one beside it.', 'No action.'),
    'NO_SLIP_ZONE_CREEP_ABOVE_ONE_PERCENT': (
        'In the half-space model the strip creeps a little where it should move with the '
        'roll; the forward slip is less exact than usual.', 'Read forward slip as rough.'),
    'FLOW_STRESS_RATE_TEMPERATURE_FACTOR_APPLIED': (
        'The flow stress of every pass was multiplied by your strain-rate and temperature '
        'factor. The rate sensitivity it cites was measured about five decades below rolling '
        'rates; two other published sources disagree with it by a factor of three to seven, and '
        'none was measured on hard foil alloys at rolling rates.',
        'Enter both the rate and the temperature terms, or neither.'),
    'STRAIN_RATE_FROM_UNDEFORMED_ARC': (
        'The strain rate of each pass uses the contact length of the undeformed roll.',
        'No action.'),
    'BITE_TEMPERATURE_NOT_AVAILABLE_REFERENCE_USED': (
        'Without rolling-oil data the bite temperature is unknown; the reference temperature '
        'of your factor was used.', 'Enter the rolling-oil data for a bite temperature.'),
    'RATE_SENSITIVITY_EXTRAPOLATED_BEYOND_MEASURED_RATES': (
        'The rate sensitivity was measured far below rolling strain rates and is used beyond '
        'that range.', 'Read the factored flow stress as rough.'),
    'RATE_TEMPERATURE_FACTOR_REJECTED': (
        'For at least one pass the rate and temperature factor fell outside 0.2 to 5 and was '
        'not used.', 'Check the factor numbers.'),
    'NEGATIVE_LATE_HARDENING_SLOPE_WORK_SOFTENING': (
        'The hardening law softens at large strain (a negative late slope), as reported for '
        'purified Al-Fe and high-purity grades beyond 80 % reduction.', 'No action.'),
    'STRIP_HEAT_FRACTION_COMPUTED_FROM_INTERFACE_MODEL': (
        'The strip\'s share of the roll-gap heat was computed by an interface model instead of '
        'the share you entered.', 'Read the strip and roll temperatures as model values.'),
    'ROLL_ENTRY_TEMPERATURE_ASSUMED_COOLANT_OR_OIL': (
        'The work-roll surface temperature entering the roll gap was taken as the coolant or '
        'oil temperature.', 'No action.'),
    'HEAT_SHARE_OUTSIDE_0_1_TEMPERATURE_DIFFERENCE_DOMINATES': (
        'The computed heat share lies outside 0 to 1: the temperature difference between strip '
        'and roll moves more heat than the roll gap makes.', 'Check the temperatures entered.'),
    'STRIP_NOT_THERMALLY_THIN_LUMPED_MODEL_INDICATIVE': (
        'The strip is too thick for one temperature through its thickness.',
        'Read the computed heat share as rough.'),
    'COIL_WINDING_MODEL_REPORTED_BESIDE_LINEAR_CRITERION': (
        'Beside the standard coil check, the page shows the strip wound into the coil lane by '
        'lane with the stack stiffness you entered; the shortlist uses the standard check.',
        'Read both; the answer turns on the stack stiffness.'),
    'WINDING_LANE_YIELDS': (
        'In the lane-by-lane winding at least one lane is stretched beyond yield in the coil.',
        'Look for a long band after unwinding at that place.'),
    'WINDING_LANE_SLACK': (
        'In the lane-by-lane winding at least one lane is wound without tension (a long lane).',
        'Look for loose wraps or telescoping at that place.'),
    'WINDING_DISAGREES_WITH_LINEAR_RIDGE_CRITERION': (
        'The lane-by-lane winding and the standard coil check disagree on whether a ridge '
        'stretches the strip in the coil; the shortlist uses the standard check.',
        'A coil diameter profile and a press test of the stack would decide it.'),
    'REEL_RUNOUT_RIPPLE_COMPUTED': (
        'The tension and gauge ripple from coil run-out were computed for the entered reels.',
        'Look for a gauge mark once per coil revolution whose pitch changes with the coil '
        'diameter.'),
    'COIL_ON_SPAN_RESONANCE_CROSSED_DURING_COIL': (
        'During the coil the once-per-revolution frequency meets the bounce of the coil on '
        'the strip span, and that bounce is lightly damped.',
        'Look for a coil-locked mark that grows at one diameter of the coil.'),
    'RELATIVE_RIPPLE_GROWS_FROM_PASS_TO_PASS': (
        'A gauge ripple carried from one pass to the next grows relative to the gauge.',
        'Check the gauge of the same coil on successive passes.'),
    'ENTRY_RIPPLE_NEAR_STAND_RESONANCE': (
        'A ripple carried into a later pass arrives near that pass\'s stand resonance.',
        'See the pass and speed named in the gauge-control section.'),
    'ENTRY_RIPPLE_NEAR_TENSION_LOOP_PEAK': (
        'A ripple carried into a later pass arrives where the gauge loop amplifies most.',
        'See the pass and speed named in the gauge-control section.'),
    'FOIL_GAUGE_LOOP_SIMULATED': (
        'The gauge loop by entry tension and speed was simulated; it is the tool\'s own loop, '
        'not the plant\'s controller.',
        'Compare with the plant\'s controller settings before reading the numbers.'),
    'GAUGE_SET_BY_STRIP_NOT_BY_GAP': (
        'A change of the roll gap setting moves the gauge by less than a tenth of itself: the '
        'strip, not the gap, sets the gauge here.',
        'Steer the gauge with tension and speed, as foil mills do.'),
    'LOOP_AMPLIFIES_COIL_FREQUENCY': (
        'The simulated gauge loop makes a once-per-revolution disturbance of a coil larger, not '
        'smaller.',
        'Look for a gauge ripple at the coil\'s revolution frequency.'),
    'TENSION_TRIM_SATURATES_FOR_ONE_PERCENT_ENTRY_GAUGE': (
        'Correcting a 1 % entry gauge change by tension alone would need more than the allowed '
        'tension trim.',
        'Speed has to take over for larger entry gauge changes.'),
    'SPEED_EFFECT_FROM_PLACEHOLDER_FRICTION_SLOPE': (
        'The speed effect on gauge comes from a placeholder friction law that is not fitted to '
        'any mill.',
        'Read it as what that law implies, not as this mill\'s speed effect.'),
    'KISS_STIFFNESS_NOT_MODELLED_ZERO_USED': (
        'At this gauge the work rolls may touch outside the strip; that contact is not '
        'modelled and was taken as zero.',
        'Read the gauge sensitivities as open-gap values.'),
    'STRIP_SHAPE_OUTSIDE_MODEL_RANGE': (
        'The roll would grow, or the strip would be stretched, by more than the strip-shape '
        'model covers (for example with the sprays off or nearly off): the strip shape and the '
        'parts that build on it were not assessed.',
        'Check the spray levels and the roll heat you entered.'),
    'UNSTABLE_LOOP_SETTINGS': (
        'The entered gauge-loop settings are unstable; the loop was not simulated.',
        'Lower the loop gain or check the gauge distance and speed.'),
    'MARGINALLY_STABLE_LOOP_SETTINGS': (
        'The entered gauge-loop settings are stable, but only just (a phase margin below 10 '
        'degrees or a gain margin below 1.5): a disturbance rings for a long time. The loop was '
        'simulated.',
        'Lower the loop gain for a usable margin, or check the gauge distance and speed.'),
    'FOIL_GAUGE_NO_TENSION_TRIM_RANGE': (
        'The entry tension is zero (or no trim was allowed), so there is no tension to trim: '
        'the tension trim cannot correct a gauge change here.',
        'Only speed can steer the gauge; check the entry tension you entered.'),
    'FOIL_GAUGE_TENSION_TRIM_NOT_ASSESSABLE': (
        'The gauge does not respond to entry tension in this bite, so the tension trim needed '
        'for a gauge change cannot be worked out.',
        'Read the trim rows as not assessed; check the bite inputs.'),
    'SPAN_TENSION_STIFFENING_NOT_NEGLIGIBLE': (
        'In the lateral stress from the roller alignment the span is long and tense enough '
        'that tension stiffening, which the beam model leaves out, is not small.',
        'Read the computed lateral stress of that span as indicative.'),
    'SPAN_SHORTER_THAN_WIDTH_BEAM_MODEL_INDICATIVE': (
        'The span is shorter than the strip is wide, so the beam model of the lateral stress '
        'from the roller alignment is indicative only.',
        'Read the computed lateral stress of that span as indicative.'),
    'WINDING_YIELD_VERDICT_DEPENDS_ON_ALLOCATION_POINT': (
        'For at least one lane the lane-by-lane winding says "yields" with one numerical '
        'choice and "does not yield" with the other; that lane is not decided.',
        'Read the yield answer for that lane as open.'),
    'WOUND_IN_TENSION_CAPPED_AT_YIELD': (
        'With the ironing roll the tension wound into the coil would reach the yield stress; it '
        'was capped there. The rule behind it is an upper limit, published for low nip loads.',
        'Check the ironing roll load and the friction between laps.'),
    'ENTRAINED_AIR_FILM_EXCEEDS_STRIP_THICKNESS': (
        'The air film the strip can carry into the coil (an upper estimate) is thicker than the '
        'strip itself at the outer wraps.', 'An ironing roll or a lower speed reduces it.'),
    'AIR_CASES_BRACKET_THE_NIP_EFFECT': (
        'How much air the ironing roll squeezes out is not known; the page shows the coil with '
        'no air and with the full air film as the two limits.',
        'A coil diameter profile across the width would narrow them.'),
    'NIP_AIR_FILM_FROM_PUBLISHED_FORMULA': (
        'The air the ironing roll lets into the coil is an upper estimate from a published '
        'formula for smooth surfaces with no side leakage, not checked on aluminium foil; the '
        'page shows the coil with no air and with that air as the two limits.',
        'A measured air content of the wound coil would check it.'),
    'NIP_AIR_FILM_OUTSIDE_SOURCE_RANGE': (
        'The coil size, ironing roll size, speed or roll load lie outside what the published '
        'nip formula was worked out for.',
        'Read the air past the ironing roll as a rough guide.'),
    'COIL_WINDING_TEMPERATURE_TAKEN_AS_STRIP_EXIT_UPPER_BOUND': (
        'The coil temperature starts from the modelled strip temperature leaving the roll gap, '
        'which is an upper bound: the strip cools a little before it reaches the coil.',
        'Measure the coil surface temperature with a contact probe after winding.'),
    'COIL_COOLING_STRESS_REACHES_YIELD': (
        'In this estimate a hotter lane would be stretched to yield when the coil cools.',
        'Read it as an upper bound (no creep, no relaxation).'),
    'WINDING_INNER_LAPS_IN_HOOP_COMPRESSION': (
        'In the lane-by-lane winding the inner laps end in compression along their length.',
        'No action; it is common in soft stacks.'),
    'RADIAL_STACK_LAW_IS_AN_INPUT_NO_ALUMINIUM_DATA_FOUND': (
        'How the coil stack compresses was entered as your own law. One measured law for oily '
        'aluminium foil is published (13 µm foil, 0.4 to 3.8 MPa, one measurement) and the tool '
        'offers it; the winding result depends on which law is used.',
        'A press test on a stack of the foil gives the value.'),
    'WIDTH_COUPLING_KERNEL_REPORTED': (
        'Beside the standard flatness levels, the page shows a second estimate of how much the '
        'strip tension holds a band down, from a model of how the strip is held across the '
        'width; the shortlist uses the standard level.',
        'Read the levels as a range, not as one answer.'),
    'KERNEL_FEEDBACK_BELOW_HALF_OF_POINTWISE': (
        'The second estimate gives less than half the tension effect the standard level uses, '
        'so the band would be larger than shown by the standard level.',
        'Treat the band height as possibly several times larger.'),
    'KERNEL_CLOSURES_DISAGREE_IN_SIGN': (
        'Depending on how the strip is assumed to be held at the roll gap, the second estimate '
        'changes sign: the tension effect is not known even in direction for one of the '
        'assumptions.', 'No action; it shows how uncertain the tension effect is.'),
    'KERNEL_STEADY_STATE_NOT_DEFINED': (
        'For at least one assumption about how the strip is held at the roll gap the second '
        'estimate has no steady answer.', 'No action.'),
    'BUCKLING_FE_REPORTED_BESIDE_SINE_MODE': (
        'Beside the standard band states, the page shows at which band height the strip would '
        'start to wave and how long the waves would be, from a search over wavelengths on the '
        'modelled flatness; the standard states are the ones the shortlist uses.',
        'Compare the wavelength with the waves you see.'),
    'BUCKLING_FE_IN_MILL_STATE_DIFFERS_FROM_SINE_MODE': (
        'For at least one band the wavelength search and the standard rule disagree on whether '
        'the strip waves in the mill; the shortlist uses the standard rule.',
        'Read both; neither has been checked on a mill.'),
    'DEAD_LOAD_KEEPS_REPORTED_BAND_FLAT_ON_TABLE': (
        'A band the standard rule calls visible after release would lie flat on an inspection '
        'table under its own weight in this rough estimate; the length difference is still '
        'there, and the shortlist keeps the standard state.',
        'Look at the sample hanging or after slitting as well as on the table.'),
    'BUCKLING_FE_RELEASED_STATE_DIFFERS_FROM_SINE_MODE': (
        'For at least one band, or for the whole sheet, the wavelength search and the standard '
        'rule disagree on whether the strip waves after the tension is released; the shortlist '
        'uses the standard rule.', 'Read both; neither has been checked on a sheet.'),
    'ZONE_STEP_TEST_EMULATED': (
        'The page shows which response time a test that switches one spray zone would give on '
        'this model, with and without the strip temperature and oil film effects, beside the '
        'published 20 s; a match does not show what your mill measured.',
        'Compare it with your own step test, entered with its length and filter.'),
    'FLATNESS_LOOP_SIMULATED': (
        'The page shows what a flatness control loop with the settings you entered would do '
        'on this model, with the tool\'s own control rule; it is not what your controller did '
        'and changes no score.', 'Compare it with your own controller\'s valve log.'),
    'FLATNESS_LOOP_NOT_SETTLED': (
        'In this simulation the valves keep switching to the end of the run: the loop does '
        'not settle with these settings.', 'Read the end state as one moment, not as the '
        'flatness the mill would have.'),
    'FLATNESS_LOOP_TRIMMING_LIMIT_CYCLE': (
        'In this simulation the valves keep stepping by small amounts while the zone error '
        'stays small.', 'Compare with how often your valves move in steady rolling.'),
    'CONTROL_INCREASES_RESIDUAL': (
        'In this simulation the flatness error at the end is larger than at the start.',
        'Check the valve steps and minimum times you entered.'),
    'CONTROL_ZONE_WITHOUT_AUTHORITY': (
        'At least one spray zone of the flatness control has no effect (its nozzles are '
        'blocked): it is held where it started and the loop runs with the other zones.',
        'Clear the blocked nozzles, or leave that zone out of the control groups.'),
    'CONTROL_ZONE_AT_LIMIT': (
        'In this simulation at least one spray zone ends fully open or fully closed.',
        'That zone cannot correct further; check the spray capacity there.'),
    'CONTROL_MADE_BAND': (
        'In this simulation the valve switching itself makes a band in at least one zone for '
        'a while.', 'See the zone table for where and how long.'),
    'LOW_ORDER_FLATNESS_LEFT_TO_BENDING_NOT_MODELLED': (
        'The smooth overall shape (mean, slope, curve) is left to bending and tilt, which the '
        'tool does not model.', 'Read only the local zone errors of the simulated loop.'),
    'FLATNESS_LOOP_ON_COARSE_GRID': (
        'The simulated loop ran on a roll grid coarse against the flatness zones.',
        'Run in detail for a finer grid.'),
    'GRINDER_CHATTER_NOT_EXCLUDED_NO_GRINDER_DATA': (
        'The mark pitch fits no simple count of marks around the work roll, but it would fit a '
        'pattern left by a vibrating grinder; without the grinder\'s speeds that cannot be '
        'ruled out.', 'Enter the wheel and roll speeds of the last grinding pass, or count the '
        'marks around the roll.'),
    'ROLL_PROFILE_BANDS_DEPEND_ON_DETREND_ORDER': (
        'The bands of the measured roll profile change with how the smooth crown is taken '
        'out.', 'Subtract the grinder\'s target curve before entering the profile, or state '
        'the curve.'),
    'ROLL_PROFILE_GRID_TOO_COARSE': (
        'The points of the measured roll profile are too far apart to show a narrow mark; a '
        'missing band there does not mean the roll has none.',
        'Use a finer trace from the grinder if it has one.'),
    'LOCAL_STATE_COMPUTED': (
        'The oil film, friction, metal strength and strip temperature across the width were '
        'worked out as differences from a healthy spray header; they change no other result.',
        'Read them as rough estimates beside the roll stripe.'),
    'LOCAL_STATE_FROM_CIRCUMFERENTIAL_MEAN_SURFACE_TEMPERATURE': (
        'The roll surface temperature used for the oil and the strip is the average around '
        'the roll, not the value just before the roll gap.',
        'Enter how the roll is cooled around its circumference for the value before the gap.'),
    'LOCAL_FRICTION_FROM_PLACEHOLDER_CLOSURE_SLOPE': (
        'The friction change across the width uses a friction law whose slope is a rough '
        'stand-in, not fitted to measurements.', 'Read the friction change by its sign only.'),
    'OIL_SUPPLY_BELOW_SMOOTH_FILM': (
        'Under at least one working nozzle less oil arrives than the film in the roll gap '
        'would carry.', 'Check the oil flow of the nozzles near that position.'),
    'ZERO_OIL_SUPPLY_UNDER_BLOCKED_NOZZLE_NO_SPREADING_MODEL': (
        'Under a fully blocked nozzle no oil arrives in this estimate; oil that spreads from '
        'the neighbours is not counted.', 'Check that nozzle; read the film there as a lower '
        'bound.'),
    'LOCAL_FRICTION_CHANGE_ABOVE_20_PERCENT_LINEAR_SOURCE_INDICATIVE': (
        'Somewhere across the width the friction changes by more than a fifth; the straight-'
        'line estimate built on it is then rough.', 'Read that part as a rough indication.'),
    'LOCAL_SOURCES_COMPUTED': (
        'Besides the roll growth, the page shows what a hot roll stripe does through the oil '
        'film, the softer metal and the strip temperature, each on its own and summed; it '
        'changes no score.', 'Read the signs of the parts, not the digits of the sum.'),
    'LOCAL_NET_SIGN_DEPENDS_ON_OIL_SUPPLY_BOUND': (
        'Whether the band after a spray zone closes is loose or tight depends on whether the oil '
        'on that lane stops with the cooling: the two bounds (oil held, oil following the '
        'valves) give opposite signs.',
        'A valve-state log beside the strip flatness, or the header drawing (does a lubrication '
        'row stay on?), would decide it.'),
    'REEL_SPAN_NEGATIVELY_DAMPED_BY_BITE': (
        'At this reel the roll gap feeds the span instead of damping it: the coil-on-span '
        'resonance is not held by the bite in this linear screen.',
        'Check the bite\'s response to tension and the reel regulator.'),
    'LOCAL_NET_SIGN_DEPENDS_ON_INLET_WEIGHT': (
        'Whether the sum makes the strip loose or tight depends on how much of the roll '
        'temperature reaches the oil, which nobody has measured.',
        'Do not act on the sign of the sum alone.'),
    'LOCAL_SOURCES_REVERSE_A_BAND': (
        'At a band of the roll growth, the oil film and metal parts cancel it or turn it '
        'round in this rough estimate.', 'Treat that band as uncertain in sign.'),
    'LOCAL_SOURCES_SUMMED_ON_LINEAR_PROFILE_SATURATION_NOT_APPLIED': (
        'The parts are added on the straight-line flatness profile; a band that buckles is '
        'not capped there.', 'Read the sums at buckled bands as upper estimates.'),
    'LOCAL_NET_INCOMPLETE_TERM_MISSING': (
        'One part of the sum could not be worked out (for example no softening of the metal '
        'with temperature was given), so the sum is incomplete.',
        'Enter the missing value if you have it.'),
    'ROLL_SURFACE_CYCLE_COMPUTED': (
        'The roll surface temperature within one revolution was computed from the angular '
        'layout of bite and sprays you entered; it changes no other result.', 'No action.'),
    'CIRCUMFERENTIAL_MEAN_COEFFICIENT_BIASED': (
        'With the sprays on one arc the averaged cooling of the roll model differs by more than '
        '5 % from the cooling the surface really gets.', 'Read the stripe heights as rough.'),
    'ROLL_ENTRY_TEMPERATURE_FROM_SURFACE_CYCLE': (
        'The roll surface temperature entering the roll gap came from the surface cycle.',
        'No action.'),
    'FRICTION_IDENTIFIED_FROM_ENTERED_RECORDS': (
        'A friction value was worked out from the roll force (and slip or torque where '
        'entered) of your pass records; it is shown only and used nowhere.',
        'To use it, enter it as the pass friction yourself.'),
    'FRICTION_FROM_LOGGED_ROLL_FORCE': (
        'The friction of at least one pass was worked out from the roll force you logged for '
        'it, in a screening roll-gap model; it depends on the flow stress you gave.',
        'Read that friction with its flow-stress dependence (shown per pass); where the work '
        'rolls touch outside the strip it is too high.'),
    'FLOW_STRESS_ESTIMATED_FOR_A_ROUTE_PASS': (
        'The flow stress of at least one route pass is the estimated figure (the finished '
        'strip\'s strength), not a value of your mill.',
        'Earlier passes are softer than the finished strip: enter their flow stress where you '
        'have it.'),
    'FORWARD_SLIP_INSENSITIVE_TO_FRICTION_IN_THIS_REGIME': (
        'With a no-slip zone the forward slip hardly depends on friction; the force is the '
        'better indicator here.', 'Trust the friction from force more than the one from slip.'),
    'MEASURED_SLIP_NOT_REPRODUCED_BY_CONSTANT_FRICTION_BITE': (
        'The entered forward slip does not fit the roll-gap model at the friction that matches '
        'the force: a model with one constant friction value over-estimates foil slip, and '
        'mill trials found friction varying through the bite.',
        'Check the slip measurement; read the friction from slip as rough.'),
    'IDENTIFIED_FRICTION_DIFFERS_FROM_CASE_FRICTION': (
        'The friction worked out from your pass records differs by more than 20 % from the '
        'friction entered for the pass.',
        'Check the entered friction, flow stress and gauges against the records.'),
    'COLD_START_BY_FRICTION_CONTINUATION': (
        'The half-space model reached the entered friction from a lower friction, because the '
        'simpler foil model could not start at it.', 'No action.'),
    'ONE_SIDED_TENSION_DIFFERENCE_AT_ZERO_TENSION': (
        'With zero tension the effect of tension on the roll force was taken from one side '
        'only.', 'No action.'),
    'REGIME_CHANGE_WITHIN_FINITE_DIFFERENCE_STENCIL': (
        'A small change of the pass moves it across the sheet / foil boundary of the roll-gap '
        'model, so its sensitivities straddle the two.', 'Read the sensitivities as rough.'),
    'SENSITIVITY_STEP_NOT_CONVERGED': (
        'The roll-gap sensitivities change with the step used to compute them.',
        'Read the sensitivities as rough.'),
    'CONTACT_RADIUS_RATIO_CLAMPED_TO_ONE': (
        'The foil model\'s contact length is shorter than the undeformed roll would give; the '
        'flattening figure was set to its lower limit.', 'No action.'),
    'BITE_MODEL_MATTRESS': (
        'The experimental foil roll-gap model was chosen for every pass.',
        'Read the roll-gap numbers as order of magnitude only.'),
    'CASE_BITE_FORCE_OUTSIDE_REPORTED_RANGE_MODEL_NOT_CREDIBLE': (
        'The roll force the model finds for this pass lies outside the range reported for '
        'battery-foil passes, so its roll-gap results are not credible and are left out of the '
        'scoring.', 'Rely on the observations; check the pass inputs (gauges, friction).'),
    'CLOSED_GAP_ROLLING_LIKELY_ROLL_KISSING_NOT_MODELLED': (
        'At this gauge the work rolls may touch beside the strip (closed-gap rolling), which '
        'the tool does not model; it assumes an open gap.',
        'Treat speed and gauge-control advice with caution at this gauge.'),
    'DOUBLED_FINAL_PASS_NOT_MODELLED': (
        'The thinnest pass is rolled doubled (two sheets), but the tool models one sheet.',
        'Read the thinnest pass as an approximation.'),
    'EXIT_GAUGE_BELOW_20_UM_EXTENDED_MATTRESS_DOMAIN': (
        'The exit gauge is below 20 µm, outside the range where the foil roll-gap model was '
        'probed; its numbers are unvalidated.', 'Read the roll-gap numbers as rough.'),
    'REDUCTION_ABOVE_50_PERCENT_EXTENDED_BITE_DOMAIN': (
        'The pass reduces the gauge by more than half, outside the reviewed range of the '
        'roll-gap model.', 'Read the roll-gap numbers as rough.'),
    'EXIT_GAUGE_BELOW_BITE_MODEL_FLOOR': (
        'The exit gauge is below 8 µm, where no roll-gap model runs.',
        'Supply roll-gap values from a plant foil model, or rely on the observations.'),
    'THIN_GAUGE_BELOW_REVIEWED_SLAB_DOMAIN': (
        'The pass is thinner than the range the sheet roll-gap model was reviewed for.',
        'Read the roll-gap numbers as rough.'),
    'CIRCULAR_FLATTENING_ASSUMED_NOT_VALIDATED': (
        'The sheet roll-gap model assumes the rolls flatten into a circle, which is not '
        'validated.', 'No action; it is a standing limit of the model.'),
    'HITCHCOCK_RATIO_BEYOND_REVIEWED_ENVELOPE': (
        'The rolls flatten more than the reviewed range of the sheet roll-gap model.',
        'Read the roll-gap numbers as rough.'),
    'CONTACT_END_ZONES_ADDED_TO_SPEC_EQUATIONS': (
        'The foil roll-gap model adds contact end zones to its published equations.',
        'No action.'),
    'FOUNDATION_MODULUS_FROM_MEMORY_FORMULA': (
        'A stiffness inside the foil roll-gap model comes from an unchecked formula.',
        'Read the roll-gap numbers as rough.'),
    'FORWARD_SLIP_LARGE_CONSTANT_FRICTION_NO_SLIP_ZONE_MODEL': (
        'The foil roll-gap model gives a large forward slip, as a model with one constant '
        'friction value does; mill trials found less.',
        'Do not use the forward slip; the roll-mark spacing uses zero slip when it is very '
        'large.'),
    'FORWARD_SLIP_UNKNOWN_ZERO_USED_IN_KINEMATICS': (
        'No roll-gap result: the forward slip is unknown and zero is used for roll-mark '
        'spacings.', 'Mark spacings tied to roll turns are slightly approximate.'),
    'FORWARD_SLIP_OUTSIDE_KINEMATICS_DOMAIN_ZERO_USED_IN_KINEMATICS': (
        'The forward slip is too large for the roll-mark spacings, so zero is used there.',
        'Mark spacings tied to roll turns are slightly approximate.'),
    'FORWARD_SLIP_HALF_OR_MORE_USED_IN_ROLL_SPEED': (
        'The forward slip of this pass is 0.5 or more, which is unusually large; the roll speed '
        'and the roll power are computed with it.',
        'Doubt the roll-gap result of this pass, and with it its roll speed and power.'),
    'MATERIAL_NOT_STATED_LITERATURE_PROPOSAL_SHOWN': (
        'Alloy and temper are a suggestion from the literature, not the plant\'s statement.',
        'Confirm the alloy and temper with the plant and mark them as stated.'),
    'LUDERS_STRAIN_NOT_SUPPLIED_ZERO_USED_IN_WINDOWS': (
        'No yield-point strain was given, so zero is used in the bending check.',
        'Give it if the strip is annealed and shows a yield plateau.'),
    'FLOW_STRESS_FROM_HARDENING_LAW': (
        'The flow stresses come from the hardening law, not from the values typed in.',
        'No action; check the hardening law if the results look odd.'),
    'MODEL_STEADY_THERMAL_STRIPES_PRESENT': (
        'The roll temperature model finds steady hot stripes on the work roll.',
        'Compare their positions with your bands in the strip picture.'),
    'OPERATING_POINT_LINEARLY_UNSTABLE': (
        'In the model the stand vibrates on its own at the operating speed (chatter).',
        'Check whether the mark spacing grows with speed.'),
    'CHATTER_NOT_RELIABLE_ABOVE_SPAN_WAVE_LIMIT': (
        'The model\'s chatter frequency is above the limit where its strip-span model holds, '
        'so the chatter result is not reliable here.', 'Do not lean on the chatter result.'),
    'OPERATING_SPEED_OUTSIDE_SCANNED_RANGE': (
        'The operating speed lies outside the speed range the chatter scan covers.',
        'Read the chatter speed margin with caution.'),
    'AGC_CHATTER_INTERACTION_DEPENDS_ON_LOOP_ROLL_OFF': (
        'The effect of gauge control on chatter depends on a simple control-loop model.',
        'No action; it is a standing limit.'),
    'SHAPEMETER_OPERATOR_APPLIED': (
        'The page shows what each zone of the shapemeter you described would show for the '
        'modelled bands: zone averages of a model, not a forecast of the screen.',
        'Compare with your shapemeter record; there is no flatness control in the model.'),
    'MODEL_BAND_BELOW_SHAPEMETER_THRESHOLD': (
        'A modelled band is narrower or weaker than a zone can show: the shapemeter would '
        'probably not show it.',
        'Look for it offline (sag test of a sample), not only on the shapemeter.'),
    'SHAPEMETER_DOES_NOT_COVER_STRIP': (
        'The shapemeter zones you described do not cover the whole strip width.',
        'Check the zone count, width and centre.'),
    'SHAPEMETER_NEIGHBOUR_SPREADING_APPLIED': (
        'Part of each zone reading is shared with its neighbours, as you set it.',
        'Set the spreading to zero unless your vendor states it.'),
    'ROLL_GROUND_PROFILE_SUPPLIED': (
        'The page puts the roll profile you gave through the same model as a heat stripe on '
        'the roll.', 'Check that it is a radius (not diameter) profile of the right roll.'),
    'ROLL_GROUND_PROFILE_BAND_ABOVE_THRESHOLD': (
        'The roll profile you gave would make a band above the reporting level.',
        'Compare the band positions with the marks on the strip.'),
    'FRICTION_STRIPE_SCREEN_APPLIED': (
        'The page shows how much a local difference in friction across the width would mark '
        'the strip, as a rough linear estimate; it does not change the scores.',
        'Read the compliance-only and the with-feedback rows together; neither is checked on '
        'a mill.'),
    'FRICTION_STRIPE_LINEAR_FEEDBACK_NOT_SATURATED': (
        'A friction stripe you gave would buckle the strip in the mill; the rough linear '
        'estimate then overstates it.', 'Read that stripe\'s number as an upper estimate.'),
    'STRIP_TEMPERATURE_TERM_SUPPLIED_PROFILE': (
        'The strip temperature scan you gave is used to show flatness as measured hot and '
        'after cooling; the scan is your input, not worked out by the tool.',
        'Check where and when the scan was taken.'),
    'STRIP_EXPANSION_COEFFICIENT_FROM_MEMORY_DEFAULT': (
        'The heat expansion of aluminium is a textbook value, not checked against your alloy.',
        'Give the value from your alloy data if you have it.'),
    'STRIP_TEMPERATURE_SCAN_DOES_NOT_COVER_STRIP': (
        'The temperature scan does not reach the whole strip width; the end values are carried '
        'to the edges.', 'Scan the full strip width.'),
    'STRIP_TEMPERATURE_TERM_WITHOUT_MECHANICAL_PROFILE': (
        'There is no modelled flatness for this pass, so only the temperature part is shown.',
        'Read it as the temperature effect alone.'),
    'STRIP_TEMPERATURE_CHANGES_A_BAND_STATE': (
        'The strip temperature changes whether a band shows in the mill or after release.',
        'Compare the hot reading with a cold sample of the same coil.'),
    'SHAPEMETER_TEMPERATURE_COMPENSATED': (
        'Your shapemeter corrects for strip temperature, so it would show the flatness without '
        'the temperature part.', 'No action.'),
    'GAUGE_TRANSFER_APPLIED': (
        'The page shows about how much of each mark the thickness gauge you described keeps '
        '(spot size and response time only).',
        'Real gauges have other filters; use it as a guide.'),
    'GAUGE_KEEPS_LESS_THAN_HALF_OF_OBSERVED_MARK': (
        'The thickness gauge keeps less than half of at least one mark spacing you saw.',
        'A small gauge reading does not mean a small mark; measure the strip itself.'),
    'GAUGE_NOT_DETECTED_BUT_MARK_NOT_RESOLVABLE': (
        'You saw no gauge variation, but the gauge could not show these marks anyway, so that '
        'answer tells little; the scores were not changed.',
        'Measure the strip thickness along a mark with a hand micrometer or offline gauge.'),
    'LENGTHWISE_MODEL_BAND_NOT_UNDER_GAUGE': (
        'None of the modelled lengthwise bands passes under the thickness gauge.',
        'Do not expect the gauge to show these bands.'),
    'MEASUREMENT_SECTION_FAILED': (
        'The shapemeter part of the page could not be worked out.',
        'Check the measurement inputs; the rest of the page is unaffected.'),
    'SPRAY_COEFFICIENT_BASIS_NOT_COMPARABLE': (
        'The spray cooling value is an average around the roll; the published value is an '
        'average over the sprayed patch of one cooling zone, so the two are not comparable.',
        'Do not read the spray comparison as agreement; a roll temperature scan or camber '
        'fixes the value for your mill.'),
    'FOOTPRINT_PROFILE_STAND_IN': (
        'Each nozzle cools more in the middle of its fan than at its edges; the shape used is a '
        'stand-in, because no measured fan profile is published.',
        'A print of the spray on the roll (pressure film) would give the real shape.'),
    'SPRAY_FLOW_EXPONENT_APPLIED': (
        'The cooling of a nozzle was taken to fall less than its flow (flow to a power below '
        'one), as published for water sprays and one oil simulation.',
        'No action; it changes only partly blocked nozzles.'),
    'FOOTPRINT_WIDER_THAN_VENDOR_PRACTICE': (
        'The fans overlap more than nozzle makers recommend (1.1 to 1.5 nozzle pitches); a '
        'blocked nozzle is smoothed more than on such a header.',
        'Enter the pattern width from the nozzle maker\'s table if you have it.'),
    'STRIP_EXIT_TEMPERATURE_AT_OR_ABOVE_OIL_FLASH_POINT': (
        'A modelled strip exit temperature reaches the flash point of the oil you gave.',
        'Check the real strip and coil temperature; the modelled value is an indicator.'),
    'OIL_TEMPERATURE_AT_OR_ABOVE_OIL_FLASH_POINT': (
        'An oil temperature you gave reaches the flash point of the oil.',
        'Check the oil temperature and the flash point you entered.'),
    'OIL_SUPPLY_TEMPERATURE_ABOVE_SITE_CAP': (
        'An oil temperature you gave reaches the site limit you gave.',
        'Check the oil supply temperature against your site limit.'),
    'HEAT_PARTITION_INPUTS_INCONSISTENT': (
        'Two inputs for how the roll-gap heat is shared disagree.',
        'Give only the strip share, or make both agree.'),
    'MODELLED_EXIT_TEMPERATURE_ABOVE_BATTERY_COIL_LIMIT': (
        'The modelled strip exit temperature is above a published battery-foil coil limit.',
        'Log the real coil temperature after the pass; exit temperature is not coil '
        'temperature.'),
    'DUPLICATE_BAND_POSITIONS_MERGED': (
        'Some band positions were closer than 1 mm and were merged into one band.',
        'Check the positions you entered.'),
    'FORCE_SENSITIVITY_DERIVED_NOT_FROM_SUPPLIED_BITE': (
        'Some sensitivities come from the tool\'s roll-gap model, not from the supplied values.',
        'Read the gauge-control numbers as rough.'),
    'CASE_PASS_OUTSIDE_PUBLISHED_PRODUCT_RANGE': (
        'A pass lies outside the published range for the chosen product.',
        'Check the pass values or the product; this never changes the shortlist.'),
    'FINAL_PASS_OUTSIDE_PUBLISHED_PRODUCT_RANGE': (
        'The final pass lies outside the published range for the chosen product.',
        'Check the pass values or the product; this never changes the shortlist.'),
    'CASE_STRENGTH_BELOW_STANDARD_MINIMUM_FOR_GAUGE': (
        'The strength entered is below the published minimum for this gauge.',
        'Check the alloy, temper and strength.'),
    'RIGID_BOUND_NOT_DEFINED_BUMP_REACHES_GAUGE': (
        'One comparison level of the flatness model is not defined because the roll bump '
        'reaches the gauge.', 'No action; the main result is unaffected.'),
    'COMPLIANCE_ONLY_LEVEL_NOT_DEFINED_CHANGE_REACHES_GAUGE': (
        'One comparison level of the flatness model is not defined for this soft strip.',
        'No action; the main result is unaffected.'),
    'HYPOTHESIS_EVALUATION_FAILED': (
        'One or more causes could not be evaluated and are shown as "cannot tell".',
        'Check the inputs those causes need (see "What could not be assessed").'),
    'NEXT_MEASUREMENTS_FAILED': ('The list of next checks could not be built.',
                                 'Use the "how to check" line of each cause instead.'),
    'STRIP_MAP_FAILED': ('The along-the-strip picture could not be built.',
                         'Use the shortlist and the engineering report.'),
    'SIGNATURES_SECTION_FAILED': ('The mark-spacing checks could not be computed.',
                                  'Check the roll and drive data.'),
    'SCREENS_SECTION_FAILED': ('The simple screens (spray coverage, oil film) could not be '
                               'computed.', 'Check the spray header and oil data.'),
    'THERMAL_CHECK_FAILED': ('The process-temperature check could not be computed.',
                             'Check the oil and temperature data.'),
    'MATERIAL_SELECTION_FAILED': ('The alloy and temper suggestion could not be built.',
                                  'Enter the alloy and temper yourself.'),
    'THERMAL_SENSITIVITY_PER_PASS_FAILED': (
        'The per-pass heat-share table could not be computed.', 'No action needed.'),
    'THERMAL_SENSITIVITY_FAILED': ('The heat-share sensitivity table could not be computed.',
                                   'No action needed.'),
    'BITE_DERIVATION_FAILED_CHATTER_NOT_ASSESSABLE': (
        'No roll-gap result, so the chatter checks could not be made.',
        'Check the pass inputs, or rely on the observations.'),
    'WIDTH_SECTION_PARTIAL_FAILURE': (
        'Part of the across-the-width model could not be computed.',
        'See "What could not be assessed".'),
    'WIDTH_SHAPE_CHAIN_NOT_ASSESSABLE_NO_BITE': (
        'Without a roll-gap result the strip-shape part of the width model is not assessed.',
        'Supply plant foil-model inputs, or rely on the observations.'),
    'WIDTH_THERMAL_NOT_ASSESSABLE_NO_BITE_HEAT': (
        'Without the roll-gap heat the roll temperature model could not run.',
        'Give the heat made in the roll gap per metre of width.'),
    'SUPPLIED_BITE_SENSITIVITIES_NOT_VERIFIED': (
        'The roll-gap values were supplied from outside and are not checked by the tool.',
        'Make sure they come from a trusted plant model.'),
    'BITE_RESPONSE_SUPPLIED': ('The roll-gap values were supplied from outside.', 'No action.'),
    'SHAPE_INPUTS_SUPPLIED': ('Strip-shape inputs were supplied from a plant model.',
                              'No action.'),
    'STEADY_STATE_NOT_CONVERGED': ('The roll temperature model did not fully settle.',
                                   'Run the detailed profile.'),
    'PLACEHOLDER_FRICTION_CLOSURE_NOT_FITTED': (
        'The friction-speed law is a placeholder and not fitted.',
        'Use only its trend with speed, not its values.'),
    'FRICTION_FROM_PLACEHOLDER_CLOSURE': (
        'The friction used comes from the placeholder law, not from your value.',
        'Prefer your own friction value.'),
    # SPEC23 package 1: mill limits and pass margins
    'MILL_LIMITS_CHECKED': (
        'The passes were checked against the mill limits you entered.',
        'Read the mill-limits table; a limit left empty was not checked.'),
    'MILL_LIMIT_EXCEEDED_IN_A_PASS': (
        'At least one pass needs more than a mill limit you entered allows.',
        'See which pass and which limit in the mill-limits table.'),
    'REEL_TENSION_BELOW_MINIMUM_IN_A_PASS': (
        'At least one pass asks a reel for less tension than it can hold steadily.',
        'Check the lowest steady tension of that reel for that pass.'),
    'MILL_LIMIT_NOT_MET_CASE_WIDE': (
        'A roll, strip or coil size of this case is outside a mill limit you entered.',
        'See the sizes table under the mill limits.'),
    'DRIVE_LOSSES_NOT_INCLUDED': (
        'The motor power was taken equal to the power at the rolls: drive losses are not '
        'included.',
        'Enter the drive efficiency if it is known.'),
    'COIL_MASS_DENSITY_FROM_MEMORY': (
        'The coil mass uses a typical aluminium density, not a value from your data.',
        'No action.'),
    'POWER_FROM_FOIL_BITE_WITH_LARGE_SLIP': (
        'The power of this foil pass comes from a roll-gap model that overstates the slip; read '
        'it as an upper estimate.',
        'Compare with a logged motor power if there is one.'),
    # SPEC23 package 3: the roll stack in the engine (beside the shape chain)
    'ROLL_STACK_COMPUTED': (
        'The bending of the rolls and their contact were worked out for the entered roll sizes, '
        'at both tension levels, beside the flatness model.',
        'Read the roll stack table; it changes no shortlist.'),
    'ROLL_KISS_IN_STACK_MODEL': (
        'In the roll stack model the work rolls touch each other outside the strip on this '
        'pass.',
        'Read the onset camber, bending and width in the roll stack table.'),
    'BENDING_FOR_FLAT_STRIP_OUTSIDE_BENDING_RANGE': (
        'The bending that would take out the slow overall shape lies outside the bending '
        'range.',
        'Check the bending range and the roll camber entered.'),
    'BENDING_SEARCH_RANGE_NOT_ENTERED': (
        'No bending range was entered; a wide default range was searched.',
        'Enter the bending range of the mill under the mill limits.'),
    'ROLL_STACK_NOT_CONVERGED': (
        'At least one roll stack calculation did not settle; its result is shown with its '
        'status.',
        'Read the roll stack values marked as not settled as rough.'),
    'ROLL_STACK_OUTSIDE_LINEAR_STRIP_LAW': (
        'The roll gap changes so much across the width that the strip law used by the roll '
        'stack is outside its range.',
        'Read the roll stack numbers as rough.'),
    'KISS_SET_CHANGED_WITHIN_STEP': (
        'Within a small step of load or bending, the length over which the work rolls touch '
        'changed; that value is an average over the step.',
        'No action.'),
    'STACK_NOT_CONVERGED': (
        'A roll stack calculation did not settle.',
        'Read that value as rough.'),
    'STACK_CONVERGED_WITH_DAMPED_STEPS': (
        'A roll stack calculation settled only with smaller steps.',
        'No action.'),
    'STACK_OUTSIDE_LINEAR_STRIP_LAW': (
        'In one roll stack state the gauge moves so far that the strip law is outside its '
        'range.',
        'Read that state as rough.'),
    'ROLL_KISS_ACTIVE': (
        'In one roll stack state the work rolls touch outside the strip.',
        'No action.'),
    # SPEC23 package 4: the roll stack's outputs in the flatness loop and the gauge section
    'BENDING_INFLUENCE_LINEARISED_AT_BASE_STATE': (
        'The flatness loop used the bender with its effect worked out at the present bending '
        'only; it is not updated as the bending moves.',
        'Read the bending the loop ends at as a first estimate.'),
    'KISS_CHANGES_WITHIN_BENDING_RANGE': (
        'Within the bending range the work rolls start or stop touching outside the strip, so '
        'the effect of the bender changes there.',
        'Read the loop\'s bending beyond that point as rough.'),
    'BENDING_RESULT_INDICATIVE_ROLL_CONTACT_CHANGED': (
        'The bending the flatness loop ends at is indicative: the rolls\' contact outside the '
        'strip changed along the way, and the bender\'s effect the loop used no longer holds '
        'there.',
        'Read the loop\'s bending and the slow overall shape it leaves as rough.'),
    'KISS_STIFFNESS_FROM_ROLL_STACK_REPORTED_BESIDE': (
        'A kiss stiffness from the roll stack is shown beside the gauge sensitivities; they '
        'still use the value entered or zero.',
        'Compare the two; enter a value only from the mill.'),
    # SPEC23 package 6
    'ENTRY_FLATNESS_POINTWISE_AT_KERNEL_LEVEL': (
        'The flatness of the incoming strip is carried into the second estimate of the roll '
        'stack in the simple published form; that estimate has no worked-out form for it.',
        'Read the incoming flatness result of that estimate as indicative.'),
    'ENTRY_TENSION_FEEDBACK_LEVEL_REPORTED': (
        'The roll stack is also shown with the strip tension on the entry side holding the '
        'strip down as well as the exit side, as a third result beside the other two.',
        'Read the three results as a range; none is chosen.'),
    'LATERAL_FLOW_FILTER_REPORTED': (
        'Beside the standard flatness, the page shows the band with sideways metal flow in the '
        'roll gap, from a published rule written for steel; with the strip tension included it '
        'changes a band little.',
        'Treat it as a check; the rule is not known for aluminium foil.'),
    'SPAN_SHORTER_THAN_DEVELOPMENT_LENGTH': (
        'A strip span between rolls is shorter than the length over which the stress across '
        'the width settles, so the second estimate of the tension effect may not hold there.',
        'Read the second estimate as indicative for this mill.'),
    # SPEC23 package 7
    'ROLL_STACK_FULL_LENGTH': (
        'The roll stack was worked out over the whole barrel length, because a tilt, a wedge '
        'of the incoming strip or a strip off the mill centre was entered.',
        'Read the two sides of the strip separately.'),
    'TILT_FOR_LEVEL_STRIP_OUTSIDE_TILT_RANGE': (
        'The tilt that would level the strip lies outside the tilt range searched.',
        'Check the tilt range of the mill and where the strip runs.'),
    'KISS_ON_ONE_SIDE_ONLY': (
        'In the roll stack model the work rolls touch on one side of the strip only.',
        'Check the tilt and where the strip runs on the barrel.'),
    # SPEC23 package 8
    'STRIP_EDGE_TIGHT_ABOVE_LIMIT': (
        'In the roll stack model the strip edge is tighter than the edge tension limit you '
        'entered.',
        'Check the edge heating or cooling and the roll shape at the strip edges.'),
    'STRIP_EDGE_SLACK_OUTSIDE_LINEAR_MODEL': (
        'At the strip edge the model\'s tension falls below zero; the edge would be slack, which '
        'this model cannot describe.',
        'Read the edge as loose; no edge tension is given.'),
    'STRIP_EDGE_TIGHT_OUTSIDE_LINEAR_MODEL': (
        'At the strip edge the model\'s tension reaches the flow stress of the pass; the edge '
        'would yield, which this model cannot describe.',
        'Read the edge as very tight; no edge tension is given. Check the roll shape and the '
        'edge drop at the strip edges.'),
    # SPEC23 package 9
    'SPRAY_ROWS_MODELLED': (
        'The spray header was entered with several rows per roll; each row cools with its own '
        'share of the flow.',
        'Check the rows, their shares and which rows the zone valves switch against the header '
        'drawing.'),
    'OIL_SUPPLY_FROM_THE_ROWS_THAT_STAY_ON': (
        'The oil that reaches a lane when a zone closes is taken from the spray rows you '
        'entered: the rows that stay on keep supplying it.',
        'The value with the oil held as before the switch (oil carried over on the roll) is '
        'still shown beside it.'),
    # SPEC23 package 10: two recipe rules (published limits, no model)
    'RECIPE_RULES_CHECKED': (
        'The coil temperature and the final gauge were checked against published limits: '
        'softening temperatures and pinhole limits of the product standards.',
        'Read the recipe rules table; these are published limits, not a prediction.'),
    'COIL_ABOVE_ELONGATION_DECAY_TEMPERATURE': (
        'The coil stays above 90 C, where published battery-foil elongation falls with time.',
        'Cool the coil faster or lower its temperature, and test elongation some days after '
        'rolling.'),
    'COIL_ABOVE_PUBLISHED_SOFTENING_ONSET': (
        'The coil temperature reaches a published softening temperature for this alloy.',
        'Treat it as a rough guide: the published values come from heating tests, not from a '
        'cooling coil.'),
    'FINAL_GAUGE_NOT_COVERED_BY_PINHOLE_TABLE': (
        'No published pinhole limit was found for this final gauge in at least one standard.',
        'Agree the pinhole limit with the customer; no limit is assumed.'),
    # SPEC27 packages 2 and 3: the recipe's pass search (a screening proposal, not a set-up),
    # then the set-up check of the proposed passes
    'RECIPE_PROPOSED': (
        'The tool proposed the passes from the stock gauge to the product gauge (to the gauge '
        'before doubling where the last pass is doubled) and checked them.',
        'Read the proposed passes and what binds each value; the set-up tables check the '
        'proposed passes, the route you entered is compared at the search\'s level only.'),
    'RECIPE_NOT_PROPOSED_NEEDS_INPUT': (
        'No passes were proposed: an input the search needs is not entered.',
        'Enter the inputs the recipe block names; nothing is assumed in their place.'),
    # SPEC24 package 4: the set-up check (a table of margins, not a verdict)
    'SET_UP_CHECKED': (
        'The set-up was checked against the product\'s published limits, pass by pass.',
        'Read the set-up table; each row is a screening margin, not a prediction.'),
    'SET_UP_OUTSIDE_A_LIMIT': (
        'On at least one pass a value is outside a published or entered limit.',
        'Look at the rows outside the limit first; check the value and the limit behind each.'),
    'SET_UP_DEPENDS_ON_UNKNOWN_ESTIMATE': (
        'On at least one pass the tool has two estimates and the limit lies between them.',
        'Which estimate holds has not been measured for this case; treat that row as open.'),
    'PASS_OUTSIDE_MODEL_RANGE_DOUBTFUL': (
        'On at least one pass the roll-gap model is outside its range, so that pass\'s values '
        'are doubtful.',
        'The rows of that pass are kept; read them as rough guides only.'),
    'PRODUCT_USUALLY_ROLLED_OUTSIDE_THE_TOOL_RANGE': (
        'This product is usually rolled on another kind of mill than one stand, or is a layered '
        'strip, which the tool does not model.',
        'The table is for the passes as entered; it does not cover the coupled or clad mill.'),
    'LAST_PASS_DOUBLED_NOT_CHECKED': (
        'The last pass is doubled; the tool checks the route up to the pass before it.',
        'The doubled pass and its marks are outside the tool.'),
    # SPEC25 package 2: along the coil (the coil timeline)
    'ALONG_COIL_CHECKED': (
        'The passes were followed along the coil: thread, ramps, run, slow-down and tail.',
        'Read the times and lengths as what follows from the speeds, ramps and coil sizes '
        'entered; nothing of the strip or the rolls is solved along them.'),
    # SPEC24 package 10: the flags of the set-up check's sensitivity run (its own block)
    'SENSITIVITY_STATE_FAILED': (
        'At least one re-solved state of the sensitivity run did not finish; the settings that '
        'needed it say so and give no number.',
        'Read the settings marked "a state did not finish" as open; the other settings stand.'),
    'LINK_TABLE_CONTRADICTED': (
        'A setting the tool lists as having no link to a value changed that value in the '
        're-solved states; that cell is shown with its number.',
        'Read that setting\'s numbers as the model gives them; the list of links needs a '
        'look by the tool\'s maintainers.'),
    'HEATERS_NOT_IN_HEAT_SHARE': (
        'Edge heaters are entered, and their heat is not in the computed heat share that the '
        'friction-law end of the sensitivity run uses.',
        'Read the strip temperature at that end without the heaters\' part.'),
    'FRICTION_LAW_END_NOT_FORMED': (
        'The second friction assumption of the sensitivity run could not be formed for this '
        'pass; speed, oil temperature and roughness are shown at the case\'s own friction only.',
        'Read those settings at the one end shown; the other end is missing, not zero.'),
    # SPEC29 packages 18 and 19: the flags the engine writes inside a result block (the floor
    # record, the friction pair, the doubled-pass estimate and its rules, the spray layout, the
    # published stack law, an entered anneal), moved from limitations.BLOCK_FLAG_REGISTER into
    # the app's table; the app shows each beside the block that carries it
    'GAUGE_FLOOR_COVERED_WITH_MARK': (
        'The last-pass gauge is in the band the tool covers with a mark: rolled by few producers '
        'or only at the limit, and no published check exists there.',
        'Read every number of that pass as an estimate outside what the tool was built for.'),
    'GAUGE_BELOW_FLOOR_REFUSED': (
        'The last-pass gauge is below the lowest gauge reported for its kind of last pass, so '
        'the tool computes nothing for it.',
        'Check the gauge per sheet and whether the last pass is rolled doubled.'),
    'LAST_PASS_KIND_NEEDED_BELOW_8_UM': (
        'Below 8 µm the lowest gauge the tool accepts depends on whether the last pass is rolled '
        'single or doubled, and that is not known.',
        'Answer "Is the thinnest pass rolled doubled?" under What are you rolling.'),
    'THIN_PASS_SECOND_FOIL_MODEL_FALLBACK': (
        'Below a 12 µm strip the roll gap of this pass comes from the second foil model (not '
        'checked against a mill), because the default foil model gave no result.',
        'Read its roll force as rough; where it is marked not credible it is shown and not '
        'used. Check the friction first.'),
    'ESTIMATE_ONE_STRIP_OF_TWICE_THE_GAUGE': (
        'The doubled pass is estimated as one strip of twice the gauge: an estimate shown beside '
        'the statement that the tool does not model two sheets in one roll gap.',
        'Use its numbers as rough guides only; nothing else in the result reads them.'),
    'DOUBLED_PASS_OUTSIDE_PUBLISHED_PRACTICE': (
        'A value of the doubled pass lies outside what published doubled passes use (reduction, '
        'speed, roll roughness, partner sheet or width): a mark, not a block.',
        'Look at the rule rows of the doubled pass and the value each one names.'),
    'ANNEAL_DROP_BELOW_THE_LAWS_INITIAL_FLOW_STRESS': (
        'A partial anneal you entered lowers the flow stress to or below the hardening law\'s '
        'starting value, so the strain starts again from zero after it.',
        'Check the fraction the anneal lowers the flow stress by.'),
    'SPRAY_LAYOUT_ENTERED': (
        'The spray nozzles were entered by their positions or by blocks of spacing: the cooling '
        'follows the real nozzle positions.', 'No action.'),
    'SPRAY_LAYOUT_SPACING_EVIDENCE_FROM_POSITIONS': (
        'The nozzles are not all the same distance apart: a band gap is compared with the '
        'distance between the real nozzles nearest its two ends, not with one spacing.',
        'No action; it explains how the band gaps were compared.'),
    'RADIAL_STACK_LAW_PUBLISHED_ONE_GAUGE': (
        'The coil stack follows the one published stack law for wound aluminium foil (13 µm '
        'oily foil, measured from 0.4 to 3.8 MPa): one measurement, one gauge.',
        'A press test on a stack of your own foil replaces it.'),
    'RADIAL_STACK_LAW_OUTSIDE_MEASURED_PRESSURES': (
        'The coil reaches pressures outside the 0.4 to 3.8 MPa at which the published stack '
        'law was measured.', 'Read the winding result as an extrapolation at those laps.'),
    'RADIAL_STACK_LAW_OTHER_GAUGE': (
        'The strip gauge is outside 9 to 20 µm; the published stack law was measured on 13 µm '
        'foil only.', 'Read the winding result as an extrapolation to this gauge.'),
}
FLAG_FALLBACK = 'no plain description yet'

GLOSSARY = {
    # SPEC29 package 18: thin gauges and the doubled pass
    'single sheet': 'One sheet of foil in the roll gap: both sides touch a work roll and come '
                    'out bright.',
    # SPEC29 package 18: the entry of SPEC24 ("the tool models one sheet and does not check it")
    # said what the tool does today: not checked, estimated as one strip of twice the gauge
    'doubled pass': 'A last pass rolled with two sheets in one roll gap; the sides that touch '
                    'each other come out matt. Gauges are given per sheet. The tool does not '
                    'check it: it shows it as an estimate, one strip of twice the gauge.',
    'one strip of twice the gauge': 'How the tool estimates a doubled pass: the two sheets as one '
                                    'strip of twice the gauge. An estimate; the tool does not '
                                    'model two sheets in one roll gap.',
    'printed records': 'Roll forces printed in patents, theses and papers for passes of a given '
                       'gauge, kept as a reference beside the tool\'s own numbers; no record '
                       'changes a number or a mark.',
    # SPEC27 package 7: the recipe
    'proposed pass': 'A pass the tool proposes from the stock gauge to the product gauge, within '
                     'the limits it knows of; checked like a pass you enter, not a set-up for a '
                     'mill.',
    'what binds': 'What stops a pass from taking more reduction, a value or a tension: a limit '
                  'of your mill, a published limit of the product or one of the tool\'s rules.',
    'no model': 'The tool has no model for this value in this state, so it gives none; the '
                'reason is with the value.',
    # SPEC26 package 3: the sheet roll-gap model named in the friction sentences
    'Hitchcock': 'The classic rule for how much the work roll flattens under the roll force; '
                 'the sheet roll-gap model uses it.',
    # SPEC25 package 9: along the coil
    'threading': 'Leading the strip head through the roll gap to the rewind reel, at a low speed.',
    'ramp': 'The change of the rolling speed from thread speed to the run speed, or back.',
    'tail-out': 'The end of the coil leaving the entry reel at the tail speed.',
    'heel': 'The wraps left on the entry spool at the end, not rolled.',
    'inertia compensation': 'The extra reel torque a drive adds to speed the coil up or slow it '
                            'down, so that the strip tension stays at its set value.',
    'bearing oil film': 'The oil film in the backup-roll bearings; it thickens with speed and '
                        'closes the roll gap a little.',
    'gear ratio': 'The motor speed over the reel speed; 1 for a motor on the reel shaft.',
    'friction end': 'One assumption on how friction changes with speed; the tool shows each one '
                    'separately, never as a range.',
    'bender range': 'The lowest and highest roll bending the mill can apply.',
    'control zone': 'The nozzles one spray valve switches together.',
    'dwell time': 'The shortest time a spray valve stays on or off once switched.',
    'valve dead band': 'A flatness error small enough that the control leaves the valves alone.',
    'step test': 'A plant test: one spray zone is closed for a while and the flatness reading '
                 'is recorded to see how fast it responds.',
    'inlet weight': 'How much of the roll temperature the oil has when it enters the roll gap '
                    '(0 = strip temperature, 1 = roll temperature).',
    'wound-in tension': 'The tension a lap keeps once it is wound into the coil.',
    'stack stiffness': 'How hard a stack of foil laps is to press together; only a press test '
                       'of your foil gives it.',
    'compaction factor': 'How much of a thicker lane the coil packs into extra stretch of that '
                         'lane (the standard coil check uses 0.5).',
    'ironing roll': 'A roll pressed onto the coil while it is wound, to push air out.',
    'run-out': 'How far a coil surface moves in and out once per turn.',
    'tension trim': 'The small change of the entry tension a gauge control uses to correct the '
                    'gauge.',
    'wave height': 'The height of the waves a band would make, of the order of an upper '
                   'estimate.',
    'transfer level': 'How much of a roll stripe reaches the strip as a band; the estimates differ '
                      'with how strongly strip tension hides the stripe.',
    'span': 'The free length of strip between the roll gap and the next roll.',
    'flatness roll zone': 'One measuring section of a flatness (shapemeter) roll across the '
                          'strip; it shows the average flatness over its width.',
    'film ratio': 'Oil film thickness divided by the combined roughness of roll and strip: below '
                  'about 1 the surfaces touch through the oil.',
    'heat share': 'The part of the heat made in the roll gap that stays in the strip; the rest '
                  'goes into the rolls.',
    'half-space model': 'A more detailed foil roll-gap model that treats roll and strip surfaces '
                        'as elastic bodies; a reduced form of a published model.',
    'standard foil model': 'The foil roll-gap model the tool uses by default where the sheet '
                           'model stops (a simplified elastic foundation).',
    'exit-tension feedback': 'The way a longer strip fibre loses tension after the roll gap and '
                             'so is rolled less; it limits how strong a band gets.',
    'compliance': 'How much roll and strip give way under a local load.',
    'flow stress': 'The stress at which the metal deforms plastically; it rises with work '
                   'hardening and speed and falls with temperature.',
    'contact friction': 'The friction where roll and strip touch metal to metal, without oil '
                        'between them.',
    'shapemeter': 'A flatness measuring roll after the mill; it shows the tension across the '
                  'strip zone by zone.',
    'thermal camber': 'The roll diameter profile caused by the roll being hotter in some places.',
    'roll gap': 'Where the work rolls squeeze the strip.',
    'chatter': 'A vibration of the roll stack that prints marks across the strip.',
    'onset': 'The point where something starts to happen, for example the stripe height at '
             'which a band starts to buckle.',
    'closed gap': 'At foil gauge the work rolls may touch each other beside the strip; the '
                  'shortlist assumes an open gap, and only the roll model of your roll drawings '
                  'shows the touching, beside it.',
    'I-unit': 'A flatness unit: 1 I-unit is a length difference of 10 µm per metre between '
              'fibres of the strip.',
    'latent band': 'A band that is flat under strip tension and only buckles once the tension '
                   'is released.',
    'barrel coordinate': 'Position along the roll face, 0 at the start of the coolant header.',
    # SPEC23 package 11
    'roll kiss': 'The work rolls touching each other beside the strip, where the strip no longer '
                 'keeps them apart (at foil gauge).',
    'bending': 'Work-roll bending: cylinders push the work-roll ends apart (positive) or together '
               '(negative) to change the gauge across the width.',
    'tilt': 'One side of the roll gap set more open than the other (the two screw positions '
            'differ).',
    'crown': 'How much thicker the strip, or a roll, is in the middle than near the edge.',
    'edge drop': 'How much thinner the strip gets close to its edge (here: 115 mm minus 15 mm from '
                 'the edge).',
    'screw load': 'The total force the screws or hydraulic cylinders put on the roll stack.',
    'pinhole grade': 'The quality class of a foil standard (its pinhole class): a stricter grade '
                     'allows fewer pinholes per square metre.',
    'pointwise level': 'The roll model with strip tension acting at each place across the width '
                       'on its own: the form of the published mill models.',
    'kernel level': 'The roll model with strip tension spreading sideways across the width: this '
                    'tool\'s second estimate.',
    'heredity': 'How much of the crown of the incoming strip the rolled strip keeps.',
    'data sheet': 'The mill maker\'s list of what the mill can do (largest force, speeds, reel '
                  'tensions, roll and strip sizes).',
    'forward slip': 'How much faster the strip leaves the roll gap than the roll surface turns.',
    # SPEC24 package 10: the set-up check
    'margin': 'The room left between a value and its limit (or how far the value is past it), '
              'in the limit\'s unit or as a share of the limit.',
    'tolerance class': 'One line of a product standard\'s thickness tolerances, for a range of '
                       'gauges or widths (for example "ultra-high precision").',
    'judged by weight': 'A thickness tolerance checked by weighing a piece of known size, so '
                        'it applies to the mean gauge over the piece, not to every spot.',
    'screening model': 'A simplified model that ranks and compares quickly; its numbers are '
                       'not plant measurements and are not a verdict.',
}


# ============================================================================= summary helpers
FORBIDDEN = ('the cause', 'diagnosis', 'confirmed', 'accuracy', 'probability', 'confidence')
_REWRITE = (('diagnoses', 'screenings'), ('diagnosis', 'screening'),
            ('confirmed', 'checked'), ('probability', 'likelihood'),
            ('confidence', 'certainty'), ('accuracy', 'exactness'), ('the cause', 'a cause'))


# a source id ("BF-S2", "PQF-TZZB1203", "P3 section 1.6"); inside square brackets also the
# short ids ("S27"), which outside them could be a pass code
_SID = r'(?:[A-Z]{1,4}\d*-[A-Z]{0,6}\d+[a-z]?|P\d+ section [\d.]+)'
_SID_LIST = _SID + r'(?:,\s*' + _SID + r')*'
_SID_BRACKET = r'(?:' + _SID + r'|S\d{1,3}|P\d+)'
_TAG = r'(full_text|excerpt|abstract_or_snippet|vendor_or_trade_page|memory_unverified|' \
       r'from memory|computed|entered|FT|EX|AB|VP|CIT|SN|LP|F|V|D|M)\b'
_BRACKET = re.compile(r'\s*\[([^\[\]]*)\]')


def _bracket(m):
    """A bracketed source list: left out; a read status in it kept in words."""
    parts = [x.strip() for x in re.split(r'[,;]', m.group(1))]
    tag = r'(?:FT|EX|AB|VP|CIT|SN|LP|F|V|D|M)'
    # a source id with its read tag before or after it ("[V S3, S4]", "[P3 section 1.6 VP]")
    if not any(re.fullmatch(f'(?:{tag} )?' + _SID_BRACKET + f'(?: {tag})?', x) for x in parts):
        return m.group(0)
    tags = [_read_words(w) for x in parts for w in ([x] + x.split())]
    tags = [t for t in dict.fromkeys(tags) if t]
    return f' ({", ".join(tags)})' if tags else ''


def plain_sources(text):
    """App text without internal source keys ("BF-S2", "PQF-TZZB1203", "[PT-T1, PT-T2]") and
    read tags ("read as EX"): the provenance stays, in plain words ("from an excerpt"). The
    written report keeps the ids in its reference lists, the JSON in its fields."""
    if not isinstance(text, str) or not text:
        return text
    t = _BRACKET.sub(_bracket, text)
    t = re.sub(r'\(\s*' + _SID_LIST + r',?\s*read as ' + _TAG + r'\)',
               lambda m: f'({_read_words(m.group(1))})' if _read_words(m.group(1)) else '', t)
    t = re.sub(r'Sources?:\s*' + _SID_LIST + r',?\s*read as ' + _TAG,
               lambda m: _read_words(m.group(1))[:1].upper() + _read_words(m.group(1))[1:], t)
    t = re.sub(_SID_LIST + r',?\s*read as ' + _TAG, lambda m: _read_words(m.group(1)), t)
    t = re.sub(r'([;,]\s*)?read as ' + _TAG,
               lambda m: ((m.group(1) or ' ').rstrip() + ' ' if _read_words(m.group(2)) != 'as entered'
                          else '') + ('' if _read_words(m.group(2)) == 'as entered'
                                      else _read_words(m.group(2))), t)
    t = re.sub(r'\.?\s*Sources?: ' + _SID_LIST + r'(?=[.;,)]|$)', '', t)
    t = re.sub(r'[;,]\s*' + _SID_LIST + r'(?=\s*[).;]|\s*$)', '', t)
    t = re.sub(r'\(\s*' + _SID_LIST + r'\s*\)', '', t)
    t = re.sub(r'\s+([.;,)])', r'\1', t)
    t = re.sub(r'\(\s*\)', '', t)
    t = re.sub(r'[ \t]{2,}', ' ', t)
    return t.strip() if text.strip() == text else t


def clean(text):
    """Plain wording rules applied to text taken from the engine (words only)."""
    if not isinstance(text, str):
        return text
    out = text
    for a, b in _REWRITE:
        out = re.sub(r'\b' + re.escape(a) + r'\b', b, out, flags=re.IGNORECASE)
    return plain_sources(out)


# engine tokens -> plain words (states, laws, statuses that appear inside evidence texts)
STATE_WORDS = {
    'MANIFEST_BUCKLE': 'buckled in the mill', 'LATENT_UNDER_TENSION': 'hidden under mill tension',
    'MANIFEST_AFTER_TENSION_RELEASE': 'visible after tension release',
    'FLAT_AFTER_TENSION_RELEASE': 'flat after tension release',
    'FIXED_FREQUENCY': 'fixed frequency (spacing grows with speed)',
    'SPEED_INDEPENDENT_PITCH': 'spacing that stays the same at any speed',
    'NO_GAPS_MATCH': 'no gaps match', 'SOME_GAPS_MATCH': 'some gaps match',
    'ALL_GAPS_MATCH': 'all gaps match', 'ELASTIC_NO_YIELD': 'bends without yielding',
    'NOT_SUSCEPTIBLE_COLD_WORKED': 'not susceptible (cold worked)',
    'RIDGE_YIELDS_STRIP': 'the ridge stretches the strip beyond yield',
    'TROUGHS_EXPECTED': 'troughs expected',
    'LATERAL_STRESS_UNKNOWN_THRESHOLDS_ONLY': 'sideways stress unknown, thresholds only',
    'NOT_RELIABLE_ABOVE_SPAN_WAVE_LIMIT': 'not reliable above the span wave limit',
    'NOT_ASSESSABLE': 'not assessable', 'BELOW_TROUGH_THRESHOLD': 'below the trough threshold',
    'IN_YIELD_POINT_WINDOW': 'inside the yield-point bending range',
    'in_mill_manifest': 'buckled in the mill',
    'manifest_after_tension_release': 'visible after tension release'}
TOKEN_WORDS = {'u_op': 'the operating speed', 'u_crit': 'the critical speed',
               'D_b': 'backup-roll diameter', 'D_w': 'work-roll diameter',
               'D_exit_coil': 'exit coil diameter', 'D_entry_coil': 'entry coil diameter',
               'f_obs': 'observed frequency', 'entry_span': 'entry span',
               'exit_span': 'exit span', 'entry_coil': 'entry coil', 'exit_coil': 'exit coil',
               'deflector_roll': 'deflector roll', 'bpfi': 'inner-race defect',
               'bpfo': 'outer-race defect', 'bsf': 'rolling-element defect', 'ftf': 'cage'}
def _choice_words(qs):
    out, clash = {}, set()
    for q in qs:
        for v, lab in list(q.choices) + [c for f in q.fields for c in f.choices]:
            if not isinstance(v, str):
                continue
            lab = lab[0].lower() + lab[1:]
            if v in out and out[v] != lab:
                clash.add(v)
            out.setdefault(v, lab)
    return {k: v for k, v in out.items() if k not in clash}


CHOICE_WORDS = _choice_words(QUESTIONS)      # values with one meaning across the form
_LEAF_WORDS = {q.key.rsplit('.', 1)[-1]: q.wording.rstrip('?').lower() for q in QUESTIONS}
_SNAKE = re.compile(r'\b[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+\b')
_UNIT_SUFFIX = re.compile(r'_(m|pa|n|m_s|hz|rad|kg|n_m|k|s|w_m|w_m2k|per_k|per_pa)$')


# A complete number: sign, digits, decimal part, exponent in either case. Matched whole, never
# in part: not inside a longer token, not as the tail of another number.
_NUM = r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?'
# "<number> m" or "<number>-<number> m" with a bare metre: not m/s, m/min, m2, m^2, mm, MPa
# (upper case), mN, ... and not followed by a digit or letter.
_M_RE = re.compile(r'(?<![\w.])(' + _NUM + r')(?:\s*-\s*(' + _NUM + r'))?\s?m(?![\w/²³^·*])')
MM_MAX_M = 20.0          # a length of 20 m or more stays in metres (spans, coil lengths)
MM_MIN_MM = 1e-3         # below 0.001 mm the original text is left untouched (no exponent shown)
MM_MAX_SIG = 6           # at most six significant figures (repr-formatted engine numbers)


def _sig_digits(token):
    """Significant digits written in a number token (exponent and sign ignored)."""
    mant = re.split(r'[eE]', token.lstrip('+-'))[0]
    digits = mant.replace('.', '').lstrip('0')
    if not digits:
        return 1
    if '.' not in mant:
        digits = digits.rstrip('0') or digits[:1]
    return max(1, len(digits))


def _fixed(x, sig):
    """x with ``sig`` significant figures in plain fixed notation (no exponent), trailing
    zeros after the decimal point removed."""
    if x == 0:
        return '0'
    d = sig - 1 - math.floor(math.log10(abs(x)))
    if d <= 0:
        return f'{round(x, d):.0f}'
    text = f'{x:.{d}f}'
    return text.rstrip('0').rstrip('.') if '.' in text else text


def _mm_of(token):
    """A metre token as millimetres, or None when it must stay as written."""
    try:
        v = float(token)
    except ValueError:
        return None
    if not math.isfinite(v) or abs(v) >= MM_MAX_M:
        return None
    x = v * 1000.0
    if x != 0 and abs(x) < MM_MIN_MM:
        return None
    return _fixed(x, min(_sig_digits(token), MM_MAX_SIG))


def _to_mm(m):
    """'0.667 m' -> '667 mm', '5e-05 m' -> '0.05 mm', '0.1-3 m' -> '100-3000 mm': lengths in
    millimetres on screen. Left unchanged when a value cannot be read, is 20 m or more, or is
    below 0.001 mm, or when the number continues a token before it ('x-0.5 m')."""
    a, b = m.group(1), m.group(2)
    start = m.start(1)
    text = m.string
    if a[0] not in '+-' and start >= 2 and text[start - 1] in '+-' and text[start - 2].isalnum():
        return m.group(0)
    ma = _mm_of(a)
    mb = _mm_of(b) if b else None
    if ma is None or (b and mb is None):
        return m.group(0)
    return ma + ('-' + mb if b else '') + ' mm'


def _token(tok, choice_words=None):
    if choice_words and tok in choice_words:
        return choice_words[tok]
    if tok in STATE_WORDS:
        return STATE_WORDS[tok]
    if tok in TOKEN_WORDS:
        return TOKEN_WORDS[tok]
    if tok in CHOICE_WORDS:
        return CHOICE_WORDS[tok]
    if tok in _LEAF_WORDS:
        return _LEAF_WORDS[tok]
    if tok.isupper() or tok.upper() == tok:
        return tok.replace('_', ' ').lower()
    return _UNIT_SUFFIX.sub('', tok).replace('_', ' ')


# SPEC30 packages 9 and 10: the roll a mark rule used, as the engine names it in a criterion or
# an observation ("(the bottom backup roll, D 0.72 m)"), and the catalogue ids of a backup-roll
# pair that differs (ids ending in ':top' and ':bottom')
_ROLL_NAMED = re.compile(r'\s*\(the (top|bottom) (backup|work) roll, D ([0-9]+(?:\.[0-9]*)?'
                         r'(?:[eE][+-]?[0-9]+)?) m\)')
_PAIR_ID = re.compile(r'\b(?:(backup_roll)_([12])x|bearing:([^:\s]+):([0-9]*x?)_?([a-z]+)|'
                      r'grinder_marks:([a-z_]+):(\d+)):(top|bottom)\b')
# the mark rule's expectation ("within 3 % for one n in 1..8 or grinder marks [], the same n for
# every pitch"): never the empty brackets; entered grinder mark counts named in words
_MARK_COUNT_RULE = re.compile(r'within 3 % for one n in 1\.\.8 or grinder marks \[([^\]]*)\], '
                              r'the same n for every pitch')


def _mark_count_words(m):
    counts = [x.strip() for x in m.group(1).split(',') if x.strip()]
    entered = (f' or the grinder marks you entered ({_and_words(counts)} per turn)'
               if counts else '')
    return ('within 3 % for one whole number of marks per turn from 1 to 8' + entered
            + ', the same number for every spacing')


ROLL_VERDICT_WORDS = {'SUPPORTS': 'fits', 'CONTRADICTS': 'does not fit',
                      'NEUTRAL': 'neither for nor against', 'NOT_OBSERVED': 'not looked at'}


def roll_words(position, kind, diameter_m):
    """'the bottom backup roll, 720 mm' (SPEC30 package 10)."""
    return f'the {position} {kind} roll, {diameter_m * 1e3:.4g} mm'


def source_id_words(source_id):
    """A frequency-catalogue id of a backup-roll pair that differs in words (SPEC30 package 10):
    'backup_roll_1x:top' -> 'top backup roll 1x rotation', 'bearing:BUR:bpfo:bottom' -> 'bearing
    BUR outer-race defect (bottom backup roll)', 'grinder_marks:backup_roll:0:top' -> 'grinder
    marks 1 (top backup roll)'. Other text is returned unchanged."""
    return _source_ids(source_id)


def _source_ids(text):
    def one(m):
        side = m.group(8)
        if m.group(1):
            return f'{side} backup roll {m.group(2)}x rotation'
        if m.group(3):
            what = ' '.join(x for x in (m.group(4), TOKEN_WORDS.get(m.group(5), m.group(5)))
                            if x)
            return f'bearing {m.group(3)} {what} ({side} backup roll)'
        return f'grinder marks {int(m.group(7)) + 1} ({side} backup roll)'
    return _PAIR_ID.sub(one, text) if isinstance(text, str) else text


def _roll_used(criterion, prediction):
    """(the criterion without the roll it names, the roll's words, the per-roll words) of a mark
    rule's evidence (SPEC30 package 10); (criterion, None, None) when it names no roll."""
    m = _ROLL_NAMED.search(criterion)
    if not m:
        return criterion, None, None
    used = roll_words(m.group(1), m.group(2), float(m.group(3)))
    rows = (prediction or {}).get('per_roll') if isinstance(prediction, dict) else None
    per = None
    if isinstance(rows, list) and rows:
        parts = []
        for r in rows:
            mm = r.get('worst_relative_mismatch')
            parts.append(roll_words(r.get('roll'), m.group(2), r.get('diameter_m'))
                         + f', {ROLL_VERDICT_WORDS.get(r.get("verdict"), "is counted")}'
                         + (f' (mismatch {mm * 100:.2f} %)' if isinstance(mm, (int, float))
                            else ''))
        per = (f'Each {m.group(2)} roll was tested: ' + '; '.join(parts)
               + f'. The marks are judged on {used}.')
    return criterion[:m.start()] + criterion[m.end():], used, per


def words(text, question_ids=()):
    """Engine text in plain words: enum values, keys, statuses and formula symbols replaced,
    true / false as yes / no. Numbers are left exactly as the engine wrote them.
    ``question_ids``: questions whose answer words take precedence (e.g. 'both' of the faces
    question)."""
    if not isinstance(text, str):
        return text
    local = dict(CHOICE_WORDS, **_choice_words([QUESTION_BY_ID[q] for q in question_ids
                                                if q in QUESTION_BY_ID]))
    t = text.strip()
    if t in local:
        return local[t]
    t = _ROLL_NAMED.sub(lambda m: f' ({roll_words(m.group(1), m.group(2), float(m.group(3)))})',
                        t)
    t = _MARK_COUNT_RULE.sub(_mark_count_words, t)     # SPEC30 package 10
    t = _source_ids(t)                  # SPEC30 package 10: the catalogue ids of a roll pair
    t = re.sub(r'bearing:([^:\s]+):([0-9]*x?)_?([a-z]+)',
               lambda m: (f'bearing {m.group(1)} {m.group(2)} '
                          f'{TOKEN_WORDS.get(m.group(3), m.group(3))}'), t)
    t = re.sub(r'deflector_roll:(\d+)', lambda m: f'deflector roll {int(m.group(1)) + 1}', t)
    # issue 95: a roll the strip touches before the roll gap (from "Rolls the strip turns")
    t = re.sub(r'entry_roll:(\d+)', lambda m: f'entry-side roll {int(m.group(1)) + 1}', t)
    # the critical speed with and without the roll-gap damping heuristic ('u_crit(beta=0.5)',
    # 'u_crit(beta)', 'u_crit(0)'): plain words, never the raw '(beta)' token
    t = re.sub(r'\bu_crit\(beta=([^)]+)\)',
               r'the critical speed with roll-gap damping (fraction \1)', t)
    t = re.sub(r'\bu_crit\(beta\)', 'the critical speed with roll-gap damping', t)
    t = re.sub(r'\bu_crit\(0\)', 'the critical speed without roll-gap damping', t)
    t = _SNAKE.sub(lambda m: _token(m.group(0), local), t)
    # booleans only (a value after "=" or ":"), never the word in prose ("the true shape")
    t = re.sub(r'^(true|True)$|([=:(]\s*)(true|True)\b',
               lambda m: (m.group(2) or '') + 'yes', t)
    t = re.sub(r'^(false|False)$|([=:(]\s*)(false|False)\b',
               lambda m: (m.group(2) or '') + 'no', t)
    # SPEC30 package 10: an unanswered value the engine writes as "None" ("backup-roll
    # change: None") is never shown as that word
    t = re.sub(r'([:=(]\s*)None\b', r'\1not known', t)
    t = re.sub(r'\b(LATENT|latent)\b', 'hidden under tension', t)
    t = re.sub(r'\b(MANIFEST|manifest)\b', 'visible', t)
    t = re.sub(r'\b([A-Z]{4,})\b', lambda m: m.group(1).lower(), t)
    t = _M_RE.sub(_to_mm, t)
    t = t.replace('on the barrel coordinate', 'along the roll').replace(
        'barrel coordinate', 'position along the roll')
    for v, lab in local.items():
        if '_' not in v and len(v) > 2:
            t = re.sub(rf'^{re.escape(v)}(?=[;,]|$)', lambda m, lab=lab: lab, t)
    return clean(t)


VERDICT_WORDS = {('SUPPORTS', 'strong'): 'Matches', ('SUPPORTS', 'moderate'): 'Matches',
                 ('SUPPORTS', 'weak'): 'Partly matches',
                 ('CONTRADICTS', 'strong'): 'Does not match',
                 ('CONTRADICTS', 'moderate'): 'Does not match',
                 ('CONTRADICTS', 'weak'): 'Does not quite match'}
OTHER_VERDICT_WORDS = {'NEUTRAL': 'Neither for nor against', 'NOT_OBSERVED': 'Not looked at yet'}
SOURCE_WORDS = {'observation': 'You saw', 'model': 'The model computed',
                'input': 'From your mill values',
                'model not assessable': 'The model could not compute this',
                'model not credible': 'The model computed (not credible here)'}
RELEASE_CRITERIA = ('visible only after tension release vs steady model band',
                    'visible only after tension release vs event peak band')
LOOSE_CRITERIA = ('loose / buckle appearance vs MANIFEST steady model band',
                  'loose / buckle appearance vs MANIFEST event peak band')
MODEL_AT_POSITION = 'model band at an observed position above the reporting threshold'
EXPECT_SENTENCES = {
    RELEASE_CRITERIA[0]: 'If the bands show only after the coil is unwound, this cause expects '
                         'the model band to be hidden under tension in the mill and visible after '
                         'release; if they show in the mill, it expects a band that buckles in '
                         'the mill.',
    RELEASE_CRITERIA[1]: 'If the bands show only after the coil is unwound, this cause expects '
                         'the short-lived model band to be hidden under tension in the mill and '
                         'visible after release; if they show in the mill, it expects a band that '
                         'buckles in the mill.',
    LOOSE_CRITERIA[0]: 'This cause expects a loose, wavy band together with a model band that '
                       'buckles in the mill.',
    LOOSE_CRITERIA[1]: 'This cause expects a loose, wavy band together with a short-lived model '
                       'band that buckles in the mill.',
    MODEL_AT_POSITION: 'This cause expects the model to put a band (hidden under tension or '
                       'buckled) where you saw one.'}
RELEASE_SEEN = {'true': 'the bands show only after tension release (on the coil, at the slitter '
                        'or on the table)',
                'false': 'the bands are seen in the mill'}


def _sentence(text):
    text = str(text).strip().rstrip('.')
    return text[:1].upper() + text[1:] + '.' if text else ''


_POS_M = re.compile(r'(?<![\w.])(' + _NUM + r')(\s?m)(?![\w/²³^·*])')
# the engine's yes/no expectation with its reason: 'false (same place)'
_YES_NO_EXPECT = re.compile(r'^(true|false) \((.+)\)$', re.I)
# a spacing that matches the pitch: 'multiples [7]' (the gaps in pitches)
_MULTIPLES = re.compile(r'; multiples \[([\d, ]+)\]')


def _from_edge(text, edge_m):
    """Positions on the barrel (``'0.623 m'``) as metres from the strip edge, so that a
    sentence quotes a band in the origin the person entered it in and the drawing shows."""
    def one(m):
        try:
            return f'{round(float(m.group(1)) - edge_m, 9):.9g}{m.group(2)}'
        except ValueError:
            return m.group(0)
    return _POS_M.sub(one, text)


def _multiples_words(m):
    ks = [k.strip() for k in m.group(1).split(',') if k.strip()]
    if len(ks) == 1:
        return f'; the gap is {ks[0]} times the pitch'
    return f'; the gaps are {_and_words(ks)} times the pitch'


def evidence_sentences(e, qids=(), edge_m=None):
    """Plain sentences for one evidence item: a verdict, what the person saw, what the model
    computed (or which mill value was used) and what the cause expects. Built from the engine's
    own fields; numbers are kept, metres are shown as millimetres. ``edge_m``: the strip edge
    on the barrel (``strip_edge_m``); given, band positions are quoted from the strip edge, as
    the person entered them and as the drawing shows them."""
    basis = e.get('basis', 'observation')
    crit, obs, exp = e['criterion'], str(e['observed']), str(e['expected'])
    obs = _MULTIPLES.sub(_multiples_words, obs)
    seen, model = obs, None
    pos = re.match(r'observed (.+?) on (?:model|events) (.+?)(?: \((.+)\))?$', obs)
    edge = '' if edge_m is None else ' from the strip edge'
    if '; model ' in obs:
        seen, model = obs.split('; model ', 1)
    elif pos:
        at = (lambda t: t) if edge_m is None else (lambda t: _from_edge(t, edge_m))
        seen = 'bands at ' + at(pos.group(1)) + edge
        model = ('positions at ' + at(pos.group(2)) + edge
                 + (f' ({pos.group(3)})' if pos.group(3) else ''))
    if crit == MODEL_AT_POSITION or basis != 'observation':
        seen, model = None, obs
    seen_w = model_w = None
    if seen is not None:
        if crit in RELEASE_CRITERIA:
            seen_txt = RELEASE_SEEN.get(seen.strip().lower(), words(seen, qids))
        else:
            seen_txt = words(seen, qids)
        seen_w = 'You saw: ' + _sentence(seen_txt)
    if model is not None:
        label = SOURCE_WORDS.get(basis, 'The model computed') if basis != 'observation' \
            else 'The model computed'
        text = words(model, qids).replace(' / ', ' and ')
        parts = []
        for part in text.split(', '):          # one entry per state, not one per band
            if part not in parts or re.search(r'\d', part):
                parts.append(part)
        text = ', '.join(parts)
        if crit in LOOSE_CRITERIA:
            text = {'visible': 'a band that buckles in the mill',
                    'hidden under tension': 'a band hidden under tension in the mill'}.get(
                        text.strip(), text)
        text = re.sub(r'^(\d[\d.,]* mm): ', r'at \1, ', text)
        model_w = label + ': ' + _sentence(text)
    yn = _YES_NO_EXPECT.match(exp.strip())
    if crit in EXPECT_SENTENCES:
        expects = EXPECT_SENTENCES[crit]
    elif yn:
        # never the raw 'False (same place)': the answer this cause expects, and why
        expects = (f'This cause expects the answer "{"Yes" if yn.group(1).lower() == "true" else "No"}"'
                   f' ({words(yn.group(2), qids)}).')
    else:
        expects = 'This cause expects: ' + _sentence(words(exp, qids))
    verdict = VERDICT_WORDS.get((e['verdict'], e['weight'])) or \
        OTHER_VERDICT_WORDS.get(e['verdict'], 'Counted')
    out = {'verdict_words': verdict, 'seen_words': screen_signs(seen_w),
           'model_words': screen_signs(model_w), 'expects_words': screen_signs(expects)}
    # interface review A7: a partial answer the engine counts as a match says why, in words
    why = PARTIAL_MATCH_WHY.get((crit, obs.strip(), exp.strip()))
    if why and e['verdict'] == 'SUPPORTS':
        out['why_words'] = why
    return out


# (criterion, observed, expected) of an answer that differs from what the cause expects and is
# still counted as a match by the engine (band_width._choice mappings), with the reason
PARTIAL_MATCH_WHY = {
    ('continuity', 'both', 'continuous'):
        'Counted as a match: some of your bands are always there, as this cause expects.'}


def _evidence_item(e, edge_m=None, prediction=None):
    # SPEC30 package 10: a mark rule tested on each roll of a pair names the roll it used
    crit, used, per = _roll_used(e['criterion'], prediction)
    label, qids = CRITERIA.get(crit, (crit, []))
    if used:
        label = f'{label} ({used})'
    out = {'criterion': e['criterion'], 'label': words(label),
           'observed': e['observed'], 'expected': e['expected'],
           'observed_words': words(e['observed'], qids),
           'expected_words': words(e['expected'], qids),
           'verdict': e['verdict'], 'weight': e['weight'],
           'weight_words': WEIGHT_WORDS.get(e['weight'], ''),
           'basis': e.get('basis', 'observation'),
           'basis_words': BASIS_WORDS.get(e.get('basis', 'observation'), e.get('basis')),
           'questions': [q for q in qids if q in QUESTION_BY_ID]}
    out.update(evidence_sentences(e, qids, edge_m))
    if used:                        # SPEC30 package 10 (added keys, only with a roll named)
        out['roll_used'] = (prediction or {}).get('roll_used') if isinstance(
            prediction, dict) else None
        out['roll_used_words'] = used
        out['per_roll'] = [dict(r) for r in (prediction or {}).get('per_roll') or []] if (
            isinstance(prediction, dict)) else []
        out['per_roll_words'] = per
    return out


def _cause(h, edge_m=None):
    name, desc, picto = CAUSES[h['id']]
    ev = h['evidence']
    pred = h.get('model_prediction') if isinstance(h.get('model_prediction'), dict) else None
    nl = []
    seen = set()
    for e in ev:
        if e['verdict'] != 'NOT_OBSERVED':
            continue
        crit = _roll_used(e['criterion'], None)[0]          # SPEC30 package 10
        label, qids = CRITERIA.get(crit, (crit, []))
        qs = [q for q in qids if q in QUESTION_BY_ID]
        if label in seen:
            continue
        seen.add(label)
        nl.append({'criterion': e['criterion'], 'label': words(label), 'questions': qs,
                   'prompts': [QUESTION_BY_ID[q].wording for q in qs]})
    return {'id': h['id'], 'family': h['family'], 'family_words': FAMILY_WORDS[h['family']],
            'name': name, 'description': desc, 'pictogram': picto, 'rank': h.get('rank'),
            'score': h['score'], 'standing': h['standing'],
            'standing_words': STANDING_WORDS[h['standing']],
            'leading': h['standing'] == 'CONSISTENT_LEADING',
            'fits_because': [_evidence_item(e, edge_m, pred) for e in ev
                             if e['verdict'] == 'SUPPORTS'],
            'speaks_against': [_evidence_item(e, edge_m, pred) for e in ev
                               if e['verdict'] == 'CONTRADICTS'],
            'neutral': [_evidence_item(e, edge_m, pred) for e in ev
                        if e['verdict'] == 'NEUTRAL'],
            'not_looked_at': nl, 'how_to_check': words(h['confirming_test']),
            'levers': [clean(x) for x in h.get('levers', [])],
            'candidate_pitch': _candidate_pitch(h),
            # SPEC28 package 8: numeric sort keys (the score; the standing in the order of
            # STANDING_WORDS, best fit first; the questions not yet looked at)
            'sort': {'score': h['score'], 'standing': STANDING_ORDER.index(h['standing']),
                     'open_questions': len(nl)}}


def _join_names(names):
    if len(names) == 1:
        return names[0]
    return ', '.join(names[:-1]) + ' and ' + names[-1]


def _observed_family(result):
    fs = result.get('family_summary') or {}
    return fs.get('observed_family')


def _answered(obs, qid):
    q = QUESTION_BY_ID[qid]
    return not _empty(_get({'observation': obs}, q.key))


def _headline(result, causes, missing_first):
    leaders = [c for c in causes if c['leading']]
    tail = 'This is a shortlist from a screening model, not a finding.'
    if len(leaders) == 1:
        text = f'What you entered fits best with: {leaders[0]["name"]}. {tail}'
        kind = 'one_leader'
    elif len(leaders) > 1:
        text = (f'What you entered fits {_join_names([c["name"] for c in leaders])} equally '
                f'well: they tie for the lead. {tail}')
        kind = 'tie'
    else:
        fits = [c for c in causes if c['standing'] == 'CONSISTENT']
        text = 'Nothing stands out yet: no cause collects enough support from what you saw.'
        if fits:
            text += (' Causes that fit so far: '
                     + _join_names([c['name'] for c in fits[:3]]) + '.')
        text += (f' Answer more of the "ask first" questions ({missing_first} still unknown) '
                 'to narrow the shortlist.')
        kind = 'nothing_leads'
    if result.get('bite_error'):
        text += (' The roll-gap model could not compute the pass where the bands show, so the '
                 'parts of the screening that need it are missing (see "What could not be '
                 'assessed").')
    # interface review package 2 (A6): the screen shows the first sentence in bold and the rest
    # in normal weight; ``text`` stays whole for the report and the stored runs
    if kind == 'nothing_leads':
        lead, rest = 'Nothing stands out yet.', text[len('Nothing stands out yet: '):]
        rest = rest[:1].upper() + rest[1:]
    else:
        lead, sep, rest = text.partition('. ')
        lead = lead + '.' if sep else text
    return {'text': text, 'kind': kind, 'leaders': [c['id'] for c in leaders],
            'lead': lead, 'rest': rest.strip()}


TRUST_LEVELS = ('LOW', 'MODERATE', 'FAIR')
TRUST_RULE = (
    'Rule, not a statistic: start at FAIR and take the lowest of these caps. LOW if the inputs '
    'are synthetic, if any "ask first" mill value is left at the typical value or the mill '
    'values are not marked as your own, if fewer than half of the "ask first" observations '
    'are answered or no orientation is given, if nothing leads, if the roll-gap model could '
    'not compute the pass or its result is not credible, or if a part of the screening '
    'failed. MODERATE if 50-79 % of the '
    '"ask first" observations are answered, if causes tie for the lead or the leader is less '
    'than 3 points ahead of the next cause of the same kind, or if the experimental foil '
    'roll-gap model, an extended roll-gap range, closed-gap rolling or a literature alloy '
    'suggestion is involved. Never higher than FAIR: nothing in the tool has been compared '
    'with plant data.')
_CAP_MODERATE_FLAGS = {
    'EXPERIMENTAL_MATTRESS_FOIL_MODEL': 'The foil roll-gap model is experimental.',
    'EXIT_GAUGE_BELOW_20_UM_EXTENDED_MATTRESS_DOMAIN': 'The exit gauge is below the range the '
                                                      'foil roll-gap model was probed for.',
    'REDUCTION_ABOVE_50_PERCENT_EXTENDED_BITE_DOMAIN': 'The pass reduction is beyond the '
                                                      'reviewed roll-gap range.',
    'CLOSED_GAP_ROLLING_LIKELY_ROLL_KISSING_NOT_MODELLED': 'At this gauge the rolls may touch '
                                                          '(closed gap), which the shortlist '
                                                          'does not model.',
    'MATERIAL_NOT_STATED_LITERATURE_PROPOSAL_SHOWN': 'Alloy and temper are a literature '
                                                    'suggestion, not the plant\'s statement.'}


def _trust(result, causes, origins, own_mill, asked, answered):
    flags = set(result.get('flags') or [])
    caps = []

    def cap(level, reason):
        caps.append((level, reason))
    if 'SYNTHETIC_INPUTS' in flags:
        cap('LOW', 'The inputs are synthetic or typical values, not measured on your mill.')
    # SPEC26 3.2 and A3 (d): a friction backed out of a logged force counts as neither measured
    # nor left at the typical value; an estimated flow stress behind it is not the mill's own
    case_rows = [r for r in ((result.get('process') or {}).get('route_friction') or {}).get(
        'rows') or [] if isinstance(r, dict) and r.get('is_case_pass')]
    backed = any(r.get('friction_source') == 'backed_out_of_logged_force' for r in case_rows)
    if any(r.get('flow_stress_source') == 'estimated' for r in case_rows):
        cap('LOW', 'The flow stress behind the friction of the pass where the bands show is the '
                   'estimated figure (the finished strip\'s strength), not a value of your mill.')
    mill_first = [q for q in QUESTIONS if q.step == 'mill' and q.ask_first and q.origin_tracked
                  and q.key in origins
                  and not (backed and q.key == 'pass.friction_coefficient')]
    preset_mill = [q.wording for q in mill_first if origins.get(q.key) == 'preset']
    if preset_mill:
        cap('LOW', f'{len(preset_mill)} of the {len(mill_first)} key mill values are left at '
                   'the typical value: ' + ', '.join(preset_mill) + '.')
    elif not own_mill and 'SYNTHETIC_INPUTS' not in flags:
        cap('LOW', 'The mill values are not marked as your mill\'s real values.')
    if not asked:
        cap('LOW', 'No orientation of the marks is recorded, so the tool cannot tell which kind '
                   'of band to look at.')
    else:
        frac = len(answered) / len(asked)
        if frac < 0.5:
            cap('LOW', f'Only {len(answered)} of the {len(asked)} "ask first" observations are '
                       'answered.')
        elif frac < 0.8:
            cap('MODERATE', f'{len(answered)} of the {len(asked)} "ask first" observations are '
                            'answered.')
    leaders = [c for c in causes if c['leading']]
    if not leaders:
        cap('LOW', 'No cause leads the shortlist.')
    elif len(leaders) > 1:
        cap('MODERATE', f'{len(leaders)} causes tie for the lead.')
    else:
        fam = leaders[0]['family']
        rest = [c['score'] for c in causes if c['family'] == fam and not c['leading']]
        if rest:
            gap = leaders[0]['score'] - max(rest)
            if gap < 3:
                cap('MODERATE', f'The leader is only {gap} point{"s" if gap != 1 else ""} '
                                'ahead of the next cause of the same kind.')
    if result.get('bite_error'):
        cap('LOW', 'The roll-gap model could not compute the pass where the bands show, so the '
                   'model parts that need it are missing.')
    if 'CASE_BITE_FORCE_OUTSIDE_REPORTED_RANGE_MODEL_NOT_CREDIBLE' in flags:
        cap('LOW', 'The roll-gap result of this pass is not credible, so its model evidence is '
                   'left out.')
    failed = sorted(f for f in flags if f.endswith('_FAILED'))
    if failed:
        cap('LOW', 'A part of the screening could not be computed: '
            + ', '.join(FLAGS.get(f, (f,))[0] for f in failed))
    for f, reason in _CAP_MODERATE_FLAGS.items():
        if f in flags:
            cap('MODERATE', reason)
    level = 'FAIR'
    for lv, _ in caps:
        if TRUST_LEVELS.index(lv) < TRUST_LEVELS.index(level):
            level = lv
    return {'level': level, 'levels': list(TRUST_LEVELS),
            'step': TRUST_LEVELS.index(level) + 1,
            'reasons': [{'cap': lv, 'text': r} for lv, r in caps],
            'rule': TRUST_RULE,
            'status': STATUS,
            'status_words': 'Screening result, not compared with plant data.'}


# SPEC29 package 19: block flags no card of the app shows beside its block (the spray layout,
# the published stack law, an entered anneal); found anywhere in the result, they join the notes
# (the thin-gauge and doubled-pass flags are shown beside their blocks on the set-up result)
NOTE_BLOCK_FLAGS = ('SPRAY_LAYOUT_ENTERED', 'SPRAY_LAYOUT_SPACING_EVIDENCE_FROM_POSITIONS',
                    'RADIAL_STACK_LAW_PUBLISHED_ONE_GAUGE',
                    'RADIAL_STACK_LAW_OUTSIDE_MEASURED_PRESSURES', 'RADIAL_STACK_LAW_OTHER_GAUGE',
                    'ANNEAL_DROP_BELOW_THE_LAWS_INITIAL_FLOW_STRESS')


def _block_flags(result):
    found = []

    def walk(o):
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                if isinstance(v, str):
                    if v in NOTE_BLOCK_FLAGS and v not in found:
                        found.append(v)
                else:
                    walk(v)
    walk({k: v for k, v in result.items() if k not in ('inputs', 'flags')})
    return [f for f in NOTE_BLOCK_FLAGS if f in found]


def _flags_plain(result):
    out = []
    top = list(result.get('flags') or [])
    for f in top + [x for x in _block_flags(result) if x not in top]:
        if f in FLAGS:
            out.append({'flag': f, 'text': FLAGS[f][0], 'what_to_do': FLAGS[f][1],
                        'described': True})
        else:
            out.append({'flag': f, 'text': f'{f}: {FLAG_FALLBACK}.', 'what_to_do': '',
                        'described': False})
    return out


KIND_WORDS = {'steady_stripes': 'Hot stripe on the roll (model, steady)',
              'blocked_or_low_level_nozzles': 'Weak or blocked nozzle',
              'event_nozzles': 'Nozzle of a valve event',
              'event_stripe_peaks': 'Short-lived stripe (model, valve event)',
              'incoming_ridges': 'Ridge in the incoming strip',
              'two_tone': 'Edge of earlier narrower strip'}


def _good(sec):
    return isinstance(sec, dict) and sec.get('status') not in ('NOT_ASSESSABLE', 'FAILED',
                                                               'NOT_SUPPLIED')


def _strip_view(result):
    case = result['inputs']
    w = result.get('width')
    obs = case['observation']
    out = {'available': False, 'units': 'm (barrel coordinate, 0 at the header start)'}
    if case['observation'].get('orientation') not in (None, 'longitudinal'):
        out['note'] = 'Marks across the strip: see the along-the-strip picture.'
    ts = w.get('thermal_steady') if _good(w) else None
    pos = w.get('positions') if _good(w) else None
    if _good(ts):
        out.update(available=True, source='width model',
                   barrel_length_m=w['barrel_length_m'], strip_start_m=ts['strip_start_m'],
                   strip_end_m=ts['strip_end_m'],
                   nozzles=[{'index': i, 'number': i + 1, 'position_m': x, 'level': lv,
                             'state': ('blocked' if lv <= 0 else 'healthy' if lv >= 1
                                       else 'weak')}
                            for i, (x, lv) in enumerate(zip(ts['nozzle_positions_m'],
                                                            ts['nozzle_levels']))],
                   thermal_profile={'z_m': ts['z_m'],
                                    'local_deviation_m': ts['local_deviation_m'],
                                    'note': 'roll radius growth with the actual header minus '
                                            'a healthy header (hot stripes are bumps)'},
                   stripes=[{'centre_m': s['center_m'], 'start_m': s['start_m'],
                             'end_m': s['end_m'], 'peak_deviation_m': s['peak_deviation_m'],
                             'width_at_half_peak_m': s['width_at_half_peak_m'],
                             'sign': s['sign']} for s in ts.get('stripes') or []])
        sr = (case.get('width_model') or {}).get('spray_rows')
        if isinstance(sr, dict) and sr.get('rows'):
            # the page's drawing says how many rows its one line of nozzles holds
            out['spray_row_count'] = len(sr['rows'])
    elif _good(result.get('screens')) and case.get('coolant') is not None and (
            (result['screens'].get('spray_coverage') or {}).get('status')
            != 'NOT_ASSESSED_HEADER_OF_ROWS'):
        sc = result['screens']
        out.update(available=True, source='spray coverage screen (no width model)',
                   barrel_length_m=case['coolant']['barrel_length_m'],
                   risk_intervals=sc.get('band_risk_stripes'),
                   geometry_basis='inputs: strip centred on the coolant barrel (the engine '
                                  'convention, strip_edge_m)')
        out['strip_start_m'] = strip_edge_m(case)
        out['strip_end_m'] = out['strip_start_m'] + case['pass']['width_m']
    if isinstance(pos, dict):
        out['observed_positions_m'] = pos.get('observed_positions_m', [])
        out['tolerance_m'] = pos.get('tolerance_m')
        out['tolerance_basis'] = pos.get('tolerance_basis')
        out['predicted'] = [{'kind': k, 'label': KIND_WORDS.get(k, k), 'positions_m': v}
                            for k, v in (pos.get('predicted_positions_m') or {}).items()]
        out['matches'] = [{'kind': k, 'label': KIND_WORDS.get(k, k),
                           'status': m.get('status'),
                           'links': [{'observed_m': x['observed_position_m'],
                                      'predicted_m': x['nearest_predicted_position_m'],
                                      'distance_m': x['distance_m'], 'matched': x['matched']}
                                     for x in m.get('matches') or []]}
                          for k, m in (pos.get('position_matches') or {}).items()]
    else:
        out['observed_positions_m'] = list(obs.get('band_positions_across_width_m') or [])
        sc = result.get('screens') or {}
        out['tolerance_m'] = sc.get('band_position_tolerance_m')
        out['tolerance_basis'] = sc.get('band_position_tolerance_basis')
        out['predicted'], out['matches'] = [], []
    out['band_width_m'] = obs.get('band_width_m')
    return out


def _along_view(result, names):
    sm = result.get('strip_map') or {}
    obs = result['inputs']['observation']
    hid = sm.get('hypothesis_id')
    return {'available': bool(obs.get('pitch_observations')) or sm.get('predicted_pitch_m')
            is not None,
            'observed': [{'exit_speed_m_s': p['exit_speed_m_s'], 'pitch_m': p['pitch_m']}
                         for p in obs.get('pitch_observations') or []],
            'observed_pitch_m': sm.get('observed_pitch_m'),
            'observed_at_exit_speed_m_s': sm.get('observed_at_exit_speed_m_s'),
            'predicted_pitch_m': sm.get('predicted_pitch_m'),
            'predicted_basis': sm.get('predicted_pitch_basis'),
            'hypothesis_id': hid, 'hypothesis_name': names.get(hid),
            'strip_length_m': sm.get('strip_length_m'),
            'operating_speed_m_s': result['inputs']['pass']['exit_speed_m_s']}


CREDIBILITY_WORDS = {None: 'model result', 'FORCE_INSIDE_REPORTED_RANGE_UNVALIDATED':
                     'unvalidated (extended roll-gap range)', 'FORCE_OUTSIDE_REPORTED_RANGE':
                     'not credible (roll force outside the reported range)'}
GAUGE_QUANTITIES = (
    ('manifest_onset_stripe_height_m', 'Roll stripe height at which a band buckles in the '
     'mill', 'um', 'lower means a smaller roll stripe already shows a band'),
    ('released_onset_stripe_height_m', 'Roll stripe height at which a band shows after '
     'tension release', 'um', 'lower means a smaller roll stripe already shows a band'),
    ('critical_ridge_height_m', 'Ridge height in the incoming strip that the coil turns into a '
     'band', 'um', 'lower means a smaller ridge already matters'),
    ('trough_critical_lateral_stress_pa', 'Sideways stress at which troughs form in the span',
     'mpa', 'closer to zero means troughs form more easily'),
)


def _gauge_view(result):
    w = result.get('width')
    g = w.get('gauge_trend') if _good(w) else None
    if not isinstance(g, dict) or not g.get('rows'):
        return {'available': False}
    rows = sorted((r for r in g['rows'] if isinstance(r, dict)),
                  key=lambda r: -(r.get('exit_thickness_m') or 0))
    passes = []
    for r in rows:
        cred = r.get('bite_credibility')
        outside = bool(r.get('rejected_outside_model_range'))   # the bite ran, the shape not
        mark = ('outside the model\'s range' if outside else 'no roll-gap result'
                if 'rejected' in r else CREDIBILITY_WORDS.get(cred, cred))
        passes.append({'label': r.get('label'), 'pass_id': pass_id(r.get('label')),
                       'exit_thickness_m': r.get('exit_thickness_m'),
                       'entry_thickness_m': r.get('entry_thickness_m'),
                       'credibility': cred, 'credibility_words': mark,
                       'not_credible': cred == 'FORCE_OUTSIDE_REPORTED_RANGE',
                       'no_bite': 'rejected' in r and not outside,
                       'outside_model_range': outside,
                       'rejected': r.get('rejected'),
                       'values': {k: r.get(k) for k, *_ in GAUGE_QUANTITIES},
                       'released_limited': r.get('released_onset_limited_by_reporting_'
                                                 'threshold')})
    try:
        from . import band_report
        direction = band_report.gauge_direction(g)        # the report's own sentence
    except (ValueError, KeyError, TypeError, ArithmeticError, AttributeError):
        direction = None
    direction = _direction_in_um(direction, rows)
    return {'available': True, 'order': 'thickest to thinnest (thinnest on the right)',
            'quantities': [{'key': k, 'label': lab, 'unit': u, 'unit_label': unit_label(u),
                            'reading': rd} for k, lab, u, rd in GAUGE_QUANTITIES],
            'passes': passes, 'direction_text': words(direction),
            'engine_text': clean(g.get('text')), 'bite_free_text': clean(g.get('bite_free_text'))}


def _direction_in_um(direction, rows):
    """The report's direction sentence with its two end passes in one unit, µm, as the charts
    beside it (review round 2: "0.26 → 0.135 mm to 30 → 18 µm" mixed mm and µm in one range);
    the passes by their own gauges, found by label."""
    if not isinstance(direction, str):
        return direction
    um = {r.get('label'): f'{_f3(round(r["entry_thickness_m"] * 1e6, 6))} → '
                          f'{_f3(round(r["exit_thickness_m"] * 1e6, 6))} µm'
          for r in rows if _isnum(r.get('entry_thickness_m')) and _isnum(r.get('exit_thickness_m'))}
    head = 'Direction for this case (model stripe, thick to thin, '
    for a, wa in um.items():
        for b, wb in um.items():
            old = f'{head}{a} to {b})'
            if a != b and direction.startswith(old):
                return f'{head}{wa} to {wb})' + direction[len(old):]
    return direction


def _temperature_view(result):
    tc = result.get('thermal_check')
    if not isinstance(tc, dict) or not tc.get('strip_exit_temperatures'):
        return {'available': False}
    # the pass's gauges by its row index (0 the pass under study, i the schedule row i-1), so
    # that the chart names each pass by its exit gauge in one unit
    inp = result.get('inputs') or {}
    srcs = [inp.get('pass') or {}] + list(inp.get('schedule') or [])

    def src(r):
        i = r.get('row_index')
        return srcs[i] if isinstance(i, int) and 0 <= i < len(srcs) and isinstance(
            srcs[i], dict) else {}
    rows = [{'label': r.get('label'), 'pass_id': pass_id(r.get('label')),
             'value_c': r.get('value'), 'unit': r.get('unit'),
             'published_high_c': r.get('published_high'),
             'published_low_c': r.get('published_low'), 'verdict': r.get('verdict'),
             'is_final_pass': r.get('is_final_pass'), 'basis': clean(r.get('basis')),
             'entry_thickness_m': src(r).get('entry_thickness_m'),
             'exit_thickness_m': src(r).get('exit_thickness_m'),
             'pass_name': gauge_words(src(r).get('entry_thickness_m'),
                                      src(r).get('exit_thickness_m')) or r.get('label')}
            for r in tc['strip_exit_temperatures'] if r.get('value') is not None]
    return {'available': bool(rows), 'rows': rows, 'coil_limits_c': tc.get('coil_limits_c'),
            'battery_limits_apply': tc.get('battery_coil_limits_apply'),
            'caveat': 'A modelled strip exit temperature is not the coil temperature: the '
                      'published limits are for the coil. Read the bars as indicators.',
            'engine_texts': [clean(t) for t in tc.get('texts') or []]}


def _f3(x):
    return _fixed(x, 3)


def _mm_from(position_m, start_m):
    """A barrel position as mm from the strip edge for a sentence (binary noise dropped)."""
    return _f3(round((position_m - start_m) * 1000, 6))


def _zone_sentence(position_text, peak, reading, zone_width_mm, threshold):
    head = f'At {position_text} mm the model has a band of {_f3(peak)} I-units; '
    if reading is None or zone_width_mm is None:
        return head + 'no zone covers it: the flatness display would probably not show it.'
    if abs(reading) >= threshold:
        return (head + f'a zone of {_f3(zone_width_mm)} mm would read {_f3(reading)}: it would '
                'show on the flatness display.')
    return (head + f'a zone of {_f3(zone_width_mm)} mm would read {_f3(reading)}, below '
            f'{_f3(threshold)}: the flatness display would probably not show it.')


SHAPEMETER_NO_CONTROLLER = ('The tool does not model what the flatness control would do with '
                            'these readings.')
SHAPEMETER_WHAT = ('Zone averages of the modelled flatness, as a flatness roll with these zones '
                   'would show them: what it would show, not a forecast of your flatness display.')


def _shapemeter_block(result):
    m = result.get('measurement')
    s = m.get('shapemeter') if isinstance(m, dict) else None
    if not _good(s) or not s.get('zones') or not isinstance(s.get('profiles'), list):
        return None
    return s


def _profile_bands(s, profile):
    start = s['zone_layout']['strip_start_m']
    zones, thr = s['zones'], s['threshold_i_units']
    out = []
    for b in profile.get('bands') or []:
        j = b.get('zone_index')
        w = zones[j]['width_m'] if j is not None else None
        r = b.get('zone_reading_i_units')
        out.append({'position_m': b['peak_position_m'], 'model_peak_i_units': b['peak_i_units'],
                    'reading_i_units': r, 'zone_index': j, 'shows': b.get('reads_above_threshold'),
                    'text': _zone_sentence(_mm_from(b['peak_position_m'], start),
                                           b['peak_i_units'], r,
                                           None if w is None else w * 1000, thr)})
    return out


def _shapemeter_view(result):
    s = _shapemeter_block(result)
    steady = next((p for p in s['profiles'] if p.get('name') == 'steady'), None) if s else None
    if steady is None:
        return {'available': False}
    zl = s['zone_layout']
    loose = bw.loose_edge_target_of(result.get('inputs'))
    sh = ((result.get('width') or {}).get('shape') or {}).get('steady') or {}
    widths = sorted({_f3(z['width_m'] * 1000) for z in s['zones']}, key=float)
    return {'available': True,
            'strip_start_m': zl['strip_start_m'], 'strip_end_m': zl['strip_end_m'],
            'barrel_length_m': (result.get('width') or {}).get('barrel_length_m'),
            'threshold_i_units': s['threshold_i_units'],
            'zones': [{'index': z['index'], 'start_m': z['start_m'], 'end_m': z['end_m'],
                       'width_m': z['width_m'],
                       'reading_i_units': steady['readings_i_units'][z['index']]}
                      for z in s['zones']],
            'profile': {'z_m': sh.get('z_m') or [],
                        'i_units': sh.get('i_units_with_feedback') or []},
            'bands': _profile_bands(s, steady),
            'other_profiles': [{'label': words(p.get('label') or p['name']),
                                'max_reading_i_units': p.get('max_abs_reading_i_units'),
                                'profile_max_i_units': p.get('profile_max_abs_i_units')}
                               for p in s['profiles'] if p.get('name') != 'steady'],
            'setup_text': (f'{zl["zone_count"]} zones of '
                           + ' and '.join(f'{w} mm' for w in widths)
                           + (f'; a band shows when a zone reads at least '
                              f'{_f3(s["threshold_i_units"])} I-units'
                              + (' (the resolution you gave)' if s.get('threshold_basis', '')
                                 .startswith('resolution') else
                                 " (the tool's own band level)")) + '.'),
            **({'target_text': bw.LOOSE_TARGET_READINGS.format(
                words=bw.loose_edge_words(loose))} if loose is not None else {}),   # issue 95
            'what_words': SHAPEMETER_WHAT, 'caveat': SHAPEMETER_NO_CONTROLLER}


def _temperature_flatness_view(result):
    st = (result.get('width') or {}).get('strip_temperature')
    if not _good(st) or not isinstance(st.get('profiles'), dict):
        return {'available': False}
    hot = [c for c in st.get('state_changes') or [] if c.get('profile') == 'as_measured_hot']
    supplied = ('The temperature profile was supplied as an input (entered), not computed by '
                'the tool.')
    out = {'available': True, 'i_units_per_kelvin': st.get('i_units_per_kelvin'),
           'max_temperature_deviation_k': st.get('max_temperature_deviation_k'),
           'caveat': supplied}
    if hot:
        big = max(hot, key=lambda c: abs(c['peak_i_units']))
        out.update(position_m=big['peak_position_m'], hot_peak_i_units=big['peak_i_units'],
                   cold_peak_i_units=big.get('other_peak_i_units'))
        cold = big.get('other_peak_i_units')
        mech = (st['profiles'].get('mechanical') or {}).get('available')
        # a null "other" peak means either no mechanical profile (nothing to compare) or a
        # mechanical profile without a band at that position (the band goes away on cooling)
        out['text'] = (f'Measured hot the band reads {_f3(big["peak_i_units"])} I-units'
                       + (f', after the coil has cooled {_f3(cold)}.' if cold is not None else
                          '; after the coil has cooled no band is left at that position '
                          '(it comes from the temperature difference alone).' if mech else
                          '; there is no modelled flatness for this pass to compare after '
                          'cooling.') + ' ' + supplied)
    else:
        hp = st['profiles'].get('as_measured_hot') or {}
        out['text'] = ('Measured hot the strip shows no band above the reporting level. '
                       + supplied)
        out['hot_max_i_units'] = hp.get('max_i_units')
    if any(c.get('state_differs') for c in st.get('state_changes') or []):
        out['state_text'] = ('The temperature difference changes whether a band shows in the '
                             'mill or after release.')
    return out


FRICTION_LEFT_OUT = ('The quick run left out the friction stripe estimate per pass (it takes '
                     'several seconds); run in detail to see it.')


def _friction_view(result, case=None):
    fs = (result.get('width') or {}).get('friction_stripes')
    if not _good(fs) or not isinstance(fs.get('reference'), dict):
        asked = ((case or {}).get('width_model') or {}).get('friction_stripe_screen')
        if isinstance(asked, dict) and isinstance(fs, dict) and fs.get('not_supplied'):
            return {'available': False, 'left_out': True, 'text': FRICTION_LEFT_OUT}
        return {'available': False}
    ref = fs['reference']
    frac = ref.get('friction_change_fraction_for_reporting_threshold')
    wf = ref.get('i_units_per_percent_friction_with_feedback')
    co = ref.get('i_units_per_percent_friction_compliance_only')
    text = ''
    if frac is not None:
        text = (f'In this model a {_fixed(frac * 100, 1)} % difference in friction at one place '
                'is enough for a 2 I-unit band. This rests on the least certain part of the '
                'model. ')
    if wf is not None and co is not None:
        text += (f'For 1 % more friction at one place the model gives {_fixed(wf, 2)} I-units '
                 f'with the exit-tension feedback and {_fixed(co, 2)} I-units without it (roll '
                 'and strip compliance alone). Read the two together: neither is checked on a '
                 'mill.')
    rows = [{'label': r.get('label'), 'pass_id': pass_id(r.get('label')),
             'exit_thickness_m': r.get('exit_thickness_m'),
             'with_feedback': r.get('i_units_per_percent_friction_with_feedback'),
             'compliance_only': r.get('i_units_per_percent_friction_compliance_only'),
             'credible': r.get('bite_credibility') != 'FORCE_OUTSIDE_REPORTED_RANGE'}
            for r in fs.get('per_pass') or [] if not r.get('rejected')]
    start = (result.get('width') or {}).get('thermal_steady', {}).get('strip_start_m') \
        if isinstance((result.get('width') or {}).get('thermal_steady'), dict) else None
    stripes = []
    for k, st in enumerate(fs.get('stripes') or []):
        band = st.get('band') or {}
        pos = st.get('position_m')
        stripes.append({'position_m': pos, 'friction_change_fraction':
                        st.get('friction_change_fraction'), 'peak_i_units': st.get('peak_i_units'),
                        'text': (f'Stripe {k + 1}'
                                 + (f' at {_mm_from(pos, start)} mm' if pos is not None
                                    and start is not None else '')
                                 + f': {_f3(st["peak_i_units"])} I-units, '
                                 + STATE_WORDS.get(st.get('state'), 'state not known') + ', '
                                 + STATE_WORDS.get(st.get('state_after_tension_release'),
                                                   'not known after release') + '.')
                        if st.get('peak_i_units') is not None else f'Stripe {k + 1}: no value.'})
    return {'available': True, 'text': text, 'rows': rows, 'stripes': stripes,
            'trend_words': words(fs.get('trend_text') or ''),
            'sign_words': words(fs.get('sign_note') or ''),
            'caveat': 'A rough linear estimate from the roll-gap model; it never changes the '
                      'scores.'}


def _roll_profile_view(result):
    rp = (result.get('width') or {}).get('roll_profile')
    if not _good(rp):
        return {'available': False}
    lv = ((rp.get('levels') or {}).get('with_feedback') or {}).get('bands') or []
    ts = (result.get('width') or {}).get('thermal_steady')
    start = ts.get('strip_start_m') if isinstance(ts, dict) else None
    bands = [{'position_m': b['peak_position_m'], 'peak_i_units': b['peak_i_units'],
              'text': (f'A band of {_f3(b["peak_i_units"])} I-units'
                       + (f' at {_mm_from(b["peak_position_m"], start)} mm'
                          if start is not None else '') + ': '
                       + STATE_WORDS.get(b.get('state'), 'state not known') + ', '
                       + STATE_WORDS.get(b.get('state_after_tension_release'),
                                         'not known after release') + '.')}
             for b in lv]
    s = _shapemeter_block(result)
    prof = next((p for p in s['profiles'] if p.get('name') == 'roll_ground_profile'),
                None) if s else None
    out = {'available': True, 'bands': bands,
           'removed_crown_m': rp.get('removed_polynomial_peak_to_peak_m'),
           'text': ('The measured roll profile, without its smooth crown, put through the same '
                    'model as a heat stripe on the roll.' if bands else
                    'The measured roll profile, without its smooth crown, makes no band above '
                    'the reporting level in this model.'),
           'caveat': 'A grinder profile is measured cold and off the mill, on one roll.'}
    if prof is not None:
        out['shapemeter'] = _profile_bands(s, prof)
    return out


GAUGE_SOURCE_WORDS = {'measured_vibration_hz': 'the vibration frequency you measured',
                      'chatter.with_bite_damping.onset_frequency_hz':
                          'the modelled chatter frequency'}


def _gauge_sensor_view(result):
    m = result.get('measurement')
    g = m.get('thickness_gauge') if isinstance(m, dict) else None
    if not _good(g) or not isinstance(g.get('rows'), list):
        return {'available': False}
    rows = []
    for r in g['rows']:
        src = r['source']
        what = GAUGE_SOURCE_WORDS.get(src, 'a mark spacing you measured')
        keep = r['combined_gain'] * 100
        rows.append({'pitch_m': r['pitch_m'], 'exit_speed_m_s': r['exit_speed_m_s'],
                     'combined_gain': r['combined_gain'], 'resolvable': r['resolvable'],
                     'aliased': r.get('aliased'),
                     'text': (f'{what[0].upper() + what[1:]} ({_f3(r["pitch_m"] * 1000)} mm at '
                              f'{_f3(r["exit_speed_m_s"] * 60)} m/min): the gauge keeps about '
                              f'{_fixed(keep, 2)} % of it'
                              + ('' if r['resolvable'] else
                                 ' — less than half, so a small gauge reading does not mean a '
                                 'small mark')
                              + (' (the recording is too slow for it)' if r.get('aliased')
                                 else '') + '.')})
    srp = g.get('shortest_resolvable_pitch_m')
    hi = g.get('shortest_resolvable_pitch_search_upper_m') or 10.0
    by_sampling = g.get('shortest_resolvable_pitch_limited_by') == 'sampling'
    if srp is not None:
        text = (f'At the operating speed the gauge shows marks spaced more than about '
                f'{_f3(srp * 1000)} mm apart; closer marks are lost because the recording '
                'samples too slowly for them.' if by_sampling else
                f'At the operating speed the gauge keeps at least half of marks spaced more '
                f'than about {_f3(srp * 1000)} mm apart.')
    elif by_sampling:
        text = (f'At the operating speed the recording samples too slowly to show any mark '
                f'spacing up to {_f3(hi)} m.')
    else:
        text = (f'At the operating speed the gauge keeps less than half of any mark spacing up '
                f'to {_f3(hi)} m.')
    out = {'available': True, 'rows': rows, 'shortest_resolvable_pitch_m': srp,
           'shortest_resolvable_pitch_status': g.get('shortest_resolvable_pitch_status'),
           'text': text,
           'caveat': 'Spot size and response time only; real gauges have other filters.'}
    if g.get('not_detected_note'):
        out['not_detected_words'] = ('You saw no gauge variation, but the gauge could not show '
                                     'these marks anyway, so that answer tells little. The '
                                     'scores were not changed.')
    return out


TENSION_RADIUS_WORDS = (('width_model.deflector_roll_radius_m', 'the deflector roll'),
                        ('width_model.coil.inner_radius_m', 'the coil, inside'),
                        ('width_model.coil.outer_radius_m', 'the coil, outside'),
                        ('kinematics.deflector_roll_diameters_m', 'a deflector roll'),
                        ('kinematics.exit_coil_diameter_m', 'the exit coil'))


def _candidate_pitch(h):
    """The tension-line candidate pitch of the engine, in plain words: a candidate, never
    evidence."""
    cp = (h.get('model_prediction') or {}).get('candidate_shell_buckling_pitch') \
        if isinstance(h.get('model_prediction'), dict) else None
    if not isinstance(cp, dict) or cp.get('status') != 'CANDIDATE_NOT_ESTABLISHED':
        return None
    rows = []
    for r in cp.get('rows') or []:
        where = next((w for k, w in TENSION_RADIUS_WORDS if str(r.get('where', '')).startswith(k)),
                     'a roll or coil')
        rows.append({'where_words': where, 'radius_m': r['radius_m'], 'pitch_m': r['pitch_m'],
                     'text': f'{where[0].upper() + where[1:]} (radius {_f3(r["radius_m"] * 1000)} '
                             f'mm): {_f3(r["pitch_m"] * 1000)} mm'})
    lo, hi = (cp.get('pitch_range_m') or [None, None])[:2]
    return {'rows': rows, 'pitch_range_m': cp.get('pitch_range_m'),
            'text': ('A candidate, not evidence: air trapped while winding can wrinkle foil at a '
                     'spacing of about '
                     + (f'{_f3(lo * 1000)} to {_f3(hi * 1000)} mm' if lo is not None else
                        'a few millimetres')
                     + ' for the rolls and coil you gave. Almost any foil coil gives a spacing '
                       'inside the published 5 to 20 mm, so a match proves nothing. To test it, '
                       'measure the spacing at two coil sizes and two gauges: this candidate '
                       'predicts a spacing that grows with the square root of radius times '
                       'gauge.')}


# ============================================================================= Phase 1 views
def _pct(x):
    return _fixed(x * 100, 2)


def _c(k):
    return _fixed(k - 273.15, 3)


def _roll_gap_model_view(result):
    """Which roll-gap model ran and, when a foil model ran, the standing of the half-space option
    on the one published foil case (recorded benchmark runs, ``benchmarks.RECORDED``: the values
    the benchmark tests pin to ``benchmarks.run_case``)."""
    flags = set(result.get('flags') or [])
    if 'BITE_FROM_REDUCED_HALF_SPACE_MODEL' in flags:
        model = 'the reduced half-space foil model (an option, not the standard choice)'
    elif 'BITE_FROM_EXPERIMENTAL_MATTRESS_MODEL' in flags:
        model = 'the standard foil model'
    else:
        return {'available': False}
    hs, std = bbench.RECORDED['BT-V1-HS'], bbench.RECORDED['BT-V1']
    a, a2 = hs['w_bar_rigid_strip'], hs['w_bar_strip_spring_80_gpa']
    b = std['w_bar']
    c, d = hs['w_bar_printed_end_40_um'], hs['w_bar_printed_end_2.5_um']
    lc = hs['contact_length_rigid_strip_m']
    return {'available': True, 'model_words': model,
            'loads': {'half_space': a, 'half_space_strip_spring': a2, 'standard': b,
                      'published_family': [c, d]},
            'contact_length_m': lc, 'reference_contact_length_m': bbench.BT_V1_CONTACT_LENGTH_E6_M,
            'text': (f'The roll-gap numbers of this pass come from {model}.'),
            'benchmark_text': (
                f'On the one published foil case the half-space model gives a load of '
                f'{round(a)} and the standard foil model {round(b)}. The published figure is '
                f'118, but it depends on a numerical detail the paper does not state: the same '
                f'published equations give {round(c)} to {round(d)}. The half-space model\'s '
                f'contact length, {_f3(lc * 1000)} mm, is close to the published solution\'s '
                f'{_f3(bbench.BT_V1_CONTACT_LENGTH_E6_M * 1000)} mm.'),
            'option_text': ('The reduced half-space foil model is an option under "Model '
                            'choices"; the standard choice is what the shortlist was built '
                            'with.')}


def _friction_records_view(result):
    fi = (result.get('process') or {}).get('friction_identification')
    if not _good(fi) or not isinstance(fi.get('rows'), list):
        return {'available': False}
    rows = []
    for r in fi['rows']:
        ff, fsl, ft = (r.get('friction_from_force') or {}), (r.get('friction_from_slip') or {}), \
            (r.get('friction_from_torque') or {})
        meas = r.get('measured') or {}

        def point(kind, d):
            if d.get('value') is None:
                return None
            iv = (d.get('uncertainty') or {}).get('interval') or [None, None]
            return {'kind': kind, 'value': d['value'], 'low': iv[0], 'high': iv[1]}
        pts = [x for x in (point('force', ff), point('slip', fsl), point('torque', ft)) if x]
        text = ''
        unc, dflt = r.get('uncertainties') or {}, fi.get('uncertainty_defaults') or {}

        def between(d, what):
            # the range the measuring error allows; the app asks for no error, so it is
            # usually the tool's assumption, and the sentence says which
            lo, hi = (d.get('uncertainty') or {}).get('interval') or [None, None]
            if lo is None or hi is None:
                return ''
            u = unc.get(what)
            key = {'force': 'force_uncertainty_fraction', 'slip': 'slip_uncertainty_absolute',
                   'torque': 'torque_uncertainty_fraction'}[what]
            if not isinstance(u, (int, float)):
                return f' (between {_f3(lo)} and {_f3(hi)})'
            size = (f'±{_f3(u * 100)} %' if what != 'slip' else f'±{_f3(u * 100)} percentage '
                    + ('point' if abs(u * 100 - 1) < 1e-9 else 'points'))
            who = 'the tool\'s assumption' if u == dflt.get(key) else 'as entered'
            return f' (between {_f3(lo)} and {_f3(hi)} for a {what} error of {size}, {who})'
        if ff.get('value') is not None and meas.get('force') is not None:
            # every value with its range, or none of them without
            text = (f'Your force of {_f3(meas["force"] / 1000)} kN corresponds to a friction of '
                    f'{_f3(ff["value"])} in this model' + between(ff, 'force'))
            if fsl.get('value') is not None:
                text += f'; your forward slip to {_f3(fsl["value"])}' + between(fsl, 'slip')
            if ft.get('value') is not None:
                text += f'; your torque to {_f3(ft["value"])}' + between(ft, 'torque')
            text += '.'
            ag = (r.get('agreement') or {}).get('outcome')
            if len(pts) > 1 and ag:
                text += (' They agree within these measuring errors.'
                         if ag != 'MEASUREMENTS_CONTRADICT' else
                         ' They do not agree within these measuring errors.')
            if r.get('slip_weakly_determined'):
                text += (' In this pass the forward slip hardly depends on friction; rely on '
                         'the force.')
        else:
            text = f'{r.get("label")}: no friction found for your force in this model.'
        rows.append({'label': r.get('label'), 'force_n': meas.get('force'), 'points': pts,
                     'text': text})
    summ = fi.get('summary') or {}
    return {'available': True, 'rows': rows,
            'case_friction': summ.get('case_friction_coefficient'),
            'median': summ.get('median'),
            'caveat': 'Nothing was changed; enter the value yourself if you want to use it.',
            'what_words': ('An identified friction absorbs every error of the roll-gap model, '
                           'of the entered flow stress and of the records themselves; the tool '
                           'cannot check the entered numbers.')}


def _route_friction_view(result):
    """SPEC26 3.3, the causes path: "Friction of the route passes", only when
    ``process.route_friction`` is supplied. Per pass with a logged force one short line (the
    friction used and where it came from), the held line, the full sentences; the pass under
    study once (its route row when one is the pass, named as the pass where the bands show)."""
    rf = (result.get('process') or {}).get('route_friction')
    if not _good(rf) or not isinstance(rf.get('rows'), list) or not rf['rows']:
        return {'available': False}
    inputs = result.get('inputs') or {}
    names, _ = pass_names(inputs)
    # by pass identity (0: the engine's record of the pass under study), never by label: a
    # route row may be labelled 'case pass' too
    by_index = scheck.route_friction_rows(result)
    sched = inputs.get('schedule') or []
    this = gauge_words((inputs.get('pass') or {}).get('entry_thickness_m'),
                       (inputs.get('pass') or {}).get('exit_thickness_m'))
    this = (this + ' (this pass)') if this else 'this pass'
    # the pass under study once: the engine's own record of it; a route row that is the same
    # pass (one back-out, the same friction) is not repeated
    has_pass = 0 in by_index
    out = []
    for i, r in sorted(by_index.items()):
        if has_pass and r.get('is_case_pass') and i != 0:
            continue
        # passes named by their gauges, as every view of this path names them
        row = sched[i - 1] if 0 < i <= len(sched) and isinstance(sched[i - 1], dict) else {}
        if r.get('is_case_pass'):
            name = this
        elif r.get('label') == scheck.CASE_PASS_LABEL:      # its own gauges, not the pass's
            name = (gauge_words(row.get('entry_thickness_m'), row.get('exit_thickness_m'))
                    or r['label'])
        else:
            name = names.get(r.get('label'), r.get('label'))
        fl = friction_lines(r, marks=False)
        ends = (r.get('flow_stress_ends') or {})
        e = [x.get('value') for x in (ends.get('lower') or {}, ends.get('higher') or {})
             if isinstance(x, dict) and x.get('status') == 'FOUND']
        used = r.get('friction_used')
        out.append({'label': name, 'pass_id': CASE_PASS_ID if r.get('is_case_pass') else
                    pass_id(r.get('label')), 'line': fl['line'], 'held': fl['held'],
                    'details': fl['details'], 'used': used, 'source': fl['source'],
                    'ends': ([min(e + [used]), max(e + [used])] if e and _isnum(used) else None),
                    'contact': fl['range'], 'estimated': fl['estimated']})
    n = sum(1 for x in out if x['source'] == 'backed_out_of_logged_force')
    k = sum(1 for x in out if x['source'] == 'backed_out_of_logged_force' and x['estimated'])
    law = sum(1 for x in out if x['source'] == 'computed_closure')
    take = (f'The friction of {n} of the {len(out)} passes with a logged roll force was worked out '
            'of that force in a screening roll-gap model; each moves with the flow stress it '
            'rests on' + (f', and {k} of them {"rests" if k == 1 else "rest"} on the estimated flow '
                                'stress' if k else '')
            + '.') if n else ('No friction was worked out of a logged roll force: every pass '
                              'with one keeps the friction it has, and the force is compared '
                              'beside it.') if not law else (
        'No friction was worked out of a logged roll force: '
        + ('every pass with one' if law == len(out) else f'{law} of the {len(out)} passes with one')
        + ' takes its friction from the tool\'s friction law, as the case asks, and the friction '
          'the force would give is shown beside it.')
    return {'available': True, 'rows': out, 'takeaway': take,
            'held': (f'Only the {_held_item()} is held by a logged force; every other result of '
                     'a pass that uses the roll gap moves with its flow stress.'),
            'limitations': [clean(x) for x in rf.get('limitations') or []]}


def _heat_share_view(result):
    op = ((result.get('process') or {}).get('heating') or {}).get('operating')
    hp = op.get('heat_partition') if isinstance(op, dict) else None
    if not isinstance(hp, dict) or hp.get('strip_heat_fraction_computed') is None:
        return {'available': False}
    a, b = op.get('strip_heat_fraction'), hp['strip_heat_fraction_computed']
    rows = []
    sched = ((result.get('process') or {}).get('heating') or {}).get('schedule') or []
    for r in [op] + list(sched):
        h = r.get('heat_partition') if isinstance(r, dict) else None
        if isinstance(h, dict) and h.get('strip_heat_fraction_computed') is not None:
            rows.append({'label': r.get('label'), 'pass_id': pass_id(r.get('label')),
                         'entered': r.get('strip_heat_fraction'),
                         'computed': h['strip_heat_fraction_computed']})
    alt = hp.get('strip_heat_fraction_at_published_oil_conductivities') or []
    band = (hp.get('measured_strip_share_foil_mill') or {}).get('range') \
        if isinstance(hp.get('measured_strip_share_foil_mill'), dict) else None
    out = {'available': True, 'entered': a, 'computed': b, 'rows': rows,
           'measured_range': band if isinstance(band, list) else None,
           'text': (f'You entered that {_pct(a)} % of the heat stays in the strip; the tool\'s '
                    f'own estimate is {_pct(b)} %.' if a is not None else
                    f'The tool\'s own estimate of the heat share to the strip is {_pct(b)} %.'),
           'caveat': ('Shown as a comparison: the entered share is used unless you choose the '
                      'computed one under "Model choices".'),
           'what_words': ('The estimate rests on a smooth oil film and an oil conductivity '
                          'known within a factor of about 2'
                          + (': ' + ' and '.join(f'{_pct(x["strip_heat_fraction"])} %'
                                                 for x in alt) + ' with the two published values'
                             if alt else '') + '.')}
    return out


def _roll_surface_view(result):
    rs = (result.get('width') or {}).get('roll_surface_cycle')
    if not _good(rs) or not rs.get('cycles'):
        return {'available': False}
    by = {c.get('station'): c for c in rs['cycles']}
    band = by.get('largest steady stripe') or rs['cycles'][0]
    beside = by.get('first station under a healthy nozzle') or rs['cycles'][-1]
    return {'available': True,
            'series': [{'label': c.get('station'), 'angle_deg': c['angle_from_bite_exit_deg'],
                        'temperature_k': c['surface_temperature_k']} for c in rs['cycles']],
            'band_entry_k': band['bite_entry_temperature_k'],
            'beside_entry_k': beside['bite_entry_temperature_k'],
            'model_mean_k': band['mean_model_surface_temperature_k'],
            'text': (f'Just before the roll gap the roll surface is at '
                     f'{_c(band["bite_entry_temperature_k"])} °C at the band position and '
                     f'{_c(beside["bite_entry_temperature_k"])} °C beside it; the average the '
                     f'model works with is {_c(band["mean_model_surface_temperature_k"])} °C.'),
            'bias_words': words(rs.get('bias_sentence') or ''),
            'caveat': ('Reported only: the surface within one turn does not change the stripe '
                       'heights or the shortlist.')}


def _flow_stress_view(result):
    fs = (result.get('process') or {}).get('flow_stress')
    rows = [r for r in (fs.get('passes') or []) if r.get('rate_temperature_factor') is not None] \
        if _good(fs) else []
    if not rows:
        return {'available': False}
    used = bool(((fs.get('rate_temperature') or {}) if isinstance(fs.get('rate_temperature'),
                                                                   dict) else {})
                .get('use_rate_temperature'))
    lo = min(r['rate_temperature_factor'] for r in rows)
    hi = max(r['rate_temperature_factor'] for r in rows)
    return {'available': True,
            'rows': [{'label': r.get('label'), 'pass_id': pass_id(r.get('label')),
                      'rate_factor': r.get('rate_factor'),
                      'temperature_factor': r.get('temperature_factor'),
                      'factor': r['rate_temperature_factor']} for r in rows],
            'text': (f'With the speed and temperature factor the metal\'s strength would be '
                     f'{_f3(lo)} to {_f3(hi)} times the entered value over the passes'
                     + ('; the roll forces use it.' if used else '; shown only, the roll forces '
                                                                 'do not use it.')),
            'caveat': ('The speed part is an extrapolation: the measured speeds of the cited '
                       'value end about five decades below rolling, and the published sources '
                       'disagree by a factor of three to seven.')}


# ============================================================================= Phase 2 views
# Numbers from the result only; the loops are the tool's own control law; ranges are said as
# ranges, "not decided" as not decided (docs/limitations.md part 3).
LOOP_FIXED = ('The control law is this tool\'s own, not your system\'s.',
              'The slow overall shape is left to bending and tilt, which the tool does not '
              'model.')
OUTCOME_WORDS = {'MADE': 'made', 'REMOVED': 'removed', 'REMAINS': 'remains', 'NONE': 'none'}
HOT_STRIPE_LEFT_OUT = ('The quick run left out the effects of a hot stripe on the oil and the '
                       'metal (they need the fine roll-temperature grid); run in detail to see '
                       'them.')


def _control_loop_view(result):
    fc = (result.get('width') or {}).get('flatness_control')
    if not _good(fc) or not isinstance(fc.get('valve_map'), dict):
        return {'available': False}
    ini, fin = fc.get('initial') or {}, fc.get('final') or {}
    made = [z['zone'] + 1 for z in fc.get('bands_made_by_switching') or []
            if z.get('outcome') == 'MADE']
    removed = [z['zone'] + 1 for z in fc.get('zone_outcomes') or [] if z.get('outcome') ==
               'REMOVED']
    hist = fc.get('history') or {}
    dead = fc.get('control_zones_without_authority') or []
    nk = len((fc['valve_map'].get('levels') or [[]])[0])
    tgt = fc.get('target') or {}                                       # issue 95
    dead_ix = {x['control_zone'] for x in dead}
    return {'available': True, 'status_text': clean(fc.get('status_sentence')),
            'no_authority': [k in dead_ix for k in range(nk)],
            'no_authority_text': ('; '.join(
                f'Control zone {x["control_zone"] + 1} (nozzles '
                f'{", ".join(str(i + 1) for i in x["nozzle_indices"])}): no authority '
                f'({"blocked" if x["reason"] == "blocked" else x["reason"]}), held where it '
                'started, not a valve the loop chose to leave' for x in dead) + '.')
            if dead else None,
            'valve_changes': fc.get('valve_changes'), 'horizon_s': fc.get('horizon_s'),
            'error_text': ((f'Against your target ({tgt["words"]}) the' if tgt else 'The')
                           + f' zone error went from {_f3(ini.get("max_abs_residual_i_units"))} '
                           f'to {_f3(fin.get("max_abs_residual_i_units"))} I-units.'),
            'zones_text': ('Zones where switching made a band: '
                           + (', '.join(str(z) for z in made) or 'none') + '; zones where it '
                           'removed one: ' + (', '.join(str(z) for z in removed) or 'none')
                           + '.'),
            'depends_text': ('Whether such a loop settles or keeps trimming depends on choices '
                             'of the control law nobody has measured: how the zones are weighted '
                             'and when the first valve change is allowed.'),
            'end_text': clean(fc.get('end_state_note')),
            'low_order_text': clean((fc.get('low_order') or {}).get('sentence')),
            'fixed': list(LOOP_FIXED),
            **({'target_text': clean(tgt.get('split_sentence')),
                'target_words': tgt.get('words')} if tgt else {}),
            'valve_map': {'time_s': fc['valve_map']['time_s'],
                          'levels': fc['valve_map']['levels']},
            'error': {'time_s': hist.get('time_s') or [],
                      'i_units': hist.get('max_abs_residual_i_units') or []}}


STEP_SERIES_WORDS = {'roll_growth_only': 'roll growth alone',
                     'roll_growth_plus_strip_temperature': 'with the strip temperature',
                     'as_measured_hot': 'as the flatness roll reads it hot',
                     'mechanical_net': 'the mechanical net'}


def _step_test_view(result):
    zt = (result.get('width') or {}).get('zone_step_test')
    if not _good(zt) or not isinstance(zt.get('series'), dict):
        return {'available': False}
    ser = zt['series']

    def fit(name, window):
        for f in (ser.get(name) or {}).get('fits') or []:
            if f.get('window_s') == window and f.get('status') == 'FITTED':
                return f.get('time_constant_s')
        return None
    w0 = (zt.get('fit_windows_s') or [None])[0]
    t1, t2 = fit('roll_growth_only', w0), fit('roll_growth_plus_strip_temperature', w0)
    rows = []
    for name in ('roll_growth_only', 'roll_growth_plus_strip_temperature', 'as_measured_hot'):
        fits = [(f['window_s'], f['time_constant_s']) for f in (ser.get(name) or {}).get(
            'fits') or [] if f.get('status') == 'FITTED']
        if fits:
            rows.append({'label': STEP_SERIES_WORDS[name], 'fits': [
                {'window_s': a, 'time_constant_s': b} for a, b in fits]})
    pub = (zt.get('published') or {}).get('time_constant_s')
    return {'available': True,
            'text': (f'A test of {_f3(w0)} s would show a response time of about {_f3(t1)} s '
                     f'from roll growth alone and {_f3(t2)} s with the strip temperature '
                     'included.') if t1 is not None and t2 is not None else clean(
                zt.get('finding')),
            'finding': clean(zt.get('finding')), 'not_evidence': clean(
                zt.get('not_evidence_note')), 'published_s': pub, 'rows': rows,
            'curves': [{'label': STEP_SERIES_WORDS[n], 'time_s': ser[n]['time_s'],
                        'i_units': ser[n]['reading_i_units']}
                       for n in ('roll_growth_only', 'roll_growth_plus_strip_temperature',
                                 'as_measured_hot')
                       if isinstance(ser.get(n), dict) and 'time_s' in ser[n]],
            'hold_s': zt.get('hold_s'), 'window_s': w0}


def _hot_stripe_view(result, case=None):
    ls = (result.get('width') or {}).get('local_sources')
    if not isinstance(ls, dict) or not isinstance(ls.get('at_bands'), list):
        asked = ((case or {}).get('width_model') or {}).get('local_coupling')
        if isinstance(ls, dict) and isinstance(asked, dict) and 'grid' in str(ls.get('reason')):
            return {'available': False, 'left_out': True, 'text': HOT_STRIPE_LEFT_OUT}
        return {'available': False}
    rows = []
    for b in ls['at_bands'][:3]:
        if b.get('mechanical_net_at_weight_0_i_units') is None:
            continue
        edge = _strip_view(result).get('strip_start_m') or 0.0
        rows.append({'label': f'band at {_mm_from(b["position_m"], edge)} mm',
                     'low': min(b['mechanical_net_at_weight_0_i_units'],
                                b['mechanical_net_at_weight_1_i_units']),
                     'high': max(b['mechanical_net_at_weight_0_i_units'],
                                 b['mechanical_net_at_weight_1_i_units']),
                     'used': b['mechanical_net_i_units'], 'hot': b.get('as_measured_hot_i_units'),
                     'terms': {'roll growth': b.get('roll_growth_i_units'),
                               'oil film': b.get('film_i_units'),
                               'softer metal': b.get('flow_stress_i_units'),
                               'strip temperature': b.get('strip_temperature_i_units')},
                     'sign_depends': bool(b.get('sign_depends_on_inlet_weight'))})
    if not rows:
        return {'available': False}
    r0 = max(rows, key=lambda r: abs(r['used']))         # the largest band
    # events with both oil-supply bounds: the net as a range (held / following the valves)
    ev_rows = []
    for e in ls.get('events') or []:
        nb = (e.get('net_bounds_i_units') or {}).get('at_20_s')
        if not isinstance(nb, dict):
            continue
        ob = e.get('oil_supply_bound') if isinstance(e.get('oil_supply_bound'), dict) else {}
        ev_rows.append({'label': f'{e.get("label") or "event"}, 20 s after the switch',
                        'low': nb['smallest_over_weights_0_to_1_i_units'],
                        'high': nb['largest_over_weights_0_to_1_i_units'],
                        'used': nb['held_i_units'], 'follows': nb['following_valves_i_units'],
                        'hot': None, 'event': True, 'terms': {},
                        'chosen': ob.get('chosen'), 'chosen_by': ob.get('chosen_by'),
                        'bounds': ob.get('bounds'),
                        'ratio': ob.get('supply_to_need_ratio_at_worst_lane'),
                        # SPEC23 package 9: a bound chosen by the spray header decides it
                        'sign_depends': bool(e.get('sign_depends_on_oil_supply_bound'))
                        and not (e.get('oil_supply_bound') or {}).get('chosen')})
    band_text = (f'Compared with a healthy, fully supplied header, the roll, the oil film and '
                 f'the softer metal together give between {_f3(r0["low"])} and '
                 f'{_f3(r0["high"])} I-units at the largest band ({r0["label"]}), depending on '
                 'how much the roll warms the oil.')
    if ev_rows:
        e0 = ev_rows[0]
        head = (f'{e0["label"][0].upper() + e0["label"][1:]}: the net lies between '
                f'{_f3(e0["low"])} and {_f3(e0["high"])} I-units, ')
        if e0['chosen'] is not None:
            head += _oil_bound_words(e0)
        elif _f3(e0['used']) == _f3(e0['follows']):
            head += (f'{_f3(e0["used"])} with the oil held as before and with it following the '
                     'valves alike')
        else:
            head += (f'from {_f3(e0["used"])} with the oil held as before to '
                     f'{_f3(e0["follows"])} with the oil following the valves')
        text = head + ', depending also on how much the roll warms the oil. ' + band_text
    else:
        text = band_text
    rows = ev_rows + rows
    return {'available': True, 'rows': rows,
            'text': text,
            'sign_text': (('Whether it is loose or tight after a zone closes depends on whether '
                           'the oil on that lane stops too. ' if any(
                               r['sign_depends'] for r in ev_rows) else '')
                          + ('The sign of the fast part depends on an assumption about the oil '
                             'temperature.' if any(r['sign_depends'] for r in rows
                                                   if not r.get('event')) else
                             'The sign is the same at both ends of that assumption.')),
            'caveat': 'Read the signs, not the digits: each effect rests on an assumption.'}


def _oil_bound_words(r):
    """SPEC23 package 9 as the engine reports it: which oil-supply bound the spray header (or
    the entry) chose for an event, the other beside it, and whether the two coincide."""
    follows = r['chosen'] == 'follows_valves'
    taken, other = (r['follows'], r['used']) if follows else (r['used'], r['follows'])
    who = ('the header\'s rows that stay on decide the oil supply' if r['chosen_by'] == 'header'
           else 'you entered which oil supply to take')
    out = (f'{who}, so the value with the oil '
           + ('following the valves' if follows else 'held as before')
           + f', {_f3(taken)}, is taken; with the oil '
           + ('held as before (the carry-over bound)' if follows else 'following the valves')
           + f' it is {_f3(other)}')
    if r.get('ratio') is not None:
        out += (f'; the rows still supplying give {_f3(r["ratio"])} times what the film needs '
                'at the worst lane, so the two bounds '
                + ('coincide' if r.get('bounds') == 'COINCIDE' else 'differ'))
    return out


def _feedback_check_view(result):
    sh = (result.get('width') or {}).get('shape') or {}
    st, wc = sh.get('steady') or {}, sh.get('width_coupling') or {}
    kl = wc.get('kernel_level') or {}
    used = st.get('feedback_peak_i_units')
    if used is None or kl.get('peak_i_units') is None:
        return {'available': False}
    levels = [('with the exit-tension feedback (used by the scores)', used),
              ('the same, linear', st.get('linear_feedback_peak_i_units')),
              ('the second estimate of the feedback', kl['peak_i_units']),
              ('roll stripe passed on in full (upper bound)',
               st.get('rigid_transfer_bound_i_units'))]
    levels = [(a, b) for a, b in levels if b is not None]
    vals = [abs(b) for _, b in levels]
    ratio = (abs(kl['peak_i_units']) / abs(used)) if used else None
    return {'available': True, 'levels': [{'label': a, 'i_units': b} for a, b in levels],
            'low': min(vals), 'high': max(vals), 'used': abs(used),
            'text': (f'The largest band lies between {_f3(min(vals))} and {_f3(max(vals))} '
                     f'I-units depending on how much of a roll stripe the strip tension hides; '
                     f'the scores use {_f3(abs(used))}.'),
            'second_text': (f'A second estimate of how strongly strip tension hides a roll '
                            f'stripe gives {_f3(1 / ratio) if ratio else "–"} of the value this '
                            f'tool uses; with it the band would read '
                            f'{_f3(abs(kl["peak_i_units"]))} I-units.'),
            'caveat': ('A second estimate, not a corrected value: neither is checked on a mill; '
                       'a roll stack with a closed gap or a plant test of a known stripe would '
                       'decide it.')}


WAVES_LEFT_OUT = ('The quick run left out the wavelength search for waves; run in detail to see '
                  'it.')


def _waves_view(result, case=None):
    bf = ((result.get('width') or {}).get('shape') or {}).get('buckling_fe')
    if not isinstance(bf, dict) or not bf.get('profiles'):
        if ((case or {}).get('model_options') or {}).get('buckling_model') == 'sine_mode_and_fe':
            return {'available': False, 'left_out': True, 'text': WAVES_LEFT_OUT}
        return {'available': False}
    p = bf['profiles'][0]
    inm, rel, tab = p.get('in_mill') or {}, p.get('after_release') or {}, p.get('on_table') or {}
    wh = (p.get('wave_height') or {})
    rows = [{'label': 'in the mill, under tension', 'utilisation': inm.get('utilisation')},
            {'label': 'after the tension is released', 'utilisation': rel.get('utilisation')}]
    rows = [r for r in rows if isinstance(r['utilisation'], (int, float)) and r['utilisation'] > 0]
    if not rows:
        return {'available': False}
    lift = tab.get('lift_limit_peak_i_units')
    return {'available': True, 'rows': rows,
            'text': ('In the mill the band uses '
                     f'{_f3(rows[0]["utilisation"] * 100)} % of what makes the strip wave'
                     + (f'; after release {_f3(rows[1]["utilisation"])} times it.'
                        if len(rows) > 1 else '.')),
            'height_text': (f'Wave height of the order of {_f3(wh["peak_to_valley_m"] * 1000)} '
                            'mm (an upper estimate).') if isinstance(
                wh.get('peak_to_valley_m'), (int, float)) else None,
            'table_text': ((f'On a table it lifts above about {_f3(lift)} I-units; below that '
                            'it lies flat under its own weight, and the length difference is '
                            'still there.') if lift is not None else None),
            'caveat': 'An upper estimate beside the standard result; the shortlist uses the '
                      'standard result.'}


def _winding_words(lo, hi):
    """What the effective compaction factor of the lanes says, in plain words: how much of a
    lane's extra thickness ends up as extra coil radius (band_width._cw_lane_numbers: radius
    difference over laps times thickness difference)."""
    std = ' The standard coil check assumes 0.5.'
    if _f3(lo) != _f3(hi):
        return (f'Across the lanes a thicker lane builds up on the coil by between {_f3(lo)} and '
                f'{_f3(hi)} of its extra thickness (a negative value: it ends up lower than its '
                'neighbours).' + std)
    if lo < 0:
        return ('In this model a thicker lane ends up lower on the coil than its neighbours, '
                f'not higher (factor {_f3(lo)}): it is wound tighter and is pressed into the '
                'soft stack by more than its extra thickness. The thinner lanes then stand higher '
                'instead.' + std)
    return f'A thicker lane builds up on the coil by {_f3(lo)} of its extra thickness.' + std


def _nip_film_words(nf):
    """Issue 95: the air past the ironing roll in one short paragraph, or None without a roll
    diameter."""
    if not isinstance(nf, dict):
        return None
    if not nf.get('used'):
        return (f'Air past the ironing roll: not estimated ({nf.get("reason")}).'
                if nf.get('reason') else None)
    out = (f'Air past the ironing roll: {_f3(nf["film_at_core_m"] * 1e6)} µm at the core, '
           f'{_f3(nf["film_at_outer_radius_m"] * 1e6)} µm at the full coil. An upper estimate '
           'from a published formula for smooth surfaces with no side leakage; not checked on '
           'aluminium foil.')
    if nf.get('outside_source_range'):
        out += ' Outside what the formula was worked out for: ' + '; '.join(
            nf['outside_source_range']) + '.'
    return out


def _coil_view(result):
    w = result.get('width') or {}
    cw, ct = w.get('coil_winding'), w.get('coil_temperature')
    out = {'available': False, 'temperature': {'available': False}}
    if _good(cw) and isinstance(cw.get('per_lane'), list) and cw['per_lane']:
        lanes = cw['per_lane']
        ecf = [x['effective_compaction_factor'] for x in lanes
               if x.get('effective_compaction_factor') is not None]
        counts = {}
        for x in lanes:
            counts[x.get('verdict_words') or x.get('verdict')] = counts.get(
                x.get('verdict_words') or x.get('verdict'), 0) + 1
        hard = max(lanes, key=lambda x: x.get('max_wound_on_tension_pa') or 0)
        edge = _strip_view(result).get('strip_start_m') or 0.0
        beside = (cw.get('beside_linear_criterion') or [{}])[0]
        # every lane of the same thickness: no compaction factor (it is a ratio to the lane's
        # thickness difference), so no range to state
        out.update(available=True, low=min(ecf) if ecf else None,
                   high=max(ecf) if ecf else None, present=0.5,
                   lanes=[{'label': f'lane at {_mm_from(x["centre_m"], edge)} mm',
                           'value': x['effective_compaction_factor'],
                           'verdict': x.get('verdict_words') or x.get('verdict')}
                          for x in lanes if x.get('effective_compaction_factor') is not None],
                   text=(_winding_words(min(ecf), max(ecf)) if ecf else
                         'All lanes have the same thickness, so the coil takes up no thickness '
                         'difference between them.'),
                   verdicts_text='Lanes: ' + ', '.join(f'{n} {v}' for v, n in counts.items())
                   + '.',
                   hardest_text=(f'The hardest lane is wound at '
                                 f'{_f3(hard["max_wound_on_tension_pa"] / 1e6)} MPa.'),
                   agree_text=('The lane-by-lane winding and the standard coil check agree.'
                               if beside.get('agrees') else 'The lane-by-lane winding and the '
                               'standard coil check disagree; the shortlist uses the standard '
                               'check.') if beside else None,
                   stack_text=clean(cw.get('stack_sentence')),
                   nip_text=(f'With the ironing roll the wound-in tension is '
                             f'{_f3(cw["nip"]["wound_in_tension_pa"] / 1e6)} MPa.'
                             if isinstance(cw.get('nip'), dict) and
                             cw['nip'].get('wound_in_tension_pa') is not None else None),
                   nip_film_text=_nip_film_words(cw.get('nip_film')))
    if _good(ct) and ct.get('winding_temperature_k') is not None:
        cool = ct.get('cooling') or []
        regime = ct.get('regime') or 'cooling'
        wc = ct['winding_temperature_k'] - 273.15
        if regime == 'warming':
            # colder than its surroundings: the coldest lap is the one that matters
            text = (f'The coil is wound at {_f3(wc)} °C, colder than its surroundings, and warms '
                    'up: its coldest lap reaches '
                    + (f'{_f3(cool[-1]["coldest_k"] - 273.15)} °C after '
                       f'{_f3(cool[-1]["time_s"] / 3600)} h.' if cool else 'an unknown value.'))
        elif regime == 'at_ambient':
            text = (f'The coil is wound at {_f3(wc)} °C, already the surrounding temperature: it '
                    'neither cools nor warms.')
        else:
            text = (f'The coil is wound at no more than {_f3(wc)}'
                    ' °C (an upper bound: the strip exit temperature) and its hottest lap '
                    'falls to ' + (f'{_f3(cool[-1]["hottest_k"] - 273.15)} °C after '
                                   f'{_f3(cool[-1]["time_s"] / 3600)} h.' if cool else
                                   'an unknown value.'))
        out['temperature'] = {
            'available': True, 'winding_c': wc, 'regime': regime,
            'times': [{'hours': c['time_s'] / 3600, 'hottest_c': c['hottest_k'] - 273.15,
                       'coldest_c': (c['coldest_k'] - 273.15 if c.get('coldest_k') is not None
                                     else None)}
                      for c in cool if c.get('hottest_k') is not None],
            'limits': [{'label': LIMIT_WORDS.get(r['limit'], r['limit']),
                        'c': r['limit_k'] - 273.15, 'at_winding': r.get('at_winding'),
                        'fall_text': _fall_below_words(r)}
                       for r in ct.get('limit_rows') or []],
            'text': text}
    return out


def _fall_below_words(r):
    """When the hottest lap falls below a coil limit, in plain words (one per outcome)."""
    t, st = r.get('time_to_fall_below_s'), r.get('time_to_fall_below_status')
    if st == 'COIL_WARMS_NOT_COOLS':
        return ('The coil is colder than its surroundings and warms up: a time to fall below '
                'this limit does not apply.')
    if st == 'AT_AMBIENT_ALREADY':
        return ('The coil is already at the surrounding temperature: a time to fall below this '
                'limit does not apply.')
    if st == 'BELOW_AT_WINDING' or (st is None and t == 0):
        return 'The coil is already below this limit when it is wound.'
    if isinstance(t, (int, float)):
        return f'The hottest lap falls below this limit after about {_f3(t / 3600)} h.'
    if st == 'LIMIT_BELOW_AMBIENT':
        return ('The limit is below the surrounding temperature, so the coil never gets '
                'there.')
    hold = r.get('longest_hold_time_s')
    return ('The hottest lap does not fall below this limit within the longest hold time you '
            'entered' + (f' ({_f3(hold / 3600)} h).' if isinstance(hold, (int, float)) else '.'))


LIMIT_WORDS = {'entering_final_pass': 'published limit entering the final pass',
               'leaving_final_pass': 'published limit leaving the final pass',
               'elongation_decay_above': 'above this the elongation decays (published)'}


def _alignment_view(result):
    tr = (result.get('width') or {}).get('troughs') or {}
    rows = []
    for side, words in (('entry_span', 'entry span'), ('exit_span', 'exit span')):
        t = tr.get(side)
        if not isinstance(t, dict) or t.get('lateral_compressive_stress_pa') is None or \
                'span_alignment' not in str(t.get('lateral_stress_basis')):
            continue
        crit = abs(t.get('trough_critical_lateral_stress_pa') or 0.0)
        if not crit:
            continue
        rows.append({'label': words, 'share': abs(t['lateral_compressive_stress_pa']) / crit,
                     'stress_kpa': t['lateral_compressive_stress_pa'] / 1e3,
                     'critical_kpa': crit / 1e3})
    if not rows:
        return {'available': False}
    top = max(rows, key=lambda r: r['share'])
    return {'available': True, 'rows': rows,
            'text': (f'In the {top["label"]} the roller alignment you entered gives a sideways '
                     f'stress of {_f3(top["stress_kpa"])} kPa, against '
                     f'{_f3(top["critical_kpa"])} kPa that starts troughs.'),
            'caveat': ('A computed sideways stress is not a prediction that the foil wrinkles; '
                       'below the line troughs are not excluded by other causes.')}


def _gauge_loop_view(result):
    fg = result.get('foil_gauge_control')
    if not _good(fg) or not isinstance(fg.get('sensitivities'), dict):
        return {'available': False}
    pc = fg['sensitivities'].get('percent') or {}
    rows = [(f'per MPa of entry tension', pc.get('entry_tension_percent_per_mpa')),
            (f'per MPa of exit tension', pc.get('exit_tension_percent_per_mpa')),
            (f'per % of friction', pc.get('friction_percent_per_percent'))]
    rows = [{'label': a, 'value': b} for a, b in rows if isinstance(b, (int, float))]
    sr = fg.get('step_response') or {}
    step = sr.get('linear_no_limits') or {}
    reel = ((fg.get('reels') or {}).get('entry') or {})
    flags = set(fg.get('flags') or [])
    lp = fg.get('loop') or {}
    coil_rows = [r for r in lp.get('sensitivity_at') or []
                 if str(r.get('name', '')).endswith('coil_1x')]
    if 'LOOP_AMPLIFIES_COIL_FREQUENCY' in flags:
        loop_text = ('The simulated loop makes a once-per-revolution disturbance of a coil '
                     'larger.')
    elif coil_rows:
        loop_text = ('The simulated loop does not make a coil\'s once-per-revolution '
                     'disturbance larger.')
    else:
        # no coil diameter entered: the coil frequency was not checked (absence of the flag
        # is not a "no")
        loop_text = ('The coil\'s once-per-revolution frequency was not checked: no coil '
                     'diameter was entered.')
    if lp.get('stability_status') == 'MARGINALLY_STABLE':
        loop_text = ('The loop settings are stable, but only just (phase margin '
                     f'{_f3(lp.get("phase_margin_deg"))} degrees, gain margin '
                     f'{_f3(lp.get("gain_margin"))}): a disturbance rings for a long time. '
                     + loop_text)
    if sr.get('not_run'):
        settled_text = ('The 1 % entry gauge step was not simulated: '
                        + clean(sr.get('reason') or 'no time run') + '.')
    elif step.get('status') == 'SETTLED' and isinstance(step.get('settling_time_s'),
                                                         (int, float)):
        settled_text = ('A 1 % entry gauge step is corrected within the tension trim in about '
                        f'{_f3(step["settling_time_s"])} s.')
    else:
        settled_text = ('A 1 % entry gauge step needs no more than the allowed tension trim, '
                        'but the simulated loop does not settle it within the '
                        f'{_f3(step.get("horizon_s") or 20)} s run.')
    return {'available': True, 'rows': rows,
            'text': ('The gauge changes by ' + '; '.join(
                f'{_f3(r["value"])} % {r["label"]}' for r in rows) + '.') if rows else '',
            'loop_text': loop_text,
            'trim_text': ('There is no entry tension to trim: the tension trim cannot correct '
                          'a 1 % entry gauge step.'
                          if 'FOIL_GAUGE_NO_TENSION_TRIM_RANGE' in flags else
                          'The tension trim needed for a 1 % entry gauge step is not assessed.'
                          if 'FOIL_GAUGE_TENSION_TRIM_NOT_ASSESSABLE' in flags else
                          'A 1 % entry gauge step needs more than the allowed tension trim.'
                          if 'TENSION_TRIM_SATURATES_FOR_ONE_PERCENT_ENTRY_GAUGE' in flags else
                          settled_text),
            'reel_text': (f'The entry coil turns {_f3(reel["once_per_revolution_hz"])} times a '
                          'second at the start; its run-out makes a tension ripple of '
                          f'{_f3(reel["tension_ripple_pa"] / 1e3)} kPa.') if isinstance(
                reel.get('tension_ripple_pa'), (int, float)) else None,
            'caveat': ('The loop is the tool\'s own, not the plant\'s controller; the speed '
                       'effect on gauge is not the mill\'s speed effect.')}


# ============================================================================= the add-on cards
# One card pattern for every add-on result: a one-sentence takeaway, one chart, one "how to
# read this" line, details collapsed, a text alternative. A card appears only when its result
# exists; a quiet line names what else the tool could show and which group to fill in.
# ----------------------------------------------------------------- Phase 3a views (SPEC23 pkg 11)
# Numbers are read from the result; only units are changed for reading (N -> kN, m/s -> m/min).
def _f4(x):
    return _fixed(x, 4)


def _qty(value, unit):
    """A result value with its unit for a sentence (at most 4 significant figures)."""
    a = abs(value)
    if unit == 'N':
        return (f'{_f4(value / 1e6)} MN' if a >= 1e7 else f'{_f4(value / 1e3)} kN' if a >= 1e5
                else f'{_f4(value)} N')
    if unit == 'N m':
        return f'{_f4(value / 1e3)} kN·m' if a >= 1e4 else f'{_f4(value)} N·m'
    if unit == 'W':
        return f'{_f4(value / 1e6)} MW' if a >= 1e7 else f'{_f4(value / 1e3)} kW'
    if unit == 'm/s':
        return f'{_f4(value * 60)} m/min'
    if unit == 'N per chock':
        return f'{_f4(value / 1e3)} kN per chock'
    if unit == 'm':
        return f'{_f4(value * 1e6)} µm' if a < 1e-3 else f'{_f4(value * 1e3)} mm'
    return f'{_f4(value)} {unit}'


def _um(x):
    return f'{_f3(x * 1e6)} µm'


def _span(values, fmt, joiner=' to '):
    """'a to b' for two or more values (one value once), lowest first."""
    lo, hi = min(values), max(values)
    return fmt(lo) if fmt(lo) == fmt(hi) else f'{fmt(lo)}{joiner}{fmt(hi)}'


ML_ROWS = (('force', 'roll force', 'force', ('separating_force_n',)),
           ('torque', 'torque per work roll', 'torque', ('torque_per_work_roll_nm',)),
           ('roll_power', 'power at the rolls', 'roll power', ('roll_mechanical_power_w',)),
           ('motor_power', 'main-drive power', 'drive power', ('motor_power_w',)),
           ('roll_speed', 'roll speed', 'roll speed', ('roll_surface_speed_m_s',)),
           ('strip_speed', 'strip speed', 'strip speed', ('exit_speed_m_s',)),
           ('unwind', 'unwind reel tension', 'unwind', ('entry_reel_tension_n',)),
           ('rewind', 'rewind reel tension', 'rewind', ('exit_reel_tension_n',)),
           ('screw', 'screw load of the roll model', 'screw load',
            ('screw_load_from_roll_stack_n',)))
ML_CASE_WORDS = {'work_roll_diameter_m': 'work roll diameter',
                 'backup_roll_diameter_m': 'backup roll diameter', 'strip_width_m': 'strip width',
                 'entry_thickness_m': 'thickest entry gauge of the route',
                 'exit_thickness_m': 'thinnest exit gauge of the route',
                 'exit_coil_mass_kg': 'exit coil mass',
                 'exit_coil_outer_diameter_m': 'exit coil diameter',
                 'entry_coil_outer_diameter_m': 'entry coil diameter',
                 'entry_coil_mass_kg': 'entry coil mass',
                 'exit_coil_core_diameter_m': 'exit coil core',
                 'bending_force_n_per_chock': 'bending for a flat strip (roll model)',
                 'screw_position_difference_m': 'tilt for a level strip (roll model)'}
ML_NOT_WORDS = {'NOT_EVALUATED_LIMIT_NOT_ENTERED': 'not checked: no limit entered',
                'NOT_EVALUATED_NO_BITE': 'not checked: no roll-gap result for this pass',
                'NOT_EVALUATED_REGENERATIVE_LIMIT_UNKNOWN': 'not checked: the rolls brake here '
                'and no braking limit is known',
                'NOT_EVALUATED_NO_MODEL': 'not checked: needs the roll drawings',
                'NOT_EVALUATED_ROLL_STACK_UNDECIDED': 'not checked: the roll model gave no '
                'value at one of its two levels',
                'NOT_EVALUATED_ENTRY_COIL_MASS_UNKNOWN': 'not checked: the entry coil mass needs '
                'its core diameter',
                'NOT_EVALUATED_COIL_NOT_ENTERED': 'not checked: no coil entered',
                'OUTSIDE_ENTERED_POWER_CURVE': 'not checked: the roll speed lies beyond the '
                'power table entered (it is never extended)'}
ML_WITHIN = ('WITHIN_DECLARED_LIMIT', 'FITS_A_DECLARED_SPOOL')
ML_OUTSIDE = ('OUTSIDE_DECLARED_LIMIT', 'BELOW_DECLARED_MINIMUM', 'NO_MATCHING_SPOOL')
# SPEC23 package 7: the screw load of a case with a tilt, wedge or off-centre strip
ML_FULL_LENGTH_WORDS = (' (the full-length roll model with your tilt, wedge or strip position; '
                        'both screws together)')
ML_CLOSE_FRACTION = 0.10      # SPEC23 package 11: a margin under 10 % of the limit is "close"
LEVEL_WORDS = {'pointwise': 'pointwise level', 'kernel': 'kernel level',
               'pointwise_with_entry_tension': 'with the entry-tension term'}
ML_CAVEAT = ('A rule check against the data sheet as you entered it: no physics is added and the '
             'limits themselves are not checked. One steady speed per pass; threading and speed '
             'changes are not checked.')


def _ml_limit_words(c):
    if c['check'] == 'minimum':
        what = ('lowest steady tension' if 'reel' in str(c.get('quantity')) else 'smallest')
        return f'the data sheet\'s {what} of {_qty(c["limit"], c["unit"])}'
    if c['check'] == 'power_curve':
        return f'the {_qty(c["limit"], c["unit"])} the drive gives at that speed'
    if c['check'] == 'range':
        lo, hi = c['range']
        return f'the data sheet\'s {_qty(lo, c["unit"])} to {_qty(hi, c["unit"])}'
    return f'the data sheet\'s {_qty(c["limit"], c["unit"])}'


def _ml_check_words(c, what, names=None):
    """One check in plain words (``what``: the quantity's name)."""
    st = c['status']
    if c.get('levels'):
        lv = c['levels']
        vals = '; '.join(f'{_qty(lv[n]["value"], c["unit"])} '
                         + (names[n] if names else f'at the {LEVEL_WORDS[n]}')
                         for n in mlim.STACK_LEVELS if isinstance(lv.get(n), dict)
                         and lv[n].get('value') is not None)
        verdict = (('within for both estimates' if names else 'within at both levels')
                   if st in ML_WITHIN else ('outside for an estimate' if names else
                                            'outside at a level')
                   if st in ML_OUTSIDE else ML_NOT_WORDS.get(st, 'not checked'))
        return (f'{what}: {vals or "no value"}, against {_ml_limit_words(c)}: {verdict}'
                if c.get('limit') is not None or c.get('range') else f'{what}: {verdict}')
    if st in ML_NOT_WORDS or c.get('value') is None:
        return (f'{what} {_qty(c["value"], c["unit"])}: ' if c.get('value') is not None
                else f'{what}: ') + ML_NOT_WORDS.get(st, 'not checked')
    v = _qty(c['value'], c['unit'])
    lim = _ml_limit_words(c)
    mf = c.get('margin_fraction')
    pct = f', {_f3(abs(mf) * 100)} % of the limit' if mf is not None else ''
    if st in ML_WITHIN:
        return f'{what} {v}: within {lim}' + (f' ({_f3(mf * 100)} % to spare)'
                                              if mf is not None else '')
    if st == 'BELOW_DECLARED_MINIMUM':
        return f'{what} {v}: below {lim} (short by {_qty(-c["margin"], c["unit"])}{pct})'
    return f'{what} {v}: above {lim} (over by {_qty(-c["margin"], c["unit"])}{pct})'


def _ml_class(c):
    st = c['status']
    if st in ML_OUTSIDE:
        return 'outside'
    if st in ML_WITHIN:
        mf = c.get('margin_fraction')
        if mf is None and c.get('levels'):
            fr = [x.get('margin_fraction') for x in c['levels'].values()
                  if isinstance(x, dict) and x.get('margin_fraction') is not None]
            mf = min(fr) if fr else None
        return 'close' if mf is not None and mf < ML_CLOSE_FRACTION else 'within'
    return 'not_checked'


def _ml_fraction(c):
    if c.get('margin_fraction') is not None:
        return c['margin_fraction']
    fr = [x.get('margin_fraction') for x in (c.get('levels') or {}).values()
          if isinstance(x, dict) and x.get('margin_fraction') is not None]
    return min(fr) if fr else None


ML_SAME_PASS_KEYS = ('entry_thickness_m', 'exit_thickness_m', 'exit_speed_m_s',
                     'entry_tension_pa', 'exit_tension_pa')


def _ml_passes(result, ml):
    """The pass rows of the rule check, each pass once: a schedule row that is the pass where
    the bands show (the same gauges, speed and tensions in the inputs, and every check it shares
    with the case pass equal in status and value) is dropped; the case pass row is kept."""
    ps = ml['passes']
    case = next((p for p in ps if p.get('label') in CASE_PASS_LABELS), None)
    inp = result.get('inputs') or {}
    cp = inp.get('pass') or {}
    rows = {r.get('label'): r for r in inp.get('schedule') or [] if isinstance(r, dict)}
    if case is None:
        return ps

    def checks(p):
        return {(c.get('quantity'), c.get('check')): (c.get('status'), c.get('value'))
                for c in p.get('checks') or []}
    cc = checks(case)
    out = []
    for p in ps:
        r = rows.get(p.get('label'))
        if p is not case and r is not None and all(
                r.get(k) == cp.get(k) for k in ML_SAME_PASS_KEYS):
            pc = checks(p)
            shared = set(pc) & set(cc)
            if shared and all(pc[k] == cc[k] for k in shared):
                continue
        out.append(p)
    return out


def _mill_limits_view(result):
    """SPEC23 package 1 in plain words: every pass against the entered data sheet."""
    ml = result.get('mill_limits')
    if not isinstance(ml, dict) or ml.get('not_supplied') or not isinstance(
            ml.get('passes'), list):
        return {'available': False}
    rs_ = (result.get('width') or {}).get('roll_stack') if isinstance(result.get('width'),
                                                                        dict) else None
    plain = {n: x[1] for n, x in _level_plain(rs_).items()} if isinstance(rs_, dict) else None
    rows, cells_all, shown = [], [], set()
    for p in _ml_passes(result, ml):
        by = {}
        for c in p.get('checks') or []:
            for rid, _, _, qs in ML_ROWS:
                if c.get('quantity') in qs:
                    by.setdefault(rid, []).append(c)
        cells = {}
        for rid, what, _, _ in ML_ROWS:
            cs = by.get(rid)
            if not cs:
                continue
            if any(c['status'] != 'NOT_EVALUATED_LIMIT_NOT_ENTERED' for c in cs):
                shown.add(rid)
            ev = [c for c in cs if _ml_class(c) != 'not_checked']
            worst = min(ev, key=lambda c: (_ml_fraction(c) if _ml_fraction(c) is not None
                                           else 0.0)) if ev else cs[0]
            cell = {'class': _ml_class(worst), 'fraction': _ml_fraction(worst),
                    'tip': f'{p["label"]}: ' + '; '.join(_ml_check_words(
                        c, what + (ML_FULL_LENGTH_WORDS if c.get('load_from') == 'full_length'
                                   else ''), plain) for c in cs),
                    'check': worst}
            cells[rid] = cell
            cells_all.append((p['label'], rid, what, worst, cell['class']))
        rows.append({'label': p['label'], 'cells': cells})
    cols = [{'id': rid, 'label': what, 'short': short} for rid, what, short, _ in ML_ROWS
            if rid in shown]
    for r in rows:
        r['cells'] = [dict({k: v for k, v in r['cells'][c['id']].items() if k != 'check'},
                           col=c['id']) if c['id'] in r['cells'] else
                      {'col': c['id'], 'class': 'none', 'fraction': None,
                       'tip': f'{r["label"]}: {c["label"]} not formed for this pass'
                              + (' (the roll model covers the pass where the bands show)'
                                 if c['id'] == 'screw' else '')} for c in cols]
        # SPEC28 package 8: each value with its pass, its limit and its share (the fraction the
        # bar draws), each pass with its worst share (the smallest)
        r['pass_id'] = pass_id(r['label'])
        for cell in r['cells']:
            cell.update(pass_id=r['pass_id'], limit_id=cell['col'], share=cell['fraction'])
        shares = [cell['fraction'] for cell in r['cells'] if _isnum(cell['fraction'])
                  and cell['class'] in ('within', 'close', 'outside')]
        r['worst_share'] = min(shares) if shares else None
    unchecked = [what for rid, what, _, _ in ML_ROWS if rid not in shown
                 and any(x[1] == rid for x in cells_all)]
    cw = (ml.get('case_wide') or {}).get('checks') or []
    case_lines, case_ev, pairs = [], [], {}
    for c in cw:
        if c['status'] != 'NOT_EVALUATED_LIMIT_NOT_ENTERED' or c.get('levels'):
            # SPEC30 package 10: a roll set's two rolls of a pair are two rows, each naming its
            # roll (``roll``)
            pairs.setdefault((c.get('quantity'), c.get('roll')), []).append(c)
    for (qty, roll), cs in pairs.items():
        what = ML_CASE_WORDS.get(qty, mlim.WORDS.get(qty, 'a limit'))
        if roll in ('top', 'bottom'):
            what = f'{what} of the {roll} roll'
        cap = what[:1].upper() + what[1:]
        lo = [c for c in cs if c['check'] == 'minimum']
        hi = [c for c in cs if c['check'] == 'maximum']
        if len(cs) == 2 and lo and hi and all(c['status'] in ML_WITHIN for c in cs) and \
                lo[0].get('value') is not None:
            case_lines.append(f'{cap} {_qty(lo[0]["value"], lo[0]["unit"])}: within the data '
                              f'sheet\'s {_qty(lo[0]["limit"], lo[0]["unit"])} to '
                              f'{_qty(hi[0]["limit"], hi[0]["unit"])}.')
        else:
            # the two estimates named as on the rolls card (the engine's level names stay in
            # the report)
            case_lines += [_ml_check_words(c, cap, plain) + '.' for c in cs]
        case_ev += [(None, None, what, c, _ml_class(c)) for c in cs
                    if _ml_class(c) != 'not_checked']
    case_unchecked = list(dict.fromkeys(
        ML_CASE_WORDS.get(c.get('quantity'), 'a limit') for c in cw
        if c['status'] == 'NOT_EVALUATED_LIMIT_NOT_ENTERED' and not c.get('levels')))
    evaluated = [x for x in cells_all + case_ev if x[4] != 'not_checked']
    outside = [x for x in evaluated if x[4] == 'outside']
    if not evaluated:
        text = ('No pass could be checked against the data sheet: '
                + (ML_NOT_WORDS.get(cells_all[0][3]['status'], 'not checked') if cells_all
                   else 'nothing was entered') + '.')
    else:
        pool = outside or evaluated
        worst = min(pool, key=lambda x: _ml_fraction(x[3]) if _ml_fraction(x[3]) is not None
                    else 0.0)
        label, _, what, c, _ = worst
        where = f'on the pass {label} ' if label else ''
        if outside:
            if c['check'] == 'minimum' and 'reel' in what:
                reel = what.split(' reel')[0]
                tail = (f'{where}the {reel} reel would have to hold {_qty(c["value"], c["unit"])}'
                        f'; it holds {_qty(c["limit"], c["unit"])} or more')
            elif c.get('levels') or c['check'] == 'range':
                tail = f'{where}' + _ml_check_words(c, 'the ' + what)
            else:
                tail = (f'{where}the {what} would be {_qty(c["value"], c["unit"])}, above '
                        f'{_ml_limit_words(c)}')
            text = (f'{len(outside)} of the {len(evaluated)} checked values lie outside the '
                    f'mill\'s data sheet; the furthest: {tail}.')
        else:
            mf = _ml_fraction(c)
            text = ('Every checked value lies within the mill\'s data sheet; the closest: the '
                    f'{what} {where.strip()}'
                    + (f', {_f3(mf * 100)} % from its limit.' if mf is not None else '.'))
    return {'available': True, 'columns': cols, 'rows': rows, 'text': text,
            'case_lines': case_lines,
            'unchecked_text': ('Not checked, no limit entered: ' + ', '.join(
                unchecked + case_unchecked) + '.') if unchecked or case_unchecked else None,
            'flag_lines': [FLAGS[f][0] for f in ml.get('flags') or [] if f in FLAGS
                           and f not in ('MILL_LIMITS_CHECKED',)],
            'caveat': ML_CAVEAT}


# the roll model at its feedback levels (SPEC23 packages 3, 4, 6, 7, 8)
STACK_LEVELS = ('pointwise', 'kernel')
STACK_CAVEAT = ('Both estimates are shown because the tool does not know which holds: strip '
                'tension acts on the gauge, and nobody has measured how strongly for this case. '
                'Nothing here changes the shortlist.')
EDGE_STATUS_WORDS = {'TIGHT_EDGE': 'tight', 'TIGHT_EDGE_ABOVE_ENTERED_LIMIT':
                     'tight, above the limit you entered', 'EDGE_AT_MEAN_TENSION':
                     'at the mean tension', 'LOOSE_EDGE': 'loose'}
# (the two outside-the-model words are worded in the edge sentence itself)
HELD_RESULT_WORDS = {'screw_load': 'the screw load', 'screw_position': 'the screw position',
                     'centre_gauge': 'the centre gauge'}


def _lv(sec, name):
    d = (sec.get('levels') or {}).get(name)
    return d if isinstance(d, dict) else {}


def _level_plain(sec):
    """{level: (chart label, full plain name)} of the two feedback levels by what they mean: the
    level with the larger feedback stiffness is the one where strip tension acts strongly on the
    gauge (read from the result, never assumed)."""
    k = {n: _lv(sec, n).get('feedback_stiffness_per_width_pa') for n in STACK_LEVELS}
    if all(isinstance(v, (int, float)) for v in k.values()) and k['pointwise'] != k['kernel']:
        strong = max(STACK_LEVELS, key=lambda n: k[n])
        return {n: (('if strip tension acts strongly on the gauge',) * 2 if n == strong else
                    ('if it acts weakly', 'if strip tension acts weakly on the gauge'))
                for n in STACK_LEVELS}
    return {n: (f'estimate {i + 1}', f'estimate {i + 1} of the roll model')
            for i, n in enumerate(STACK_LEVELS)}


ONSET_RANGE_WORDS = {'bending': ('bending', 1e-3, ' kN per chock'),
                     'added_camber': ('added work-roll crown', 1e6, ' µm'),
                     'strip_width': ('strip width', 1.0, ' m')}


def _onset_words(kind, d1, d2, touching):
    """What changes the touching at the two levels, worded from the result's own ``rolls_touch``
    side and status (a search that found nothing in its range says so), or None."""
    ds = [d for d in (d1, d2) if isinstance(d, dict)]
    if len(ds) != 2:
        return None
    what, scale, unit = ONSET_RANGE_WORDS[kind]
    found = [d for d in ds if d.get('status') == 'FOUND' and d.get('value') is not None]
    if len(found) == 2 and found[0].get('rolls_touch') == found[1].get('rolls_touch'):
        touch_side = found[0]['rolls_touch']
        apart_side = 'above' if touch_side == 'below' else 'below'
        side = apart_side if touching else touch_side
        nums = _span([d['value'] * scale for d in found], _f3)
        rng = nums + unit
        if kind == 'strip_width':
            return f'a strip {"wider" if side == "above" else "narrower"} than about {rng}'
        if kind == 'added_camber':
            more = 'or more' if side == 'above' else 'or less'
            return f'with about {rng} {more} added work-roll crown (on the radius)'
        return f'{side} about {nums} kN of bending per chock'
    st = {d.get('status') for d in ds}
    rng = ds[0].get('range') or []
    span = (f' ({_f3(rng[0] * scale)} to {_f3(rng[1] * scale)}{unit})' if len(rng) == 2
            else '')
    if st == {'GAP_OPEN_THROUGHOUT_RANGE'}:
        return ('', f'no {what} in the range searched{span} makes them touch')
    if st == {'ROLLS_TOUCH_THROUGHOUT_RANGE'}:
        return ('', f'no {what} in the range searched{span} parts them')
    return ('', f'the two estimates disagree on the {what}')


def _stack_profile(base, centre_m):
    """The exit gauge across the strip from a half-model state, mirrored about the strip
    centre (the half model is symmetric): barrel positions and gauges of the strip slices."""
    pr = (base or {}).get('profile') or {}
    xs, on, hs = pr.get('x_m') or [], pr.get('on_strip') or [], pr.get('exit_gauge_m') or []
    pts = [(x, h) for x, o, h in zip(xs, on, hs) if o and h is not None]
    if len(pts) < 2:
        return None
    left = [(centre_m - x, h) for x, h in reversed(pts)]
    right = [(centre_m + x, h) for x, h in pts]
    if left[-1][0] == right[0][0]:
        right = right[1:]
    both = left + right
    return {'z_m': [z for z, _ in both], 'gauge_m': [h for _, h in both]}


def _stack_state(d):
    """(kind, state) of one level: the full-length state when the full-length model is in use
    (a tilt, a wedge or an off-centre strip), otherwise the half model's base; (None, None)
    when the level gave no converged state. With the full-length model in use the half model's
    base never stands in for a full-length state that was not formed."""
    if brs.full_length_applies(d):
        _, st, _ = brs.operating_state(d)
        return ('full', st) if st is not None else (None, None)
    b = d.get('base')
    if d.get('status') == 'COMPUTED' and isinstance(b, dict) and b.get('status') == 'CONVERGED':
        return 'half', b
    return None, None


def _crowns(kind, st):
    return ([st['crown_25_mm_m']] if kind == 'half' else
            [x for x in (st.get('crown_25_mm_near_m'), st.get('crown_25_mm_far_m'))
             if x is not None])


def _sign(x):
    return ('+' if x > 0 else '−' if x < 0 else '') + _f3(abs(x))


# Resolutions of the roll-stack view's numbers (lesson 11: no rounding-level number in a
# sentence): a value smaller than its unit's step is zero in words, and no value is printed
# finer than its step. Display rules, not physics.
STEP_UM_TILT = 0.01         # screw position difference (tilt), µm
STEP_UM_GAUGE = 0.001       # crown, edge drop, wedge on the gauge, µm
STEP_KN = 0.01              # kiss force, bending per chock, kN
STEP_MPA = 0.01             # edge tension, MPa
STEP_I_UNITS = 0.1          # flatness, I-units


def _res(x, step):
    """``x`` to 3 significant figures, never finer than ``step`` (a power of ten); a value
    smaller than ``step`` in size is '0' (no signed zero)."""
    if abs(x) < step:
        return '0'
    dec = max(0, round(-math.log10(step)))
    text = _fixed(x, 3)
    if '.' in text and len(text.split('.')[1]) > dec:      # one rounding, at the coarser of the two
        text = f'{x:.{dec}f}'
        text = text.rstrip('0').rstrip('.') if '.' in text else text
    return text


def _res_fmt(step):
    return lambda x: _res(x, step)


def _signed_fmt(step):
    """A signed value at ``step``: '+a' / '−a', and an unsigned '0' below the step."""
    def fmt(x):
        t = _res(abs(x), step)
        return t if t == '0' else ('+' if x > 0 else '−') + t
    return fmt


def _um_gauge(x):
    return f'{_res(x * 1e6, STEP_UM_GAUGE)} µm'


def _kiss_bending(sec, states, ok):
    """The bending per chock (N) each formed state was computed with, read from the result: the
    half model's state carries its own; a full-length state was formed at the section's bending
    in use. [] when the result does not hold it for every formed state."""
    out = []
    for n in ok:
        kind, st = states[n]
        b = st.get('bending_n_per_chock') if kind == 'half' else None
        if b is None:
            b = sec.get('bending_in_use_n_per_chock')
        if not isinstance(b, (int, float)) or isinstance(b, bool):
            return []
        out.append(b)
    return out


def _flat_touch_words(lv, ok, bf):
    """' At that bending the rolls no longer touch.' (or ' still touch.') when, at both levels,
    the bending for a flat strip and the bending where the touching stops were both found and
    put the flat strip on the same side; '' otherwise (nothing said that the result does not
    hold)."""
    if len(ok) != 2 or not bf or not all(b.get('status') == 'FOUND' for b in bf):
        return ''
    sides = set()
    for n, b in zip(ok, bf):
        o = (lv[n].get('kiss_onset') or {}).get('bending') or {}
        v, side, x = o.get('value'), o.get('rolls_touch'), b.get('bending_n_per_chock')
        if o.get('status') != 'FOUND' or side not in ('below', 'above') or \
                not isinstance(v, (int, float)) or not isinstance(x, (int, float)):
            return ''
        sides.add(x < v if side == 'below' else x > v)
    if len(sides) != 1:
        return ''
    return (' At that bending the rolls still touch.' if sides.pop() else
            ' At that bending the rolls no longer touch.')


# SPEC30 package 10: results made with flat rolls say so once per table (a line in the table's
# notes, its tooltip a short explanation), and on the roll-stack card. The full list of the
# published crowns with their sources stays in the report and in docs/band-app.md.
FLAT_ROLLS_LINE = 'Made with flat rolls (no ground camber entered)'
FLAT_ROLLS_TIP = ('No ground camber is entered, so the rolls are taken as ground flat. A camber '
                  'changes the bending, the roll kiss and the flatness more than most inputs: '
                  'enter it from the grinding card. Published crowns for foil work rolls: 40 to '
                  '90 µm (diameter or radius not stated). A reference, not your rolls.')


def flat_rolls_view(result):
    """{'line', 'tip'} when the roll stack of ``result`` was solved with no ground camber
    entered (``width.roll_stack.cambers.ground_camber``), else None."""
    w = result.get('width') if isinstance(result.get('width'), dict) else {}
    gc = (((w.get('roll_stack') or {}) if isinstance(w.get('roll_stack'), dict) else {})
          .get('cambers') or {}).get('ground_camber')
    if not isinstance(gc, dict) or gc.get('entered') is not False or not gc.get('sentence'):
        return None
    return {'line': FLAT_ROLLS_LINE, 'tip': FLAT_ROLLS_TIP}


# SPEC30 package 12: the one-sided part of a pass (the full-length roll model's own facts,
# ``setup_check.full_length``) in one line under the set-up table, its tooltip the full sentence;
# for a symmetric entered header, that there is no one-sided part (no place named)
ONE_SIDED_LEAD = 'One-sided part, not in these rows'
ONE_SIDED_STANDING = 'A screening estimate, not compared with a mill.'
NO_ONE_SIDED_LINE = 'No one-sided part: the header cools both sides alike'
NO_ONE_SIDED_TIP = ('The header you entered is symmetric about the strip centre (its roll growth '
                    'matches its mirror within 0.01 µm), so the rows hold the whole roll model.')
OFF_CENTRE_TAG = 'strip off centre'


def _one_sided_pass(p):
    """{'line', 'tip'} of one pass of ``setup_check.full_length``, from its pointwise level
    (else the kernel one), as the engine's sentence reads it."""
    k = 'pointwise' if 'pointwise' in (p.get('levels') or {}) else 'kernel'
    f = (p.get('levels') or {}).get(k) or {}
    t, kn, kf = (f.get('tilt_for_level_strip_m'), f.get('kiss_force_near_side_n'),
                 f.get('kiss_force_far_side_n'))
    found = _isnum(t) and f.get('tilt_for_level_strip_status') == 'FOUND'
    bits = [f'tilt for a level strip {js_sig(abs(t) * 1e6, 2)} µm' if found
            else 'no tilt found for a level strip']
    tip = 'The full-length roll model ' + (f'needs {scheck.q(abs(t), "m")} tilt for a level '
                                           'strip' if found else
                                           'finds no tilt for a level strip')
    if _isnum(kn) and _isnum(kf):
        if kn <= 0 and kf <= 0:
            bits.append('the rolls do not touch outside the strip')
            tip += ', and the rolls do not touch outside the strip'
        else:
            bits.append(f'the rolls touch with {js_sig(kn / 1e3, 3)} kN near, '
                        f'{js_sig(kf / 1e3, 3)} kN far')
            tip += (f', and the rolls touch outside it with {scheck.q(kn, "N")} near '
                    f'(nozzle 1 end) and {scheck.q(kf, "N")} far')
    why = [w for w in p.get('reason_words') or [] if isinstance(w, str) and w]
    tip += '.' + (f' Reason: {_and_words(why)}.' if why else '') + ' ' + ONE_SIDED_STANDING
    return {'pass_id': pass_id(p['label']), 'short': _short(p['label']),
            'line': f'{ONE_SIDED_LEAD}: ' + '; '.join(bits), 'tip': clean(tip)}


def one_sided_view(result):
    """SPEC30 package 12: the one-sided facts of a set-up result in plain words, or None.
    With ``setup_check.full_length`` (the full-length roll model applies on a checked pass):
    ``kind`` 'one_sided' and per pass a line and its tooltip. Without it, for an entered header
    whose ``width.thermal_steady.one_sided`` stores no difference (0.0 and no place): ``kind``
    'symmetric', one line that there is no one-sided part. Otherwise None (nothing shown)."""
    sc_ = result.get('setup_check')
    if not isinstance(sc_, dict):
        return None
    fl = sc_.get('full_length')
    if isinstance(fl, dict) and fl.get('passes'):
        return {'kind': 'one_sided',
                'passes': [_one_sided_pass(p) for p in fl['passes']
                           if isinstance(p, dict) and p.get('label')]}
    w = result.get('width') if isinstance(result.get('width'), dict) else {}
    th = w.get('thermal_steady') if isinstance(w.get('thermal_steady'), dict) else {}
    os_ = th.get('one_sided')
    if isinstance(os_, dict) and os_.get('largest_mirror_difference_m') == 0.0 and \
            os_.get('at_m') is None:
        return {'kind': 'symmetric', 'line': NO_ONE_SIDED_LINE, 'tip': NO_ONE_SIDED_TIP}
    return None


def roll_set_view(result):
    """The rolls in the mill today (``result.roll_set``, SPEC30 packages 9 and 10) in plain
    words, without repeating what the mark rule's evidence line says: ``cause_lines`` (only a
    fact that line does not carry: a work-roll pair not matched), ``card_lines`` (the mean the
    roll model takes, for the roll-model card), the marks in words; {'available': False}
    without a roll set. The equal-compliance diameter stays in the result and the report."""
    rs = result.get('roll_set')
    if not isinstance(rs, dict):
        return {'available': False}
    marks = []
    for m in rs.get('marks') or []:
        if m.get('mark') == bd.BACKUP_PAIR_MARK:
            marks.append({'mark': m['mark'], 'words': (
                f'The two backup rolls differ by {m["apart_fraction"] * 100:.3g} %, more than '
                f'the {m["tolerance_fraction"] * 100:g} % the mark rule allows around one '
                'diameter: both rolls are tested.')})
        elif m.get('mark') == bd.WORK_PAIR_MARK:
            marks.append({'mark': m['mark'], 'words': (
                f'The work rolls differ by {m["difference_m"] * 1e6:.3g} µm, more than the '
                f'{m["limit_m"] * 1e6:g} µm of a matched pair: the roll gap takes their mean.')})
    b = list(rs.get('backup_roll_diameters_m') or [])
    card = ([f'Backup rolls {b[0] * 1e3:.4g} and {b[1] * 1e3:.4g} mm: the roll model takes '
             f'their mean, {(b[0] + b[1]) / 2 * 1e3:.4g} mm.'] if len(b) == 2 and b[0] != b[1]
            else [])
    return {'available': True,
            'cause_lines': [x['words'] for x in marks if x['mark'] == bd.WORK_PAIR_MARK],
            'card_lines': card, 'marks': marks, 'statement': clean(rs.get('statement') or ''),
            'backup_roll_diameters_m': b,
            'work_roll_diameters_m': rs.get('work_roll_diameters_m')}


# SPEC30 package 11: the part "Between the passes" of the set-up result, from the block
# ``setup_check.between_passes`` (formed only when waits are entered). One sentence, one chart and
# one how-to-read line; the table of passes and how it is computed under folds. Every number is
# the block's own (temperatures shown in °C, 3 figures, as the block's words write them).
BP_TITLE = 'Between the passes'
BP_HOW_TO_READ = ('Each pass rises from its entry dot to its exit dot; a dashed fall is a wait '
                  'you entered, cooled by the tool\'s own coil model (not compared with a mill).')
BP_HOW = ('A pass after a wait enters at the coil\'s mean temperature after that wait, from the '
          'tool\'s own coil cooling; the hottest point is in the table.',
          'Each pass then rises by its own strip temperature rise, computed at the entry '
          'temperature you entered.')
BP_NEEDS = {'width_model.coil_thermal': ('coil_surface_htc', 'the coil cooling inputs under '
                                         '"The coil"'),
            'width_model.coil_thermal.interlayer_gap_m': ('coil_gap',
                                                          'the gap between the laps'),
            'width_model.coil': ('coil_inner', 'the wound coil\'s radii'),
            'process.heating': (None, 'the strip temperatures of the passes (they need the oil '
                                      'inputs)')}
BP_SOURCE_WORDS = {'chain': 'After a wait', 'entered': 'As you entered'}
WITH_WAITS_WORDS = 'after the waits you entered'
BP_LIMIT_IDS = ('entering_final_pass', 'leaving_final_pass')


def _bp_c(k):
    """A temperature in K as °C, the block's own words (``between_passes.temperature_words``)."""
    return bpw.temperature_words(k)


def _bp_block(result):
    sc_ = result.get('setup_check') if isinstance(result, dict) else None
    blk = sc_.get('between_passes') if isinstance(sc_, dict) else None
    return blk if isinstance(blk, dict) else None


def _bp_wait(e):
    """A wait in the table's words: '4 h', '0 (straight on)', 'none' (no wait entered)."""
    w = e.get('wait_s')
    if w is None:
        return 'none'
    return bpw.wait_words(w)[len('after '):] if w else '0 (straight on)'


def _bp_sentence(blk):
    """The part's one sentence: the last pass that enters after a wait, against the published
    battery-foil limits where they apply."""
    chained = [e for e in blk.get('passes') or [] if e.get('source') == 'chain']
    if not chained:
        return 'No pass enters after a wait: every pass enters at the strip temperature you entered.'
    lim = {x['limit']: x for x in blk.get('limits') or []}
    final = next(iter(lim.values()))['label'] if lim else None
    last = next((e for e in chained if e['label'] == final), chained[-1])
    t = (f'{last["pass_name"]} enters at {_bp_c(last["entry_temperature_k"])} '
         f'{bpw.wait_words(last["wait_s"])}')
    if last.get('exit_temperature_k') is None:
        return t + '; its exit is not computed.'
    t += f' and leaves at {_bp_c(last["exit_temperature_k"])}'
    ent, hot, lv = (lim.get('entering_final_pass'), lim.get('entering_final_pass_hottest'),
                    lim.get('leaving_final_pass'))
    if not (ent and lv) or ent['label'] != last['label']:
        return t + '.'
    word = {'WITHIN': 'within', 'ABOVE': 'above'}
    if hot and hot.get('verdict') != ent.get('verdict'):
        going = (f'within the published {_bp_c(ent["limit_k"])} going in for the coil\'s mean, '
                 'above it at the hottest point')
    else:
        going = (f'{word.get(ent["verdict"], "not judged against")} the published '
                 f'{_bp_c(ent["limit_k"])} going in')
    coming = (f'{word.get(lv["verdict"], "not judged against")} the published '
              f'{_bp_c(lv["limit_k"])} coming out')
    return f'{t}: {going}, {coming}.'


def between_passes_chart(blk):
    """The step chart of the part: per pass of the route its entry dot and its exit dot on the
    line "In the pass"; a wait entered is a dashed fall from the exit of the pass before to the
    entry after it ("While the coil waits", a line without points of its own: the entry dot
    says the wait); the published lines entering and leaving the final pass where the block
    carries them (battery collector foil). Every y is a temperature of the block in °C."""
    rows = blk.get('passes') or []
    n = len(rows)
    pts, wait_line, ys = [], [], []
    prev = None
    for k, e in enumerate(rows, 1):
        pid = pass_id(e['label'])
        t_in = e['entry_temperature_k'] - bpw.C_TO_K
        if e.get('source') == 'chain':
            tip = (f'{e["pass_name"]} enters at {_bp_c(e["entry_temperature_k"])} '
                   f'{bpw.wait_words(e["wait_s"])} (hottest point '
                   f'{_bp_c(e["entry_temperature_hottest_k"])}).')
            if prev is not None and prev.get('exit_temperature_k') is not None:
                wait_line += [[r6(k - 1 + 0.25), r6(prev['exit_temperature_k'] - bpw.C_TO_K)],
                              [r6(k - 0.25), r6(t_in)], [r6(k), None]]
        else:
            tip = f'{e["pass_name"]} enters at {_bp_c(e["entry_temperature_k"])}, as you entered.'
        if pts:
            pts.append(_pt(k - 0.5, None))              # a gap between two passes
        pts.append(_pt(k - 0.25, t_in, tip, pid, at='entry'))
        ys.append(t_in)
        if e.get('exit_temperature_k') is not None:
            t_out = e['exit_temperature_k'] - bpw.C_TO_K
            pts.append(_pt(k + 0.25, t_out, f'{e["pass_name"]} leaves at '
                                             f'{_bp_c(e["exit_temperature_k"])}.', pid, at='exit'))
            ys.append(t_out)
        prev = e
    refs = []
    for x in blk.get('limits') or []:
        if x['limit'] in BP_LIMIT_IDS:
            v = x['limit_k'] - bpw.C_TO_K
            going = 'entering' if x['limit'] == 'entering_final_pass' else 'leaving'
            words_ = f'Published {_bp_c(x["limit_k"])}, {going} the final pass'
            refs.append({'id': x['limit'], 'value': v, 'dash': 'dashed',
                         'colour': 'orange' if going == 'entering' else 'red',
                         'label': words_, 'tip': words_})
            ys.append(v)
    lo = math.floor((min(ys) - 5) / 10) * 10 if ys else 0
    hi = math.ceil((max(ys) + 5) / 10) * 10 if ys else 100
    series = [_ser('pass', 'In the pass', {'id': 'pass', 'shape': 'circle', 'fill': 'solid',
                                           'dash': 'solid', 'colour': 'ink'}, pts),
              _ser('wait', 'While the coil waits', {'id': 'wait', 'shape': 'line', 'fill': 'solid',
                                                     'dash': 'dashed', 'colour': 'blue'}, [],
                   line=wait_line)]
    waits = [f'Wait before {e["pass_name"]}: {_bp_wait(e)}.' for e in rows
             if e.get('source') == 'chain']
    return chart_complete(
        {}, 'between-passes', 'between_passes', 'value',
        _ax('passes of the route, in rolling order', '', lo=0.5, hi=n + 0.5,
            ticks=[{'value': k, 'label': e['pass_name'], 'pass_id': pass_id(e['label'])}
                   for k, e in enumerate(rows, 1)]),
        _ax('coil and strip temperature', '°C', lo=lo, hi=hi), series, refs,
        description='Coil and strip temperature along the route, with the waits you entered.',
        text_alternative=text_alt('Coil and strip temperature, pass by pass:', waits))


def _bp_table(blk):
    head = ('Pass', 'Wait before it', 'Enters at', 'Hottest point', 'Leaves at', 'Enters')
    rows, ids, kinds = [], [], []
    for e in blk.get('passes') or []:
        chain = e.get('source') == 'chain'
        rows.append([e['pass_name'],
                     _cell(_bp_wait(e) if chain else 'none', e['wait_s'] if chain else None, 's'),
                     _cell(_bp_c(e['entry_temperature_k']), e['entry_temperature_k'], 'K'),
                     _cell(_bp_c(e['entry_temperature_hottest_k']), e['entry_temperature_hottest_k'],
                           'K') if chain else _cell('–'),
                     _cell(_bp_c(e['exit_temperature_k']), e['exit_temperature_k'], 'K')
                     if e.get('exit_temperature_k') is not None else _cell('not computed'),
                     BP_SOURCE_WORDS['chain' if chain else 'entered'].lower()])
        ids.append(pass_id(e['label']))
        kinds.append('chain' if chain else 'entered')
    t = _ac_rows(head, rows, 'between-passes', (('pass', None), ('wait', 's'), ('entry', 'K'),
                                                 ('hottest', 'K'), ('exit', 'K'),
                                                 ('source', None)), ids)
    for it, k in zip(t['items'], kinds):
        it['kind'] = k
        it['pass_id'] = it['id']
    t['kinds'] = [{'id': k, 'words': BP_SOURCE_WORDS[k]} for k in ('chain', 'entered')
                  if k in kinds]
    return t


def between_passes_view(result):
    """SPEC30 package 11: the part "Between the passes" of a set-up result; {'available': False}
    without waits entered (no block)."""
    blk = _bp_block(result)
    if blk is None:
        return {'available': False}
    out = {'available': True, 'title': BP_TITLE, 'status': blk.get('status'), 'needs': [],
           'how_to_read': BP_HOW_TO_READ, 'chart': None, 'table': None, 'how': []}
    st = blk.get('status')
    if st == 'NOT_COMPUTED_NEEDS_INPUT':
        names, needs = [], []
        for m in blk.get('missing') or []:
            qid, w = BP_NEEDS.get(m.get('key'), (None, clean(m.get('name') or '')))
            names.append(w)
            if qid in QUESTION_BY_ID:
                needs.append({'question': qid, 'wording': QUESTION_BY_ID[qid].wording})
        out.update(sentence='The waits are not used: the tool needs ' + _and_words(names)
                   + '. Every pass enters at the strip temperature you entered.', needs=needs)
    elif st == 'NOT_APPLIED_TO_THE_PROPOSAL':
        out['sentence'] = bpw.PROPOSAL_WORDS
    elif st != 'COMPUTED':
        out['sentence'] = ('The waits could not be used, so every pass enters at the strip '
                           'temperature you entered.')
    else:
        ci = blk.get('coil_inputs') or {}
        how = list(BP_HOW) + [blk.get('exactness_sentence') or '']
        if ci:
            how.append(f'Coil cooling inputs: surface coefficient '
                       f'{scheck._g(ci["surface_htc_w_m2k"])} W/(m²·K), surroundings '
                       f'{_bp_c(ci["ambient_temperature_k"])}, gap between the laps '
                       f'{scheck.q(ci["interlayer_gap_m"], "m")}.')
        if blk.get('reference'):
            how.append(clean(blk['reference']))
        out.update(sentence=_bp_sentence(blk), chart=between_passes_chart(blk),
                   table=_bp_table(blk), how=[clean(x) for x in how if x],
                   exactness=blk.get('exactness'))
    json.dumps(out, allow_nan=False)
    return out


def recipe_waits_line(result):
    """SPEC30 package 11: one line in "The recipe, state by state" when waits are entered: the
    proposal is not chained (``waits_words``), or the record's strip temperatures are at the
    entry temperature you entered while its pass enters after a wait; '' otherwise."""
    rc = _rc_block(result)
    if not isinstance(rc, dict):
        return ''
    if rc.get('waits_words'):
        return clean(rc['waits_words'])
    blk = _bp_block(result)
    offs = bpw.offsets(blk) if blk else {}
    for lab in (rc.get('states') or {}):
        if lab in offs:
            e = next(x for x in blk['passes'] if x['label'] == lab)
            return (f'The strip temperatures here are at the entry temperature you entered; '
                    f'{e["pass_name"]} enters at {_bp_c(e["entry_temperature_k"])} '
                    f'{bpw.wait_words(e["wait_s"])} (see "{BP_TITLE}").')
    return ''


def _roll_stack_view(result):
    """SPEC23 packages 3, 4, 6-8 in plain words: the gauge across the width at both feedback
    levels (always together), the roll kiss, the onsets, bending and tilt, the edge."""
    w = result.get('width') if isinstance(result.get('width'), dict) else {}
    sec = w.get('roll_stack')
    if not isinstance(sec, dict) or sec.get('not_supplied'):
        return {'available': False}
    if sec.get('status') in ('FAILED', 'NOT_ASSESSABLE'):
        return {'available': False, 'reason': clean(sec.get('reason') or sec.get('error'))}
    names = _level_plain(sec)
    lv = {n: _lv(sec, n) for n in STACK_LEVELS}
    states = {n: _stack_state(lv[n]) for n in STACK_LEVELS}
    ok = [n for n in STACK_LEVELS if states[n][1] is not None]
    missing = [n for n in STACK_LEVELS if states[n][1] is None]

    def why(n):
        r = (brs.operating_state(lv[n])[2] if brs.full_length_applies(lv[n])
             else lv[n].get('reason'))
        return f' ({clean(str(r).rstrip("."))})' if r else ''
    miss_words = '; '.join('the other estimate of the roll model could not be formed here'
                           + why(n) for n in missing)
    if not ok:
        return {'available': False, 'reason': miss_words}
    full = any(states[n][0] == 'full' for n in ok)
    # the searches below (bending, onsets, heredity, the loop) exist in the symmetric model only
    sym = (' in the symmetric model (without the tilt, wedge or strip offset)'
           if any(brs.full_length_applies(lv[n]) for n in STACK_LEVELS) else '')
    crowns = [c for n in ok for c in _crowns(*states[n])]
    kiss = [states[n][1]['kiss_force_n'] for n in ok]
    lead = ('Depending on how strongly strip tension acts, which nobody has measured for this '
            'case, ' if len(ok) == 2 else 'With only one of the two estimates formed, ')
    where = (' at the two strip edges' if full else '')
    text = (lead + 'the gauge at the strip centre is ' + (
        f'between {_span([c * 1e6 for c in crowns], _res_fmt(STEP_UM_GAUGE), " and ")} µm '
        if len(crowns) > 1 else f'{_um_gauge(crowns[0])} ')
        + f'thicker than 25 mm from the edge{where}')
    touch = [k > 0 for k in kiss]
    if all(touch):
        text += (', and the work rolls touch outside the strip (the roll kiss) with '
                 f'{_span([k / 1e3 for k in kiss], _res_fmt(STEP_KN))} kN in total (both '
                 'sides).')
    elif not any(touch):
        text += ', and the work rolls stay apart outside the strip.'
    else:
        text += (', and the work rolls touch outside the strip in one estimate only ('
                 + ', '.join(f'{_res(k / 1e3, STEP_KN)} kN {names[n][1]}'
                             for n, k in zip(ok, kiss))
                 + ').')
    if missing:
        text += ' ' + miss_words[:1].upper() + miss_words[1:] + '.'
    # what this means for the mill: at most four lines, each a range over the two levels; the
    # touching first, at the bending the states were computed with (the result's own value),
    # then where it stops, then the bending for a flat strip
    meaning = []
    bend = _kiss_bending(sec, states, ok)
    at = (f'At the bending in use on this pass, '
          f'{_span([b / 1e3 for b in bend], _signed_fmt(STEP_KN))} kN per chock, the work rolls '
          if bend else 'The work rolls ')
    if all(touch):
        meaning.append(f'{at}touch outside the strip with '
                       f'{_span([k / 1e3 for k in kiss], _res_fmt(STEP_KN))} kN in total (both '
                       'sides).')
    elif not any(touch):
        meaning.append(f'{at}stay apart outside the strip.')
    else:
        meaning.append(f'{at}touch outside the strip in one estimate only.')
    onset_at = len(meaning)
    bf = [lv[n].get('bending_for_flat_low_order') or {} for n in ok]
    bline = None
    if len(ok) == 2 and all(b.get('status') == 'FOUND' for b in bf):
        rng = bf[0].get('range_n_per_chock') or []
        bline = (f'A flat strip needs '
                 f'{_span([b["bending_n_per_chock"] / 1e3 for b in bf], _signed_fmt(STEP_KN))} '
                 'kN of bending per chock' + sym + (
                     f'; your data sheet allows {_sign(rng[0] / 1e3)} to {_sign(rng[1] / 1e3)}'
                     if bf[0].get('range_source') == 'mill_limits' and len(rng) == 2 else
                     ' (no bending range entered: the tool searched its own range)'))
    elif len(ok) == 2 and bf and all(b.get('status') for b in bf):
        bwords = {'BEYOND_MAXIMUM_BENDING': 'more than the largest bending of the range',
                  'BEYOND_MINIMUM_BENDING': 'less than the most negative bending of the range',
                  'NOT_FOUND_IN_RANGE': 'no bending in the range searched',
                  'NOT_CONVERGED': 'no answer (the roll model did not settle)'}
        bline = 'A flat strip needs ' + ' or '.join(dict.fromkeys(
            bwords.get(b.get('status'), 'no answer') for b in bf)) + sym
    tl = [(lv[n].get('full_length') or {}).get('tilt_for_level_strip') or {} for n in ok]
    if len(ok) == 2 and all(t.get('status') == 'FOUND' for t in tl):
        tv = [t['screw_position_difference_m'] * 1e6 for t in tl]
        tw = (('no tilt is needed to level it (the tilt that would comes out below '
               f'{_f3(STEP_UM_TILT)} µm)') if all(abs(x) < STEP_UM_TILT for x in tv) else
              'a tilt of ' + _span(tv, _signed_fmt(STEP_UM_TILT))
              + ' µm (far side minus near side) would level it')
        bline = (bline + '; ' + tw) if bline else tw[:1].upper() + tw[1:]
    lb = ((w.get('flatness_control') or {}).get('bending') or {})
    if isinstance(lb, dict) and lb.get('status') == 'ACTUATOR_ON':
        tc = lb.get('tangent_check') or {}
        lw_ = (f'the simulated flatness loop ends at '
               f'{_signed_fmt(STEP_KN)((lb.get("bending_end_n_per_chock") or 0.0) / 1e3)} kN '
               'per chock'
               + (' (bender effect taken' + sym + ')' if sym else '')
               + (' (indicative only: the roll contact changed along the way)'
                  if tc.get('status') == 'ABOVE_THRESHOLD' else ''))
        bline = (bline + '; ' + lw_) if bline else lw_[:1].upper() + lw_[1:]
    if bline:
        meaning.append(bline + '.' + _flat_touch_words(lv, ok, bf))
    if len(ok) == 2:
        ons = [x for x in (_onset_words(k, (lv[ok[0]].get('kiss_onset') or {}).get(k),
                                        (lv[ok[1]].get('kiss_onset') or {}).get(k), all(touch))
                           for k in ('bending', 'added_camber', 'strip_width')) if x]
        found = [x for x in ons if isinstance(x, str)]
        none_ = [x[1] for x in ons if isinstance(x, tuple)]
        if ons and (all(touch) or not any(touch)):
            line = ((('The rolls stop touching ' if all(touch) else
                      'The rolls would start to touch ') + ', or '.join(found))
                    if found else '')
            if none_:
                tail = '; '.join(none_)
                line = (line + '; ' + tail) if line else tail[:1].upper() + tail[1:]
            meaning.insert(onset_at, line + sym + '.')       # before the bending for flat
    # the edge of the state the pass runs in: the full-length one when that model is in use
    et = [((lv[n].get('full_length') or {}).get('edge_tension') if states[n][0] == 'full'
           else lv[n].get('edge_tension')) or {} for n in ok]
    edge = None
    if et and all(e.get('status') == 'COMPUTED' for e in et):
        sides = [s for e in et for s in (e.get('edges') or {}).values() if isinstance(s, dict)]
        if sides and all(s.get('status') == 'EDGE_SLACK_OUTSIDE_LINEAR_MODEL' for s in sides):
            edge = ('The model\'s strip edge comes out slack: outside what this linear model can '
                    'say, so no edge tension is given.')
        elif sides and all(s.get('status') == 'EDGE_TIGHT_OUTSIDE_LINEAR_MODEL' for s in sides):
            edge = ('The model\'s strip edge comes out so tight that it would yield: outside what '
                    'this linear model can say, so no edge tension is given.')
        elif sides and all(s.get('tension_deviation_pa') is not None for s in sides):
            edge = ('The strip edge pulls '
                    + _span([s['tension_deviation_pa'] / 1e6 for s in sides],
                            _res_fmt(STEP_MPA))
                    + ' MPa above the mean exit tension ('
                    + ', '.join(dict.fromkeys(EDGE_STATUS_WORDS.get(s.get('status'), 'reported')
                                              for s in sides)) + ').')
        elif sides:
            how = ('slack' if any(s.get('status') == 'EDGE_SLACK_OUTSIDE_LINEAR_MODEL'
                                  for s in sides) else 'tight enough to yield')
            edge = (f'The strip edge comes out {how} in one estimate (outside what this linear '
                    'model can say) and is reported in the other.')
    if edge:
        meaning.append(edge)
    meaning = meaning[:4]
    # the details: per level, with the engine's names of the levels
    details = []
    per = '; '.join(f'{_res(states[n][1]["kiss_force_n"] / 1e3, STEP_KN)} kN at the '
                    f'{LEVEL_WORDS[n]}'
                    + (f' ({_f3(states[n][1]["kiss_share_of_screw_load"] * 100)} % of the screw '
                       f'load, over {_f3(states[n][1]["kiss_length_per_side_m"] * 1e3)} mm at '
                       'each side)' if states[n][0] == 'half' else
                       f' ({_res(states[n][1]["kiss_force_near_side_n"] / 1e3, STEP_KN)} kN near '
                       f'side, {_res(states[n][1]["kiss_force_far_side_n"] / 1e3, STEP_KN)} kN '
                       'far side)')
                    for n in ok if states[n][1]['kiss_force_n'] > 0)
    if per:
        details.append(f'Work rolls touching outside the strip (both sides together): {per}.')
    details.append('The two estimates: ' + '; '.join(
        f'"{names[n][1]}" is the {LEVEL_WORDS[n]} of the roll model' for n in STACK_LEVELS)
        + ' (the larger the feedback, the more strip tension evens out the gauge).')
    if bf and all(b.get('status') == 'FOUND' for b in bf):
        details.append('Bending for a flat strip' + sym + ': ' + '; '.join(
            f'{_signed_fmt(STEP_KN)(b["bending_n_per_chock"] / 1e3)} kN per chock at the '
            f'{LEVEL_WORDS[n]}'
            for n, b in zip(ok, bf)) + '.')
    if full:
        details.append('With the entered tilt, entry wedge or strip position the roll model '
                       'runs over the full length; the gauge across the width is then given in '
                       'words only (the chart draws the symmetric model).')
    he = [lv[n].get('with_entry_profile') or {} for n in ok]
    if he and all(h.get('status') == 'COMPUTED' for h in he):
        details.append(
            ('In the symmetric model (without the tilt, wedge or strip offset): o' if sym
             else 'O')
            + f'f the crown of the incoming strip ({_um_gauge(he[0]["entry_crown_25_mm_m"])}) the '
            f'strip keeps '
            f'{_span([h["exit_crown_change_m"] * 1e6 for h in he], _res_fmt(STEP_UM_GAUGE))} µm '
            'at the exit; '
            'a strip '
            f'that keeps its relative crown would keep {_um_gauge(he[0]["proportional_crown_m"])} '
            f'(heredity {_span([h["effective_heredity_coefficient"] for h in he], _f3)}).')
    sides = [s for e in et if e.get('status') == 'COMPUTED'
             for s in (e.get('edges') or {}).values() if isinstance(s, dict)]
    if sides and all(s.get('mean_i_units') is not None for s in sides):
        details.append('Strip edge: the last 25 mm come out longer than the mean by '
                       + _span([s['mean_i_units'] for s in sides], _res_fmt(STEP_I_UNITS))
                       + ' I-units at the two levels.')
    ef = ((w.get('thermal_steady') or {}).get('edge_falloff') or {}).get('edges') or {}
    lens = [e['decay_length_m'] for e in ef.values() if isinstance(e, dict)
            and e.get('decay_length_m') is not None]
    if lens:
        details.append(f'Beyond the strip edge the roll\'s heat growth fades over about '
                       f'{_span([x * 1e3 for x in lens], _f3)} mm.')
    third = _lv(sec, 'pointwise_with_entry_tension').get('base')
    if isinstance(third, dict) and third.get('crown_25_mm_m') is not None:
        details.append(f'With the entry-tension term (a third estimate beside the two'
                       + (', symmetric model' if sym else '') + '): '
                       f'{_um_gauge(third["crown_25_mm_m"])} thicker at the centre than 25 mm from '
                       'the edge.')
    if isinstance(lb, dict) and lb.get('status') == 'ACTUATOR_ON':
        tc = lb.get('tangent_check') or {}
        other = (lb.get('other_level') or {}).get('weighted_ratio_to_used')
        s = (f'In the simulated flatness loop the bender ends at '
             f'{_res((lb.get("bending_end_n_per_chock") or 0.0) / 1e3, STEP_KN)} kN per chock, '
             'driven by '
             'the pointwise level' + sym
             + (f'; the kernel level\'s effect is {_f3(other)} times that (shown beside, not '
                'used)' if other is not None else '; the kernel level\'s effect could not be '
                'formed') + '.')
        if tc.get('status') == 'ABOVE_THRESHOLD':
            s += (' Indicative only: the roll contact changed along the way, so the straight-'
                  'line effect misses the recomputed rolls by '
                  f'{_f3((tc.get("miss_fraction") or 0.0) * 100)} %.')
        details.append(s)
    held = (sec.get('held_when_actuator_moves') or {}).get('value')
    if held in HELD_RESULT_WORDS:
        details.append(f'When the bender moves, the model holds {HELD_RESULT_WORDS[held]}.')
    centre = None
    sv = _strip_view(result)
    if sv.get('strip_start_m') is not None and sv.get('strip_end_m') is not None:
        centre = (sv['strip_start_m'] + sv['strip_end_m']) / 2.0
    series = []
    if centre is not None and not full:
        for n in ok:
            pr = _stack_profile(states[n][1], centre)
            if pr:
                series.append(dict(pr, id=n, label=names[n][0], name=names[n][1]))
    alt = []
    for n in ok:
        kind, st = states[n]
        cap = names[n][1][:1].upper() + names[n][1][1:]
        alt.append(f'{cap}: the centre is '
                   + ' and '.join(_um_gauge(c) for c in _crowns(kind, st))
                   + ' thicker than 25 mm from the edge'
                   + (f'; edge drop {_um_gauge(st["edge_drop_m"])}' if st.get('edge_drop_m')
                      is not None else '')
                   + f'; touching outside the strip {_res(st["kiss_force_n"] / 1e3, STEP_KN)} kN')
    for s_ in series:
        alt.append(f'{s_["name"][:1].upper() + s_["name"][1:]}: gauge from '
                   f'{_f4(min(s_["gauge_m"]) * 1e6)} to {_f4(max(s_["gauge_m"]) * 1e6)} µm across '
                   'the strip')
    # SPEC30 package 10: flat rolls said on the card (a line with its tooltip, the same short
    # words first in the details); a roll set's mean in the details
    flat = flat_rolls_view(result)
    gc = ((sec.get('cambers') or {}).get('ground_camber') or {})
    rsv = roll_set_view(result)
    extra = ([flat['tip']] if flat else
             [clean(gc['sentence'])] if isinstance(gc, dict) and gc.get('sentence') else [])
    details = extra + list(details) + (rsv['card_lines'] if rsv['available'] else [])
    return {'available': True, 'text': text, 'details': details, 'series': series,
            'levels': ok, 'alt': alt, 'edge_text': edge, 'meaning': meaning,
            'caveat': STACK_CAVEAT, 'flat_rolls': flat,
            'ground_camber': ({'entered': gc.get('entered'), 'which': list(gc.get('which') or [])}
                              if isinstance(gc, dict) and gc else None)}


# the two recipe rules (SPEC23 package 10)
RECIPE_CAVEAT = ('Published limits the product must meet, not a model: the tool does not predict '
                 'pinholes, and a coil below a softening onset is not shown to be safe.')
ONSET_STATUS_WORDS = {'BELOW_PUBLISHED_SOFTENING_ONSET': 'below the published softening onset',
                      'INSIDE_PUBLISHED_ONSET_RANGE': 'inside the published softening range',
                      'ABOVE_PUBLISHED_SOFTENING_ONSET': 'above the published softening onset',
                      'NO_PUBLISHED_ONSET_FOR_THIS_ALLOY': 'no published softening onset for '
                                                           'this alloy',
                      'ONSET_STATED_FOR_ANOTHER_TEMPER': 'the published onset is for another '
                                                         'temper'}
GRADE_WORDS = {'ultra_high': 'ultra-high grade', 'high': 'high grade', 'ordinary': 'ordinary grade',
               'single_limit': 'every grade'}


def _recipe_view(result):
    rc = result.get('recipe_checks')
    if not isinstance(rc, dict) or rc.get('not_supplied') or rc.get('status') == 'FAILED':
        return {'available': False}
    ph = rc.get('pinholes') or {}
    so = rc.get('softening') or {}
    rows, lines = [], []
    gauge = ph.get('final_gauge_m')
    for st in ph.get('standards') or []:
        for r in st.get('rows') or []:
            g = GRADE_WORDS.get(r.get('grade'), 'a grade')
            if r.get('status') == 'LIMIT_FOUND' and r.get('limit_per_m2') is not None:
                lab = f'{r["standard"]}, {g}'
                rows.append({'label': lab, 'value': r['limit_per_m2'],
                             'tip': f'{lab}: at most {_f3(r["limit_per_m2"])} pinholes per m² '
                                    f'at {_um(gauge)} (band {st["band"]["label"]}); the limit the '
                                    'product must meet, not a prediction'})
                lines.append(rows[-1]['tip'] + '.')
            elif r.get('status') == 'GRADE_NOT_CAPTURED_IN_SOURCE':
                lines.append(f'{r["standard"]}, {g}: the source does not give this grade at this '
                             'gauge.')
            elif r.get('status') == rrules.BY_AGREEMENT:      # SPEC29 package 18
                lines.append(f'{r["standard"]}, {g}: no number at {_um(gauge)}; the pinhole '
                             'count is by agreement between supplier and customer.')
        if st.get('gauge_status') not in (None, 'IN_BAND'):
            lines.append(f'{st["standard"]}: the gauge of {_um(gauge)} is not covered by the '
                         'table (it is never extended).')
    ct = so.get('coil_temperature') or {}
    tk = ct.get('value_k')
    b90 = so.get('battery_90_c') or {}
    on = so.get('onset') or {}
    refs = []
    if b90.get('threshold_k') is not None and \
            b90.get('status') != 'NOT_APPLICABLE_NOT_BATTERY_FOIL':
        refs.append(('b90', 'elongation decay of battery foil (90 °C)', b90['threshold_k']))
    for k, r in enumerate(on.get('rows') or []):
        if r.get('onset_low_k') is not None:
            refs.append((f'onset{k}', f'softening onset, {r.get("group")}', r['onset_low_k']))
    if tk is not None:
        status = ONSET_STATUS_WORDS.get(on.get('status'), 'compared with no onset')
        above90 = b90.get('status')
        part90 = ('' if not b90 or above90 == 'NOT_APPLICABLE_NOT_BATTERY_FOIL' else
                  'above the 90 °C line of battery foil' if above90 == rrules.ABOVE_90 else
                  'at or below the 90 °C line of battery foil')
        soft_text = (f'The coil at {_c(tk)} °C lies ' + (part90 + ' and ' if part90 else '')
                     + status + '.')
    else:
        soft_text = ('Softening: not checked, no coil temperature (enter one under the coil, or '
                     'describe how the coil cools).')
    if rows:
        vals = [r['value'] for r in rows]
        pin_text = (f'At the final gauge of {_um(gauge)} the standards allow at most '
                    f'{_span(vals, _f3)} pinholes per m², by standard and grade: limits the '
                    'product must meet; the tool does not predict pinholes.')
    elif ph.get('status') == 'NOT_ASSESSABLE' or not ph:
        pin_text = 'Pinholes: no published limit for this product.'
    else:
        pin_text = ('Pinholes: no published limit at the final gauge of '
                    f'{_um(gauge) if gauge else "the route"}.')
    # SPEC29 package 18: the particle context the rule does not use, marked as such
    ctx = ph.get('context') if isinstance(ph.get('context'), dict) else None
    for x in (ctx or {}).get('items') or []:
        if isinstance(x, dict) and x.get('text'):
            t = re.sub(r'\s*Context only, not used by the rule\.\s*$', '',
                       thin_plain(x['text']))
            lines.append(f'{PINHOLE_CONTEXT_TITLE}: {t}')
    if tk is None and not rows:
        return {'available': False}
    return {'available': True, 'coil_temperature_k': tk, 'refs': refs, 'rows': rows,
            'text': soft_text if tk is not None else pin_text,
            'other_text': pin_text if tk is not None else soft_text,
            'lines': lines, 'gauge_m': gauge, 'caveat': RECIPE_CAVEAT}


CARD_SPECS = (
    # card id, view, group, title, what else it would show (for the quiet line)
    ('shapemeter', 'shapemeter_view', 'flatness_roll', 'What your flatness roll would show',
     'what each zone of your flatness roll would read'),
    ('gauge', 'gauge_sensor_view', 'thickness_gauge', 'What the thickness gauge keeps',
     'how much of each mark your thickness gauge keeps'),
    ('hotcold', 'temperature_flatness_view', 'temperature_scan',
     'Flatness measured hot and after cooling', 'flatness measured hot and after cooling'),
    ('rollprofile', 'roll_profile_view', 'grinder_report', 'Your measured roll profile',
     'the bands your measured roll profile would make'),
    ('records', 'friction_records_view', 'pass_records', 'Friction from your pass records',
     'which friction your logged force and slip correspond to'),
    # SPEC26 package 3: beside it, from the roll forces of the route (no quiet line: its input
    # is the route, not this group)
    ('routefriction', 'route_friction_view', 'pass_records', 'Friction of the route passes',
     None),
    ('friction', 'friction_view', 'oil_data', 'A friction or oil-film stripe',
     'the band a local friction difference could make'),
    ('rollsurface', 'roll_surface_view', 'sprays', 'The roll surface within one turn',
     'the roll surface temperature within one turn'),
    ('flowstress', 'flow_stress_view', 'model_choices', 'Speed and temperature factor',
     'the strength factor for rolling speed and temperature'),
    ('loop', 'control_loop_view', 'flatness_control', 'What the flatness control would do',
     'what such a flatness control would do with your valves'),
    ('steptest', 'step_test_view', 'flatness_control', 'Your zone step test in the model',
     'what a zone step test would show'),
    ('stepfit', 'step_test_view', 'flatness_control', 'Response time against the test length',
     None),
    ('hotstripe', 'hot_stripe_view', 'oil_data', 'A hot stripe: four effects',
     'how the oil and the metal answer a hot roll stripe'),
    ('winding', 'coil_view', 'coil', 'Winding the coil, lane by lane',
     'the coil lane by lane'),
    ('coiltemp', 'coil_view', 'coil', 'How the coil cools', None),
    ('alignment', 'alignment_view', 'alignment', 'Sideways stress from the roller alignment',
     'the sideways stress from the roller alignment'),
    ('gaugeloop', 'gauge_loop_view', 'gauge_control', 'Gauge control and coil run-out',
     'the gauge loop and the ripple of a coil'),
    ('transfer', 'feedback_check_view', 'model_choices', 'How large the band is: four '
     'estimates', None),
    ('waves', 'waves_view', 'model_choices', 'Waves: when the strip would start to wave',
     None),
    ('heatshare', 'heat_share_view', 'model_choices', 'Heat share: entered and computed',
     'the tool\'s own heat-share estimate beside the one entered'),
    ('rollgap', 'roll_gap_model_view', 'model_choices', 'Which roll-gap model',
     'which roll-gap model gave the numbers and how the half-space option compares'),
    ('milllimits', 'mill_limits_view', 'mill_data_sheet', 'Can the mill do these passes?',
     'every pass of the route checked against the mill\'s data sheet'),
    ('rollstack', 'roll_stack_view', 'roll_drawings',
     'What the rolls do: gauge across the width, kiss and bending',
     'the gauge across the width and where the work rolls touch outside the strip'),
    ('recipe', 'recipe_view', 'coil', 'Coil and product rules',
     'the coil temperature and the pinhole limit against the published rules'),
)
# cards whose result every foil run has: shown only once their group is in use, so that a
# person who uses no add-on sees no new card (the owner's rule: the default path does not grow)
CARD_NEEDS_GROUP = {'heatshare': ('model_choices', 'oil_data'), 'rollgap': ('model_choices',),
                    'transfer': ('model_choices',)}
GROUP_TITLES = {g[0]: g[1] for g in ADDON_GROUPS}


def _strip_scale(result):
    sv = _strip_view(result)
    return {'barrel_length_m': sv.get('barrel_length_m'), 'strip_start_m': sv.get('strip_start_m'),
            'strip_end_m': sv.get('strip_end_m')}


def _card(cid, title, group, takeaway, how, chart, details, alt, caveat=None, **extra):
    out = {'id': cid, 'title': title, 'group': group, 'group_title': GROUP_TITLES[group],
           'takeaway': takeaway, 'how_to_read': how, 'chart': chart,
           'details': [d for d in details if d], 'text_alternative': [a for a in alt if a]}
    if caveat:
        out['caveat'] = caveat
    out.update(extra)
    return out


# what a chart draws, said once so the page draws legend and marks from the same words: each
# series ("mark") with its shape, fill, colour token and line style, the neutral reference lines
# and ranges, the axis titles with their units, and which marks the legend lists (the others are
# labelled on the chart). One colour carries one meaning in a chart; references are neutral.
SERIES_COLOURS = ('blue', 'orange', 'purple')
NEUTRAL = 'neutral'
ACROSS = {'title': 'position across the strip, from the edge nearest nozzle 1', 'unit': 'mm'}
FLATNESS = {'title': 'flatness (up = longer, loose)', 'unit': 'I-units'}
PASS_AXIS = {'title': 'pass', 'unit': None, 'categories': True}


def _mk(mid, label, shape, fill, colour, line='solid', meaning=None, direct=False):
    return {'id': mid, 'label': label, 'shape': shape, 'fill': fill, 'colour': colour,
            'line': line, 'meaning': meaning or label, 'direct_label': direct}


def _ref(rid, label, kind='line'):
    return {'id': rid, 'label': label, 'colour': NEUTRAL, 'kind': kind}


def _spec(chart, x_axis, y_axis, marks, refs=(), legend=None):
    """The chart dict with its drawing words (``legend``: the marks the legend lists, by
    default every mark that is not labelled on the chart)."""
    chart = dict(chart)
    chart.update(x_axis=x_axis, y_axis=y_axis, marks=list(marks), references=list(refs),
                 legend=[m['id'] for m in marks if not m['direct_label']]
                 if legend is None else list(legend))
    return chart


def _mmx(x, start):
    return _mm_from(x, start)


def _cards_from_views(views, result):
    sc = _strip_scale(result)
    start = sc['strip_start_m']
    cards = []
    v = views['shapemeter_view']
    if v.get('available'):
        cards.append(_card(
            'shapemeter', 'What your flatness roll would show', 'flatness_roll',
            v['bands'][0]['text'] if len(v['bands']) == 1 else (
                f'{sum(1 for b in v["bands"] if b["shows"])} of the {len(v["bands"])} modelled '
                'bands would show on the flatness display' + (
                    '; the others would probably not show.' if not all(
                        b['shows'] for b in v['bands']) else '.')),
            'A bar is the modelled flatness averaged over one zone; beyond the band level it would '
            'show.',
            _spec(dict({'type': 'zones'}, **{k: v[k] for k in (
                'strip_start_m', 'strip_end_m', 'barrel_length_m', 'threshold_i_units', 'zones',
                'profile')}), ACROSS, FLATNESS,
                [m for m, used in (
                    (_mk('zone_shows', 'zone that would show', 'bar', 'solid', 'blue',
                         meaning='zone reading'),
                     any(abs(z['reading_i_units']) >= v['threshold_i_units']
                         for z in v['zones'] if z['reading_i_units'] is not None)),
                    (_mk('zone_not', 'zone that would probably not show', 'bar', 'open', 'blue',
                         meaning='zone reading'),
                     any(abs(z['reading_i_units']) < v['threshold_i_units']
                         for z in v['zones'] if z['reading_i_units'] is not None)),
                    (_mk('profile', 'modelled flatness', 'line', 'solid', 'orange'), True))
                 if used],
                [_ref('band_level', 'band level')]),
            [v['setup_text'], v['what_words']]
            + [x for x in (v.get('target_text'),) if x] + [b['text'] for b in v['bands']] + [
                f'{p["label"]}: largest zone reading {_f3(p["max_reading_i_units"])} I-units'
                for p in v['other_profiles'] if p.get('max_reading_i_units') is not None],
            [f'Zone {z["index"] + 1}, {_mmx(z["start_m"], start)} to {_mmx(z["end_m"], start)} '
             f'mm from the strip edge: '
             + (f'{_f3(z["reading_i_units"])} I-units' if z['reading_i_units'] is not None
                else 'does not cover the strip') for z in v['zones']],
            caveat=v['caveat']))
    v = views['gauge_sensor_view']
    if v.get('available'):
        cards.append(_card(
            'gauge', 'What the thickness gauge keeps', 'thickness_gauge', v['text'],
            'Below half, a small gauge reading does not mean a small mark.',
            _spec({'type': 'bars', 'unit': 'percent', 'line': 0.5, 'line_label': 'half',
                   'rows': [{'label': f'{_f3(r["pitch_m"] * 1000)} mm', 'value': r['combined_gain'],
                             'tip': r['text']} for r in v['rows']]},
                  {'title': 'share of the mark the gauge keeps', 'unit': '%'},
                  {'title': 'mark spacing', 'unit': 'mm', 'categories': True},
                  [_mk('kept', 'share kept', 'bar', 'solid', 'blue', direct=True)],
                  [_ref('half', 'half')]),
            [r['text'] for r in v['rows']] + [v.get('not_detected_words')],
            [r['text'] for r in v['rows']], caveat=v['caveat']))
    v = views['temperature_flatness_view']
    st = (result.get('width') or {}).get('strip_temperature')
    if v.get('available') and isinstance(st, dict):
        prof = st['profiles']
        series = [{'id': 'hot', 'label': 'measured hot', 'z_m': st['z_m'],
                   'values': prof['as_measured_hot']['i_units'], 'style': 'solid'}]
        marks = [_mk('hot', 'measured hot', 'line', 'solid', 'blue', direct=True)]
        if (prof.get('mechanical') or {}).get('available') is not False and \
                prof.get('mechanical', {}).get('i_units'):
            series.append({'id': 'cooled', 'label': 'after cooling', 'z_m': st['z_m'],
                           'values': prof['mechanical']['i_units'], 'style': 'dashed'})
            marks.append(_mk('cooled', 'after cooling', 'line', 'solid', 'orange', 'dashed',
                             direct=True))
        cards.append(_card(
            'hotcold', 'Flatness measured hot and after cooling', 'temperature_scan',
            v['text'].split(' The temperature profile')[0],
            'A shapemeter without temperature correction senses the hot line; the coil keeps the '
            'cooled one.', _spec(dict({'type': 'width_lines', 'unit': 'I-units', 'series': series},
                                  **sc), ACROSS, FLATNESS, marks),
            [v.get('state_text')], [f'{x["label"]}: from {_f3(min(x["values"]))} to '
                                    f'{_f3(max(x["values"]))} I-units across the strip'
                                    for x in series], caveat=v['caveat']))
    v = views['roll_profile_view']
    rp = (result.get('width') or {}).get('roll_profile')
    if v.get('available') and isinstance(rp, dict) and rp.get('z_m'):
        cards.append(_card(
            'rollprofile', 'Your measured roll profile', 'grinder_report',
            v['bands'][0]['text'] if v['bands'] else v['text'],
            'The measured roll profile without its smooth crown, as the flatness it would print '
            'into the strip.',
            _spec(dict({'type': 'width_lines', 'unit': 'I-units',
                        'series': [{'id': 'profile', 'label': 'from the roll profile',
                                    'z_m': rp['z_m'], 'values': rp['i_units_with_feedback'],
                                    'style': 'solid'}]}, **sc), ACROSS, FLATNESS,
                  [_mk('profile', 'from the roll profile', 'line', 'solid', 'blue',
                       direct=True)]),
            [v['text']] + [b['text'] for b in v['bands']] + [
                'On your flatness roll: ' + b['text'] for b in v.get('shapemeter') or []],
            [b['text'] for b in v['bands']] or [v['text']], caveat=v['caveat']))
    v = views['friction_records_view']
    if v.get('available'):
        cards.append(_card(
            'records', 'Friction from your pass records', 'pass_records', v['rows'][0]['text'],
            'The bar through a mark is the range its measuring error allows.',
            _spec({'type': 'records', 'case_value': v['case_friction'],
                   'rows': [{'label': r['label'], 'points': r['points']} for r in v['rows']]},
                  {'title': 'friction coefficient', 'unit': None, 'dimensionless': True},
                  {'title': 'record', 'unit': None, 'categories': True},
                  [m for m in (_mk('force', 'from the force', 'circle', 'solid', 'blue'),
                               _mk('slip', 'from the forward slip', 'diamond', 'solid',
                                   'orange'),
                               _mk('torque', 'from the torque', 'square', 'solid', 'purple'))
                   if any(p['kind'] == m['id'] for r in v['rows'] for p in r['points'])],
                  [_ref('case', 'friction of the case')]),
            [r['text'] for r in v['rows'][1:]] + [v['what_words']],
            [r['text'] for r in v['rows']], caveat=v['caveat']))
    v = views.get('route_friction_view') or {}
    if v.get('available'):
        cards.append(_card(
            'routefriction', 'Friction of the route passes', 'pass_records', v['takeaway'],
            'Dot: friction used; line: a 5 % lower and higher flow stress; open bar: the '
            'roll-contact range; never added together.',
            _spec({'type': 'route_friction',
                   'rows': [{'label': r['label'], 'pass_id': r.get('pass_id'),
                             'used': r['used'], 'ends': r['ends'],
                             'contact': r['contact'], 'line': r['line']} for r in v['rows']]},
                  {'title': 'friction coefficient', 'unit': None, 'dimensionless': True},
                  {'title': 'pass', 'unit': None, 'categories': True},
                  [m for m in (_mk('used', 'friction used', 'circle', 'solid', 'blue'),
                               _mk('ends', 'at a 5 % lower and higher flow stress', 'line',
                                   'solid', 'purple'),
                               _mk('contact', 'range from the roll contact', 'bar', 'open',
                                   'orange'))
                   if m['id'] == 'used' or any(r.get(m['id']) for r in v['rows'])]),
            ['The dot is the friction used. The line: the friction at a 5 % lower and a 5 % '
             'higher flow stress with the same force. The open bar, where the work rolls touch: '
             'the range the force allows from the roll contact alone. The two are separate '
             'uncertainties and are not added.']
            + [d for r in v['rows'] for d in [f'{r["label"]}: ' + ' '.join(r['details'])]]
            + v['limitations'],
            [f'{r["label"]}: {r["line"]}' for r in v['rows']], caveat=v['held'],
            lines=[{'label': r['label'], 'line': r['line'], 'held': r['held']}
                   for r in v['rows']],
            source_words='From the roll forces you logged in the route (step "What are you '
                         'rolling?").'))
    v = views['friction_view']
    if v.get('left_out'):
        cards.append(_card(
            'friction', 'A friction or oil-film stripe', 'oil_data', v['text'],
            'Run in detail to see the estimate.', None, [], [v['text']], left_out=True))
    elif v.get('available'):
        cards.append(_card(
            'friction', 'A friction or oil-film stripe', 'oil_data',
            v['text'].split(' This rests')[0] + ' This rests on the least certain part of the '
            'model.',
            'Read the two together: they are the model\'s two limits and differ greatly; '
            'negative values mean a tight band.',
            _spec({'type': 'pass_levels', 'rows': v['rows']},
                  {'title': 'size of the band for 1 % more friction at one place, log scale',
                   'unit': 'I-units'}, PASS_AXIS,
                  [_mk('with', 'with the exit-tension feedback', 'circle', 'solid', 'blue'),
                   _mk('without', 'without it', 'circle', 'open', 'orange')]),
            [v['text']] + [x['text'] for x in v['stripes']] + [v['trend_words'],
                                                               v['sign_words']],
            [f'{r["label"]}: {_fixed(r["with_feedback"], 2)} I-units with the feedback, '
             f'{_fixed(r["compliance_only"], 2)} without it'
             + ('' if r['credible'] else ' (not credible)') for r in v['rows']],
            caveat=v['caveat']))
    v = views['roll_surface_view']
    if v.get('available'):
        cards.append(_card(
            'rollsurface', 'The roll surface within one turn', 'sprays', v['text'],
            'The jump at 0° and 360° is the roll gap; the dips are the sprays.',
            _spec({'type': 'cycle', 'series': v['series']},
                  {'title': 'angle after the roll gap, in the direction of rotation',
                   'unit': '°'}, {'title': 'roll surface temperature', 'unit': '°C'},
                  [_mk(f's{k}', x['label'], 'line', 'solid', SERIES_COLOURS[k % 3],
                       ('solid', 'dashed', 'dotted')[k % 3], direct=True)
                   for k, x in enumerate(v['series'])]), [v['bias_words']],
            [f'{x["label"]}: from {_c(min(x["temperature_k"]))} to '
             f'{_c(max(x["temperature_k"]))} °C over one turn' for x in v['series']],
            caveat=v['caveat']))
    v = views['flow_stress_view']
    if v.get('available'):
        cards.append(_card(
            'flowstress', 'Speed and temperature factor', 'model_choices', v['text'],
            'Speed and temperature together; 1 is the strength as entered.',
            _spec({'type': 'bars', 'unit': 'factor', 'line': 1, 'line_label': 'no change',
             'rows': [{'label': r['label'], 'value': r['factor'], 'pass_id': r.get('pass_id'),
                       'tip': f'{r["label"]}: speed {_f3(r["rate_factor"])} times, temperature '
                              f'{_f3(r["temperature_factor"])} times, together '
                              f'{_f3(r["factor"])} times'} for r in v['rows']]},
                  {'title': 'factor on the metal\'s strength', 'unit': 'times'}, PASS_AXIS,
                  [_mk('factor', 'factor', 'bar', 'solid', 'blue', direct=True)],
                  [_ref('no_change', 'no change')]),
            [], [f'{r["label"]}: {_f3(r["factor"])} times' for r in v['rows']],
            caveat=v['caveat']))
    v = views['heat_share_view']
    if v.get('available'):
        cards.append(_card(
            'heatshare', 'Heat share: entered and computed', 'model_choices', v['text'],
            'The shaded range is the only measured foil-mill value.',
            _spec({'type': 'shares', 'band': v['measured_range'], 'rows': v['rows']},
                  {'title': 'share of the roll-gap heat in the strip', 'unit': '%'},
                  PASS_AXIS,
                  [_mk('entered', 'entered', 'circle', 'open', 'orange'),
                   _mk('computed', 'computed by the tool', 'circle', 'solid', 'blue')],
                  [_ref('measured', 'measured on a foil mill', 'range')]),
            [v['what_words']],
            [f'{r["label"]}: entered {_pct(r["entered"])} %, computed {_pct(r["computed"])} %'
             for r in v['rows'] if r['entered'] is not None], caveat=v['caveat']))
    v = views['roll_gap_model_view']
    if v.get('available'):
        ld = v['loads']
        cards.append(_card(
            'rollgap', 'Which roll-gap model', 'model_choices', v['text'],
            'The published equations give anything in the shaded range, depending on a detail '
            'the paper does not state.',
            _spec({'type': 'loads', 'published': 118, 'range': ld['published_family'],
                   'points': [{'id': 'half_space', 'label': 'half-space model',
                               'value': ld['half_space']},
                              {'id': 'standard', 'label': 'standard foil model',
                               'value': ld['standard']}]},
                  {'title': 'load on the published foil case', 'unit': None,
                   'dimensionless': True}, None,
                  [_mk('half_space', 'half-space model', 'circle', 'solid', 'blue',
                       direct=True),
                   _mk('standard', 'standard foil model', 'circle', 'solid', 'orange',
                       direct=True)],
                  [_ref('published', 'published 118'),
                   _ref('family', 'the same published equations', 'range')]),
            [v['benchmark_text'], v['option_text']],
            [v['benchmark_text']]))
    cards += _phase2_cards(views)
    cards += _phase3a_cards(views, sc)
    return cards


ML_CLASS_WORDS = {'within': 'within', 'close': 'within, under 10 % to spare',
                  'outside': 'outside', 'not_checked': 'not checked', 'none': 'not formed'}


def _phase3a_cards(views, sc):
    """SPEC23 package 11: the mill limits, the roll model and the recipe rules."""
    cards = []
    v = views.get('mill_limits_view') or {}
    if v.get('available') and v['columns']:
        cards.append(_card(
            'milllimits', 'Can the mill do these passes?', 'mill_data_sheet', v['text'],
            'Right of the middle line: room left to the limit; left of it: how far the pass goes '
            'past it; a dash: not checked.',
            _spec({'type': 'limits_grid', 'columns': v['columns'], 'rows': v['rows']},
                  {'title': 'room to the limit (right) or past it (left), up to 100 % of the '
                   'limit each side of the middle line', 'unit': '%'}, PASS_AXIS,
                  [_mk('within', 'within the data sheet', 'bar', 'solid', 'blue'),
                   _mk('close', 'within, under 10 % to spare', 'diamond', 'solid', 'orange'),
                   _mk('outside', 'outside the data sheet', 'bar', 'open', 'purple')],
                  [_ref('not_checked', 'not checked (a dash)')]),
            v['case_lines'] + [x for x in (v['unchecked_text'],) if x] + v['flag_lines'],
            [f'{r["label"]}: ' + '; '.join(
                f'{c["short"]} {ML_CLASS_WORDS[x["class"]]}' for c, x in zip(v['columns'],
                                                                          r['cells']))
             for r in v['rows']], caveat=v['caveat']))
    v = views.get('roll_stack_view') or {}
    if v.get('available'):
        marks = [_mk(s_['id'], s_['label'], 'line', 'solid', ('blue', 'orange')[k % 2],
                     ('solid', 'dashed')[k % 2], direct=True)
                 for k, s_ in enumerate(v['series'])]
        chart = None
        if v['series']:
            chart = _spec(dict({'type': 'width_band', 'unit': 'µm', 'series': [
                {'id': s_['id'], 'label': s_['label'], 'name': s_['name'], 'z_m': s_['z_m'],
                 'values': [g * 1e6 for g in s_['gauge_m']]} for s_ in v['series']]}, **sc),
                ACROSS, {'title': 'exit gauge', 'unit': 'µm'}, marks,
                [_ref('between', 'between the two estimates', 'range')]
                if len(v['series']) == 2 else [])
        cards.append(_card(
            'rollstack', 'What the rolls do: gauge across the width, kiss and bending',
            'roll_drawings', v['text'],
            'The two lines are the two estimates of the roll model; the shading is how far '
            'they differ.', chart, v['details'], v['alt'], caveat=v['caveat'],
            meaning=v['meaning'], **({'flat_rolls': v['flat_rolls']} if v.get('flat_rolls')
                                     else {})))
    v = views.get('recipe_view') or {}
    if v.get('available'):
        if v['coil_temperature_k'] is not None:
            tc = _r12(v['coil_temperature_k'] - 273.15)
            chart = _rng([{'label': 'the coil', 'low': tc, 'high': tc,
                           'points': [{'id': 'coil', 'value': tc,
                                       'tip': f'the coil: {_c(v["coil_temperature_k"])} °C'}]}],
                         {'title': 'coil temperature', 'unit': '°C'},
                         [_mk('coil', 'the coil', 'circle', 'solid', 'blue')],
                         [_ref_at(rid, lab, _r12(k - 273.15)) for rid, lab, k in v['refs']],
                         meaning='the coil temperature against the published limits')
            how = 'The lines are the published limits; the dot is the coil.'
        else:
            chart = _rng([{'label': r['label'], 'low': r['value'], 'high': r['value'],
                           'points': [{'id': 'limit', 'value': r['value'], 'tip': r['tip']}]}
                          for r in v['rows']],
                         {'title': f'most pinholes allowed at {_um(v["gauge_m"])}',
                          'unit': 'per m²'},
                         [_mk('limit', 'acceptance limit', 'circle', 'solid', 'blue')],
                         meaning='the acceptance limit of the standard')
            how = 'Each dot is the most pinholes per m² a standard allows at this gauge.'
        cards.append(_card('recipe', 'Coil and product rules', 'coil', v['text'], how, chart,
                           [v['other_text']] + v['lines'],
                           [v['text'], v['other_text']] + [r['tip'] for r in v['rows']],
                           caveat=v['caveat']))
    return cards


# ----------------------------------------------------------------- Phase 2 cards
# One range chart for every result that is a range or undecided: a bar from low to high, the
# value the scores (or the model) use as a distinct mark, other values as points, neutral
# reference lines; the takeaway states the range first.
RANGE_MARK = ('range', 'possible range', 'bar', 'open', 'blue')


def _range_rows(rows, unit, meaning):
    return [{'label': r['label'], 'low': r.get('low'), 'high': r.get('high'),
             'points': r.get('points') or [], 'unit': unit,
             'meaning': r.get('meaning') or meaning} for r in rows]


def _rng(rows, x_axis, marks, refs=(), log=False, legend=None, meaning=''):
    # a range chart; every row says its unit and what its bar means (for the tooltips)
    unit = x_axis.get('unit') or 'no unit'
    for r in refs:
        r.setdefault('tip', f'{r["label"]}: {_f3(r["value"])} {unit} (a reference line, not a '
                            'result of this run)')
    return _spec({'type': 'range', 'log': log, 'rows': _range_rows(rows, unit, meaning)},
                 x_axis, {'title': '', 'unit': None, 'categories': True}, marks, refs, legend)


def _hot_points(r):
    """The marks of one row of the hot-stripe card: the value the model takes (with a header of
    rows: the bound the header chose) and, beside it, the other oil-supply bound."""
    if r.get('chosen'):
        follows = r['chosen'] == 'follows_valves'
        taken, other = (r['follows'], r['used']) if follows else (r['used'], r['follows'])
        return [{'id': 'other', 'value': other,
                 'tip': f'{r["label"]}: {_f3(other)} I-units with the oil '
                        + ('held as before (the carry-over bound, beside it)' if follows else
                           'following the valves (the other bound, beside it)')},
                {'id': 'used', 'value': taken,
                 'tip': f'{r["label"]}: {_f3(taken)} I-units with the oil '
                        + ('following the valves, the bound the header\'s rows choose' if follows
                           else 'held as before, the bound chosen')}]
    return [{'id': 'used', 'value': r['used'],
             'tip': (f'{r["label"]}: {_f3(r["used"])} I-units at the inlet weight used'
                     + (f' with the oil held as before; {_f3(r["follows"])} with the oil '
                        'following the valves (the bar spans both and the inlet weights 0 to 1)'
                        if r.get('follows') is not None else ''))}]


def _ref_at(rid, label, value, kind='line'):
    r = _ref(rid, label, kind)
    r['value'] = value
    return r


def _phase2_cards(views):
    cards = []
    v = views['control_loop_view']
    if v.get('available'):
        cards.append(_card(
            'loop', 'What the flatness control would do', 'flatness_control',
            v['status_text'] + (f' {v["valve_changes"]} valve changes in {_f3(v["horizon_s"])} s.'
                                if v['valve_changes'] is not None else ''),
            'A zone that keeps switching shows as a row that keeps changing shade.',
            _spec({'type': 'valve_map', 'time_s': v['valve_map']['time_s'],
                   'levels': v['valve_map']['levels'], 'error': v['error'],
                   'no_authority': v['no_authority']},
                  {'title': 'time', 'unit': 's'}, {'title': 'valve', 'unit': None,
                                                   'categories': True},
                  [_mk('level', 'valve level (the fuller the colour, the more open)', 'bar', 'solid',
                       'blue'),
                   _mk('error', 'largest zone error' + (' against your target'
                        if v.get('target_words') else '') + ', I-units', 'line', 'solid',
                       'orange')]),
            [x for x in (v['no_authority_text'],) if x]
            + [x for x in (v['error_text'], v.get('target_text')) if x]
            + [v['zones_text'], v['depends_text'], v['end_text'],
               v['fixed'][1], v['low_order_text']],
            [v['error_text'], v['zones_text'], f'{v["valve_changes"]} valve changes.'],
            caveat=v['fixed'][0]))
    v = views['step_test_view']
    if v.get('available'):
        cols = ('blue', 'orange', 'purple')
        cards.append(_card(
            'steptest', 'Your zone step test in the model', 'flatness_control', v['text'],
            f'Left of the dashed line is what a {_f3(v["window_s"])} s test sees; look for '
            'curves that keep rising after it.',
            _spec({'type': 'step_response', 'curves': v['curves']},
                  {'title': 'time after the zone was closed', 'unit': 's'},
                  {'title': 'flatness roll reading', 'unit': 'I-units'},
                  [_mk(f'c{k}', c['label'], 'line', 'solid', cols[k % 3],
                       ('solid', 'dashed', 'dotted')[k % 3], direct=True)
                   for k, c in enumerate(v['curves'])],
                  [_ref_at('test_end', f'a {_f3(v["window_s"])} s test ends here',
                           v['window_s'])]),
            [v['finding']], [f'{c["label"]}: reaches {_f3(c["i_units"][-1])} I-units after '
                             f'{_f3(c["time_s"][-1])} s' for c in v['curves']],
            caveat=v['not_evidence']))
        if v['rows']:
            allf = [f['time_constant_s'] for r in v['rows'] for f in r['fits']]
            cards.append(_card(
                'stepfit', 'Response time against the test length', 'flatness_control',
                f'Depending on the test length a fit gives between {_f3(min(allf))} and '
                f'{_f3(max(allf))} s; the published test gave {_f3(v["published_s"])} s.',
                'A fit that changes with the test length is not one time constant.',
                _rng([{'label': r['label'], 'low': min(f['time_constant_s'] for f in r['fits']),
                       'high': max(f['time_constant_s'] for f in r['fits']),
                       'points': [{'id': 'fit', 'value': f['time_constant_s'],
                                   'tip': f'{r["label"]}: a fit of a test of '
                                          f'{_f3(f["window_s"])} s gives a response time of '
                                          f'{_f3(f["time_constant_s"])} s'} for f in r['fits']]}
                      for r in v['rows']],
                     {'title': 'fitted response time', 'unit': 's'},
                     [_mk(*RANGE_MARK), _mk('fit', 'one test length', 'circle', 'solid',
                                            'purple')],
                     [_ref_at('published', 'published', v['published_s'])],
                     meaning='the response time a fit gives depends on the test length'),
                [v['finding']], [f'{r["label"]}: ' + ', '.join(
                    f'{_f3(f["time_constant_s"])} s for a test of {_f3(f["window_s"])} s'
                    for f in r['fits']) for r in v['rows']], caveat=v['not_evidence']))
    v = views['hot_stripe_view']
    if v.get('left_out'):
        cards.append(_card('hotstripe', 'A hot stripe: four effects', 'oil_data', v['text'],
                           'Run in detail to see the effects.', None, [], [v['text']],
                           left_out=True))
    elif v.get('available'):
        cards.append(_card(
            'hotstripe', 'A hot stripe: four effects', 'oil_data', v['text'],
            'The bar runs from oil entering at the strip to oil entering at the roll '
            'temperature.',
            _rng([{'label': r['label'], 'low': r['low'], 'high': r['high'],
                   'points': _hot_points(r)
                   + ([{'id': 'hot', 'value': r['hot'], 'tip': f'{r["label"]}: '
                        f'{_f3(r["hot"])} I-units read hot'}] if r['hot'] is not None else [])
                  }
                  for r in v['rows']],
                 {'title': 'net of the roll, oil film and softer metal (negative = tight)',
                  'unit': 'I-units'},
                 [_mk(*RANGE_MARK), _mk('used', 'at the inlet weight used', 'diamond', 'solid',
                                        'orange'),
                  _mk('hot', 'as the flatness roll reads it hot', 'circle', 'solid',
                      'purple')]
                 + ([_mk('other', 'the other oil-supply bound', 'square', 'open', 'purple')]
                    if any(r.get('chosen') for r in v['rows']) else []),
                 [_ref_at('zero', 'no band', 0.0)],
                 meaning='where it lies depends on how much the roll warms the oil'),
            [v['sign_text']] + [f'{r["label"]}: ' + ', '.join(
                f'{k} {_f3(x)}' for k, x in r['terms'].items() if x is not None) + ' I-units'
                for r in v['rows'] if r['terms']],
            [f'{r["label"]}: between {_f3(r["low"])} and {_f3(r["high"])} I-units, '
             + (_oil_bound_words(r) if r.get('chosen') else
                f'{_f3(r["used"])} with the oil held, {_f3(r["follows"])} with it following '
                'the valves' if r.get('event') else f'{_f3(r["used"])} at the weight used')
             for r in v['rows']], caveat=v['caveat']))
    v = views['feedback_check_view']
    if v.get('available'):
        pts, words = [], {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five'}
        for k, x in enumerate(v['levels']):              # estimates that coincide: one mark
            same = [p for p in pts if _f3(p['value']) == _f3(abs(x['i_units']))]
            if same:
                same[0]['labels'].append(x['label'])
            else:
                pts.append({'id': 'used' if k == 0 else 'level', 'value': abs(x['i_units']),
                            'labels': [x['label']]})
        for p_ in pts:
            p_['tip'] = (f'{_f3(p_["value"])} I-units: ' + ' and '.join(p_['labels'])
                         + (' (these estimates coincide)' if len(p_['labels']) > 1 else ''))
        n = len(v['levels'])
        dup = [p_ for p_ in pts if len(p_['labels']) > 1]
        cards.append(_card(
            'transfer', f'How large the band is: {words.get(n, n)} estimates', 'model_choices',
            v['text'] + (f' {words.get(len(dup[0]["labels"]), len(dup[0]["labels"])).capitalize()}'
                         f' of the {words.get(n, n)} estimates coincide at '
                         f'{_f3(dup[0]["value"])} I-units.' if dup else ''),
            'The scale is logarithmic: the estimates differ by more than a factor of ten.',
            _rng([{'label': 'largest band', 'low': v['low'], 'high': v['high'],
                   'points': [{'id': p_['id'], 'value': p_['value'], 'tip': p_['tip']}
                              for p_ in pts]}],
                 {'title': 'size of the largest band', 'unit': 'I-units'},
                 [_mk(*RANGE_MARK), _mk('used', 'used by the scores', 'diamond', 'solid',
                                        'orange'),
                  _mk('level', 'another estimate', 'circle', 'solid', 'purple')],
                 log=True, meaning='where it lies depends on how much of a roll stripe the '
                                   'strip tension hides'),
            [v['second_text']] + [f'{x["label"]}: {_f3(abs(x["i_units"]))} I-units'
                                  for x in v['levels']],
            [f'{x["label"]}: {_f3(abs(x["i_units"]))} I-units' for x in v['levels']],
            caveat=v['caveat']))
    v = views['waves_view']
    if v.get('left_out'):
        cards.append(_card('waves', 'Waves: when the strip would start to wave', 'model_choices',
                           v['text'], 'Run in detail to see the wavelength search.', None, [],
                           [v['text']], left_out=True))
    elif v.get('available'):
        cards.append(_card(
            'waves', 'Waves: when the strip would start to wave', 'model_choices', v['text'],
            'Beyond the line the band would make the strip wave.',
            _rng([{'label': r['label'], 'low': r['utilisation'], 'high': r['utilisation'],
                   'points': [{'id': 'use', 'value': r['utilisation'],
                               'tip': f'{r["label"]}: the band is {_f3(r["utilisation"])} '
                                      'times (no unit) what makes the strip wave'}]}
                  for r in v['rows']],
                 {'title': 'band against the onset of waves (log scale)', 'unit': 'times'},
                 [_mk('use', 'band against the onset', 'circle', 'solid', 'blue')],
                 [_ref_at('onset', 'waves start', 1.0)], log=True,
                 meaning='above 1 the strip would wave'),
            [x for x in (v['height_text'], v['table_text']) if x],
            [f'{r["label"]}: {_f3(r["utilisation"])} times the onset' for r in v['rows']],
            caveat=v['caveat']))
    v = views['coil_view']
    if v.get('available'):
        cards.append(_card(
            'winding', 'Winding the coil, lane by lane', 'coil', v['text'],
            'Left of the line at 0 a thicker lane ends up lower than its neighbours.',
            _rng([{'label': 'the lanes', 'low': v['low'], 'high': v['high'],
                   'points': [{'id': 'lane', 'value': x['value'],
                               'tip': f'{x["label"]}: compaction factor {_f3(x["value"])} '
                                      f'(no unit), {x["verdict"]}'} for x in v['lanes']] + [
                       {'id': 'used', 'value': 0.5, 'tip': 'used by the scores: the standard '
                        'coil check assumes a compaction factor of 0.5 (no unit)'}]}],
                 {'title': 'how much of a ridge the coil packs (compaction factor)',
                  'unit': None, 'dimensionless': True},
                 [_mk(*RANGE_MARK), _mk('lane', 'one lane', 'circle', 'solid', 'purple'),
                  _mk('used', 'used by the scores', 'diamond', 'solid', 'orange')],
                 [_ref_at('zero', 'no build-up', 0.0)],
                 meaning='how much of its extra thickness a thicker lane builds up'),
            [x for x in (v['verdicts_text'], v['hardest_text'], v['agree_text'],
                         v['nip_text'], v.get('nip_film_text'), v['stack_text']) if x],
            [f'{x["label"]}: {_f3(x["value"])}, {x["verdict"]}' for x in v['lanes']],
            caveat='The answer turns on the stack stiffness used; one measured law for oily '
                   'aluminium foil is published (13 µm, 0.4 to 3.8 MPa, one measurement).'))
    t = (views['coil_view'] or {}).get('temperature') or {}
    if t.get('available') and t['times'] and t.get('regime') in ('warming', 'at_ambient'):
        warm = t['regime'] == 'warming'
        cold = [x['coldest_c'] for x in t['times'] if x.get('coldest_c') is not None]
        hi = max(cold + [t['winding_c']])
        cards.append(_card(
            'coiltemp', 'How the coil warms' if warm else 'The coil after winding', 'coil',
            (f'The coldest lap lies between {_f3(t["winding_c"])} and {_f3(hi)} °C over the '
             'hold times: the coil is colder than its surroundings and warms up.' if warm else
             t['text']),
            'The dashed lines are the published limits.',
            _rng([{'label': 'coldest lap', 'low': t['winding_c'], 'high': hi,
                   'points': [{'id': 'time', 'value': x['coldest_c'],
                               'tip': f'the coldest lap after {_f3(x["hours"])} h: '
                                      f'{_f3(x["coldest_c"])} °C'} for x in t['times']
                              if x.get('coldest_c') is not None]}],
                 {'title': 'temperature of the coldest lap', 'unit': '°C'},
                 [_mk(*RANGE_MARK), _mk('time', 'after a hold time', 'circle', 'solid',
                                        'purple')],
                 [_ref_at(f'limit{k}', x['label'], x['c']) for k, x in enumerate(t['limits'])],
                 meaning='from the winding temperature up over the hold times'),
            [t['text']] + [f'{x["label"][0].upper() + x["label"][1:]} '
                           f'({_f3(x["c"])} °C): {x["fall_text"]}' for x in t['limits']
                           if x.get('fall_text')],
            [f'after {_f3(x["hours"])} h: {_f3(x["coldest_c"])} °C' for x in t['times']
             if x.get('coldest_c') is not None],
            caveat='The winding temperature is the strip exit temperature, an upper bound.'))
    elif t.get('available') and t['times']:
        lo = min(x['hottest_c'] for x in t['times'])
        cards.append(_card(
            'coiltemp', 'How the coil cools', 'coil',
            f'The hottest lap lies between {_f3(lo)} and {_f3(t["winding_c"])} °C over the '
            'hold times; the start is an upper bound.',
            'The dashed lines are the published limits.',
            _rng([{'label': 'hottest lap', 'low': lo, 'high': t['winding_c'],
                   'points': [{'id': 'time', 'value': x['hottest_c'],
                               'tip': f'the hottest lap after {_f3(x["hours"])} h: '
                                      f'{_f3(x["hottest_c"])} °C'} for x in t['times']]}],
                 {'title': 'temperature of the hottest lap', 'unit': '°C'},
                 [_mk(*RANGE_MARK), _mk('time', 'after a hold time', 'circle', 'solid',
                                        'purple')],
                 [_ref_at(f'limit{k}', x['label'], x['c']) for k, x in enumerate(t['limits'])],
                 meaning='from the winding temperature (an upper bound) down over the hold '
                         'times'),
            [t['text']] + [f'{x["label"][0].upper() + x["label"][1:]} '
                           f'({_f3(x["c"])} °C): {x["fall_text"]}' for x in t['limits']
                           if x.get('fall_text')],
            [f'after {_f3(x["hours"])} h: {_f3(x["hottest_c"])} °C' for x in t['times']],
            caveat='An upper bound: the coil is taken at the strip exit temperature.'))
    v = views['alignment_view']
    if v.get('available'):
        cards.append(_card(
            'alignment', 'Sideways stress from the roller alignment', 'alignment', v['text'],
            'Where the square lies right of the dot, the span is below the start of troughs.',
            _rng([{'label': r['label'], 'low': r['stress_kpa'], 'high': r['critical_kpa'],
                   'points': [{'id': 'stress', 'value': abs(r['stress_kpa']),
                               'tip': f'{r["label"]}: {_f3(r["stress_kpa"])} kPa from your '
                                      'survey'},
                              {'id': 'critical', 'value': r['critical_kpa'],
                               'tip': f'{r["label"]}: troughs start at '
                                      f'{_f3(r["critical_kpa"])} kPa'}]} for r in v['rows']],
                 {'title': 'sideways stress (log scale)', 'unit': 'kPa'},
                 [_mk('stress', 'computed from your survey', 'circle', 'solid', 'blue'),
                  _mk('critical', 'where troughs start', 'square', 'solid', 'purple')],
                 log=True, meaning='from the sideways stress of your survey to the stress that '
                                   'starts troughs'),
            [f'{r["label"]}: {_f3(r["stress_kpa"])} kPa against {_f3(r["critical_kpa"])} kPa'
             for r in v['rows']],
            [f'{r["label"]}: {_f3(r["share"] * 100)} %' for r in v['rows']],
            caveat=v['caveat']))
    v = views['gauge_loop_view']
    if v.get('available') and v['rows']:
        cards.append(_card(
            'gaugeloop', 'Gauge control and coil run-out', 'gauge_control', v['text'],
            'Points left of the line make the foil thinner.',
            _rng([{'label': r['label'], 'low': r['value'], 'high': r['value'],
                   'points': [{'id': 'sens', 'value': r['value'],
                               'tip': f'gauge change: {_f3(r["value"])} % {r["label"]}'}]}
                  for r in v['rows']],
                 {'title': 'gauge change', 'unit': '% per stated unit'},
                 [_mk('sens', 'gauge change', 'circle', 'solid', 'blue')],
                 [_ref_at('zero', 'no change', 0.0)], meaning='gauge change'),
            [x for x in (v['loop_text'], v['trim_text'], v['reel_text']) if x],
            [f'{_f3(r["value"])} % {r["label"]}' for r in v['rows']], caveat=v['caveat']))
    return cards


def _cards_and_more(views, result, case=None):
    cards = _cards_from_views(views, result)
    try:
        status = addon_status(case if case is not None else result['inputs'])
    except (KeyError, TypeError, ValueError, AttributeError):
        status = {}
    cards = [c for c in cards if c['id'] not in CARD_NEEDS_GROUP or any(
        (status.get(g) or {}).get('filled') for g in CARD_NEEDS_GROUP[c['id']])]
    # a card shown for one of several groups goes under a group that is in use (the heat share
    # comes with the oil data too): "From what you added" then lists only groups in use
    for c in cards:
        if c['id'] in CARD_NEEDS_GROUP and not (status.get(c['group']) or {}).get('filled'):
            g = next(g for g in CARD_NEEDS_GROUP[c['id']] if (status.get(g) or {}).get('filled'))
            c.update(group=g, group_title=GROUP_TITLES[g])
    shown = {c['id'] for c in cards}
    more = [{'what': what, 'group': g, 'group_title': GROUP_TITLES[g]}
            for cid, _, g, _, what in CARD_SPECS if what and cid not in shown]
    groups = list(dict.fromkeys(m['group'] for m in more))           # one per group, in order
    words = [f'"{GROUP_TITLES[g]}"' if not (status.get(g) or {}).get('filled') else
             f'further choices in "{GROUP_TITLES[g]}"' for g in groups]
    text = ('More cards are possible with what you can add in step 3: ' + ', '.join(words)
            + '.') if more else ''
    # interface review package 2 (A8): the same, one entry per group, for a closed fold
    by_group = [{'group': g, 'title': GROUP_TITLES[g],
                 'in_use': bool((status.get(g) or {}).get('filled')),
                 'what': [m['what'] for m in more if m['group'] == g]} for g in groups]
    return _complete_cards(cards), {'items': more, 'text': text, 'groups': by_group}


def addon_sections(cards, status=None):
    """The add-on cards under one heading per input group (in the order of the groups), each
    with a one-line summary: the takeaway of its first card. ``status`` (``addon_status`` of
    the case): each heading says whether its group is one the person filled in (``in_use``);
    a group left empty whose cards show because the starting point carries the data (the coil's
    product rules of a worked example) is not something they added."""
    out = []
    home = {sp[0]: sp[2] for sp in CARD_SPECS}
    for gid, title, _, _ in ADDON_GROUPS:
        # a group's own cards first, then one shown here for another group (the heat share)
        cs = sorted((c for c in cards if c['group'] == gid),
                    key=lambda c: home.get(c['id'], gid) != gid)
        if cs:
            real = [c for c in cs if not c.get('left_out')]
            sec = {'group': gid, 'title': title, 'cards': [c['id'] for c in cs],
                   'summary': (real or cs)[0]['takeaway']}
            if status is not None:
                sec['in_use'] = bool((status.get(gid) or {}).get('filled'))
            out.append(sec)
    return out


# ============================================================================= group status
def _group_line(gid, vals, origins=None):
    def has(q):
        return not _empty(vals.get(q))
    if gid == 'flatness_roll':
        if not has('shapemeter_zone_count'):
            return None
        return (f'{vals["shapemeter_zone_count"]} zones of {_f3(vals["shapemeter_zone_width"])} mm'
                if has('shapemeter_zone_width') else f'{vals["shapemeter_zone_count"]} zones')
    if gid == 'thickness_gauge':
        bits = []
        if has('gauge_spot_length'):
            bits.append(f'spot {_f3(vals["gauge_spot_length"])} mm')
        if has('gauge_time_constant'):
            bits.append(f'response {_f3(vals["gauge_time_constant"])} ms')
        return ', '.join(bits) or None
    if gid == 'grinder_report' and has('grinder_marks'):
        n = len(vals.get('roll_profile_scan') or [])
        return ((f'{n} point{"s" if n != 1 else ""}, ' if n else '')
                + 'grinder marks or speeds entered')
    if gid in ('temperature_scan', 'grinder_report', 'pass_records'):
        q = ADDON_Q1[gid]
        n = len(vals.get(q) or [])
        return (f'{n} point{"s" if n != 1 else ""}' if gid in ('temperature_scan',
                                                              'grinder_report')
                else f'{n} record{"s" if n != 1 else ""}' if gid == 'pass_records'
                else f'{n} place{"s" if n != 1 else ""}') if n else None
    if gid == 'mill_data_sheet':
        n = sum(1 for q in ADDON_QUESTIONS[gid] if has(q))
        return f'{n} limit{"s" if n != 1 else ""} entered' if n else None
    if gid == 'roll_drawings':
        bits = []
        if has('rs_bearing_centres') and has('rs_bending_centres'):
            bits.append(f'bearings {_f3(vals["rs_bearing_centres"])} mm and benders '
                        f'{_f3(vals["rs_bending_centres"])} mm apart')
        if has('rs_work_camber') or has('rs_backup_crown'):
            bits.append('ground crowns')
        if has('rs_entry_profile') or has('rs_entry_flatness'):
            bits.append('incoming strip')
        if any(has(q) for q in ('re_end_loss', 're_edge_heaters', 're_edge_tension_limit')):
            bits.append('roll ends')
        return ', '.join(bits) or None
    if gid == 'sprays':
        bits = []
        if has('nozzle_fan_pattern') or has('nozzle_pattern_width') or \
                has('nozzle_flow_exponent'):
            bits.append('nozzle data sheet')
        if has('spray_feed_end') and vals['spray_feed_end'] in bsr.FEED_END_WORDS:
            bits.append('header ' + bsr.FEED_END_WORDS[vals['spray_feed_end']])  # SPEC30 p. 12
        if has('spray_wetted_arc'):
            bits.append(f'sprays wet {_f3(vals["spray_wetted_arc"])}°')
        if has('spray_arcs'):
            n = len(vals['spray_arcs'])
            bits.append(f'{n} spray band{"s" if n != 1 else ""} placed')
        if has('spray_rows'):
            n = len(vals['spray_rows'])
            bits.append(f'{n} row{"s" if n != 1 else ""} of the spray bar')
        return ', '.join(bits) or None
    if gid == 'oil_data':
        names = [QUESTION_GROUP_WORDS.get(q, q) for q in ADDON_QUESTIONS['oil_data'] if has(q)
                 and q != 'friction_stripes'
                 and not (q == 'oil_pressure_law' and vals[q] == 'barus')]   # the default rule
        n = len(vals.get('friction_stripes') or [])
        if n:
            names.append(f'{n} place{"s" if n != 1 else ""} where the film differs')
        return ', '.join(dict.fromkeys(names)) or None
    if gid == 'flatness_control':
        bits = []
        if has('valve_levels_kind'):
            bits.append('valves ' + dict((tuple(v), w) for v, w in QUESTION_BY_ID[
                'valve_levels_kind'].choices)[tuple(vals['valve_levels_kind'])].lower())
        if has('step_test_nozzles'):
            bits.append('a zone step test')
        if vals.get('flatness_target') == 'loose_edges':
            bits.append('a target with loose edges')
        if vals.get('bending_in_loop'):
            bits.append('the bender in the loop')
        return ', '.join(bits) or None
    if gid == 'coil':
        bits = []
        if has('stack_law_kind'):
            bits.append('stack stiffness entered')
        if has('ironing_roll_load'):
            bits.append('ironing roll')
        if has('coil_surface_htc'):
            bits.append('cooling')
        if any(has(q) for q in ('coil_hold_temperature', 'coil_hold_time', 'pinhole_standard',
                                'pinhole_grade')):
            bits.append('product rules')
        return ', '.join(bits) or None
    if gid == 'alignment':
        n = sum(1 for q in ('entry_misalignment', 'exit_misalignment') if has(q))
        return f'{n} span{"s" if n != 1 else ""}' if n else None
    if gid == 'gauge_control':
        bits = []
        if has('gap_mode'):
            bits.append('gauge loop')
        if has('reel_runout'):
            bits.append('entry coil run-out')
        return ', '.join(bits) or None
    if gid == 'model_choices':
        bits = []
        bm = vals.get('bite_model')
        # the starting points use the sheet model or the choice by gauge; the others, or a model
        # the person set themselves (its origin is no longer the starting point's), are a choice
        if bm in ('half_space', 'auto_half_space', 'mattress') or (
                bm in BITE_MODEL_WORDS and (origins or {}).get('bite_model') not in (None,
                                                                                    'preset')):
            bits.append('roll-gap model: ' + BITE_MODEL_WORDS[bm].lower())
        if vals.get('closure_model') == 'load_sharing_curve':
            bits.append('friction law: touching share')
        if has('closure_contact_friction'):
            bits.append('contact friction entered')
        if vals.get('closure_valley_model') in ('eyring', 'newtonian_capped'):
            bits.append('oil friction between the contacts: '
                        + ('from shear data' if vals['closure_valley_model'] == 'eyring'
                           else 'simple liquid, capped'))
        if has('closure_contact_ratio_curve') or has('closure_valley_film_curve'):
            bits.append('own friction curves')
        if any(has(q) for q in ('rate_sensitivity', 'temperature_softening', 'rate_reference',
                                'rate_reference_temperature')) or vals.get('use_rate_temperature'):
            bits.append('speed and temperature factor'
                        + (' (applied)' if vals.get('use_rate_temperature') else ''))
        if vals.get('use_computed_heat_partition'):
            bits.append('computed heat share')
        if has('interface_conductance'):
            bits.append('heat transfer in the roll gap entered')
        if has('shear_cap_factor'):
            bits.append('friction cap entered')
        if vals.get('buckling_model') == 'sine_mode_and_fe':
            bits.append('wavelength search for waves')
        if vals.get('entry_tension_feedback'):
            bits.append('roll model with the entry-tension term')
        return ', '.join(bits) or None
    return None


ADDON_QUESTIONS = {g[0]: g[3] for g in ADDON_GROUPS}
ADDON_Q1 = {g[0]: g[3][0] for g in ADDON_GROUPS}
QUESTION_GROUP_WORDS = {'oil_viscosity_table': 'viscosity table', 'oil_pressure_law': 'pressure '
                        'rule', 'oil_roelands_z': 'pressure rule', 'oil_eyring_stress':
                        'high-pressure shear', 'oil_eyring_coefficient': 'high-pressure shear',
                        'oil_limiting_shear': 'largest shear stress',
                        'oil_limiting_shear_coefficient': 'largest shear stress',
                        'inlet_weight': 'oil and metal across the width',
                        'softening_per_kelvin': 'oil and metal across the width',
                        'oil_flow_per_nozzle': 'oil and metal across the width',
                        'event_oil_supply': 'oil and metal across the width',
                        'oil_flash_point': 'flash point', 'oil_supply_temperature_cap':
                        'site limit', 'lateral_flow_beta': 'sideways metal flow'}


def addon_status(case):
    """{group id: {'filled', 'summary'}} of a BUILT case (what the engine will be given), for
    the one-line view of each add-on group on the page."""
    answers = answers_from_case(case)
    vals = answers['values']
    out = {}
    for gid, title, _, _ in ADDON_GROUPS:
        line = _group_line(gid, vals, answers.get('origins'))
        need = [GROUP_TITLES[n].lower() for n in GROUP_NEEDS.get(gid, ())
                if _group_line(n, vals, answers.get('origins')) is None]
        empty = ('standard choices' if gid == 'model_choices' else
                 'not filled in; the starting point checks the product rules'
                 if gid == 'coil' and isinstance(case.get('recipe_checks'), dict)
                 else 'not filled in')
        out[gid] = {'filled': line is not None,
                    'summary': ('needs: ' + ', '.join(need) + (f' ({line} entered)' if line else
                                                               '')) if need else line or empty,
                    'needs': need}
    return out


def _setup_line(vals):
    """The one-line state of "What the product must meet" (None: nothing filled in)."""
    bits = []
    if not _empty(vals.get('thickness_class')):
        bits.append('a tolerance class')
    if not _empty(vals.get('thickness_tolerance')):
        bits.append(f'your tolerance ±{_f3(vals["thickness_tolerance"])} %')
    if not _empty(vals.get('flatness_limit')):
        bits.append(f'flatness at most {_f3(vals["flatness_limit"])} I-units')
    if not _empty(vals.get('pinhole_standard')) or not _empty(vals.get('pinhole_grade')):
        bits.append('the pinhole order')
    if not _empty(vals.get('weighed_piece_length')):
        bits.append('the weighed piece')
    n = sum(1 for q in SETUP_ADDON_GROUPS[0][3] if q.startswith('disturbance_')
            and not _empty(vals.get(q)))
    if n:
        bits.append(f'{n} disturbance size{"s" if n > 1 else ""}')
    if any(not _empty(vals.get(q)) for q in SETUP_ADDON_GROUPS[0][3] if q.startswith('stock_')):
        bits.append('the stock')
    if not _empty(vals.get('handling_time')):
        bits.append('the handling time')
    return ', '.join(bits) or None


def setup_input_model(case):
    """What the set-up path's inputs show, from the BUILT case: the line of the new group and
    the thickness tolerance classes of the chosen product (the choice of ``thickness_class``),
    each with its standard, the gauges it applies to and how its source was read."""
    answers = answers_from_case(case)
    line = _setup_line(answers['values'])
    pid = ((case.get('setup_check') or {}).get('product') if isinstance(
        case.get('setup_check'), dict) else None) or case['material'].get('product')
    classes = []
    if pid:
        try:
            for c in stg.thickness_classes(pid):
                band = c.get('gauge_band')
                where = ''
                if band:
                    lo, hi = band.get('low_m'), band.get('high_m')
                    where = (f'{scheck.q(lo, "m")} to {scheck.q(hi, "m")}' if lo and hi else
                             f'up to {scheck.q(hi, "m")}' if hi else
                             f'above {scheck.q(lo, "m")}' if lo else '')
                pm = (scheck.q(c['plus_minus'], 'fraction') if c.get('kind') == 'relative'
                      else scheck.q(c['plus_minus'], 'm') if c.get('kind') == 'absolute'
                      else '')
                classes.append({'name': c['name'], 'plus_minus': ('±' + pm) if pm else '',
                                'gauges': where, 'sources': list(c.get('sources') or []),
                                'read_tag': c.get('read_tag') or '',
                                # where it was read, in plain words (the ids stay in the JSON)
                                'provenance': _read_words(c.get('read_tag') or '')})
        except (ValueError, KeyError, TypeError):
            classes = []
    out = {'product_targets': {'filled': line is not None, 'summary': line or 'not filled in: '
                               'the catalogue\'s classes of the product are used'},
           'product': pid, 'thickness_classes': classes}
    out.update(coil_run_input_model(case))
    out.update(between_passes_input_model(case))     # SPEC30 package 11
    out.update(recipe_input_model(case))             # SPEC27 package 7
    return out


# SPEC27 package 7 (L-APP-15): what "Propose passes for me" adds to a set-up run, measured once
# through the engine's set-up path on the recipe worked example (the battery-foil route, 260 µm
# stock to 18 µm, F2 followed along the coil; development machine, 4 cores; the detailed run
# with the proposal overlapped a short test run of about 18 s, so it may read high): the search and the check of the proposed route against the same case run on the
# entered route: quick 34.9 s -> 102.9 s, detailed 79.5 s -> 199.3 s (wall time, the sensitivity
# run off). Said as an estimate on the run bar and the waiting view.
RECIPE_ADDED_S = {'quick': 68, 'detailed': 120}  # [D, SPEC27: analyst choice] measured once


def recipe_asked(case):
    """Whether a case asks the tool to propose the passes (SPEC27 package 7)."""
    sc_ = case.get('setup_check') if isinstance(case, dict) else None
    rc = sc_.get('recipe') if isinstance(sc_, dict) else None
    return isinstance(rc, dict) and rc.get('mode') == 'propose'


def recipe_input_model(case):
    """The one-line state of "How the tool chooses" and "Your recipe values" (from the BUILT
    case), the product gauge the app fills in, and the ready line's words about a proposal."""
    sc_ = case.get('setup_check') if isinstance(case.get('setup_check'), dict) else {}
    rc = sc_.get('recipe') if isinstance(sc_.get('recipe'), dict) else None
    propose = rc is not None and rc.get('mode') == 'propose'
    values, _ = _recipe_answers(case)
    mine = [RECIPE_QUESTION_BY_ID[q].wording.lower() for q, _ in RECIPE_CHOOSE_KEYS + RECIPE_BLOCKING
            if values.get(q) is not None]
    choose = {'filled': bool(mine),
              'summary': (f'{len(mine)} of your own: ' + '; '.join(mine) if mine else
                          'the tool\'s own choices: at most 60 % per pass, equal reductions, a '
                          'tension moved onto a reel\'s limit; the model\'s range and the '
                          'herringbone band mark a pass, they do not stop it')}
    n = sum(1 for q, *_ in RECIPE_PLANT_CELLS if values.get(q) is not None)
    total = len(RECIPE_PLANT_CELLS)
    cells = ((rc or {}).get('plant') or {}).get('cells') or [] if rc else []
    other = len(cells) - n
    origin = values.get('rv_origin') or 'estimated'
    vals = {'filled': bool(n or other),
            'summary': (f'{n} of {total} filled in ({origin})'
                        + (f', and {other} more from the starting point' if other > 0 else '')
                        + ': shown beside the tool\'s values in "Along the coil"'
                        if n or other else 'not filled in: nothing is set beside the tool\'s '
                                            'values')}
    gauge = None
    floor = None
    if propose or values.get('recipe_mode') == 'propose':
        gauge = recipe_product_gauge(case)
        # SPEC29 package 18: the mark of a product gauge covered with a mark, under the field
        fin = (rc or {}).get('final_thickness_m')
        if _isnum(fin) and fin > 0:
            f = recipe_floor(case, fin)
            floor = {'level': f['level'], 'mark': f['mark'], 'note': f.get('note', ''),
                     # the answer it was made for: the page shows the mark only beside it
                     'answer': answer_from_si(RECIPE_QUESTION_BY_ID['recipe_product_gauge'],
                                              fin)}
    ready, short = '', {}
    if propose:
        ready = ('It proposes the passes first, then checks them: on the worked example that '
                 f'adds about {RECIPE_ADDED_S["quick"]} s to a quick run and about '
                 f'{RECIPE_ADDED_S["detailed"]} s to a detailed one (measured once on the '
                 'development machine; an estimate, not a promise).')
        short = {k: f'Proposes the passes (about {v} s more).' for k, v in RECIPE_ADDED_S.items()}
    return {'recipe_choose': choose, 'recipe_values': vals, 'recipe_propose': propose,
            'recipe_gauge': gauge, 'recipe_floor': floor, 'recipe_ready': ready,
            'recipe_ready_short': short}


# SPEC25 package 9: what "Along the coil" adds to the table run, measured through the engine's
# set-up path on the along-coil worked example (development machine, 4 cores, F2 followed):
# quick 18.5 s -> 31.2 s, detailed 43.5 s -> 82.7 s; said as an estimate per pass followed
ALONG_COIL_ADDED_S = {'quick': 13, 'detailed': 39}   # [D, SPEC25: analyst choice] measured once


def _missing_coil_inputs(case, ac):
    """The coil-run questions still needed for a timeline (their wording), with the brief's two
    fallbacks (the entry coil of the pass under study, the cores of the gauge-control reels)."""
    miss = []
    for k in ('thread_speed_m_s', 'thread_length_m', 'tension_on_time_s', 'tail_speed_m_s',
              'tail_length_m', 'heel_wraps'):
        if ac.get(k) is None:
            miss.append(QUESTION_BY_KEY['setup_check.along_coil.' + k].wording)
    for side, w in (('up', 'How fast the mill speeds up (a rate or a time)'),
                    ('down', 'How fast the mill slows down (a rate or a time)')):
        if ac.get(f'ramp_{side}_m_s2') is None and ac.get(f'ramp_{side}_time_s') is None:
            miss.append(w)
    reels = (case.get('foil_gauge_control') or {}).get('reels') or {}
    for k, side in (('entry_core_radius_m', 'entry'), ('exit_core_radius_m', 'exit')):
        if ac.get(k) is None and (reels.get(side) or {}).get('core_radius_m') is None:
            miss.append(QUESTION_BY_KEY['setup_check.along_coil.' + k].wording)
    if ac.get('entry_coil_radius_m') is None and \
            (case.get('kinematics') or {}).get('entry_coil_diameter_m') is None:
        miss.append(QUESTION_BY_KEY['setup_check.along_coil.entry_coil_radius_m'].wording)
    return miss


def coil_run_input_model(case):
    """The one-line state of the three folds of "Your mill" on the set-up path (from the BUILT
    case) and the ready line's words about "Along the coil"."""
    sc_ = case.get('setup_check') if isinstance(case.get('setup_check'), dict) else {}
    ac = sc_.get('along_coil')
    if isinstance(ac, dict):
        n = sum(1 for k in AC_TIMELINE_KEYS if ac.get(k) is not None)
        miss = _missing_coil_inputs(case, ac)
        coil = {'filled': True, 'needs': miss,
                'summary': (f'{n} value{"s" if n != 1 else ""} entered; ' + (
                    'still needed for the timeline: ' + '; '.join(m.lower() for m in miss)
                    if miss else 'enough for the timeline'))}
        each = ac.get('passes') == 'all' or (isinstance(ac.get('passes'), list)
                                             and len(ac['passes']) > 1)
        which = ('each pass followed' if each else _short(ac['passes'][0])
                 if isinstance(ac.get('passes'), list) else 'the last pass')
        ready = ('It includes "Along the coil" for ' + which + ': on the worked '
                 f'example that adds about {ALONG_COIL_ADDED_S["quick"]} s to a quick run and '
                 f'about {ALONG_COIL_ADDED_S["detailed"]} s to a detailed one'
                 + (' per pass' if each else '') + ' (measured on the development machine; '
                 'an estimate, not a promise).')
        # the run bar's one line (finding 9): per kind of run, the seconds it adds
        short = {k: f'Includes "Along the coil" (about {v} s more'
                    + (' per pass' if each else '') + ').'
                 for k, v in ALONG_COIL_ADDED_S.items()}
    else:
        coil = {'filled': False, 'needs': [],
                'summary': 'not filled in: "Along the coil" is not computed'}
        ready, short = '', {}
    ml_ = case.get('mill_limits') if isinstance(case.get('mill_limits'), dict) else {}
    bits = []
    for k, name in (('entry_reel_drive', 'unwind'), ('exit_reel_drive', 'rewind')):
        d = ml_.get(k)
        if not isinstance(d, dict):
            continue
        lims = sum(1 for x in ('max_motor_torque_n_m', 'min_motor_torque_n_m',
                               'max_motor_power_w', 'max_motor_speed_rad_s')
                   if d.get(x) is not None)
        bits.append(f'{name}: ' + ('gear ratio entered' if d.get('gear_ratio') is not None
                                   else 'no gear ratio, so "not computed"')
                    + (f', {lims} limit{"s" if lims != 1 else ""}' if lims else ''))
    reels = {'filled': bool(bits), 'summary': '; '.join(bits) if bits else
             'not filled in: without a gear ratio the reels read "not computed"'}
    law = ((case.get('tribology') or {}).get('speed_law'))
    if isinstance(law, dict) and law.get('form'):
        speed = {'filled': True, 'summary': f'{SPEED_LAW_WORDS[law["form"]].lower()}; from: '
                                            f'{law.get("provenance") or ""}'}
    else:
        speed = {'filled': False, 'summary': 'not filled in: the tool\'s own two friction ends '
                                             'only'}
    return {'coil_run': coil, 'reel_drives': reels, 'speed_law': speed,
            'along_coil_ready': ready, 'along_coil_ready_short': short}


SECTION_WORDS = {'chatter': 'Chatter (roll-stack vibration) checks',
                 'levers': 'What-would-change table for chatter',
                 'gauge_control': 'Gauge control', 'drive': 'Drive train',
                 'incoming_variation': 'Incoming coil variation',
                 'time_simulation': 'Vibration time trace', 'process': 'Oil film, friction and '
                 'pass heating', 'width': 'Across-the-width model'}


BITE_FAILURE_PATTERNS = (     # specific phrases of the engine's roll-gap messages, first match
    ('contact radius ratio', 'the rolls would flatten more than the sheet roll-gap model allows '
                             '(thin, hard strip)'),
    ('flattening fixed point', 'the sheet roll-gap model does not converge for this pass'),
    ('floor of the roll-bite', 'the exit gauge is below the 8 µm that the roll-gap models cover'),
    ('below the 8 um floor', 'the exit gauge is below the 8 µm that the roll-gap models cover'),
    ('bite domain requires exit thickness', 'the exit gauge is below what the sheet roll-gap '
                                            'model covers'),
    ('bite domain requires reduction', 'the pass reduction is outside the range the roll-gap '
                                       'model accepts'),
    ('friction coefficient <=', 'the friction is outside the range the roll-gap model accepts'),
    ('h0/R <= 0.05', 'the strip is too thick for the roll or too narrow for the roll-gap model'),
    ('tensions must stay below', 'the strip tensions are not below the flow stress'),
)


def bite_failure_words(text):
    """A roll-gap (bite) failure in plain words: what happened, then the engine's detail."""
    t = str(text)
    why = next((w for key, w in BITE_FAILURE_PATTERNS if key in t), None)
    lead = 'The roll-gap model could not solve this pass' + (f': {why}' if why else '') + '.'
    return lead + ' Details: ' + words(t)


def _not_assessable(result, causes):
    out = []
    bite_error = result.get('bite_error')
    if bite_error:
        out.append({'what': 'Roll-gap model of the pass where the bands show',
                    'why': bite_failure_words(bite_error), 'kind': 'not_assessable'})
    for k, section_name in SECTION_WORDS.items():
        sec = result.get(k)
        if isinstance(sec, dict) and sec.get('status') in ('NOT_ASSESSABLE', 'FAILED'):
            reason = str(sec.get('reason') or sec.get('error') or 'not computed')
            if bite_error and reason == str(bite_error):
                why = 'needs the roll-gap result of this pass, which could not be computed'
            elif k == 'time_simulation':
                why = ('the vibration time trace was not computed: it would need more time '
                       'steps than the tool allows at this stiffness (the engineering report '
                       'has the detail)')
            else:
                why = engine_message_words(reason)
            out.append({'what': section_name, 'why': why, 'kind': sec['status'].lower()})
        elif isinstance(sec, dict) and sec.get('not_supplied'):
            out.append({'what': section_name, 'why': 'not supplied for this case',
                        'kind': 'not_supplied'})
    sweep = result.get('schedule_sweep')
    for row in (sweep.get('rows') or []) if isinstance(sweep, dict) else []:
        if isinstance(row, dict) and row.get('rejected'):
            out.append({'what': f'Pass {row.get("label", "")} of the route',
                        'why': bite_failure_words(row['rejected']), 'kind': 'not_assessable'})
    w = result.get('width')
    if _good(w):
        ts = w.get('thermal_steady')
        if isinstance(ts, dict) and ts.get('status') in ('NOT_ASSESSABLE', 'FAILED'):
            out.append({'what': 'Roll temperature across the width',
                        'why': engine_message_words(ts.get('reason') or ts.get('error')),
                        'kind': ts['status'].lower()})
        sc = w.get('shape_chain') or {}
        if sc.get('status') not in (None, 'EVALUATED'):
            out.append({'what': 'Strip-shape part of the width model',
                        'why': engine_message_words(sc.get('reason')), 'kind': 'not_assessable'})
        for f in w.get('failures') or []:
            out.append({'what': 'Part of the width model', 'why': engine_message_words(f),
                        'kind': 'failed'})
    for c in causes:
        if c['standing'] == 'NOT_ASSESSABLE':
            out.append({'what': c['name'], 'why': 'nothing entered so far speaks for or '
                        'against it', 'kind': 'cause_not_assessable'})
    return out


STANDING_LIMITATIONS = (
    'One stand of a four-high mill is modelled; multi-stand effects are not.',
    'Closed-gap rolling (work rolls touching beside the strip at foil gauge) is not modelled in '
    'the shortlist; the roll model of your roll drawings shows it beside the shortlist.',
    'Nothing in the tool has been compared with plant data; the weights of the evidence rules '
    'are engineering judgement.',
    'The score is an ordinal tally of fit, not a measure of how likely a cause is.')


# ============================================================================= pass names
# A pass is named the way the route step shows it: entry and exit gauge ("50 → 30 µm"), with
# "this pass" on the pass where the bands show and "alternative route" where the route row says
# so; never the case's short pass codes (S1, F2, ALT1, "case pass").
PASS_VIEWS = ('gauge_view', 'temperature_view', 'friction_view', 'heat_share_view',
              'flow_stress_view', 'mill_limits_view')
CASE_PASS_LABELS = ('case', 'case pass')
ALTERNATIVE = re.compile(r'(?<![\w-])(alt(ernative)?|ALT\d+)(?![\w-])', re.I)
PASS_CODE = re.compile(r'[A-Z]{1,4}\d{1,2}')


def gauge_words(entry_m, exit_m):
    """'50 → 30 µm', '260 → 135 µm': a pass by its gauges, always in µm, as the charts and the
    set-up views name it (review round 2 of package 2: one unit on a page)."""
    if entry_m is None or exit_m is None:
        return None
    return f'{_um_words(entry_m * 1e6)} → {_um_words(exit_m * 1e6)} µm'


def _um_words(x):
    """A gauge in µm: three significant figures, four from 1,000 µm (no digit of a mm gauge
    such as 1.234 mm is lost)."""
    x = round(x, 6)
    return _fixed(x, 4 if abs(x) >= 1000 else 3)


_MM_PASS = re.compile(r'(?<![\w.])(\d+(?:\.\d+)?) → (\d+(?:\.\d+)?) mm\b')


def um_pass_words(text):
    """A pass named by its gauges in mm inside a sentence ('S1, 0.26 → 0.135 mm') in µm
    ('S1, 260 → 135 µm'), each number with the significant figures it was written with."""
    if not isinstance(text, str) or ' mm' not in text:
        return text

    def one(t):
        return _fixed(round(float(t) * 1000, 6), max(1, _sig_digits(t)))
    return _MM_PASS.sub(lambda m: f'{one(m.group(1))} → {one(m.group(2))} µm', text)


# review round 2 of package 2: comparison signs and a bare "C" written after a temperature, in
# words on the screen (the engine's text and the report keep them)
_NUM_ = r'[+-]?\d+(?:\.\d+)?'
_SIGN_WORDS = {'<=': 'at most', '≤': 'at most', '>=': 'at least', '≥': 'at least',
               '<': 'below', '>': 'above'}
# a sign that stands alone before a number: not inside a formula or a code name ("h<=0.5",
# "T>=3"), not part of an arrow ("->", "=>", "<-")
_SIGN = re.compile(r'(?<![\w<>=\-])(<=|>=|≤|≥|<|>)(?![=>\-])\s?(?=' + _NUM_ + r'(?![\w-]))')
# "speed >= the critical speed": a two-character sign standing as a word between two words
# (two letters at least on each side: "a <= b" stays a formula)
_SIGN_WORD = re.compile(r'(?<=[a-z]{2} )(<=|>=|≤|≥) (?=[a-z]{2})')
# "38-45 C" (a range of temperatures): a hyphen between two plain numbers, a bare C after them
_C_RANGE = re.compile(r'(?<![\w.\-])(\d+(?:\.\d+)?)\s?[-–]\s?(\d+(?:\.\d+)?)\s?(C|um)(?![\w\-])')
# "75 C": a plain number (not part of a code such as "S2" or "PT-T1") and a C that is a word
# of its own (not "C1", not "C-frame", not "°C")
_C_ONE = re.compile(r'(?<![\w.\-])(' + _NUM_ + r')\s?C(?![\w\-])')
# "50 um": micrometres written without the µ sign
_UM = re.compile(r'(?<![\w.\-])(' + _NUM_ + r')\s?um(?![\w\-])')


def screen_signs(text):
    """Text for the screen with "<= 75 C" as "at most 75 °C", "> 0.02" as "above 0.02",
    "38-45 C" as "38 to 45 °C" and "50 um" as "50 µm". Only a sign standing before a number and a C standing after a
    number are changed; formulas, code names, arrows and hyphenated words stay as written."""
    if not isinstance(text, str):
        return text
    out = _C_RANGE.sub(lambda m: f'{m.group(1)} to {m.group(2)} '
                       + ('°C' if m.group(3) == 'C' else 'µm'), text)
    out = _C_ONE.sub(lambda m: f'{m.group(1)} °C', out)
    out = _UM.sub(lambda m: f'{m.group(1)} µm', out)
    out = _SIGN_WORD.sub(lambda m: 'is ' + _SIGN_WORDS[m.group(1)] + ' ', out)
    return _SIGN.sub(lambda m: _SIGN_WORDS[m.group(1)] + ' ', out)


def screen_text(text):
    """Every on-screen string of a summary: passes in µm, signs and bare units in words."""
    return screen_signs(um_pass_words(text))


SCREEN_RAW_KEYS = ('observed', 'expected', 'criterion', 'engine_text', 'engine_texts',
                   'engine_limitations', 'sources', 'read_tag')
# SPEC28 package 8: ids and typed values are data, never words on the screen: no walk that puts
# words on the screen (pass names, µm, signs) touches them, so an id stays what it was made as
# (a pass id "F2" is the same in every view of one result). None of these keys existed before
# revision 2, so leaving them out of the walks changes nothing that was there.
TYPED_KEYS = ('pass_id', 'chart_id', 'limit_id', 'num', 'closest_by_pass',
              'chart_ids', 'toggle_with')        # SPEC28 package 10: ids, never words
SCREEN_RAW_KEYS += TYPED_KEYS


def _screen_walk(obj, fn):
    """The same structure with ``fn`` applied to every string the page shows (engine records
    and source ids left as they are)."""
    if isinstance(obj, dict):
        return {k: (v if k in SCREEN_RAW_KEYS else _screen_walk(v, fn)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_screen_walk(v, fn) for v in obj]
    return fn(obj) if isinstance(obj, str) else obj


def pass_names(case):
    """{label as the case and the engine write it: plain name} for the pass where the bands show
    and every route pass, plus the short codes of the route labels (for sentences)."""
    ps = case.get('pass') or {}
    this = gauge_words(ps.get('entry_thickness_m'), ps.get('exit_thickness_m'))
    names = {k: (this + ' (this pass)') if this else 'this pass' for k in CASE_PASS_LABELS}
    codes = {}
    for r in case.get('schedule') or []:
        lab = r.get('label')
        if not lab:
            continue
        if lab in CASE_PASS_LABELS:
            # by pass identity, never by label (as the route friction rows): in the engine's
            # text 'case pass' is the pass under study, so a schedule row labelled the same way
            # never renames it; that row is named by its own gauges where it is listed by index
            continue
        w = gauge_words(r.get('entry_thickness_m'), r.get('exit_thickness_m')) or lab
        if ALTERNATIVE.search(lab):
            w += ' (alternative route)'
        names[lab] = w
        code = lab.split()[0]
        if PASS_CODE.fullmatch(code) and code not in codes:
            codes[code] = w
    return names, codes


def proposed_pass_names(result):
    """({label: plain name}, {code: plain name}) of the passes a recipe proposed (SPEC27
    package 7): '260 → 133 µm (proposed)', by the gauges of the search's own passes."""
    rc = _rc_block(result) or {}
    search = rc.get('search') or {}
    by_pass = {p.get('pass'): p for p in search.get('passes') or []}
    names, codes = {}, {}
    for i, p in enumerate([p for p in rc.get('passes') or [] if p.get('proposed')], start=1):
        lab = p.get('label')
        sp = by_pass.get(i) or {}
        g = gauge_words(sp.get('entry_thickness_m'), sp.get('exit_thickness_m'))
        if not lab or not g:
            continue
        names[lab] = g + ' (proposed)'
        code = lab.split()[0]
        if PASS_CODE.fullmatch(code):
            codes.setdefault(code, g + ' (proposed)')
    return names, codes


def _rename_proposed(obj, result):
    """SPEC27 package 7: the set-up views with the proposed passes named by their gauges
    ('35.1 → 18 µm (proposed)'), never by the search's short codes (P1, P2, ...)."""
    names, codes = proposed_pass_names(result)
    if not codes:
        return obj
    subs = []
    gw = r'[\d.]+ ?→ ?[\d.]+ (?:mm|µm)'
    for code, name in sorted(codes.items(), key=lambda x: -len(x[0])):
        subs.append((re.compile(r'(?<![\w→.-])' + re.escape(code) + r'(?:,? ' + gw + r'|'
                                r' \(' + gw + r'\))(?: \(proposed\))?'), name))
    for lab in sorted(names, key=len, reverse=True):
        subs.append((re.compile(re.escape(lab)), names[lab]))
    for code, name in sorted(codes.items(), key=lambda x: -len(x[0])):
        subs.append((re.compile(r'(?<![\w→.-])' + re.escape(code) + r'(?![\w-])'), name))

    def walk(o):
        if isinstance(o, dict):
            return {k: (v if k in SCREEN_RAW_KEYS else walk(v)) for k, v in o.items()}
        if isinstance(o, list):
            return [walk(v) for v in o]
        if not isinstance(o, str):
            return o
        for rx, w in subs:
            o = rx.sub(lambda m: w, o)
        return o
    return walk(obj)


def _rename_entered(obj, result):
    """SPEC27 package 7: in the recipe views, the passes you entered named by their gauges
    ('your pass 85 → 50 µm'), never by the case's labels or short codes; "your" keeps them
    apart from the proposed passes. A route row the search names by its first word and exit
    gauge is found by that exit gauge."""
    inputs = result.get('inputs') or {}
    names, codes = pass_names(inputs)
    names = {k: v for k, v in names.items() if k not in CASE_PASS_LABELS}
    if not names:
        return obj
    by_exit = {}
    for r in inputs.get('schedule') or []:
        if r.get('label') in names and _isnum(r.get('exit_thickness_m')):
            by_exit.setdefault(f'{_um_words(r["exit_thickness_m"] * 1e6)} µm', names[r['label']])
    subs = [(re.compile(r'\b(?:the )?route row \S+ \(exit gauge ([^(),]+), the nearest\)'),
             lambda m: ('your pass ' + by_exit[m.group(1)] + ' (the nearest exit gauge)')
             if m.group(1) in by_exit else m.group(0))]
    short = re.compile(r'(?i)pass \d+')
    for lab in sorted(names, key=len, reverse=True):
        e = re.escape(lab) + r'(?!\w|\.\d)'
        w = 'your pass ' + names[lab]
        subs += [(re.compile(r'\byour pass ' + e), lambda m, w=w: w),
                 (re.compile(r'\byour ' + e), lambda m, w=w: w),
                 (re.compile(r'\broute row ' + e), lambda m, w=w: w)]
        if not short.fullmatch(lab):          # an app's "pass 1" only where it is a pass of yours
            subs.append((re.compile(re.escape(lab)), lambda m, w=w: w))
    for code in sorted(codes, key=len, reverse=True):
        e = re.escape(code)
        w = 'your pass ' + codes[code]
        subs += [(re.compile(r'\b(?:the )?route row ' + e + r'(?![\w-])'), lambda m, w=w: w),
                 (re.compile(r'(?<![\w→.-])' + e + r'(?![\w-])'), lambda m, w=w: w)]
    subs.append((re.compile(r'\b(?:your (?:pass )?)+your pass '), lambda m: 'your pass '))

    def walk(o):
        if isinstance(o, dict):
            return {k: (v if k in SCREEN_RAW_KEYS else walk(v)) for k, v in o.items()}
        if isinstance(o, list):
            return [walk(v) for v in o]
        if not isinstance(o, str):
            return o
        for rx, f in subs:
            o = rx.sub(f, o)
        return o
    return walk(obj)


def _recipe_names(acv, result):
    """The along-coil view with the proposed passes named plainly, and its recipe fold with
    the entered passes named plainly too."""
    acv = _rename_proposed(acv, result)
    if isinstance(acv, dict) and isinstance(acv.get('recipe_states'), dict):
        acv['recipe_states'] = _rename_entered(acv['recipe_states'], result)
    return acv


def _rename_passes(obj, names, codes):
    """The same structure with every pass label and pass code in its strings replaced by the
    plain pass name."""
    if isinstance(obj, dict):
        return {k: (v if k in TYPED_KEYS else _rename_passes(v, names, codes))
                for k, v in obj.items()}
    if isinstance(obj, list):
        return [_rename_passes(v, names, codes) for v in obj]
    if not isinstance(obj, str):
        return obj
    if obj in names:
        return names[obj]
    for lab in sorted(names, key=len, reverse=True):
        if lab not in CASE_PASS_LABELS and lab in obj:
            obj = obj.replace(lab, names[lab])
    obj = re.sub(r'(?<![\w-])case pass(?![\w-])', names['case pass'], obj)
    for code in sorted(codes, key=len, reverse=True):
        obj = re.sub(r'(?<![\w→.-])' + re.escape(code) + r'(?![\w-])', codes[code], obj)
    return obj


# ============================================================================= SPEC28 package 8
# Typed values, ids and complete chart descriptions (summary revision 2). Added keys only: a table
# cell or chart point keeps its text and gains its number (SI in tables, the axis's own unit in
# charts), its unit and a stable id beside it, made where the text is made from the same number
# (L17), so that sorting, filtering, a pinned pass and CSV (package 9) and the ECharts adapter
# (package 10) never parse words. Every chart is described in one of four shapes (``CHART_KINDS``)
# with the same keys: ``chart_id`` (unique in the result), ``kind``, ``x_kind``, ``x_axis`` and
# ``y_axis`` ({title, unit, unit_label, log, min, max}), ``series`` (each with ``id``, ``label``,
# ``mark`` {id, shape, fill, dash, colour token}, ``step`` and ``points`` [{x, y, tip, pass_id}]),
# ``references`` ({id, value or from/to, label, tip}), ``description`` and ``text_alternative``.
# ``points`` are the marks a person can point at, each with ``tip`` (today's tooltip words, made
# here with the page's own number format, ``js_sig``); a line drawn through many values (a
# profile across the width, a step response, the zone error) carries them as ``line`` ([x, y]
# pairs) and only its marked points in ``points``, so that the summary does not grow by the
# lengths of its lines; where the chart already holds that line's two arrays in the axes' units
# (a step response, the zone error) ``line_from`` names them by their path in the chart
# ({'x': ['curves', 0, 'time_s'], 'y': ['curves', 0, 'i_units']}) instead of repeating them.
COLOUR_TOKENS = ('blue', 'orange', 'purple', 'neutral', 'ink', 'soft', 'more', 'less', 'free',
                 'ac-line', 'out', 'red')
CHART_KINDS = ('card', 'along_coil', 'recipe', 'pass_view', 'between_passes')   # SPEC30 p. 11
X_KINDS = ('pass', 'time', 'width', 'speed', 'value')
CASE_PASS_ID = 'case'


def pass_id(label):
    """The stable id of a pass in every view of one result: the route code of its label ('F2'
    of 'F2 0.030->0.018 mm (plant pass 2, final)', 'P1' of a proposed pass), 'case' for the pass
    where the bands show on the causes path, else the label itself."""
    if not isinstance(label, str) or not label:
        return None
    if label in CASE_PASS_LABELS:
        return CASE_PASS_ID
    code = label.split()[0]
    return code if PASS_CODE.fullmatch(code) else label


def result_pass_ids(result):
    """Every pass id a view of ``result`` may name: the route (schedule, the set-up check's
    route) and its proposed passes, and the pass where the bands show."""
    inp = result.get('inputs') or {}
    ids = {CASE_PASS_ID}
    for r in inp.get('schedule') or []:
        if isinstance(r, dict) and pass_id(r.get('label')):
            ids.add(pass_id(r.get('label')))
    sc_ = result.get('setup_check') if isinstance(result.get('setup_check'), dict) else {}
    for lab in (sc_.get('route') or {}).get('labels') or []:
        ids.add(pass_id(lab))
    for p in sc_.get('passes') or []:
        ids.add(pass_id(p.get('label')))
    for p in (_rc_block(result) or {}).get('passes') or []:
        if pass_id(p.get('label')):
            ids.add(pass_id(p.get('label')))
    return ids


def _js_locale(d):
    """A decimal as the page's ``Number.toLocaleString('en-GB')`` writes it (thousands commas,
    no trailing zeros)."""
    neg = d.is_signed()
    s = format(abs(d), 'f')
    whole, _, frac = s.partition('.')
    frac = frac.rstrip('0')
    whole = f'{int(whole):,}'
    return ('-' if neg else '') + whole + ('.' + frac if frac else '')


def js_sig(x, n=3):
    """The page's ``sig(x, n)`` (``01_core.js``): ``n`` significant figures, at most ten
    decimals, thousands commas; '–' for a value that is not a number. Used for a chart tip made
    here in the words today's chart writes."""
    if not _isnum(x):
        return '–'
    if x == 0:
        return '0'
    d = min(max(0, (n or 3) - 1 - math.floor(math.log10(abs(x)))), 10)
    return _js_locale(decimal.Decimal(x).quantize(decimal.Decimal(1).scaleb(-d),
                                                  rounding=decimal.ROUND_HALF_UP))


def js_round(x):
    """The page's ``Math.round`` (halves up)."""
    r = math.floor(x)
    return int(r + 1 if x - r >= 0.5 else r)


def js_num(x):
    """A number as the page writes it by string concatenation."""
    if isinstance(x, float) and x.is_integer():
        return str(int(x))
    return str(x)


def mm_int(m):
    """The page's ``mmInt``: whole millimetres with thousands commas."""
    if not _isnum(m):
        return '–'
    v = js_round(m * 1000)
    return ('-0' if v == 0 and m < 0 else f'{v:,}') + ' mm'


def _mark(m):
    """A series' mark from the chart's mark words: the existing mark id with its shape, fill, dash
    and colour token (never a colour value)."""
    return {'id': m['id'], 'shape': m.get('shape', 'line'), 'fill': m.get('fill', 'solid'),
            'dash': m.get('line', m.get('dash', 'solid')), 'colour': m.get('colour', 'blue')}


def _mk_of(chart, mid):
    return next((m for m in chart.get('marks') or [] if m.get('id') == mid), None)


def r6(x):
    """A typed number as it goes into the summary: a computed float to 6 significant digits
    (no more digits than it has meaning for; every text beside it is coarser), lists and dicts
    of them alike; anything else as it is. Used wherever package 8 writes a typed number; never
    on an existing key."""
    if isinstance(x, float):
        return float(f'{x:.6g}') if math.isfinite(x) else x
    if isinstance(x, list):
        return [r6(v) for v in x]
    if isinstance(x, dict):
        return {k: r6(v) for k, v in x.items()}
    return x


def _pt(x, y=None, tip=None, pid=None, **extra):
    p = {'x': r6(x), 'y': r6(y)}
    if tip is not None:
        p['tip'] = tip
    if pid is not None:
        p['pass_id'] = pid
    p.update(r6(extra))
    return p


def _ser(sid, label, mark, points, step=False, **extra):
    """A series; ``points`` None where ``points_from`` names the chart's own point list."""
    s = {'id': sid, 'label': label, 'mark': mark, 'step': step}
    if points is not None:
        s['points'] = points
    s.update(extra)
    return s


def _ax(title, unit, unit_label=None, log=False, lo=None, hi=None, **extra):
    a = {'title': title, 'unit': unit, 'unit_label': unit if unit_label is None else unit_label,
         'log': log, 'min': r6(lo), 'max': r6(hi)}
    a.update(r6(extra))
    return a


def text_alt(lead, lines=(), from_points=True, from_card=False):
    """A chart's "chart as a list" (SPEC28 package 8): one lead line, then the ``tip`` of every
    point of every series in order (``from_points``; not repeated here), then ``lines`` (what
    no point says: hatched passes, a range end off the chart); for a card chart, the card's own
    ``text_alternative`` (``from_card``)."""
    return {'lead': lead, 'from_points': from_points, 'lines': list(lines),
            'from_card': from_card}


def _merge_missing(old, new):
    """``old`` with the keys of ``new`` it does not have (an existing key keeps its value)."""
    out = dict(old)
    for k, v in new.items():
        out.setdefault(k, v)
    return out


def chart_complete(chart, chart_id, kind, x_kind, x_axis, y_axis, series, references=(),
                   description='', text_alternative=None, **extra):
    """``chart`` with the keys of a complete chart description added where missing (R3: an
    existing key keeps its name, type and value; an existing axis, series or reference gains
    only the keys it lacks)."""
    out = dict(chart or {})
    out.setdefault('chart_id', chart_id)
    out.setdefault('id', chart_id)
    out.setdefault('kind', kind)
    out.setdefault('x_kind', x_kind)
    for key, ax in (('x_axis', x_axis), ('y_axis', y_axis)):
        if key not in out:
            out[key] = ax
        elif isinstance(out[key], dict) and isinstance(ax, dict):
            out[key] = _merge_missing(out[key], ax)
        elif out[key] is None and ax is not None:
            out[key + '_desc'] = ax            # the key exists as null: described beside it
    if isinstance(out.get('series'), list):
        old = out['series']
        assert len(old) == len(series), (chart_id, len(old), len(series))
        out['series'] = [_merge_missing(o, s) for o, s in zip(old, series)]
    else:
        out['series'] = list(series)
    refs = [r6(r) for r in references]
    if isinstance(out.get('references'), list):
        by = {r.get('id'): r for r in refs}
        out['references'] = [_merge_missing(r, by.get(r.get('id'), {}))
                             for r in out['references']]
    else:
        out['references'] = refs
    out.setdefault('description', description)
    out.setdefault('text_alternative', text_alternative if text_alternative is not None
                   else text_alt('', from_points=False))
    for k, v in extra.items():
        out.setdefault(k, v)
    return out


# ---------------------------------------------------------------- package 8: card charts
ZONE_WORDS = {'zone_shows': 'zone that would show',
              'zone_not': 'zone that would probably not show', 'profile': 'modelled flatness'}


def _width_axis(c, old):
    """The width charts keep the strip drawing's scale: x in mm from the strip edge, the axis
    fixed to the barrel (both ends), as the drawing draws it."""
    start = c['strip_start_m']
    barrel = c.get('barrel_length_m') or (c['strip_end_m'] + c['strip_start_m'])
    return _ax(old.get('title', ''), 'mm', lo=-start * 1000, hi=(barrel - start) * 1000,
               strip=[0.0, (c['strip_end_m'] - start) * 1000])


def _xmm(z, start):
    """A barrel position as mm from the strip edge (binary noise dropped, as ``_mm_from``)."""
    return round((z - start) * 1000, 6)


def _line(xs, ys):
    """The drawn line of a dense series, as [x, y] pairs (no marks of its own)."""
    return [[r6(x), r6(y)] for x, y in zip(xs, ys)]


def _card_series(c):
    """(series, references, x axis, y axis, x kind) of one card chart, from the spec's own data;
    tips in today's words (``06b_charts.js``)."""
    t = c['type']
    xa, ya = c.get('x_axis') or {}, c.get('y_axis') or {}
    mk = {m['id']: _mark(m) for m in c.get('marks') or []}
    rows = c.get('rows') or []

    def pid(r):
        return r.get('pass_id') if isinstance(r, dict) else None
    if t == 'zones':
        start, thr = c['strip_start_m'], c['threshold_i_units']
        shows, notv = [], []
        for z in c['zones']:
            r = z.get('reading_i_units')
            where = (f'Zone {z["index"] + 1} ({mm_int(z["start_m"] - start)} to '
                     f'{mm_int(z["end_m"] - start)} from the strip edge)')
            p = _pt(_xmm(z['start_m'], start), r, x2=_xmm(z['end_m'], start), zone=z['index'])
            if not _isnum(r):
                p['tip'] = where + ': does not cover the strip'
                notv.append(p)
                continue
            s = abs(r) >= thr
            p['tip'] = (where + ' would read ' + js_sig(r, 3) + ' I-units: '
                        + ('would show' if s else 'would probably not show'))
            (shows if s else notv).append(p)
        mx = max([thr] + [abs(z['reading_i_units']) for z in c['zones']
                          if _isnum(z.get('reading_i_units'))]
                 + [abs(y) for y in c['profile']['i_units']])
        series = []
        for sid, pts in (('zone_shows', shows), ('zone_not', notv)):
            m = mk.get(sid) or _mark({'id': sid, 'shape': 'bar', 'fill': 'solid' if sid ==
                                      'zone_shows' else 'open', 'colour': 'blue'})
            # the words of the page's ZONE_MARKS where the card lists no such mark
            series.append(_ser(sid, (_mk_of(c, sid) or {}).get('label', ZONE_WORDS[sid]), m,
                               pts, bars='spans'))
        series.append(_ser('profile', (_mk_of(c, 'profile') or {}).get(
                               'label', ZONE_WORDS['profile']),
                           mk.get('profile') or _mark({'id': 'profile', 'colour': 'orange'}),
                           [], line=_line([_xmm(z, start) for z in c['profile']['z_m']],
                                          c['profile']['i_units'])))
        refs = [{'id': 'band_level', 'value': thr, 'values': [thr, -thr],
                 'tip': '± ' + js_sig(thr, 3) + ' I-units: band level'}]
        return series, refs, _width_axis(c, xa), _ax(ya.get('title', ''), ya.get('unit'),
                                                     lo=-mx, hi=mx), 'width'
    if t == 'width_lines':
        start = c['strip_start_m']
        series = []
        for k, s in enumerate(c['series']):
            sid = s.get('id') or f's{k}'
            vals = s['values']
            ip = 0
            for i, v in enumerate(vals):
                if abs(v) > abs(vals[ip]):
                    ip = i
            z, v = s['z_m'][ip], vals[ip]
            pts = [_pt(_xmm(z, start), v, f'{s["label"]}: {js_sig(v, 3)} {c["unit"]} at '
                       f'{mm_int(z - start)} from the strip edge ('
                       + ('longer fibre: loose' if v > 0 else 'shorter fibre: tight') + ')')]
            series.append(_ser(sid, s['label'], mk.get(sid) or _mark({'id': sid}), pts,
                               line=_line([_xmm(z, start) for z in s['z_m']], vals)))
        return series, [], _width_axis(c, xa), _ax(ya.get('title', ''), ya.get('unit')), 'width'
    if t == 'width_band':
        start, end = c['strip_start_m'], c['strip_end_m']
        mid = (start + end) / 2
        series = []
        for s in c['series']:
            zs, vs = s['z_m'], s['values']
            ic = 0
            for i, z in enumerate(zs):
                if abs(z - mid) < abs(zs[ic] - mid):
                    ic = i
            pts = [_pt(_xmm(zs[i], start), vs[i],
                       f'{s.get("name") or s["label"]}: exit gauge {js_sig(vs[i], 4)} '
                       f'{c["unit"]}, {mm_int(zs[i] - start)} from the strip edge'
                       + (' (near the strip centre)' if q == 1 else ''), fill=('solid' if q == 1
                                                                               else 'open'))
                   for q, i in enumerate((0, ic, len(zs) - 1))]
            series.append(_ser(s['id'], s['label'], mk.get(s['id']) or _mark({'id': s['id']}),
                               pts, line=_line([_xmm(z, start) for z in zs], vs)))
        refs = ([{'id': 'between', 'between': [s['id'] for s in c['series'][:2]],
                  'tip': 'shaded: ' + next((r['label'] for r in c.get('references') or []
                                            if r.get('id') == 'between'), '')}]
                if len(c['series']) == 2 else [])
        return series, refs, _width_axis(c, xa), _ax(ya.get('title', ''), ya.get('unit')), 'width'
    if t == 'bars':
        pct = c.get('unit') == 'percent'
        m = (c.get('marks') or [{}])[0]

        def fmt(v):
            return js_sig(v * 100, 2) + ' %' if pct else js_sig(v, 3) + ' times'
        vals = [r['value'] for r in rows] + [c['line']]
        lo, hi = (0.0, 100.0) if pct else (min(0.8, min(vals)), max(vals) * 1.08)
        pts = [_pt(r['value'] * 100 if pct else r['value'], r['label'],
                   r.get('tip') or f'{r["label"]}: {fmt(r["value"])}', pid(r)) for r in rows]
        ref = (c.get('references') or [{}])[0]
        refs = [{'id': ref.get('id', 'line'), 'value': c['line'] * 100 if pct else c['line'],
                 'tip': f'{c.get("line_label", "")}: {fmt(c["line"])}'}]
        return ([_ser(m.get('id', 'bar'), m.get('label', ''), _mark(m), pts, bars='from_axis')],
                refs, _ax(xa.get('title', ''), xa.get('unit'), lo=lo, hi=hi),
                _ax(ya.get('title', ''), ya.get('unit'), categories=True), 'value')
    if t == 'pass_levels':
        lw = _mk_of(c, 'with') or {}
        series = [
            _ser('with', lw.get('label', ''), mk.get('with') or _mark({'id': 'with'}),
                 [_pt(r['with_feedback'], r['label'],
                      f'{r["label"]}, {lw.get("label", "")}: {js_sig(r["with_feedback"], 2)} '
                      'I-units for 1 % more friction at one place', pid(r),
                      credible=r.get('credible')) for r in rows]),
            _ser('without', (_mk_of(c, 'without') or {}).get('label', ''),
                 mk.get('without') or _mark({'id': 'without'}),
                 [_pt(r['compliance_only'], r['label'],
                      f'{r["label"]}, without the feedback (compliance alone): '
                      f'{js_sig(r["compliance_only"], 2)} I-units for 1 % more friction', pid(r),
                      credible=r.get('credible')) for r in rows])]
        return (series, [], _ax(xa.get('title', ''), xa.get('unit'), log=True, magnitude=True),
                _ax(ya.get('title', ''), ya.get('unit'), categories=True), 'value')
    if t == 'records':
        kw = {'force': 'from the force', 'slip': 'from the forward slip',
              'torque': 'from the torque'}
        series = []
        for m in c.get('marks') or []:
            pts = []
            for r in rows:
                for p in r['points']:
                    if p.get('kind') != m['id']:
                        continue
                    pts.append(_pt(p['value'], r['label'],
                                   f'{r["label"]}, friction {kw.get(p["kind"], "")}: '
                                   f'{js_sig(p["value"], 3)} (no unit)'
                                   + (f', between {js_sig(p["low"], 3)} and '
                                      f'{js_sig(p["high"], 3)} for the measuring error'
                                      if _isnum(p.get('low')) else ''),
                                   x_lo=p.get('low'), x_hi=p.get('high')))
            series.append(_ser(m['id'], m['label'], _mark(m), pts))
        refs = []
        if _isnum(c.get('case_value')):
            lab = next((r['label'] for r in c.get('references') or [] if r.get('id') == 'case'),
                       'case')
            refs.append({'id': 'case', 'value': c['case_value'],
                         'tip': f'{lab}: a friction coefficient of {js_sig(c["case_value"], 3)} '
                                '(no unit)'})
        return (series, refs, _ax(xa.get('title', ''), xa.get('unit'), unit_label='no unit'),
                _ax(ya.get('title', ''), ya.get('unit'), categories=True), 'value')
    if t == 'route_friction':
        series = []
        for m in c.get('marks') or []:
            pts = []
            for r in rows:
                if m['id'] == 'used' and _isnum(r.get('used')):
                    pts.append(_pt(r['used'], r['label'], f'{r["label"]}: {r["line"]}', pid(r)))
                elif m['id'] == 'ends' and r.get('ends') and _isnum(r['ends'][0]):
                    pts.append(_pt(r['ends'][0], r['label'],
                                   f'{r["label"]}: at a 5 % lower and a 5 % higher flow stress, '
                                   f'with the same force, the friction is '
                                   f'{js_sig(r["ends"][0], 3)} to {js_sig(r["ends"][1], 3)} '
                                   '(no unit)', pid(r), x2=r['ends'][1]))
                elif m['id'] == 'contact' and r.get('contact'):
                    pts.append(_pt(r['contact'][0], r['label'],
                                   f'{r["label"]}: from the roll contact alone the force allows '
                                   f'a friction between {js_sig(r["contact"][0], 3)} and '
                                   f'{js_sig(r["contact"][1], 3)} (no unit)', pid(r),
                                   x2=r['contact'][1]))
            series.append(_ser(m['id'], m['label'], _mark(m), pts))
        return (series, [], _ax(xa.get('title', ''), xa.get('unit'), unit_label='no unit'),
                _ax(ya.get('title', ''), ya.get('unit'), categories=True), 'value')
    if t == 'cycle':
        series = []
        for k, s in enumerate(c['series']):
            m = _mk_of(c, f's{k}') or {'id': f's{k}'}
            pts = sorted(((a, tk - 273.15) for a, tk in zip(s['angle_deg'], s['temperature_k'])),
                         key=lambda q: q[0])
            a, tc = pts[-1]
            series.append(_ser(f's{k}', s['label'], _mark(m), [
                _pt(a, tc, f'{s["label"]}: {js_sig(tc, 3)} °C just before the roll gap')],
                line=[list(q) for q in pts], end_label=bool(m.get('direct_label'))))
        return (series, [], _ax(xa.get('title', ''), xa.get('unit'), lo=0, hi=360),
                _ax(ya.get('title', ''), ya.get('unit')), 'value')
    if t == 'shares':
        series = [
            _ser('entered', (_mk_of(c, 'entered') or {}).get('label', 'entered'),
                 mk.get('entered') or _mark({'id': 'entered'}),
                 [_pt(r['entered'] * 100, r['label'],
                      f'{r["label"]}, entered: {js_sig(r["entered"] * 100, 2)} % of the heat '
                      'stays in the strip', pid(r)) for r in rows if _isnum(r.get('entered'))]),
            _ser('computed', (_mk_of(c, 'computed') or {}).get('label', 'computed'),
                 mk.get('computed') or _mark({'id': 'computed'}),
                 [_pt(r['computed'] * 100, r['label'],
                      f'{r["label"]}, computed by the tool: {js_sig(r["computed"] * 100, 2)} %',
                      pid(r)) for r in rows])]
        refs = []
        if c.get('band'):
            lab = next((r['label'] for r in c.get('references') or []
                        if r.get('id') == 'measured'), 'measured')
            refs.append({'id': 'measured', 'from': c['band'][0] * 100,
                         'to': c['band'][1] * 100,
                         'tip': f'{lab}: {js_sig(c["band"][0] * 100, 2)} to '
                                f'{js_sig(c["band"][1] * 100, 2)} % of the heat stays in the '
                                'strip'})
        return (series, refs, _ax(xa.get('title', ''), xa.get('unit'), lo=0, hi=100, clip=True),
                _ax(ya.get('title', ''), ya.get('unit'), categories=True), 'value')
    if t == 'loads':
        series = [_ser(p['id'], p['label'], mk.get(p['id']) or _mark({'id': p['id']}),
                       [_pt(p['value'], None, f'{p["label"]}: a load of '
                            f'{js_round(p["value"])} (no unit) on the published foil case')])
                  for p in c['points']]
        fam = next((r['label'] for r in c.get('references') or [] if r.get('id') == 'family'),
                   'family')
        refs = [{'id': 'published', 'value': c['published'],
                 'tip': f'Published figure: a load of {js_num(c["published"])} (no unit)'},
                {'id': 'family', 'from': c['range'][0], 'to': c['range'][1],
                 'tip': f'{fam} give a load of {js_round(c["range"][0])} to '
                        f'{js_round(c["range"][1])} (no unit), depending on a detail the paper '
                        'does not state'}]
        lo = min(c['range'][0], c['points'][1]['value']) - 10
        hi = max(c['range'][1], c['published']) + 10
        return (series, refs, _ax(xa.get('title', ''), xa.get('unit'), unit_label='no unit',
                                  lo=lo, hi=hi), None, 'value')
    if t == 'range':
        vals = [v for r in rows for v in [r.get('low'), r.get('high')]
                + [p['value'] for p in r.get('points') or []] if _isnum(v)]
        vals += [x['value'] for x in c.get('references') or [] if _isnum(x.get('value'))]
        log = bool(c.get('log')) and all(v > 0 for v in vals)
        series = []
        for m in c.get('marks') or []:
            pts = []
            for r in rows:
                if m['id'] == 'range':
                    if _isnum(r.get('low')) and _isnum(r.get('high')) and r['high'] > r['low']:
                        pts.append(_pt(r['low'], r['label'],
                                       f'{r["label"]}: from {js_sig(r["low"], 3)} to '
                                       f'{js_sig(r["high"], 3)} {r.get("unit") or "no unit"}'
                                       + (f'; {r["meaning"]}' if r.get('meaning') else ''),
                                       x2=r['high']))
                    continue
                for p in r.get('points') or []:
                    if p.get('id') == m['id']:
                        pts.append(_pt(p['value'], r['label'], p.get('tip') or
                                       f'{r["label"]}: {js_sig(p["value"], 3)}'))
            series.append(_ser(m['id'], m['label'], _mark(m), pts))
        refs = [{'id': x['id'], 'value': x.get('value'),
                 'tip': x.get('tip') or f'{x["label"]}: {js_sig(x.get("value"), 3)}'}
                for x in c.get('references') or [] if _isnum(x.get('value'))]
        return (series, refs, _ax(xa.get('title', ''), xa.get('unit'), log=log),
                _ax(ya.get('title', ''), ya.get('unit'), categories=True), 'value')
    if t == 'valve_map':
        ts, lev = c['time_s'], c['levels']
        dead = c.get('no_authority') or []
        n = len(lev[0]) if lev else 0
        segs = []
        for z in range(n):
            k0 = 0
            for k in range(1, len(ts) + 1):
                if k == len(ts) or lev[k][z] != lev[k0][z]:
                    lv = lev[k0][z]
                    a = ts[k0 - 1] if k0 else 0
                    d = bool(dead[z]) if z < len(dead) else False
                    segs.append(_pt(a, z + 1, f'Valve {z + 1}'
                                    + (': no authority (blocked), held at ' if d else ': ')
                                    + f'{js_round(lv * 100)} % open from {js_round(a)} s to '
                                      f'{js_round(ts[k - 1])} s', x2=ts[k - 1], value=lv))
                    k0 = k
        e = c.get('error') or {}
        ei = e.get('i_units') or []
        ip = 0
        for i, v in enumerate(ei):
            if v > ei[ip]:
                ip = i
        et = e.get('time_s') or []
        epts = ([_pt(et[ip], ei[ip], f'Largest zone error {js_sig(ei[ip], 3)} I-units at '
                     f'{js_round(et[ip])} s')] if et and ei else [])
        ml, me = _mk_of(c, 'level') or {'id': 'level'}, _mk_of(c, 'error') or {'id': 'error'}
        emax = max(ei + [1])
        series = [_ser('level', ml.get('label', ''), _mark(ml), segs, bars='segments',
                       shade='value'),
                  _ser('error', me.get('label', ''), _mark(me), epts, y_axis='y2',
                       line_from={'x': ['error', 'time_s'], 'y': ['error', 'i_units']})]
        return (series, [], _ax(xa.get('title', ''), xa.get('unit'), lo=0,
                                hi=ts[-1] if ts else 1),
                _ax(ya.get('title', ''), ya.get('unit'), categories=True, lo=1, hi=n,
                    inverse=True), 'time')
    if t == 'step_response':
        series = []
        tmax = 0
        for k, cv in enumerate(c['curves']):
            m = _mk_of(c, f'c{k}') or {'id': f'c{k}'}
            tmax = max(tmax, cv['time_s'][-1])
            t_, v = cv['time_s'][-1], cv['i_units'][-1]
            series.append(_ser(f'c{k}', cv['label'], _mark(m), [
                _pt(t_, v, f'{cv["label"]}: {js_sig(v, 3)} I-units after {js_round(t_)} s')],
                line_from={'x': ['curves', k, 'time_s'], 'y': ['curves', k, 'i_units']},
                end_label=bool(m.get('direct_label'))))
        refs = [{'id': x['id'], 'value': x['value'],
                 'tip': x.get('tip') or f'{x["label"]}: {js_sig(x["value"], 3)} s'}
                for x in c.get('references') or [] if _isnum(x.get('value'))]
        return (series, refs, _ax(xa.get('title', ''), xa.get('unit'), lo=0, hi=tmax),
                _ax(ya.get('title', ''), ya.get('unit')), 'time')
    if t == 'limits_grid':
        # stays hand-drawn (package 10.1, O25): a table of margin marks; its cells carry their
        # pass and limit ids and shares (the limits grid of ``_mill_limits_view``)
        return ([], [], _ax(xa.get('title', ''), xa.get('unit')),
                _ax(ya.get('title', ''), ya.get('unit'), categories=True), 'value')
    raise ValueError(f'no chart description for card type {t!r}')


HATCH_WORDS = {'not_credible': 'not credible, left out',
               'outside_model_range': 'outside the model\'s range, left out',
               'no_bite': 'no roll-gap result, left out'}
PASS_VIEW_MARK = {'id': 'value', 'shape': 'circle', 'fill': 'solid', 'dash': 'solid',
                  'colour': 'blue'}


def _hatch_kind(p):
    return ('not_credible' if p.get('not_credible') else 'outside_model_range'
            if p.get('outside_model_range') else 'no_bite' if p.get('no_bite') else None)


def gauge_charts(gv):
    """SPEC28 package 8: "Thinner or thicker" (``_gauge_view``, after its passes are named) as
    one chart description per quantity: the passes thickest to thinnest on the x axis, the
    hatched passes with their reason, the tips of today's marks (``04_pictos.js``,
    ``multiples``)."""
    if not gv.get('available'):
        return []
    ps = gv['passes']
    cats = [{'pass_id': p.get('pass_id'), 'label': js_sig(p['exit_thickness_m'] * 1e6, 3)
             if _isnum(p.get('exit_thickness_m')) else '–'} for p in ps]
    hatched = [{'pass_id': p.get('pass_id'), 'reason': _hatch_kind(p),
                'words': HATCH_WORDS[_hatch_kind(p)]} for p in ps if _hatch_kind(p)]
    out = []
    for qt in gv['quantities']:
        f = 1e6 if qt['unit'] == 'um' else 1e-6 if qt['unit'] == 'mpa' else 1
        pts = []
        for p in ps:
            v = p['values'].get(qt['key'])
            if not _isnum(v) or p.get('not_credible'):
                continue
            y = v * f
            pts.append(_pt(p.get('pass_id'), y, f'{p["label"]}: {js_sig(y, 3)} {qt["unit_label"]} '
                           f'({p["credibility_words"]})', p.get('pass_id')))
        ys = [q['y'] for q in pts]
        lo, hi = min(ys + [0]), max(ys + [0])
        if hi == lo:
            hi = lo + 1
        out.append(chart_complete(
            {}, 'gauge-' + qt['key'], 'pass_view', 'pass',
            _ax('exit gauge, µm; thinner →', 'µm', categories=cats),
            _ax(qt['label'], qt['unit_label'], lo=lo, hi=hi),
            [_ser('value', qt['label'], dict(PASS_VIEW_MARK), pts)],
            description=(f'{qt["label"]} for each pass, thickest on the left, thinnest on the '
                         f'right. {qt["reading"][:1].upper()}{qt["reading"][1:]}.'),
            text_alternative=text_alt(
                f'{qt["label"]} ({qt["unit_label"]}), pass by pass:',
                [f'{p["label"]}: hatched, {HATCH_WORDS[_hatch_kind(p)]}' for p in ps
                 if _hatch_kind(p)]),
            hatched=hatched, quantity=qt['key'],
            key_notes=[{'id': 'hatched-' + k, 'words': 'Hatched pass: ' + HATCH_WORDS[k],
                        'mark': {'shape': 'hatch', 'colour': 'soft'}}
                       for k in dict.fromkeys(h['reason'] for h in hatched)]))
    return out


def temperature_chart(tv):
    """SPEC28 package 8: the temperature chart (``_temperature_view``) as a description: bars
    per pass, thickest to thinnest exit gauge (passes of one gauge in their schedule order),
    the final passes and the others as two series, the published limit as a reference
    (``04_pictos.js``, ``tempSvg``)."""
    if not tv.get('available'):
        return None
    rows = [x for _, x in sorted(enumerate(tv['rows']), key=lambda o: (
        -(o[1]['exit_thickness_m'] if _isnum(o[1].get('exit_thickness_m')) else -1), o[0]))]
    lim = ((tv.get('coil_limits_c') or {}).get('leaving_final_pass')
           if tv.get('battery_limits_apply') and tv.get('coil_limits_c') else None)
    cats = [{'pass_id': x.get('pass_id'), 'label': js_sig(x['exit_thickness_m'] * 1e6, 3)
             if _isnum(x.get('exit_thickness_m')) else '–'} for x in rows]
    series = []
    for sid, label, colour, final in (('final', 'Final pass of a route', 'ink', True),
                                      ('other', 'Other passes', 'soft', False)):
        series.append(_ser(sid, label, {'id': sid, 'shape': 'bar', 'fill': 'solid',
                                        'dash': 'solid', 'colour': colour}, [
            _pt(x.get('pass_id'), x['value_c'],
                f'{x.get("pass_name") or x["label"]}: {js_round(x["value_c"])} °C'
                + (' (final pass)' if x.get('is_final_pass') else ''), x.get('pass_id'))
            for x in rows if bool(x.get('is_final_pass')) == final], bars='from_axis'))
    hi = max([x['value_c'] for x in rows] + [lim or 0, 100])
    refs = ([{'id': 'coil_limit', 'value': lim, 'colour': 'red', 'dash': 'dashed',
              'label': f'Published coil limit leaving the final pass: {js_num(lim)}\u00a0°C',
              'tip': f'Published coil limit leaving the final pass: {js_num(lim)}\u00a0°C'}]
            if lim else [])
    return chart_complete(
        {}, 'temperature', 'pass_view', 'pass',
        _ax('exit gauge of each pass, µm; thinner →', 'µm', categories=cats),
        _ax('modelled strip exit temperature', '°C', lo=0, hi=hi), series, refs,
        description='Modelled strip exit temperature per pass'
        + (f' against the published coil limit of {js_num(lim)} °C' if lim else '') + '. '
        + tv.get('caveat', ''),
        text_alternative=text_alt('Modelled strip exit temperature, pass by pass:'))


def _complete_cards(cards):
    """Every card chart with its complete description (package 8), beside the chart as
    ``chart_description``: the chart keeps exactly its numbers (every number of a card chart is
    a number of the result, tested since SPEC17), the description carries the axes' units. Its
    ``line_from`` paths name arrays of the card's ``chart`` (``data_key``)."""
    out = []
    for card in cards:
        c = card.get('chart')
        if isinstance(c, dict):
            series, refs, xa, ya, xk = _card_series(c)
            old_refs = {r.get('id'): r for r in c.get('references') or []}
            refs = [dict(old_refs.get(r['id'], {}), **r) for r in refs] + [
                dict(r) for rid, r in old_refs.items() if rid not in {x['id'] for x in refs}]
            card = dict(card, chart_description=chart_complete(
                {}, 'card-' + card['id'], 'card', xk,
                dict(c.get('x_axis') or {}, **xa) if xa is not None else None,
                dict(c.get('y_axis') or {}, **ya) if ya is not None else None,
                series, refs,
                description=' '.join(x for x in (card.get('takeaway'), card.get('how_to_read'))
                                     if x),
                text_alternative=text_alt('', from_points=False, from_card=True),
                type=c['type'], hand_drawn=c['type'] == 'limits_grid', data_key='chart'))
        out.append(card)
    return out


# ============================================================================= the set-up path
# SPEC24 package 10. The views of a set-up check for the page. Words, order and status marks are
# those of the report's set-up part (package 9): its text helpers are called here, so the app and
# the report say the same thing; the page receives words and numbers, never HTML. Every number is
# read from the result; nothing is recomputed. No verdict: a margin from a screening model against
# a literature or entered limit.
WAYS_IN = (
    ('causes', 'Find causes of a fault on the strip or coil',
     'Pick what you see: the tool shortlists the causes that fit and says what to check next.',
     'see'),
    ('setup', 'Check a set-up',
     'Enter the product, the passes and the mill, or let the tool propose the passes: it shows '
     'how close each limit is, from a screening model. It is not a verdict.', 'rolling'),
)
# issue 99: what a front card shows under its sentence, and the words of its main button. The
# kinds of fault are not listed again: the card draws the groups and the answers of the question
# named here. What a set-up check covers: the words, and the view of ``setup_summary`` each is
# read from (a test checks that a set-up result has it).
WAY_KINDS_QUESTION = {'causes': 'fault_kind'}
SETUP_COVERS = (
    ('The limits of the mill and the product, pass by pass', ('setup_view',)),
    ('Strip break indicators', ('setup_view', 'break_indicators')),
    ('Output and drive energy', ('setup_view', 'output_energy')),
    ('The coil from thread to tail', ('along_coil_view',)),
    ('A recipe from the route, or passes proposed for you', ('setup_recipe_view',)),
)
WAY_BUTTONS = {'causes': 'Start', 'setup': 'Check a set-up'}


def way_front(way_id):
    """The front page's data of one way in, beside its title and sentence (``/api/meta``)."""
    return {'button': WAY_BUTTONS[way_id], 'kinds_question': WAY_KINDS_QUESTION.get(way_id),
            'covers': [w for w, _ in SETUP_COVERS] if way_id == 'setup' else []}


WAY_IDS = tuple(w[0] for w in WAYS_IN)
SETUP_STEPS = ('rolling', 'mill')
SETUP_EXAMPLES = (
    ('example_setup_check', 'band_diagnosis_setup_check.json',
     'Worked example: checking the battery-foil route',
     'The mill-data example\'s route S1 to F2 (stock route assumed), checked pass by pass '
     'against the published limits of Li-ion collector foil and the mill data sheet. Running it '
     'computes the table; what moves it is offered afterwards as its own step. The mill values '
     'are synthetic.'),
    # SPEC25 package 9
    ('example_along_coil', 'band_diagnosis_along_coil.json',
     'Worked example: following the battery-foil pass along its coil',
     'The checked battery-foil route with the final pass F2 followed along its coil: threading, '
     'the ramps, the run, the slow-down and the tail, with a direct drive assumed for both '
     'reels. Running it computes the table and "Along the coil". Every mill and coil value is '
     'synthetic, not a mill.'),
    # SPEC26 package 3
    ('example_setup_forces', 'band_diagnosis_setup_check_forces.json',
     'Worked example: the battery-foil route from logged roll forces',
     'The battery-foil route S1 to F2 with a roll force logged for every pass and no friction '
     'entered: the tool works each pass\'s friction out of its force. The forces are synthetic '
     '(what the tool computes for the set-up example at friction 0.03, rounded), not a mill. It '
     'opens at once; a quick check took about 20 s and a detailed one about 43 s on the '
     'development machine.'),
    # SPEC27 package 7
    ('example_recipe', 'band_diagnosis_recipe.json',
     'Worked example: proposing passes for battery foil, and comparing them with the plant\'s',
     'The tool proposes the passes from a 260 µm stock to the 18 µm product within the limits it '
     'knows of, checks them as a route, follows the last one along its coil and sets them beside '
     'the plant\'s five passes and eight of its recipe values. Every mill, coil and recipe value '
     'is synthetic, not taken from a mill. A quick run took about two minutes on the '
     'development machine.'),
    # SPEC30 package 13: the machine as it is (waits, roll set, ground crown, stop, weighed coil,
    # a deflector roll, a header fed from one end), all synthetic
    ('example_machine_today', 'band_diagnosis_machine_today.json',
     'Worked example: the battery-foil mill as it is',
     'The battery-foil route with 10 h waits between passes, today\'s rolls, a stop and a '
     'one-sided spray header. The values are synthetic, not a mill\'s.'),
)
# Interface review package 3 (finding 5): the line under the two cards of the front screen; each
# link opens its worked example on its own way in (shown only when the example is available)
FRONT_EXAMPLES_LEAD = 'or look at a worked example:'
FRONT_EXAMPLES = (('example_battery_foil', 'bands on battery foil'),
                  ('example_setup_check', 'checking the battery-foil route'),
                  ('example_along_coil', 'following the battery-foil pass along its coil'))
# SPEC24 package 10 review (finding 9): the questions of the pass that say "where the bands show"
# are worded for the set-up path there, in the fields and in their error texts
SETUP_WORDINGS = {'entry_gauge': 'Entry gauge of the pass under study',
                  'exit_gauge': 'Exit gauge of the pass under study'}


def way_words(text, way_in):
    """An error or notice text in the words of the way in: on the set-up path the questions of
    ``SETUP_WORDINGS`` are named as the set-up path names them."""
    if way_in != 'setup' or not isinstance(text, str):
        return text
    for qid, w in SETUP_WORDINGS.items():
        text = text.replace(QUESTION_BY_ID[qid].wording, w)
    return text


# and the key mill values whose help speaks of bands' stripes, said for a set-up check
SETUP_HELPS = {
    'spray_htc': 'Not pinned down in the literature: 2500-4300 W/(m²·K) simulated for kerosene '
                 'on a work roll. The roll\'s temperature differences across the width fall as it '
                 'rises.',
    'strip_heat_share': 'An assumption unless measured; the only measured foil-mill value is '
                        '11-33 %. The roll\'s temperature differences across the width scale '
                        'with the heat going into the rolls.'}
SETUP_WORDS = {
    'wordings': SETUP_WORDINGS, 'helps': SETUP_HELPS,
    'route_help': 'The passes in rolling order; the last one makes the product. Each pass is '
                  'checked as its own case.',
    'route_wording': 'The passes of the route, in rolling order',
    'product_help': PRODUCT_REQUIRED_TEXT + ' The tool compares every pass with the published '
                    'limits of this product, and the last pass with what the product must meet.',
    'pass_heading': 'The pass under study',
    'pass_howto': 'One pass of the route that the tool computes in full (its roll stack, shape '
                  'and coil); "Study this pass" in the route copies a pass here. Every other '
                  'pass of the route is computed as its own case.',
    'side_note': 'The result will be margins from a screening model against published or '
                 'entered limits, pass by pass: not a verdict on the product.',
    'run_label': 'Check the set-up',
}
SETUP_STAGES = ('Checking the inputs', 'The pass under study',
                'Every other pass of the route, each as its own case',
                'Each pass against the limits of the product and the mill')
SENSITIVITY_STAGES = SETUP_STAGES + (
    'The pass re-solved with each setting moved, two steps each way',
    'Each window checked by one more re-solved state')
SETUP_STATEMENT = breport.SC_STATEMENT
SETUP_KIND_ORDER = tuple(breport.SC_KINDS)
CANNOT_SAY = (       # status -> the collapsed line's words, one check / several checks
    ('SET_BEFORE_OR_AFTER_ROLLING', 'is set before or after rolling; the tool cannot say',
     'are set before or after rolling; the tool cannot say'),
    ('NO_MODEL', 'has no model in the tool', 'have no model in the tool'),
    ('LIMIT_ONLY_NO_MODEL', 'has a published limit and no model in the tool',
     'have a published limit and no model in the tool'),
    ('NO_PUBLISHED_LIMIT', 'has no published limit', 'have no published limit'),
    ('INFORMATION_ONLY', 'has a published window, for information only',
     'have a published window, for information only'),
    ('LIMIT_NOT_ENTERED', 'has no limit entered (the mill\'s data sheet or the oil data)',
     'have no limit entered (the mill\'s data sheet or the oil data)'),
    ('NOT_ASSESSED_NEEDS_YOUR_VALUE', 'needs your value', 'need your value'),
    ('LIMIT_IN_ANOTHER_UNIT_NOT_COMPARED', 'has its limit in another unit or condition: not '
     'compared', 'have their limit in another unit or condition: not compared'),
    ('NOT_ASSESSABLE', 'cannot be assessed on this pass', 'cannot be assessed on this pass'),
    ('CASE_PASS_ONLY', 'is computed for the pass under study only',
     'are computed for the pass under study only'),
    ('ARISES_IN_DOUBLED_PASS_NOT_MODELLED', 'arises in the doubled pass: not modelled',
     'arise in the doubled pass: not modelled'),
    ('NOT_KNOWN_WHETHER_LAST_PASS_IS_DOUBLED', 'depends on whether the last pass is doubled, '
     'which is not entered', 'depend on whether the last pass is doubled, which is not '
     'entered'),
)
SETUP_HOW_TO_READ = (
    'Each line compares one model value of the pass with one limit. The bar is the margin as a '
    'share of the limit: to the right of the middle line the room left, to the left how far the '
    'value is past it (a "›" marks more than the whole limit). Two estimates are drawn together '
    'as one bar from the one to the other. Hover, tap or tab to a bar for the value, the limit '
    'and where it comes from.')
SETUP_LEGEND_ORIGINS = ('entered', 'published', 'computed', 'tool_threshold')


_NOT_VALIDATED = re.compile(r'\bnot validated\b')


def _no_verdict_words(obj):
    """The set-up views say "not checked" where an engine source note says "not validated" (no
    verdict word reaches the page, SPEC24 package 10); every other word unchanged."""
    if isinstance(obj, str):
        return _NOT_VALIDATED.sub('not checked', obj)
    if isinstance(obj, list):
        return [_no_verdict_words(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _no_verdict_words(v) for k, v in obj.items()}
    return obj


def _sv_kind_words(row):
    kind, w = breport.sc_status_words(row)
    return kind, clean(w)


def _short(label):
    return breport._sc_short_label(label)


def _bar(row):
    """The margin bar of a row: the margin as a share of its limit, clipped at the whole limit
    each way (``beyond_*`` marks the clip); None for a row without a share (a temperature, the
    touching rolls, a check without a number). Drawn from the same numbers as the label (L17)."""
    if row.get('class_id') in breport.SC_KISS:
        return None
    fr = row.get('margin_fraction_range')
    if fr and len(fr) >= 2 and all(_isnum(x) for x in fr[:2]):
        a, b = sorted(fr[:2])
    elif _isnum(row.get('margin_fraction')):
        a = b = row['margin_fraction']
    else:
        return None
    return {'lo': max(-1.0, min(1.0, a)), 'hi': max(-1.0, min(1.0, b)),
            'beyond_lo': a < -1.0, 'beyond_hi': b > 1.0}


def _isnum(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _limit_words(row):
    lim = breport._sc_limit(row)
    if lim:
        return lim
    st = row.get('status')
    if st in breport.SC_MARGIN_STATUSES:
        return 'a check without a number'
    if st in ('NO_MODEL', 'SET_BEFORE_OR_AFTER_ROLLING') and \
            (row.get('limit_source') or {}).get('sources'):
        return 'published (see details)'
    return breport.SC_NO_LIMIT.get(st, 'not compared')


def _value_words(row):
    v = breport._sc_value(row)
    if v:
        return v
    st = row.get('status')
    if st in breport.SC_MARGIN_STATUSES:
        within, outside = breport.SC_NO_NUMBER.get(row.get('class_id'), ('within', 'outside'))
        return outside if breport.sc_status_kind(row) == 'outside' else within
    return breport.SC_NO_VALUE_WORDS.get(st, 'no value')


def _row_num(row):
    """SPEC28 package 8: the numbers of a set-up row as its value, limit, margin and share words
    show them (``band_report._sc_value``, ``_sc_limit``, ``_sc_margin``; the bar's share), in SI
    with the engine's units: one number where the words give one (``value``, ``limit``,
    ``margin``), both ends in ``*_range`` instead where they give two ('94.3 to 97.3 kN',
    'outside by 0.757 to 3.64 percentage points'), the key left out where they give none (an
    absent key means the row has no such number); 6 significant digits. ``share_lo`` and
    ``share_hi`` are the margin as a signed share of the limit (negative: outside), the numbers
    the margin bar is drawn from, not clipped; equal where the row has one share."""
    def one(x):
        return (x, x, x) if _isnum(x) else (None, None, None)
    vr = row.get('value_range')
    if vr and vr[0] != vr[1]:                                   # as _sc_value
        v, vlo, vhi = None, vr[0], vr[1]
    else:
        v, vlo, vhi = one(row.get('value'))
    lim = row.get('limit')
    if row.get('limit_range'):                                  # as _sc_limit
        a, b = row['limit_range'][:2]
        lv, llo, lhi = one(a) if a == b else (None, a, b)
    elif isinstance(lim, list):
        lv, llo, lhi = None, lim[0], lim[1]
    else:
        lv, llo, lhi = one(lim)
    mr = row.get('margin_range')
    if mr and len(mr) >= 2 and mr[0] != mr[1]:
        m, (mlo, mhi) = None, sorted(mr[:2])
    else:
        m = row.get('margin') if _isnum(row.get('margin')) else None
        mlo = mhi = m
    bar = _bar(row)
    if bar is None:
        slo = shi = None
    else:
        fr = row.get('margin_fraction_range')
        slo, shi = (sorted(fr[:2]) if fr and len(fr) >= 2 and all(_isnum(x) for x in fr[:2])
                    else (row['margin_fraction'], row['margin_fraction']))
    unit = row.get('value_unit') or None
    out = {'value': v, 'unit': unit if vlo is not None else None,
           'limit': lv, 'limit_unit': (row.get('limit_unit') or unit) if llo is not None else None,
           'margin': m, 'margin_unit': unit if mlo is not None else None,
           'share_lo': slo, 'share_hi': shi}
    for k, lo, one_, hi in (('value', vlo, v, vhi), ('limit', llo, lv, lhi),
                            ('margin', mlo, m, mhi)):
        if lo is not None and one_ is None:
            out[k + '_range'] = [lo, hi]                       # the words give two numbers
    # an absent key: the row has none (the words give no such number)
    return r6({k: x for k, x in out.items() if x is not None})


def _row_view(row, sc_, label, names, weakest=None):
    kind, words_ = _sv_kind_words(row)
    cond = breport._sc_condition(row, sc_, label)
    origin = row.get('limit_origin') if breport._sc_has_limit(row) else None
    src = row.get('limit_source') or {}
    source = breport._sc_title(row)
    details = [breport.sc_plain(row.get('sentence') or '', names)]
    for e in row.get('estimates') or []:
        if e.get('value') is not None and len(row.get('estimates') or []) > 1:
            details.append(breport.sc_plain(e.get('name') or '', names) + ': '
                           + scheck.q(e['value'], row.get('value_unit') or ''))
    if src.get('standard') or src.get('sources'):
        details.append('Limit: ' + breport.sc_plain(src.get('standard') or '', names)
                       + (f'; {src["note"]}' if src.get('note') else '')
                       + (f'. Sources: {", ".join(src["sources"])}' if src.get('sources') else '')
                       + (f', read as {src["read_tag"]}' if src.get('read_tag') else '') + '.')
    name = row.get('plain_name') or row.get('name') or ''
    margin = _sc_margin_plain(row)
    value, limit = _value_words(row), _limit_words(row)
    og = breport.SC_ORIGIN_WORDS.get(origin or '', '')
    tip = (f'{name}: {value}; limit {limit}' + (f' ({og}' + (f': {source}' if source else '')
                                                 + ')' if og else '')
           + (f'; {margin}' if margin else '') + f'; {words_}' + (f', {cond}' if cond else '')
           + ('; ' + FLAT_ROLLS_LINE[:1].lower() + FLAT_ROLLS_LINE[1:]
              if isinstance(row.get('camber_basis'), dict) else '')
           # SPEC30 package 11: a strip temperature of a pass after a wait
           + ('; ' + WITH_WAITS_WORDS if _isnum(row.get('entry_temperature_offset_k')) else ''))
    return {'class_id': row.get('class_id'), 'group': row.get('group'), 'name': clean(name),
            'status': row.get('status'), 'kind': kind, 'status_words': words_,
            'condition': clean(plain_reason(breport.sc_plain(cond, names))),
            'value': clean(value),
            'limit': clean(limit), 'origin': origin, 'origin_words': og,
            'source': clean(source), 'margin': clean(margin), 'bar': _bar(row),
            'closest': bool(weakest and weakest.get('class_id') == row.get('class_id')),
            'tip': clean(breport.sc_plain(tip, names)),
            'reason': clean(plain_reason(breport._sc_reason(row)))
            if row.get('status') == 'NOT_ASSESSABLE' else '',
            'details': [clean(d) for d in details if d],
            # SPEC28 package 8: the row's id (its check) and its numbers
            'id': row.get('class_id'), 'pass_id': pass_id(label), 'num': _row_num(row),
            # SPEC30 package 10: a row that read a roll stack made with flat rolls (only then)
            **({'camber_basis': {'entered': False, 'words': FLAT_ROLLS_LINE}}
               if isinstance(row.get('camber_basis'), dict) else {}),
            # SPEC30 package 12: the thickness row of a strip off the barrel centre says why
            # its estimate with the rolls touching is missing (only on such a row)
            **({'off_centre': {'words': OFF_CENTRE_TAG,
                               'tip': clean(_cap1(row['rolls_touching_reason'])) + '.'}}
               if isinstance(row.get('rolls_touching_reason'), str) else {}),
            # SPEC30 package 11: the value read after the waits entered (only on such a row)
            **({'with_waits': {'words': WITH_WAITS_WORDS,
                               'tip': (f'After the waits you entered; '
                                       f'{_bp_c(row["value_at_entered_entry_k"])} at the entry '
                                       'temperature you entered.'
                                       if _isnum(row.get('value_at_entered_entry_k')) else
                                       'After the waits you entered.'),
                               'offset_k': r6(row['entry_temperature_offset_k']),
                               'value_at_entered_entry_k': r6(row.get('value_at_entered_entry_k'))}}
               if _isnum(row.get('entry_temperature_offset_k')) else {})}


# SPEC26 package 3: the friction of a pass in a short line, with the rest behind details
FRICTION_MODEL_SHORT = {'hitchcock': 'sheet model', 'experimental_mattress':
                        'foil model, experimental', 'reduced_half_space': 'half-space foil model'}
FLOW_STRESS_MOVES = {'entered': 'the flow stress you gave', 'estimated': 'the estimated flow stress',
                     'hardening_law': 'the flow stress of your hardening law'}
RESTS_TAG = breport.SC_RESTS_TAG
_INTERNAL_PAREN = re.compile(r'\s*\((?:[^()]|\([^()]*\))*?\b[a-z]+_[a-z0-9_]+\b(?:[^()]|\([^()]*\))*\)')


def plain_reason(text):
    """A reason as the page shows it: a parenthesis that carries an engine key (for example
    "(gauge forces: dforce_... must be negative ...)") is left out; the engine's own words
    before it stay. Nothing is added."""
    return _INTERNAL_PAREN.sub('', text or '').strip()


def _fric(x):
    return f'{x:#.3g}' if _isnum(x) else 'not known'


def _fs_short(src, y_pa):
    y = f'{from_si(y_pa, "mpa"):g} MPa' if _isnum(y_pa) else 'not known'
    return {'estimated': f'{bproc.ESTIMATE_WORDS} of {y}',
            'hardening_law': f'with the flow stress of your hardening law, {y}'}.get(
                src, f'with your flow stress of {y}')


def _held_item():
    """The result the logged force holds among those that use the roll gap (the measured table,
    ``band_process.FORCE_HELD_RESULTS``): the roll force against the mill's maximum."""
    held = [v['plain'] for v in bproc.FORCE_HELD_RESULTS.values()
            if v['held'] is True and v.get('flow_stress_10pct')]
    return _and_words(h[:1].lower() + h[1:] for h in held)


def friction_lines(fs, rf_row=None, preset_pass=False, marks=True):
    """The friction of one pass for the page (SPEC26 3.3, A4 (d), A5): ``line`` (one short line:
    the friction used and where it came from; where the work rolls touch, the range the force
    allows), ``held`` (for a friction backed out of a force: only the roll force against the
    mill's maximum is held by it; the rest moves with the flow stress), ``compact`` (a few words
    for the first screen) and ``details`` (the full sentences). ``fs``: a set-up check pass's
    ``friction_source`` or a ``process.route_friction`` row; ``rf_row``: that pass's
    ``process.route_friction`` row (the backed-out value beside an entered friction, L24)."""
    src = fs.get('source') or fs.get('friction_source')
    used = fs.get('friction_used')
    rf_row = rf_row or (fs if 'back_out' in fs else None)
    model = FRICTION_MODEL_SHORT.get(fs.get('model'), 'roll-gap model')
    fsw = _fs_short(fs.get('flow_stress_source'), fs.get('flow_stress_used_pa'))
    held, rng = '', None
    if src == 'backed_out_of_logged_force':
        rc = fs.get('roll_contact') or {}
        st = rc.get('status', 'NOT_COMPUTED_FOR_THIS_PASS')
        if st == 'ROLLS_TOUCH_FORCE_INCLUDES_ROLL_CONTACT':
            why = ('part of your force went through the roll contact'
                   if rc.get('cause') == 'roll_contact' else
                   'part of the bending force is carried on the screws')
            hi, lo = rc.get('upper_friction', used), rc.get('lower_friction')
            if lo is not None:
                rng = [lo, hi]
                line = (f'Friction between {_fric(lo)} and {_fric(hi)} from your logged roll '
                        f'force ({model}), {fsw}: {why}')
                compact = f'{_fric(lo)} to {_fric(hi)}, from your logged roll force'
            else:
                line = (f'Friction at or below {_fric(hi)} from your logged roll force ({model}), '
                        f'{fsw}: {why}')
                compact = f'at or below {_fric(hi)}, from your logged roll force'
        else:
            line = f'Friction {_fric(used)} from your logged roll force ({model}), {fsw}'
            if st != 'ROLL_CONTACT_NOT_IN_FORCE':
                line += '; if the work rolls touch outside the strip in this pass, it is lower'
            compact = f'{_fric(used)}, from your logged roll force'
        rest = ('the rows marked "' + RESTS_TAG + '"' if marks else
                'every other result of this pass that uses the roll gap')
        if fs.get('flow_stress_source') == 'estimated':
            compact += ' (estimated flow stress)'
        held = (f'Only the {_held_item()} is held by your logged force; {rest} move with '
                f'{FLOW_STRESS_MOVES.get(fs.get("flow_stress_source"), "the flow stress")}.')
    elif src == 'computed_closure':
        line = f'Friction {_fric(used)} from the tool\'s friction law (not fitted)'
        compact = f'{_fric(used)}, from the tool\'s friction law'
        rf = rf_row or {}
        if rf.get('entered_friction') is not None:
            line += f'; the friction you entered, {_fric(rf["entered_friction"])}, is not used'
        bo = rf.get('back_out') or {}
        if bo.get('status') == 'FOUND':
            line += (f'; your logged roll force would give {_fric(bo["value"])} ({model}, '
                     f'{fsw}), ' + ('used only as the friction law\'s starting value'
                                    if rf.get('closure_start_friction') is not None
                                    else 'not used'))
    else:
        line = (f'Friction {_fric(used)}: the typical value of the starting point, which you left'
                if preset_pass else f'Friction {_fric(used)}, as entered')
        compact = (f'{_fric(used)}, the typical value' if preset_pass else
                   f'{_fric(used)}, as entered')
        bo = (rf_row or {}).get('back_out') or {}
        if bo.get('status') == 'FOUND':
            line += (f'; your logged roll force corresponds to {_fric(bo["value"])} ({model}, '
                     f'{fsw}), not used')
    details = [fs.get('words') or ''] + ([fs['held_words']] if fs.get('held_words') else [])
    return {'source': src, 'line': clean(line) + '.', 'held': clean(held), 'compact': compact,
            'range': rng, 'estimated': fs.get('flow_stress_source') == 'estimated',
            'details': [clean(d) for d in details if d]}


def _sc_margin_plain(row):
    """The report's margin words of a set-up row ('outside by 3.19 kN (19 % of the limit)'). The
    report gives the share only up to 100 % of the limit; past that the page says so in the
    same place ('(over 100 % of the limit)'), so a line without a share never reads as one left
    out by mistake. Outside a single limit only (room and a range of limits keep the report's
    words); the share is the result's own ``margin_fraction``; a bending (the roll kiss) has
    none."""
    m = breport._sc_margin(row)
    if not m.startswith('outside by ') or '% of the limit' in m or \
            row.get('class_id') in breport.SC_KISS or row.get('limit_range'):
        return m
    mr = row.get('margin_range')
    if mr and mr[0] != mr[1]:
        fr = row.get('margin_fraction_range') or []
        a, b = sorted(mr[:2])
        if len(fr) == 2 and a * b > 0 and all(breport._ok(x) for x in fr) and \
                any(abs(x) > 1 for x in fr):
            lo = min(abs(x) for x in fr)
            return m + (' (over 100 % of the limit)' if lo > 1 else
                        f' ({breport._g3(100 * lo)} % to over 100 % of the limit)')
        return m
    f = row.get('margin_fraction')
    if row.get('margin') and breport._ok(f) and abs(f) > 1:
        return m + ' (over 100 % of the limit)'
    return m


def _ends_lines(row):
    """A row whose status differs between the two ends of the friction range (SPEC26 A5 (c)):
    one short line per end, the friction, the status and the margin there."""
    fr = row.get('friction_range') or {}
    if row.get('status') != scheck.RANGE_STATUS or not fr.get('ends'):
        return []
    out = []
    for e in fr['ends']:
        er = dict(e.get('row') or {}, class_id=row.get('class_id'))
        kind, w = _sv_kind_words(er)
        m = _sc_margin_plain(er) or ('by an amount not known'
                                       if er.get('margin_outside_amount_not_known') else '')
        out.append({'kind': kind, 'friction': _fric(e.get('friction')),
                    'text': clean(f'At friction {_fric(e.get("friction"))}: {w}'
                                  + (f', {m}' if m else ''))})
    return out


def _cannot_say(rows):
    out = []
    for st, one, many in CANNOT_SAY:
        rs = [r for r in rows if r['status'] == st]
        if rs:
            n = len(rs)
            out.append({'status': st, 'count': n, 'kind': rs[0]['kind'],
                        'text': f'1 check {one}' if n == 1 else f'{n} checks {many}',
                        'items': [r['name'] + (f': {r["reason"]}' if r['reason'] else '')
                                  for r in rs]})
    return out


def _counts(rows):
    n = {}
    for r in rows:
        n[r['kind']] = n.get(r['kind'], 0) + 1
    return [{'kind': k, 'count': n[k], 'words': breport.SC_KINDS[k]} for k in SETUP_KIND_ORDER
            if n.get(k)]


def _takeaway(row, sc_, label, names):
    kind, t = breport._sc_takeaway(row, sc_, label, names)
    # the share past 100 % of the limit, said where the report's sentence gives the margin (the
    # same words as the row's margin on the page)
    m0, m1 = breport._sc_margin(row), _sc_margin_plain(row)
    if m1 != m0 and m1.startswith(m0):
        tail = m0[len('outside by '):] if m0.startswith('outside by ') else m0
        for lead in (', by ', ', '):
            i = t.find(lead + tail)
            if i >= 0:
                j = i + len(lead + tail)
                t = t[:j] + m1[len(m0):] + t[j:]
                break
    return kind, clean(t)


def _sc_pass_gauges(result, p):
    """(entry, exit) gauge of a checked pass: a proposed pass by the search's own gauges, a
    route pass by its row of the case (``row_index`` 0: the pass under study)."""
    rc = _rc_block(result) or {}
    prop = [x.get('label') for x in rc.get('passes') or [] if x.get('proposed')]
    if p.get('label') in prop:
        i = prop.index(p['label']) + 1
        sp = next((x for x in (rc.get('search') or {}).get('passes') or []
                   if x.get('pass') == i), {})
        return sp.get('entry_thickness_m'), sp.get('exit_thickness_m')
    inp = result.get('inputs') or {}
    srcs = [inp.get('pass') or {}] + list(inp.get('schedule') or [])
    i = p.get('row_index')
    src = srcs[i] if isinstance(i, int) and 0 <= i < len(srcs) and isinstance(srcs[i],
                                                                                dict) else {}
    return src.get('entry_thickness_m'), src.get('exit_thickness_m')


def route_matrix(passes, pass_rows):
    """SPEC28 package 8 (A4): "The whole route". Rows: the checks by ``class_id`` (name and
    group; in the order of the report's groups, then as they first appear); columns: the checked
    passes by ``pass_id``, in the order of ``passes`` (whose names and gauges they are);
    ``cells[row][col]``: the check on that pass, null where the pass has no such row:
    ``kind`` and the shares (absent where the row has none) and, for a row shown in the pass's
    table, ``class_id`` and ``pass_id`` of that row, whose status words, margin words and tip
    are the cell's (no words copied); a check that the pass lists only in a "cannot say" line
    has no row there, so its cell carries its status words as ``text``. ``closest_by_pass``
    beside it names each pass's closest row."""
    order = {gid: i for i, (gid, _) in enumerate(breport.SC_GROUPS)}
    seen = {}
    for rows in pass_rows:
        for rv in rows:
            if rv['id'] not in seen:
                seen[rv['id']] = {'id': rv['id'], 'name': rv['name'], 'group': rv['group']}
    rows_out = sorted(seen.values(), key=lambda r: order.get(r['group'], len(order)))
    cols = [{'pass_id': p['pass_id']} for p in passes]
    by = [{rv['id']: rv for rv in rows} for rows in pass_rows]
    cells = []
    for r in rows_out:
        line = []
        for b in by:
            rv = b.get(r['id'])
            if rv is None:
                line.append(None)
                continue
            cell = {'kind': rv['kind']}
            cell.update({k: rv['num'][k] for k in ('share_lo', 'share_hi') if k in rv['num']})
            if rv['status'] in breport.SC_MARGIN_STATUSES:
                cell.update(class_id=rv['id'], pass_id=rv['pass_id'])   # its row in the pass
            else:
                cell['text'] = rv['status_words']    # only in a "cannot say" line: its words
            line.append(cell)
        cells.append(line)
    return {'rows': rows_out, 'columns': cols, 'cells': cells}


# ------------------------------------------------------------------ SPEC29 package 18
# Thin gauges and the doubled pass on the set-up result. Every number is made here (R4); the
# page draws the words. A pass at or above 12 µm whose floor is "built to" and whose roll gap
# comes from the usual model shows nothing new on its row beyond the force records the engine
# already attached (R6: shown where it changes what a reader concludes); the floor sentence
# and the roll-gap source stay in the row's details.
THIN_SOURCE_WORDS = {tg.DEFAULT_FOIL_MODEL: 'the default foil model (not checked against a mill)',
                     tg.SECOND_FOIL_MODEL: 'the second foil model only (not checked against a '
                                           'mill)',
                     tg.NO_ROLL_GAP: 'no roll-gap model gave a result for this pass',
                     tg.SHEET_MODEL: 'the sheet model',
                     tg.SUPPLIED: 'values you supplied'}
FLOOR_LEVEL_SHORT = {'build': 'inside the floors the tool is built to',
                     'cover_marked': 'covered with a mark (rolled by few, no published check)',
                     'refuse': 'below the lowest gauge reported for its kind: nothing computed',
                     tg.NEEDS_KIND: 'the lowest gauge depends on whether the last pass is '
                                    'rolled doubled, which is not known'}
FLOOR_KIND_SHORT = {'single_sheet': 'single sheet', 'doubled': 'per sheet, rolled doubled',
                    tg.NOT_KNOWN: 'kind of last pass not known'}
# the friction pair (rows shown beside the case and used for nothing, as the engine's pair
# says): a not-credible row reads "shown, not used"
CREDIBILITY_SHORT = {bd.CREDIBILITY_INSIDE: 'inside the 0.9 to 2.3 kN/mm reported for foil',
                     bd.CREDIBILITY_OUTSIDE: 'not credible: shown, not used'}


def credibility_words(cred, force_per_width, not_used):
    """An estimate's credibility mark in words (review of packages 18 and 19): "shown, not
    used" only where the engine leaves the roll gap unused (``not_used``, a not-credible
    fallback); a not-credible value the engine still compares is "marked not credible" with
    why, from the reported range (``band_diagnosis.FOIL_LOAD_RANGE_N_M``)."""
    if cred == bd.CREDIBILITY_INSIDE:
        return CREDIBILITY_SHORT[cred]
    if cred != bd.CREDIBILITY_OUTSIDE:
        return ''
    lo, hi = bd.FOIL_LOAD_RANGE_N_M
    side = ('above' if _isnum(force_per_width) and force_per_width > hi else
            'below' if _isnum(force_per_width) and force_per_width < lo else 'outside')
    why = (f'{side} the {js_sig(lo / 1e6, 3)} to {js_sig(hi / 1e6, 3)} kN/mm reported for '
           'battery-foil passes')
    return (f'not credible ({why}): shown, not used' if not_used
            else f'marked not credible: {why}')
NOISE_ORIGIN_WORDS = {'vendor_reference': 'a vendor\'s stated figure, not your gauge\'s',
                      'entered': 'your gauge, as entered'}
THIN_PAIR_TITLE = 'At two friction values'
DOUBLED_PART_TITLE = 'The doubled pass, estimated as one strip of twice the gauge'
DOUBLED_ESTIMATE_TIP = ('The two sheets are treated as one strip of twice the gauge: an '
                        'estimate. The tool does not model two sheets in one roll gap (their '
                        'oil film, their friction on each other, the matt sides).')
DOUBLED_INPUT_WORDS = {
    'setup_check.doubled_inputs.finishing_roll_ra_m': 'the roughness Ra of the finishing work '
                                                       'roll',
    'setup_check.doubled_inputs.partner_sheet_entry_thickness_m': 'the entry gauge of the other '
                                                                   'sheet',
    'setup_check.doubled_inputs.partner_sheet_exit_thickness_m': 'the exit gauge of the other '
                                                                  'sheet',
    'setup_check.doubled_inputs.sheets': 'the number of sheets in the roll gap',
    'width_m of the doubled pass': 'the strip width of the doubled pass on its route row'}
DOUBLED_INPUT_WHERE = ('Inputs marked "needs this input" are entered in the case file ("Download '
                       'the case file" gives the file to edit); the app does not ask them.')
RULE_KIND = {tg.RULE_INSIDE: 'within', tg.RULE_OUTSIDE: 'outside', tg.RULE_NEEDS_INPUT:
             'not_assessed', tg.RULE_NOT_APPLICABLE: 'no_comparison', tg.RULE_NO_LIMIT:
             'no_comparison', tg.RULE_REFUSED: 'outside', tg.RULE_REFERENCE: 'no_comparison'}
DOUBLED_LIMIT_KIND = {'ESTIMATE_WITHIN_ENTERED_LIMIT': 'within',
                      'ESTIMATE_ABOVE_ENTERED_LIMIT': 'outside',
                      'ESTIMATE_LIMIT_NOT_ENTERED': 'not_assessed',
                      'ESTIMATE_NOT_AVAILABLE': 'not_assessed',
                      'ESTIMATE_NOT_CREDIBLE_NOT_USED': 'not_assessed'}
_PLAIN_REF = re.compile(r'\s*\((?:SPEC\d+[^()]*|[A-Z]{2,3} Part [\d.]+[^()]*|O\d+|H\d+|L-[A-Z]+(?:-[A-Z]+)?-\d+)\)'
                        r'|\s*\[[^\[\]]*\]')
_MODULE_REF = re.compile(r'\s*\((?:[a-z_]+\.)+[a-z_]+\)')


def thin_plain(text):
    """Engine text of the thin-gauge blocks for the page: source keys as read words
    (``clean``), case keys as the question that asks them (``ac_plain``), then left-over
    bracketed references (a research note's part, a brief's package, a module's function)
    dropped."""
    if not isinstance(text, str) or not text:
        return text or ''
    t = ac_plain(text)[0]
    t = _MODULE_REF.sub('', t)
    t = _PLAIN_REF.sub('', t)
    t = re.sub(r'\s+([.;,)])', r'\1', re.sub(r' {2,}', ' ', t)).strip()
    return _NOT_VALIDATED.sub('not checked', t)


def _mu(x):
    return js_sig(x, 3) if _isnum(x) else 'not known'


def _numd(**kw):
    """A typed number set (R4): the keys with a value only, each to 6 significant digits."""
    return r6({k: v for k, v in kw.items() if v is not None and v != []})


def _first_lower(t):
    return t[:1].lower() + t[1:] if t and not t[:2].isupper() else t


def _um_q(x):
    return scheck.q(x, 'm') if _isnum(x) else 'no value'


def _kn_mm(x):
    return f'{js_sig(x / 1e6, 3)} kN/mm'


def _bite_source_of(result, label, is_case_pass):
    """The roll-gap source of a checked pass (``thin_gauge.bite_source``) as the engine wrote
    it: the route pass by its label, the pass under study from the gauge floor of the result."""
    fr = result.get('foil_regime') if isinstance(result.get('foil_regime'), dict) else {}
    for x in (fr.get('schedule_bites') or []) + list(
            (fr.get('extended_bite_domain') or {}).get('passes') or []):
        if isinstance(x, dict) and x.get('label') == label and isinstance(
                x.get('bite_source'), dict):
            return x['bite_source']
    if is_case_pass:
        bs = (fr.get('gauge_floor') or {}).get('bite_source')
        if isinstance(bs, dict):
            return bs
    return None


def records_line(fr):
    """One short line of a pass's force against the printed records of its gauge
    (``thin_gauge.force_records_view``); the span and the load-cell note go to the details."""
    if not isinstance(fr, dict) or not _isnum(fr.get('force_per_width_n_m')):
        return None
    pos = fr.get('position')
    kind = tg.RECORD_KIND_WORDS.get(fr.get('kind'), 'passes')
    cls = fr.get('gauge_class_words') or 'this gauge'
    n, printed = fr.get('count') or 0, fr.get('with_printed_width') or 0
    if pos == tg.NO_RECORD:
        text = f'no printed record for {kind} with a strip exit of {cls}'
    else:
        text = (f'{tg.POSITION_WORDS.get(pos, "against the printed records")} for {kind} with a '
                f'strip exit of {cls} ({n} record{"" if n == 1 else "s"}, '
                f'{printed if printed else "none"} with a printed width)')
    cap = fr.get('mill_capacity') if isinstance(fr.get('mill_capacity'), dict) else None
    if cap and cap.get('position') in tg.CAPACITY_WORDS:
        lo, hi = cap.get('range_n_m') or tg.MILL_CAPACITY_N_M
        text += (f'; {tg.CAPACITY_WORDS[cap["position"]]}, about {js_sig(lo / 1e6, 3)} to '
                 f'{js_sig(hi / 1e6, 3)} kN/mm (from builders\' pages)')
    span = fr.get('span_n_m')
    det = [thin_plain(fr.get('sentence') or '')]
    if fr.get('load_cell_note'):
        det.append('The printed forces are load-cell totals: ' + thin_plain(
            fr['load_cell_note'].replace('printed forces are load-cell totals; ', '')) + '.')
    det.append('A reference only: the records change no number, mark or status.')
    return {'text': f'Roll force {_kn_mm(fr["force_per_width_n_m"])} against the printed '
                    f'records: {text}.',
            'position': pos, 'details': [d for d in det if d],
            'num': _numd(value=fr['force_per_width_n_m'], unit='N/m',
                       span=span if isinstance(span, list) else None)}


def stone_line(st):
    """Stone's minimum gauge as context (``thin_gauge.stone_context``), never a floor."""
    if not isinstance(st, dict) or not _isnum(st.get('printed_minimum_m')):
        return None
    less = st.get('printed_minimum_less_mean_tension_m')
    return {'text': (f'Stone\'s minimum gauge (context, not a floor): {_um_q(st["printed_minimum_m"])} '
                     f'at friction {_mu(st.get("friction_coefficient"))}'
                     + (f' ({_um_q(less)} less the mean tension)' if _isnum(less) else '')
                     + f'; the pass exits at {_um_q(st.get("exit_thickness_m"))}. The formula is '
                     'known to give more than foil mills roll; it moves no floor and no number.'),
            'num': _numd(value=st['printed_minimum_m'], unit='m',
                       friction=st.get('friction_coefficient'))}


def friction_pair_view(tp, not_used=None):
    """The fold "At two friction values" of a thin pass (``foil_regime.thin_pass_friction_pair``
    of the engine, SPEC29 package 11): each row with its friction, force, model and credibility
    mark, the case's own friction, the conclusion sentence and the not-used reason."""
    if not isinstance(tp, dict) or not tp.get('rows'):
        return None
    rows = []
    for r in tp['rows']:
        mu = r.get('friction_coefficient')
        f = r.get('force_per_width_n_m')
        cred = r.get('bite_credibility')
        if r.get('refused') or not _isnum(f):
            force, mark, kind = 'no result', 'no roll gap at this friction', 'not_assessed'
            why = thin_plain(r.get('refused') or tg.NO_RESULT_AT_FRICTION)
        else:
            force = _kn_mm(f)
            mark = CREDIBILITY_SHORT.get(cred, 'no credibility mark')
            kind = 'outside' if cred == bd.CREDIBILITY_OUTSIDE else 'within'
            why = ''
        slip = r.get('forward_slip_fraction')
        rows.append({'role': r.get('role'), 'role_words': thin_plain(r.get('role_words') or ''),
                     'friction': _mu(mu), 'force': force,
                     'model': thin_plain(r.get('model_words') or '') if _isnum(f) else '',
                     'mark': mark, 'kind': kind, 'reason': why,
                     'is_case': r.get('role') == 'case',
                     'tip': thin_plain(r.get('sentence') or ''),
                     'num': _numd(friction=mu, value=f if _isnum(f) else None,
                                unit='N/m' if _isnum(f) else None,
                                forward_slip=slip if _isnum(slip) else None)})
    pair = tp.get('pair') or []
    st = stone_line((tp.get('gauge_floor') or {}).get('stone_minimum_context'))
    return {'title': THIN_PAIR_TITLE,
            'lead': (f'The pass at the friction values fitted to published thin passes '
                     f'({" and ".join(_mu(x) for x in pair)}: fits, not measured, not your '
                     f'mill\'s friction) and at its own friction '
                     f'{_mu(tp.get("case_friction_coefficient"))}. Shown beside it, used for no '
                     'row, mark or status.'),
            'rows': rows, 'conclusion': thin_plain(tp.get('conclusion') or ''),
            'not_used': thin_plain(not_used) if not_used else '',
            'flags': [FLAGS[x][0] for x in tp.get('flags') or [] if x in FLAGS],
            'stone': st,
            'num': _numd(pair=list(pair), case_friction=tp.get('case_friction_coefficient'))}


def thin_model_view(row, result, p):
    """What the model row of a checked pass carries for thin gauges (SPEC29 packages 2, 3, 11,
    13): the floor and roll-gap source as one short line where they matter, the force records
    line, the fold "At two friction values" of a thin pass, and the details (the floor sentence,
    the roll-gap source, Stone's context). None where none of it applies."""
    if not isinstance(row, dict):
        return None
    fl = row.get('gauge_floor') if isinstance(row.get('gauge_floor'), dict) else None
    tp = row.get('thin_pass_friction_pair')
    bs = _bite_source_of(result, p.get('label'), bool(p.get('is_case_pass')))
    if bs is None and isinstance(tp, dict):
        bs = (tp.get('gauge_floor') or {}).get('bite_source')
    nu = None
    fr_ = result.get('foil_regime') if isinstance(result.get('foil_regime'), dict) else {}
    labels = {p.get('label')} | ({'case pass'} if p.get('is_case_pass') else set())
    for x in fr_.get('thin_fallback_not_used') or []:
        if isinstance(x, dict) and x.get('label') in labels:
            nu = x.get('reason')
    strip = (fl or {}).get('strip_gauge_m')
    thin = _isnum(strip) and strip < tg.THIN_FALLBACK_BELOW_M
    level = (fl or {}).get('level')
    src = (bs or {}).get('source')
    matters = bool(fl) and (level != 'build' or thin or src in (tg.SECOND_FOIL_MODEL,
                                                                 tg.NO_ROLL_GAP))
    line = ''
    if matters:
        g = fl.get('gauge_per_sheet_m')
        line = (f'{_um_q(g)} {FLOOR_KIND_SHORT.get(fl.get("kind"), "")}: '
                f'{FLOOR_LEVEL_SHORT.get(level, level)}.'
                + (f' Roll gap from {THIN_SOURCE_WORDS[src]}' if src in THIN_SOURCE_WORDS else '')
                + ('; its force is not credible: shown, not used.' if nu and src in
                   THIN_SOURCE_WORDS else ' Its force is not credible: shown, not used.' if nu
                   else '.' if src in THIN_SOURCE_WORDS else ''))
    rec = records_line(row.get('force_records'))
    pair = friction_pair_view(tp, nu)
    details = []
    if fl:
        details.append('Gauge floor: ' + _first_lower(thin_plain(fl.get('sentence') or '')))
        flag = fl.get('flag')
        if flag in FLAGS:
            details.append(FLAGS[flag][0])
    if bs:
        details.append(thin_plain(bs.get('text') or ''))
    st = stone_line((fl or {}).get('stone_minimum_context')
                    or ((fr_.get('gauge_floor') or {}).get('stone_minimum_context')
                        if p.get('is_case_pass') else None))
    if st and not pair:
        details.append(st['text'])
    if rec:
        details += rec['details']
    if not (line or rec or pair):
        return {'line': '', 'records': None, 'pair': None, 'details': [d for d in details if d],
                'level': level, 'source_code': src} if details else None
    return {'line': line, 'records': rec, 'pair': pair, 'details': [d for d in details if d],
            'level': level, 'source_code': src,
            'num': _numd(gauge_per_sheet=(fl or {}).get('gauge_per_sheet_m'),
                         strip_gauge=strip, unit='m')}


def noise_line(mn):
    """The gauge-noise line of the thickness row of the last checked pass (SPEC29 package 15):
    the noise at two standard deviations, where it comes from, its share of the tolerance band;
    never added to the budget."""
    if not isinstance(mn, dict) or not _isnum(mn.get('noise_m')):
        return None
    share = mn.get('share_of_band')
    band = mn.get('band_m')
    text = (f'Gauge noise: ±{_um_q(mn["noise_m"])} at two standard deviations '
            f'({NOISE_ORIGIN_WORDS.get(mn.get("origin"), "as stated")})'
            + (f', {_pct(share)} % of the tolerance band of ±{_um_q(band)}' if _isnum(share)
               and _isnum(band) else ', no tolerance band compared on this pass')
            + '. The reading\'s noise, not the strip\'s variation: not added to the gauge budget.')
    return {'text': text, 'details': [thin_plain(mn.get('sentence') or '')],
            'num': _numd(value=mn['noise_m'], unit='m',
                       share_of_band=share if _isnum(share) else None,
                       band=band if _isnum(band) else None)}


def _doubled_value_words(v, unit):
    if not _isnum(v):
        return 'no estimate'
    return 'estimate ' + scheck.q(v, unit)


def doubled_part(sc_):
    """The card part "The doubled pass, estimated as one strip of twice the gauge" of a set-up
    result whose last pass is doubled (``setup_check.doubled_pass``, SPEC29 packages 12 and 14):
    every number named an estimate; the rule rows as a list with the engine's status words; a
    rule that needs an input says which; not the headline and not counted. None without it."""
    d = sc_.get('doubled_pass') if isinstance(sc_, dict) else None
    if not isinstance(d, dict):
        return None
    if d.get('status') == 'FAILED':
        return {'title': DOUBLED_PART_TITLE, 'failed': True,
                'lead': 'The estimate could not be made: ' + thin_plain(words(
                    str(d.get('error') or '').split(': ', 1)[-1])) + '.',
                'tip': DOUBLED_ESTIMATE_TIP, 'table': None, 'rules': [], 'sheet': [],
                'not_built': [], 'gauges': '', 'line': '', 'rules_line': '', 'flags': []}
    e = d.get('estimate') or {}
    h0, h1 = e.get('gauge_per_sheet_entry_m'), e.get('gauge_per_sheet_exit_m')
    s0, s1 = e.get('strip_entry_thickness_m'), e.get('strip_exit_thickness_m')
    gauges = ''
    if _isnum(h0) and _isnum(h1):
        gauges = (f'2 × {_um_words(h0 * 1e6)} → 2 × {_um_words(h1 * 1e6)} µm per sheet'
                  + (f', as one strip of {_um_words(s0 * 1e6)} → {_um_words(s1 * 1e6)} µm'
                     if _isnum(s0) and _isnum(s1) else ''))
    rows, items = [], []
    for x in d.get('limit_rows') or []:
        v, lim, unit = x.get('value'), x.get('limit'), x.get('unit') or ''
        kind = DOUBLED_LIMIT_KIND.get(x.get('status'), 'not_assessed')
        flagged = (e.get('bite_credibility') == bd.CREDIBILITY_OUTSIDE and not e.get('not_used')
                   and x.get('status') in ('ESTIMATE_WITHIN_ENTERED_LIMIT',
                                           'ESTIMATE_ABOVE_ENTERED_LIMIT'))
        rows.append([clean(x.get('name') or '').capitalize(), _doubled_value_words(v, unit),
                     scheck.q(lim, unit) if _isnum(lim) else 'none entered',
                     thin_plain(x.get('status_words') or '')
                     + (', on a force marked not credible' if flagged else '')
                     + (f': {thin_plain(x["reason"])}' if x.get('reason') else '')])
        items.append({'id': x.get('quantity'), 'kind': kind,
                      'num': _numd(value=v if _isnum(v) else None, unit=unit or None,
                                 limit=lim if _isnum(lim) else None,
                                 margin=x.get('margin') if _isnum(x.get('margin')) else None,
                                 share=x.get('margin_fraction')
                                 if _isnum(x.get('margin_fraction')) else None)})
    table = {'head': ['Quantity', 'Estimate', 'Entered limit', 'Status'], 'rows': rows,
             'items': items, 'id': 'doubled_estimate'} if rows else None
    fpw = e.get('force_per_width_n_m')
    slip = e.get('forward_slip_fraction')
    est_line = ''
    if _isnum(fpw):
        est_line = (f'Estimate: {_kn_mm(fpw)} roll force per width'
                    + (f', forward slip {js_sig(slip, 2)} (estimate)' if _isnum(slip) else '')
                    + (f', from {THIN_SOURCE_WORDS[(e.get("bite_source") or {}).get("source")]}'
                       if (e.get('bite_source') or {}).get('source') in THIN_SOURCE_WORDS else '')
                    + (f'; {cw}' if (cw := credibility_words(e.get('bite_credibility'), fpw,
                                                             e.get('not_used'))) else '')
                    + '.')
    elif e.get('status') and e.get('status') != tg.ESTIMATE:
        est_line = 'No estimate: ' + thin_plain(e.get('sentence') or '')
    rec = records_line(e.get('force_records'))
    rules_in = (d.get('rules') or {}).get('rows') or []
    rules, counts = [], {}
    for r in rules_in:
        st = r.get('status')
        kind = RULE_KIND.get(st, 'no_comparison')
        need = ''
        if st == tg.RULE_NEEDS_INPUT:
            need = ('Needs ' + DOUBLED_INPUT_WORDS.get(r.get('input'), 'a value of the case file')
                    + ' (case file only).')
        counts[st] = counts.get(st, 0) + 1
        rules.append({'id': r.get('rule'), 'name': thin_plain(r.get('name') or '').capitalize(),
                      'status': st, 'kind': kind,
                      'status_words': thin_plain(r.get('status_words') or ''),
                      'text': thin_plain(r.get('sentence') or ''), 'needs': need,
                      'num': _numd(value=r.get('value') if _isnum(r.get('value')) else None,
                                 unit=r.get('unit'))})
    parts = []
    for st, w in ((tg.RULE_OUTSIDE, 'outside published practice (a mark, not a block)'),
                  (tg.RULE_NEEDS_INPUT, 'need an input'),
                  (tg.RULE_INSIDE, 'inside published practice')):
        if counts.get(st):
            n = counts[st]
            parts.append(f'{n} {w.replace("need ", "needs ") if n == 1 else w}')
    sheet = []
    for x in d.get('per_sheet_rows') or []:
        if x.get('item') == 'pinholes':
            for stn in x.get('standards') or []:
                for pr in stn.get('rows') or []:
                    if pr.get('sentence'):
                        sheet.append(thin_plain(pr['sentence']))
        elif x.get('sentence') and x.get('item') != 'floor':
            sheet.append(thin_plain(x['sentence']))
    fl = e.get('floor') or {}
    floor_line = ''
    if fl:
        floor_line = (f'Gauge floor: {_um_q(fl.get("gauge_per_sheet_m"))} '
                      f'{FLOOR_KIND_SHORT.get(fl.get("kind"), "")}, '
                      f'{FLOOR_LEVEL_SHORT.get(fl.get("level"), "")}.')
    det = [thin_plain(e.get('sentence') or '')] + ([thin_plain(fl['sentence'])]
                                                    if fl.get('sentence') else [])
    return {'title': DOUBLED_PART_TITLE, 'failed': False, 'pass_id': pass_id(d.get('label')),
            'short': _short(d.get('label')), 'gauges': gauges,
            'lead': ('Not the headline and not counted: the route is checked up to the pass '
                     'before the doubled pass. Every number here is an estimate.'),
            'tip': DOUBLED_ESTIMATE_TIP, 'line': est_line, 'floor': floor_line,
            'records': rec, 'table': table,
            'rules': rules, 'rules_where': DOUBLED_INPUT_WHERE if counts.get(
                tg.RULE_NEEDS_INPUT) else '', 'rules_line': ('Published practice of the doubled pass: '
                                           + ', '.join(parts) + '.') if parts else '',
            'sheet': sheet,
            'not_built': [thin_plain(t) for t in d.get('not_built') or []],
            'flags': [FLAGS[f][0] for f in d.get('flags') or [] if f in FLAGS],
            'details': [t for t in det if t],
            'num': _numd(gauge_per_sheet_entry=h0, gauge_per_sheet_exit=h1,
                       strip_entry=s0, strip_exit=s1, unit='m',
                       force_per_width=fpw if _isnum(fpw) else None)}


def setup_view(result):
    """The set-up check for the page (``setup_check`` of a result): product, scope, route, per
    checked pass the closest margin and the rows (margin rows with their bar; the others as one
    collapsed line per kind), the route rows, the rows against limits the tool computes itself,
    the sentences and limitations."""
    sc_ = result.get('setup_check')
    if not isinstance(sc_, dict) or sc_.get('not_supplied'):
        return {'available': False, 'reason': 'no set-up check in this result'}
    bad = breport._bad(sc_)
    if bad:
        return {'available': False, 'reason': clean(words(bad))}
    rt = sc_.get('route') or {}
    names_case = breport._sc_names(sc_, rt.get('case_pass_label'), result)
    passes = []
    last = (rt.get('checked_labels') or [None])[-1]
    route_w = (sc_.get('weakest') or {}).get('label')
    # origins only for a case the band app built (its origin note); a case file's values are
    # its own entries
    notes = (result.get('inputs') or {}).get('notes') or []
    origins = (value_origins(result['inputs'])
               if any(isinstance(n, str) and n.startswith(ORIGIN_NOTE) for n in notes) else {})
    rf_rows = scheck.route_friction_rows(result)
    closest_rows = {}
    pass_rows = []                         # (pass, every row view) for the route matrix
    for p in sc_.get('passes') or []:
        names = breport._sc_names(sc_, p['label'], result)
        w = p.get('weakest') or {}
        rows = [_row_view(r, sc_, p['label'], names, w) for r in p.get('rows') or []]
        pass_rows.append(rows)
        # SPEC26 package 3: the friction of the pass, the rows that rest on the flow stress,
        # and a row that depends on the friction range with its two ends
        fs = p.get('friction_source')
        fric = None
        if isinstance(fs, dict):
            fric = friction_lines(
                fs, scheck._rf_row(rf_rows, {'label': p['label'], 'row_index': p.get('row_index'),
                                             'is_case_pass': bool(p.get('is_case_pass'))}),
                preset_pass=bool(p.get('is_case_pass')) and fs.get('source') == 'entered'
                and origins.get('pass.friction_coefficient') == 'preset')
            fric['details'] = [clean(breport.sc_plain(d, names)) for d in fric['details']]
        rests = set((fs or {}).get('rests_on_flow_stress') or ())
        thin_apart = noise_apart = None
        for rv, r in zip(rows, p.get('rows') or []):
            rv['rests'] = r.get('class_id') in rests
            # SPEC29 package 18: the thin-gauge lines of the model row, the noise line of the
            # thickness row (added keys; None where the row carries none)
            rv['thin'] = (thin_model_view(r, result, p) if r.get('class_id') == 'model_domain'
                          else None)
            rv['noise'] = noise_line(r.get('measurement_noise'))
            if rv['thin'] and rv['thin'].get('details'):
                rv['details'] = rv['details'] + [clean(d) for d in rv['thin']['details']]
            if rv['noise']:
                rv['details'] = rv['details'] + rv['noise']['details']
            if r.get('status') not in breport.SC_MARGIN_STATUSES:
                # a row the table folds into "cannot say": its lines shown on the pass instead
                if rv['thin'] and (rv['thin'].get('line') or rv['thin'].get('records')
                                   or rv['thin'].get('pair')):
                    thin_apart = rv['thin']
                if rv['noise']:
                    noise_apart = rv['noise']
            rv['ends'] = _ends_lines(r)
            if rv['ends']:
                rv.update(bar=None, margin='', value='')
                # the words give no value and no margin here: nor do the numbers (each end's
                # status and margin are in its line)
                for k in ('value', 'unit', 'value_range', 'margin', 'margin_unit',
                          'margin_range', 'share_lo', 'share_hi'):
                    rv['num'].pop(k, None)
        wrow = next((r for r in p.get('rows') or [] if r.get('class_id') == w.get('class_id')),
                    None)
        closest = None
        if wrow is not None:
            closest_rows[p['label']] = next(
                (rv for rv, r in zip(rows, p.get('rows') or []) if r is wrow), None)
            k, t = _takeaway(wrow, sc_, p['label'], names)
            closest = {'kind': k, 'words': breport.SC_KINDS[k], 'text': t,
                       'id': wrow.get('class_id'),
                       'name': clean(wrow.get('plain_name') or ''),
                       'margin': clean(_sc_margin_plain(wrow))}
        mr = p.get('model_range') or {}
        doubt = ('Doubtful: ' + '; '.join(mr.get('reasons') or []) + '.'
                 if mr.get('status') == 'OUTSIDE_MODEL_RANGE_RESULT_DOUBTFUL' else '')
        shown = [r for r in rows if r['status'] in breport.SC_MARGIN_STATUSES]
        groups = []
        for gid, title in breport.SC_GROUPS:
            rs = [r for r in shown if r['group'] == gid]
            if rs:
                groups.append({'id': gid, 'title': title, 'rows': rs})
        rest = [r for r in shown if r['group'] not in dict(breport.SC_GROUPS)]
        if rest:
            groups.append({'id': 'other', 'title': 'Other', 'rows': rest})
        gauges = _sc_pass_gauges(result, p)
        passes.append({'label': p['label'], 'short': _short(p['label']),
                       'pass_id': pass_id(p['label']),
                       'entry_thickness_m': r6(gauges[0]), 'exit_thickness_m': r6(gauges[1]),
                       'pass_name': p.get('pass_name') or p['label'],
                       'is_case_pass': bool(p.get('is_case_pass')),
                       'is_last': p['label'] == last, 'closest_of_route': p['label'] == route_w,
                       'doubtful': clean(words(doubt)), 'counts': _counts(rows),
                       'closest': closest, 'groups': groups,
                       'cannot_say': _cannot_say([r for r in rows if r not in shown]),
                       'estimate_names': names, 'friction': fric,
                       'rests_tag': RESTS_TAG if rests else '',
                       # SPEC29 package 18: the model row's thin-gauge lines and the noise line
                       # where their row is folded into "cannot say"
                       'thin_apart': thin_apart, 'noise_apart': noise_apart})
    rr_ = [_row_view(r, sc_, None, names_case) for r in sc_.get('route_rows') or []]
    route_shown = [r for r in rr_ if r['status'] in breport.SC_MARGIN_STATUSES]
    near = []
    rows_by = {(p['label'], r.get('class_id')): r for p in sc_.get('passes') or []
               for r in p.get('rows') or []}
    for x in sc_.get('closest_to_computed_limits') or []:
        row = rows_by.get((x.get('label'), x.get('class_id')))
        kind, w_ = _sv_kind_words(row) if row else ('no_comparison', '')
        near.append({'kind': kind, 'status_words': w_, 'short': _short(x.get('label')),
                     'pass_id': pass_id(x.get('label')), 'id': x.get('class_id'),
                     'text': clean(breport.sc_plain(x.get('sentence') or '',
                                                    breport._sc_names(sc_, x.get('label'),
                                                                      result)))})
    pr = sc_.get('product') or {}
    scope = (sc_.get('product_scope') or {}).get('sentence') or ''
    dbl = breport.SC_DOUBLED_WORDS.get(rt.get('last_pass_doubled'))
    doubled_first = ('Whether the last pass is doubled is not entered; set it under What are '
                     'you rolling (More details, Material).'
                     if rt.get('last_pass_doubled') in ('either', 'inferred_yes') else
                     'The last pass is doubled and is not checked; the check stops at the pass '
                     'before it.' if rt.get('last_pass_doubled') == 'yes' else '')
    final = next((p for p in passes if p['is_last']), passes[-1] if passes else None)
    head = ''
    if final and final['closest']:
        head = (f'On {final["pass_name"]}, the last checked pass, the margin closest to an '
                f'entered or published limit: {final["closest"]["text"]}')
    elif final:
        head = (f'On {final["pass_name"]} no row has a margin against an entered or published '
                'limit.')
    else:
        head = 'No pass of the route is checked. ' + (doubled_first or
                                                    'The route has no checked pass.')
    route_note = ''
    rw = next((p for p in passes if p['closest_of_route']), None)
    if rw is not None and final is not None and rw is not final and rw['closest']:
        route_note = (f'Closest over the whole route: on {rw["pass_name"]}, '
                      f'{rw["closest"]["name"][:1].lower()}{rw["closest"]["name"][1:]}, '
                      f'{rw["closest"]["margin"]}.')
    left = rt.get('left_out') or []
    screen = setup_screen_headline(final, closest_rows.get(final['label']) if final else None,
                                   head)
    return _no_verdict_words({
        'available': True, 'statement': SETUP_STATEMENT,
        'product': {'id': pr.get('id'), 'name': pr.get('name') or ''},
        'scope_sentence': clean(scope), 'doubled_sentence': doubled_first,
        'route': {'shorts': [_short(x) for x in rt.get('labels') or []],
                  'checked': [_short(x) for x in rt.get('checked_labels') or []],
                  'case_pass': _short(rt.get('case_pass_label')) if rt.get('case_pass_label')
                  else None, 'left_out': [_short(x) for x in left],
                  'rule': ('the route as entered' if 'route_labels' in (rt.get('rule') or '')
                           else clean(rt.get('rule') or '')),
                  'doubled_words': (dbl[:1].upper() + dbl[1:] + '.') if dbl else '',
                  'line': route_count_line(len(rt.get('checked_labels') or []), len(left))},
        'headline': {'text': head, 'route_note': route_note,
                     'short': screen['short'], 'conditions': screen['conditions'],
                     'kind': final['closest']['kind'] if final and final['closest']
                     else 'no_comparison'},
        'passes': passes, 'default_pass': final['label'] if final else None,
        'route_rows': route_shown,
        'route_cannot_say': _cannot_say([r for r in rr_ if r not in route_shown]),
        'computed_limits': near,
        'legend': [{'kind': k, 'words': breport.SC_KIND_LEGEND[k] + (
            ', or on the friction within the range your logged roll force allows'
            if k == 'depends' and any(r.get('status') == scheck.RANGE_STATUS
                                      for p in sc_.get('passes') or []
                                      for r in p.get('rows') or []) else '')}
                   for k in SETUP_KIND_ORDER],
        'origins': [{'origin': o, 'words': breport.SC_ORIGIN_WORDS[o]}
                    for o in SETUP_LEGEND_ORIGINS],
        'how_to_read': SETUP_HOW_TO_READ,
        'estimates': [{'name': names_case.get(k, ''), 'what': breport.SC_LEVEL_WHAT[k]}
                      for k in breport.SC_LEVEL_INTERNAL],
        'notes': [clean(breport.sc_plain(t, names_case)) for t in sc_.get('sentences') or []],
        'limitations': [clean(breport.sc_plain(t, names_case))
                        for t in sc_.get('limitations') or []],
        'gauge_note': ('The gauge variation of a thickness row is what the model expects at a '
                       'held screw position from the stated disturbances, not a prediction of '
                       'the mill\'s gauge performance.'),
        'estimate_note': _estimate_note(sc_, passes),
        # SPEC28 package 8 (A4): the whole route, checks as rows and passes as columns, from the
        # same rows as the pass-by-pass tables (in every set-up summary, whatever the view chosen)
        'route_matrix': route_matrix(passes, pass_rows),
        'closest_by_pass': {p['pass_id']: (p['closest'] or {}).get('id') for p in passes},
        # SPEC29 package 18: the doubled last pass as an estimate (None without one)
        'doubled_part': doubled_part(sc_),
        # SPEC30 package 10: once per table, when a row read a roll stack made with flat rolls
        'flat_rolls': (flat_rolls_view(result) if any(
            isinstance(r.get('camber_basis'), dict) for p in sc_.get('passes') or []
            for r in (p.get('rows') or []) + (sc_.get('route_rows') or [])) else None),
        # SPEC30 package 12: the one-sided part under the table (None: nothing shown)
        'one_sided': one_sided_view(result),
        # issue 95 rank 5 (added key): the strip break indicators, apart from every row, count
        # and mark above (None in a result made before them)
        'break_indicators': break_view(sc_, names_case),
        # issue 95 rank 7 (added key): output and drive energy, computed figures apart from every
        # row, count and mark above (None in a result made before them)
        'output_energy': output_view(sc_, names_case),
    })


BREAK_HEADS = {'entry_tension_share': 'Entry tension', 'exit_tension_share': 'Exit tension',
               'edge_tension_share': 'Tension at the strip edge',
               'ramp_tension_share': 'Highest tension in a speed change', 'chatter': 'Chatter',
               'trim_reduction': 'Reduction since the edge trim'}


def _sources_line(ids, note):
    n = len(ids)
    return (f'From {n} published source{"s" if n > 1 else ""}, named in the report: {note}.'
            if n else '')


def break_view(sc_, names):
    """``setup_check.break_indicators`` for the page (issue 95 rank 5): per checked pass the rows
    with their band as a level from 1 to 4 (never a status or a mark of the limits), the rows
    not assessed with their reason, and the stock. None without the block."""
    b = sc_.get('break_indicators')
    if not isinstance(b, dict):
        return None
    bad = breport._bad(b)
    if bad:
        return {'available': False, 'title': brk.TITLE,
                'reason': 'The strip break indicators could not be computed; nothing else in the '
                          'result depends on them.'}
    plain = lambda t: clean(breport.sc_plain(t or '', names))  # noqa: E731
    passes = []
    for p in b['passes']:
        rows = []
        for r in p['rows']:
            banded = r['status'] == 'IN_A_PUBLISHED_BAND'
            lo_hi = r['share_range'] or [r['share'], r['share']]
            rows.append({
                'id': r['id'], 'name': r['name'], 'status': r['status'],
                'share': r['share'], 'share_range': r['share_range'],
                'level': brk.BAND_IDS.index(r['band']) + 1 if banded else 0,
                'text': (brk._share_words(*lo_hi) if banded else r.get('text') or
                         ('see its row' if r['status'] == 'SEE_THE_ROW' else 'not assessed')),
                'sentence': plain(r['sentence']), 'reason': plain(r['reason']),
                'details': [plain(d) for d in r['details']]})
        passes.append({'label': p['label'], 'pass_id': pass_id(p['label']),
                       'short': _short(p['label']), 'rows': rows})
    st = b['stock']
    ids = [i for i in brk.ROW_IDS if any(r['id'] == i for p in passes for r in p['rows'])]
    return {'available': True, 'title': brk.TITLE, 'statement': b['statement'],
            'checks': [{'id': i, 'name': BREAK_HEADS[i]} for i in ids], 'passes': passes,
            'bands': [{'level': n + 1, 'text': f'{x["range"]}: {x["words"]}' + (
                           f', {brk.EXTREME_WORDS}' if x['id'] == 'extreme' else '')}
                      for n, x in enumerate(b['bands'])],
            'source_line': _sources_line(b['sources'], b['note']),
            'stock': {'sentence': plain(st['sentence']), 'entered': st['status'] == 'ENTERED',
                      'rows': [{'id': r['id'], 'status': r['status'],
                                'sentence': plain(r['sentence'])}
                               for r in st['rows'] if r['status'] != 'NOT_ENTERED'],
                      'missing': [r['name'] for r in st['rows'] if r['status'] == 'NOT_ENTERED'],
                      'source_line': _sources_line(st['sources'], st['note'])}}


def output_view(sc_, names):
    """``setup_check.output_energy`` for the page (issue 95 rank 7): the table (a row per checked
    pass and the whole route), the sentence on what the energy is, and the notes. No status and no
    mark of the limits. None without the block."""
    b = sc_.get('output_energy')
    if not isinstance(b, dict):
        return None
    if breport._bad(b):
        return {'available': False, 'title': outen.TITLE,
                'reason': 'Output and drive energy could not be computed; nothing else in the '
                          'result depends on them.'}
    t = outen.energy_table(b)
    return {'available': True, 'title': b['title'], 'statement': b['statement'],
            'drives_only': b['drives_only'], 'head': t['head'],
            'rows': [{'pass_id': None if x['id'] == 'route' else pass_id(x['id']),
                      'route': x['id'] == 'route', 'cells': x['cells']} for x in t['rows']],
            'notes': [clean(breport.sc_plain(x, names)) for x in b['notes']],
            'source_line': _sources_line(b['sources'], 'the plant totals')}


def off_gauge_view(sc_):
    """``setup_check.off_gauge_length`` for the card "Along the coil" (issue 95 rank 7): per pass
    its table or the reason it is not assessed. None without the block."""
    b = sc_.get('off_gauge_length')
    if not isinstance(b, dict) or b.get('not_supplied'):
        return None
    if breport._bad(b):
        return {'available': False, 'title': outen.OG_TITLE,
                'reason': 'This part could not be computed; nothing else in the result depends '
                          'on it.'}
    passes = []
    for p in b['passes']:
        done = p['status'] == 'COMPUTED'
        t = outen.off_gauge_table(p) if done else {'head': [], 'rows': []}
        passes.append({
            'label': p['label'], 'pass_id': pass_id(p['label']), 'pass_name': p['pass_name'],
            'assessed': done, 'head': t['head'], 'rows': t['rows'],
            'text': clean(f'{p["pass_name"]}. Tolerance: {p["tolerance_words"]}.' if done
                          else p['sentence'])})
    return {'available': True, 'title': b['title'], 'statement': b['statement'],
            'passes': passes, 'notes': [clean(x) for x in b['notes']],
            'source_line': _sources_line(b['sources'], 'the two figures beside it')}


def _estimate_note(sc_, passes):
    """SPEC26 A4 (d): where checked passes use the estimated flow stress, what the user is told
    at the top: which passes, that the figure is the finished strip's strength, and, where the
    thickness rows cannot be assessed, on which pass and why, in the result's own words (the
    reason of each row, an engine key left out)."""
    est = [p for p in passes if p.get('friction') and p['friction']['estimated']]
    if not est:
        return None
    by = {p['label']: p for p in sc_.get('passes') or []}
    y = {(by[p['label']].get('friction_source') or {}).get('flow_stress_used_pa') for p in est}
    figure = (f', {from_si(next(iter(y)), "mpa"):g} MPa' if len(y) == 1 and _isnum(next(iter(y)))
              else '')
    text = (f'The flow stress of {_and_words(p["short"] for p in est)} is the estimated figure '
            f'(the finished strip\'s strength{figure}), not a value of your mill. For an earlier '
            'pass it is too high and the friction worked out of its force too low; every result '
            'that uses the roll gap, except the roll force against the mill\'s maximum, moves '
            'with it.')
    reasons = {}
    for p in passes:
        row = next((r for g in [by[p['label']].get('rows') or []] for r in g
                    if r.get('class_id') == 'thickness'), None)
        if row is not None and row.get('status') == 'NOT_ASSESSABLE':
            reasons.setdefault(clean(plain_reason(breport._sc_reason(row))), []).append(p['short'])
    thick = [f'on {_and_words(v)}: {k}' for k, v in reasons.items() if k]
    return {'text': text,
            'thickness': ('Thickness against the tolerance cannot be assessed '
                          + '; '.join(thick) + '.') if thick else '',
            'passes': [p['short'] for p in est]}


# ----------------------------------------------------------------------------- Part B
MOVES_HOW_TO_READ = (
    'For each margin at risk, the settings that move it most, each for the smaller step of the '
    'run with the other settings held. The arrow and the bar say what raising the setting by '
    'that step does: up and to the right more room to the limit, down and to the left less; '
    'bars compare the settings of one margin.')
WINDOWS_HOW_TO_READ = (
    'One setting at a time, the others held. The grey track is the range searched, the black '
    'tick the setting now. Solid to where a margin is used up (end mark), solid to the end of '
    'the range when none is used up there, light where it is used up by an amount not known; '
    'nothing is drawn where there is no window.')


def _arrow(c):
    """The arrow of a margin change per step of raising the setting (L17: from the sign)."""
    if not _isnum(c) or c == 0:
        return {'arrow': 'none', 'words': 'no change'}
    return ({'arrow': 'up', 'words': 'more room'} if c > 0 else
            {'arrow': 'down', 'words': 'less room'})


def _moves_view(sv, sc_, result):
    rows_by = {p['label']: {r['class_id']: r for r in p.get('rows') or []}
               for p in sc_.get('passes') or []}
    settings_by = {p['label']: {s['name']: s for s in p.get('settings') or []}
                   for p in sv.get('passes') or []}
    groups = []
    for gid, title in (('entered_or_published', 'Against entered or published limits'),
                       ('computed_by_the_tool', 'Beside, against a limit the tool computes '
                                                'itself')):
        items = []
        for m in [x for x in sv.get('moves') or [] if x.get('group') == gid]:
            names = breport._sc_names(sc_, m.get('label'), result)
            row = rows_by.get(m.get('label'), {}).get(m.get('class_id'))
            kind, w_ = _sv_kind_words(row) if row else ('no_comparison', '')
            settings = settings_by.get(m.get('label'), {})
            mm = m.get('moved_most_by') or []
            cmax = max([abs(x['change_per_step']) for x in mm
                        if _isnum(x.get('change_per_step'))] or [0])
            u = breport._sc_cell_unit(sv, m) or breport._sc_diff_unit((row or {}).get(
                'value_unit'))
            by = []
            for x in mm:
                s = settings.get(x.get('setting')) or {}
                c = x.get('change_per_step')
                sub = [breport.sc_plain(x['estimate'], names)] if x.get('estimate') else []
                sub.append(breport.SENS_CELL_WORDS.get(x.get('status'), ''))
                a = _arrow(c)
                by.append(dict(a, id=x.get('setting'),
                               num=r6({'change': c, 'unit': u or None} if _isnum(c) else {}),
                               setting=clean(s.get('words') or x.get('setting') or ''),
                               step=breport._sc_step(s),
                               amount=(scheck.q(abs(c), u) if _isnum(c) else ''),
                               share=(abs(c) / cmax if _isnum(c) and cmax > 0 else 0.0),
                               change=c, end=x.get('end'),
                               end_words=breport.SC_END_WORDS.get(x.get('end'), '')
                               if x.get('end') else '',
                               note=clean('; '.join(t for t in sub if t))))
            gaps = []
            for key, what in (('not_linked_in_the_model', 'no link in the model (a gap of the '
                               'model that says nothing about the mill)'),
                              ('no_effect_at_this_point', 'no effect at this point (below what '
                               'the model resolves)')):
                ks = m.get(key) or []
                if ks:
                    gaps.append(f'{what}: ' + ', '.join(settings.get(k, {}).get('words', k)
                                                        for k in ks))
            items.append({'id': m.get('class_id'), 'pass_id': pass_id(m.get('label')),
                          'num': _row_num(row) if row else {},
                          'name': clean(m.get('plain_name') or ''), 'pass_name':
                          m.get('pass_name') or '', 'short': _short(m.get('label')),
                          'kind': kind, 'status_words': w_,
                          'margin': clean(_sc_margin_plain(row)) if row else '',
                          'moved_by': by, 'apart': [clean(g) for g in gaps],
                          'sentence': clean(breport.sc_plain(m.get('sentence') or '', names))})
        if items:
            groups.append({'id': gid, 'title': title, 'items': items})
    return groups


def _statements_view(sv, sc_, result):
    rows_by = {p['label']: {r['class_id']: r for r in p.get('rows') or []}
               for p in sc_.get('passes') or []}
    settings_by = {p['label']: {s['name']: s for s in p.get('settings') or []}
                   for p in sv.get('passes') or []}
    out = []
    for ps in sv.get('pass_statements') or []:
        lab = ps.get('label')
        names = breport._sc_names(sc_, lab, result)
        settings = settings_by.get(lab, {})
        outside = []
        for a in ps.get('already_outside') or []:
            row = rows_by.get(lab, {}).get(a.get('class_id'))
            kind, w_ = _sv_kind_words(row) if row else ('outside', 'outside the limit')
            bb = a.get('brought_back_by') or []
            how = ('; '.join(breport._sc_bring_back(b, settings, names) for b in bb) if bb else
                   'no setting of the list brings it back within its limit inside the range '
                   'searched (linear estimates)')
            outside.append({'kind': kind, 'status_words': w_,
                            'name': clean(a.get('plain_name') or ''), 'how': clean(how) + '.'})
        fe = ps.get('friction_ends') or {}
        out.append({'label': lab, 'pass_name': next(
            (p.get('pass_name') for p in sv.get('passes') or [] if p.get('label') == lab), lab),
            'already_outside': outside,
            'not_counted': [clean(f'{x["plain_name"]}: {breport.sc_plain(x["reason"], names)}')
                            for x in ps.get('not_counted') or []],
            'friction_ends': clean(breport.sc_plain(fe.get('sentence') or '', names)),
            'friction_ends_heading': ends_heading(fe.get('ends') or []),
            'friction_settings': list(fe.get('settings') or []),
            'sentence': clean(breport.sc_plain(ps.get('sentence') or '', names))})
    return out


_COUNT_WORDS = {2: 'Two', 3: 'Three', 4: 'Four'}


def ends_heading(ends):
    """The heading of the friction-ends box (SPEC25 package 1: with the law you entered, one
    of the ends is yours, not the tool's)."""
    n = len(ends)
    if n < 2:
        return ''
    head = _COUNT_WORDS.get(n, str(n))
    if 'entered_law' in ends:
        tool = _COUNT_WORDS.get(n - 1, str(n - 1)).lower()
        return f'{head} ends: {tool} assumptions of the tool and the law you entered.'
    return f'{head} ends, each an assumption of the tool.'


def ends_note(ends):
    """The note above the rows of a setting with several friction ends."""
    n = len(ends)
    if n == 2 and 'entered_law' not in ends:
        return ('Two ends, one row each: the tool\'s two assumptions on friction (see the box '
                'above). Read them together.')
    what = ('the tool\'s assumptions on friction and the law you entered'
            if 'entered_law' in ends else 'the tool\'s assumptions on friction')
    return (f'{_COUNT_WORDS.get(n, str(n))} ends, one row each: {what} (see the box above). '
            'Read them together.')


def _unit_words(t):
    """A setting unit of the engine in plant words (the heat-transfer coefficient)."""
    return t.replace('W/m2K', 'W/(m²·K)') if isinstance(t, str) else t


def _window_end_view(ws, s, names, end):
    """One row of a setting (one friction end, or the setting without ends): the bar and the
    words of each direction, only what the windows hold (``band_report.sc_window_extent``)."""
    dn = next((w for w in ws if w.get('direction') == 'lower'), None)
    up = next((w for w in ws if w.get('direction') == 'raise'), None)
    dirs = []
    for d, w in (('down', dn), ('up', up)):
        if w is None:
            continue
        kind, near, far = breport.sc_window_extent(w, s)
        wk, wwords, _ = breport.SC_WINDOW.get(w.get('window_status'),
                                              ('w-none', 'not established', ''))
        dirs.append({'id': d, 'num': _window_num(w, s, kind, near, far),
                     'dir': d, 'status': w.get('window_status'), 'mark': wk,
                     'status_words': wwords,
                     'amount': _unit_words(clean(breport._sc_amount(w, s, names))),
                     'ends_it': clean(breport._sc_ends_it(w, names)),
                     'only_no_effect': bool(w.get('only_no_effect')),
                     'segment': ({'kind': kind, 'near': near, 'far': far}
                                 if kind is not None else None)})
    v, rng = s.get('value'), s.get('range') or []
    bar = None
    if _isnum(v) and len(rng) == 2 and all(_isnum(x) for x in rng):
        bar = {'value': v, 'low': rng[0], 'high': rng[1],
               'value_words': _unit_words(scheck.q(v, s.get('unit'))),
               'low_words': _unit_words(scheck.q(rng[0], s.get('unit'))),
               'high_words': _unit_words(scheck.q(rng[1], s.get('unit')))}
    return {'id': end or 'setting', 'end': end,
            'end_words': breport.SC_END_WORDS.get(end, '') if end else '',
            'bar': bar, 'directions': dirs}


def _window_num(w, s, kind, near, far):
    """SPEC28 package 8: one direction of a window in numbers, as its amount words give them
    (``band_report._sc_amount``) in the setting's own unit: ``to`` the range end where no margin
    is used up in the range, ``change`` (the linear change where a margin is used up, signed as
    the engine gives it) or ``change_range`` (used up between two changes, amount not known);
    ``near`` and ``far``: the extent the bar draws from the setting now (``sc_window_extent``)."""
    st = w.get('window_status')
    rng = w.get('range') or [None, None]
    out = {'kind': kind, 'near': near, 'far': far, 'unit': s.get('unit') or None,
           'to': None, 'change': None}
    if st == 'NO_MARGIN_USED_UP_IN_RANGE':
        end = rng[1] if w.get('direction') == 'raise' else rng[0]
        out['to'] = end if _isnum(end) else None
    elif st in ('CONFIRMED', 'LINEAR_ESTIMATE_ONLY') and _isnum(w.get('linear_change')):
        out['change'] = w['linear_change']
    elif st == 'USED_UP_AMOUNT_NOT_KNOWN':
        b = (w.get('check') or {}).get('between') or []
        if len(b) == 2 and _isnum(b[0]) and _isnum(b[1]):
            out['change_range'] = [b[0], b[1]]
    # SPEC28 package 9 (T5, sort by room): the room the bar draws (``near``) as a share of the
    # range searched in this direction (1: no margin used up to the range end); revision 3
    v = w.get('value')
    end = rng[1] if w.get('direction') == 'raise' else rng[0]
    if kind is not None and _isnum(near) and _isnum(v) and _isnum(end) and abs(end - v) > 0:
        out['room_share'] = near / abs(end - v)
    return r6({k: v for k, v in out.items() if v is not None})


def _windows_view(sv, sc_, result):
    out = []
    wins = sv.get('windows') or []
    for p in sv.get('passes') or []:
        lab = p['label']
        names = breport._sc_names(sc_, lab, result)
        ws_p = [w for w in wins if w.get('label') == lab]
        if not ws_p:
            continue
        outside = []
        for w in ws_p:
            for a in w.get('already_outside') or []:
                if clean(a['plain_name']) not in outside:
                    outside.append(clean(a['plain_name']))
        settings = []
        for s in p.get('settings') or []:
            if s.get('status') != 'COMPUTED':
                settings.append({'id': s['name'], 'words': clean(s.get('words') or ''),
                                 'not_available': clean(s.get('reason') or ''), 'rows': []})
                continue
            short, qual = breport._sc_setting_name(s)
            ends = s.get('ends') or [None]
            rows = []
            for end in ends:
                ws = [w for w in ws_p if w.get('setting') == s['name']
                      and (end is None or w.get('end') == end)]
                if ws:
                    rows.append(_window_end_view(ws, s, names, end))
                    if end == 'entered_law':          # SPEC25 package 9: with its provenance
                        rows[-1]['end_note'] = _ac_entered_law(result) or ''
            # SPEC28 package 9: the smallest room of the setting's rows (revision 3)
            rooms = [d['num']['room_share'] for r in rows for d in r['directions']
                     if 'room_share' in d['num']]
            settings.append({'id': s['name'], 'num': r6({k: v for k, v in {
                                 'value': s.get('value') if _isnum(s.get('value')) else None,
                                 'range': list(s['range']) if len(s.get('range') or []) == 2
                                 else None, 'unit': s.get('unit') or None,
                                 'room_share': min(rooms) if rooms else None}.items()
                                 if v is not None}),
                             'words': clean(short), 'qualifier': clean(qual),
                             'now': _unit_words(scheck.q(s.get('value'), s.get('unit')))
                             if s.get('value') is not None else '',
                             'range_from': clean(s.get('range_from') or ''),
                             'two_ends': len(ends) > 1, 'rows': rows,
                             'ends_note': ends_note(ends) if len(ends) > 1 else '',
                             'not_available': ''})
        sentences = [clean(breport.sc_plain(w['sentence'], names))
                     for w in sv.get('setting_windows') or [] if w.get('label') == lab]
        out.append({'label': lab, 'pass_id': pass_id(lab),
                    'pass_name': p.get('pass_name') or lab,
                    'already_outside': outside, 'settings': settings,
                    'sentences': sentences})
    return out


def setup_sensitivity_view(result):
    """Part B for the page: per pass the statement (what is already outside, with what would
    bring it back), the friction-ends sentence, "what moves the closest limits" (with the arrow
    of each change from its sign) and "how far each setting can go" (one block per setting, two
    named rows for a setting with two friction ends)."""
    sc_ = result.get('setup_check') or {}
    sv = sc_.get('sensitivity') if isinstance(sc_, dict) else None
    if not isinstance(sv, dict) or sv.get('not_supplied'):
        return {'available': False, 'reason': 'not run'}
    bad = breport._bad(sv)
    if bad:
        return {'available': False, 'reason': clean(words(bad))}
    names = breport._sc_names(sc_, (sc_.get('route') or {}).get('case_pass_label'), result)
    pn = ', '.join(p.get('pass_name') or p['label'] for p in sv.get('passes') or [])
    return _no_verdict_words({'available': True,
            'intro': (f'From {sv.get("state_count", "")} re-solved states of {pn}, one setting at '
                      'a time with the others held; a window is a linear estimate checked by '
                      'one re-solved state.'),
            'statements': _statements_view(sv, sc_, result),
            'moves': _moves_view(sv, sc_, result), 'moves_how_to_read': MOVES_HOW_TO_READ,
            'windows': _windows_view(sv, sc_, result),
            'windows_how_to_read': WINDOWS_HOW_TO_READ,
            'window_legend': [{'mark': v[0], 'words': v[1], 'meaning': v[2]}
                              for v in breport.SC_WINDOW.values()],
            'end_words': dict(breport.SC_END_WORDS),
            'speed_terms': [clean(breport.sc_plain(t['sentence'], names))
                            for t in (sv.get('speed_terms') or {}).values()],
            'limitations': [clean(breport.sc_plain(t, names)) for t in sv.get('limitations')
                            or []],
            'flags': list(sv.get('flags') or [])})


# ----------------------------------------------------------------------------- along the coil
# SPEC25 package 9: the card "Along the coil" of the set-up result. The six lines are the
# report's (``band_report.ac_takeaways``: words, kinds, order); the details and the three charts
# are read from the result rows (a chart point is a row value, L17); a case key in a sentence
# becomes the question that asks it ("needs" lines offer to go there). Nothing is recomputed.
AC_CHART_HOW = {
    'timeline': ('The exit strip speed against the time from the start of threading. Points are '
                 'the phase boundaries of the table; between them the speed is a straight line '
                 '(constant acceleration). Start and End show the start and the end magnified, '
                 'each with its own time axis; on paper they are printed under the whole coil.'),
    'crown': ('One line per estimate of the roll model: the bending that keeps the strip flat, at '
              'each time the roll stack was re-solved. The dashed line is the end of the bender '
              'range you entered, where it is in sight; the small panel below is the roll crown. '
              'Each friction end has its own chart; an end that is not formed is named, not '
              'drawn.'),
    'tail': ('The exit gauge change at a held screw position as the entry tension falls from its '
             'run value (right) to zero (left), one line per gauge response; dotted: the gauge '
             'budget\'s linear estimate; the dashed line: the product\'s thickness tolerance.'),
}
AC_CHART_TITLES = {'timeline': 'The coil: speed against time',
                   'crown': 'Bending for a flat strip and roll crown against time',
                   'tail': 'The tail: exit gauge against the entry tension'}
AC_KEY_PREFIXES = ('setup_check.', 'mill_limits.', 'foil_gauge_control.', 'kinematics.',
                   'tribology.', 'width_model.', 'material.', 'pass.')
_AC_KEY = re.compile(r'\b(?:' + '|'.join(re.escape(p.rstrip('.')) for p in AC_KEY_PREFIXES)
                     + r')(?:\.[a-z_0-9]+)+')
_AC_PAREN = re.compile(r'\(([^()]*\b(?:' + '|'.join(re.escape(p.rstrip('.'))
                                                    for p in AC_KEY_PREFIXES)
                       + r')\.[^()]*)\)')
AC_NEED_WORDS = ('need', 'not computed', 'not checked', 'not included', 'not shown')
AC_STEEL_WHERE = ('You can enter a law of this form under Tribology; it takes the strip exit '
                  'speed.', 'You can enter a law of this form under "How friction changes with '
                  'speed" in Your mill; it takes the strip exit speed.')


def _ac_question(key):
    k = key
    while k:
        if k in QUESTION_BY_KEY:
            return QUESTION_BY_KEY[k]
        k = k.rpartition('.')[0]
    return None


def ac_plain(text):
    """(text, needs) of an along-coil sentence for the page: every case key replaced by the
    question that asks it ("the question "..."") or dropped where the app has none; ``needs``
    the questions named in a clause that says what is missing, each once."""
    if not isinstance(text, str):
        return text, []
    needs = []

    def note(q, clause):
        if q is not None and any(w in clause for w in AC_NEED_WORDS) and \
                q.id not in [n['question'] for n in needs]:
            needs.append({'question': q.id, 'wording': q.wording, 'step': q.step})

    def paren(m):
        inner = m.group(1)
        keys = _AC_KEY.findall(inner)
        rest = _AC_KEY.sub('', inner).replace(' or ', ' ').replace(' and ', ' ')
        if rest.strip(' ,;'):                     # a parenthesis with words of its own
            return '(' + _AC_KEY.sub(lambda mm: _ac_key_words(mm.group(0)), inner) + ')'
        qs = []
        for k in keys:
            q = _ac_question(k)
            if q is not None and q.key == k and q not in qs:
                qs.append(q)
        if not qs:
            return ''
        return '(' + ' or '.join(f'the question "{q.wording}"' for q in qs) + ')'

    out = _AC_PAREN.sub(paren, text)
    out = _AC_KEY.sub(lambda m: _ac_key_words(m.group(0)), out)
    out = re.sub(r'\s+([,;.:)])', r'\1', re.sub(r' {2,}', ' ', out)).strip()
    for clause in re.split(r'(?<=[;.])\s', text):
        for k in _AC_KEY.findall(clause):
            q = _ac_question(k)
            note(q if q is not None and q.key == k else None, clause.lower())
    out = out.replace(*AC_STEEL_WHERE)
    return clean(_NOT_VALIDATED.sub('not checked', out)), needs


def _ac_key_words(key):
    q = _ac_question(key)
    if q is not None and q.key == key:
        return f'the question "{q.wording}"'
    return 'the case file'


def _ac_texts(items):
    out, needs = [], []
    for t in items or []:
        x, n = ac_plain(t)
        if x:
            out.append(x)
        needs += [y for y in n if y['question'] not in [z['question'] for z in needs]]
    return out, needs


def _cell(text, value=None, unit=None, values=None):
    """SPEC28 package 8: one table cell, its words and the number they show (signed, SI, with the
    engine's unit; null where the words show none); ``values`` where they show several (each
    {value, unit, what})."""
    c = {'text': text, 'value': value if _isnum(value) else None,
         'unit': unit if _isnum(value) else None}
    if values:
        c['values'] = [dict(v, value=v['value'] if _isnum(v.get('value')) else None)
                       for v in values]
    return c


def _typed(c):
    """The number of a cell for ``items`` (its words stay in ``rows``, at the same place): one
    main number with its unit, the first number its words show (a cell with several, such as
    'a to b' or a gauge change with the roll force there, gives its first: the one its column
    sorts and its CSV column carries, T4 of package 9); null for a cell whose words show no
    number."""
    if not isinstance(c, dict):
        return None
    if c['value'] is not None:
        return {'value': r6(c['value']), 'unit': c['unit']}
    first = next((v for v in c.get('values') or [] if v['value'] is not None), None)
    return {'value': r6(first['value']), 'unit': first['unit']} if first else None


def _ac_rows(head, rows, tid=None, cols=None, row_ids=None, row_ends=None):
    """A small table as stacked blocks: the column names and the rows of cells (plain text).
    SPEC28 package 8: with ``tid`` the table's id, ``columns`` [{id, unit}] (each column's words
    are ``head`` at the same place) and ``items`` (per row its id, its friction end where the
    rows are per end, and ``cells``, one per column: {value, unit} of the main number the words
    in ``rows`` at the same place show (``_typed``), or null where they show none); a row given
    as cells (``_cell``) gives its words to ``rows`` and its number to ``items``."""
    def text(c):
        return c['text'] if isinstance(c, dict) else c
    out = {'head': list(head), 'rows': [[clean(text(c)) for c in r] for r in rows]}
    if tid is not None:
        out['id'] = tid
        out['columns'] = [{'id': cid, 'unit': u} for cid, u in cols]
        out['items'] = [dict({'id': (row_ids[i] if row_ids else str(i)),
                              'cells': [_typed(c) for c in r]},
                             **({'end': row_ends[i]} if row_ends else {}))
                        for i, r in enumerate(rows)]
    return out


def _speed_cell(a, b=None):
    from . import coil_course as cc
    if b is None or a == b:
        return _cell(cc.speed_words(a), a, 'm/s')
    return _cell(f'{cc.speed_words(a)} to {cc.speed_words(b)}', None, None,
                 [{'value': a, 'unit': 'm/s', 'what': 'from'},
                  {'value': b, 'unit': 'm/s', 'what': 'to'}])


def _ac_timeline_details(tl):
    from . import coil_course as cc
    rows, ids = [], []
    for ph in tl.get('phases') or []:
        share = _cell(f'{scheck._g(100 * ph["exit_length_share"])} %', ph['exit_length_share'],
                      'fraction')
        length = _cell(cc.length_words(ph['exit_length_m']), ph['exit_length_m'], 'm')
        ids.append(ph.get('phase') or str(len(ids)))
        if ph['rolled']:
            rows.append([breport._cap(ph['words']),
                         _cell(cc.time_words(ph['start_time_s']), ph['start_time_s'], 's'),
                         _cell(cc.time_words(ph['duration_s']), ph['duration_s'], 's'),
                         length, share,
                         _speed_cell(ph['start_exit_speed_m_s'], ph['end_exit_speed_m_s'])])
        else:
            rows.append([breport._cap(ph['words']), 'not rolled', 'stays on the spool',
                         length, share, 'not rolled'])
    return [{'title': 'Phases of the coil', 'table': _ac_rows(
        ('Phase', 'Starts at', 'Duration', 'Exit strip', 'Share of the coil', 'Exit speed'),
        rows, 'timeline-phases', (('phase', None), ('start', 's'), ('duration', 's'),
                                  ('exit_length', 'm'), ('share', 'fraction'),
                                  ('exit_speed', 'm/s')), ids)}]


def _move_cell(m, h_run):
    from . import coil_states as cs
    t = cs.move_words(m, h_run)
    return _cell(t, m if _isnum(m) and abs(m) >= cs.GAUGE_RESOLUTION_FRACTION * h_run else None,
                 'm')


def _screw_cell_typed(g, words_fn, same):
    """A held-screw response cell: the gauge change (fraction, signed: thicker above 0) and the
    roll force there. The cell's number (its column "Exit gauge …", unit fraction) is the
    engine's gauge change, also where the words say "the same as in the run" (a change below
    ``same``): never the roll force, which is in newtons (SPEC28 package 10, a package 8 fix)."""
    t = words_fn(g)
    if g.get('status') != 'COMPUTED':
        return _cell(t)
    ch = g['change_fraction']
    return _cell(t, ch, 'fraction', [{'value': ch, 'unit': 'fraction', 'what': 'change'},
                                     {'value': g.get('force_n'), 'unit': 'N',
                                      'what': 'roll_force'}])


def _ac_states_details(st):
    from . import coil_course as cc
    from . import coil_states as cs
    if st.get('status') != 'COMPUTED':
        return []
    names = st.get('estimate_names') or {}
    h_run = st['run_state']['exit_thickness_m']
    screw = st.get('held_screw_words') or cs.HELD_SCREW_WORDS['position']
    g_rows, s_rows, ids = [], [], []
    for end in st.get('ends') or []:
        w = st['end_words'][end]
        for x in (st.get('states') or {}).get(end) or []:
            sp = _speed_cell(x['exit_speed_m_s'])
            ids.append(f'{end}:{len(ids)}')
            if not breport._ac_ok(x):
                why = 'not computed: ' + breport.AC_STATE_WORDS.get(breport._ac_why(x),
                                                                    'not computed')
                g_rows.append([sp, w, why, ''])
                s_rows.append([sp, w, why, ''])
                continue
            hg = x['held_gauge']
            g_rows.append([sp, w, _cell(scheck.q(hg['force_n'], 'N'), hg['force_n'], 'N'),
                           _move_cell(hg['screw_move_m']['gap_open'], h_run)])
            s_rows.append([sp, w] + [_screw_cell_typed(x['held_screw'].get(e) or {},
                                                       cs.screw_cell,
                                                       cs.GAUGE_RESOLUTION_FRACTION)
                                     for e in cs.ESTIMATES])
    est = [names.get(e, cs.ESTIMATE_WORDS[e]) for e in cs.ESTIMATES]
    ends = [i.split(':')[0] for i in ids]
    return [{'title': breport._cap(cs.HELD_GAUGE_WORDS), 'table': _ac_rows(
                ('Exit speed', 'Friction end', 'Roll force', 'Screw move'), g_rows,
                'speed-states-held-gauge', (('exit_speed', 'm/s'), ('end', None),
                                            ('roll_force', 'N'), ('screw_move', 'm')),
                ids, ends)},
            {'title': breport._cap(screw), 'table': _ac_rows(
                ['Exit speed', 'Friction end'] + [f'Exit gauge {e} (roll force there)'
                                                  for e in est], s_rows,
                'speed-states-held-screw', (('exit_speed', 'm/s'), ('end', None))
                + tuple((f'gauge_{e}', 'fraction') for e in cs.ESTIMATES), ids,
                ends)}]


def _reel_limits_typed(checks):
    """The reel drive's limits cell (``band_report._reel_limits_cell``) with its numbers: per
    check the share of the limit left (or the margin where there is no share) or how far
    outside."""
    from . import mill_limits as ml
    vals = []
    for c in checks:
        if c['status'] == ml.WITHIN:
            vals.append({'value': abs(c['margin']) if c.get('margin_fraction') is None
                         else abs(c['margin_fraction']),
                         'unit': c['unit'] if c.get('margin_fraction') is None else 'fraction',
                         'what': c['check'] + ':left'})
        elif c['status'] in (ml.OUTSIDE, ml.BELOW):
            vals.append({'value': abs(c['margin']), 'unit': c['unit'],
                         'what': c['check'] + ':outside_by'})
    first = vals[0] if vals else {}
    return _cell(breport._reel_limits_cell(checks), first.get('value'), first.get('unit'), vals)


def _reel_error_typed(pt, est):
    """The tension error cell (``band_report._reel_error_cell``) with its numbers: the tension
    error (signed, N; its size for a stated band), its share of the set tension and the gauge
    each reading leaves (signed fraction, thicker above 0; its size where it has no sign)."""
    te = (pt.get('tension_error') or {}).get(est)
    t = breport._reel_error_cell(pt, est)
    if te is None or te['status'] in ('NOT_SHOWN_COMPENSATION_OFF', 'NO_ACCELERATION'):
        return _cell(t)
    if te['status'] == 'ONE_LISTING_STATED_BAND':
        vals = [{'value': te['tension_error_magnitude_n'], 'unit': 'N',
                 'what': 'tension_error_size'}]
    else:
        vals = [{'value': te['tension_error_n'], 'unit': 'N', 'what': 'tension_error'},
                {'value': te['share_of_set_tension'], 'unit': 'fraction',
                 'what': 'share_of_set_tension'}]
    g = ((pt.get('gauge_error_left') or {}).get(est) or {})
    for r in ('gap_open', 'rolls_touch'):
        v = g.get(r)
        if v is not None:
            vals.append({'value': v['signed_fraction'] if v['signed_fraction'] is not None
                         else v['magnitude_fraction'], 'unit': 'fraction',
                         'what': 'gauge_' + r + ('' if v['signed_fraction'] is not None
                                                 else '_size')})
    return _cell(t, vals[0]['value'], vals[0]['unit'], vals)


def _ac_reels_details(rb):
    from . import reel_budget as rbm
    if rb.get('status') != 'COMPUTED':
        return []
    out = []
    for name in ('unwind', 'rewind'):
        r = rb['reels'][name]
        title = f'{name[:1].upper()}{name[1:]} reel ({r["strip"]})'
        sents, needs = _ac_texts(r.get('sentences'))
        if r['status'] != 'COMPUTED':
            pts = r.get('points_without_drive') or []
            rows = [[f'{rbm.PHASE_WORDS[p["phase"]]}, {p["point"]}',
                     _cell(scheck.q(p['coil_radius_m'], 'm'), p['coil_radius_m'], 'm'),
                     _cell(f'{scheck._g(p["speed_reel_shaft_rad_s"])} rad/s',
                           p['speed_reel_shaft_rad_s'], 'rad/s'),
                     _cell(scheck.q(p['tension_torque_reel_shaft_n_m'], 'N m'),
                           p['tension_torque_reel_shaft_n_m'], 'N m'),
                     _cell(rbm._signed(p['coil_inertia_torque_reel_shaft_n_m'], 'N m'),
                           p['coil_inertia_torque_reel_shaft_n_m'], 'N m')]
                    for p in pts]
            out.append({'title': title, 'not_computed': True, 'sentences': sents,
                        'needs': needs, 'table': _ac_rows(
                            ('Phase', 'Coil radius', 'Reel speed at the reel shaft',
                             'Tension torque at the reel shaft',
                             'The coil\'s own inertia torque at the reel shaft'), rows,
                            f'reel-{name}', (('phase', None), ('coil_radius', 'm'),
                                             ('reel_speed', 'rad/s'),
                                             ('tension_torque', 'N m'),
                                             ('inertia_torque', 'N m')),
                            [f'{p["phase"]}:{p["point"]}' for p in pts])})
            continue
        rows = []
        for pt in r['points']:
            t, i, loss = rbm.parts(pt, r['side'])
            vals = [{'value': t, 'unit': 'N m', 'what': 'tension'},
                    {'value': i, 'unit': 'N m', 'what': 'inertia'}]
            if loss is not None:
                vals.append({'value': loss, 'unit': 'N m', 'what': 'loss'})
            rows.append([f'{breport.AC_PHASE_SHORT.get(pt["phase"], pt["phase"])}, '
                         f'{pt["point"]}',
                         _cell(scheck.q(pt['coil_radius_m'], 'm'), pt['coil_radius_m'], 'm'),
                         _cell(scheck.q(pt['torque_motor_shaft_n_m'], 'N m'),
                               pt['torque_motor_shaft_n_m'], 'N m'),
                         _cell(f'{scheck.q(t, "N m")} / {rbm._signed(i, "N m")}'
                               + (f' / {rbm._signed(loss, "N m")}' if loss is not None else ''),
                               t, 'N m', vals),
                         _reel_limits_typed(pt['checks']),
                         _reel_error_typed(pt, 'without_compensation'),
                         _reel_error_typed(pt, 'with_compensation')])
        out.append({'title': title, 'not_computed': False, 'sentences': sents, 'needs': needs,
                    'table': _ac_rows(
                        ('Phase', 'Coil radius', 'Motor torque at the motor shaft',
                         'At the reel shaft: tension / inertia (/ loss)',
                         'Against the drive\'s limits',
                         'Tension error without inertia compensation (computed by the tool); '
                         'the gauge it leaves',
                         'With compensation; the gauge it leaves'), rows,
                        f'reel-{name}', (('phase', None), ('coil_radius', 'm'),
                                         ('motor_torque', 'N m'), ('reel_shaft_torques', 'N m'),
                                         ('drive_limits', None),
                                         ('tension_error_without', 'N'),
                                         ('tension_error_with', 'N')),
                        [f'{p["phase"]}:{p["point"]}' for p in r['points']])})
    ge, gn = _ac_texts((rb.get('gauge_error') or {}).get('sentences'))
    if ge:
        out.append({'title': 'Both reels: the gauge error the tension errors leave',
                    'sentences': ge, 'needs': gn})
    return out


def _ac_main_details(rb):
    md = rb.get('main_drive') or {}
    s, n = _ac_texts(md.get('sentences'))
    return [{'title': 'The main drive at each speed', 'sentences': s, 'needs': n}] if s else []


def _ac_crown_details(cr):
    from . import coil_course as cc
    from . import coil_crown as ccr
    if cr.get('status') != 'COMPUTED':
        return []
    names = cr.get('estimate_names') or {}
    out = []
    for end, e in (cr.get('by_end') or {}).items():
        w = (cr.get('end_words') or {}).get(end, end)
        if e.get('status') != 'COMPUTED':
            out.append({'title': breport._cap(w), 'sentences': [clean(
                f'Not formed, not drawn: {e.get("reason") or ""}.')]})
            continue
        for lvl in [k for k in ccr.LEVELS if k in e['levels']] + [
                k for k in e['levels'] if k not in ccr.LEVELS]:
            lv = e['levels'][lvl]
            nm = names.get(lvl, lvl)
            if lv.get('status') != 'COMPUTED':
                out.append({'title': breport._cap(f'{w}, {nm}'), 'sentences': [clean(
                    f'Not assessed along the coil: {lv.get("reason") or ""}.')]})
                continue
            rows = []
            for r in lv['rows']:
                inside = r['bending_status'] == 'WITHIN_RANGE'
                room = (f'{scheck.q(r["margin_to_range_n_per_chock"], "N")} per chock to the '
                        f'{r["nearer_end"]} end' if inside else
                        breport._CROWN_ROOM.get(r['bending_status']) or 'not assessed')
                point = {'start': 'start of', 'end': 'end of', 'inside': 'during'}[r['point']]
                bend = r['bending_for_flat_n_per_chock']
                rows.append([_cell(cc.time_words(r['time_s']), r['time_s'], 's'),
                             f'{point} {cc.PHASE_WORDS[r["phase"]]}',
                             _speed_cell(r['exit_speed_m_s']),
                             _cell(ccr.um(r['crown_m']), r['crown_m'], 'm'),
                             _cell(ccr._bending_words(r), bend if r['bending_status'] !=
                                   'OUTSIDE_AMOUNT_NOT_KNOWN' else None, 'N per chock'),
                             _cell(room, r['margin_to_range_n_per_chock'] if inside else None,
                                   'N per chock')])
            out.append({'title': breport._cap(f'{w}, {nm}'), 'table': _ac_rows(
                ('Time', 'Phase', 'Exit speed', 'Roll crown', 'Bending for a flat strip',
                 'Room to the bender range'), rows, f'crown-{end}-{lvl}',
                (('time', 's'), ('phase', None), ('exit_speed', 'm/s'), ('crown', 'm'),
                 ('bending', 'N per chock'), ('room', 'N per chock')),
                [str(i) for i in range(len(lv['rows']))])})
            # T4 of package 9: row i of this table is point i of this level's series
            out[-1]['table'].update(end=end, chart_points={'chart_id': f'crown-{end}',
                                                           'series': lvl})
    return out


def _ac_tail_details(tl):
    from . import coil_states as cs
    from . import coil_tail as ct
    if tl.get('status') != 'COMPUTED':
        return []
    names = tl.get('estimate_names') or {}
    h_run = (tl.get('run_state') or {}).get('exit_thickness_m') or 1.0
    g_rows, s_rows, ids = [], [], []
    for end in tl['ends']:
        w = tl['end_words'][end]
        for x in tl['states'][end]:
            f = x['entry_tension_fraction']
            share = _cell(ct.share_words(f), f if f not in (0.0, 1.0) else None,
                          'fraction')                 # 'the run entry tension': no number
            ids.append(f'{end}:{len(ids)}')
            if x['status'] != 'COMPUTED':
                why = ('not computed: refused by the roll-gap model' if x['status'] ==
                       'BITE_REFUSED' else 'not computed: no friction from the law here')
                g_rows.append([share, w, why, ''])
                s_rows.append([share, w, why, ''])
                continue
            hg = x['held_gauge']
            g_rows.append([share, w, _cell(scheck.q(hg['force_n'], 'N'), hg['force_n'], 'N'),
                           _move_cell(hg.get('screw_move_m'), h_run)])
            s_rows.append([share, w] + [_screw_cell_typed(x['held_screw'].get(e) or {},
                                                          breport._tail_screw_cell,
                                                          ct.GAUGE_SAME)
                                        for e in ct.ESTIMATES])
    est = [names.get(e, cs.ESTIMATE_WORDS[e]) for e in ct.ESTIMATES]
    ends = [i.split(':')[0] for i in ids]
    # SPEC28 package 10 (T4): row i of either table is the point at x[i] (the entry tension in %
    # of its run value, the chart's x) of the tail chart of its friction end (``chart_ids``)
    pts = {'chart_ids': {e: f'tail-{e}' for e in tl['ends']},
           'x': [r6(100 * x['entry_tension_fraction']) for e in tl['ends']
                 for x in tl['states'][e]]}
    out = [{'title': breport._cap(tl.get('held_gauge_words') or cs.HELD_GAUGE_WORDS),
             'table': _ac_rows(('Entry tension', 'Friction end', 'Roll force', 'Screw move'),
                               g_rows, 'tail-held-gauge',
                               (('entry_tension', 'fraction'), ('end', None),
                                ('roll_force', 'N'), ('screw_move', 'm')), ids, ends)},
            {'title': breport._cap(tl.get('held_screw_words') or ''),
             'table': _ac_rows(['Entry tension', 'Friction end'] + [f'Exit gauge {e} (roll '
                                                                     'force there)'
                                                                     for e in est], s_rows,
                               'tail-held-screw', (('entry_tension', 'fraction'), ('end', None))
                               + tuple((f'gauge_{e}', 'fraction') for e in ct.ESTIMATES),
                               ids, ends)}]
    for b in out:
        b['table']['chart_points'] = {'chart_ids': dict(pts['chart_ids']), 'x': list(pts['x'])}
    return out


def ac_timeline_chart(tl):
    """The timeline chart's data: the rolled phases and the vertices (time, exit speed) of the
    table's rows, the magnified windows (``band_report.ac_windows``)."""
    from . import coil_course as cc
    if tl.get('status') not in cc.TIMELINE_STATUSES:
        return None
    rolled, pts = breport.ac_profile(tl)
    win = breport.ac_windows(tl)
    return {'id': 'timeline', 'title': AC_CHART_TITLES['timeline'],
            'how_to_read': AC_CHART_HOW['timeline'],
            'points': [{'t': t, 'v': v, 'tip': f'{cc.time_words(t)}: {cc.speed_words(v)}'}
                       for t, v in pts],
            'phases': [{'name': breport.AC_PHASE_SHORT.get(ph['phase'], ph['phase']),
                        'start': ph['start_time_s'], 'end': ph['end_time_s']} for ph in rolled],
            'total_s': pts[-1][0] if pts else 0.0,
            'windows': [list(w) for w in win] if win else None,
            'window_words': ([f'the first {breport._ac_t(win[0][1] - win[0][0])} s',
                              f'the last {breport._ac_t(win[1][1] - win[1][0])} s']
                             if win else None),
            'total_words': cc.time_words(pts[-1][0]) if pts else ''}


def ac_crown_charts(cr, tl=None):
    """One crown-and-bending chart per friction end formed (points: the level rows), an end not
    formed named with its reason; the bender range ends drawn in sight or stated with their
    distance (``band_report.ac_range_view``)."""
    from . import coil_course as cc
    from . import coil_crown as ccr
    if cr.get('status') != 'COMPUTED':
        return []
    names = cr.get('estimate_names') or {}
    rng = cr.get('range_n_per_chock')
    phases = [{'name': breport.AC_PHASE_SHORT.get(ph['phase'], ph['phase']),
               'start': ph['start_time_s'], 'end': ph['end_time_s']}
              for ph in (tl or {}).get('phases') or [] if ph['rolled']]
    out = []
    for end, e in (cr.get('by_end') or {}).items():
        w = (cr.get('end_words') or {}).get(end, end)
        if e.get('status') != 'COMPUTED':
            out.append({'end': end, 'end_words': w, 'formed': False,
                        'reason': clean(e.get('reason') or '')})
            continue
        levels = []
        for lvl in [k for k in ccr.LEVELS if k in e['levels']] + [
                k for k in e['levels'] if k not in ccr.LEVELS]:
            lv = e['levels'][lvl]
            if not lv.get('rows'):
                continue
            levels.append({'id': lvl, 'name': names.get(lvl, lvl), 'points': [
                {'t': r['time_s'], 'v': r['bending_for_flat_n_per_chock'],
                 'tip': (f'{cc.time_words(r["time_s"])}, {names.get(lvl, lvl)}: '
                         + ccr._bending_words(r))} for r in lv['rows']]})
        vals = [p['v'] / 1e3 for lv in levels for p in lv['points'] if p['v'] is not None]
        rng_k = [None if x is None else x / 1e3 for x in (rng or [None, None])]
        if vals:
            span, drawn, stated = breport.ac_range_view(min(vals), max(vals), rng_k)
        else:
            span, drawn, stated = (0.0, 1.0), [], []
        rec = e.get('records') or {}
        first = levels[0]['points'] if levels else []
        rows0 = e['levels'][levels[0]['id']]['rows'] if levels else []
        out.append({'end': end, 'end_words': w, 'formed': True, 'levels': levels,
                    'span_kn': list(span),
                    'range_drawn': [{'which': a, 'kn': b} for a, b in drawn],
                    'range_stated': [clean(
                        f'{breport._cap(a)} end of the bender range, {scheck._g(b)} kN per '
                        f'chock: {scheck._g(d)} kN '
                        f'{"below the lowest" if a == "lower" else "above the highest"} point, '
                        'off the chart.') for a, b, d in stated]
                    + ([] if rng else ['No bender range entered: none drawn.']),
                    'crown_line': [{'t': t, 'v': v} for t, v in zip(rec.get('times_s') or [],
                                                                     rec.get('crowns_m') or [])
                                   if v is not None],
                    'crown_points': [{'t': r['time_s'], 'v': r['crown_m'],
                                      'tip': f'{cc.time_words(r["time_s"])}: roll crown '
                                             f'{ccr.um(r["crown_m"])}'}
                                     for r in rows0 if r.get('crown_m') is not None],
                    'phases': phases,
                    't_end': (rec.get('times_s') or [0.0])[-1] or max(
                        [p['t'] for p in first] or [1.0])})
    return out


def ac_tail_charts(tl):
    """One tail chart per friction end with states (points: the state rows, per gauge response),
    the linear estimate (friction held) and the tolerance line when it is compared."""
    from . import coil_tail as ct
    if tl.get('status') != 'COMPUTED':
        return []
    names = tl.get('estimate_names') or {}
    tol = tl.get('tolerance') or {}
    lim = tol.get('limit_fraction') if tol.get('status') in ct.COMPARE_STATUSES[:5] else None
    out = []
    for end in tl.get('ends') or []:
        w = tl['end_words'][end]
        xs = [x for x in tl['states'][end] if x['status'] == 'COMPUTED']
        if not xs:
            allr = all(x['status'] == 'BITE_REFUSED' for x in tl['states'][end])
            out.append({'end': end, 'end_words': w, 'formed': False, 'reason': (
                'refused by the roll-gap model at every tension of the tail' if allr else
                'no state from the law at any tension of the tail')})
            continue
        lin = (tl.get('linear') or {}).get('rows') or [] if end == 'friction_held' else []
        resp = []
        for r in ct.ESTIMATES:
            pts = sorted((x['entry_tension_fraction'], x['held_screw'][r]['change_fraction'])
                         for x in xs if x['held_screw'].get(r, {}).get('status') == 'COMPUTED')
            lp = sorted((x['entry_tension_fraction'], x['change_fraction'][r]) for x in lin
                        if x['change_fraction'].get(r) is not None)
            resp.append({'id': r, 'name': names.get(r, r),
                         'points': [{'f': f, 'v': v, 'tip': f'{ct.share_words(f)}: '
                                     f'{ct.change_words(v)}, {names.get(r, r)}'}
                                    for f, v in pts],
                         'linear': [{'f': f, 'v': v} for f, v in lp]})
        out.append({'end': end, 'end_words': w, 'formed': True, 'responses': resp,
                    'tolerance_fraction': lim,
                    'tolerance_words': (f'thickness tolerance, +{scheck.q(lim, "fraction")}'
                                        if lim else '')})
    return out


AC_MARKS = ({'shape': 'circle', 'dash': 'solid', 'colour': 'more'},
            {'shape': 'square', 'dash': 'dashed', 'colour': 'less'})   # 06d_along.js AC_COL


def _xy(points, fx, fy):
    """The points of an along-coil chart as they are, each gaining its ``x`` and ``y`` in the
    axes' units (SPEC28 package 8: the series name them by ``points_from``, so their tips are not
    repeated)."""
    for q in points:
        q['x'], q['y'] = r6(fx(q)), r6(fy(q))
    return points


def crowd_windows(times, t_end, plot_w=772.0):
    """The spans at the start and at the end of a time chart where its points crowd (closer than
    16 units on today's plot, 772 units wide: ``06d_along.js``, ``crowdWindows``): [(from, to,
    'start' | 'end')]. SPEC28 package 10: the zoom presets of the crown and bending chart, the
    same window at every size."""
    ts = sorted(times)
    n = len(ts)
    out = []
    if n < 3:
        return out

    def k(d):
        return d * plot_w / (t_end or 1)
    a = 0
    while a + 1 < n and k(ts[a + 1] - ts[a]) < 16:
        a += 1
    b = n - 1
    while b - 1 > a and k(ts[b] - ts[b - 1]) < 16:
        b -= 1
    if a > 0:
        out.append((ts[0], ts[a] + max(0.08 * (ts[a] - ts[0]), 1e-6), 'start'))
    if b < n - 1:
        out.append((ts[b] - max(0.08 * (ts[n - 1] - ts[b]), 1e-6), ts[n - 1], 'end'))
    return out


def ac_chart_descriptions(charts, k, pid):
    """SPEC28 package 8: the three "Along the coil" charts of pass ``k`` (``pid``) completed as
    chart descriptions (``chart_complete``): the speed timeline, the crown and bending chart and
    the tail chart per friction end, each with its axes, series (the marks and their tips as
    the result rows give them; ``points_from`` names the chart's own point list, whose points
    gain ``x`` and ``y``), references (the bender range ends in sight, the thickness tolerance)
    and its zoom presets (the magnified start and end of today's chart)."""
    from . import coil_course as cc
    out = dict(charts)
    tl = charts.get('timeline')
    # SPEC28 package 10: each phase gains its words (its name and times), for the read-out and
    # the "chart as a list" of the time charts (a name the chart has no room for is left out
    # of the drawing, never out of the words)
    for ph in (tl or {}).get('phases') or []:
        ph.setdefault('tip', f'{ph["name"]}: {cc.time_words(ph["start"])} to '
                             f'{cc.time_words(ph["end"])}')
    for e in charts.get('crown') or []:
        for ph in e.get('phases') or []:
            ph.setdefault('tip', f'{ph["name"]}: {cc.time_words(ph["start"])} to '
                                 f'{cc.time_words(ph["end"])}')
    if tl:
        vmax = max([q['v'] for q in tl['points']] or [0]) * 1.12 or 1
        win = tl.get('windows') or []
        _xy(tl['points'], lambda q: q['t'], lambda q: q['v'])
        out['timeline'] = chart_complete(
            tl, f'along-{k}-timeline', 'along_coil', 'time',
            _ax('time from the start of threading', 's', lo=0, hi=tl['total_s']),
            _ax('exit speed', 'm/s', lo=0, hi=vmax),
            [_ser('speed', 'exit speed', {'id': 'speed', 'shape': 'circle', 'fill': 'solid',
                                          'dash': 'solid', 'colour': 'ac-line'}, None,
                  points_from=['points'])],
            description=f'{tl["title"]}. {tl["how_to_read"]}',
            text_alternative=text_alt('Exit speed at each phase boundary:'),
            zoom_presets=[{'id': w, 'from': a, 'to': b, 'label': f'{lab}, magnified: {ww}'}
                          for (a, b), w, lab, ww in zip(win, ('start', 'end'), ('Start', 'End'),
                                                        tl.get('window_words') or [])],
            zoom_hint=' '.join(f'{lab}: {ww}.' for lab, ww in zip(
                ('Start', 'End'), tl.get('window_words') or [])),
            pass_id=pid)
    crowns = []
    for e in charts.get('crown') or []:
        cid = f'along-{k}-crown-{e["end"]}'
        if not e.get('formed'):
            crowns.append(chart_complete(
                e, cid, 'along_coil', 'time', None, None, [],
                description=clean(f'{breport._cap(e["end_words"])}: not formed, not drawn: '
                                  f'{e["reason"]}.'), pass_id=pid, drawn=False))
            continue
        series = []
        for i, lv in enumerate(e['levels']):
            _xy(lv['points'], lambda q: q['t'],
                lambda q: q['v'] / 1e3 if q['v'] is not None else None)
            series.append(_ser(lv['id'], f'bending for a flat strip, {lv["name"]}',
                               dict(AC_MARKS[i % 2], id=lv['id'], fill='solid'), None,
                               points_from=['levels', i, 'points'], end_label=lv['name']))
        _xy(e['crown_points'], lambda q: q['t'], lambda q: q['v'] * 1e6)
        _xy(e['crown_line'], lambda q: q['t'], lambda q: q['v'] * 1e6)
        cv = [q['y'] for q in e['crown_line']]
        series.append(_ser('crown', 'roll crown', {'id': 'crown', 'shape': 'circle',
                                                   'fill': 'solid', 'dash': 'solid',
                                                   'colour': 'free'}, None,
                           points_from=['crown_points'], line_from={'points': ['crown_line']},
                           y_axis='y2', end_label='roll crown'))
        refs = [{'id': f'bender_{r["which"]}', 'value': r['kn'], 'colour': 'ink',
                 'dash': 'dashed', 'label': f'{r["which"]} end of the bender range, '
                                            f'{js_sig(r["kn"], 3)} kN',
                 'tip': f'{r["which"]} end of the bender range, {js_sig(r["kn"], 3)} kN'}
                for r in e['range_drawn']]
        times = sorted({q['t'] for lv in e['levels'] for q in lv['points'] if q['v'] is not None})
        wins = crowd_windows(times, e['t_end'] or 1)
        presets = [{'id': w, 'from': r6(a), 'to': r6(b),
                    'label': f'{"Start" if w == "start" else "End"}, magnified: '
                             f'{breport._ac_t(a)} to {breport._ac_t(b)} s'} for a, b, w in wins]
        crowns.append(chart_complete(
            e, cid, 'along_coil', 'time',
            _ax('time from the start of threading', 's', lo=0, hi=e['t_end'] or 1),
            _ax('bending for a flat strip', 'kN per chock', lo=e['span_kn'][0],
                hi=e['span_kn'][1]),
            series, refs,
            description=clean(f'{AC_CHART_TITLES["crown"]}, {e["end_words"]}. '
                              f'{AC_CHART_HOW["crown"]}'),
            text_alternative=text_alt(f'{breport._cap(e["end_words"])}: the bending for a flat '
                                      'strip and the roll crown at each time:',
                                      e['range_stated']),
            y2_axis=_ax('roll crown', 'µm', lo=min(cv + [0]), hi=max(cv + [0]) * 1.1 or 1),
            zoom_presets=presets,
            zoom_hint=' '.join(f'{x["label"].split(",")[0]}: {x["label"].split(": ", 1)[1]}.'
                               for x in presets),
            pass_id=pid, drawn=True))
    out['crown'] = crowns
    tails = []
    for e in charts.get('tail') or []:
        cid = f'along-{k}-tail-{e["end"]}'
        if not e.get('formed'):
            tails.append(chart_complete(
                e, cid, 'along_coil', 'value', None, None, [],
                description=clean(f'{breport._cap(e["end_words"])}: not drawn, {e["reason"]}.'),
                pass_id=pid, drawn=False))
            continue
        series = []
        for i, r in enumerate(e['responses']):
            m = dict(AC_MARKS[i % 2], id=r['id'], fill='solid', dash='solid')
            _xy(r['points'], lambda q: 100 * q['f'], lambda q: 100 * q['v'])
            series.append(_ser(r['id'], f're-solved, {r["name"]}', m, None,
                               points_from=['responses', i, 'points'], end_label=r['name']))
            if r['linear']:
                _xy(r['linear'], lambda q: 100 * q['f'], lambda q: 100 * q['v'])
                series.append(_ser(r['id'] + '-linear', 'the gauge budget\'s linear estimate, '
                                   + r['name'], dict(m, id=r['id'] + '-linear', dash='dotted'),
                                   [], line_from={'points': ['responses', i, 'linear']},
                                   toggle_with=r['id']))
        refs = ([{'id': 'tolerance', 'value': 100 * e['tolerance_fraction'], 'colour': 'out',
                  'dash': 'dashed', 'label': e['tolerance_words'], 'tip': e['tolerance_words']}]
                if e.get('tolerance_fraction') else [])
        tails.append(chart_complete(
            e, cid, 'along_coil', 'value',
            _ax('entry tension, % of its run value', '%', lo=0, hi=100),
            _ax('exit gauge change, % (thicker above 0)', '%'), series, refs,
            description=clean(f'{AC_CHART_TITLES["tail"]}, {e["end_words"]}. '
                              f'{AC_CHART_HOW["tail"]}'),
            text_alternative=text_alt(f'{breport._cap(e["end_words"])}: the exit gauge change '
                                      'at each entry tension:'),
            key_notes=([{'id': 'linear', 'words': 'dotted: the gauge budget\'s linear estimate, '
                         'in the colour of its response',
                         'mark': {'shape': 'line', 'dash': 'dotted', 'colour': 'soft'}}]
                       if any(r['linear'] for r in e['responses']) else [])
            + ([{'id': 'tolerance', 'words': 'the product\'s thickness tolerance',
                 'mark': {'shape': 'line', 'dash': 'dashed', 'colour': 'out'}}]
               if e.get('tolerance_fraction') else []),
            pass_id=pid, drawn=True))
    out['tail'] = tails
    return out


def _table_ids(blocks, prefix):
    """The tables of a pass's detail blocks with ids unique in the result."""
    for b in blocks:
        t = b.get('table')
        if isinstance(t, dict) and 'id' in t:
            t['id'] = prefix + t['id']
            if t.get('chart_points'):
                cp = t['chart_points']
                if 'chart_id' in cp:
                    cp['chart_id'] = prefix + cp['chart_id']
                if 'chart_ids' in cp:          # SPEC28 package 10: a table of several ends
                    cp['chart_ids'] = {e: prefix + c for e, c in cp['chart_ids'].items()}
    return blocks


AC_LINE_DETAILS = {'timeline': lambda p: _ac_timeline_details(p.get('timeline') or {}),
                   'speed_states': lambda p: _ac_states_details(p.get('speed_states') or {}),
                   'reels': lambda p: _ac_reels_details(p.get('reels') or {}),
                   'main_drive': lambda p: _ac_main_details(p.get('reels') or {}),
                   'crown': lambda p: _ac_crown_details(p.get('crown') or {}),
                   'tail': lambda p: _ac_tail_details(p.get('tail') or {})}
AC_LINE_SENTENCES = {'timeline': 'timeline', 'speed_states': 'speed_states', 'crown': 'crown',
                     'tail': 'tail', 'reels': None, 'main_drive': None}


def _ac_entered_law(result):
    t = (result.get('inputs') or {}).get('tribology') or {}
    law = t.get('speed_law')
    if not isinstance(law, dict) or not law.get('form'):
        return None
    if law['form'] == 'plateau_exponential':
        coeff = (f'the excess over the plateau fades over {scheck._g(law["e_folding_speed_m_s"])} '
                 f'm/s, {scheck._g(law["standstill_excess"])} above the plateau at standstill')
    else:
        coeff = (f'exponent {scheck._g(law["exponent"])}' + (
            f', from {scheck._g(law["valid_from_m_s"])} m/s' if law.get('valid_from_m_s')
            else ''))
    return clean(f'Friction from the law you entered: {SPEED_LAW_WORDS[law["form"]].lower()}, '
                 f'{coeff}; where it comes from: {law.get("provenance") or ""}. It is your '
                 'statement about the mill, not checked by the tool; a mill can lie outside '
                 'every end, this one included.')


# SPEC30 package 11: the coil run's new inputs on the along-coil lines: the start after a stop
# (the crown line), the packing (the timeline line) and the rolls the strip turns (a line of its
# own after the reels). Words from the block's own numbers.
PACKING_SOURCE_WORDS = {'weighed_coil': 'from the weighed coil',
                        'packing_factor': 'as you entered it',
                        'lap_gap_m': 'from the gap between the laps'}
IDLE_TITLE = 'The rolls the strip turns'
_PACKING_FORMULA = re.compile(r'm / \(rho pi \(R\^2 - r\^2\) b\) of the coil you weighed')
RAMP_WORDS = {'ramp_up': 'while speeding up', 'deceleration': 'while slowing down'}


def packing_words(timeline, inputs):
    """'coil packed at 98 % of solid (from the weighed coil)', or '' without packing."""
    pk = ((timeline or {}).get('coil') or {}).get('packing')
    if not isinstance(pk, dict) or not _isnum(pk.get('entry')):
        return ''
    ent = (((inputs or {}).get('setup_check') or {}).get('along_coil') or {}).get('packing') or {}
    form = next((k for k in ccourse.PACKING_FORMS if ent.get(k) is not None), None)
    src = f' ({PACKING_SOURCE_WORDS[form]})' if form else ''
    a, b = f'{pk["entry"] * 100:.0f}', f'{pk.get("exit", pk["entry"]) * 100:.0f}'
    return (f'coil packed at {a} % of solid{src}' if a == b else
            f'coil packed at {a} % (entry) and {b} % (exit) of solid{src}')


def stop_words(crown):
    """'after a stop of 60 min with the sprays off', or '' for another roll start."""
    stand = (crown or {}).get('standstill')
    if (crown or {}).get('roll_start') != 'after_standstill' or not isinstance(stand, dict):
        return ''
    return (f'after a stop of {scheck._g(stand["duration_s"] / 60.0)} min with the sprays '
            f'{stand.get("coolant")}')


def _idle_largest(ir):
    """(ramp, side, record) of the largest difference at the roll gap, the speeding up first
    on a tie; None without one."""
    best = None
    for ph in ('ramp_up', 'deceleration'):
        for side, g in ((ir.get('ramps') or {}).get(ph) or {}).items():
            if _isnum(g.get('difference_n')) and (best is None or abs(g['difference_n'])
                                                   > abs(best[2]['difference_n'])):
                best = (ph, side, g)
    return best


def idle_fact(ir):
    """The rolls the strip turns in one fact: the largest difference at the roll gap ('41 N
    less tension at the roll gap while speeding up (4.52 % of the set tension)')."""
    best = _idle_largest(ir)
    if best is None:
        return ''
    ph, side, g = best
    d = g['difference_n']
    return (f'{scheck._g(abs(d))} N {"more" if d > 0 else "less"} tension at the roll gap '
            f'{RAMP_WORDS.get(ph, "in a ramp")}'
            + (f' ({scheck.q(abs(g["share_of_set_tension"]), "fraction")} of the set tension)'
               if _isnum(g.get('share_of_set_tension')) else ''))


def _ac_spec30_lines(lines, p, result, kinds):
    for ln in lines:
        if ln['id'] == 'timeline':
            w = packing_words(p.get('timeline'), result.get('inputs'))
            if w:
                ln['fact'] = clean(f'{ln["fact"]}; {w}' if ln['fact'] else w[:1].upper() + w[1:])
        if ln['id'] == 'crown':
            w = stop_words(p.get('crown'))
            if w:
                f_ = ln['fact']
                ln['fact'] = clean(w[:1].upper() + w[1:] + (': ' + f_[:1].lower() + f_[1:]
                                                            if f_ else ''))
    ir = (p.get('reels') or {}).get('idle_rolls') if isinstance(p.get('reels'), dict) else None
    if not isinstance(ir, dict) or ir.get('status') != 'COMPUTED':
        return
    fact, lead = idle_fact(ir), ''
    sents, needs = _ac_texts(ir.get('sentences'))
    big = _idle_largest(ir)
    if big is not None:            # its whole sentence opens with the row (C1), said once
        start = f'{RAMP_WORDS.get(big[0], "")[:1].upper()}{RAMP_WORDS.get(big[0], "")[1:]}, ' \
                f'the {big[1]} strip'
        lead = next((x for x in sents if x.startswith(start)), '')
        sents = [x for x in sents if x != lead]
    rows = [[r['name'], IDLE_SIDE_WORDS.get(r['side'], r['side']).split(' (')[0],
             _cell(scheck.q(r['diameter_m'], 'm'), r['diameter_m'], 'm'),
             _cell(f'{scheck._g(r["inertia_used_kg_m2"])} kg·m²', r['inertia_used_kg_m2'],
                   'kg m2'), clean(r.get('inertia_from') or '')]
            for r in ir.get('rolls') or []]
    at = next((i + 1 for i, ln in enumerate(lines) if ln['id'] == 'reels'), len(lines))
    kinds.add('computed')
    lines.insert(at, {'id': 'idle_rolls', 'title': IDLE_TITLE, 'kind': 'computed',
                      'words': breport.AC_KINDS['computed'],
                      'text': lead or (fact[:1].upper() + fact[1:] + '.' if fact else ''),
                      'fact': fact if lead else '', 'needs': needs, 'sentences': sents,
                      'blocks': [{'title': 'The rolls you entered', 'table': _ac_rows(
                          ('Roll', 'Side', 'Diameter', 'Inertia used', 'Taken as'), rows,
                          f'idle-rolls-{pass_id(p.get("label")) or "pass"}',
                          (('roll', None), ('side', None), ('diameter', 'm'),
                           ('inertia', 'kg m2'), ('basis', None)),
                          [str(i) for i in range(len(rows))])}]})


def along_coil_view(result):
    """The card "Along the coil" (SPEC25 package 9) of a set-up result: the statement, per pass
    the six lines of the report (word, mark and colour from one kind; each with its details),
    the three charts from the result rows, the friction-ends box with the steel sentence, the
    out-of-scope statement. ``available`` False when the result has no block."""
    sc_ = result.get('setup_check') if isinstance(result, dict) else None
    ac = sc_.get('along_coil') if isinstance(sc_, dict) else None
    if not isinstance(ac, dict) or ac.get('not_supplied'):
        return {'available': False, 'reason': 'not asked'}
    bad = breport._bad(ac)
    if bad:
        return {'available': True, 'failed': True, 'statement': breport.AC_STATEMENT,
                'reason': ac_plain(words(bad))[0], 'passes': [],
                'out_of_scope': [ac_plain(t)[0] for t in ac.get('out_of_scope') or []]}
    passes, kinds, ends_shown, end_ids = [], set(), False, []
    for lab, p in (ac.get('passes') or {}).items():
        lines = []
        for key, kind, text in breport.ac_takeaways(p):
            kinds.add(kind)
            t, needs = ac_plain(text)
            part = p.get(AC_LINE_SENTENCES[key]) if AC_LINE_SENTENCES.get(key) else None
            sents, n2 = _ac_texts((part or {}).get('sentences') if isinstance(part, dict)
                                  else [])
            needs += [x for x in n2 if x['question'] not in [y['question'] for y in needs]]
            part_ = ((p.get('reels') or {}).get('main_drive') if key == 'main_drive'
                     else p.get(key))
            lines.append({'id': key, 'title': breport.AC_TITLES[key], 'kind': kind,
                          'words': breport.AC_KINDS[kind], 'text': breport._cap(t),
                          'fact': ac_fact(key, kind, part_ if isinstance(part_, dict) else {}),
                          'needs': needs, 'sentences': sents,
                          'blocks': _table_ids(AC_LINE_DETAILS[key](p),
                                               f'along-{len(passes)}-')})
        _ac_spec30_lines(lines, p, result, kinds)          # SPEC30 package 11
        st = p.get('speed_states') or {}
        if st.get('status') == 'COMPUTED':
            ends_shown = True
            end_ids += [e for e in st.get('ends') or [] if e not in end_ids]
        tl = p.get('timeline') or {}
        passes.append({'label': lab, 'pass_name': p.get('pass_name') or lab,
                       'short': _short(lab), 'pass_id': pass_id(lab), 'lines': lines,
                       'charts': ac_chart_descriptions(
                           {'timeline': ac_timeline_chart(tl),
                            'crown': ac_crown_charts(p.get('crown') or {}, tl)
                            if isinstance(p.get('crown'), dict) else [],
                            'tail': ac_tail_charts(p.get('tail') or {})
                            if isinstance(p.get('tail'), dict) else []},
                           len(passes), pass_id(lab))})
    ends = ''
    if ends_shown:
        ends = ac_plain(f'{breport.AC_ENDS_NOTE} {bbench.steel_law_sentence()}')[0]
    inputs = []
    for x in ac.get('inputs_used') or []:
        v = x.get('value')
        val = (f'{scheck._g(v)} {x.get("unit") or ""}'.strip()
               if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v))
        src = x.get('source') or ''
        src = 'entered' if src == 'entered' else ac_plain(f'from {src}')[0]
        inputs.append(clean(f'{breport._cap(x.get("name") or "")}: {val} ({src})'))
    lims, _ = _ac_texts(ac.get('limitations'))
    lims = [_PACKING_FORMULA.sub('the weight of the coil you weighed over that of a solid coil',
                                 x) for x in lims]
    out = {'available': True, 'failed': False, 'statement': breport.AC_STATEMENT,
           'ramp_sentence': clean(ac.get('ramp_sentence') or ''),
           'passes': passes, 'ends_note': ends, 'entered_law': _ac_entered_law(result),
           'ends_heading': ends_heading(end_ids),
           'legend': [{'kind': k, 'words': breport.AC_KIND_LEGEND[k]}
                      for k in breport.AC_KIND_LEGEND if k in kinds],
           'chart_titles': dict(AC_CHART_TITLES), 'how_to_read': dict(AC_CHART_HOW),
           'inputs': inputs, 'limitations': lims,
           'film': ac_plain(ac.get('bearing_film_sentence') or '')[0],
           'out_of_scope': [ac_plain(t)[0] for t in ac.get('out_of_scope') or []]}
    # issue 95 rank 7 (added key): the strip outside the tolerance at head and tail
    out['off_gauge'] = off_gauge_view(sc_)
    out['recipe_states'] = recipe_states_view(result)        # SPEC27 package 7: its first fold
    w = recipe_waits_line(result) if out['recipe_states'].get('available') else ''
    if w:                                     # SPEC30 package 11 (only with waits entered)
        out['recipe_states']['waits_line'] = w
    json.dumps(out, allow_nan=False)
    return out


# ----------------------------------------------------------------------------- the recipe
# SPEC27 package 7: the card "The proposed passes" and the fold "The recipe, state by state" of
# "Along the coil". Words, order and marks are the report's recipe part (package 6: its helpers
# are called here); every number and every chart point is read from the result (L17).
RECIPE_CARD_TITLE = 'The proposed passes'
RECIPE_STATES_TITLE = 'The recipe, state by state'
RECIPE_HOW_TO_READ = ('Each step is one pass; the label says what ended it. Within the limits '
                      'the tool knows of, not a set-up for a mill.')
RECIPE_STATES_HOW = ('Rows: the settings and values that recur from state to state; columns: '
                     'the states of the coil, threading to the heel. A grey cell: the tool has no '
                     'model of it (the reason is in its tooltip). "Not applicable": the setting '
                     'does not belong to that state; a blank cell: the record gives no value of '
                     'it there. Where you entered your recipe values, yours stand beside the '
                     'tool\'s with a mark: inside or outside the window the tool computes, or '
                     'set beside its value with no window. A comparison, not a verdict.')
RECIPE_TIER_WORDS = {'roll_gap': 'the roll-gap models give a state',
                     'entered_mill_limits': 'your mill\'s limits',
                     'published_product_limit': 'the product\'s published limits',
                     'model_range': 'the roll-gap model\'s range',
                     'herringbone_band': 'the herringbone band'}
RECIPE_SEARCH_WORDS = {
    'PROPOSED': 'proposed',
    'NOT_FOUND_ON_THE_GRID': 'No route within the limits that stop a pass was found on the '
                             'grid of gauges the tool searches, even on a grid twice as fine.',
    'NO_PASS_FROM_THE_STOCK': 'No pass from the stock gauge stays within the limits that stop a '
                              'pass.',
    'NOT_PROPOSED_NEEDS_INPUT': 'No passes were proposed: the tool needs more inputs.'}
RECIPE_WINDOW_WORDS = {'NO_LIMIT_UP_TO_THE_END_OF_THE_RANGE': 'no limit up to the end of the '
                                                              'speeds searched',
                       'NONE_WITHIN': 'no speed within the limits',
                       'NOT_FORMED_LAW_REFUSED': 'not formed: the roll-gap model refuses the '
                                                 'friction there'}
RECIPE_CELL_KIND = dict(breport.RC_CELL_KIND, NO_MODEL='no_model')
# a recipe input named in a sentence (the case key), as the page says it
_RC_KEY_WORDS = (
    (r'\s*\(setup_check\.recipe\.mode "check_entered"\)', ''),
    (r'setup_check\.recipe\.mode "check_entered"', 'the choice "Use my passes"'),
    (r'; the app offers it\.', '.'),
    (r'\s*\(setup_check\.recipe\.roll_starts "both"\)', ' (both roll starts, in a case file)'),
    (r'setup_check\.recipe\.roll_starts "both"', 'both roll starts (in a case file)'),
    (r'\s*\(setup_check\.recipe\.states_for\)', ''),
    (r'\(setup_check\.recipe\.stop_time_s,', '(the stop time, in a case file:'),
    (r'setup_check\.recipe\.stop_time_s', 'the stop time (in a case file)'),
    (r'\s*\(setup_check\.recipe\.plant\)', ' ("Your recipe values" in Your mill)'),
    (r'setup_check\.recipe\.friction_levels', 'friction levels (in a case file)'),
    (r'the oil inputs \(tribology\)', 'the rolling-oil inputs ("Rolling oil" in Your mill)'),
    (r'setup_check\.recipe\.final_thickness_m', 'the question "Product gauge"'),
    (r'setup_check\.recipe\.stock_thickness_m', 'the question "Stock gauge"'),
    (r'setup_check\.recipe\.transfer_thickness_m', 'the question "Transfer gauges, if your mill '
                                                   'has one"'),
    (r'\s*\[(?:D|TR|derived)[^\[\]]*\]', ''),
    (r'\s*\((?:P\d+R?|P\d+ \d)[^()]*\)', ''),
    # read as a verdict out of context ("pass the ..."): the same sentence, said another way
    (r'On every proposed pass the set-up check', 'On every proposed pass, the set-up check'),
    (r'slowing down passes the speed-up states', 'slowing down goes through the speed-up states'),
    (r'reduction rule \(at most (0\.\d+)\)',
     lambda m: f'reduction rule (at most {float(m.group(1)) * 100:g} %)'),
    (r'\s*\([^()]*SPEC\d+[^()]*\)', ''),
    (r'Al-Mg', 'aluminium-magnesium'))
RECIPE_NEED_KEYS = {'setup_check.recipe.stock_thickness_m': 'recipe_stock',
                    'setup_check.recipe.final_thickness_m': 'recipe_product_gauge',
                    'setup_check.recipe.transfer_thickness_m': 'recipe_transfer',
                    'schedule': 'route'}


def rc_plain(text):
    """A recipe sentence for the page: the recipe's own case keys in the app's words, then the
    along-coil rules (every other key the question that asks it), source tags left out."""
    if not isinstance(text, str):
        return text
    for a, b in _RC_KEY_WORDS:
        text = re.sub(a, b, text)
    return ac_plain(text)[0]


def _rc_block(result):
    sc_ = result.get('setup_check') if isinstance(result, dict) else None
    rc = sc_.get('recipe') if isinstance(sc_, dict) else None
    return rc if isinstance(rc, dict) and not rc.get('not_supplied') else None


def _rc_pct(f):
    return f'{_fixed(f * 100, 3)} %'


def _mpm(v):
    return f'{_fixed(v * 60, 3)} m/min'


def _rc_bind_short(rb):
    """What ended a pass's reduction, in a few words (the chart's step label)."""
    rb = rb or {}
    if rb.get('status') == 'AT_THE_REDUCTION_RULE' or rb.get('by') == 'rule':
        return f'the reduction rule (at most {_rc_pct(rb["value"])})' if _isnum(rb.get('value')) \
            else 'the reduction rule'
    w = rc_plain(rb.get('what') or '')
    w = re.sub(r',\s*(?:published|entered)\)', ')', w)
    return w or 'not known'


def _rc_gauges_of(row_cells):
    c = next((x for x in row_cells if x.get('quantity_id') == 'gauges'), None)
    v = (c or {}).get('value')
    if isinstance(v, dict) and _isnum(v.get('entry_thickness_m')) and \
            _isnum(v.get('exit_thickness_m')):
        return v['entry_thickness_m'], v['exit_thickness_m']
    return None


def _rc_needs(rc):
    """The inputs a proposal still needs, each with the question that gives it (where the app
    asks it)."""
    out = []
    for item in rc.get('missing') or (rc.get('search') or {}).get('missing') or []:
        words_, key = (item[0], item[1]) if isinstance(item, (list, tuple)) else \
            (item.get('words') or item.get('what'), item.get('key'))
        qid = RECIPE_NEED_KEYS.get(key)
        q = RECIPE_QUESTION_BY_ID.get(qid) or QUESTION_BY_ID.get(qid) if qid else None
        if q is None and key:
            q = _ac_question(key)
        out.append({'text': rc_plain(words_ or ''),
                    'question': q.id if q is not None else None,
                    'wording': (RECIPE_ROUTE_WORDING if q is not None and q.id == 'route'
                                else q.wording if q is not None else None),
                    'step': q.step if q is not None else None})
    return out


def recipe_chart(result):
    """The chart of the card: the gauge against pass number, the proposal from the recipe's run
    rows (the proposed passes the set-up check checked) and your passes from the entered route
    the search set beside it; every point a value of a result row (L17)."""
    rc = _rc_block(result) or {}
    search = rc.get('search') or {}
    by_pass = {p.get('pass'): p for p in search.get('passes') or []}
    prop = []
    for i, p in enumerate([p for p in rc.get('passes') or [] if p.get('proposed')], start=1):
        g = _rc_gauges_of(p.get('rows') or [])
        if g is None:
            continue
        if not prop:
            prop.append({'pass': 0, 'gauge_m': g[0], 'label': 'stock', 'tip': f'Stock: '
                         f'{_um_words(g[0] * 1e6)} µm'})
        sp = by_pass.get(i) or {}
        red = next((c.get('value') for c in p.get('rows') or []
                    if c.get('quantity_id') == 'reduction'), None)
        rb = sp.get('reduction_binds') or {}
        ended = _rc_bind_short(rb)
        tip = (f'Pass {i}: {gauge_words(g[0], g[1])}'
               + (f', {_rc_pct(red)} reduction' if _isnum(red) else '')
               + (f'. Up to {_rc_pct(rb["value"])} was within the limits that stop a pass; '
                  f'{ended} ends it' if _isnum(rb.get('value')) else '') + '.')
        prop.append({'pass': i, 'gauge_m': g[1], 'reduction': red,
                     'pass_id': pass_id(p.get('label')),
                     'label': re.sub(r'^the ', '', ended),
                     'tip': clean(tip), 'name': gauge_words(g[0], g[1]) + ' (proposed)'})
    sched = {r.get('label'): r for r in (result.get('inputs') or {}).get('schedule') or []}
    plant = []
    for i, e in enumerate(search.get('entered_route') or [], start=1):
        r = sched.get(e.get('label'))
        if r is None:
            continue
        if not plant:
            plant.append({'pass': 0, 'gauge_m': r['entry_thickness_m'], 'label': 'stock',
                          'tip': f'Your stock: {_um_words(r["entry_thickness_m"] * 1e6)} µm'})
        red = e.get('reduction')
        tip = (f'Your pass {i}: {gauge_words(r["entry_thickness_m"], r["exit_thickness_m"])}'
               + (f', {_rc_pct(red)} reduction' if _isnum(red) else '')
               + ('; within the limits that stop a pass' if e.get('within_blocking_tiers')
                  else '; outside a limit that stops a pass at the search\'s level'
                  if e.get('within_blocking_tiers') is False else '') + '.')
        plant.append({'pass': i, 'gauge_m': r['exit_thickness_m'], 'reduction': red,
                      'pass_id': pass_id(e.get('label')),
                      'label': '', 'tip': clean(tip),
                      'name': gauge_words(r['entry_thickness_m'], r['exit_thickness_m'])})
    return {'proposal': prop, 'plant': plant, 'x_label': 'Pass', 'y_label': 'Gauge (µm)',
            'proposal_name': f'Proposed, {len(prop) - 1} pass{"es" if len(prop) != 2 else ""}'
            if prop else '',
            'plant_name': f'Your {len(plant) - 1} pass{"es" if len(plant) != 2 else ""}' if plant else ''}


def _rc_sentence(rc):
    """One sentence: the count and what bound it."""
    search = rc.get('search') or {}
    passes = search.get('passes') or []
    g = search.get('gauges_m') or []
    if search.get('status') != 'PROPOSED' or not passes or len(g) < 2:
        return ''
    groups = []
    for p in passes:
        w = _rc_bind_short(p.get('reduction_binds'))
        if groups and groups[-1][0] == w:
            groups[-1][1].append(p['pass'])
        else:
            groups.append((w, [p['pass']]))
    def which(ns):
        return (f'pass {ns[0]}' if len(ns) == 1 else f'passes {ns[0]} and {ns[1]}'
                if len(ns) == 2 else f'passes {ns[0]} to {ns[-1]}')
    bound = ', '.join(f'{w} on {which(ns)}' for w, ns in groups)
    n = len(passes)
    return (f'The tool proposes {n} pass{"es" if n != 1 else ""} from {_um_words(g[0] * 1e6)} µm '
            f'to {_um_words(g[-1] * 1e6)} µm, the fewest within the limits that stop a pass; '
            f'what binds (stops a pass going further): {bound}.')


def _rc_windows(search):
    rows = []
    for p in search.get('passes') or []:
        win = ((p.get('exit_speed') or {}).get('window') or {})
        ends = win.get('ends') or {}
        for e in win.get('end_order') or list(ends):
            x = ends.get(e) or {}
            end = breport.RC_END_SHORT.get(e, e.replace('_', ' '))
            st = x.get('status')
            if st == 'FOUND' and _isnum(x.get('lowest_m_s')) and _isnum(x.get('highest_m_s')):
                w = (f'{_mpm(x["lowest_m_s"])} to {_mpm(x["highest_m_s"])}'
                     + (f'; the top is set by {rc_plain(x["above_ends"])}'
                        if x.get('above_ends') else ''))
            else:
                w = RECIPE_WINDOW_WORDS.get(st, 'not formed')
            rows.append([f'Pass {p["pass"]}', f'friction {end}', clean(w)])
    return {'head': ['Pass', 'Friction end', 'Exit speeds within the limits'], 'rows': rows}


def _proposed_ids(rc):
    """{search pass number: pass id} of the proposed passes."""
    return {i: pass_id(p.get('label')) for i, p in enumerate(
        [p for p in rc.get('passes') or [] if p.get('proposed')], start=1)}


def _rc_binds_rows(search, ids=None):
    rows, items = [], []
    for p in search.get('passes') or []:
        rb = p.get('reduction_binds') or {}
        # T7 of package 9 (sort, CSV): the pass, its gauges, its reduction and the reduction
        # that ends it (the binding margin's limit)
        items.append(r6({k: v for k, v in {
            'id': str(p.get('pass')), 'pass_id': (ids or {}).get(p.get('pass')),
            'entry_thickness_m': p.get('entry_thickness_m'),
            'exit_thickness_m': p.get('exit_thickness_m'),
            'reduction': p.get('reduction') if _isnum(p.get('reduction')) else None,
            'reduction_limit': rb.get('value') if _isnum(rb.get('value')) else None}.items()
            if v is not None}))
        sp = p.get('exit_speed') or {}
        rows.append([f'Pass {p["pass"]}',
                     gauge_words(p.get('entry_thickness_m'), p.get('exit_thickness_m')) or '',
                     _rc_pct(p['reduction']) if _isnum(p.get('reduction')) else '',
                     rc_plain((p.get('reduction_binds') or {}).get('words') or ''),
                     rc_plain(((sp.get('binds') or {}).get('what')) or ''),
                     rc_plain('; '.join(f'{s}: {(p.get(k) or {}).get("binds", {}).get("what")}'
                                        for s, k in (('entry', 'entry_tension'),
                                                     ('exit', 'exit_tension'))
                                        if ((p.get(k) or {}).get('binds') or {}).get('what'))),
                     rc_plain('; '.join(p.get('marks_outside') or []))])
    return {'head': ['Pass', 'Gauges', 'Reduction', 'What ends a larger reduction',
                     'Speed from', 'Tensions from', 'Marks (they do not stop a pass)'],
            'rows': rows, 'id': 'recipe-binds', 'items': items}


def _rc_tiers_rows(search):
    rows = []
    for t in search.get('counts_by_tiers') or []:
        blk = [RECIPE_TIER_WORDS.get(x, x.replace('_', ' ')) for x in t.get('blocking') or []]
        who = ', '.join(blk[:-1]) + (' and ' if len(blk) > 1 else '') + (blk[-1] if blk else '')
        n = t.get('passes')
        close = t.get('smallest_margin_check') or {}
        rows.append([breport._rc_cap(who) + ' stop a pass',
                     (f'{n} pass{"es" if n != 1 else ""}' if _isnum(n) else
                      RECIPE_SEARCH_WORDS.get(t.get('status'), 'none found')),
                     (f'{t.get("grid_steps")} gauge steps'
                      + (' (twice as fine, as the first grid found none)'
                         if t.get('retried_from_steps') else '')),
                     rc_plain(f'pass {t["smallest_margin_pass"]}, {close.get("limit_words")}')
                     if close.get('limit_words') and t.get('smallest_margin_pass') else ''])
    return {'head': ['Limits that stop a pass', 'Fewest passes', 'Grid', 'Closest to a limit'],
            'rows': rows}


def _rc_friction(search):
    f = search.get('friction_levels') or {}
    if f.get('not_supplied') or f.get('status') == 'NOT_SUPPLIED':
        return ('Not run: one friction for every pass, as you entered it for the pass under '
                'study. Other friction levels can be asked for in a case file; each level is '
                'one more search.')
    out = []
    for lv in f.get('levels') or []:
        n = lv.get('passes')
        out.append(f'friction {_fixed(lv["friction"], 3)}: '
                   + (f'{n} pass{"es" if n != 1 else ""}' if _isnum(n) else
                      RECIPE_SEARCH_WORDS.get(lv.get('status'), 'none found').rstrip('.').lower()))
    return rc_plain('Friction levels: ' + '; '.join(out) + '.') if out else ''


RECIPE_LINE_MARKS = (('proposal', 'circle', 'solid', 'more'),
                     ('plant', 'square', 'dashed', 'less'))


def recipe_chart_description(c):
    """SPEC28 package 8: the proposed-passes chart (``recipe_chart``) with its description: the
    gauge (µm, log scale) against the pass number, the proposal and your passes as step lines
    with their end labels, each step's mark with today's tip (``06e_recipe.js``)."""
    lines = [('proposal', c['proposal'], c['proposal_name'])]
    if len(c.get('plant') or []) > 1:
        lines.append(('plant', c['plant'], c['plant_name']))
    marks = {m[0]: {'id': m[0], 'shape': m[1], 'fill': 'solid', 'dash': m[2], 'colour': m[3]}
             for m in RECIPE_LINE_MARKS}
    series = [_ser(sid, name, marks[sid], [
        _pt(q['pass'], q['gauge_m'] * 1e6, q['tip'], q.get('pass_id'),
            step_label=q.get('label') or None) for q in pts], step='end', end_label=name)
        for sid, pts, name in lines if pts]
    ys = [q['y'] for s_ in series for q in s_['points']]
    n = max([q['x'] for s_ in series for q in s_['points']] or [0])
    return chart_complete(
        c, 'recipe', 'recipe', 'pass',
        _ax(c['x_label'] + ' (0: the stock)', None, lo=0, hi=n + 0.6),
        _ax(c['y_label'], 'µm', log=True, lo=min(ys) / 1.25 if ys else None,
            hi=max(ys) * 1.25 if ys else None),
        series, description=RECIPE_HOW_TO_READ,
        text_alternative=text_alt('The gauge after each pass:'))


# SPEC29 package 18: the doubled pass after the proposal, and the pinhole lines of the recipe
RECIPE_DOUBLED_TITLE = 'After the proposal: the doubled pass, an estimate'
REDUCTION_RULE_WORDS = ('the tool\'s rule of 50 % reduction for the doubled pass (at most 50 % for '
                        'a hard doubled pass, from a patent excerpt)')
PINHOLE_CONTEXT_TITLE = 'Context, not used by the rule'


def recipe_doubled_row(rc):
    """The row of the doubled pass after the proposal (``record.doubled_pass_row`` and the
    block's ``doubled_pass``, SPEC29 package 12): its gauges per sheet and as one strip, the
    estimated force and slip, each named an estimate, and where the gauge before doubling comes
    from, naming the reduction used (the tool's 50 % rule or the value entered). None
    without a doubled pass."""
    if not isinstance(rc, dict):
        return None
    dp = rc.get('doubled_pass') or (rc.get('search') or {}).get('doubled_pass')
    if not isinstance(dp, dict):
        return None
    rec = rc.get('record') if isinstance(rc.get('record'), dict) else {}
    row = rec.get('doubled_pass_row') if isinstance(rec.get('doubled_pass_row'), dict) else None
    e = dp.get('estimate') if isinstance(dp.get('estimate'), dict) else {}
    src = row or e
    h0 = src.get('gauge_per_sheet_entry_m') or dp.get('entry_thickness_m')
    h1 = src.get('gauge_per_sheet_exit_m') or dp.get('exit_thickness_m')
    s0, s1 = src.get('strip_entry_thickness_m'), src.get('strip_exit_thickness_m')
    fpw = src.get('force_per_width_n_m')
    slip = src.get('forward_slip_fraction')
    red, red_from = dp.get('doubled_reduction'), dp.get('doubled_reduction_from') or ''
    if _isnum(red):
        how = (f'the value you entered, {_pct(red)} %' if red_from.startswith('entered')
               else REDUCTION_RULE_WORDS)
        before = (f'The gauge before doubling, {_um_q(h0)}, is the product gauge {_um_q(h1)} per '
                  f'sheet at a reduction of {_pct(red)} % of the doubled pass: {how}.')
        used = 'entered' if red_from.startswith('entered') else 'rule'
    elif _isnum(h0):
        before = (f'The gauge before doubling, {_um_q(h0)}, is the entry gauge of the doubled '
                  'pass of your route.')
        used = 'route'
    else:
        before = thin_plain(dp.get('sentence') or '')
        used = None
    gauges = ''
    if _isnum(h0) and _isnum(h1):
        gauges = (f'2 × {_um_words(h0 * 1e6)} → 2 × {_um_words(h1 * 1e6)} µm per sheet'
                  + (f' (one strip of {_um_words(s0 * 1e6)} → {_um_words(s1 * 1e6)} µm)'
                     if _isnum(s0) and _isnum(s1) else ''))
    if _isnum(fpw):
        est = (f'estimate {_kn_mm(fpw)} roll force per width'
               + (f', forward slip {js_sig(slip, 2)} (estimate)' if _isnum(slip) else '')
               + (f', {cw}' if (cw := credibility_words(e.get('bite_credibility'), fpw,
                                                        e.get('not_used'))) else ''))
    elif e.get('status') == 'FAILED':
        est = 'no estimate: ' + thin_plain(str(e.get('error') or '').split(': ', 1)[-1])
    elif e.get('sentence'):
        est = 'no estimate: ' + thin_plain(e['sentence'])
    else:
        est = 'no estimate: the gauge before doubling is not known'
    return {'title': RECIPE_DOUBLED_TITLE, 'pass_id': pass_id(src.get('label')),
            'gauges': gauges, 'line': (gauges + ': ' if gauges else '') + est + '.',
            'before': before, 'reduction_from': used, 'tip': DOUBLED_ESTIMATE_TIP,
            'num': _numd(gauge_per_sheet_entry=h0 if _isnum(h0) else None,
                         gauge_per_sheet_exit=h1 if _isnum(h1) else None,
                         strip_entry=s0 if _isnum(s0) else None,
                         strip_exit=s1 if _isnum(s1) else None, unit='m',
                         force_per_width=fpw if _isnum(fpw) else None,
                         forward_slip=slip if _isnum(slip) else None,
                         doubled_reduction=red if _isnum(red) else None)}


def pinhole_lines(result):
    """The pinhole rule of a result (``recipe_checks.pinholes``) in the lines the recipe shows
    beside a proposal: each standard and grade without a number ("by agreement", SPEC29
    package 2) said as such, and the context block marked "Context, not used by the rule"
    (SPEC29 package 14). None where there is nothing of either."""
    rc = result.get('recipe_checks') if isinstance(result, dict) else None
    ph = (rc or {}).get('pinholes') if isinstance(rc, dict) else None
    if not isinstance(ph, dict):
        return None
    lines = []
    gauge = ph.get('final_gauge_m')
    for st in ph.get('standards') or []:
        rows = st.get('rows') or []
        agreed = [r for r in rows if r.get('status') == rrules.BY_AGREEMENT]
        # one line per standard when every grade of it is by agreement (the owner's rule: one
        # short line where several marks say the same)
        groups = [agreed] if agreed and len(agreed) == len(rows) else [[r] for r in agreed]
        for grp in groups:
            r = grp[0]
            g = ('every grade' if len(grp) > 1 or len(rows) == 1 and len(grp) == 1 and
                 r.get('grade') is None else GRADE_WORDS.get(r.get('grade'), 'every grade'))
            lines.append(f'{r.get("standard") or st.get("standard")}, {g}: no number at '
                         f'{_um_q(gauge)} (band {(r.get("band") or {}).get("label", "")}); '
                         'the pinhole count is by agreement between supplier and customer. '
                         'No limit is assumed.')
    ctx = ph.get('context') if isinstance(ph.get('context'), dict) else None
    items = [thin_plain(x.get('text') or '') for x in (ctx or {}).get('items') or []
             if isinstance(x, dict) and x.get('text')]
    items = [re.sub(r'\s*Context only, not used by the rule\.\s*$', '', t) for t in items]
    if not lines and not items:
        return None
    return {'lines': lines,
            'context': {'title': PINHOLE_CONTEXT_TITLE, 'items': items} if items else None}


def recipe_view(result):
    """The card "The proposed passes" of a set-up result with "Propose passes for me": one
    sentence (the count and what bound it), the chart (from ``recipe_chart``), how to read it,
    and the folded details (the count under each set of limits that stop a pass, per pass what
    bound it, the speed windows per friction end, the friction levels). ``available`` False
    when the run proposed nothing (no recipe block, or the passes were the person's)."""
    rc = _rc_block(result)
    if rc is None or rc.get('mode') != 'propose':
        return {'available': False}
    search = rc.get('search') or {}
    st = search.get('status')
    out = {'available': True, 'title': RECIPE_CARD_TITLE,
           'statement': rc_plain(rrec.STATEMENT), 'how_to_read': RECIPE_HOW_TO_READ}
    if st != 'PROPOSED':
        out.update(proposed=False, sentence=RECIPE_SEARCH_WORDS.get(
            st, 'No passes were proposed.'), needs=_rc_needs(rc),
            sentences=[rc_plain(t) for t in search.get('sentences') or [] if t])
        json.dumps(out, allow_nan=False)
        return out
    cmp_ = rc.get('comparison') if isinstance(rc.get('comparison'), dict) else {}
    out.update(proposed=True, sentence=_rc_sentence(rc),
               chart=recipe_chart_description(recipe_chart(result)),
               more=[rc_plain(t) for t in (search.get('sentences') or [])[1:] if t],
               doubled=rc_plain((rc.get('doubled_pass') or search.get('doubled_pass')
                                 or {}).get('sentence') or ''),
               comparison=[rc_plain(t) for t in (cmp_.get('sentences') or [])
                           if t and not cmp_.get('not_supplied')],
               details={'tiers': _rc_tiers_rows(search),
                        'binds': _rc_binds_rows(search, _proposed_ids(rc)),
                        'windows': _rc_windows(search), 'friction': _rc_friction(search)},
               check=[rc_plain(t) for t in rc.get('sentences') or [] if t],
               # SPEC29 package 18 (added keys): the doubled pass after the proposal, the
               # pinhole lines (by agreement; the context the rule does not use)
               doubled_row=recipe_doubled_row(rc), pinholes=pinhole_lines(result))
    json.dumps(out, allow_nan=False)
    return out


def _rc_lines(c, fam):
    """A cell's value in short, as lines [label, text] (one per friction end or point)."""
    part = rrec.FAMILY_PART.get(fam) if fam else None
    unit = rrec.UNIT_OF.get(part, c.get('unit')) if part else c.get('unit')
    if c.get('by_end'):
        out = []
        for e, x in breport._rc_items(c['by_end'], breport.RC_END_SHORT):
            name = breport.RC_END_SHORT.get(e, e.replace('_', ' '))
            v = ('no value' if x.get('status') == 'REFUSED'
                 else breport._rc_glance_span(x, unit, part) or 'no value')
            out.append({'end': name, 'text': v})
        return out
    v = breport._rc_glance_span(c, unit, part)
    return [{'end': '', 'text': v or c.get('value_words')
             or breport._rc_short(rrec.value_words(c))}]


def _rc_plant_raw(c):
    """Your values set beside a cell, each with its comparison mark and where it comes from
    (your passes or your recipe values), before identical chips are joined."""
    out = []
    sts = c.get('comparison_status') or []
    for i, p in enumerate(c.get('plant') or []):
        st = p.get('status') or (sts[i] if i < len(sts) else None)
        v = p.get('value')
        unit = p.get('words_unit') or p.get('unit') or ''
        val = (rrec._q(v, unit) if _isnum(v) else str(v)) if v is not None else ''
        part = p['name'].rpartition(', ')[2] if p.get('part') and ', ' in (
            p.get('name') or '') else ''
        src = str(p.get('source') or '')
        origin = ('your passes' if 'entered_route' in src else
                  'your recipe value' if '.plant' in src else '')
        out.append({'val': val, 'part': part, 'origin': origin,
                    'kind': breport.RC_CMP_KIND.get(st, 'not_assessed'),
                    'words': rrec.STATUS_PLAIN.get(st, ''),
                    'tip': rc_plain(p.get('sentence') or '')})
    return out


def _rc_plant_tidy(raw):
    """One chip per value: two chips with the same value and mark become one (their tooltips
    joined); where your values for the same quantity differ, each chip says where it comes from."""
    merged = []
    for r in raw:
        hit = next((m for m in merged if (m['val'], m['part'], m['kind']) ==
                    (r['val'], r['part'], r['kind'])), None)
        if hit is None:
            merged.append(dict(r, tips=[r['tip']] if r['tip'] else []))
        elif r['tip'] and r['tip'] not in hit['tips']:
            hit['tips'].append(r['tip'])
    out = []
    for m in merged:
        differ = sum(1 for x in merged if x['part'] == m['part']) > 1 and m['origin']
        who = m['origin'] if differ else 'yours'
        part = f' ({m["part"]})' if m['part'] else ''
        out.append({'text': f'{who}{part}: {m["val"]}'.strip(), 'kind': m['kind'],
                    'words': m['words'], 'tip': ' '.join(m['tips'])})
    return out


def _rc_plant(c):
    """Your values set beside a cell, each with its comparison mark."""
    return _rc_plant_tidy(_rc_plant_raw(c))


def _rc_values(c, fam):
    """SPEC28 package 8: the numbers of a cell's lines (``_rc_lines``), one per friction end
    or one for the cell: the number the line shows, or its smallest and largest where it shows a
    span ('0.3 to 35.8 m/s'), in the record's unit."""
    if c.get('status') != 'COMPUTED':
        return []
    part = rrec.FAMILY_PART.get(fam) if fam else None
    unit = rrec.UNIT_OF.get(part, c.get('unit')) if part else c.get('unit')
    items = ([(breport.RC_END_SHORT.get(e, e.replace('_', ' ')), x)
              for e, x in breport._rc_items(c['by_end'], breport.RC_END_SHORT)]
             if c.get('by_end') else [('', c)])
    out = []
    for end, x in items:
        nums = [] if x.get('status') == 'REFUSED' else [
            v for v in breport._rc_glance_nums(x, part) if _isnum(v)]
        if not nums:
            continue
        lo, hi = min(nums), max(nums)
        v = {'end': end, 'unit': unit or None}
        if lo != hi:
            v['range'] = [lo, hi]           # T3: "outside the window" needs both ends
        else:
            v['value'] = lo
        out.append(r6(v))
    return out


def _rc_plant_num(c):
    """SPEC28 package 8: your value set beside a cell (the first of your values with a number)
    and the window it is judged against, where the record has them: the highest lower end and
    the lowest upper end of its limits, in the record's unit."""
    p = next((x for x in c.get('plant') or [] if _isnum(x.get('value'))), None)
    if p is None:
        return {}
    lo, hi = [], []
    for lim in (p.get('window') or {}).get('limits') or []:
        v = lim.get('limit')
        if lim.get('kind') == 'window' and isinstance(v, list) and len(v) == 2:
            lo.append(v[0])
            hi.append(v[1])
        elif lim.get('kind') == 'minimum' and _isnum(v):
            lo.append(v)
        elif lim.get('kind') == 'maximum' and _isnum(v):
            hi.append(v)
    return r6({k: v for k, v in {
        'plant_value': p['value'], 'plant_unit': p.get('unit') or None,
        'window_lo': max(lo) if lo else None, 'window_hi': min(hi) if hi else None}.items()
        if v is not None})


def _rc_cell(c, fam=None):
    st = c.get('status')
    kind = RECIPE_CELL_KIND.get(st, 'not_assessed')
    cell = {'kind': kind, 'tip': rc_plain(c.get('reason') or '') if st != 'COMPUTED' else
            rc_plain(c.get('sentence') or ''), 'plant': _rc_plant(c)}
    if st != 'COMPUTED':
        cell['lines'] = [{'end': '', 'text': rrec.STATUS_WORDS.get(st, 'not computed')}]
    else:
        cell['lines'] = [dict(x, text=rc_plain(x['text'])) for x in _rc_lines(c, fam)]
    cell['values'] = _rc_values(c, fam)
    cell.update(_rc_plant_num(c))
    return cell


def recipe_states_view(result):
    """The fold "The recipe, state by state" of "Along the coil": the recipe at a glance (one row
    per family of settings, the states as columns; the matrix on a wide screen) and the same
    cells per state (the stacked blocks on a phone), then every value of each state. Plant values
    stand beside the tool's with their window mark. ``available`` False without a state table."""
    rc = _rc_block(result)
    states = (rc or {}).get('states') if rc else None
    if not isinstance(states, dict) or not states:
        return {'available': False}
    lab, st = next(iter(states.items()))
    order = st.get('order') or [s for s, _, _ in rrec.STATES]
    words_ = dict(rrec.STATE_WORDS, **(st.get('state_words') or {}))
    cols = [{'id': s, 'short': breport._rc_cap(breport.RC_STATE_SHORT.get(s) or words_.get(s, s)),
             'words': breport._rc_cap(words_.get(s, s))} for s in order]
    cells = [c for c in st.get('cells') or [] if c.get('quantity_id') != 'weakest']
    by = {}
    for c in cells:
        f = rrec.cell_family(c)
        if f:
            by.setdefault(f, {}).setdefault(c['state'], []).append(c)
    rows = []
    for fam, name, note, fam_states in rrec.FAMILIES:
        got = by.get(fam)
        if not got:
            continue
        row = {'id': fam, 'name': breport._rc_cap(name),
               'note': breport._rc_cap(note) if note else '', 'cells': {}}
        if fam in rrec.EVERY_STATE_FAMILIES:
            row['every_state'] = _rc_cell(next(iter(got.values()))[0], fam)
            rows.append(row)
            continue
        for s in order:
            cs = got.get(s) or []
            if s not in fam_states:
                row['cells'][s] = {'kind': 'na', 'lines': [{'end': '', 'text': 'not applicable'}],
                                   'tip': '', 'plant': [], 'values': []}
            elif not cs:
                row['cells'][s] = {'kind': 'blank', 'lines': [], 'tip': '', 'plant': [],
                                   'values': []}
            elif len(cs) == 1:
                row['cells'][s] = _rc_cell(cs[0], fam)
            else:
                parts = [_rc_cell(c, fam) for c in cs]
                lines = []
                for c, x in zip(cs, parts):
                    pt = breport.RC_POINT_WORDS.get(c.get('point'), '').replace(
                        ' of the state', '').replace('at the ', '')
                    lines += [{'end': (pt + (', ' + y['end'] if y['end'] else '')).strip(', '),
                               'text': y['text']} for y in x['lines']]
                vals = []
                for c, x in zip(cs, parts):
                    pt = breport.RC_POINT_WORDS.get(c.get('point'), '').replace(
                        ' of the state', '').replace('at the ', '')
                    vals += [dict(v, end=(pt + (', ' + v['end'] if v['end'] else '')).strip(', '))
                             for v in x['values']]
                row['cells'][s] = {'kind': 'computed' if any(
                    x['kind'] == 'computed' for x in parts) else parts[0]['kind'],
                    'lines': lines, 'tip': ' '.join(x['tip'] for x in parts if x['tip']),
                    'plant': _rc_plant_tidy([p for c in cs for p in _rc_plant_raw(c)]),
                    'values': vals}
                row['cells'][s].update(next((_rc_plant_num(c) for c in cs
                                             if _rc_plant_num(c)), {}))
        rows.append(row)
    # the same cells per state (the phone's stacked blocks): only the families with a value or
    # a mark in that state
    blocks = []
    for col in cols:
        items = []
        for r in rows:
            cell = r.get('every_state') if 'every_state' in r else r['cells'].get(col['id'])
            if cell is None or cell['kind'] in ('na', 'blank'):
                continue
            items.append({'id': r['id'], 'name': r['name'], 'cell': cell})
        blocks.append(dict(col, items=items))
    lists = []
    for col in cols:
        items = [dict(_rc_cell(c, rrec.cell_family(c)), name=breport._rc_cap(c['plain_name']))
                 for c in cells if c['state'] == col['id']]
        if items:
            lists.append({'id': col['id'], 'words': col['words'], 'items': items})
    n = (st.get('counts') or {}).get('by_status') or {}
    counts = [{'kind': RECIPE_CELL_KIND[k], 'words': f'{n[k]} {rrec.STATUS_WORDS[k]}'}
              for k in rrec.STATUSES if n.get(k)]
    ends = st.get('end_words') or {}
    ends_key = '; '.join(f'"{breport.RC_END_SHORT.get(e, e)}": {w}'
                         for e, w in breport._rc_items(ends, breport.RC_END_SHORT))
    cmp_ = rc.get('comparison') if isinstance(rc.get('comparison'), dict) else {}
    out = {'available': True, 'title': RECIPE_STATES_TITLE, 'label': lab,
           'pass_id': pass_id(lab),
           'pass_name': st.get('pass_name') or lab, 'how_to_read': RECIPE_STATES_HOW,
           'columns': cols, 'rows': rows, 'blocks': blocks, 'lists': lists, 'counts': counts,
           'ends_key': (f'Where a value rests on friction it is given per friction end: '
                        f'{ends_key}. Each end is one of the tool\'s assumptions, not a bound.'
                        if ends_key else ''),
           # SPEC28 package 9 (T3, the friction-end switch; revision 3): the friction ends a
           # cell's lines are named by (a line's ``end`` is one of these ``end`` words; other
           # line names are points of a state, such as "start" and "end")
           'friction_ends': [{'id': e, 'end': breport.RC_END_SHORT.get(e, e), 'words': w}
                             for e, w in breport._rc_items(ends, breport.RC_END_SHORT)],
           'plant_entered': bool(cmp_) and not cmp_.get('not_supplied'),
           'comparison': [rc_plain(t) for t in (cmp_.get('sentences') or [])
                          if t and not cmp_.get('not_supplied')],
           'statement': rc_plain(((rc.get('record') or {}).get('statement')) or rrec.STATEMENT)}
    json.dumps(out, allow_nan=False)
    return out


# ----------------------------------------------------------------------------- the offer
def _checked_passes(case, result):
    sc_in = bd.validate_case(copy.deepcopy(case))['setup_check']
    labels = (result.get('setup_check') or {}).get('route', {}).get('checked_labels') or []
    passes, _, _ = scheck.route(bd.validate_case(copy.deepcopy(case)), sc_in)
    return [p for p in passes if p['label'] in labels], sc_in


def sensitivity_plan(case, result, passes='last_checked'):
    """How many re-solved states the sensitivity run of this case takes, from the run's own plan
    (``setup_sensitivity.plan``): the first round exactly (base, the state the solver
    tolerances tightened tenfold and four states per setting and end, with the next pass for the
    exit gauge), the stencils at the other friction ends, and at most one check state per
    setting, end and direction (fewer when a window has nothing to check). Returns
    {'passes', 'first', 'other_ends', 'checks_at_most', 'low', 'high', 'workers'}."""
    checked, _ = _checked_passes(case, result)
    v = bd.validate_case(copy.deepcopy(case))
    ctx = types.SimpleNamespace(case=v, checked=checked)
    sv = {'passes': passes, 'settings': None, 'workers': None}
    ents, jobs = ssens.plan(ctx, sv)
    other, checks = 0, 0
    for ent in ents:
        if ent.get('status') != 'COMPUTED':
            continue
        nxt = 2 if ent.get('next') is not None else 1
        for s in ent['settings']:
            if s['status'] != 'COMPUTED':
                continue
            ends = s.get('ends') or [None]
            other += 4 * (len(ends) - 1)
            checks += 2 * len(ends) * (nxt if s['name'] == 'reduction' else 1)
    first = len(jobs)
    return {'passes': [scheck.pass_name(e['label'], e['p']['src'],
                                        e['p'].get('is_case_pass')) if e.get('p') else e['label']
                       for e in ents],
            'first': first, 'other_ends': other, 'checks_at_most': checks,
            'low': first + other, 'high': first + other + checks,
            'workers': ssens.workers_to_use(sv)}


def _seconds(s):
    return f'{int(round(s))} s' if s < 90 else f'{s / 60:.1f} min'.replace('.0 min', ' min')


def _span_time(lo, hi):
    """'40 s to 2 minutes', 'about 2 to 7 minutes' (an estimate: whole minutes above 90 s)."""
    if hi < 90:
        return f'{int(round(lo))} to {int(round(hi))} s'
    if lo < 90:
        return f'{int(round(lo))} s to {max(2, int(round(hi / 60)))} minutes'
    a, b = max(1, int(round(lo / 60))), max(2, int(round(hi / 60)))
    return f'{a} to {max(a + 1, b)} minutes'


# Interface review package 3 (finding 4): the expected time of a run on its waiting view, from
# the app's own records only: the time the last finished run of the same kind and depth took,
# or, for the second step of a set-up check with no such run yet, the estimate its offer formed
# from the time the table took. ``full_s`` is where the page's bar is full; past it the bar
# holds short of full and the page shows ``late``.
def wait_estimate(seconds=None, basis=None):
    if basis == 'last' and _isnum(seconds) and seconds > 0:
        return {'full_s': float(seconds), 'basis': 'last',
                'text': f'About {_seconds(seconds)} on the last run of this kind.',
                'late': 'Taking longer than last time.'}
    if (basis == 'plan' and isinstance(seconds, (list, tuple)) and len(seconds) == 2
            and all(_isnum(x) and x > 0 for x in seconds)):
        lo, hi = sorted(float(x) for x in seconds)
        return {'full_s': hi, 'basis': 'plan',
                'text': f'Roughly {_span_time(lo, hi)}, estimated from the time the table took.',
                'late': 'Taking longer than estimated.'}
    if basis == 'recipe' and isinstance(seconds, (list, tuple)) and len(seconds) == 2 and \
            _isnum(seconds[1]) and seconds[1] > 0:
        # SPEC27 package 7 (L-APP-15): a first proposal, from the last set-up run of the same
        # kind without one (when there is one) and the added time measured once
        base, added = seconds
        if _isnum(base) and base > 0:
            return {'full_s': float(base) + float(added), 'basis': 'recipe',
                    'text': f'About {_seconds(base + added)}: the last set-up check of this kind '
                            f'took {_seconds(base)}, and proposing the passes adds about '
                            f'{_seconds(added)} (measured once on the worked example).',
                    'late': 'Taking longer than estimated.'}
        return {'full_s': None, 'basis': 'recipe',
                'text': f'Proposing the passes adds about {_seconds(added)} to a set-up check '
                        '(measured once on the worked example); no set-up check of this kind '
                        'has run here yet.', 'late': None}
    return {'full_s': None, 'basis': None, 'text': 'First run of this kind: no estimate yet.',
            'late': None}


def _answer_words(q, v):
    """A short value of one answer for a run's name ("exit speed 700 m/min"); None when it has
    no short form (a choice or yes/no, whose wording is a question; a list, a text, positions)."""
    if q.kind == 'number' and _isnum(v) and not isinstance(v, bool):
        return f'{v:.4g}' + (f' {unit_label(q.unit)}' if unit_label(q.unit) else '')
    return None


def example_change_words(example_answers, answers, at_most=2):
    """Interface review package 3 (A10): what a run of a worked example changed, for its name in
    "Previous runs" ("exit speed 700 m/min"): the questions whose answer differs from the
    example's own, when there are one to ``at_most`` of them and each is a number; else None
    (the app cannot say it in a few words, or nothing changed)."""
    a = (example_answers or {}).get('values') or {}
    b = (answers or {}).get('values') or {} if isinstance(answers, dict) else {}
    # an answer left out of the set is the example's own (the case keeps its value)
    changed = [qid for qid in sorted(b) if qid in QUESTION_BY_ID and a.get(qid) != b[qid]]
    if not changed or len(changed) > at_most:
        return None
    out = []
    for qid in changed:
        q = QUESTION_BY_ID[qid]
        w = _answer_words(q, b.get(qid))
        if w is None:
            return None
        out.append(q.wording[:1].lower() + q.wording[1:] + ' ' + w)
    return ', '.join(out)


def sensitivity_offer(result, case, elapsed_s):
    """The announced step "What moves it, and how far each setting can go" for a set-up result
    without it: its cost from the plan of the run (``sensitivity_plan``) and a time estimate from
    the measured time of the table run that just finished (its pace per computed pass, shared
    over the processes of the run). An estimate, said as one; None when there is nothing to
    offer (no set-up check, or the run is already in the result)."""
    sc_ = result.get('setup_check')
    if not isinstance(sc_, dict) or sc_.get('not_supplied') or breport._bad(sc_):
        return None
    sv = sc_.get('sensitivity')
    if isinstance(sv, dict) and not sv.get('not_supplied'):
        return None
    try:
        plan = sensitivity_plan(case, result)
    except (ValueError, TypeError, KeyError, AttributeError):
        return None
    if not plan['passes'] or not _isnum(elapsed_s) or elapsed_s <= 0:
        return None
    n_table = max(1, len((sc_.get('route') or {}).get('checked_labels') or []))
    w = max(1, plan['workers'])
    # two readings of the measured table time [D, SPEC24 package 10: analyst choice]: as if
    # each of its passes took an equal share of it (the fewest states, shared over the
    # processes), and as if each of its rounds (the pass under study, then the other passes up
    # to w at a time) took as long as the whole round (the most states, round by round)
    rounds = 1 + -(-(n_table - 1) // w)
    lo_s = plan['low'] * elapsed_s / n_table / w
    hi_s = -(-plan['high'] // w) * elapsed_s / rounds
    what = ', '.join(plan['passes'])
    # SPEC25 package 9: with a law entered the exit speed has one more end, counted in the plan
    law_words = (' and the exit speed again at the law you entered' if isinstance(
        ((case or {}).get('tribology') or {}).get('speed_law'), dict) else '')
    total = _span_time(elapsed_s + lo_s, elapsed_s + hi_s)      # what the user waits, once
    text = (f'It re-solves {what}, {plan["low"]} to {plan["high"]} times, up to {w} at a time: '
            f'every setting of the list moved by two steps each way ({plan["first"]} states, with '
            'the operating point), the settings that act through the oil film again at the '
            f'tool\'s other friction assumption{law_words} ({plan["other_ends"]}), and at most '
            'one check per '
            f'window (up to {plan["checks_at_most"]}). The table is computed again first; it just '
            f'took {_seconds(elapsed_s)} for its {n_table} {"pass" if n_table == 1 else "passes"}. '
            f'At that pace the whole step takes roughly {total}, the table again included: an '
            'estimate from this run, not a promise. You can leave the page; the run stays under '
            'Previous runs.')
    text = um_pass_words(text)
    return {'passes': [um_pass_words(x) for x in plan['passes']],
            'states_low': plan['low'], 'states_high': plan['high'],
            'first': plan['first'], 'other_ends': plan['other_ends'],
            'checks_at_most': plan['checks_at_most'], 'workers': w,
            'table_s': elapsed_s, 'table_passes': n_table,
            'estimate_s': [elapsed_s + lo_s, elapsed_s + hi_s],
            'extra_s': [lo_s, hi_s], 'text': text,
            'total': total, 'button': f'Compute what moves it (roughly {total})',
            'short': offer_short(total)}


# ============================================================================= screen sentences
# Interface review package 2 (docs/dev/gap-implementation/ux-review-2026-11.md, findings 2, 3, 7,
# A6, A8, B3, C1): shorter sentences for the screen, formed here from the same values as the full
# ones. The full sentences stay in their keys: the engineering report, the printout and the
# stored runs keep them; nothing in the engine result changes.
NOTES_SHOWN_MAX = 5
# notes that say the same thing in other words: shown as one note on the screen (each flag stays
# in the result and in the report); [D, review package 2: analyst choice of the groups]
FLAG_MERGES = (
    (('EXPERIMENTAL_MATTRESS_FOIL_MODEL', 'BITE_FROM_EXPERIMENTAL_MATTRESS_MODEL',
      'DERIVED_BY_EXPERIMENTAL_MATTRESS_MODEL', 'MATTRESS_REGIME_FOIL'),
     'At this foil gauge the roll gap comes from the experimental foil model, which has no '
     'benchmark: its numbers (roll force, forward slip and what is computed from them) are '
     'order of magnitude only.',
     'Treat the model parts of the result as rough; lean on the observations.'),
)


def needs_action(what_to_do):
    """True when a note asks the reader to do or avoid something (not "No action ...")."""
    t = (what_to_do or '').strip().lower()
    return bool(t) and not t.startswith('no action')


def _plural(n, one, many=None):
    return f'{n} {one if n == 1 else (many or one + "s")}'


# review round 2 of package 2: the order of the notes that ask for something. The engine's flags
# carry no severity, level or kind (``band_diagnosis`` gives a name only), so the rank is read
# from the note's own words, one rule for both ways in.
NOTE_RANK_WORDS = (
    # 0: the note says a shown result is unreliable or rough: read it differently
    (0, re.compile(r'\bdo not (lean|use|act|read|rely)\b|\brough\b|order of magnitude|'
                   r'\bwith caution\b|\bnot (modelled|modeled|reliable)\b|\bsign only\b|'
                   r'\bsigns of the parts\b|several times larger|\bas indicative\b|'
                   r'\bas a range\b|\bas open-gap values\b|\bnot as this mill\b', re.I)),
    # 2: the note points to another part of the page
    (2, re.compile(r'^(see |look at the rows|read the [\w -]+ table\b|read\b[^;]*\bin the '
                   r'[\w -]+ table\b)', re.I)),
)
NOTE_RANK_WORDS_ON = ('what_to_do', 'text')       # where rank 0 is looked for; rank 2: what to do
NOTE_RANKS = {0: 'a result to read differently', 1: 'a check or a value to give',
              2: 'a pointer to another part of the page'}


def note_rank(note):
    """The rank of a note that asks for something: 0 when it tells the user that a result is
    unreliable or rough ("Do not lean on ...", "Treat ... as rough / with caution", "order of
    magnitude only", "not modelled / not reliable"), 2 when it only points to another part of
    the page ("See the zone table ...", "Read the set-up table ..."), 1 for the rest (a check
    to make or a value to give). A note that asks for nothing ranks 3."""
    if not note.get('action'):
        return 3
    todo = note.get('what_to_do') or ''
    if NOTE_RANK_WORDS[0][1].search(todo) or NOTE_RANK_WORDS[0][1].search(note.get('text') or ''):
        return 0
    if NOTE_RANK_WORDS[1][1].search(todo.strip()):
        return 2
    return 1


def trust_notes(flags_plain):
    """The notes of "How far to trust this" for the screen: notes that say the same thing merged
    into one; the notes that ask for something ranked by ``note_rank`` (the result's order kept
    inside a rank), at most ``NOTES_SHOWN_MAX`` of them shown; the rest behind one fold line that
    counts them truthfully, in two groups: those that ask for something (ranked) and those that
    need no action. Each note keeps the flags it stands for and its rank."""
    notes, seen = [], {}
    merged_of = {f: i for i, (fs, _, _) in enumerate(FLAG_MERGES) for f in fs}
    present = {f['flag'] for f in flags_plain}
    for f in flags_plain:
        gi = merged_of.get(f['flag'])
        if gi is not None and len(present & set(FLAG_MERGES[gi][0])) > 1:
            key = ('merge', gi)
            if key in seen:
                notes[seen[key]]['flags'].append(f['flag'])
                continue
            seen[key] = len(notes)
            notes.append({'text': FLAG_MERGES[gi][1], 'what_to_do': FLAG_MERGES[gi][2],
                          'flags': [f['flag']], 'described': True})
            continue
        key = ('text', f['text'], f['what_to_do'])
        if f.get('described', True) and key in seen:          # word for word the same note
            notes[seen[key]]['flags'].append(f['flag'])
            continue
        seen[key] = len(notes)
        notes.append({'text': f['text'], 'what_to_do': f['what_to_do'], 'flags': [f['flag']],
                      'described': f.get('described', True)})
    for n in notes:
        n['action'] = bool(n['described']) and needs_action(n['what_to_do'])
        n['rank'] = note_rank(n)
        n['asks_for_input'] = n['action']             # SPEC28 package 8: the filter "asks for
                                                      # something" (the fold line's count)
    ranked = sorted(notes, key=lambda n: n['rank'])            # stable: the result's order kept
    act = [n for n in ranked if n['action']]
    shown = act[:NOTES_SHOWN_MAX]
    folded_action = act[NOTES_SHOWN_MAX:]
    folded_quiet = [n for n in ranked if not n['action']]
    folded = folded_action + folded_quiet
    line = ''
    if folded:
        head = _plural(len(folded), 'more note' if shown else 'note') + ' on this case'
        parts = []
        if folded_action:
            parts.append(f'{len(folded_action)} '
                         + ('asks' if len(folded_action) == 1 else 'ask') + ' for something')
        if folded_quiet:
            parts.append(f'{len(folded_quiet)} '
                         + ('needs' if len(folded_quiet) == 1 else 'need') + ' no action')
        line = f'{head}: ' + ', '.join(parts)
    return {'shown': shown, 'folded': folded, 'folded_action': folded_action,
            'folded_quiet': folded_quiet, 'fold_line': line, 'total': len(notes),
            'flags': len(flags_plain), 'action': len(act)}


FITS = ('CONSISTENT_LEADING', 'CONSISTENT')
CHANGE_LINE_MAX = 4


def change_line(old, new):
    """One line on what changed in the shortlist between two summaries of the same case (the
    run before and after an update): scores that moved and causes that newly fit or no longer
    fit, in the new order; "Nothing in the shortlist changed." when nothing did."""
    before = {c['id']: c for c in old['causes']}
    short = set(new.get('shortlist_ids') or [c['id'] for c in new['causes']])
    parts = []
    for c in sorted(new['causes'], key=lambda x: x['rank']):
        b = before.get(c['id'])
        if b is None:
            continue
        was, now = b['standing'] in FITS, c['standing'] in FITS
        if c['id'] not in short and was == now:
            continue
        bits = []
        if b['score'] != c['score']:
            bits.append(f'{b["score"]} → {c["score"]}')
        if was and not now:
            bits.append('no longer fits')
        elif now and not was:
            bits.append('now fits best' if c['standing'] == 'CONSISTENT_LEADING'
                        else 'now fits')
        elif c['standing'] == 'CONSISTENT_LEADING' != b['standing']:
            bits.append('now fits best')
        elif b['standing'] == 'CONSISTENT_LEADING' != c['standing']:
            bits.append('no longer fits best')
        if bits:
            parts.append(f'{c["name"]} ' + ', '.join(bits))
    if not parts:
        out = 'Nothing in the shortlist changed.'
    else:
        more = len(parts) - CHANGE_LINE_MAX
        out = ('What changed: ' + '; '.join(parts[:CHANGE_LINE_MAX])
               + (f'; and {_plural(more, "more cause")}' if more > 0 else '') + '.')
    lv = {'LOW': 'low', 'MODERATE': 'moderate', 'FAIR': 'fair'}
    if old['trust']['level'] != new['trust']['level']:
        out += (f' Trust level {lv.get(old["trust"]["level"], "")} → '
                f'{lv.get(new["trust"]["level"], "")}.')
    return out


def check_answered(case, origins, qids):
    """True when every question of a "what to check next" item already has an answer in the
    case (a mill value only when it is the person's own, not the typical value)."""
    if not qids:
        return False
    for qid in qids:
        q = QUESTION_BY_ID.get(qid)
        if q is None or _empty(_get(case, q.key)):
            return False
        if q.origin_tracked and (origins or {}).get(q.key, 'preset') == 'preset':
            return False
    return True


SCREEN_HEADLINE_WORDS = 20      # the bold set-up headline on the screen: at most this many words


def _pass_words(pass_name):
    a, sep, b = (pass_name or '').partition(', ')
    return f'{a} ({b})' if sep and b else (pass_name or '')


def _row_short_name(name):
    n = (name or '').split(' (')[0].split(' against ')[0].strip()
    return n[:1].lower() + n[1:] if n[1:2].islower() else n


def word_count(text):
    return len((text or '').split())


def setup_screen_headline(final, rv, head):
    """The set-up headline for the screen: one short sentence (at most
    ``SCREEN_HEADLINE_WORDS`` words) naming the pass, the closest row, its value against its
    limit and the status word; the row's conditions on their own line. Formed from the row
    the table shows (the same words and numbers)."""
    if not final:
        return {'short': head.split('. ')[0].rstrip('.') + '.', 'conditions': ''}
    pw = _pass_words(final['pass_name'])
    c = final.get('closest')
    if not c:
        t = f'{pw}: no margin against an entered or published limit.'
        return {'short': t if word_count(t) <= SCREEN_HEADLINE_WORDS else
                f'{final["short"]}: no margin against a limit.', 'conditions': ''}
    nm = _row_short_name(c['name'])
    cands = []
    if rv and re.search(r'\d', rv.get('value') or '') and rv.get('limit'):
        cands.append(f'{pw}: {nm} {rv["value"]} against {rv["limit"]}: {c["words"]}.')
    cands += [f'{pw}: {nm}: {c["words"]}.', f'{final["short"]}: {nm}: {c["words"]}.',
              f'{final["short"]}: {c["words"]}.']
    short = next(t for t in cands if word_count(t) <= SCREEN_HEADLINE_WORDS)
    return {'short': short, 'conditions': (rv or {}).get('condition') or ''}


def route_count_line(checked, left_out):
    """'5 passes checked, 2 left out' (the route line of the set-up result's top)."""
    t = _plural(checked, 'pass', 'passes') + ' checked'
    return t + (f', {left_out} left out' if left_out else '')


OFFER_SHORT = ('Takes roughly {total}. Shows which settings move the closest limits and how far '
               'each can go.')


def offer_short(total):
    return OFFER_SHORT.format(total=total)


def _minutes(t):
    return f'{scheck._g(t / 60.0)} min' if t > 120.0 else f'{scheck._g(t)} s'


def _ac_fact_timeline(part, kind):
    from . import coil_course as cc
    if part.get('status') not in cc.TIMELINE_STATUSES:
        return ''
    t = f'{_minutes(part["total_time_s"])} in all'
    steady = next((p for p in part.get('phases') or [] if p.get('phase') == 'steady'), None)
    if steady and part.get('status') == 'COMPUTED':
        return (t + f', {scheck.q(steady["exit_length_share"], "fraction")} of the strip at '
                f'{scheck._g(part["run_speed_m_s"])} m/s')
    if part.get('peak_exit_speed_m_s') is not None:
        return t + ', the run speed is not reached'
    return t


def _ac_fact_states(part, kind):
    from . import coil_states as cs
    if part.get('status') != 'COMPUTED':
        return ''
    ends = part.get('ends') or []
    held = [e for e in ends if e == 'friction_held' and cs.held_end_sentence(part) is not None]
    other = [e for e in ends if e not in held]
    for end in other:
        ok = [x for x in (part.get('states') or {}).get(end) or [] if breport._ac_ok(x)]
        if not ok:
            continue
        lo = ok[0]
        g = (lo.get('held_screw') or {}).get('gap_open') or {}
        tail = ', under one of the friction assumptions' if len(ends) > 1 else ''
        if g.get('status') == 'COMPUTED' and lo['exit_speed_m_s'] < part['run_speed_m_s']:
            return (f'At {scheck._g(lo["exit_speed_m_s"])} m/s the strip comes out '
                    f'{cs.change_words(g["change_fraction"])} with the gap open{tail}')
        return f'Lowest speed with a state: {scheck._g(lo["exit_speed_m_s"])} m/s{tail}'
    if held and not other:
        return 'Friction held: nothing changes with speed'
    return 'No state below the run speed' if other else ''


def _ac_fact_reels(part, kind):
    from . import mill_limits as ml
    from . import reel_budget as rbm
    if part.get('status') != 'COMPUTED':
        return ''
    ev = []
    for name in ('unwind', 'rewind'):
        r = (part.get('reels') or {}).get(name) or {}
        if r.get('status') != 'COMPUTED':
            continue
        for pt in r.get('points') or []:
            ev += [(c, name) for c in pt.get('checks') or [] if c['status'] in rbm.EVALUATED]
    if ev:
        c, name = min(ev, key=lambda x: (x[0]['margin_fraction'] if x[0]['margin_fraction']
                                         is not None else math.inf))
        what = rbm.LIMIT_WORDS.get(c['check'], 'limit')
        t = (f'{name[:1].upper()}{name[1:]} reel, {what}: {scheck.q(c["value"], c["unit"])} '
             f'of {scheck.q(c["limit"], c["unit"])}')
        if c['status'] == ml.WITHIN:
            return t + ', ' + (f'{scheck.q(abs(c["margin_fraction"]), "fraction")} left'
                               if c.get('margin_fraction') is not None else
                               f'{scheck.q(abs(c["margin"]), c["unit"])} left')
        return t + f', outside by {scheck.q(abs(c["margin"]), c["unit"])}'
    # nothing was checked against a reel-drive limit: the row's status says "not assessed", so
    # the fact says what is missing; a slack strip the tool computed stays in the opened row,
    # with its conditions (without inertia compensation, the phase)
    return 'Reel-drive limits not entered: the reel motors are not checked'


def _ac_fact_main(part, kind):
    from . import mill_limits as ml
    if part.get('status') != 'COMPUTED':
        return ''
    ev = [c for rows in (part.get('ends') or {}).values() for r in rows
          for c in r.get('checks') or [] if c['status'] in (ml.WITHIN, ml.OUTSIDE)]
    if not ev:
        return 'No entered limit checked'
    c = min(ev, key=lambda x: (x['margin_fraction'] if x['margin_fraction'] is not None
                               else math.inf))
    t = f'{scheck.q(c["value"], c["unit"])} of {scheck.q(c["limit"], c["unit"])}'
    if c['status'] == ml.WITHIN:
        return t + ', ' + (f'{scheck.q(abs(c["margin_fraction"]), "fraction")} left'
                           if c.get('margin_fraction') is not None else
                           f'{scheck.q(abs(c["margin"]), c["unit"])} left')
    return t + f', outside by {scheck.q(abs(c["margin"]), c["unit"])}'


def _ac_fact_crown(part, kind):
    if part.get('status') != 'COMPUTED':
        return ''
    rng = part.get('range_n_per_chock')
    if kind in ('within', 'close'):
        cs_ = []
        for e in (part.get('by_end') or {}).values():
            if e.get('status') != 'COMPUTED':
                continue
            for lv in (e.get('levels') or {}).values():
                k, ca = breport._ac_crown_level(lv, rng)
                if ca and ca.get('margin_n_per_chock') is not None:
                    cs_.append(ca)
        if cs_:
            ca = min(cs_, key=lambda x: abs(x['margin_n_per_chock']))
            return (f'Within the bender range; closest '
                    f'{scheck.q(abs(ca["margin_n_per_chock"]), "N")} per chock from its '
                    f'{ca["nearer_end"]} end')
        return 'Within the bender range'
    if kind == 'outside':
        return 'Outside the bender range at some times'
    if kind == 'depends':
        return 'Within or outside the bender range, depending on the friction'
    return 'No bender range entered' if not rng else 'Not assessed at some times'


def _ac_fact_tail(part, kind):
    if part.get('status') != 'COMPUTED':
        return ''
    tol = part.get('tolerance') or {}
    if kind in ('within', 'close', 'outside', 'depends') and \
            tol.get('limit_fraction') is not None:
        lim = '±' + scheck.q(tol['limit_fraction'], 'fraction')
        return {'within': f'The gauge stays within {lim} at the tail',
                'close': f'The gauge stays within {lim} at the tail, with little to spare',
                'outside': f'The gauge leaves {lim} at the tail',
                'depends': f'Within or outside {lim} at the tail, depending on the '
                           'friction and the estimate'}[kind]
    t = breport.AC_TAIL_NOT_COMPARED.get(tol.get('status'), 'not compared with the tolerance')
    return t[:1].upper() + t[1:]


AC_FACTS = {'timeline': _ac_fact_timeline, 'speed_states': _ac_fact_states,
            'reels': _ac_fact_reels, 'main_drive': _ac_fact_main, 'crown': _ac_fact_crown,
            'tail': _ac_fact_tail}


def ac_fact(key, kind, part):
    """One fact for the closed row of "Along the coil" (C1), from the values of the row's own
    part (the long sentence stays in the opened row); '' when the part is not computed (the
    row then shows its own first sentence: what it needs)."""
    try:
        t = AC_FACTS[key](part or {}, kind)
    except (KeyError, TypeError, ValueError, AttributeError, IndexError):
        return ''
    return clean(t) if t else ''


SETUP_FLAGS = scheck.TOP_FLAGS + (ssens.STATE_FAILED_FLAG, ssens.LINK_FLAG, ssens.HEATERS_FLAG,
                                  ssens.LAW_FAILED_FLAG)
SETUP_STANDING = (
    'The set-up check compares model values with published or entered limits; neither is a '
    'plant measurement, and nothing here has been compared with a mill.',
    'It models one stand of a four-high mill; a product usually rolled on a tandem mill is '
    'marked, not hidden.',
    'No verdict: no row says whether a product is rejected; read the margins and their '
    'statuses.',
)


# SPEC29 package 18 (package 17 of the engine): the reference bands of the entered spray
# coefficient, each on its own basis, the basis of the entered value first
SPRAY_BANDS_TITLE = 'Your spray cooling strength against published values'
SPRAY_BAND_KIND = {bthermal.SPRAY_BAND_INSIDE: 'within', bthermal.SPRAY_BAND_BELOW: 'outside',
                   bthermal.SPRAY_BAND_ABOVE: 'outside',
                   bthermal.SPRAY_BAND_OTHER_LENGTH: 'no_comparison',
                   bthermal.SPRAY_BAND_NEEDS_ARC: 'no_comparison'}


def _kw_m2k(x):
    return f'{js_sig(x / 1e3, 3)} kW/m²K'


def spray_bands_view(result):
    """``thermal_check.inputs[spray].plausibility_band`` for the page: the basis of the entered
    coefficient first, then each band with its basis, its range and its position in the
    engine's words ("not compared: ..." where it says so), and the line that it is a reference,
    not a check of the mill. None without it."""
    tc = result.get('thermal_check') if isinstance(result, dict) else None
    sp = next((f for f in (tc or {}).get('inputs') or [] if isinstance(f, dict)
               and f.get('item') == 'spray_heat_transfer_coefficient'), None) \
        if isinstance(tc, dict) else None
    pb = (sp or {}).get('plausibility_band')
    if not isinstance(pb, dict) or not pb.get('bands'):
        return None
    bands = []
    for b in pb['bands']:
        lo, hi = (b.get('range_w_m2k') or [None, None])[:2]
        pos = b.get('position')
        bands.append({'id': b.get('id'), 'basis': thin_plain(b.get('basis') or ''),
                      'range': (f'{js_sig(lo / 1e3, 3)} to {_kw_m2k(hi)}'
                                if _isnum(lo) and _isnum(hi) else ''),
                      'position': bthermal.SPRAY_BAND_WORDS.get(pos, 'not compared'),
                      'kind': SPRAY_BAND_KIND.get(pos, 'no_comparison'),
                      'text': thin_plain(b.get('sentence') or ''),
                      'num': _numd(low=lo, high=hi, unit='W/(m2 K)',
                                   value=b.get('value_w_m2k'))})
    value = sp.get('value')
    first = bands[0] if bands else None
    def part(b):
        basis = ('as ' if b['basis'].startswith('a ') else '') + b['basis']
        if b['position'].startswith('not compared: '):
            return f'not compared {basis} ({b["position"][len("not compared: "):]})'
        return f'{b["position"]} {basis}'
    line = ((f'Your {_kw_m2k(value)}: ' if _isnum(value) else '')
            + '; '.join(part(b) for b in bands) + '.')
    return {'title': SPRAY_BANDS_TITLE,
            'basis': thin_plain(pb.get('entered_basis_sentence') or ''),
            'line': line[:1].upper() + line[1:] if not _isnum(value) else line,
            'bands': bands, 'note': thin_plain(pb.get('not_a_calibration') or ''),
            'kind': ('outside' if any(b['kind'] == 'outside' for b in bands) else
                     first['kind'] if first else 'no_comparison'),
            'num': _numd(value=value if _isnum(value) else None, unit='W/(m2 K)')}


def setup_summary(result, case=None):
    """The plain summary of a set-up run (the set-up path, ``result['path'] == 'setup'``): the
    set-up views, the flags in plain words and the standing statements; no shortlist (the
    set-up path does not score causes)."""
    case = case if case is not None else result['inputs']
    sv = _rename_proposed(setup_view(result), result)
    out = {'schema': SCHEMA, 'schema_revision': SCHEMA_REVISION, 'status': result['status'],
           'way_in': 'setup',
           'status_words': SETUP_STATEMENT, 'case_name': result.get('case_name'),
           'synthetic': result.get('synthetic'),
           'headline': {'text': sv.get('headline', {}).get('text') or
                        ('The set-up check could not be shown: ' + sv.get('reason', '') + '.')},
           'setup_view': sv,
           'setup_sensitivity_view': _rename_proposed(setup_sensitivity_view(result), result),
           'along_coil_view': _recipe_names(along_coil_view(result), result),
           # SPEC30 package 11: the part "Between the passes" ({'available': False} without waits)
           'between_passes_view': _rename_proposed(between_passes_view(result), result),
           # SPEC27 package 7: the card "The proposed passes" (with "Propose passes for me")
           'setup_recipe_view': _rename_entered(_rename_proposed(recipe_view(result), result),
                                                result),
           'flags_plain': _flags_plain(result),
           'notes_screen': trust_notes(_flags_plain(result)),
           # SPEC29 package 18: the spray coefficient's reference bands (None without them)
           'spray_bands': spray_bands_view(result),
           'limitations': list(SETUP_STANDING),
           'pass': {k: result['inputs']['pass'][k] for k in ('entry_thickness_m',
                                                             'exit_thickness_m', 'width_m',
                                                             'exit_speed_m_s')},
           'product': result['inputs']['material'].get('product'),
           'roll_gap_failed': bool(result.get('bite_error'))}
    out = _screen_walk(out, screen_text)
    json.dumps(out, allow_nan=False)
    return out


def plain_summary(result, case=None, value_origins_=None, own_mill=None):
    """JSON-ready plain summary of an engine result. ``case``: the case as entered (default:
    the result's inputs); ``value_origins_``: {dotted key: origin} (default: from the case's
    band app note). Every number is read from ``result``; nothing is recomputed."""
    if not isinstance(result, dict) or not isinstance(result.get('hypotheses'), list):
        raise ValueError('not a band screening result (no hypotheses): the product survey and '
                         'other results have no plain summary')
    if result.get('path') == 'setup':                 # SPEC24 package 10: the set-up path
        return setup_summary(result, case)
    if result.get('fault_kind'):                      # issue 95 (rank 2): holes, edge faults
        return fault_summary(result, case)
    case = case if case is not None else result['inputs']
    origins = value_origins_ if value_origins_ is not None else value_origins(case)
    own = (not case.get('synthetic', True)) if own_mill is None else own_mill
    edge = strip_edge_m(result['inputs'])
    causes = [_cause(h, edge) for h in result['hypotheses']]
    rsv = roll_set_view(result)
    for c in causes if rsv['available'] else ():
        # SPEC30 package 10: a cause whose mark rule names a roll shows a roll fact its evidence
        # line does not carry (a work-roll pair not matched), only when there is one
        if any(e.get('roll_used_words') for k in ('fits_because', 'speaks_against', 'neutral')
               for e in c[k]):
            if rsv['cause_lines']:
                c['roll_lines'] = list(rsv['cause_lines'])
    loose = bw.loose_edge_target_of(result['inputs'])
    for c in causes if loose is not None else ():
        if c['id'] == 'profile_flatness_mismatch':       # issue 95: a fact line, no score
            c['roll_lines'] = c.get('roll_lines', []) + [bw.LOOSE_TARGET_CAUSE.format(
                words=bw.loose_edge_words(loose))]
    names = {c['id']: c['name'] for c in causes}
    obs = result['inputs']['observation']
    fam = _observed_family(result)
    h1 = result['inputs']['pass']['exit_thickness_m']
    asked = ask_first_ids(fam, h1) if obs.get('orientation') is not None else []
    answered = [q for q in asked if _answered(obs, q)]
    missing_first = len(asked) - len(answered) if asked else len(ask_first_ids(None, h1))
    fs = result.get('family_summary') or {}
    lead_fam = fs.get('leading_family')
    family = {'observed': fam, 'leading': lead_fam,
              'observed_words': FAMILY_WORDS.get(fam, 'not recorded'),
              'text': (f'You described {FAMILY_WORDS[fam]}.' if fam else
                       'No direction of the marks was recorded.')
              + (f' The best-fitting cause is of the same kind.' if lead_fam and lead_fam == fam
                 else f' The best-fitting cause is of the other kind '
                      f'({FAMILY_WORDS[lead_fam]}).' if lead_fam else ''),
              'engine_text': clean(fs.get('text'))}
    leading_family = fam or lead_fam
    shortlist = [c['id'] for c in causes if leading_family is None
                 or c['family'] == leading_family]
    other = [c['id'] for c in causes if c['id'] not in shortlist]
    checks = []
    for line in result.get('recommended_next_measurements') or []:
        qs = []
        for key, ids in NEXT_CHECK_MAP:
            if key in line:
                qs += [q for q in ids if q not in qs]
        checks.append({'text': screen_signs(words(line)), 'questions': qs, 'mapped': bool(qs),
                       'answered': check_answered(case, origins, qs)})
    # issue 95: the separating check of each change named under "What changed before it
    # started" joins the list (no question in the form; never a repeat); no score moves
    for text in bhist.checks(obs, [c['text'] for c in checks]):
        checks.append({'text': text, 'questions': [], 'mapped': False, 'answered': False,
                       'from_history': True})
    out = {
        'schema': SCHEMA, 'schema_revision': SCHEMA_REVISION, 'status': result['status'],
        'status_words': 'Screening result from a model that has not been compared with plant '
                        'data. It gives a shortlist of causes that fit what you entered, not a '
                        'finding.',
        'case_name': result.get('case_name'), 'synthetic': result.get('synthetic'),
        'headline': _headline(result, causes, missing_first),
        'family': family, 'causes': causes, 'shortlist_ids': shortlist,
        'other_family_ids': other,
        'score_scale': {'min': min(c['score'] for c in causes),
                        'max': max(c['score'] for c in causes),
                        'note': 'Score = points for what fits minus points for what speaks '
                                'against (an ordinal tally of fit, not a measure of how likely '
                                'a cause is).'},
        'next_checks': checks,
        # issue 95 (revision 9): "What changed before it started", published cases of each
        # change named; None when nothing was ticked or answered yes
        'history_view': bhist.view(obs),
        'trust': _trust(result, causes, origins, own, asked, answered),
        'ask_first': {'asked': asked, 'answered': answered, 'missing': missing_first},
        'flags_plain': _flags_plain(result),
        'notes_screen': trust_notes(_flags_plain(result)),
        'strip_view': _strip_view(result),
        'along_view': _along_view(result, names),
        'gauge_view': _gauge_view(result),
        'temperature_view': _temperature_view(result),
        'shapemeter_view': _shapemeter_view(result),
        'temperature_flatness_view': _temperature_flatness_view(result),
        'friction_view': _friction_view(result, case),
        'roll_profile_view': _roll_profile_view(result),
        'gauge_sensor_view': _gauge_sensor_view(result),
        'roll_gap_model_view': _roll_gap_model_view(result),
        'friction_records_view': _friction_records_view(result),
        'route_friction_view': _route_friction_view(result),
        'heat_share_view': _heat_share_view(result),
        'roll_surface_view': _roll_surface_view(result),
        'flow_stress_view': _flow_stress_view(result),
        'control_loop_view': _control_loop_view(result),
        'step_test_view': _step_test_view(result),
        'hot_stripe_view': _hot_stripe_view(result, case),
        'feedback_check_view': _feedback_check_view(result),
        'waves_view': _waves_view(result, case),
        'coil_view': _coil_view(result),
        'alignment_view': _alignment_view(result),
        'gauge_loop_view': _gauge_loop_view(result),
        'mill_limits_view': _mill_limits_view(result),
        'roll_stack_view': _roll_stack_view(result),
        'roll_set_view': roll_set_view(result),          # SPEC30 package 10
        'recipe_view': _recipe_view(result),
        # SPEC29 package 18: the spray coefficient's reference bands (None without them)
        'spray_bands': spray_bands_view(result),
        'not_assessable': _not_assessable(result, causes),
        'roll_gap_failed': bool(result.get('bite_error')),
        'limitations': list(STANDING_LIMITATIONS),
        'engine_limitations': [clean(x) for x in result.get('limitations') or []],
        'pass': {k: result['inputs']['pass'][k] for k in ('entry_thickness_m',
                                                          'exit_thickness_m', 'width_m',
                                                          'exit_speed_m_s')},
        'product': result['inputs']['material'].get('product'),
    }
    names, codes = pass_names(result['inputs'])
    pn, pc = proposed_pass_names(result)          # SPEC27 package 7: the proposed passes
    names.update(pn)
    codes.update({k: v for k, v in pc.items() if k not in codes})
    for k in PASS_VIEWS:
        out[k] = _rename_passes(out[k], names, codes)
    # SPEC28 package 8: the pass views' charts, from the passes as named on the screen; beside
    # the views (every number of a view is a number of the result; a chart's are in its axes'
    # units)
    out['pass_view_charts'] = {'gauge': gauge_charts(out['gauge_view']),
                               'temperature': temperature_chart(out['temperature_view'])}
    out['addon_cards'], out['addon_more'] = _cards_and_more(out, result, case)
    try:
        status = addon_status(case if case is not None else result['inputs'])
    except (KeyError, TypeError, ValueError, AttributeError):
        status = None
    out['addon_sections'] = addon_sections(out['addon_cards'], status)
    out = _screen_walk(out, screen_text)
    json.dumps(out, allow_nan=False)
    return out


FAULT_TRUST_RULE = ('For every kind of fault but bands the trust level is Low: the list comes from '
                    'published rules, no model decides which cause fits and nothing has been '
                    'compared with plant data.')
FAULT_STATUS_WORDS = ('A list of causes from published rules, not a model and not a finding: '
                      'it says which causes the answers fit.')


def fault_summary(result, case=None):
    """Issue 95 (ranks 2, 6 and 8): the plain summary of a result that is not bands (``band_faults``):
    the headline, the rule rows as a shortlist without scores, the history block, what to check
    next, trust Low. ``fault_kind`` and ``fault_view`` mark it (revision 10); the band views are
    absent. Every row is the result's own; nothing is recomputed."""
    view = result['fault_view']
    obs = result['inputs']['observation']
    rows = []
    for x in view['rows']:
        n = len(x['sources'])
        comp = x.get('computed')
        rows.append({
            'id': x['id'], 'name': x['name'], 'standing': x['standing'],
            'standing_words': x['standing_words'], 'speaks_for': list(x['speaks_for']),
            'speaks_against': list(x['speaks_against']), 'check': x['check'],
            'mechanism': x['mechanism'], 'note': x['note'],
            'sources_line': (f'From {n} published source{"s" if n != 1 else ""}, named in the '
                             'report'),
            'computed_lines': list(comp['lines']) if comp else [],
            'computed_note': comp.get('note', '') if comp else ''})
    checks = [{'text': t, 'questions': [], 'mapped': False, 'answered': False,
               'from_faults': True} for t in bfault.checks(view)]
    for text in bhist.checks(obs, [c['text'] for c in checks]):
        checks.append({'text': text, 'questions': [], 'mapped': False, 'answered': False,
                       'from_history': True})
    flags = _flags_plain(result)
    out = {
        'schema': SCHEMA, 'schema_revision': SCHEMA_REVISION, 'status': result['status'],
        'status_words': FAULT_STATUS_WORDS,
        'case_name': result.get('case_name'), 'synthetic': result.get('synthetic'),
        'headline': {'text': bfault.headline(view)},
        'fault_kind': view['kind'], 'fault_kind_words': view['kind_words'],
        'fault_view': {'kind': view['kind'], 'kind_words': view['kind_words'],
                       'statement': view['statement'], 'best_id': view['best_id'],
                       'rows': rows},
        'next_checks': checks,
        'history_view': bhist.view(obs),
        'trust': {'level': 'LOW', 'levels': list(TRUST_LEVELS), 'step': 1,
                  'reasons': [{'cap': 'LOW', 'text': bfault.trust_reason(view['kind'])}],
                  'rule': FAULT_TRUST_RULE, 'status': STATUS,
                  'status_words': 'Published rules, not compared with plant data.'},
        'flags_plain': flags, 'notes_screen': trust_notes(flags),
        'roll_gap_failed': False,
        'limitations': list(result.get('limitations') or bfault.LIMITATIONS),
        'pass': {k: result['inputs']['pass'][k] for k in ('entry_thickness_m',
                                                          'exit_thickness_m', 'width_m',
                                                          'exit_speed_m_s')},
        'product': result['inputs']['material'].get('product'),
    }
    out = _screen_walk(out, screen_text)
    json.dumps(out, allow_nan=False)
    return out


def compare_summaries(old, new):
    """What changed between two summaries, in words (rank and standing per cause)."""
    before = {c['id']: c for c in old['causes']}
    changes = []
    for c in new['causes']:
        b = before.get(c['id'])
        if b is None:
            continue
        if b['standing'] != c['standing'] or b['rank'] != c['rank'] or b['score'] != c['score']:
            parts = []
            if b['standing'] != c['standing']:
                parts.append(f'{b["standing_words"]} -> {c["standing_words"]}')
            if b['rank'] != c['rank']:
                parts.append(f'place {b["rank"]} -> {c["rank"]}')
            if b['score'] != c['score']:
                parts.append(f'score {b["score"]} -> {c["score"]}')
            changes.append({'id': c['id'], 'name': c['name'],
                            'standing_before': b['standing'], 'standing_after': c['standing'],
                            'rank_before': b['rank'], 'rank_after': c['rank'],
                            'score_before': b['score'], 'score_after': c['score'],
                            'text': f'{c["name"]}: ' + '; '.join(parts)})
    trust = None
    if old['trust']['level'] != new['trust']['level']:
        trust = f'Trust level {old["trust"]["level"]} -> {new["trust"]["level"]}'
    return {'changes': changes, 'trust': trust,
            'text': ('; '.join(x['text'] for x in changes[:6]) if changes
                     else 'The shortlist did not change.'),
            'line': change_line(old, new)}
