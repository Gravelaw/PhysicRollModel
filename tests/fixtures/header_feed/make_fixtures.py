"""Make the fixtures of SPEC30 package 12 (the app's header as fed, and the one-sided facts on
the set-up result).

    python3 tests/fixtures/header_feed/make_fixtures.py [name ...]

No committed demo enters a feed of the spray header or a strip off the barrel centre, so the app's
tests (``tests/test_band_app_header_feed.py``) and the browser job (``tests_browser/fixtures.py``)
read results made here by the engine itself, each from the set-up worked example entered through
the app (``band_plain.case_from_answers`` on the set-up way in), run on the quick profile:

- ``one-sided-header.result.json.gz``: the header fed at the end of nozzle 1 with the pressure
  6.8 % lower at the far end (the published reference of ``spray_rows.FEED_REFERENCE``, used
  here only as a test value). The header cools one side more, so the full-length roll model
  applies on every checked pass (``setup_check.full_length``, ``one_sided`` on the rows).
- ``centre-fed-header.result.json.gz``: the header fed in the middle with the same fall: a
  symmetric header, so ``width.thermal_steady.one_sided`` stores a largest mirror difference of
  0.0 with no place, and the half model applies.
- ``off-centre.result.json.gz``: no feed; the strip centre 10 mm off the barrel centre (the
  thickness row says why its estimate with the rolls touching is missing).

Each file is ``band_diagnosis.result_json`` of ``diagnose(case, path='setup')``, gzip-compressed
(mtime 0). Remake them when the engine's result changes (the app tests read them as committed).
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
FALL_PERCENT = 6.8
OFF_CENTRE_MM = 10.0
BARREL_MM = 1500.0                 # the example's barrel length


def answers(name):
    """The set-up worked example's answers with the fixture's inputs (set-up way in)."""
    pre = {p['id']: p for p in bpl.presets(band_app.load_worked_examples(ROOT / 'scenarios'))}
    p = pre['example_setup_check']
    a = bpl.answers_from_case(p['case'])
    a['way_in'] = 'setup'
    a['name'] = f'{name} fixture'
    v = a['values']
    if name == 'one-sided-header':
        v.update(spray_feed_end='near', spray_feed_fall=FALL_PERCENT)
    elif name == 'centre-fed-header':
        v.update(spray_feed_end='centre', spray_feed_fall=FALL_PERCENT)
    else:
        v['strip_centre'] = BARREL_MM / 2 + OFF_CENTRE_MM       # mm on the barrel
        a['origins']['strip_centre'] = 'estimated'
    return a, p


def case_of(name):
    a, p = answers(name)
    case = bpl.case_from_answers(a, p)
    case, _ = bpl.apply_profile(case, 'quick')
    return case


NAMES = ('one-sided-header', 'centre-fed-header', 'off-centre')


def make(name):
    t = time.time()
    r = bd.diagnose(copy.deepcopy(case_of(name)), path='setup')
    text = bd.result_json(r)
    with open(HERE / f'{name}.result.json.gz', 'wb') as raw:        # mtime 0: the same bytes
        with gzip.GzipFile(fileobj=raw, mode='wb', compresslevel=9, mtime=0) as f:
            f.write(text.encode('utf-8'))
    print(f'{name}: {time.time() - t:.0f} s, {len(text) // 1024} KB', flush=True)


if __name__ == '__main__':
    for n in sys.argv[1:] or NAMES:
        make(n)
