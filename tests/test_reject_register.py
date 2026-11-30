"""Reject register (SPEC24 package 2): one list of reject classes per catalogue product, with
the engine result behind each. No engine: engine paths are checked against the committed
results in artifacts/band_diagnosis/ and against the source of the modules that write the
opt-in sections."""
import collections
import json
import re
import unittest
from pathlib import Path

from physicroll import band_diagnosis as bd
from physicroll import band_plain
from physicroll import band_products as bp
from physicroll import limitations as lim
from physicroll import reject_register as rr

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / 'artifacts' / 'band_diagnosis'

# section 0 item 8 of the brief: lines per family and treatment, as the planner's prototype
# (s40/p4a/m02_classify.out) counted them; 'NO_CLASS' is its 'NOTHING'
PLANNER_COUNTS = {
    'battery_electronics': {'NEW_GAUGE': 6, 'RULE_LIMIT': 3, 'NO_MODEL': 9, 'EXIST_EVERY': 2,
                            'FLAT_OTHER': 2, 'OUTSIDE': 6, 'NO_CLASS': 1, 'DOUBLED': 1,
                            'ROUTE_WINDOW': 2},
    'packaging_household': {'NEW_GAUGE': 8, 'RULE_LIMIT': 6, 'EXIST_EVERY': 1, 'OUTSIDE': 17,
                            'NO_MODEL': 9, 'DOUBLED': 2, 'NEW_FLAT_I': 1, 'ROUTE_WINDOW': 1,
                            'FLAT_OTHER': 1, 'NO_CLASS': 1},
    'heat_exchanger': {'NO_MODEL': 6, 'NEW_GAUGE': 3, 'ROUTE_WINDOW': 2, 'EXIST_EVERY': 3,
                       'FLAT_OTHER': 1, 'OUTSIDE': 2, 'NEW_FLAT_I': 1},
    'litho': {'NEW_GAUGE': 1, 'NEW_FLAT_I': 1, 'NO_MODEL': 6, 'EXIST_EVERY': 3,
              'ROUTE_WINDOW': 1, 'OUTSIDE': 2},
    'other_strip': {'NEW_GAUGE': 4, 'NEW_FLAT_I': 2, 'EXIST_CASE': 1, 'EXIST_EVERY': 11,
                    'NO_MODEL': 10, 'ROUTE_WINDOW': 2, 'RULE_LIMIT': 1, 'OUTSIDE': 9,
                    'FLAT_OTHER': 1},
}
FAMILY_LINES = {'battery_electronics': 32, 'packaging_household': 47, 'heat_exchanger': 18,
                'litho': 14, 'other_strip': 41}
# where the register (the brief's rule on the records as package 1 built them) differs from the
# prototype's regular expressions: (product, class name, prototype, register, reason)
DIFFERENCES = (
    ('battery_pouch_laminate_foil', 'Elongation', 'OUTSIDE', 'NO_MODEL',
     'its "arises in" is "as cupping"; the cupping line arises in rolling (softening in the '
     'coil), and the prototype classed cupping NO_MODEL'),
    ('battery_tab_foil', 'Strength, elongation, bends', 'OUTSIDE', 'NO_MODEL',
     '"cold reduction before it" is rolling'),
    ('pharma_blister_lidding', 'Heat-seal strength', 'OUTSIDE', 'NO_MODEL',
     '"final-pass surface and residual oil" arises in rolling'),
    ('pharma_cold_form_foil', 'Elongation, forming', 'OUTSIDE', 'NO_MODEL',
     'the record\'s arises_in holds rolling (the word "gauge")'),
    ('dairy_lidding_foil', 'Temper for die-cutting', 'OUTSIDE', 'NO_MODEL',
     '"last reduction" is rolling'),
    ('household_foil', 'Burst strength', 'OUTSIDE', 'NO_MODEL', '"gauge" arises in rolling'),
    ('converter_foil', 'Elongation', 'OUTSIDE', 'NO_MODEL', '"gauge" arises in rolling'),
    ('container_foil_wrinkle_wall', 'Erichsen cupping', 'OUTSIDE', 'NO_MODEL',
     '"gauge" arises in rolling'),
    ('closure_sheet', 'Flatness', 'FLAT_OTHER', 'NEW_FLAT_I',
     'the record carries an I-unit limit (cap stock, off-line after tension levelling) that the '
     'matrix cell does not print'),
)
INTERNAL = re.compile(r'\.py\b|\bpackage\b|\bphase\b|SPEC\d|\b[a-z]+_[a-z_]+\b|\bNone\b|'
                      r'\bnull\b|\bn/a\b')
VERDICT = re.compile(r'\bOK\b|\bsafe\b|will be rejected|will not be rejected|\bvalidated\b')


def committed_results():
    return {p.name: json.loads(p.read_text(encoding='utf-8'))
            for p in sorted(ARTIFACTS.glob('*-demo.result.json'))}


class CatalogueCoverageTests(unittest.TestCase):
    """The owner's "single source" test: every class the catalogue names for a product is in
    that product's register."""

    def test_every_catalogue_class_is_in_the_register(self):
        for p in bp.products():
            ids = [r['id'] for r in rr.register(p.id)]
            self.assertEqual(len(ids), len(set(ids)), p.id)
            for rec in p.reject_limits:
                self.assertIn(rec.reject_class, ids, f'{p.id}: {rec.name}')
            for d in p.named_defects:
                self.assertIn(d.name, rr.DEFECT_CLASS, f'{p.id}: named defect {d.name!r}')
                self.assertIn(rr.DEFECT_CLASS[d.name], ids, f'{p.id}: {d.name}')
            for cid in rr.SHARED_IDS:
                self.assertIn(cid, ids, f'{p.id}: shared class {cid}')

    def test_rows_carry_exactly_the_product_records(self):
        for p in bp.products():
            rows = rr.register(p.id)
            got = [(lim['name'], lim['limit_text']) for r in rows for lim in r['limits']]
            want = [(rec.name, rec.limit_text) for rec in p.reject_limits]
            self.assertEqual(sorted(got), sorted(want), p.id)
            self.assertEqual(sum(len(r['limits']) for r in rows), len(p.reject_limits))
        self.assertEqual(sum(len(r['limits']) for p in bp.products()
                             for r in rr.register(p.id)), bp.reject_limit_count())

    def test_a_shared_class_named_by_the_product_is_one_row_with_its_limit(self):
        rows = {r['id']: r for r in rr.register('litho_sheet')}
        chatter = rows['chatter_marks']
        self.assertEqual(chatter['origin'], 'catalogue_limit')
        self.assertEqual(chatter['treatment'], 'EXIST_EVERY')
        self.assertEqual(len(chatter['limits']), 1)
        self.assertIn('schedule_sweep.rows[].critical_exit_speed_m_s', chatter['engine_paths'])
        self.assertEqual(len(chatter['estimates']), 2)
        foil = {r['id']: r for r in rr.register('household_foil')}
        self.assertEqual(foil['chatter_marks']['origin'], 'shared')
        self.assertEqual(foil['chatter_marks']['catalogue_names'], ['Chatter marks'])
        self.assertEqual(foil['chatter_marks']['limits'], [])
        self.assertEqual(foil['grooves']['origin'], 'catalogue_named_defect')
        self.assertNotIn('tension_lines', foil)

    def test_class_ids_extend_the_catalogue_ids(self):
        self.assertEqual(rr.CLASS_IDS[:len(bp.REJECT_CLASS_IDS)], bp.REJECT_CLASS_IDS)
        self.assertEqual(len(rr.CLASS_IDS), len(set(rr.CLASS_IDS)))
        groups = collections.Counter(c.group for c in rr.CLASSES)
        self.assertEqual(groups['pass_and_mill'], 14)
        for cid in rr.SHARED_IDS:
            self.assertNotIn(cid, rr.NAMED_ONLY_IDS)


class TreatmentTests(unittest.TestCase):

    def test_counts_per_family_equal_section_0_item_8_with_the_listed_differences(self):
        family = {p.id: p.family for p in bp.products()}
        got = collections.defaultdict(collections.Counter)
        for line in bp.REJECT_MATRIX:
            fams = {family[pid] for pid in line['products']}
            for f in fams:
                got[f][rr.line_treatment(line)] += 1
        want = {f: collections.Counter(c) for f, c in PLANNER_COUNTS.items()}
        for pid, name, old, new, _ in DIFFERENCES:
            line = next(x for x in bp.REJECT_MATRIX if pid in x['products'] and x['name'] == name)
            self.assertEqual(rr.line_treatment(line), new, (pid, name))
            want[family[pid]][old] -= 1
            want[family[pid]][new] += 1
        for f, n in FAMILY_LINES.items():
            self.assertEqual(sum(got[f].values()), n, f)
            self.assertEqual(+got[f], +want[f], f)
        total = collections.Counter()
        for c in got.values():
            total.update(c)
        self.assertEqual(sum(total.values()), 152)

    def test_a_row_takes_the_first_treatment_of_its_records(self):
        rows = {r['id']: r for r in rr.register('container_foil_smooth_wall')}
        forming = rows['forming']
        self.assertEqual([lim['treatment'] for lim in forming['limits']],
                         ['NO_MODEL', 'OUTSIDE'])
        self.assertEqual(forming['treatment'], 'NO_MODEL')

    def test_no_model_and_outside_rolling_are_rows_with_a_status(self):
        for p in bp.products():
            for r in rr.register(p.id):
                if r['treatment'] in ('NO_MODEL', 'OUTSIDE', 'DOUBLED'):
                    self.assertEqual(r['engine_paths'], [])
                    self.assertEqual(r['scope_today'], 'none')
                    self.assertEqual(len(r['statuses_allowed']) in (1, 2), True)
                    self.assertIn({'NO_MODEL': 'NO_MODEL',
                                   'OUTSIDE': 'SET_BEFORE_OR_AFTER_ROLLING',
                                   'DOUBLED': 'ARISES_IN_DOUBLED_PASS_NOT_MODELLED'}[
                                       r['treatment']], r['statuses_allowed'])
                for s in r['statuses_allowed']:
                    self.assertIn(s, rr.ROW_STATUSES)

    def test_doubled_pass(self):
        rows = {r['id']: r for r in rr.register('household_foil')}
        self.assertEqual(rows['bright_spots_doubling']['treatment'], 'DOUBLED')
        self.assertEqual(rr.last_pass_doubled('household_foil'), ('yes', 'catalogue'))
        either = {r['id']: r for r in rr.register('dairy_lidding_foil')}
        self.assertEqual(either['bright_spots_doubling']['treatment'], 'DOUBLED')
        self.assertIn('NOT_KNOWN_WHETHER_LAST_PASS_IS_DOUBLED',
                      either['thickness']['statuses_allowed'])
        case = {'material': {'final_pass_doubled': False}}
        entered = {r['id']: r for r in rr.register('dairy_lidding_foil', case)}
        self.assertEqual(entered['bright_spots_doubling']['treatment'], 'NO_MODEL')
        self.assertNotIn('NOT_KNOWN_WHETHER_LAST_PASS_IS_DOUBLED',
                         entered['thickness']['statuses_allowed'])
        single = {r['id']: r for r in rr.register('container_foil_smooth_wall')}
        self.assertEqual(single['bright_spots_doubling']['treatment'], 'NO_MODEL')


class EnginePathTests(unittest.TestCase):
    """Every path the register names exists in the committed mill-data result, or is added by
    a later package, or belongs to an opt-in section no committed result carries."""

    @classmethod
    def setUpClass(cls):
        cls.results = committed_results()
        cls.mill = cls.results['mill-data-demo.result.json']

    def test_every_engine_path_resolves_or_is_declared(self):
        for path in rr.all_engine_paths():
            status = rr.path_status(self.mill, path)
            if status == 'FROM_LATER_PACKAGE':
                self.assertIn(rr.PATHS_FROM_LATER_PACKAGES[path], range(3, 11), path)
            elif status == 'OPT_IN_NOT_IN_RESULT':
                key, module = rr.OPT_IN_PATHS[path]
                head, _, leaf = key.rpartition('.')
                inputs = self.mill['inputs']
                self.assertIsNone((inputs.get(head) or {}).get(leaf) if head
                                  else inputs.get(key), path)
                src = (ROOT / 'physicroll' / module).read_text(encoding='utf-8')
                self.assertIn(repr(path.rsplit('.', 1)[-1]), src, path)
            else:
                self.assertEqual(status, 'RESOLVES', path)

    def test_estimate_paths_resolve_and_are_engine_paths(self):
        for c in rr.CLASSES:
            for name, path in c.estimates:
                self.assertIn(path, rr.expand_levels(c.engine_paths), c.id)
                if path not in rr.OPT_IN_PATHS:
                    self.assertTrue(rr.resolve(self.mill, path), (c.id, path))
                self.assertIsNone(INTERNAL.search(name), name)

    def test_opt_in_paths_are_in_no_committed_result(self):
        # SPEC24 package 4: the set-up check demo switches two opt-in sections on (assumed
        # inputs); every other committed result holds none of these paths
        for path, (switch, _) in rr.OPT_IN_PATHS.items():
            for name, res in self.results.items():
                node = res.get('inputs') or {}
                for k in switch.split('.'):
                    node = node.get(k) if isinstance(node, dict) else None
                if node is None:
                    self.assertEqual(rr.resolve(res, path), [], (name, path))
                else:
                    self.assertTrue(rr.resolve(res, path), (name, path))

    def test_full_path_only_paths_equal_the_skip_lists(self):
        skipped = []
        for path in rr.all_engine_paths():
            for s in bd.SETUP_PATH_SKIPPED + bd.SETUP_PATH_LEAN_SKIPPED:
                plain = path.replace('[]', '').split('[')[0]
                if plain == s or plain.startswith(s + '.'):
                    skipped.append(path)
        self.assertEqual(sorted(set(skipped)), sorted(rr.FULL_PATH_ONLY_PATHS))

    def test_resolver(self):
        res = {'a': {'rows': [{'q': 'x', 'v': 1}, {'q': 'y', 'v': 2}], 'n': None,
                     'levels': {'pointwise': {'k': 1}, 'kernel': {'k': 2}}}}
        self.assertEqual(rr.resolve(res, 'a.rows[q=y].v'), [('a.rows[1].v', 2)])
        self.assertEqual(len(rr.resolve(res, 'a.rows[].v')), 2)
        self.assertEqual(rr.resolve(res, 'a.n'), [('a.n', None)])
        self.assertEqual(rr.path_status(res, 'a.levels.<level>.k'), 'RESOLVES')
        self.assertEqual(rr.path_status(res, 'a.levels.<level>.z'), 'MISSING')
        self.assertEqual(rr.resolve(res, 'a.rows[q=z].v'), [])
        with self.assertRaises(ValueError):
            rr.resolve(res, 'a..b')


class VocabularyTests(unittest.TestCase):

    def test_status_and_treatment_sentences_are_plain(self):
        texts = (list(rr.STATUS_SENTENCES.values()) + list(rr.TREATMENT_SENTENCES.values())
                 + list(rr.SCOPE_SENTENCES.values())
                 + [c.plain_name for c in rr.CLASSES] + [c.estimates_of for c in rr.CLASSES])
        for t in texts:
            self.assertIsNone(INTERNAL.search(t), t)
            self.assertIsNone(VERDICT.search(t), t)
            for w in band_plain.FORBIDDEN:
                self.assertNotIn(w, t.lower(), t)
        self.assertEqual(set(rr.STATUS_SENTENCES), set(rr.ROW_STATUSES))
        self.assertEqual(set(rr.TREATMENT_SENTENCES), set(rr.TREATMENTS))
        self.assertEqual(set(rr.SCOPE_SENTENCES), set(rr.SCOPES_TODAY))

    def test_classes_on_their_own_state_match_the_set_up_check(self):
        """SPEC24 package 5: the register is the single source; the classes it marks
        ``every_pass_on_its_own`` are exactly those the set-up check reads from a pass's own
        state, and each may read "computed for the pass under study only"."""
        from physicroll import setup_check
        own = {c.id for c in rr.CLASSES if c.scope_today == 'every_pass_on_its_own'}
        self.assertEqual(own, set(rr.OWN_STATE_CLASS_IDS))
        self.assertEqual(own, set(setup_check.CASE_ONLY_IDS))
        for c in rr.CLASSES:
            if c.id in own:
                self.assertEqual(c.scope_after_phase, 'every_pass_on_its_own')
                self.assertIn('CASE_PASS_ONLY', rr.statuses_allowed(c, c.treatment, 'no'))
            elif c.treatment == 'EXIST_CASE':
                self.assertNotEqual(c.scope_today, 'case_pass_only', c.id)

    def test_every_status_is_reachable_by_some_row(self):
        seen = set()
        for p in bp.products():
            for r in rr.register(p.id):
                seen.update(r['statuses_allowed'])
        self.assertEqual(seen, set(rr.ROW_STATUSES))

    def test_unknown_class_and_bad_record_are_refused(self):
        with self.assertRaises(ValueError):
            rr.register_class('no_such_class')
        with self.assertRaises(ValueError):
            rr.RegisterClass('x', 'X', 'product', (), 'none', 'none', 'catalogue', (),
                             'X').validate()
        with self.assertRaises(ValueError):
            rr.RegisterClass('x', 'X', 'nowhere', (), 'none', 'none', 'catalogue',
                             ('L-SET-12',), 'X').validate()


class RegisterRowsTests(unittest.TestCase):

    def test_every_class_names_existing_register_rows(self):
        text = (ROOT / 'docs' / 'limitations.md').read_text(encoding='utf-8')
        ids = set(lim.register_ids(text))
        for c in rr.CLASSES:
            self.assertTrue(c.register_rows, c.id)
            for rid in c.register_rows:
                self.assertIn(rid, ids, c.id)

    def test_generated_block_is_current(self):
        text = (ROOT / 'docs' / 'limitations.md').read_text(encoding='utf-8')
        self.assertEqual(lim.block_text(text, 'reject-classes'), rr.render_limitations_block())


class DeterminismTests(unittest.TestCase):

    def test_json_safe_deterministic_and_without_nulls(self):
        def nulls(v, where=''):
            if v is None:
                return [where]
            if isinstance(v, dict):
                return [w for k, x in v.items() if k != 'limits' for w in nulls(x, f'{where}.{k}')]
            if isinstance(v, list):
                return [w for i, x in enumerate(v) for w in nulls(x, f'{where}[{i}]')]
            return []
        for p in bp.products():
            a = json.dumps(rr.register(p.id), allow_nan=False, sort_keys=False)
            b = json.dumps(rr.register(p.id), allow_nan=False, sort_keys=False)
            self.assertEqual(a, b, p.id)
            rows = rr.register(p.id)
            self.assertEqual([r['id'] for r in rows],
                             [c for c in rr.CLASS_IDS if c in {r['id'] for r in rows}])
            self.assertEqual(nulls(rows), [], p.id)


if __name__ == '__main__':
    unittest.main()
