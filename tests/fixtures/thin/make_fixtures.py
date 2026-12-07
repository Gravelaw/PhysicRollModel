"""Make the thin-gauge fixtures of SPEC29 packages 18 and 19 (the app's thin and doubled views).

    python3 tests/fixtures/thin/make_fixtures.py

No committed demo has a single-sheet pass below 12 µm or a doubled last pass, so the app's
tests (``tests/test_band_app_thin.py``) and the browser job (``tests_browser/fixtures.py``) read
two results made here by the engine itself, from the engine tests' own fixtures (coarse
numerics, as ``tests/test_setup_check_passes.py``):

- ``thin-setup.result.json.gz``: ``tests/test_thin_roll_gap.two_pass_fixture`` (the set-up demo's
  mill, a route 25 -> 13.8 -> 8 µm single sheet, the last pass at friction 0.03): the second foil
  model's roll gap, marked not credible and not used; the friction pair; the floor and the force
  records; the gauge-noise line on the thickness row.
- ``doubled-setup.result.json.gz``: ``tests/test_thin_doubled.doubled_fixture`` (the same mill,
  converter foil) with its gauges set to a route 18 -> 9 µm then a doubled last pass 2 x 9 ->
  2 x 4.5 µm, and a recipe that proposes passes from 50 µm: the doubled pass estimated as one
  strip of twice the gauge with its rule rows, the recipe's doubled-pass row after the
  proposal, and the pinhole band "by agreement" at 4.5 µm per sheet.

Each file is ``band_diagnosis.result_json`` of ``diagnose(case, path='setup')``, gzip-compressed.
Remake them when the engine's result changes (the app tests read them as committed).
"""
import gzip
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from physicroll import band_diagnosis as bd  # noqa: E402

HERE = Path(__file__).resolve().parent
RECIPE = {'mode': 'propose', 'provenance': 'test fixture: passes proposed from 50 µm to the '
          'gauge before doubling', 'stock_thickness_m': 50e-6, 'grid_steps': 18}


def thin_case():
    from tests.test_thin_roll_gap import two_pass_fixture
    c = two_pass_fixture()
    c['name'] = 'thin set-up fixture'
    c['setup_check']['recipe'] = None
    return c


def doubled_case():
    from tests.test_thin_doubled import doubled_fixture
    c = doubled_fixture()
    c['name'] = 'doubled set-up fixture'
    # capacitor-foil gauges: the route 18 -> 9 µm, then the doubled pass 2 x 9 -> 2 x 4.5 µm
    # (the printed doubled route of LG-CN45B); 4.5 µm per sheet is "by agreement" in the
    # pinhole table of GB/T 3198-2020
    t1, t2 = c['schedule']
    t1.update(label='T1 0.018->0.009 mm', entry_thickness_m=18e-6, exit_thickness_m=9e-6)
    t2.update(label='T2 2 x 0.009->2 x 0.0045 mm (doubled)', entry_thickness_m=9e-6,
              exit_thickness_m=4.5e-6)
    for k in ('entry_thickness_m', 'exit_thickness_m'):
        c['pass'][k] = t1[k]
    c['setup_check']['route_labels'] = [t1['label'], t2['label']]
    c['setup_check']['recipe'] = dict(RECIPE)
    return c


CASES = {'thin-setup': thin_case, 'doubled-setup': doubled_case}


def make(name):
    t = time.time()
    r = bd.diagnose(CASES[name](), path='setup')
    text = bd.result_json(r)
    with open(HERE / f'{name}.result.json.gz', 'wb') as raw:        # mtime 0: the same bytes
        with gzip.GzipFile(fileobj=raw, mode='wb', compresslevel=9, mtime=0) as f:
            f.write(text.encode('utf-8'))
    print(f'{name}: {time.time() - t:.0f} s, {len(text) // 1024} KB', flush=True)


if __name__ == '__main__':
    for n in sys.argv[1:] or CASES:
        make(n)
