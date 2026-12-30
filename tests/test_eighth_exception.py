"""The herringbone band in "Find causes" only where it applies (SPEC29 amendment A10, the eighth
recorded exception, register L-FRIC-11): the evidence for each alloy, the cause kept for every
alloy, the words on the page, the recorded places, the standstill line and the licence files."""
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from physicroll import band_app_assets
from physicroll import band_diagnosis as bd
from physicroll import band_faults as bf
from physicroll import band_plain as bpl
from physicroll import band_signatures as bs
from tests.test_engine_text_corrections import ARTIFACTS, DEMOS, demo
from tests.test_verify_additive import at, changed_again, va

ROOT = Path(__file__).resolve().parents[1]
CAUSE = 'herringbone_lubricant_film_breakdown'


def evidence(alloy, reduction, magnesium=None, orientation='chevron', pitch=None):
    """The evidence of the herringbone cause for one alloy and reduction; no solve."""
    screen = bs.herringbone_screen(reduction, 0.004,
                                   band_applies=bs.hard_al_mg(alloy, magnesium))
    screen['contact_length_basis'] = 'test'
    pitches = [] if pitch is None else [{'pitch_m': pitch, 'exit_speed_m_s': 10.0}]
    ctx = SimpleNamespace(
        obs={'orientation': orientation, 'gauge_variation_detected': None,
             'pitch_observations': pitches}, pitches=pitches,
        screens={'herringbone': screen, 'film_regime': None}, reduction=reduction)
    return bd._h_herringbone(ctx)


class TheRule(unittest.TestCase):
    def item(self, *a, **k):
        return next(e for e in evidence(*a, **k)[0] if e['criterion'] == 'pass reduction')

    def test_where_the_band_applies(self):
        for alloy, mg in (('AA5182', None), ('AA5754', None), ('AA5052', 2.5)):
            for r, verdict, weight in ((0.50, 'SUPPORTS', 'moderate'), (0.30, 'NEUTRAL', None),
                                       (0.20, 'CONTRADICTS', 'moderate')):
                e = self.item(alloy, r, mg)
                self.assertEqual((e['verdict'], e['weight']), (verdict, weight), (alloy, r))

    def test_elsewhere_it_counts_neither_way(self):
        for alloy, mg in (('AA1235', None), ('AA8079', None), ('AA8021', None), ('AA3104', 1.2),
                          ('AA5005', 0.8), ('AA5999', None)):
            for r in (0.60, 0.40, 0.30, 0.10):
                e = self.item(alloy, r, mg)
                self.assertEqual((e['verdict'], e['weight']), ('NEUTRAL', None), (alloy, r))
                self.assertIn('not compared', e['expected'])
                self.assertIn('Al-Mg alloys with 2 % Mg or more', e['expected'])

    def test_the_cause_stays_for_foil_on_its_marks_and_their_spacing(self):
        ev, pred = evidence('AA1235', 0.5, pitch=0.004)
        got = {e['criterion']: e['verdict'] for e in ev}
        self.assertEqual(got['orientation'], 'SUPPORTS')
        self.assertEqual(got['pitch vs contact length'], 'SUPPORTS')
        self.assertIsNone(pred['risk_level'])

    def test_no_single_direction_for_the_oil(self):
        row = next(h for h in bd.HYPOTHESES if h[0] == CAUSE)
        self.assertNotIn('viscous', row[3])
        self.assertTrue(any('sources disagree' in x for x in row[4]))
        for part in ('Sources disagree', 'above 42 °C', 'cold season', 'does not assess the oil'):
            self.assertIn(part, bpl.HERRINGBONE_FOIL_LINE)


class TheExamples(unittest.TestCase):
    def test_each_recorded_place_holds_the_recorded_value(self):
        eighth, *later = va.recorded_blocks()[3:]
        self.assertEqual(set(eighth), {f'{n}-demo.result.json' for n in DEMOS})
        for name, paths in eighth.items():
            committed = json.loads((ARTIFACTS / name).read_text(encoding='utf-8'))
            for path, (before, after) in paths.items():
                self.assertNotEqual(before, after)
                if changed_again(name, path, after, later):
                    continue
                if after is None:
                    self.assertRaises((KeyError, IndexError), at, committed, path)
                    continue
                self.assertEqual(va.digest(at(committed, path.removesuffix(' (list)'))), after, path)

    def test_the_result_follows_the_alloy(self):
        for name in DEMOS:
            r = demo(name)
            h = next(x for x in r['hypotheses'] if x['id'] == CAUSE)
            e = next(x for x in h['evidence'] if x['criterion'] == 'pass reduction')
            applies = bs.hard_al_mg(r['inputs']['material']['alloy'],
                                    r['inputs']['material'].get('magnesium_wt_pct'))
            self.assertEqual('not compared' in e['expected'], applies != 'yes', name)
            self.assertEqual(r['screens']['herringbone']['status'] == 'NO_COMPARISON_OTHER_ALLOY',
                             applies != 'yes', name)


class ThePageAndTheInstaller(unittest.TestCase):
    def test_the_card_says_when_the_mill_must_stand(self):
        line = bf.STANDSTILL_LINE
        self.assertEqual(band_app_assets.__dict__.get('PAGE', Path(
            band_app_assets.__file__).read_text(encoding='utf-8')).count(line), 2)

    def test_the_licence_files_stand_in_the_installed_folder(self):
        iss = (ROOT / 'packaging/windows/band-app.iss').read_text(encoding='utf-8')
        for source, name in (('..\\..\\LICENSE', 'LICENSE.txt'), ('..\\..\\NOTICE', 'NOTICE.txt'),
                             ('..\\THIRD-PARTY-NOTICES.md', 'THIRD-PARTY-NOTICES.txt')):
            self.assertIn(f'Source: "{source}"; DestDir: "{{app}}"; DestName: "{name}"', iss)
            self.assertTrue((ROOT / 'packaging/windows' / source.replace('\\', '/')).is_file())


if __name__ == '__main__':
    unittest.main()
