"""Issue 95 (rank 1): "What changed before it started" in "Find causes".

Step 1 "What do you see?" asks, under "More details" in its own sub-group "Before it started",
one tick-list ("What changed before it started?", several answers, a new question kind
``ticks``) and three yes / no / don't know questions. The result shows one block of published
cases for each change ticked and each yes ("What changed before it started", ``history_view``),
and adds the separating check of each to "What to check next". The rule rows are data
(``physicroll.band_history``), each source registered in ``band_products``.

Pinned here: the rule rows and their sources; the questions and the counts of the cause-finding
path (35 / 44 / 227, 31 in step 1 before; 29 ask-first, 14 groups, 142 group questions); the case
(written only when answered, the engine keeps it, never scores it); NO SCORE MOVES over every
committed worked example of the cause-finding path (the shortlist, its order, the scores, the
standings, the trust level), and once through the engine; the summary, the report, the data
sheet and the page. Software verification of the interface; nothing here is a claim about the
physics.
"""
import copy
import json
from pathlib import Path
import re
import unittest

from physicroll import band_app
from physicroll import band_app_assets as assets
from physicroll import band_diagnosis as bd
from physicroll import band_history as bh
from physicroll import band_plain as bpl
from physicroll import band_products as bprod
from physicroll import band_report as brep
from physicroll import band_sheet as bs
from tests.test_band_app import EXAMPLES

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / 'artifacts' / 'band_diagnosis'
PRESETS = {p['id']: p for p in bpl.presets(EXAMPLES)}
LABELS = ('Work rolls changed or reground', 'Backup rolls changed',
          'Rolling oil changed, topped up or additive added', 'Oil filter changed',
          'Stock from another supplier, cast or route', 'Work on sprays or nozzles',
          'Work on bearings, chocks, drives, hydraulics or reels',
          'Speed, reduction or tension changed', 'Wider strip after narrower',
          'Cold or damp weather, or a coil stored or shipped cold', 'Nothing I know of')
WORDINGS = {'changed_before': 'What changed before it started?',
            'after_break': 'Did it start after a strip break, a wrap on the roll or a pick-up?',
            'worse_with_roll_hours': 'Does it get worse the longer the rolls are in?',
            'swing_after_stop': 'Did a thickness swing appear after a roll change or a stop, '
                                'and fade over a few coils?'}
KEYS = {'changed_before': 'changes_before_start', 'after_break': 'started_after_break_or_pickup',
        'worse_with_roll_hours': 'worse_the_longer_rolls_in',
        'swing_after_stop': 'thickness_swing_after_change_or_stop'}
# the answers of the checks below: two changes ticked, one history question yes, one no
GIVEN = {'changed_before': ['oil_filter_changed', 'work_rolls_changed'], 'after_break': True,
         'worse_with_roll_hours': False}
OBS = {'changes_before_start': ['work_rolls_changed', 'oil_filter_changed'],
       'started_after_break_or_pickup': True, 'worse_the_longer_rolls_in': False}
SOURCE_KEY = re.compile(r'\b[A-Z]{1,4}\d*-[A-Z]{0,6}\d+[a-z]?\b|\bread as\b')


def causes_artifacts():
    """Every committed result with a shortlist: the eleven worked examples' results (the five
    of the set-up path carry the diagnosis result their example was committed with)."""
    out = {}
    for p in sorted(ARTIFACTS.glob('*.result.json')):
        r = json.loads(p.read_text(encoding='utf-8'))
        if r.get('hypotheses') and r.get('path') != 'setup':
            out[p.name[:-len('.result.json')]] = r
    return out


def with_history(r, obs=OBS):
    r = copy.deepcopy(r)
    r['inputs']['observation'].update(copy.deepcopy(obs))
    return r


def answers(pid='example_bearing_order', **values):
    a = bpl.answers_from_case(PRESETS[pid]['case'])
    a['way_in'] = 'causes'
    a['values'].update(copy.deepcopy(values))
    return a


def standings(s):
    return [(c['id'], c['rank'], c['score'], c['standing'], c['leading']) for c in s['causes']]


def screen_strings(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k != 'sources':
                yield from screen_strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from screen_strings(v)
    elif isinstance(obj, str):
        yield obj


class Rules(unittest.TestCase):
    def test_one_record_per_change_in_the_question_order(self):
        self.assertEqual(tuple(lab for _, lab in bh.CHANGE_CHOICES), LABELS)
        self.assertEqual(bh.CHANGE_IDS[-1], bh.NOTHING)
        self.assertEqual(len(bh.CHANGES), 10)
        self.assertEqual(tuple(r.id for r in bh.HISTORY), bh.BOOL_KEYS)
        for r in bh.RULES:
            with self.subTest(rule=r.id):
                d = r.to_dict()
                for k in ('id', 'label', 'defects', 'mechanism', 'check', 'sources', 'read',
                          'note'):
                    self.assertIn(k, d)
                for k in ('label', 'defects', 'mechanism', 'check'):
                    self.assertTrue(d[k].strip())
                    self.assertLessEqual(len(d[k].split()), 45, d[k])

    def test_sources_registered_levels_never_stronger(self):
        known = bprod.sources()
        for r in bh.RULES:
            for sid, lvl in r.sources:
                with self.subTest(rule=r.id, source=sid):
                    self.assertIn(sid, known)
                    self.assertIn(lvl, bh.READ_LEVELS)
                    reg = bh.READ_OF_STATUS[known[sid].read_status]
                    self.assertGreaterEqual(bh.READ_LEVELS.index(lvl),
                                            bh.READ_LEVELS.index(reg))
            self.assertEqual(r.read, max((lv for _, lv in r.sources),
                                         key=bh.READ_LEVELS.index))
        # the new ids are listed in the generated catalogue document
        doc = (ROOT / 'docs' / 'thin-gauge-products.md').read_text(encoding='utf-8')
        self.assertEqual(doc, bprod.render_reference_markdown())
        for sid in {s for r in bh.RULES for s, _ in r.sources}:
            self.assertIn(f'| {sid} |', doc)

    def test_steel_and_one_plant_rows_say_so(self):
        self.assertIn('steel', bh.RULE_BY_ID['mechanical_work'].note.lower())
        for rid in ('wider_after_narrower', 'settings_changed', 'other_stock', 'oil_changed',
                    'worse_the_longer_rolls_in', 'started_after_break_or_pickup'):
            note = bh.RULE_BY_ID[rid].note.lower()
            self.assertTrue('one plant' in note or 'one aluminium mill' in note
                            or 'one plant each' in note, rid)

    def test_refused_rows(self):
        bad = bh.Rule('x', 'X', 'd', 'm', 'c', (('NO-SUCH1', 'EX'),))
        with self.assertRaises(ValueError):
            bad.validate()
        with self.assertRaises(ValueError):          # stronger than the registry's excerpt
            bh.Rule('x', 'X', 'd', 'm', 'c', (('PK-S16', 'FT'),)).validate()
        with self.assertRaises(ValueError):
            bh.Rule('x', 'X', 'd', 'm', 'c', (('PK-S16', 'XX'),)).validate()

    def test_plain_words(self):
        for r in bh.RULES:
            for t in screen_strings(r.to_dict()):
                with self.subTest(rule=r.id, text=t):
                    self.assertEqual([w for w in bpl.FORBIDDEN if w in t.lower()], [])
                    self.assertNotRegex(t.lower(), r'\bgauges?\b')     # "thickness"
        self.assertEqual([w for w in bpl.FORBIDDEN if w in bh.LEAD.lower()], [])


class Questions(unittest.TestCase):
    def test_the_four_questions(self):
        qs = [q for q in bpl.QUESTIONS if q.group == bpl.HISTORY_GROUP]
        self.assertEqual([q.id for q in qs], list(bpl.HISTORY_IDS))
        self.assertEqual(list(bpl.HISTORY_IDS), list(WORDINGS))
        see = [q.id for q in bpl.QUESTIONS if q.step == 'see']
        self.assertEqual(see[-4:], list(bpl.HISTORY_IDS))     # the end of "More details"
        for q in qs:
            with self.subTest(q=q.id):
                self.assertEqual(q.step, 'see')
                self.assertEqual(q.wording, WORDINGS[q.id])
                self.assertEqual(q.key, 'observation.' + KEYS[q.id])
                self.assertFalse(q.ask_first)
                self.assertEqual(q.family, 'both')
                self.assertEqual(q.unknown, 'null')          # unanswered is "don't know"
                self.assertIsNone(SOURCE_KEY.search(q.wording + ' ' + q.full_help))
                self.assertEqual([w for w in bpl.FORBIDDEN if w in q.full_help.lower()], [])
                self.assertNotIn('gauge', (q.wording + q.full_help).lower())
        ch = bpl.QUESTION_BY_ID['changed_before']
        self.assertEqual(ch.kind, 'ticks')
        self.assertIn('ticks', bpl.KINDS)
        self.assertEqual(ch.choices, bh.CHANGE_CHOICES)
        self.assertEqual([bpl.QUESTION_BY_ID[i].kind for i in bpl.HISTORY_IDS[1:]],
                         ['yesno'] * 3)
        self.assertEqual(ch.to_dict()['choices'][0],
                         {'value': 'work_rolls_changed', 'label': LABELS[0]})

    def test_counts_old_and_new(self):
        """73 / 44 / 233 (66 in step 1 before issue 101, 53 before issue 95's rank 8, 43 before its rank 6; 31 in step 1 before issue 95, 35 before its rank 2, the kind of fault
        and its seven questions; 227 in step 3 before its three ironing-roll questions, 230
        before the two of the flatness target, 232 before the mill modulus of the whole stand), 29 ask-first, 14 groups, 147 group questions: the four history questions are in step 1,
        not asked first, in no add-on group."""
        setup_only = set(bpl.SETUP_ONLY_IDS)
        counts = {s: sum(1 for q in bpl.QUESTIONS if q.step == s and q.id not in setup_only)
                  for s, _ in bpl.STEPS}
        self.assertEqual(counts, {'see': 73, 'rolling': 44, 'mill': 233})
        self.assertEqual(sum(1 for q in bpl.QUESTIONS if q.ask_first), 29)
        self.assertEqual(len(bpl.ADDON_GROUPS), 14)
        self.assertEqual(sum(len(g[3]) for g in bpl.ADDON_GROUPS), 147)
        self.assertEqual(len(bpl.WAYS_IN), 2)
        for qid in bpl.HISTORY_IDS:
            self.assertNotIn(qid, bpl.ADDON_BY_QUESTION)
            self.assertNotIn(qid, setup_only)
            self.assertNotIn(qid, bpl.ask_first_ids())

    def test_answer_conversion(self):
        q = bpl.QUESTION_BY_ID['changed_before']
        self.assertEqual(bpl.answer_to_si(q, ['oil_filter_changed', 'work_rolls_changed']),
                         ['work_rolls_changed', 'oil_filter_changed'])   # the listed order
        self.assertIsNone(bpl.answer_to_si(q, []))
        self.assertIsNone(bpl.answer_to_si(q, None))
        self.assertEqual(bpl.answer_from_si(q, ['oil_changed']), ['oil_changed'])
        for bad in ('oil_changed', ['no_such_change'], [3]):
            with self.assertRaises(bpl.AnswerError):
                bpl.answer_to_si(q, bad)
        with self.assertRaises(bpl.AnswerError) as cm:
            bpl.answer_to_si(q, [bh.NOTHING, 'oil_changed'])
        self.assertEqual(str(cm.exception), bh.NOTHING_ALONE)
        self.assertEqual(bpl.answer_to_si(q, [bh.NOTHING]), [bh.NOTHING])


class Case(unittest.TestCase):
    def test_written_only_when_answered(self):
        for pid, p in PRESETS.items():
            with self.subTest(start=pid):
                a = bpl.answers_from_case(p['case'])
                a['way_in'] = p.get('way_in') or 'causes'
                case = bpl.case_from_answers(a, p)
                self.assertEqual([k for k in bh.OBS_KEYS if k in case['observation']], [])
                for qid in bpl.HISTORY_IDS:
                    self.assertIsNone(a['values'][qid])
        # unticking everything (an empty list) is "don't know" too
        case = bpl.case_from_answers(answers(changed_before=[], after_break=None), PRESETS[
            'example_bearing_order'])
        self.assertEqual([k for k in bh.OBS_KEYS if k in case['observation']], [])

    def test_answered_round_trip_and_the_engine_keeps_it(self):
        p = PRESETS['example_bearing_order']
        case = bpl.case_from_answers(answers(**GIVEN), p)
        for k, v in OBS.items():
            self.assertEqual(case['observation'][k], v)
        self.assertNotIn('thickness_swing_after_change_or_stop', case['observation'])
        v = bd.validate_case(case)
        self.assertEqual({k: v['observation'].get(k) for k in OBS}, OBS)
        back = bpl.answers_from_case(case)
        want = dict(GIVEN, changed_before=['work_rolls_changed', 'oil_filter_changed'],
                    swing_after_stop=None)
        self.assertEqual({k: back['values'][k] for k in bpl.HISTORY_IDS}, want)
        self.assertEqual(bpl.case_from_answers(dict(back, way_in='causes'), p), case)
        # the app's own build (the check route) takes it the same way
        built = band_app.RunStore.build_case(answers(**GIVEN), p)[0]
        self.assertEqual({k: built['observation'].get(k) for k in OBS}, OBS)
        # the case file: the case JSON holds the answers as written
        json.dumps(case, allow_nan=False)

    def test_refusals(self):
        p = PRESETS['example_bearing_order']
        with self.assertRaises(band_app.RequestError) as cm:
            band_app.RunStore.check(answers(changed_before=[bh.NOTHING, 'oil_changed']), p)
        self.assertEqual(cm.exception.question, 'changed_before')
        self.assertIn('Nothing I know of', cm.exception.text)
        base = bd.validate_case(bpl.case_from_answers(answers(), p))
        for obs in ({'changes_before_start': ['no_such']},
                    {'changes_before_start': 'oil_changed'},
                    {'changes_before_start': ['oil_changed', 'oil_changed']},
                    {'changes_before_start': [bh.NOTHING, 'oil_changed']},
                    {'started_after_break_or_pickup': 'yes'}):
            with self.subTest(obs=obs):
                c = copy.deepcopy(base)
                c['observation'].update(obs)
                with self.assertRaises(ValueError):
                    bd.validate_case(c)
        c = copy.deepcopy(base)                    # null and [] are "not given"
        c['observation'].update({'changes_before_start': [],
                                 'started_after_break_or_pickup': None})
        self.assertEqual(bd.validate_case(c), base)
        # a v1 case has no such field
        v1 = json.loads((ROOT / 'scenarios' / 'band_diagnosis_bearing_order.json').read_text())
        if v1['case_schema'] != bd.CASE_SCHEMA_V2:
            v1['observation']['started_after_break_or_pickup'] = True
            with self.assertRaises(ValueError):
                bd.validate_case(v1)


class NoScoreMoves(unittest.TestCase):
    def test_every_worked_example_keeps_its_shortlist_order_standings_and_trust(self):
        results = causes_artifacts()
        self.assertEqual(len(results), 11)
        variants = (OBS, {'changes_before_start': list(bh.CHANGE_IDS[:-1]),
                          **{k: True for k in bh.BOOL_KEYS}},
                    {'changes_before_start': [bh.NOTHING],
                     **{k: False for k in bh.BOOL_KEYS}})
        for name, r in results.items():
            s0 = bpl.plain_summary(r)
            self.assertIsNone(s0['history_view'], name)
            self.assertFalse(any(c.get('from_history') for c in s0['next_checks']))
            for obs in variants:
                with self.subTest(example=name, obs=obs):
                    s1 = bpl.plain_summary(with_history(r, obs))
                    self.assertEqual(standings(s1), standings(s0))
                    for k in ('shortlist_ids', 'other_family_ids', 'trust', 'headline',
                              'family', 'score_scale', 'ask_first', 'not_assessable'):
                        self.assertEqual(s1[k], s0[k], k)
                    self.assertEqual(s1['next_checks'][:len(s0['next_checks'])],
                                     s0['next_checks'])
                    extra = s1['next_checks'][len(s0['next_checks']):]
                    self.assertTrue(all(c['from_history'] and c['questions'] == []
                                        for c in extra))
                    texts = [c['text'] for c in s1['next_checks']]
                    self.assertEqual(len(texts), len(set(texts)))      # no duplicates
                    self.assertEqual(bpl.compare_summaries(s0, s1)['changes'], [])

    def test_the_engine_ignores_them(self):
        """One worked example through the engine with and without the answers (about 17 s)."""
        p = PRESETS['example_bearing_order']
        c0 = bpl.case_from_answers(answers(), p)
        c1 = bpl.case_from_answers(answers(**dict(GIVEN, swing_after_stop=True)), p)
        r0, r1 = bd.diagnose(c0), bd.diagnose(c1)
        for k in set(r0) | set(r1):
            if k in ('inputs', 'case_name', 'provenance', 'notes'):
                continue
            self.assertEqual(json.dumps(r1.get(k), sort_keys=True),
                             json.dumps(r0.get(k), sort_keys=True), k)
        ob1 = dict(r1['inputs']['observation'])
        for k in bh.OBS_KEYS:
            ob1.pop(k)
        self.assertEqual(ob1, r0['inputs']['observation'])


class Summary(unittest.TestCase):
    def test_the_block(self):
        r = with_history(causes_artifacts()['battery-foil-demo'])
        s = bpl.plain_summary(r)
        self.assertEqual(s['schema_revision'], 16)        # rank 2 of issue 95: 10 (was 9)
        v = s['history_view']
        self.assertEqual(v['title'], 'What changed before it started')
        self.assertIn('published cases', v['lead'])
        self.assertIn('not proof', v['lead'])
        self.assertEqual([x['id'] for x in v['rows']],
                         ['work_rolls_changed', 'oil_filter_changed',
                          'started_after_break_or_pickup'])        # a "no" names nothing
        for x in v['rows']:
            self.assertTrue(x['sources'])
            for src in x['sources']:
                self.assertIn(src['read'], bh.READ_LEVELS)
                self.assertEqual(src['read_words'], bh.READ_WORDS[src['read']])
            for t in screen_strings(x):
                self.assertIsNone(SOURCE_KEY.search(t), t)       # the ids stay in 'sources'
                self.assertEqual([w for w in bpl.FORBIDDEN if w in t.lower()], [])
        want = [bh.RULE_BY_ID[i].check for i in ('work_rolls_changed', 'oil_filter_changed',
                                                 'started_after_break_or_pickup')]
        self.assertEqual([c['text'] for c in s['next_checks'] if c.get('from_history')], want)

    def test_nothing_named_shows_nothing(self):
        r = causes_artifacts()['battery-foil-demo']
        for obs in ({'changes_before_start': [bh.NOTHING]},
                    {k: False for k in bh.BOOL_KEYS}, {}):
            with self.subTest(obs=obs):
                s = bpl.plain_summary(with_history(r, obs))
                self.assertIsNone(s['history_view'])
                self.assertFalse(any(c.get('from_history') for c in s['next_checks']))

    def test_a_check_already_listed_is_not_repeated(self):
        rule = bh.RULE_BY_ID['oil_changed']
        self.assertEqual(bh.checks({'changes_before_start': ['oil_changed']}, [rule.check]), [])
        self.assertEqual(bh.checks({'changes_before_start': ['oil_changed']}), [rule.check])

    def test_schema(self):
        schema = json.loads((ROOT / 'physicroll' / '_resources' / 'schemas'
                             / 'band-app-summary-v1.schema.json').read_text(encoding='utf-8'))
        self.assertEqual(schema['x-schema-revision'], 16)  # rank 2 of issue 95: 10 (was 9)
        self.assertIn('history_view', schema['properties'])
        self.assertIn('Revision 9 (issue 95)', schema['description'])
        try:
            from jsonschema import Draft202012Validator
        except ImportError:
            return                     # the optional validator (tests/test_band_app_schema.py)
        s = bpl.plain_summary(with_history(causes_artifacts()['battery-foil-demo']))
        self.assertEqual([e.message[:200] for e in Draft202012Validator(schema).iter_errors(s)],
                         [])


class Report(unittest.TestCase):
    def test_report_block_only_when_named(self):
        r = causes_artifacts()['battery-foil-demo']
        h0 = brep.render_band_report(r)
        self.assertNotIn('What changed before it started', h0)
        h1 = brep.render_band_report(with_history(r))
        self.assertIn('<h2>What changed before it started</h2>', h1)
        for x in ('PG-BUF VP', 'PG-ADK95 AB', 'GP-R12 VP', 'RG5 EX'):
            self.assertIn(x, h1)
        self.assertIn(bh.RULE_BY_ID['oil_filter_changed'].check, h1)
        self.assertEqual(h1.count(bh.RULE_BY_ID['oil_filter_changed'].check), 2)  # list, block
        h2 = brep.render_band_report(with_history(r, {'changes_before_start': [bh.NOTHING]}))
        # issue 88: "nothing changed" is an answer, listed with what was entered; no block
        self.assertNotIn('<h2>What changed before it started</h2>', h2)
        self.assertIn('What changed before it started: <strong>', h2)


class Sheet(unittest.TestCase):
    def test_rows_and_round_trip(self):
        p = PRESETS['example_bearing_order']
        a = answers()
        sheet = bs.make('causes', p, None, [], a, tool_version='t', made='2026-12-22')
        rows = [r for r in sheet['rows'] if r['id'] in bpl.HISTORY_IDS]
        self.assertEqual([r['id'] for r in rows], list(bpl.HISTORY_IDS))
        self.assertEqual({r['group'] for r in rows}, {bpl.HISTORY_GROUP})
        self.assertEqual(rows[0]['kind'], 'ticks')
        self.assertEqual(tuple(rows[0]['choices']), LABELS)
        self.assertEqual(rows[0]['default'], 'none')
        self.assertIn('separated by ;', rows[0]['range'])
        rows[0]['value'] = ['oil_filter_changed', 'work_rolls_changed']
        rows[1]['value'] = True
        for data in (bs.to_json(sheet), bs.to_xlsx(sheet)):
            got = bs.judge(bs.read(data), a, p, 'causes')
            acc = {x['id']: x for x in got['accepted']}
            self.assertEqual(acc['changed_before']['value'],
                             ['work_rolls_changed', 'oil_filter_changed'])
            self.assertEqual(acc['changed_before']['value_text'],
                             'Work rolls changed or reground; Oil filter changed')
            self.assertIs(acc['after_break']['value'], True)
        self.assertIn('Tick all that apply.', bs.to_html(sheet).decode('utf-8'))

    def test_cell_text(self):
        q = bpl.QUESTION_BY_ID['changed_before']
        self.assertEqual(bs.parse_value(q, 'oil filter changed;  Wider strip after narrower;'),
                         ['oil_filter_changed', 'wider_after_narrower'])
        self.assertEqual(bs.parse_value(q, 'Nothing I know of'), [bh.NOTHING])
        for bad in ('Nothing I know of; Oil filter changed', 'a new oil', 'Oil filter changed, '
                    'Backup rolls changed'):
            with self.assertRaises(bs._Bad):
                bs.parse_value(q, bad)


class Page(unittest.TestCase):
    def test_page_parts(self):
        js = assets.APP_JS
        self.assertIn("var SUMMARY_READS = {'physicroll.band_plain.v1': 16};", js)   # rank 2
        self.assertIn("if (q.kind === 'ticks') { return tickGroup(q, ctx, v); }", js)
        self.assertIn('function historyCard(v)', js)
        self.assertIn("var TICK_ALONE = '" + bh.NOTHING + "';", js)
        self.assertIn('.histrows', assets.APP_CSS)
        src = ROOT / 'docs' / 'dev' / 'gap-implementation' / 'app-page-sources'
        built = ''.join((src / n).read_text(encoding='utf-8')
                        for n in sorted(x.name for x in src.glob('0*.js')))
        self.assertEqual(built, js)


if __name__ == '__main__':
    unittest.main()
