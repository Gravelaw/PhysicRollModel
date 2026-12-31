"""The foil examples as they were before SPEC29 amendment A12 (friction 0.03 on every pass, the
mattress foil model where the sheet model stops, no computed heat share), for the tests on other
subjects that pin numbers of them. Those settings stay valid options, so the engine must go on giving
the same numbers for them. ``fixtures/scenarios_before_a12``: the inputs; ``fixtures/
results_before_a12``: the committed results of that time, for the tests that start from a stored
profile."""
import gzip
import json
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent / 'fixtures'
SCENARIOS = FIXTURES / 'scenarios_before_a12'
RESULTS = FIXTURES / 'results_before_a12'


def path(name):
    """The input file of ``battery_foil`` ... ``setup_check_forces`` before A12."""
    return SCENARIOS / f'band_diagnosis_{name}.json'


def scenario(name):
    return json.loads(path(name).read_text(encoding='utf-8'))


def result(name):
    """The stored result of ``battery-foil-demo`` and the other foil examples before A12."""
    raw = gzip.decompress((RESULTS / f'{name}.result.json.gz').read_bytes())
    return json.loads(raw.decode('utf-8'))
