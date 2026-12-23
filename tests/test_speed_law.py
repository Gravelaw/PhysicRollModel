"""The selectable friction-against-speed law (SPEC25 package 1, ``tribology.speed_law``).

The law is validated in ``band_process.validate_speed_law``, evaluated by ONE helper
(``bite_tribology.speed_law_friction``, anchored at the pass's friction at its operating exit
speed) and used in ONE place: one more named friction end of the exit speed in the set-up
check's sensitivity run ("friction from the law you entered", ``entered_law``; SPEC25 A3 (a)),
with its own cells, windows and words, never merged into a range with the tool's ends.

One engine fixture: the coarse F1 fixture of ``tests/test_setup_check_speed`` (exit speed only,
two workers) with a plateau-plus-exponential law entered (u0 10 m/s, A 0.05): base, accuracy,
four stencil states at each of the three ends and at most two window checks per end (20 states
measured). About 20 s alone on the development machine. Everything else calls the pure parts
with stated values. The identity at the operating speed is exact (the change is formed first and
is exactly zero, L8); the moved frictions are compared exactly with the helper (the same
arithmetic in the same order).
"""
import copy
import json
import math
import re
import unittest
from pathlib import Path

from physicroll import band_diagnosis as bd
from physicroll import band_plain as bplain
from physicroll import band_process as bp
from physicroll import band_report as brep
from physicroll import bite_tribology as bt
from physicroll import reject_register as rr
from physicroll import setup_sensitivity as ss
from physicroll.band_plain import FORBIDDEN
from tests.test_setup_check_speed import BAD_WORDS, BRACKET, fixture

ROOT = Path(__file__).resolve().parents[1]
SCEN = ROOT / 'scenarios' / 'band_diagnosis_setup_check.json'
DEMO = ROOT / 'artifacts' / 'band_diagnosis' / 'setup-check-demo.result.json'
VERIFY = ROOT / 'docs' / 'dev' / 'gap-implementation' / 'verify_tests.sh'
PLATEAU = {'form': 'plateau_exponential', 'e_folding_speed_m_s': 10.0,
           'standstill_excess': 0.05, 'provenance': 'test: a stated law, not a mill'}
POWER = {'form': 'power', 'exponent': 0.3, 'valid_from_m_s': 0.4,
         'provenance': 'test: a stated power law'}
ENGINE_TOKEN = re.compile(r'\b[A-Z]{3,}_[A-Z_]+\b')


def law(**kw):
    return bp.validate_speed_law(dict(PLATEAU, **kw))


class Validation(unittest.TestCase):
    def refused(self, value, *words):
        with self.assertRaises(ValueError) as cm:
            bp.validate_speed_law(value)
        for w in words:
            self.assertIn(w, str(cm.exception))
        return str(cm.exception)

    def test_each_key_has_its_message(self):
        """L1, strict keys: every key, each form's required keys, a zero e-folding speed."""
        self.refused([], 'tribology.speed_law must be null or an object')
        self.refused(dict(PLATEAU, slope=1.0), 'unknown keys', 'slope')
        self.refused(dict(PLATEAU, form='linear'), 'tribology.speed_law.form must be')
        for p in (None, '', '  ', 3):
            self.refused(dict(PLATEAU, provenance=p), 'tribology.speed_law.provenance must be')
        for k in ('e_folding_speed_m_s', 'standstill_excess'):
            v = dict(PLATEAU)
            del v[k]
            self.refused(v, f'tribology.speed_law.{k} must be given for the plateau_exponential')
        t = self.refused(dict(PLATEAU, e_folding_speed_m_s=0.0),
                         'tribology.speed_law.e_folding_speed_m_s must be in (0, 100]')
        self.assertIn('zero e-folding speed', t)
        for bad in (-1.0, 100.5, True, float('nan'), '10'):
            self.refused(dict(PLATEAU, e_folding_speed_m_s=bad), 'e_folding_speed_m_s must be')
        for bad in (-0.01, 0.31, False):
            self.refused(dict(PLATEAU, standstill_excess=bad), 'standstill_excess must be')
        self.refused(dict(PLATEAU, exponent=0.2), 'tribology.speed_law.exponent must be null')
        self.refused(dict(PLATEAU, valid_from_m_s=1.0), 'valid_from_m_s must be null')
        self.refused({'form': 'power', 'provenance': 'x'},
                     'tribology.speed_law.exponent must be given for the power form')
        for bad in (-0.1, 2.1):
            self.refused(dict(POWER, exponent=bad), 'tribology.speed_law.exponent must be in')
        for bad in (0.0, -1.0):
            self.refused(dict(POWER, valid_from_m_s=bad), 'valid_from_m_s must be > 0')
        self.refused(dict(POWER, e_folding_speed_m_s=1.0), 'e_folding_speed_m_s must be null')

    def test_normalised_and_absent(self):
        """Six keys, null where not used; absent: the validated tribology has no such key, so
        every committed result is unchanged (no added key)."""
        self.assertEqual(law(), dict(PLATEAU, exponent=None, valid_from_m_s=None))
        out = bp.validate_speed_law(dict(POWER, valid_from_m_s=None))
        self.assertIsNone(out['valid_from_m_s'])
        case = bd.load_case(SCEN)
        self.assertNotIn('speed_law', case['tribology'])
        self.assertNotIn('speed_law', bd.validate_case(case)['tribology'])
        committed = json.loads(DEMO.read_text(encoding='utf-8'))
        self.assertNotIn('speed_law', committed['inputs']['tribology'])
        case['tribology']['speed_law'] = None
        self.assertNotIn('speed_law', bd.validate_case(case)['tribology'])
        case['tribology']['speed_law'] = dict(PLATEAU)
        eff = bd.validate_case(case)
        self.assertEqual(eff['tribology']['speed_law']['form'], 'plateau_exponential')
        self.assertEqual(bd.validate_case(eff)['tribology']['speed_law'],
                         eff['tribology']['speed_law'])    # a validated case validates again


class Helper(unittest.TestCase):
    def test_identity_at_the_operating_speed(self):
        """L8: u = u_op gives mu_op exactly, both forms."""
        for lw in (law(), law(standstill_excess=0.3, e_folding_speed_m_s=0.7),
                   bp.validate_speed_law(POWER), bp.validate_speed_law(dict(POWER, exponent=2))):
            for mu, u in ((0.03, 13.0), (0.0123456789, 0.45), (0.29, 99.0)):
                self.assertEqual(bt.speed_law_friction(lw, mu, u, u), (mu, 'COMPUTED'))

    def test_monotone_fall_and_flat_forms(self):
        speeds = [0.5 * k for k in range(1, 60)]
        for lw in (law(), bp.validate_speed_law(POWER)):
            mus = [bt.speed_law_friction(lw, 0.03, 10.0, u)[0] for u in speeds]
            self.assertTrue(all(a > b for a, b in zip(mus, mus[1:])), lw['form'])
        for lw in (law(standstill_excess=0.0), bp.validate_speed_law(dict(POWER, exponent=0))):
            for u in speeds:
                self.assertEqual(bt.speed_law_friction(lw, 0.03, 10.0, u)[0], 0.03)
        lw = law()     # the printed form, anchored (closed form)
        mu, _ = bt.speed_law_friction(lw, 0.03, 10.0, 20.0)
        self.assertAlmostEqual(mu, 0.03 + 0.05 * (math.exp(-2.0) - math.exp(-1.0)), delta=1e-17)

    def test_outside_the_law_range(self):
        """Power below ``valid_from_m_s``: OUTSIDE_LAW_RANGE and no value (L10); a speed that is
        not positive is never divided by (L1)."""
        lw = bp.validate_speed_law(POWER)
        self.assertEqual(bt.speed_law_friction(lw, 0.03, 10.0, 0.39), (None, 'OUTSIDE_LAW_RANGE'))
        self.assertEqual(bt.speed_law_friction(lw, 0.03, 0.3, 10.0), (None, 'OUTSIDE_LAW_RANGE'))
        self.assertEqual(bt.speed_law_friction(lw, 0.03, 10.0, 0.4)[1], 'COMPUTED')
        for u in (0.0, -1.0):
            self.assertEqual(bt.speed_law_friction(law(), 0.03, 10.0, u)[1], 'OUTSIDE_LAW_RANGE')
            self.assertEqual(bt.speed_law_friction(bp.validate_speed_law(dict(
                POWER, valid_from_m_s=None)), 0.03, 10.0, u)[1], 'OUTSIDE_LAW_RANGE')


class PureEnd(unittest.TestCase):
    """The entered end on stated values (no engine)."""

    def test_one_more_end_of_the_exit_speed_only(self):
        trib = {'friction_closure': None, 'use_computed_friction': False,
                'speed_law': law()}
        self.assertEqual(ss.friction_ends({'tribology': trib}, 'exit_speed'),
                         ['friction_held', 'placeholder_law', 'entered_law'])
        for s in ('oil_inlet_temperature', 'roll_roughness'):
            self.assertEqual(ss.friction_ends({'tribology': trib}, s),
                             ['friction_held', 'placeholder_law'])
        no_law = dict(trib)
        del no_law['speed_law']
        self.assertEqual(ss.friction_ends({'tribology': no_law}, 'exit_speed'),
                         ['friction_held', 'placeholder_law'])
        self.assertIn('entered_law', rr.FRICTION_ENDS)
        self.assertTrue(rr.linked('exit_speed', 'mill_force', end='entered_law'))
        self.assertEqual(ss.END_WORDS['entered_law'], 'friction from the law you entered')
        self.assertEqual(brep.SC_END_WORDS['entered_law'], 'friction from the law you entered')

    def context(self, lw, u_op=13.0, mu_op=0.03):
        return {'status': 'FORMED', 'friction_used': mu_op, 'heat_share_anchor': None,
                'entered': ss.entered_context(lw, mu_op, u_op)}

    def test_no_state_where_the_law_gives_none(self):
        """Below the law's range and where it gives a friction the roll gap refuses: no state is
        run, the status and a plain reason (never a clamp, never another end's number)."""
        sub = bd.load_case(SCEN)
        sub['pass']['exit_speed_m_s'] = 0.3
        lc = self.context(bp.validate_speed_law(POWER), u_op=1.0)
        job, set_ = ss.end_job(lc, 'entered_law', sub, ss._BY_NAME['exit_speed'])
        self.assertEqual(job['law_refused']['status'], 'OUTSIDE_LAW_RANGE')
        self.assertEqual(set_['law_status'], 'OUTSIDE_LAW_RANGE')
        self.assertNotIn('friction_coefficient', set_)
        self.assertIn('valid from 0.4 m/s', job['law_refused']['reason'])
        out = ss.state(job)
        self.assertEqual(out, {'status': 'OUTSIDE_LAW_RANGE',
                               'reason': job['law_refused']['reason']})
        sub['pass']['exit_speed_m_s'] = 0.5          # 0.03 (0.5/13)^-2 = 20.3
        lc = self.context(bp.validate_speed_law(dict(POWER, exponent=2.0)))
        job, _ = ss.end_job(lc, 'entered_law', sub, ss._BY_NAME['exit_speed'])
        self.assertEqual(job['law_refused']['status'], 'BITE_REFUSED')
        self.assertIn('does not accept', job['law_refused']['reason'])
        lc = self.context(law(standstill_excess=0.3, e_folding_speed_m_s=1.0), mu_op=0.01,
                          u_op=0.5)
        mu, why = ss.entered_friction(lc['entered'], 13.0)     # below zero
        self.assertIsNone(mu)
        self.assertEqual(why[0], 'BITE_REFUSED')
        self.assertEqual(ss.entered_context(bp.validate_speed_law(POWER), 0.03, 0.3)['status'],
                         'NOT_FORMED')

    def test_cell_of_a_point_without_state(self):
        """A stencil point the law refuses gives the cell that status with its reason and plain
        words; not a failed state (no failed-state flag)."""
        m = {'bite_model': 'experimental_mattress', 'stack': {}}
        row = {'class_id': 'mill_force', 'status': 'WITHIN_LIMIT', 'value': 5e5, 'limit': 6e6,
               'limit_kind': 'max', 'margin': 5.5e6, 'margin_fraction': 0.9,
               'value_unit': 'N', 'limit_unit': 'N', 'plain_name': 'Roll force',
               'limit_origin': 'entered'}
        reason = 'at 12.4 m/s the law you entered is not used: it is valid from 12.5 m/s'
        pts = {(0, 1): ({'rows': {'P': {'mill_force': row}}, 'markers': {'P': m}}, ''),
               (0, -1): (None, ss.LawRefusal(reason, 'OUTSIDE_LAW_RANGE')),
               (1, 1): ({'rows': {'P': {'mill_force': row}}, 'markers': {'P': m}}, ''),
               (1, -1): (None, ss.LawRefusal(reason, 'OUTSIDE_LAW_RANGE'))}
        s = {'name': 'exit_speed', 'steps_si': [0.26, 0.65], 'steps': [0.02, 0.05],
             'end': 'entered_law', 'friction': ss.FRICTION_ENTERED, 'unit': 'm/s',
             'words': 'the exit speed', 'kind': 'rel'}
        mctx = type('M', (), {'case': {'tribology': {'use_computed_friction': False}}})()
        flags = []
        cells = ss._cells_of(mctx, {'label': 'P'}, s, 'P', 'P', 'mill_force', row,
                             {'rows': {'P': {'mill_force': row}}, 'markers': {'P': m}}, pts,
                             {'threshold': 1.0}, False, flags)
        self.assertTrue(cells)
        for c in cells:
            self.assertEqual(c['status'], 'OUTSIDE_LAW_RANGE')
            self.assertEqual(type(c['reason']), str)
            self.assertIn(reason, c['words'])
            self.assertIn(ss.FRICTION_ENTERED, c['words'])
            self.assertFalse(BAD_WORDS.search(c['words']), c['words'])
        self.assertEqual(flags, [])
        json.dumps(cells, allow_nan=False)
        self.assertIn('BITE_REFUSED', ss.CELL_STATUSES)
        for st in ss.LAW_CELL_STATUSES:
            self.assertIn(st, brep.SENS_CELL_WORDS)
            self.assertIn(st, ss.NOT_ESTABLISHED_STATUSES)

    def test_sentence_with_a_law_on_stated_values(self):
        """SPEC24 A10 (c) pattern: one more end, the user's own statement with its provenance,
        not checked; a mill can lie outside every end; never "the range covers"."""
        fe = {'ends': ['friction_held', 'placeholder_law', 'entered_law'],
              'own_end': 'friction_held', 'law_status': 'FORMED', 'law_reason': '',
              'friction_used': 0.03, 'heat_share': 'HELD_NO_COMPUTED_SHARE',
              'heaters_entered': False,
              'laws': {'placeholder_law': {'dmu_du_per_m_s': -0.00164}},
              'entered_law': {'status': 'FORMED', 'law': bp.validate_speed_law(POWER),
                              'dmu_du_per_m_s': -0.000692, 'settings': ['exit_speed']}}
        m = type('M', (), {'case': {'tribology': {'use_computed_friction': False}}})()
        t = ss.friction_ends_sentence(m, fe)
        no_law = ss.friction_ends_sentence(m, dict(fe, ends=fe['ends'][:2], entered_law=None))
        self.assertTrue(t.startswith(no_law))        # the tool's ends keep their sentence
        tail = t[len(no_law):]
        self.assertEqual(tail, (
            ' With the law you entered, the exit speed is shown at one more end, "friction from '
            'the law you entered" (power law against the strip exit speed, exponent 0.3, used '
            'from 0.4 m/s; anchored at the friction of this pass at its exit speed; -0.000692 '
            'per m/s at this pass). That law is your statement about the mill, from: test: a stated power law. The tool does '
            'not check it, and the oil inlet temperature and the work-roll roughness do not act '
            'through it. A mill can lie outside every end, this one included.'))
        self.assertNotIn('range covers', t)
        self.assertFalse(BRACKET.search(t), t)
        flat = dict(fe, entered_law=dict(fe['entered_law'], dmu_du_per_m_s=-2.26e-7))
        self.assertIn('-0.000000226 per m/s at this pass', ss.friction_ends_sentence(m, flat))
        nf = dict(fe, entered_law={'status': 'NOT_FORMED', 'reason': 'the pass runs at 0.3 m/s, '
                                   'below the 0.4 m/s the law you entered is valid from'})
        self.assertIn('is not shown as an end on this pass', ss.friction_ends_sentence(m, nf))
        for x in (t, ss.friction_ends_sentence(m, nf)):
            self.assertFalse(BAD_WORDS.search(x), x)
            for w in FORBIDDEN:
                self.assertNotIn(w, x.lower(), x)

    def test_app_words_for_the_ends(self):
        self.assertEqual(bplain.ends_heading(['friction_held', 'placeholder_law']),
                         'Two ends, each an assumption of the tool.')
        self.assertEqual(bplain.ends_heading(['friction_held', 'placeholder_law',
                                              'entered_law']),
                         'Three ends: two assumptions of the tool and the law you entered.')
        self.assertEqual(bplain.ends_heading(['a', 'b', 'c']),
                         'Three ends, each an assumption of the tool.')
        self.assertEqual(bplain.ends_note(['friction_held', 'placeholder_law']),
                         'Two ends, one row each: the tool\'s two assumptions on friction (see '
                         'the box above). Read them together.')
        self.assertIn('Four ends, one row each', bplain.ends_note(['a', 'b', 'c', 'entered_law']))
        self.assertEqual(bplain.ends_heading([]), '')


class EnteredLawRun(unittest.TestCase):
    """The engine fixture with the plateau law entered: three ends of the exit speed."""

    @classmethod
    def setUpClass(cls):
        c = fixture()
        c['tribology']['speed_law'] = dict(PLATEAU)
        spy = {}
        orig = ss.assemble

        def assemble(mctx, passes, states, **kw):
            out = orig(mctx, passes, states, **kw)
            if kw.get('other_ends', True):
                spy['final'] = (mctx, passes, dict(states))
            return out
        ss.assemble = assemble
        try:
            cls.r = json.loads(bd.result_json(bd.diagnose(c, path='setup', lean=True)))
        finally:
            ss.assemble = orig
        cls.sv = cls.r['setup_check']['sensitivity']
        cls.mctx, cls.passes, cls.states = spy['final']
        cls.ent = next(e for e in cls.passes if e['status'] == 'COMPUTED')
        cls.lab = cls.ent['label']

    def cells(self, end, cid='mill_force', quantity='value'):
        return [c for c in self.sv['cells'] if c['setting'] == 'exit_speed'
                and c['class_id'] == cid and c['quantity'] == quantity and c.get('end') == end]

    def test_three_named_ends_with_their_own_cells(self):
        s = self.sv['passes'][0]['settings'][0]
        self.assertEqual(s['ends'], ['friction_held', 'placeholder_law', 'entered_law'])
        self.assertEqual(self.sv['failed_states'], [])
        self.assertLessEqual(self.sv['state_count'], 2 + 3 * 4 + 3 * 2)
        n = {e: len([c for c in self.sv['cells'] if c.get('end') == e]) for e in s['ends']}
        self.assertEqual(len(set(n.values())), 1, n)
        law_c = self.cells('entered_law')
        self.assertEqual([c['status'] for c in law_c], ['LINEAR'])
        self.assertLess(law_c[0]['d_per_unit'][0], 0)        # friction falls with speed
        self.assertIn(ss.FRICTION_ENTERED, law_c[0]['words'])
        self.assertEqual([c['status'] for c in self.cells('friction_held')], ['NO_LINK_IN_MODEL'])
        self.assertNotIn(ss.LINK_FLAG, self.sv['flags'])
        self.assertIn(ss.ENTERED_BASIS, self.sv['basis'])
        self.assertIn(ss.ENTERED_LIMITATION, self.sv['limitations'])
        self.assertIn('entered_law', self.sv['speed_terms'][self.lab]['ends'])

    def test_frictions_are_the_helper_and_the_identity_is_exact(self):
        """Every moved state's friction is the helper's at its speed (same arithmetic); with
        the speed not moved the friction is exactly the one the base state used (L8)."""
        lc = self.ent['_law']
        u0 = self.ent['sub']['pass']['exit_speed_m_s']
        for k in (0, 1):
            for sign in (1, -1):
                sub, set_ = self.ent['_end_subs'][f'{self.lab}|exit_speed|entered_law|{k}|{sign}']
                u = sub['pass']['exit_speed_m_s']
                mu, st = bt.speed_law_friction(self.mctx.case['tribology']['speed_law'],
                                               lc['friction_used'], u0, u)
                self.assertEqual(st, 'COMPUTED')
                self.assertEqual(sub['pass']['friction_coefficient'], mu)
                self.assertEqual(set_['friction_coefficient'], mu)
                self.assertLess(mu * sign, lc['friction_used'] * sign)   # falls with speed
        job, set_ = ss.end_job(lc, 'entered_law', copy.deepcopy(self.ent['sub']),
                               ss._BY_NAME['exit_speed'])
        self.assertEqual(set_['friction_coefficient'], lc['friction_used'])

    def test_line_and_once_per_pass_sentence(self):
        line = next(x for x in self.sv['setting_windows'] if x['setting'] == 'exit_speed')
        self.assertEqual(line['ends'], ['friction_held', 'placeholder_law', 'entered_law'])
        self.assertIn('With friction from the law you entered, ', line['sentence'])
        fe = self.sv['pass_statements'][0]['friction_ends']
        self.assertEqual(fe['ends'], ['friction_held', 'placeholder_law', 'entered_law'])
        t = fe['sentence']
        for w in ('your statement about the mill', 'test: a stated law, not a mill',
                  'The tool does not check it', 'A mill can lie outside every end',
                  'a mill can lie outside both ends',
                  'against the strip exit speed, e-folding speed 10 m/s'):
            self.assertIn(w, t)
        self.assertNotIn('range covers', t)
        self.assertEqual(fe['entered_law']['status'], 'FORMED')
        self.assertLess(fe['entered_law']['dmu_du_per_m_s'], 0)
        for x in ss.all_sentences(self.sv):
            self.assertFalse(BAD_WORDS.search(x), x)
            self.assertFalse(BRACKET.search(x), x)
            for w in FORBIDDEN:
                self.assertNotIn(w, x.lower(), x)

    def test_report_and_app_render_three_named_rows(self):
        """The report's windows table and the app's window cards take the ends from the
        result: three named rows under the exit speed, no internal code in the text."""
        html = brep.render_band_report(self.r)
        a = html.index('<table class="wt">')
        table = html[a:html.index('</table>', a)]
        for end in ('friction_held', 'placeholder_law', 'entered_law'):
            self.assertEqual(table.count(f'<th scope="row" class="endn">'
                                         f'{brep._e(brep.SC_END_WORDS[end])}</th>'), 1, end)
        v = bplain.setup_sensitivity_view(self.r)
        s = next(x for x in v['windows'][0]['settings'] if x['id'] == 'exit_speed')
        self.assertEqual([x['end_words'] for x in s['rows']],
                         [brep.SC_END_WORDS[e] for e in ('friction_held', 'placeholder_law',
                                                         'entered_law')])
        self.assertTrue(s['two_ends'])
        self.assertIn('Three ends, one row each', s['ends_note'])
        st = v['statements'][0]
        self.assertEqual(st['friction_ends_heading'],
                         'Three ends: two assumptions of the tool and the law you entered.')
        for t in [st['friction_ends'], st['friction_ends_heading'], st['sentence'],
                  s['ends_note']] + [x['end_words'] for x in s['rows']] + \
                v['windows'][0]['sentences'] + v['speed_terms'] + v['limitations']:
            self.assertEqual(ENGINE_TOKEN.findall(t), [], t)
            self.assertNotIn('entered_law', t)
        from tests.test_band_app_issue88_moves import check_card       # its word budget
        check_card(self, self.r)
        from physicroll import band_app_assets
        js = band_app_assets.APP_JS
        self.assertIn('st.friction_ends_heading ||', js)
        self.assertIn('s.ends_note ||', js)


class Formatting(unittest.TestCase):
    def test_three_significant_figures_at_any_size(self):
        """``setup_check._g`` (review of SPEC25 package 1): three significant figures without
        an exponent at any size, exact zero '0', never a minus zero or a bare point (L11,
        L17)."""
        from physicroll.setup_check import _g
        for x, want in ((0, '0'), (0.0, '0'), (-0.0, '0'), (3e-7, '0.0000003'),
                        (-3e-7, '-0.0000003'), (1.23e-5, '0.0000123'), (0.000123, '0.000123'),
                        (0.03, '0.03'), (1234.5, '1230'), (1.2e7, '12000000'),
                        (-12.345, '-12.3'), (9.996, '10'), (-0.0009996, '-0.001')):
            self.assertEqual(_g(x), want, x)
        for k in range(-12, 12):
            for m in (1.0, 1.234, 9.999, -4.56):
                t = _g(m * 10.0 ** k)
                self.assertNotIn('e', t)
                self.assertFalse(t.endswith('.'), t)
                self.assertNotEqual(t, '-0')
                self.assertNotRegex(t, r'\.\d*0$')
                self.assertLessEqual(len(t.lstrip('-').replace('.', '').strip('0')), 3, t)


class Helpers(unittest.TestCase):
    def test_verify_helper_lists_this_module(self):
        self.assertRegex(VERIFY.read_text(encoding='utf-8'), r'tests\.test_speed_law\b')


if __name__ == '__main__':
    unittest.main()
