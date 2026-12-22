"""What kind of fault is it? (issue 95, rank 2): holes and edge faults in "Find causes".

Published rules, not a model. Step 1 of "Find causes" starts with one question, "What kind of
fault is it?". Bands, stripes or repeating marks (the answer when nothing is chosen) lead to
the band screening as before; every other kind (``KINDS``) asks a short set of its own questions
and is answered here, from rule rows held as data: for each cause, the answers that support it,
the answers that contradict it, the one check that separates it, a short mechanism as published,
the sources with how each was read, a note where the basis is one study, one plant or our own
reading, and which part (if any) is computed from what the engine already has. Nothing here
scores a band cause, predicts a count or runs a model; the band screening is not run for these
kinds (``band_diagnosis.diagnose`` hands the case to ``result`` before any band section).

Standing of a cause (``standing``): "does not fit" when an answer contradicts it; "fits" when an
answer supports it and none contradicts; "open" otherwise. An unanswered question never counts
against a cause. The cause that fits best is the one fitting cause with the most supporting
answers; when two or more share that count, or none fits, no cause is singled out.

Content and sources come only from ``docs/research/band-screening-2026-11/other-defects-and-
nip.md`` (Part A1 holes, A2 edges, C3 "Kind H" and "Kind E"), with the two earlier ids that its
rows cite (TM-LB15, PQF-SHEN18, WE-LU07). Every source id is registered in ``band_products``;
a row's read level per source is never stronger than the registry's (as in ``band_history``).

The case keeps the answers as optional observation fields (``OBS_KEYS``), written only when
answered, so a case without them is the case of before, byte for byte: ``fault_kind`` (absent
or ``'bands'``: the band path) and the kind questions below. Reused answers are read where they
already live: ``pitch_observations``, ``disappears_after_work_roll_change``,
``worse_at_thinner_gauge``, ``visible_only_after_tension_release`` and the doubled pass
(``material.final_pass_doubled``).
"""
from dataclasses import dataclass
import math

from . import band_history as bhist
from . import band_products as bprod
from . import band_signatures as bs

KIND_KEY = 'fault_kind'
BANDS = 'bands'
KINDS = (
    (BANDS, 'Bands, stripes or repeating marks'),
    ('holes', 'Holes (light shows through)'),
    ('edge', 'Edge faults (cracks, burr, raised edge)'),
)
KIND_IDS = tuple(k for k, _ in KINDS)
KIND_WORDS = dict(KINDS)
KIND_SHORT = {BANDS: 'bands', 'holes': 'holes', 'edge': 'edge faults'}

# the kind questions: observation key -> (kind, answer type, choices)
EDGE_TYPES = (('cracks', 'Cracks'), ('burr', 'Burr'), ('raised_edge', 'A raised edge on the coil'))
EDGE_SIDES = (('one', 'One edge'), ('both', 'Both edges'))
KIND_QUESTIONS = {
    'particle_at_hole': ('holes', 'bool', ()),
    'holes_larger_than_0_2_mm': ('holes', 'bool', ()),
    'holes_same_place_both_sheets': ('holes', 'bool', ()),
    'edge_fault_type': ('edge', 'choice', EDGE_TYPES),
    'edge_fault_sides': ('edge', 'choice', EDGE_SIDES),
    'edge_trimmed_since_anneal': ('edge', 'bool', ()),
    'burr_same_face_whole_coil': ('edge', 'bool', ()),
}
OBS_KEYS = (KIND_KEY,) + tuple(KIND_QUESTIONS)
# answers read where they already live (observation keys, and the doubled pass of the material)
REUSED = ('pitch_observations', 'disappears_after_work_roll_change', 'worse_at_thinner_gauge',
          'visible_only_after_tension_release')
DOUBLED = 'material.final_pass_doubled'
GIVEN = 'given'                          # a condition on a list: at least one entry given

READ_LEVELS = bhist.READ_LEVELS
READ_OF_STATUS = bhist.READ_OF_STATUS
READ_WORDS = bhist.READ_WORDS
STANDINGS = ('fits', 'open', 'does_not_fit')
STANDING_WORDS = {'fits': 'Fits', 'open': 'Open', 'does_not_fit': 'Does not fit'}
STATEMENT = ('A list from published rules, not a model and not a finding. A cause stays open '
             'until an answer speaks for or against it; "Don\'t know" never counts against one.')
TRUST_REASON = 'Published rules, no model; nothing compared with plant data.'
NO_SINGLE = 'Your answers do not single out one cause.'
SLIP_NOTE = ('Forward slip is not computed here (taken as zero); the match allows 8 % either '
             'way.')

# the words of an answer, for "speaks for" and "speaks against" (key, value) -> words
ANSWER_WORDS = {
    ('pitch_observations', GIVEN): 'the holes repeat at a measured spacing',
    ('disappears_after_work_roll_change', True): 'they went after a work-roll change',
    ('disappears_after_work_roll_change', False): 'they stayed after a work-roll change',
    ('worse_at_thinner_gauge', True): 'more of them at thinner exit gauge',
    ('worse_at_thinner_gauge', False): 'no more of them at thinner exit gauge',
    ('particle_at_hole', True): 'a particle or dark rim at the hole',
    ('particle_at_hole', False): 'no particle or dark rim at the hole',
    ('holes_larger_than_0_2_mm', True): 'holes larger than 0.2 mm',
    ('holes_larger_than_0_2_mm', False): 'holes not larger than 0.2 mm',
    ('holes_same_place_both_sheets', True): 'at the same place on both sheets',
    ('holes_same_place_both_sheets', False): 'not at the same place on both sheets',
    (DOUBLED, True): 'the pass is rolled doubled',
    (DOUBLED, False): 'the pass is rolled as a single sheet',
    ('edge_fault_type', 'cracks'): 'cracks',
    ('edge_fault_type', 'burr'): 'burr',
    ('edge_fault_type', 'raised_edge'): 'a raised edge on the coil',
    ('edge_fault_sides', 'one'): 'on one edge',
    ('edge_fault_sides', 'both'): 'on both edges',
    ('edge_trimmed_since_anneal', True): 'the edge was trimmed since the last anneal',
    ('edge_trimmed_since_anneal', False): 'the edge was not trimmed since the last anneal',
    ('burr_same_face_whole_coil', True): 'the burr is on the same face along the coil',
    ('burr_same_face_whole_coil', False): 'the burr changes face along the coil',
    ('visible_only_after_tension_release', True): 'seen only on the coil or after the mill',
    ('visible_only_after_tension_release', False): 'seen in the mill',
}
COMPUTED = ('roll_pitch', 'route_reduction')


@dataclass(frozen=True)
class Rule:
    """One published cause of a fault kind, with the answers for and against it."""
    kind: str
    id: str
    name: str
    supports: tuple         # ((answer key, value), ...): an answer equal to it speaks for
    contradicts: tuple      # ((answer key, value), ...): an answer equal to it speaks against
    check: str              # the one check that separates it
    mechanism: str
    sources: tuple          # ((source id, read level), ...)
    note: str = ''          # one study, one plant, a laboratory, our own reading: said here
    computed: str = ''      # '' or one of COMPUTED

    @property
    def read(self):
        return max((lvl for _, lvl in self.sources), key=READ_LEVELS.index)

    def validate(self):
        known = bprod.sources()
        if self.kind not in KIND_IDS or self.kind == BANDS:
            raise ValueError(f'fault rule {self.id!r}: unknown kind {self.kind!r}')
        for k in ('id', 'name', 'check', 'mechanism'):
            if not isinstance(getattr(self, k), str) or not getattr(self, k).strip():
                raise ValueError(f'fault rule {self.id!r}: {k} is required')
        for cond in self.supports + self.contradicts:
            if cond not in ANSWER_WORDS:
                raise ValueError(f'fault rule {self.id}: no words for the answer {cond!r}')
            key = cond[0]
            if key in KIND_QUESTIONS and KIND_QUESTIONS[key][0] != self.kind:
                raise ValueError(f'fault rule {self.id}: {key} is a question of another kind')
        if set(self.supports) & set(self.contradicts):
            raise ValueError(f'fault rule {self.id}: an answer both supports and contradicts')
        if self.computed and self.computed not in COMPUTED:
            raise ValueError(f'fault rule {self.id}: unknown computed part {self.computed!r}')
        if not self.sources:
            raise ValueError(f'fault rule {self.id}: no source')
        for sid, lvl in self.sources:
            if sid not in known:
                raise ValueError(f'fault rule {self.id}: unknown source {sid}')
            if lvl not in READ_LEVELS:
                raise ValueError(f'fault rule {self.id}: read level {lvl!r} of {sid}')
            reg = READ_OF_STATUS.get(known[sid].read_status)
            if reg is None or READ_LEVELS.index(lvl) < READ_LEVELS.index(reg):
                raise ValueError(f'fault rule {self.id}: {sid} read as {lvl}, stronger than '
                                 f'the registry ({known[sid].read_status})')
        return self


_CRACKS, _BURR, _RAISED = (('edge_fault_type', v) for v in ('cracks', 'burr', 'raised_edge'))
_PITCH = ('pitch_observations', GIVEN)

# --------------------------------------------------------------------------- holes (C3, Kind H)
HOLES = (
    Rule('holes', 'roll_hole', 'Roll hole from a bruised roll',
         (_PITCH, ('holes_larger_than_0_2_mm', True), ('disappears_after_work_roll_change', True)),
         (),
         'Compare the hole spacing with the circumference of each roll.',
         'A foreign body bruised the roll, or the incoming stock already had the holes. Roll '
         'holes are larger than 0.2 mm and come at regular intervals.',
         (('OD-GB4', 'FT'), ('OD-GAG', 'EX'), ('OD-KD07', 'EX')),
         note='No answer counts against it: small holes can also repeat at a roll, and holes '
              'that stay after a work-roll change can come from another roll (our reading).',
         computed='roll_pitch'),
    Rule('holes', 'inclusion', 'Inclusion from the melt, filter aid or dust',
         (('particle_at_hole', True), ('worse_at_thinner_gauge', True)),
         (('particle_at_hole', False), _PITCH),
         'Look at the particle under a microscope and test its chemistry; count the holes '
         'before and after a filter change.',
         'Particles carried in the metal or the oil (grain-refiner clusters, filter earth, dirt, '
         'oxide films) open as holes in thin foil.',
         (('OD-KD07', 'EX'), ('TM-LB15', 'EX')),
         'The particle types are from one study of twin-roll-cast foil; "more at thinner gauge" '
         'is read from the published check "count against gauge from one cast".'),
    Rule('holes', 'overload', 'Overload cracks from a heavy pass',
         (('particle_at_hole', False), ('holes_larger_than_0_2_mm', False)),
         (('particle_at_hole', True), ('holes_larger_than_0_2_mm', True), _PITCH),
         'Lower the reduction of the pass and count the holes again.',
         'Small surface cracks of an overloaded pass open as very many tiny holes (5 to 20 µm, '
         'a few thousand per m²).',
         (('OD-KD07', 'EX'),),
         'One study, twin-roll-cast 1200 foil.'),
    Rule('holes', 'matt_valley', 'Matt-side valley meeting an oil pit',
         ((DOUBLED, True), ('particle_at_hole', False)),
         ((DOUBLED, False), ('particle_at_hole', True)),
         'Measure the matt-side roughness; check the doubling oil.',
         'In doubled foil an oil pit on the bright side meets a deep valley on the matt side, and '
         'the foil tears through under the two tensions.',
         (('PQF-SHEN18', 'AB'), ('OD-NIE21', 'EX')),
         'From an abstract and a review.'),
    Rule('holes', 'scratch_print', 'A scratch on one sheet printed through',
         ((DOUBLED, True), ('holes_same_place_both_sheets', True)),
         ((DOUBLED, False), ('holes_same_place_both_sheets', False)),
         'Look for a ladder pattern inside the mark.',
         'In a doubled pass a scratch on one sheet presses through the other, so the holes sit '
         'at the same place on both sheets.',
         (('OD-KD07', 'EX'),),
         'One study.'),
    Rule('holes', 'gas_channel', 'Gas channel in the stock',
         (), (),
         'Look for a crushed stripe along rolling before the split; see whether it follows the '
         'mother coil.',
         'A gas channel in the stock rolls out as a crushed stripe along rolling, which later '
         'splits.',
         (('OD-GB4', 'FT'),),
         'No question here speaks to it.'),
)

# --------------------------------------------------------------------------- edges (C3, Kind E)
EDGES = (
    Rule('edge', 'ductility', 'Edge ductility used up (cracked edge not trimmed)',
         (_CRACKS, ('edge_trimmed_since_anneal', False)),
         (_BURR, _RAISED, ('edge_trimmed_since_anneal', True)),
         'Work out the reduction since the last trim or anneal.',
         'Too much reduction since the last anneal, or a cracked edge left on, uses up what the '
         'edge can take, and it splits lengthwise.',
         (('OD-GB4', 'FT'), ('OD-GB3', 'FT')),
         'No crack threshold is published for foil alloys.', computed='route_reduction'),
    Rule('edge', 'edge_tension', 'Roll profile puts tension on the edge',
         (_CRACKS,),
         (_BURR, _RAISED),
         'Read the flatness at the edge: a tight edge points here.',
         'Roll-profile control that leaves the edge tight pulls it in tension, and it cracks.',
         (('OD-GB4', 'FT'),)),
    Rule('edge', 'trim_knife', 'Trim knife dull or badly set',
         (_CRACKS, ('edge_fault_sides', 'one')),
         (_BURR, _RAISED),
         'Compare the crack spacing with the trim-knife circumference.',
         'A dull or badly set trim knife leaves a notched edge that cracks on.',
         (('OD-GB4', 'FT'),),
         '"One edge" is read here as one knife: our reading, not a published rule.'),
    Rule('edge', 'burr_knife', 'Burr from one knife: dull, clearance or overlap',
         (_BURR, ('burr_same_face_whole_coil', True), ('edge_fault_sides', 'one')),
         (_CRACKS, _RAISED, ('burr_same_face_whole_coil', False)),
         'Measure the clearance and overlap of the knife on the burr face.',
         'Burr rises abruptly above a critical knife clearance; too much overlap also raises it. '
         'The face that carries the burr tells which knife.',
         (('WE-LU07', 'EX'), ('OD-MA06', 'AB')),
         'Laboratory slitting of sheet 0.2 mm and thicker; no burr data below 0.2 mm. "One '
         'edge" is read here as one knife.'),
    Rule('edge', 'raised_edge', 'Raised edge building up on the coil',
         (_RAISED, ('visible_only_after_tension_release', True)),
         (_CRACKS, _BURR),
         'Measure the coil diameter at the edge against the middle.',
         'Burr, a turned edge or a thick edge builds up lap on lap as the coil is wound.',
         (('OD-AA', 'FT'),),
         '"Seen only on the coil" is read from the definition (a build-up in rewinding).'),
)
RULES = HOLES + EDGES
RULE_BY_ID = {r.id: r for r in RULES}


def rules_of(kind):
    return tuple(r for r in RULES if r.kind == kind)


def _validate_rules():
    ids = [r.id for r in RULES]
    if len(ids) != len(set(ids)):
        raise ValueError('fault rule ids must be unique')
    for r in RULES:
        r.validate()


_validate_rules()


# --------------------------------------------------------------------------- the case
def validate_observation(ob):
    """The fault-kind fields of a case's ``observation`` that are given (absent, null, or a kind
    of ``'bands'``: left out, so a case without them validates to the same dict as before).
    Raises ValueError."""
    out = {}
    k = ob.get(KIND_KEY)
    if k is not None and k != BANDS:
        if k not in KIND_IDS:
            raise ValueError(f'observation.{KIND_KEY} must be one of {KIND_IDS} or null')
        out[KIND_KEY] = k
    for key, (_, typ, choices) in KIND_QUESTIONS.items():
        v = ob.get(key)
        if v is None:
            continue
        if typ == 'bool' and not isinstance(v, bool):
            raise ValueError(f'observation.{key} must be true, false or null')
        if typ == 'choice' and v not in [c for c, _ in choices]:
            raise ValueError(f'observation.{key} must be one of '
                             f'{tuple(c for c, _ in choices)} or null')
        out[key] = v
    return out


def kind_of(case):
    """The fault kind of a case: ``'bands'`` when none is given."""
    ob = (case or {}).get('observation') if isinstance(case, dict) else None
    k = ob.get(KIND_KEY) if isinstance(ob, dict) else None
    return k if k in KIND_IDS else BANDS


def answers(case):
    """{answer key: value} of what the rules read (None when not answered)."""
    ob = case.get('observation') or {}
    out = {k: ob.get(k) for k in tuple(KIND_QUESTIONS) + REUSED}
    out['pitch_observations'] = GIVEN if ob.get('pitch_observations') else None
    out[DOUBLED] = (case.get('material') or {}).get('final_pass_doubled')
    return out


def standing(rule, ans):
    """(standing, [answers for], [answers against]) of one rule."""
    pro = [c for c in rule.supports if ans.get(c[0]) is not None and ans.get(c[0]) == c[1]]
    con = [c for c in rule.contradicts if ans.get(c[0]) is not None and ans.get(c[0]) == c[1]]
    st = 'does_not_fit' if con else 'fits' if pro else 'open'
    return st, pro, con


# --------------------------------------------------------------------------- computed parts
_ROLL_GROUPS = ('work_roll', 'backup_roll', 'deflector_roll', 'ironing_roll', 'entry_roll')


def _mm(x):
    return f'{x * 1e3:.4g} mm'


def roll_pitch(case, mill):
    """Which roll's circumference each measured hole spacing fits, with the pitch matcher of
    ``band_signatures`` (one turn of the work roll, each backup roll, the deflector rolls and
    the rolls outside the gap the case gives). None without a spacing or without a mill."""
    pitches = (case.get('observation') or {}).get('pitch_observations') or []
    if not pitches or mill is None:
        return None
    p = case['pass']
    ratio = p['entry_thickness_m'] / p['exit_thickness_m']
    lines, rows = [], []
    for ob in pitches:
        cat = bs.source_catalogue(mill, ob['exit_speed_m_s'], 0.0,
                                  entry_exit_thickness_ratio=ratio if 1.0 <= ratio <= 100.0
                                  else None)
        hits = [h for h in bs.match_observed_pitch(cat, ob['pitch_m'])
                if h['source_group'] in _ROLL_GROUPS and '_2x' not in h['id']]
        rows.append({'pitch_m': ob['pitch_m'], 'exit_speed_m_s': ob['exit_speed_m_s'],
                     'matches': [{'id': h['id'], 'description': h['description'],
                                  'circumference_m': h['strip_pitch_m'],
                                  'relative_pitch_mismatch': h['relative_pitch_mismatch']}
                                 for h in hits]})
        if hits:
            h = hits[0]
            lines.append(f'A spacing of {_mm(ob["pitch_m"])} fits one turn of '
                         f'{_roll_name(h)} ({_mm(h["strip_pitch_m"])}, '
                         f'{h["relative_pitch_mismatch"] * 100:.1f} % off).')
        else:
            lines.append(f'A spacing of {_mm(ob["pitch_m"])} fits no roll\'s circumference '
                         'entered.')
    return {'kind': 'roll_pitch', 'rows': rows, 'lines': lines, 'note': SLIP_NOTE}


def _roll_name(hit):
    g = hit['source_group']
    if g == 'work_roll':
        return 'the work roll'
    if g == 'backup_roll':
        return ('the ' + hit['id'].split(':')[1] + ' backup roll') if ':' in hit['id'] \
            else 'the backup roll'
    if g == 'ironing_roll':
        return 'the ironing roll'
    if g == 'deflector_roll':
        return 'a deflector roll'
    return 'an entry-side roll'


def route_reduction(case):
    """The thickness reduction from the entry of the first pass of the route to the exit of the
    case's pass, as context for "the reduction since the last trim or anneal" (a fact, not a
    threshold: none is published for foil alloys). None without a route."""
    sched = case.get('schedule') or []
    if not sched:
        return None
    h0 = sched[0].get('entry_thickness_m')
    h1 = case['pass']['exit_thickness_m']
    if not isinstance(h0, (int, float)) or not h0 > 0 or not math.isfinite(h0) or h1 >= h0:
        return None
    r = 1.0 - h1 / h0
    return {'kind': 'route_reduction', 'entry_thickness_m': h0, 'exit_thickness_m': h1,
            'reduction': r,
            'lines': [f'From {_gauge(h0)} at the first pass of the route to {_gauge(h1)}: '
                      f'{r * 100:.1f} % thinner. Whether the edge was trimmed or annealed in '
                      'between is not in the case.'],
            'note': 'No crack threshold is published for foil alloys.'}


def _gauge(h):
    return f'{h * 1e6:.4g} µm' if h < 1e-4 else f'{h * 1e3:.4g} mm'


# --------------------------------------------------------------------------- the result
def evaluate(case, mill=None):
    """The rule view of a non-band case: kind, rows in shortlist order, the best fit."""
    kind = kind_of(case)
    if kind == BANDS:
        raise ValueError('a band case is screened by the band model, not by the fault rules')
    ans = answers(case)
    rows = []
    for i, r in enumerate(rules_of(kind)):
        st, pro, con = standing(r, ans)
        comp = None
        if r.computed == 'roll_pitch':
            comp = roll_pitch(case, mill)
        elif r.computed == 'route_reduction':
            comp = route_reduction(case)
        rows.append({
            'id': r.id, 'name': r.name, 'standing': st, 'standing_words': STANDING_WORDS[st],
            'speaks_for': [ANSWER_WORDS[c] for c in pro],
            'speaks_against': [ANSWER_WORDS[c] for c in con],
            'n_for': len(pro), 'check': r.check, 'mechanism': r.mechanism,
            'sources': [{'id': s, 'read': lvl, 'read_words': READ_WORDS[lvl]}
                        for s, lvl in r.sources],
            'read': r.read, 'read_words': READ_WORDS[r.read], 'note': r.note,
            'computed': comp, 'order': i})
    rows.sort(key=lambda x: (STANDINGS.index(x['standing']), -x['n_for'], x['order']))
    fits = [x for x in rows if x['standing'] == 'fits']
    top = max((x['n_for'] for x in fits), default=0)
    best = [x['id'] for x in fits if x['n_for'] == top]
    best_id = best[0] if len(best) == 1 else None
    answered = sorted({k for k, v in ans.items() if v is not None
                       and any(k == c[0] for r in rules_of(kind)
                               for c in r.supports + r.contradicts)})
    for x in rows:
        del x['order']
    return {'kind': kind, 'kind_words': KIND_WORDS[kind], 'statement': STATEMENT,
            'rows': rows, 'best_id': best_id,
            'best_name': RULE_BY_ID[best_id].name if best_id else None,
            'answered_keys': answered}


def headline(view):
    if view['best_id']:
        return f'What you entered fits best with: {view["best_name"]}.'
    return NO_SINGLE


def checks(view, already=()):
    """The separating check of each cause still open or fitting, in shortlist order."""
    out, seen = [], set(already)
    for x in view['rows']:
        if x['standing'] != 'does_not_fit' and x['check'] not in seen:
            seen.add(x['check'])
            out.append(x['check'])
    return out


FLAG = 'FAULT_KIND_PUBLISHED_RULES_NO_MODEL'
LIMITATIONS = (
    'For holes and edge faults the tool lists published rules; it runs no model and compares '
    'nothing with plant data.',
    'No pinhole count is predicted from mill settings: no published source relates the two.',
    'No threshold is published for edge cracks in foil alloys.',
    'The two defect catalogues were used as text only; their figures were not seen.',
)


def result(case, mill=None, status=''):
    """The engine result of a non-band case (``band_diagnosis.diagnose`` calls it on a validated
    case; no band section is computed): the rule view, the checks as the next measurements, the
    flags and the limitations. The keys a band result's readers need are present and empty."""
    view = evaluate(case, mill)
    flags = ['SYNTHETIC_INPUTS' if case.get('synthetic') else 'USER_SUPPLIED_INPUTS_NOT_VERIFIED',
             FLAG]
    return {'status': status, 'fault_kind': view['kind'], 'fault_view': view,
            'case_schema': case.get('case_schema'), 'case_name': case.get('name'),
            'synthetic': case.get('synthetic'), 'inputs': case, 'flags': flags, 'hypotheses': [], 'leading_hypotheses': [],
            'recommended_next_measurements': checks(view),
            'limitations': list(LIMITATIONS)}
