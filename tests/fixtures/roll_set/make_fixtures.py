"""Make the roll-set fixture of SPEC30 package 10 (the app's other backup roll).

    python3 tests/fixtures/roll_set/make_fixtures.py

No committed demo has two backup rolls that differ, so the app's tests
(``tests/test_band_app_roll_set.py``) and the browser job (``tests_browser/fixtures.py``) read
one result made here by the engine itself:

- ``two-backup-rolls.result.json.gz``: the realistic-header worked example with the audit's R16
  observation (marks once per turn of a 0.72 m backup roll, seen at 10 and 13 m/s;
  ``tests/test_real_roll_set._r16``), the other backup roll entered in the app as 720 mm
  (``band_plain.case_from_answers``: the roll set [0.75, 0.72] m, the kinematics at their mean),
  run on the quick profile. The mark rule tests each roll and keeps the bottom one.

The file is ``band_diagnosis.result_json`` of ``diagnose(case)``, gzip-compressed. Remake it when
the engine's result changes (the app tests read it as committed).
"""
import copy
import gzip
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from physicroll import band_diagnosis as bd  # noqa: E402
from physicroll import band_plain as bpl  # noqa: E402

HERE = Path(__file__).resolve().parent
NAME = 'two backup rolls fixture'
OTHER_MM = 720


def two_rolls_case():
    """The R16 case with the other backup roll answered in the app (720 mm)."""
    from tests.test_real_roll_set import _raw, _r16
    one = _r16(_raw())
    one['name'] = NAME
    answers = bpl.answers_from_case(one)
    answers['values']['bur_diameter_other'] = OTHER_MM
    answers['way_in'] = 'causes'
    case = bpl.case_from_answers(answers, bpl.file_preset(one))
    case, _ = bpl.apply_profile(case, 'quick')
    return case


CASES = {'two-backup-rolls': two_rolls_case}


def make(name):
    t = time.time()
    r = bd.diagnose(copy.deepcopy(CASES[name]()))
    text = bd.result_json(r)
    with open(HERE / f'{name}.result.json.gz', 'wb') as raw:        # mtime 0: the same bytes
        with gzip.GzipFile(fileobj=raw, mode='wb', compresslevel=9, mtime=0) as f:
            f.write(text.encode('utf-8'))
    print(f'{name}: {time.time() - t:.0f} s, {len(text) // 1024} KB', flush=True)


if __name__ == '__main__':
    for n in sys.argv[1:] or CASES:
        make(n)
