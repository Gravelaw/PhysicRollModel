"""Make the fixture of SPEC30 package 11 (the app's "Between the passes", a stop, the coil
weight and the rolls the strip turns).

    python3 tests/fixtures/between_passes/make_fixtures.py

No committed demo enters waits between the passes, a stop, a weighed coil or a roll the strip
turns, so the app's tests (``tests/test_band_app_between_passes.py``) and the browser job
(``tests_browser/fixtures.py``) read one result made here by the engine itself:

- ``waits-and-stop.result.json.gz``: the along-coil worked example (the battery-foil route S1 to
  F2, F2 followed along the coil) with, entered through the app (``band_plain.case_from_answers``
  on the set-up way in): a wait of 4 h before F1 and before F2; the rolls after a stop of 60 min
  with the sprays off; a full entry coil of 2270 kg (about 98 % of a solid coil on the example's
  coil and core); one deflector roll on the exit side, 250 mm, 82 kg, a thin shell (the
  planner's steel shell of ``tests/test_real_idle_rolls.py``); and an oil flash point of
  125 °C, entered so that the fire row is judged (as ``tests/test_real_between_passes.py`` enters
  one). Run on the quick profile.

The file is ``band_diagnosis.result_json`` of ``diagnose(case, path='setup')``, gzip-compressed,
the engine marks it with ``path`` 'setup'. Remake it when the engine's result changes (the app tests read it as
committed).
"""
import copy
import gzip
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from physicroll import band_app  # noqa: E402
from physicroll import band_diagnosis as bd  # noqa: E402
from physicroll import band_plain as bpl  # noqa: E402

HERE = Path(__file__).resolve().parent
NAME = 'waits and stop fixture'
F1 = 'F1 0.050->0.030 mm (plant pass 1; 30 um assumed)'
F2 = 'F2 0.030->0.018 mm (plant pass 2, final)'
WAITS_H = {F1: 4, F2: 4}
COIL_KG = 2270
FLASH_C = 125
ROLL = {'name': 'deflector roll', 'side': 'exit', 'diameter_m': 250, 'mass_kg': 82,
        'form': 'thin_shell', 'wall_m': None, 'inertia_kg_m2': None, 'drag_torque_n_m': None}


def answers():
    """The along-coil worked example's answers with the package's inputs (set-up way in)."""
    pre = {p['id']: p for p in bpl.presets(band_app.load_worked_examples(ROOT / 'scenarios'))}
    p = pre['example_along_coil']
    a = bpl.answers_from_case(p['case'])
    a['way_in'] = 'setup'
    a['name'] = NAME
    v = a['values']
    v['bp_waits'] = [{'pass': r['label'], 'wait_before_s': WAITS_H.get(r['label'])}
                     for r in bpl.bp_route(p['case'])]
    v.update(ac_roll_start='after_standstill', ac_standstill=60, ac_standstill_coolant='off',
             ac_coil_mass=COIL_KG, idle_rolls=[dict(ROLL)], oil_flash_point=FLASH_C)
    a['origins']['oil_flash_point'] = 'estimated'
    return a, p


def waits_case():
    a, p = answers()
    case = bpl.case_from_answers(a, p)
    case, _ = bpl.apply_profile(case, 'quick')
    return case


CASES = {'waits-and-stop': waits_case}


def make(name):
    t = time.time()
    r = bd.diagnose(copy.deepcopy(CASES[name]()), path='setup')
    text = bd.result_json(r)
    with open(HERE / f'{name}.result.json.gz', 'wb') as raw:        # mtime 0: the same bytes
        with gzip.GzipFile(fileobj=raw, mode='wb', compresslevel=9, mtime=0) as f:
            f.write(text.encode('utf-8'))
    print(f'{name}: {time.time() - t:.0f} s, {len(text) // 1024} KB', flush=True)


if __name__ == '__main__':
    for n in sys.argv[1:] or CASES:
        make(n)
