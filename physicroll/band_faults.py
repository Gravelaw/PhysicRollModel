"""What kind of fault is it? (issue 95, ranks 2, 6 and 8): holes, edge faults, a badly wound coil,
thickness that varies, scratches and rub marks, spots and stains, wrinkles, the matt side of
doubled foil and faults after annealing in "Find causes".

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
nip.md`` (Part A1 holes, A2 edges, A4 scratches, A5 thickness, A6 the coil, B (1) rolls outside
the gap, C3 "Kind H", "E", "C", "T" and "S"; rank 8: Part A3 wrinkles, A4 smudge and streaks, A7
after annealing and the matt side, C3 "Kind D", "W", "M" and "A"), with the earlier ids that its
rows cite (TM-LB15, PQF-SHEN18, WE-LU07, PQF-TZZB1203, PQF-PTP10, SS-S55, SS-S74), and the anneal
rule of ``plant-gaps-equipment-automation-downstream.md`` (GP-D2). Every source id is registered in ``band_products``;
a row's read level per source is never stronger than the registry's (as in ``band_history``).

The case keeps the answers as optional observation fields (``OBS_KEYS``), written only when
answered, so a case without them is the case of before, byte for byte: ``fault_kind`` (absent
or ``'bands'``: the band path) and the kind questions below. Reused answers are read where they
already live: ``pitch_observations``, ``disappears_after_work_roll_change``,
``worse_at_thinner_gauge``, ``visible_only_after_tension_release``, ``worse_at_higher_speed``,
``changes_with_ironing_roll_pressure``, ``first_seen``, ``changes_after_roll_wiper_cleaning``,
``faces``, ``changes_with_tension``, ``worse_toward_outer_wraps``, ``tracks_speed_changes`` and
the doubled pass (``material.final_pass_doubled``).

Rank 6, the coil: two parts come from the winding model the tool already has
(``band_width.coil_beside_fault``, which needs no band section): whether inner laps are in hoop
compression, and the air wound in. They are shown beside the rule and change no standing.

Rank 8, wrinkles: the sideways stress at which troughs form in the two free spans comes from the
span formula the tool already has (``band_width.spans_beside_fault``), shown the same way. The
published anneal rule (GP-D2) is stated in its rows and not worked out: it needs the hours of the
anneal and the roughness Ra of both faces, which "Find causes" does not ask ("Check a set-up" works
it out for an annealed product, ``after_mill``).
"""
from dataclasses import dataclass
import math

from . import band_history as bhist
from . import band_products as bprod
from . import band_signatures as bs
from . import value_origin as vorigin

KIND_KEY = 'fault_kind'
BANDS = 'bands'
KINDS = (
    (BANDS, 'Bands, stripes or repeating marks'),
    ('holes', 'Holes (light shows through)'),
    ('edge', 'Edge faults (cracks, burr, raised edge)'),
    ('coil', 'A badly wound coil (loose, stepped, towered, collapsed)'),
    ('thickness', 'Thickness that varies'),
    ('scratch', 'Scratches or rub marks'),
    ('spots', 'Spots, dirt or stains'),
    ('wrinkle', 'Wrinkles or creases'),
    ('matt_side', 'Matt side of doubled foil'),
    ('after_anneal', 'After annealing (stain, sticking, poor wetting)'),
)
# the headings over the ten answers, from the note's C2 table (its "Through the foil" joined with
# "Shape", its "Foil only" given to the surface and to the coil); every kind once
KIND_GROUPS = (
    ('On the surface', ('bands', 'scratch', 'spots', 'matt_side')),
    ('Holes, shape and thickness', ('holes', 'edge', 'thickness', 'wrinkle')),
    ('The coil and after', ('coil', 'after_anneal')),
)
KIND_IDS = tuple(k for k, _ in KINDS)
KIND_WORDS = dict(KINDS)
KIND_SHORT = {BANDS: 'bands', 'holes': 'holes', 'edge': 'edge faults',
              'coil': 'a badly wound coil', 'thickness': 'thickness that varies',
              'scratch': 'scratches or rub marks', 'spots': 'spots, dirt or stains',
              'wrinkle': 'wrinkles or creases', 'matt_side': 'the matt side of doubled foil',
              'after_anneal': 'faults after annealing'}

# the kind questions: observation key -> (kinds, answer type, choices)
EDGE_TYPES = (('cracks', 'Cracks'), ('burr', 'Burr'), ('raised_edge', 'A raised edge on the coil'))
EDGE_SIDES = (('one', 'One edge'), ('both', 'Both edges'))
COIL_LOOKS = (('steps', 'Steps at the coil end, both ways'),
              ('tower', 'A tower at the coil end, one way'),
              ('soft_loose', 'Even at the end, but soft or loose'),
              ('v_or_bulge', 'A V or a bulge over some laps at the coil end'),
              ('out_of_round', 'Out of round or collapsed'))
COIL_WHEN = (('winding', 'While winding'),
             ('later', 'Later: handling, storage or annealing'))
THICKNESS_PATTERNS = (('regular', 'Regular, repeating along the coil'),
                      ('head_tail', 'Only at the head and the tail'),
                      ('drift', 'A slow drift along the coil'))
SCRATCH_LOOKS = (('continuous_line', 'One continuous line along the strip'),
                 ('short_dashes', 'Short dashes along the strip'),
                 ('fine_patch', 'A patch of many fine lines'),
                 ('angled', 'Lines at an angle to the strip'))
SPOT_LOOKS = (('dark_film', 'A dark film'),
              ('black_spots', 'Scattered black spots'),
              ('drop_shapes', 'Drops or comets'),
              ('pressed_points', 'Yellow-black points, a pit when scraped'),
              ('white_stain', 'A white, grey or iridescent stain'),
              ('light_stripes', 'White, or light and dark, stripes along the strip'),
              ('oily_film', 'An oily film, or poor wetting'))
FOLD_DIRECTIONS = (('along_strip', 'Along the strip'), ('across_strip', 'Across the strip'),
                   ('at_angle', 'At an angle'))
MATT_LOOKS = (('bright_spots', 'Bright spots'), ('two_gloss', 'Two kinds of gloss'),
              ('matt_stripes', 'Light and dark stripes along the strip'))
ANNEAL_LOOKS = (('stain_marks', 'A stain or discolouration'),
                ('wets_badly', 'Poor wetting'),
                ('stuck_laps', 'Laps that stick together'),
                ('raised_lane', 'Bumps, or a raised band along the coil'),
                ('outer_wrinkles', 'Wrinkles around the outside of the coil'))
ANNEAL_PLACES = (('at_edges', 'At the edges'), ('in_middle', 'In the middle'),
                 ('in_lane', 'In one lane along the strip'))
COIL_TIGHTNESS = (('hard_wound', 'Wound hard'), ('loosely_wound', 'Wound loosely'))
KIND_QUESTIONS = {
    'particle_at_hole': (('holes',), 'bool', ()),
    'holes_larger_than_0_2_mm': (('holes',), 'bool', ()),
    'holes_same_place_both_sheets': (('holes',), 'bool', ()),
    'edge_fault_type': (('edge',), 'choice', EDGE_TYPES),
    'edge_fault_sides': (('edge',), 'choice', EDGE_SIDES),
    'edge_trimmed_since_anneal': (('edge',), 'bool', ()),
    'burr_same_face_whole_coil': (('edge',), 'bool', ()),
    'coil_look': (('coil',), 'choice', COIL_LOOKS),
    'coil_fault_when': (('coil',), 'choice', COIL_WHEN),
    'followed_stop_or_break': (('coil', 'thickness'), 'bool', ()),
    'damage_near_core': (('coil', 'scratch'), 'bool', ()),
    'thickness_pattern': (('thickness',), 'choice', THICKNESS_PATTERNS),
    'repeat_changes_through_coil': (('thickness',), 'bool', ()),
    'in_entry_gauge_trace': (('thickness',), 'bool', ()),
    'scratch_look': (('scratch',), 'choice', SCRATCH_LOOKS),
    'mirror_image_facing_lap': (('scratch',), 'bool', ()),
    'ladder_inside_scratch': (('scratch',), 'bool', ()),
    'spot_look': (('spots',), 'choice', SPOT_LOOKS),
    'wipes_off': (('spots',), 'bool', ()),
    'under_drip_point': (('spots', 'after_anneal'), 'bool', ()),
    'follows_mother_coil': (('spots', 'matt_side'), 'bool', ()),
    'fold_direction': (('wrinkle',), 'choice', FOLD_DIRECTIONS),
    'fold_ironed_bright': (('wrinkle',), 'bool', ()),
    'only_after_annealing': (('wrinkle',), 'bool', ()),
    'matt_look': (('matt_side',), 'choice', MATT_LOOKS),
    'matt_same_place_both_sheets': (('matt_side',), 'bool', ()),
    'follows_doubling_oil_applicator': (('matt_side',), 'bool', ()),
    'anneal_look': (('after_anneal',), 'choice', ANNEAL_LOOKS),
    'anneal_place': (('after_anneal',), 'choice', ANNEAL_PLACES),
    'coil_tightness': (('after_anneal',), 'choice', COIL_TIGHTNESS),
}
OBS_KEYS = (KIND_KEY,) + tuple(KIND_QUESTIONS)
# answers read where they already live (observation keys, and the doubled pass of the material)
REUSED = ('pitch_observations', 'disappears_after_work_roll_change', 'worse_at_thinner_gauge',
          'visible_only_after_tension_release', 'worse_at_higher_speed',
          'changes_with_ironing_roll_pressure', 'first_seen',
          'changes_after_roll_wiper_cleaning', 'faces', 'changes_with_tension',
          'worse_toward_outer_wraps', 'tracks_speed_changes')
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
SLIP_RANGE_NOTE = ('The model\'s forward slip ({:.0f} %) is not reliable at this thickness: a '
                   'spacing counts from no slip up to it, with 8 % either way.')
SLIP_USED_NOTE = 'Forward slip {:.1f} %; the match allows 8 % either way.'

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
    ('coil_look', 'steps'): 'steps at the coil end, both ways',
    ('coil_look', 'tower'): 'a tower at the coil end, one way',
    ('coil_look', 'soft_loose'): 'even at the end, but soft or loose',
    ('coil_look', 'v_or_bulge'): 'a V or a bulge over some laps at the coil end',
    ('coil_look', 'out_of_round'): 'out of round or collapsed',
    ('coil_fault_when', 'later'): 'it came later, in handling, storage or annealing',
    ('worse_at_higher_speed', True): 'it gets worse as the mill speeds up',
    ('changes_with_ironing_roll_pressure', True): 'it changes with the ironing-roll pressure',
    ('followed_stop_or_break', True): 'it followed a stop or a strip break',
    ('damage_near_core', True): 'the damage is near the core',
    ('thickness_pattern', 'regular'): 'regular, repeating along the coil',
    ('thickness_pattern', 'head_tail'): 'only at the head and the tail',
    ('thickness_pattern', 'drift'): 'a slow drift along the coil',
    ('repeat_changes_through_coil', True): 'the repeat length changes through the coil',
    ('repeat_changes_through_coil', False): 'the repeat length stays the same through the coil',
    ('in_entry_gauge_trace', True): 'already in the entry gauge trace',
    ('in_entry_gauge_trace', False): 'not in the entry gauge trace',
    ('scratch_look', 'continuous_line'): 'one continuous line along the strip',
    ('scratch_look', 'short_dashes'): 'short dashes along the strip',
    ('scratch_look', 'fine_patch'): 'a patch of many fine lines',
    ('scratch_look', 'angled'): 'lines at an angle to the strip',
    ('mirror_image_facing_lap', True): 'a mirror image on the facing lap',
    ('ladder_inside_scratch', True): 'a ladder pattern inside the scratch',
    ('first_seen', 'incoming_strip'): 'already on the incoming coil',
    ('first_seen', 'after_bending_or_levelling'):
        'seen only after a deflector roll, coiler or leveller',
    ('spot_look', 'dark_film'): 'a dark film',
    ('spot_look', 'black_spots'): 'scattered black spots',
    ('spot_look', 'drop_shapes'): 'drops or comets',
    ('spot_look', 'pressed_points'): 'yellow-black points, a pit when scraped',
    ('spot_look', 'white_stain'): 'a white, grey or iridescent stain',
    ('spot_look', 'light_stripes'): 'white, or light and dark, stripes along the strip',
    ('spot_look', 'oily_film'): 'an oily film, or poor wetting',
    ('wipes_off', True): 'it wipes off',
    ('wipes_off', False): 'it does not wipe off',
    ('under_drip_point', True): 'at one place, under something above the strip',
    ('changes_after_roll_wiper_cleaning', True):
        'it changed or went after the wipers were cleaned',
    ('faces', 'one'): 'on one face only',
    ('follows_mother_coil', True): 'it follows the mother coil',
    ('fold_direction', 'along_strip'): 'along the strip',
    ('fold_direction', 'across_strip'): 'across the strip',
    ('fold_direction', 'at_angle'): 'at an angle to the strip',
    ('fold_ironed_bright', True): 'the fold is ironed bright',
    ('fold_ironed_bright', False): 'the fold is not ironed bright',
    ('changes_with_tension', True): 'it changes with the strip tension',
    ('worse_toward_outer_wraps', True): 'stronger toward the outside of the coil',
    ('worse_toward_outer_wraps', False): 'not stronger toward the outside of the coil',
    ('only_after_annealing', True): 'seen only after annealing',
    ('only_after_annealing', False): 'seen without an anneal, or before it',
    ('matt_look', 'bright_spots'): 'bright spots',
    ('matt_look', 'two_gloss'): 'two kinds of gloss',
    ('matt_look', 'matt_stripes'): 'light and dark stripes along the strip',
    ('matt_same_place_both_sheets', True): 'at the same place on both sheets',
    ('follows_doubling_oil_applicator', True): 'it follows the doubling-oil applicator',
    ('tracks_speed_changes', True): 'it changes with the mill speed',
    ('anneal_look', 'stain_marks'): 'a stain or discolouration',
    ('anneal_look', 'wets_badly'): 'poor wetting',
    ('anneal_look', 'stuck_laps'): 'laps that stick together',
    ('anneal_look', 'raised_lane'): 'bumps, or a raised band along the coil',
    ('anneal_look', 'outer_wrinkles'): 'wrinkles around the outside of the coil',
    ('anneal_place', 'at_edges'): 'at the edges',
    ('anneal_place', 'in_middle'): 'in the middle',
    ('anneal_place', 'in_lane'): 'in one lane along the strip',
    ('coil_tightness', 'hard_wound'): 'the coil was wound hard',
    ('coil_tightness', 'loosely_wound'): 'the coil was wound loosely',
}
# the same answer in the words of another kind
ANSWER_WORDS_OF_KIND = {
    ('scratch', 'pitch_observations', GIVEN): 'the marks repeat at a measured spacing',
    ('after_anneal', 'under_drip_point', True): 'under a known drip',
}
COMPUTED = ('roll_pitch', 'route_reduction', 'coil_pitch', 'coil_hoop', 'coil_air',
            'span_troughs')


def answer_words(kind, cond):
    return ANSWER_WORDS_OF_KIND.get((kind,) + tuple(cond)) or ANSWER_WORDS[cond]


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
    only_with: tuple = ()   # those of ``supports`` that speak for it only beside another one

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
            if key in KIND_QUESTIONS and self.kind not in KIND_QUESTIONS[key][0]:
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
         'From an abstract and a review. Only doubled foil has a matt side, so by definition foil '
         'rolled single cannot show it.', only_with=((DOUBLED, True),)),
    Rule('holes', 'scratch_print', 'A scratch on one sheet printed through',
         ((DOUBLED, True), ('holes_same_place_both_sheets', True)),
         ((DOUBLED, False), ('holes_same_place_both_sheets', False)),
         'Look for a ladder pattern inside the mark.',
         'In a doubled pass a scratch on one sheet presses through the other, so the holes sit '
         'at the same place on both sheets.',
         (('OD-KD07', 'EX'),),
         'One study.', only_with=((DOUBLED, True),)),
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

# ---------------------------------------------------------------- the coil (A6, B (1), C3 Kind C)
def _look(*vals):
    return tuple(('coil_look', v) for v in vals)


_STOP = ('followed_stop_or_break', True)
_CORE = ('damage_near_core', True)
_IRONING = ('changes_with_ironing_roll_pressure', True)
_FILM = 'From web handling of plastic film and paper, not aluminium foil.'
COIL = (
    Rule('coil', 'air_wound_in', 'Air wound in with the strip',
         _look('soft_loose') + (('worse_at_higher_speed', True), _IRONING),
         (),
         'Step the ironing-roll load, then the speed, one at a time, and feel the coil.',
         'The strip carries air into the coil; the ironing roll is there to press it out. Air '
         'left between the laps gives soft coils and lets the laps wander.',
         (('OD-GB4', 'FT'), ('OD-EP481', 'EX')),
         'The part of the air is from a patent; the catalogue names speed too high and '
         'ironing-roll pressure too low for a loose coil.', computed='coil_air'),
    Rule('coil', 'low_tension', 'Winding tension too low or uneven',
         _look('soft_loose'),
         (),
         'Log the rewind tension over the whole coil; look for dips.',
         'Low or uneven tension leaves small gaps between the laps; the laps shift when the coil '
         'is stood on its end.',
         (('OD-AA', 'FT'), ('OD-GB4', 'FT'), ('OD-GB3', 'FT'))),
    Rule('coil', 'alignment', 'Roll alignment, centring or the coil head',
         _look('steps', 'tower'),
         (),
         'Survey the last roll before the rewind and the centring; measure the coil end (limit '
         'for battery foil: steps at most 1 mm, a tower at most 2 mm).',
         'A roll out of line before the rewind, a centring fault or a coil head not stuck down '
         'lets the strip travel sideways as it winds.',
         (('OD-AA', 'FT'), ('OD-GB4', 'FT'), ('OD-GB3', 'FT'), ('PQF-TZZB1203', 'FT')),
         'The limits are one group standard\'s, for foil of 10 to 16 µm.'),
    Rule('coil', 'ironing_roll', 'Ironing roll badly set, or bouncing on an eccentric coil',
         _look('steps', 'tower') + (_IRONING,),
         (),
         'See whether the steps come once per turn of the coil; change the speed a little.',
         'A badly set ironing roll shifts the laps. On an eccentric coil the roll bounces once '
         'per turn, and at some speeds that builds up.',
         (('OD-GB4', 'FT'), ('OD-US448', 'EX'), ('OD-ZHJY05', 'AB')),
         'The bouncing is from a patent; that it shows as steps, and that a change with the '
         'pressure points here, is our reading.'),
    Rule('coil', 'lap_slip_tower', 'Laps slipping along the strip, then sideways',
         _look('tower'),
         _look('steps'),
         'Strike a straight line from core to outside on the coil end while winding; look later '
         'whether it has bent.',
         'The winding torque makes laps slip along the strip; once they slip they are free to '
         'move sideways, and the tower grows.',
         (('OD-ROI19', 'EX'), ('OD-GOOD05', 'EX'), ('OD-AA', 'FT')),
         _FILM + ' Friction between oily foil laps is not published. Steps both ways speak '
         'against it because the catalogue defines a tower as stacking mainly one way.'),
    Rule('coil', 'hoop_compression', 'Inner laps pushed together until they buckle',
         _look('v_or_bulge') + (_STOP, _CORE),
         (),
         'Compare the winding tension at the core with that further out, and after the last '
         'stop.',
         'Low tension first and high later, or a wrong tension after a strip break, squeezes the '
         'inner laps along their length; they buckle into a V or a bulge.',
         (('OD-GB4', 'FT'), ('OD-GB3', 'FT'), ('OD-GOOD05', 'EX'), ('OD-ROI19', 'EX')),
         'The buckling is explained in web handling of film and paper. An inaccurate sleeve or '
         'core gives the same picture. "Near the core" is our reading of "inner laps".',
         computed='coil_hoop'),
    Rule('coil', 'collapse', 'Loose coil on a weak core, or sag',
         _look('out_of_round') + (('coil_fault_when', 'later'),),
         _look('steps', 'tower'),
         'Weigh the coil and work out its density; check the core.',
         'A loose coil passes outside loads through to the core. A coil hung in the furnace at '
         'low density sags oval. A tight coil can also crush a weak core while winding.',
         (('OD-AA', 'FT'), ('OD-GB3', 'FT'), ('OD-ROI19', 'EX'), ('OD-TOY13', 'VP')),
         'No limit is published for aluminium foil. Steps and a tower speak against it because '
         'the catalogue defines a collapse as a coil out of round.',
         computed='coil_hoop'),
)

# ------------------------------------------------------------- thickness (A5, C3 Kind T)
_REG, _ENDS, _DRIFT = (('thickness_pattern', v) for v in ('regular', 'head_tail', 'drift'))
_CHANGES, _STAYS = (('repeat_changes_through_coil', v) for v in (True, False))
THICKNESS = (
    Rule('thickness', 'roll_eccentricity', 'A roll out of round (work roll or backup roll)',
         (_REG, _STAYS),
         (_CHANGES, _ENDS, _DRIFT),
         'Compare the repeat length in the gauge trace with the circumference of each roll.',
         'A roll ground or assembled off centre, or warmed unevenly at a roll change or a stop, '
         'changes the gap once per turn.',
         (('OD-ABB', 'VP'), ('OD-INN', 'VP')),
         'From supplier pages. That a roll keeps its repeat length is geometry. That another '
         'pattern (head and tail, slow drift) speaks against it is our reading: the pattern you '
         'chose names the fault.',
         computed='roll_pitch'),
    Rule('thickness', 'coil_locked', 'Hard or soft place on the coil, or an eccentric coil',
         (_REG, _CHANGES),
         (_STAYS, _ENDS, _DRIFT),
         'Measure the repeat length early and late in one coil at one speed: it follows the coil '
         'diameter.',
         'A place on the coil that cooled differently is harder or softer, and an eccentric coil '
         'pulls unevenly; both return once per turn of the coil, which shrinks.',
         (('OD-ABB', 'VP'),),
         'From a supplier page.', computed='coil_pitch'),
    Rule('thickness', 'speed_effect', 'Speed change at the head and the tail',
         (_ENDS,),
         (_REG, _DRIFT),
         'Lay the gauge trace over the speed trace. "Check a set-up" estimates it in the row '
         '"Thickness change at a speed change".',
         'Friction in the roll gap changes with speed, so the strip leaves thicker while the '
         'mill threads, speeds up or slows down.',
         (('OD-ZHF16', 'EX'),),
         'A general statement for aluminium mills, no number for foil.'),
    Rule('thickness', 'slow_drift', 'Rolls warming or wearing, bearing film or load cell drift',
         (_DRIFT,),
         (_REG, _ENDS),
         'Compare the drift with the roll temperature and the time since the roll change; check '
         'the load cell at zero.',
         'Roll warming and wear, the backup-roll bearing film and load cell drift all move the '
         'gap slowly in one direction.',
         (('OD-ZHF16', 'EX'),),
         'From papers on mill control.'),
    Rule('thickness', 'incoming', 'Already in the incoming strip',
         (('in_entry_gauge_trace', True),),
         (('in_entry_gauge_trace', False),),
         'Compare the entry and the exit gauge traces: a pattern from before comes out longer, by '
         'entry thickness over exit thickness.',
         'The hot mill or an earlier pass leaves its own pattern of thickness, and this pass '
         'stretches it.',
         (('OD-ZHF16', 'EX'),)),
    Rule('thickness', 'stop_mark', 'Mark from a stop or a fast screw-down move',
         (_STOP,),
         (),
         'Find the stop in the mill log and measure from it; look for a line across the full '
         'width at one work-roll turn.',
         'Stopping in the pass, or moving the screw-down fast, leaves a wave across the strip; a '
         'skid at a sudden stop marks the roll.',
         (('OD-GB3', 'FT'), ('OD-AA', 'FT')),
         'No stop does not speak against it: a fast screw-down move gives the same mark.'),
)

# ------------------------------------------------------------- scratches (A4, B (1), C3 Kind S)
_LINE, _DASH, _PATCH, _ANGLED = (('scratch_look', v) for v in (
    'continuous_line', 'short_dashes', 'fine_patch', 'angled'))
_AFTER = ('first_seen', 'after_bending_or_levelling')
SCRATCHES = (
    Rule('scratch', 'fixed_point', 'Sharp point or stuck debris on a guide or a roll',
         (_LINE,),
         (_ANGLED,),
         'Walk the line at that place across the width; feel each guide and each roll.',
         'A sharp point, or hard matter stuck on a guide or a roll, draws one straight groove '
         'along the strip.',
         (('OD-GB4', 'FT'), ('OD-GB3', 'FT'), ('OD-AA', 'FT')),
         'The catalogues describe the groove as straight and along rolling.'),
    Rule('scratch', 'lap_slip', 'Laps slipping on each other in the coil',
         (_DASH, ('mirror_image_facing_lap', True)),
         (_LINE, _ANGLED),
         'Look for a loose coil, a tension step or a speed change where the dashes are.',
         'When a coil is loose or the tension changes, neighbouring laps slide along each other '
         'in winding or unwinding and leave short dashes along rolling.',
         (('OD-AA', 'FT'),),
         'The catalogue defines the marks as short and along rolling. The mirror image is our '
         'reading of two laps rubbing; its absence does not speak against it.'),
    Rule('scratch', 'anneal_rub', 'Laps rubbing in annealing or rewinding',
         (_PATCH, _CORE),
         (_LINE,),
         'Compare the coil before and after the anneal; check how tight it was wound.',
         'Laps under pressure move a little as the coil expands and shrinks in annealing, or with '
         'too little rewind tension: many very fine scratches.',
         (('OD-EAFA', 'FT'), ('OD-AA', 'FT'), ('OD-GB4', 'FT')),
         'Published as mostly near the core, so elsewhere does not speak against it. That one '
         'continuous line speaks against it is our reading (many fine scratches are published).'),
    Rule('scratch', 'earlier_step', 'Scratch from an earlier step, rolled over',
         (('ladder_inside_scratch', True), ('first_seen', 'incoming_strip')),
         (_AFTER,),
         'Inspect the incoming coil at the same place across the width.',
         'A scratch made before this pass is rolled over and shows a greyish white ladder inside '
         'the groove.',
         (('OD-AA', 'FT'),),
         'The two answers on where it is first seen are our reading of "rolled over".'),
    Rule('scratch', 'dirty_roll', 'Damaged or dirty roll that marks once per turn',
         (_PITCH,),
         (),
         'Compare the spacing with the circumference of each roll the strip touches.',
         'Matter stuck to a work roll or a guide roll, or a dent in it, prints the same mark at '
         'every turn.',
         (('OD-AA', 'FT'), ('OD-GB4', 'FT')),
         computed='roll_pitch'),
    Rule('scratch', 'wrapped_roll_slip', 'Strip slipping on a deflector or guide roll',
         (_AFTER,),
         (),
         'See whether the scratches come while the mill speeds up or slows down; ramp slower and '
         'compare.',
         'When the tension step across a wrapped roll is more than friction can hold, the strip '
         'slides on it; oil, air and fast ramps make that easier.',
         (('OD-JON01', 'EX'), ('OD-WAN21', 'EX')),
         'From web handling of film and paper, and a steel mill. Not worked out here: it needs '
         'the angle of wrap on each roll, which the app does not ask. That "seen only after a '
         'deflector roll" speaks for it is our reading.'),
    Rule('scratch', 'coil_weave', 'Coil weaving sideways as it winds',
         (_ANGLED,),
         (_LINE, _DASH),
         'Check the edge guide; look for steps at the coil end.',
         'The strip travels sideways as it winds, and the laps scratch each other at an angle to '
         'rolling.',
         (('OD-AA', 'FT'),),
         'The catalogue defines the marks as at an angle to rolling.'),
)

# ------------------------------------------- spots, dirt, dark film, stains (A4, A7, C3 Kind D)
def _of(key, *vals):
    return tuple((key, v) for v in vals)


_DRIP = ('under_drip_point', True)
_MOTHER = ('follows_mother_coil', True)
SPOTS = (
    Rule('spots', 'smudge', 'Fines from the roll gap (smudge)',
         _of('spot_look', 'dark_film') + (('wipes_off', True),),
         _of('spot_look', 'white_stain'),
         'Wipe a sample; then compare the film at a lower reduction, with smoother rolls and '
         'with cleaner oil.',
         'Fine aluminium and oxide rubbed off in the roll gap settle on the strip as a dark '
         'film. More comes with more reduction and with rougher rolls.',
         (('OD-AA', 'FT'), ('OD-REI96', 'AB'), ('OD-MEK20', 'EX')),
         'The catalogue defines it as a dark film, so a white stain speaks against it. That it '
         'wipes off is our reading; a film that does not is left open. The amounts were measured '
         'in a laboratory and on steel.'),
    Rule('spots', 'machine_debris', 'Rubbed-off aluminium and oxide from guides or wipers',
         _of('spot_look', 'black_spots') + (('changes_after_roll_wiper_cleaning', True),),
         _of('spot_look', 'white_stain'),
         'Look at the guides and wipers for black deposits, clean them, and look again.',
         'Aluminium and its oxide are rubbed off, collect, and are carried onto the surface as '
         'black spots.',
         (('OD-EAFA', 'FT'),),
         'The catalogue defines the spots as black and does not say where the matter collects: '
         'the guides and the wipers are our reading.'),
    Rule('spots', 'drips', 'Drips of oil or water',
         _of('spot_look', 'drop_shapes') + (_DRIP, ('faces', 'one')),
         (),
         'Look above the strip at that place: the gauge head, the mill housing, pipes.',
         'A drop falls on the strip and leaves a drop or comet shape; the next pass rolls it out '
         'into a streak.',
         (('OD-EAFA', 'FT'), ('OD-GB4', 'FT')),
         'That one face speaks for a drip is our reading (a drop lands on the upper face).'),
    Rule('spots', 'rolled_in', 'Dirt or metal rolled in',
         _of('spot_look', 'pressed_points') + (('wipes_off', False),),
         (),
         'Scrape a point under a magnifier; check the trim knives and how clean the mill is kept.',
         'Dirt, or a chip of metal, lies on the strip and is pressed in by the rolls; a pit is '
         'left when it is scraped out.',
         (('OD-GB4', 'FT'),),
         'That it does not wipe off is our reading of "pressed in".'),
    Rule('spots', 'water_stain', 'Water between the laps or dripped on',
         _of('spot_look', 'white_stain') + (_DRIP,),
         (),
         'Trace how the coil was stored and moved; look for water in the oil and in the '
         'compressed air.',
         'A film of water held between the laps, without air, oxidises the surface. It comes from '
         'damp storage, rain, drips from the gauge-head cooling, or wet oil or air.',
         (('OD-AA', 'FT'), ('OD-GB4', 'FT'), ('OD-EAFA', 'FT')),
         'The stain can also be black, so a dark look does not speak against it.'),
    Rule('spots', 'oil_carried', 'Rolling oil left on the strip',
         _of('spot_look', 'oily_film') + (('changes_after_roll_wiper_cleaning', True), _DRIP),
         (),
         'Check the roll wipers and the exit blow-off; measure the wetting tension after a slower '
         'last pass.',
         'A faulty roll wiper, drips, dirty oil or the settings of the last pass leave oil on hard '
         'foil, and it wets badly.',
         (('OD-GB4', 'FT'), ('PQF-PTP10', 'VP'), ('PQF-TZZB1203', 'FT')),
         'One group standard for battery foil asks for a wetting tension of at least 30 mN/m '
         'below 12 µm and 32 mN/m from 12 µm. That a change after cleaning the wipers points to '
         'them is our reading.'),
    Rule('spots', 'casting_streak', 'Streaks from the cast strip or slab',
         _of('spot_look', 'light_stripes') + (_MOTHER, ('faces', 'one')),
         _of('spot_look', 'black_spots', 'drop_shapes', 'pressed_points'),
         'Etch a sample; see whether the stripes stay after a work-roll change.',
         'Uneven cooling and settling in casting leave bands of other composition or grain, which '
         'roll out as stripes along the strip.',
         (('OD-GB4', 'FT'), ('OD-ZHU11', 'AB')),
         'The catalogue defines these as stripes along rolling, usually on the face that was the '
         'bottom of the cast strip. That spots speak against it, and that following the mother '
         'coil speaks for it, is our reading.'),
)

# ------------------------------------------------------------ wrinkles, creases (A3, C3 Kind W)
_ALONG, _ACROSS, _OBLIQUE = _of('fold_direction', 'along_strip', 'across_strip', 'at_angle')
_BRIGHT, _NOT_BRIGHT = _of('fold_ironed_bright', True, False)
_TENSION = ('changes_with_tension', True)
_OUTER, _NOT_OUTER = _of('worse_toward_outer_wraps', True, False)
_ANNEALED, _NOT_ANNEALED = _of('only_after_annealing', True, False)
WRINKLES = (
    Rule('wrinkle', 'span_troughs', 'Tension troughs or creases in a free span',
         (_ALONG, _TENSION),
         (_ACROSS,),
         'Look at the strip in the free spans under a low light while the tension is stepped; '
         'survey the alignment of the rolls.',
         'Thin strip under tension buckles sideways into troughs in a free span between rolls, '
         'and a roll can press a trough into a crease.',
         (('OD-AA', 'FT'), ('SS-S55', 'EX')),
         'The catalogue names rolls after the roll gap for a crease along the strip, and mandrels, '
         'coil ends and racks for one across it. That a change with tension points here is our '
         'reading. The row "Troughs and creases in the spans" of "Check a set-up" gives it '
         'for every pass.', computed='span_troughs'),
    Rule('wrinkle', 'rolled_over', 'Wrinkle rolled over in the roll gap',
         (_OBLIQUE, _BRIGHT, _TENSION),
         (_ALONG, _ACROSS, _NOT_BRIGHT),
         'Read the entry tension at the place in the coil where the folds start, and look at how '
         'the strip enters.',
         'Too little back tension, uneven thickness or strip fed off line lets a fold run into '
         'the roll gap, which irons it bright.',
         (('OD-GB4', 'FT'), ('OD-GB3', 'FT')),
         'The catalogues define it as at an angle to rolling with a bright line at the fold. '
         'That a change with tension points here is our reading of "back tension too low".'),
    Rule('wrinkle', 'fine_wrinkles', 'Fine wrinkles from winding or the ironing roll',
         (_ALONG, _OBLIQUE, _IRONING, _TENSION),
         (_ACROSS,),
         'Step the ironing-roll pressure, then the winding tension, one at a time.',
         'Badly controlled ironing-roll pressure, too little winding tension, uneven stock or a '
         'shaft out of round leaves small smooth grooves.',
         (('OD-GB4', 'FT'),),
         'The catalogue defines them as along the strip or at an angle. Too much reduction and '
         'poor roll-profile control are named as well. That a change with the tension or the '
         'ironing-roll pressure points here is our reading.'),
    Rule('wrinkle', 'heat_wrinkles', 'Outer laps chilled after the anneal (heat wrinkles)',
         (_ALONG, _ANNEALED, _OUTER),
         (_ACROSS, _OBLIQUE, _NOT_ANNEALED, _NOT_OUTER),
         'Count how many outer laps are wrinkled; compare coils cooled slowly with coils taken '
         'out hot into a cold hall.',
         'The outer laps cool first, in the furnace or just after it, and shrink across the '
         'width. A hotter discharge, a cold hall and a hard coil make it worse.',
         (('OD-TOY13', 'VP'),),
         'One producer\'s report, which describes them as along the strip, around the outside of '
         'an annealed coil.'),
    Rule('wrinkle', 'lengthwise_bulge', 'Raised band along the coil (bulge)',
         (_ALONG, _IRONING, _ANNEALED),
         (_ACROSS, _OBLIQUE),
         'Unwind and note how deep the band goes; compare its place with the surface of the '
         'ironing roll.',
         'Poor shape, an uneven ironing-roll surface or too fast cooling after the anneal raises '
         'a strip-shaped band that can be felt by hand.',
         (('OD-GB4', 'FT'),),
         'The catalogue defines it as a band along the coil. It is published without an anneal '
         'too, so "no" does not speak against it. That a change with the ironing-roll pressure '
         'points here is our reading.'),
    Rule('wrinkle', 'core_waves', 'Waves across the strip from the core (arbor marks)',
         (_ACROSS,),
         (_ALONG, _OBLIQUE, _OUTER),
         'Measure from one wave to the next: it is one turn of the coil, and it fades away from '
         'the core.',
         'The strip bends over the step of its own head end on the mandrel, or over a poor sleeve '
         'or core; tension first loose then tight does the same.',
         (('OD-AA', 'FT'), ('OD-GB4', 'FT')),
         'The catalogues define the waves as across the strip and fading away from the core.'),
)

# ---------------------------------------------------- the matt side of doubled foil (A7, Kind M)
_SPOT, _GLOSS, _STRIPES = _of('matt_look', 'bright_spots', 'two_gloss', 'matt_stripes')
_APPLICATOR = ('follows_doubling_oil_applicator', True)
_PICKED = 'That another look speaks against it is our reading.'
MATT = (
    Rule('matt_side', 'bright_load', 'Bright spots: doubled pass too heavy or too fast',
         (_SPOT, ('tracks_speed_changes', True)),
         (_GLOSS, _STRIPES),
         'Roll one coil slower, then one with less reduction, and count the spots.',
         'Too much deformation or too high a speed in the doubled pass breaks the matt surface '
         'into bright spots.',
         (('OD-EAFA', 'FT'),),
         'The catalogues disagree on the cause: this one names the load and the speed, another '
         'the surfaces, the oil and the gauges. That a change with the mill speed points here is '
         'our reading. ' + _PICKED),
    Rule('matt_side', 'bright_surface', 'Bright spots: uneven surfaces, unlike sheets or the '
         'doubling oil',
         (_SPOT, ('matt_same_place_both_sheets', True), _APPLICATOR),
         (_GLOSS, _STRIPES),
         'Measure the gauge and the roughness of both sheets before doubling; try another '
         'doubling oil.',
         'Uneven roughness or roll marks before doubling, sheets of unlike gauge or the wrong '
         'doubling oil make the two matt faces rub unevenly.',
         (('OD-GB4', 'FT'), ('OD-LU00', 'AB')),
         'That the same place on both sheets, or the pattern of the applicator, points here is our '
         'reading. ' + _PICKED),
    Rule('matt_side', 'gloss_oil', 'Two kinds of gloss: doubling oil put on unevenly',
         (_GLOSS, _APPLICATOR),
         (_SPOT,),
         'Lay the pattern over the nozzles or the roll of the doubling-oil applicator; watch the '
         'oil flow.',
         'Where the doubling oil is missing or unsteady, the matt side takes another gloss, long '
         'in the rolling direction. When severe, the sheets cannot be separated.',
         (('OD-EAFA', 'FT'), ('OD-GB4', 'FT')),
         'It runs along the strip, so stripes do not speak against it. That it follows the '
         'applicator, and that spots speak against it, is our reading.'),
    Rule('matt_side', 'grain_stripes', 'Light and dark stripes from the stock: grain or anneal',
         (_STRIPES, _MOTHER),
         (_SPOT,),
         'Compare coils of two casts on the same rolls; look at the grain and the record of the '
         'intermediate anneal.',
         'Stock with a grain not fine enough, a wrong intermediate anneal or a wrong composition '
         'gives stripes on the matt side. Fine, round grain keeps it smoother.',
         (('OD-GB4', 'FT'), ('OD-SCHE04', 'EX')),
         'That it follows the mother coil, and that spots speak against it, is our reading.'),
)

# -------------------------------------------------------------- after annealing (A7, A3, Kind A)
_STAIN, _WETS, _STUCK, _RAISED_LANE, _OUTER_WR = _of('anneal_look', *(v for v, _ in ANNEAL_LOOKS))
_EDGES, _MIDDLE, _LANE = _of('anneal_place', 'at_edges', 'in_middle', 'in_lane')
_HARD, _LOOSE = _of('coil_tightness', 'hard_wound', 'loosely_wound')
_SHAPES = (_RAISED_LANE, _OUTER_WR)
_BY_LOOK = 'That another look speaks against it is our reading.'
_WIDTH_RULE = 'coil width in m ÷ √(roughness Ra in µm × hours)'
ANNEAL = (
    Rule('after_anneal', 'oil_stain', 'Rolling oil turned brown in the anneal',
         (_STAIN, _EDGES, _HARD, _DRIP),
         _SHAPES,
         'Compare the stain at the edges and in the middle; weigh the oil on the foil before the '
         'anneal.',
         'The oil first evaporates, then oxidises, and the oxidation makes the stain. Too much '
         'oil, a coil wound too tight, machine-oil drips and heavy oil chains add to it.',
         (('OD-AA', 'FT'), ('OD-EAFA', 'FT'), ('OD-GB4', 'FT'), ('OD-ZHJ08', 'AB'),
          ('OD-US830', 'EX')),
         'Published as usually on the edge, so another place does not speak against it. '
         + _BY_LOOK),
    Rule('after_anneal', 'oil_left', 'Oil not driven out: anneal too short or coil too dense',
         (_WETS, _MIDDLE, _HARD),
         _SHAPES,
         f'Work out {_WIDTH_RULE}: above 0.6, one patent finds that oil stays in the coil.',
         'The oil leaves through the gaps between the laps. A smooth foil, a dense or wide coil '
         'and too little heat or time keep it in, most of all in the middle.',
         (('OD-GB4', 'FT'), ('OD-TOY13', 'VP'), ('SS-S74', 'EX'), ('GP-D2', 'EX')),
         'In the patent\'s rule the width is in m, Ra in µm (the mean of both faces) and the time '
         'in h, with the anneal at or above the temperature at which the oil has boiled off. Not '
         'worked out here: the app does not ask the hours or Ra. ' + _BY_LOOK),
    Rule('after_anneal', 'anneal_long', 'Annealed too hot or too long',
         (_STUCK, _EDGES),
         _SHAPES,
         f'Anneal one coil cooler or shorter. One patent calls it too long when {_WIDTH_RULE} is '
         'below 0.1.',
         'The oxide on neighbouring laps grows together, most near the edges, and the laps '
         'are hard to open. The sticking force rises strongly above 250 °C.',
         (('OD-TOY13', 'VP'), ('OD-GB4', 'FT'), ('SS-S74', 'EX'), ('GP-D2', 'EX')),
         'The sticking force is from a laboratory, small coils of 5 µm foil. The ratio is not '
         'worked out here. ' + _BY_LOOK),
    Rule('after_anneal', 'wound_hard', 'Coil wound too hard, or the ironing roll harder in places',
         (_STUCK, _HARD, _LANE, _IRONING),
         _SHAPES + (_LOOSE,),
         'Compare the lane that sticks with where the ironing roll bears hardest; wind one coil '
         'with less tension.',
         'Too much ironing-roll pressure or tension winds the coil too hard. Where the roll bears '
         'harder the coil is denser, and the laps stick there.',
         (('OD-TOY13', 'VP'), ('OD-GB4', 'FT')),
         'The lane under the ironing roll is one producer\'s report; that a change with its '
         'pressure points here is our reading. A loosely wound coil speaks '
         'against it because the published cause is a coil wound too hard. ' + _BY_LOOK),
    Rule('after_anneal', 'sticky_oil', 'Thick oil or a drip burnt on (sticky oil)',
         (_STUCK, _DRIP),
         _SHAPES,
         'Look for a drip of heavy oil above that place, and ask which additive the rolling oil '
         'has.',
         'Heavy oil, or an additive that boils above the anneal temperature, oxidises to a sticky '
         'residue between the laps.',
         (('OD-GB4', 'FT'), ('OD-US830', 'EX')),
         'The additive\'s behaviour is from a patent. ' + _BY_LOOK),
    Rule('after_anneal', 'uneven_oxidation', 'Uneven oxidation in the furnace',
         (_STAIN,),
         _SHAPES,
         'Read the furnace record: one patent names discolouration above about 400 °C.',
         'The surface oxidises unevenly in the heat and changes colour.',
         (('OD-AA', 'FT'), ('SS-S74', 'EX')),
         'The catalogue lists it apart from the oil stain. '
         + _BY_LOOK),
    Rule('after_anneal', 'chilled_laps', 'Outer laps chilled in cooling (heat wrinkles)',
         (_OUTER_WR, _HARD),
         (_STAIN, _WETS, _STUCK, _RAISED_LANE),
         'Compare a coil cooled slowly in the furnace with one taken out hot, in winter and in '
         'summer.',
         'The outer laps are chilled in the furnace or just after it and shrink across the width: '
         'wrinkles along the strip around the outside.',
         (('OD-TOY13', 'VP'),),
         'One producer\'s report. ' + _BY_LOOK),
    Rule('after_anneal', 'cooled_bulge', 'Raised band: cooled too fast, or an uneven ironing roll',
         (_RAISED_LANE, _LANE, _IRONING),
         (_STAIN, _WETS, _STUCK, _OUTER_WR),
         'Unwind and note how deep the band goes; hold its place against the ironing roll.',
         'Cooling too fast after the anneal, poor shape or an uneven ironing-roll surface raises a '
         'band along the coil.',
         (('OD-GB4', 'FT'),),
         'That "bumps" and a change with the ironing-roll pressure mean this band is our '
         'reading. ' + _BY_LOOK),
)
RULES = HOLES + EDGES + COIL + THICKNESS + SCRATCHES + SPOTS + WRINKLES + MATT + ANNEAL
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
    if all(c in rule.only_with for c in pro):       # issue 100: "doubled" alone is no sign
        pro = []
    con = [c for c in rule.contradicts if ans.get(c[0]) is not None and ans.get(c[0]) == c[1]]
    st = 'does_not_fit' if con else 'fits' if pro else 'open'
    return st, pro, con


# --------------------------------------------------------------------------- computed parts
_ROLL_GROUPS = ('work_roll', 'backup_roll', 'deflector_roll', 'ironing_roll', 'entry_roll')


NO_GAP_ROLL = ' It fits neither the work roll nor the backup roll.'
SPACING_WORDS = {'thickness': 'A repeat length of', 'scratch': 'A mark spacing of'}


def _mm(x):
    return f'{x * 1e3:.4g} mm'


def roll_pitch(case, mill, slip=None):
    """Which roll's circumference each measured spacing (holes, marks, thickness) fits, with the pitch matcher of
    ``band_signatures`` (one turn of the work roll, each backup roll, the deflector rolls and
    the rolls outside the gap the case gives). None without a spacing or without a mill.
    ``slip``: the slip argument of ``band_signatures.spacing_fit``, the one rule also used for
    bands; None (no slip computed for the case, as for every kind that is not bands): zero slip
    with the matcher's tolerance."""
    pitches = (case.get('observation') or {}).get('pitch_observations') or []
    if not pitches or mill is None:
        return None
    zero = slip is None
    slip = {'used': 0.0, 'model': 0.0, 'trusted': True} if zero else slip
    p = case['pass']
    ratio = p['entry_thickness_m'] / p['exit_thickness_m']
    what = SPACING_WORDS.get(kind_of(case), 'A spacing of')
    lines, rows = [], []
    for ob in pitches:
        cat = bs.source_catalogue(mill, ob['exit_speed_m_s'], slip['used'],
                                  entry_exit_thickness_ratio=ratio if 1.0 <= ratio <= 100.0
                                  else None)
        hits = []
        for h in cat:
            if (h['source_group'] not in _ROLL_GROUPS or '_2x' in h['id']
                    or h['strip_pitch_m'] is None):
                continue
            f = bs.spacing_fit(h, slip, ob['pitch_m'], bs.MATCH_TOLERANCE_FRACTION)
            if f['fit'] != bs.FIT_NONE:
                hits.append(dict(h, relative_pitch_mismatch=f['mismatch'], fit=f))
        hits.sort(key=lambda h: (bs.FIT_RANK[h['fit']['fit']], h['relative_pitch_mismatch']))
        rows.append({'pitch_m': ob['pitch_m'], 'exit_speed_m_s': ob['exit_speed_m_s'],
                     'matches': [{'id': h['id'], 'description': h['description'],
                                  'circumference_m': h['strip_pitch_m'],
                                  'relative_pitch_mismatch': h['relative_pitch_mismatch']}
                                 for h in hits]})
        if hits:
            parts, seen = [], set()
            for h in hits:                      # nearest first; each roll once
                name = _roll_name(h)
                if name not in seen:
                    seen.add(name)
                    parts.append(f'{name} ({_hit_words(h, slip)}'
                                 f'{_typical_roll(case, h["source_group"])})')
            lines.append(f'{what} {_mm(ob["pitch_m"])} fits one turn of '
                         + ', and also of '.join(parts) + '.')
            if kind_of(case) == 'thickness' and not any(
                    h['source_group'] in ('work_roll', 'backup_roll') for h in hits):
                lines[-1] += NO_GAP_ROLL
        else:
            lines.append(f'{what} {_mm(ob["pitch_m"])} fits no roll\'s circumference entered.'
                         + vorigin.sentence(case, _roll_items(case)))
    note = (SLIP_NOTE if zero else SLIP_USED_NOTE.format(slip['used'] * 100) if slip['trusted']
            else SLIP_RANGE_NOTE.format(slip['model'] * 100))
    return {'kind': 'roll_pitch', 'rows': rows, 'lines': lines, 'note': note}


def _hit_words(hit, slip):
    """The spacing a roll leaves, with the slip it was formed with, and how far off it is."""
    f = hit['fit']
    if f['fit'] == bs.FIT_RANGE:
        lo, hi = f['expected_range_m']
        return f'{_mm(lo)} without forward slip to {_mm(hi)} with the model\'s slip'
    how = ('' if hit['source_group'] not in bs.SLIP_CARRYING_GROUPS else
           ' without forward slip' if not slip['used'] else
           f' with {slip["used"] * 100:.1f} % forward slip')
    return f'{_mm(hit["strip_pitch_m"])}{how}, {f["mismatch"] * 100:.1f} % off'


_ROLL_KEYS = (('work_roll', 'the work-roll diameter', 'pass.work_roll_radius_m'),
              ('backup_roll', 'the backup-roll diameter', 'kinematics.backup_roll_diameter_m'),
              ('deflector_roll', 'the deflector-roll diameter',
               'kinematics.deflector_roll_diameters_m'))


def _roll_items(case, group=None):
    """The roll diameters the matcher read, as ``value_origin.sentence`` takes them. Rolls of the
    roll set are the person's own entries."""
    own = case.get('roll_set') is not None
    return [(words, (key,)) for g, words, key in _ROLL_KEYS if group in (None, g)
            and not (own and g != 'deflector_roll')]


def _typical_roll(case, group):
    got = [k for _, keys in _roll_items(case, group) for k in vorigin.not_given(case, keys)]
    return f'; from {vorigin.whose(case)} diameter, not yours' if got else ''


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


COIL_PITCH_NOTE = ('A coil fits many lengths, because its diameter changes: measure at two coil '
                   'sizes. Match within 8 %.')
MATCH_TOLERANCE = 0.08                  # the matcher's default (band_signatures)


UNWIND, REWIND = 'the unwind coil', 'the rewind coil'


def _coil_spans(case):
    """((name, smallest diameter, largest diameter, stretch onto the exit strip, case keys), ...)
    of the coils the case gives, the unwind coil first (the one the source of the rule names): the
    full range where core and coil size are given, else the one diameter of ``kinematics``."""
    p, k = case['pass'], case.get('kinematics') or {}
    wm = case.get('width_model') if isinstance(case.get('width_model'), dict) else {}
    wound = wm.get('coil') if isinstance(wm.get('coil'), dict) else {}
    fg = case.get('foil_gauge_control') if isinstance(case.get('foil_gauge_control'), dict) else {}
    reel = (fg.get('reels') or {}).get('entry') if isinstance(fg.get('reels'), dict) else None
    reel = reel if isinstance(reel, dict) else {}
    ratio = p['entry_thickness_m'] / p['exit_thickness_m']
    out = []
    for name, lo, hi, keys, one, stretch in (
            (UNWIND, reel.get('core_radius_m'), reel.get('coil_radius_m'), (),
             'entry_coil_diameter_m', max(1.0, ratio)),
            (REWIND, wound.get('inner_radius_m'), wound.get('outer_radius_m'),
             ('width_model.coil.inner_radius_m', 'width_model.coil.outer_radius_m'),
             'exit_coil_diameter_m', 1.0)):
        now = k.get(one)
        if lo and hi:
            out.append((name, 2 * min(lo, hi), 2 * max(lo, hi), stretch, keys))
        elif now:
            out.append((name, now, now, stretch, (f'kinematics.{one}',)))
    return out


def coil_pitch(case):
    """Whether each measured repeat length is one turn of the unwind coil, which the source of the
    rule names, or of the rewind coil (the tool's own addition, said so) at a diameter that coil
    has (``band_signatures.coil_locked_pitch_m``; the unwind coil's turn is stretched by the
    reduction). None without a repeat length or a coil diameter."""
    pitches = (case.get('observation') or {}).get('pitch_observations') or []
    spans = _coil_spans(case)
    if not pitches or not spans:
        return None
    have = [s[0] for s in spans]
    lines, rows = [], []
    for ob in pitches:
        fits, matches = [], []
        for name, lo, hi, stretch, keys in spans:
            a, b = (bs.coil_locked_pitch_m(d) * stretch for d in (lo, hi))
            pitch = ob['pitch_m']
            if a * (1 - MATCH_TOLERANCE) <= pitch <= b * (1 + MATCH_TOLERANCE):
                d = min(hi, max(lo, pitch / (math.pi * stretch)))
                size = (f'(entered as {_mm(lo)} across)' if lo == hi else
                        f'when it is about {_mm(d)} across (it runs from {_mm(lo)} to {_mm(hi)})')
                if vorigin.not_given(case, keys):
                    size = size.replace('entered as ', '') + \
                        f', {vorigin.whose(case)} value, not yours'
                fits.append(f'{name} {size}')
                matches.append({'coil': name, 'diameter_m': d, 'range_m': [lo, hi]})
        rows.append({'pitch_m': ob['pitch_m'], 'matches': matches})
        what = f'{SPACING_WORDS["thickness"]} {_mm(ob["pitch_m"])}'
        line = (f'{what} fits one turn of ' + ', and also of '.join(fits) + '.' if fits else
                f'{what} fits no coil at the diameters '
                + ('known.' if any(vorigin.not_given(case, s[4]) for s in spans) else 'entered.')
                + vorigin.sentence(case, [(f'the size of {s[0]}', s[4]) for s in spans]))
        if UNWIND not in have:
            line += NO_UNWIND
        elif any(m['coil'] == REWIND for m in matches):
            line += REWIND_IS_OURS
        lines.append(line)
    return {'kind': 'coil_pitch', 'rows': rows, 'lines': lines, 'note': COIL_PITCH_NOTE}


NO_UNWIND = (' The source of this cause names the unwind coil, whose diameter is not entered: '
             'enter it under "Your mill".')
REWIND_IS_OURS = ' The source of this cause names the unwind coil only.'


HOOP_NOTE = ('From the tool\'s winding model and the values of this case, for an even strip. It changes '
             'no standing: no limit is published for when the laps buckle.')
_AIR_CASE = {'none': 'With no air between the laps', 'nip': 'With the air past the ironing roll',
             'all': 'With all the air the strip carries in'}


def coil_hoop(winding, case=None):
    """The line of the winding model on hoop compression, from ``band_width.coil_beside_fault``
    (its ``winding``); None when the case has no winding inputs."""
    w = (winding or {}).get('winding')
    if not w:
        return None
    if w['status'] != 'COMPUTED':
        return {'kind': 'coil_hoop', 'status': w['status'], 'cases': [], 'note': '',
                'lines': ['The winding model gives no result with these inputs'
                          + (f' ({w["words"]})' if w.get('words') else '') + '.']}
    lines = []
    for c in w['cases']:
        lead = _AIR_CASE[c['air']]
        if c['inner_laps_in_hoop_compression']:
            a, b = c['from_radius_m'], c['to_radius_m']
            which = ('some laps' if a is None else f'laps near {_mm(a)} coil radius' if a == b
                     else f'laps between {_mm(a)} and {_mm(b)} coil radius')
            lines.append(f'{lead}, {which} are squeezed along their length (hoop compression, '
                         f'at most {_mpa(-c["min_hoop_stress_pa"])}).')
        else:
            lines.append(f'{lead}, no lap is in hoop compression.')
    if case is not None:
        lines[-1] += vorigin.sentence(case, _COIL_SIZE + (
            ('the winding tension', ('width_model.coil.winding_tension_pa',)),
            ('the exit gauge', ('pass.exit_thickness_m',))))
    return {'kind': 'coil_hoop', 'status': w['status'], 'cases': w['cases'], 'lines': lines,
            'note': HOOP_NOTE}


def _mpa(x):
    return f'{x / 1e6:.2g} MPa'


_COIL_SIZE = (('the coil size', ('width_model.coil.inner_radius_m',
                                'width_model.coil.outer_radius_m')),)


def coil_air(winding, case=None):
    """The air wound in, from ``band_width.coil_beside_fault`` (its ``air``): the film past the
    ironing roll from a published formula, or the two bounds. None without a wound coil."""
    a = (winding or {}).get('air')
    if not a:
        return None
    lo, hi = a['film_at_core_m'], a['film_at_outer_radius_m']
    size = f'{_um(lo)} at the core and {_um(hi)} at the full coil'
    if a['kind'] == 'nip_formula':
        line = f'Air past the ironing roll: about {size}, per lap of {_gauge(a["exit_thickness_m"])}.'
        note = ('An upper estimate from a published formula for smooth surfaces, not checked on '
                'aluminium foil.')
        if a['outside_source_range']:
            note += ' Outside what the source computed: ' + '; '.join(a['outside_source_range']) + '.'
    else:
        line = (f'Air per lap of {_gauge(a["exit_thickness_m"])}: between none (all pressed out) '
                f'and {size} (none pressed out).')
        note = ('Two bounds for a smooth strip, not checked on aluminium foil. The load, diameter '
                'and surface of the ironing roll under "Your mill" narrow them.')
    if case is not None:
        line += vorigin.sentence(case, _COIL_SIZE + (
            ('the exit gauge', ('pass.exit_thickness_m',)),
            ('the exit speed', ('pass.exit_speed_m_s',))))
    return {'kind': 'coil_air', 'lines': [line], 'note': note, **{k: a[k] for k in (
        'film_at_core_m', 'film_at_outer_radius_m', 'exit_thickness_m')}, 'air': a['kind'],
        **({'source': a['source']} if a.get('source') else {})}


SPAN_NOTE = ('The formula behind "Troughs and creases in the spans" of "Check a set-up", for one '
             'span on its own. It changes no standing, and it does not say that your wrinkles are '
             'troughs.')
SPAN_FOIL_NOTE = (' In one study wide foil below 25 µm needed about 15 times the roller '
                  'misalignment this theory predicts.')
_SPANS = (('entry_span', 'before the roll gap'), ('exit_span', 'after the roll gap'))


def _kpa(x):
    return f'{abs(x) / 1e3:.3g} kPa'


def span_troughs(spans, case=None):
    """The sideways stress at which troughs form in each free span, from
    ``band_width.spans_beside_fault``, beside the entered (or alignment) stress when there is
    one. None when no span gives a threshold."""
    lines, rows, wide, bare = [], [], False, []
    for key, where in _SPANS:
        s = (spans or {}).get(key) or {}
        crit = s.get('trough_critical_lateral_stress_pa')
        if crit is None:
            continue
        lat = s.get('lateral_compressive_stress_pa')
        wide = wide or bool(s.get('wide_foil_note'))
        rows.append({'span': key, 'trough_critical_lateral_stress_pa': crit,
                     'lateral_compressive_stress_pa': lat, 'status': s['status'],
                     'lateral_stress_basis': s.get('lateral_stress_basis')})
        if lat is None:
            bare.append(f'{_kpa(crit)} {where}')
            continue
        src = ('you entered' if s.get('lateral_stress_basis') == 'supplied' else
               'from the roller alignment you entered')
        lines.append(f'In the span {where}, the sideways stress {src} is {_kpa(lat)}, '
                     + ('below' if abs(lat) < abs(crit) else 'at or above')
                     + f' the {_kpa(crit)} at which troughs start.')
    if bare:
        lines.append('Troughs start at a sideways stress of ' + ' and '.join(bare)
                     + '. No sideways stress is entered to compare with.')
    if not lines:
        return None
    if case is not None:
        n = {'entry_span': 'entry', 'exit_span': 'exit'}
        sides = [n[r['span']] for r in rows]
        lines[-1] += vorigin.sentence(case, (
            ('the span lengths', [f'spans.{s}_span_length_m' for s in sides]),
            ('the tensions', [f'pass.{s}_tension_pa' for s in sides]),
            ('the gauges', [f'pass.{s}_thickness_m' for s in sides])))
    return {'kind': 'span_troughs', 'rows': rows, 'lines': lines,
            'note': SPAN_NOTE + (SPAN_FOIL_NOTE if wide else '')}


def _um(x):
    return f'{x * 1e6:.2g} µm'


_TRIM_WORDS = {
    True: 'You answered that the edge was trimmed since the last anneal; at which gauge is not '
          'asked, so the reduction since that trim is not known here.',
    False: 'You answered that the edge was not trimmed since the last anneal; at which gauge that '
           'anneal was is not asked.',
    None: 'Whether the edge was trimmed since the last anneal is not answered.'}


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
                      f'{r * 100:.1f} % thinner. '
                      + _TRIM_WORDS[(case.get('observation') or {}).get(
                          'edge_trimmed_since_anneal')]
                      + vorigin.sentence(case, (('the route', ('schedule',)),
                                                ('the exit gauge', ('pass.exit_thickness_m',))))],
            'note': 'No crack threshold is published for foil alloys.'}


def _gauge(h):
    return f'{h * 1e6:.4g} µm' if h < 1e-4 else f'{h * 1e3:.4g} mm'


# --------------------------------------------------------------------------- the result
def evaluate(case, mill=None, winding=None, spans=None):
    """The rule view of a non-band case: kind, rows in shortlist order, the best fit.
    ``winding``: ``band_width.coil_beside_fault`` of a coil case; ``spans``:
    ``band_width.spans_beside_fault`` of a case of wrinkles (shown beside, no standing reads
    them)."""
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
        elif r.computed == 'coil_pitch':
            comp = coil_pitch(case)
        elif r.computed == 'coil_hoop':
            comp = coil_hoop(winding, case)
        elif r.computed == 'coil_air':
            comp = coil_air(winding, case)
        elif r.computed == 'span_troughs':
            comp = span_troughs(spans, case)
        rows.append({
            'id': r.id, 'name': r.name, 'standing': st, 'standing_words': STANDING_WORDS[st],
            'speaks_for': [answer_words(kind, c) for c in pro],
            'speaks_against': [answer_words(kind, c) for c in con],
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


# the check of each rule as the first screen shows it (issue 88): verb first, one action, at
# most 16 words, the same measurement as the rule's own ``check``, which stays the full text.
# A rule not listed here has a ``check`` that is short enough as it is
SHORT_CHECKS = {
    'inclusion': 'Examine the particle under a microscope, with a test of its chemistry.',
    'matt_valley': 'Measure the matt-side roughness.',
    'gas_channel': 'Look for a crushed stripe along rolling before the split.',
    'air_wound_in': 'Step the ironing-roll load and feel the coil.',
    'low_tension': 'Log the rewind tension over the whole coil: look for dips.',
    'alignment': 'Survey the last roll before the rewind and the centring.',
    'ironing_roll': 'See whether the steps come once per turn of the coil.',
    'lap_slip_tower': 'Strike a straight line across the coil end while winding: see later whether '
                      'it bent.',
    'hoop_compression': 'Compare the winding tension at the core with that further out.',
    'collapse': 'Weigh the coil and work out its density.',
    'coil_locked': 'Measure the repeat length early and late in one coil at one speed.',
    'speed_effect': 'Lay the gauge trace over the speed trace.',
    'slow_drift': 'Compare the drift with the roll temperature and the time since the roll change.',
    'incoming': 'Compare the entry and exit gauge traces: look for the same pattern, longer at '
                'exit.',
    'stop_mark': 'Find the stop in the mill log and measure from it.',
    'fixed_point': 'Feel each guide and each roll at that place across the width.',
    'anneal_rub': 'Compare the coil before and after the anneal.',
    'wrapped_roll_slip': 'See whether the scratches come while the mill speeds up or slows down.',
    'coil_weave': 'Check the edge guide.',
    'smudge': 'Wipe a sample and look for the film.',
    'machine_debris': 'Look at the guides and wipers for black deposits.',
    'rolled_in': 'Scrape a point under a magnifier.',
    'water_stain': 'Trace how the coil was stored and moved.',
    'oil_carried': 'Check the roll wipers and the exit blow-off.',
    'casting_streak': 'See whether the stripes stay after a work-roll change.',
    'span_troughs': 'Look at the strip in the free spans under low light while the tension is '
                    'stepped.',
    'rolled_over': 'Read the entry tension at the place in the coil where the folds start.',
    'fine_wrinkles': 'Step the ironing-roll pressure on its own.',
    'heat_wrinkles': 'Count how many outer laps are wrinkled.',
    'lengthwise_bulge': 'Unwind and note how deep the band goes.',
    'core_waves': 'Measure from one wave to the next: look for one turn of the coil.',
    'bright_load': 'Roll one coil slower and count the spots.',
    'bright_surface': 'Measure the gauge and the roughness of both sheets before doubling.',
    'gloss_oil': 'Lay the pattern over the nozzles or the roll of the doubling-oil applicator.',
    'grain_stripes': 'Compare coils of two casts on the same rolls.',
    'oil_stain': 'Compare the stain at the edges and in the middle.',
    'oil_left': 'Work out the anneal time against coil width and roughness, as one patent gives '
                'it.',
    'anneal_long': 'Anneal one coil cooler or shorter.',
    'wound_hard': 'Compare the lane that sticks with where the ironing roll bears hardest.',
    'sticky_oil': 'Look for a drip of heavy oil above that place.',
    'chilled_laps': 'Compare a coil cooled slowly in the furnace with one taken out hot.',
    'cooled_bulge': 'Unwind and note how deep the band goes.',
}


def short_check(rule_id, check):
    """The check of a row for the first screen (its full ``check`` where that is short enough)."""
    return SHORT_CHECKS.get(rule_id) or check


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
_LIST = 'the tool lists published rules; '
_NO_PLANT = ' Nothing is compared with plant data.'
_CATALOGUES = 'The defect catalogues were used as text only; their figures were not seen.'
_WEB = ('Much of what is published on winding and on slip over rolls comes from plastic film and '
        'paper; it may not carry over to oily aluminium foil.')
LIMITATIONS_OF = {
    'coil': (
        'For a badly wound coil ' + _LIST + 'no model decides which cause fits. The "Computed" '
        'lines come from the tool\'s winding model and change no standing.' + _NO_PLANT,
        'The friction between oily foil laps is not published, so whether laps slip is not '
        'computed.',
        'No limit is published for when inner laps buckle, or when a coil collapses.',
        _WEB, _CATALOGUES),
    'thickness': (
        'For thickness that varies ' + _LIST + 'it runs no model.' + _NO_PLANT,
        'Only a change along the coil is covered, not across the width.',
        'The periodic causes rest on supplier pages.',
        _CATALOGUES),
    'scratch': (
        'For scratches and rub marks ' + _LIST + 'it runs no model.' + _NO_PLANT,
        'No threshold is published for scratches from slip on aluminium foil, and the tool does '
        'not work out whether the strip slips on a roll.',
        _WEB, _CATALOGUES),
    'spots': (
        'For spots, dirt and stains ' + _LIST + 'it runs no model.' + _NO_PLANT,
        'The amount of fines, oil or water on the strip is not computed.',
        _CATALOGUES),
    'wrinkle': (
        'For wrinkles and creases ' + _LIST + 'no model decides which cause fits. The "Computed" '
        'line comes from the tool\'s span formula and changes no standing.' + _NO_PLANT,
        'No rule is published for when a fold runs into the roll gap, or when a roll that presses '
        'on the strip makes a wrinkle.',
        _CATALOGUES),
    'matt_side': (
        'For the matt side of doubled foil ' + _LIST + 'it runs no model of the doubled pass.'
        + _NO_PLANT,
        'The catalogues disagree on what makes bright spots; both answers are listed.',
        _CATALOGUES),
    'after_anneal': (
        'For faults after annealing ' + _LIST + 'it runs no model.' + _NO_PLANT,
        'The furnace and the oil lie outside what the tool computes. The published rule for the '
        'anneal time is stated, not worked out.',
        'Several rows rest on one producer\'s report or on patents.',
        _CATALOGUES),
}
_BESIDE = 'Published rules; the computed lines decide nothing. Nothing compared with plant data.'
TRUST_REASON_OF = {'coil': _BESIDE, 'wrinkle': _BESIDE}


def trust_reason(kind):
    return TRUST_REASON_OF.get(kind, TRUST_REASON)


def result(case, mill=None, status='', winding=None, spans=None):
    """The engine result of a non-band case (``band_diagnosis.diagnose`` calls it on a validated
    case; no band section is computed): the rule view, the checks as the next measurements, the
    flags and the limitations. The keys a band result's readers need are present and empty."""
    view = evaluate(case, mill, winding, spans)
    flags = ['SYNTHETIC_INPUTS' if case.get('synthetic') else 'USER_SUPPLIED_INPUTS_NOT_VERIFIED',
             FLAG]
    return {'status': status, 'fault_kind': view['kind'], 'fault_view': view,
            'case_schema': case.get('case_schema'), 'case_name': case.get('name'),
            'synthetic': case.get('synthetic'), 'inputs': case, 'flags': flags, 'hypotheses': [], 'leading_hypotheses': [],
            'recommended_next_measurements': checks(view),
            'limitations': list(LIMITATIONS_OF.get(view['kind'], LIMITATIONS))}
