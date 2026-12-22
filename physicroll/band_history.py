"""What changed before it started (issue 95, rank 1): history questions in "Find causes".

Published cases, not a model. The cause finder asks what tests did (a roll change, cleaning the
wipers, a speed change); this module holds what the person can say about what changed BEFORE the
problem started, and the published cases for each change: the defects reported after it, a short
mechanism as published, the one check that separates it from other causes, and the sources with
how each was read. Standard library only; nothing here scores a cause or moves the shortlist.

Content and sources come only from two research notes of issue 95:
``docs/research/band-screening-2026-11/plant-gaps-changes-breaks-yield.md`` (Topic 1, the table of
recent changes) and ``docs/research/band-screening-2026-11/plant-gaps-equipment-automation-
downstream.md`` (Topic 1, package 1A). Every source id is registered in
``band_products`` (``band_products.sources()``; the generated ``docs/thin-gauge-products.md``
lists them). A row's read level per source is the level the note prints, never stronger than the
registry's read status for that source (PK-S16 is read in full in the note but registered as an
excerpt, so the rows say EX). Where a row rests on steel mills or on one plant, its ``note`` says
so.

The case keeps the answers as optional observation fields (``OBS_KEYS``), written only when
answered, so a case without them is the case of before, byte for byte:

- ``changes_before_start``: the ids of the ticked changes (``CHANGE_IDS``, one or more; the id
  ``NOTHING`` stands alone);
- ``started_after_break_or_pickup``, ``worse_the_longer_rolls_in``,
  ``thickness_swing_after_change_or_stop``: true, false or null.

The engine validates them (``validate_observation``) and never reads them for a score.
"""
from dataclasses import dataclass

from . import band_products as bprod

CHANGES_KEY = 'changes_before_start'
BOOL_KEYS = ('started_after_break_or_pickup', 'worse_the_longer_rolls_in',
             'thickness_swing_after_change_or_stop')
OBS_KEYS = (CHANGES_KEY,) + BOOL_KEYS
NOTHING = 'nothing_known'
NOTHING_LABEL = 'Nothing I know of'
READ_LEVELS = ('FT', 'EX', 'AB', 'VP')                # strongest first
READ_OF_STATUS = {'full_text': 'FT', 'excerpt': 'EX', 'abstract_or_snippet': 'AB',
                  'vendor_or_trade_page': 'VP'}
READ_WORDS = {'FT': 'from the full text', 'EX': 'from an excerpt', 'AB': 'from an abstract',
              'VP': 'from a vendor or trade page'}
TITLE = 'What changed before it started'
LEAD = ('These are published cases, not a model. A change that came before the problem is not '
        'proof that it started it.')
NOTHING_ALONE = '"Nothing I know of" cannot be ticked together with a change.'


@dataclass(frozen=True)
class Rule:
    """One published case: a change (or a yes to a history question) and what it is known for."""
    id: str                 # a choice id of the tick-list, or an observation key
    label: str              # the tick-list label, or the short statement of a yes
    defects: str
    mechanism: str
    check: str              # the one check that separates it from other causes
    sources: tuple          # ((source id, read level), ...)
    note: str = ''          # steel sources, one plant: said here

    @property
    def read(self):
        """The weakest read level among the row's sources."""
        return max((lvl for _, lvl in self.sources), key=READ_LEVELS.index)

    def validate(self):
        known = bprod.sources()
        for k in ('id', 'label', 'defects', 'mechanism', 'check'):
            if not isinstance(getattr(self, k), str) or not getattr(self, k).strip():
                raise ValueError(f'history rule {self.id!r}: {k} is required')
        if not self.sources:
            raise ValueError(f'history rule {self.id}: no source')
        for sid, lvl in self.sources:
            if sid not in known:
                raise ValueError(f'history rule {self.id}: unknown source {sid}')
            if lvl not in READ_LEVELS:
                raise ValueError(f'history rule {self.id}: read level {lvl!r} of {sid}')
            reg = READ_OF_STATUS.get(known[sid].read_status)
            if reg is None or READ_LEVELS.index(lvl) < READ_LEVELS.index(reg):
                raise ValueError(f'history rule {self.id}: {sid} read as {lvl}, stronger than '
                                 f'the registry ({known[sid].read_status})')
        return self

    def to_dict(self):
        return {'id': self.id, 'label': self.label, 'defects': self.defects,
                'mechanism': self.mechanism, 'check': self.check,
                'sources': [{'id': s, 'read': lvl, 'read_words': READ_WORDS[lvl]}
                            for s, lvl in self.sources],
                'read': self.read, 'read_words': READ_WORDS[self.read], 'note': self.note}


# --------------------------------------------------------------------------- the tick-list
# plant-gaps-changes-breaks-yield.md, Topic 1 (a), one row per option of the question (the note's
# rows for an oil change, other oils entering the oil and an oil-type change are one option here;
# the grinder row and the roll change itself are the work-roll option)
CHANGES = (
    Rule('work_rolls_changed', 'Work rolls changed or reground',
         'Chatter-like marks, feed lines or spirals from grinding; scratches; pinholes and less '
         'gloss from a rough roll; poor shape on the first coils.',
         'A grinder fault (wheel balance, spindle bearings, dressing, steady rests) marks the '
         'roll before it goes in; grinding debris left on a roll breaks foil; new rolls give '
         'poor shape until they warm.',
         'It starts with the new rolls and leaves with them; the mark spacing matches the roll '
         'circumference.',
         (('PG-BUF', 'VP'), ('PG-VIB', 'VP'), ('PG-YI', 'EX'), ('PG-LIY15', 'EX')),
         'Grinder fault tables from a wheel maker; one aluminium cold mill case; the warm-up '
         'figures from one plant.'),
    Rule('backup_rolls_changed', 'Backup rolls changed',
         'A thickness ripple once per backup-roll turn; marks at the backup-roll spacing; a '
         'spalled band printed through the work roll onto the strip.',
         'A backup roll can run out of round, also from uneven heat after a change or a stop; at '
         'one aluminium mill a spalled band on a backup roll printed onto the work roll and the '
         'strip.',
         'The ripple or mark spacing matches one backup-roll turn and goes with that roll.',
         (('TM-LC18', 'VP'), ('GP-R12', 'VP')),
         'Vendor and trade pages; the spalled band is one mill.'),
    Rule('oil_changed', 'Rolling oil changed, topped up or additive added',
         'Herringbone; breaks; skidding; a dull or streaky surface; stains after annealing.',
         'Film strength and thickness move with the additive level, the viscosity and the oil '
         'temperature; other oils or water in the rolling oil raise stains.',
         'Oil laboratory values (viscosity, additive, ash, water) against the last good ones; '
         'the defect is on every coil of this mill and not on a second mill.',
         (('PK-S16', 'EX'), ('PG-MAK', 'EX'), ('PG-YAL10', 'EX'), ('PG-ALC26', 'VP')),
         'The temperature and additive windows are one plant each (a foil plant; a sheet mill).'),
    Rule('oil_filter_changed', 'Oil filter changed',
         'Pinholes; rolled-in particles; smudge; breaks; roll marks.',
         'Filter aid can reach the strip (a filter-aid particle was found in a pinhole); the '
         'oil is dirtiest just after a new filter cycle starts.',
         'Defects against the hours since the filter cycle began; a particle count or ash test '
         'before and after the change.',
         (('TM-LB15', 'EX'), ('PG-YI', 'EX'), ('PG-US423', 'EX'), ('PG-ADK95', 'AB')),
         ''),
    Rule('other_stock', 'Stock from another supplier, cast or route',
         'Breaks; pinholes; roll marks and unplanned roll changes; edge cracks; thickness '
         'variation; bands that follow the coil.',
         'Inclusions and grain-refiner clusters open up in thin strip; cast edge cracks grow '
         'when the trim does not remove them; hardness varying round the incoming coil gives '
         'a thickness ripple once per coil turn.',
         'It follows the cast or lot, not the mill: the same lot shows it on another mill.',
         (('PK-S16', 'EX'), ('PG-YI', 'EX'), ('PG-YANG25', 'EX'), ('TM-LC18', 'VP')),
         'The numbers (breaks halved, pinholes cut with cleaner metal) are from one plant.'),
    Rule('spray_work', 'Work on sprays or nozzles',
         'Bands along the strip; edge wave; build-up at the coil edges.',
         'A blocked edge nozzle lets the roll end run hot and gives edge wave.',
         'The band sits at a fixed place across the width and follows the cooling zones '
         'switching.',
         (('PG-LI19', 'EX'),),
         'One source for the event; the nozzle questions of the app cover the rest.'),
    Rule('mechanical_work', 'Work on bearings, chocks, drives, hydraulics or reels',
         'Chatter; a thickness ripple; breaks; false break trips.',
         'Chock play, worn spindle couplings, a faulty servo valve, or a tension setting that '
         'drops in a speed change.',
         'The mark or ripple frequency matches the part that was worked on; one side only, or '
         'only in speed changes.',
         (('PG-PIM22', 'AB'), ('PG-KROT', 'EX'), ('PG-CHE19', 'EX'), ('PG-SENDZ', 'EX')),
         'From steel mills only.'),
    Rule('settings_changed', 'Speed, reduction or tension changed',
         'Heat bulges; diagonal marks; pinholes; herringbone; creases and splits.',
         'Reductions above 60 % gave heat bulges and diagonal marks; pinholes rose with speed or '
         'back tension; too little back tension lets folds into the roll gap.',
         'The defect goes when the setting is stepped back.',
         (('PG-LIY15', 'EX'), ('PG-DEF', 'EX'), ('PK-S16', 'EX')),
         'The reduction and speed figures are from one plant.'),
    Rule('wider_after_narrower', 'Wider strip after narrower',
         'Lines along the strip at the edges of the narrower strip.',
         'Going from narrow to wide strip after a long campaign without a roll change.',
         'The lines sit at the edges of the narrower strip rolled before.',
         (('PK-S16', 'EX'),),
         'One plant.'),
    Rule('cold_or_damp', 'Cold or damp weather, or a coil stored or shipped cold',
         'Water stain at the coil edges and outer wraps; herringbone in the cold season.',
         'Water condenses on metal that is colder than the dew point of the hall air.',
         'The stain sits at the edges and outer wraps of coils that waited or travelled, and '
         'follows the dates.',
         (('PG-AAWS', 'EX'), ('PG-AATR7', 'EX'), ('PK-S16', 'EX'), ('WE-HB12', 'VP')),
         'Good for water stain; herringbone in the cold season is one producer\'s report.'),
)
CHANGE_IDS = tuple(r.id for r in CHANGES) + (NOTHING,)
CHANGE_CHOICES = tuple((r.id, r.label) for r in CHANGES) + ((NOTHING, NOTHING_LABEL),)

# --------------------------------------------------------------------------- the yes / no
# plant-gaps-equipment-automation-downstream.md, Topic 1, package 1A (RG5, GP-R12, GP-R13,
# TM-LC18, PK-S16) and the roll-life rows of its section (a)
HISTORY = (
    Rule('started_after_break_or_pickup', 'Started after a strip break, a wrap or a pick-up',
         'Marks repeating at a roll\'s spacing; spalling of a roll; a band printed from the '
         'backup roll.',
         'A break, skid or pick-up overheats the roll locally; the heat shock can start '
         'spalling. One aluminium mill changed rolls 26 times for pick-up against 5 times for '
         'scratches.',
         'The mark spacing matches one roll circumference; test the roll (eddy current) before '
         'it goes back in.',
         (('GP-R12', 'VP'), ('RG5', 'EX'), ('GP-R13', 'VP')),
         'One aluminium mill; trade pages and one patent.'),
    Rule('worse_the_longer_rolls_in', 'Gets worse the longer the rolls are in',
         'Loss of grip and a lower top speed as the roll finish wears; roll-borne marks from '
         'roll fatigue.',
         'At one foil plant a polished roll lost 30 % of its top speed in 8 to 12 h, a chromed '
         'roll 10 % in 36 h; at one can-stock mill the roughness fell fast and the roll lost '
         'grip.',
         'It goes after the next work-roll change and comes back with the roll hours.',
         (('PK-S16', 'EX'), ('GP-R2', 'EX'), ('GP-R13', 'VP')),
         'One plant each.'),
    Rule('thickness_swing_after_change_or_stop',
         'A thickness swing after a roll change or a stop that fades',
         'A thickness ripple once per backup-roll turn.',
         'A backup roll warmed unevenly after a change or a stop runs out of round until its '
         'heat evens out.',
         'The ripple period is one backup-roll turn and it fades as the roll warms.',
         (('TM-LC18', 'VP'),),
         'A vendor page.'),
)
RULES = CHANGES + HISTORY
RULE_BY_ID = {r.id: r for r in RULES}


def _validate_rules():
    ids = [r.id for r in RULES] + [NOTHING]
    if len(ids) != len(set(ids)):
        raise ValueError('history rule ids must be unique')
    if tuple(r.id for r in HISTORY) != BOOL_KEYS:
        raise ValueError('the yes / no rules follow BOOL_KEYS')
    for r in RULES:
        r.validate()


_validate_rules()


# --------------------------------------------------------------------------- the case
def validate_observation(ob):
    """The history fields of a case's ``observation`` that are given (absent, null or an empty
    list: left out, so a case without them validates to the same dict as before). Raises
    ValueError."""
    out = {}
    ch = ob.get(CHANGES_KEY)
    if ch is not None and ch != []:
        if not isinstance(ch, list) or not all(isinstance(x, str) for x in ch):
            raise ValueError(f'observation.{CHANGES_KEY} must be a list of change ids or null')
        bad = [x for x in ch if x not in CHANGE_IDS]
        if bad:
            raise ValueError(f'observation.{CHANGES_KEY}: unknown change {bad[0]!r}; one of '
                             f'{CHANGE_IDS}')
        if len(set(ch)) != len(ch):
            raise ValueError(f'observation.{CHANGES_KEY}: a change is listed twice')
        if NOTHING in ch and len(ch) > 1:
            raise ValueError(f'observation.{CHANGES_KEY}: {NOTHING!r} stands alone')
        out[CHANGES_KEY] = [x for x in CHANGE_IDS if x in ch]        # the question's order
    for k in BOOL_KEYS:
        v = ob.get(k)
        if v is not None:
            if not isinstance(v, bool):
                raise ValueError(f'observation.{k} must be true, false or null')
            out[k] = v
    return out


# the check of each rule as the first screen shows it (issue 88): verb first, one action, at
# most 16 words; the rule's own ``check`` stays the full text
SHORT_CHECKS = {
    'work_rolls_changed': 'Compare the mark spacing with the work-roll circumference.',
    'backup_rolls_changed': 'Compare the ripple or mark spacing with one backup-roll turn.',
    'oil_changed': 'Compare the oil laboratory values with the last good ones.',
    'oil_filter_changed': 'Compare the defects with the hours since the filter cycle began.',
    'other_stock': 'See whether the same lot shows it on another mill.',
    'spray_work': 'See whether the band follows the cooling zones switching.',
    'mechanical_work': 'Compare the mark or ripple frequency with the part that was worked on.',
    'settings_changed': 'Step the setting back and see whether the defect goes.',
    'wider_after_narrower': 'Compare the lines with the edges of the narrower strip rolled '
                            'before.',
    'cold_or_damp': 'See whether the stain sits at the edges and outer wraps of coils that '
                    'waited.',
    'started_after_break_or_pickup': 'Compare the mark spacing with one roll circumference.',
    'worse_the_longer_rolls_in': 'See whether it goes after the next work-roll change.',
    'thickness_swing_after_change_or_stop': 'Compare the ripple period with one backup-roll '
                                            'turn.',
}


def named(observation):
    """The rules the answers name, in the question's order: each ticked change (never
    "Nothing I know of"), then each history question answered yes."""
    ob = observation if isinstance(observation, dict) else {}
    ticked = ob.get(CHANGES_KEY) or []
    out = [r for r in CHANGES if r.id in ticked]
    return out + [r for r in HISTORY if ob.get(r.id) is True]


def view(observation):
    """The result block "What changed before it started", or None when nothing was ticked or
    answered yes ("Nothing I know of" alone shows nothing)."""
    rules = named(observation)
    if not rules:
        return None
    return {'title': TITLE, 'lead': LEAD, 'rows': [r.to_dict() for r in rules]}


def checks(observation, already=()):
    """The separating check of each named rule, without repeats (nor a text in ``already``)."""
    out, seen = [], set(already)
    for r in named(observation):
        if r.check not in seen:
            seen.add(r.check)
            out.append(r.check)
    return out
