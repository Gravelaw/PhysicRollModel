"""Run definitions shared by trace_runs.py and perturb.py (no file inside the repository is
written: band_cli/band_survey are called as functions, results are returned as text).

Process pools: setup_check.run_jobs, setup_sensitivity.run_states and band_survey's
_parallel_rows all use multiprocessing.get_context('spawn') and fall back to running the same
jobs in the calling process when the pool cannot start (documented as giving identical
results). `force_serial()` makes get_context raise OSError at run time, so every job runs in
this process, where the tracer / perturbation is installed.
"""
import copy
import json
import multiprocessing
import os
import sys

REPO = '/home/user/PhysicRollModel'
sys.pycache_prefix = os.path.dirname(os.path.abspath(__file__)) + '/pycache'   # never write .pyc into the repo
os.environ['PYTHONPYCACHEPREFIX'] = sys.pycache_prefix
sys.path.insert(0, REPO)
os.chdir(REPO)


def force_serial():
    def _no_pool(*a, **k):
        raise OSError('eq-audit: pool disabled, jobs run in this process')
    multiprocessing.get_context = _no_pool


SCEN = REPO + '/scenarios/band_diagnosis_{}.json'
CLI_EXAMPLES = ['battery_foil', 'lengthwise_bands', 'thin_gauge_chatter', 'bearing_order',
                'realistic_header', 'mill_data', 'setup_check', 'setup_check_forces',
                'along_coil']

RUNS = {}
# P: plain runs
for mill in ('foil', 'sheet'):
    for prof in ('quick', 'detailed'):
        RUNS[f'P{1 if mill == "foil" else 2}_{mill}_{prof}'] = ('app_causes', f'{mill}_mill', prof)
RUNS['P3_foil_setup_blank_quick'] = ('app_setup_blank', 'foil_mill', 'quick')
# D: worked examples as band_cli runs them, the survey, and the set-up examples as the app runs them
for ex in CLI_EXAMPLES:
    RUNS[f'D_cli_{ex}'] = ('cli', ex, None)
RUNS['D_survey'] = ('survey', None, None)
for pid in ('example_setup_check', 'example_along_coil', 'example_setup_forces'):
    RUNS[f'D_app_{pid[8:]}_table_quick'] = ('app_setup_example', pid, 'quick')
    RUNS[f'D_app_{pid[8:]}_sens_quick'] = ('app_setup_example_sens', pid, 'quick')


def _store_presets():
    from physicroll import band_app, band_plain as bpl
    ex = band_app.load_worked_examples()
    return {p['id']: p for p in bpl.presets(ex)}, bpl, band_app


def run(name):
    """Execute one run; returns (canonical result text, short description)."""
    kind, arg, prof = RUNS[name]
    from physicroll import band_diagnosis as bd
    if kind == 'cli':
        case = bd.load_case(SCEN.format(arg))
        r = bd.diagnose(case)                       # what band_cli.main does
        return bd.result_json(r)
    if kind == 'survey':
        from physicroll import band_survey as bs
        result, _ = bs.survey_with_mills()          # what band_survey.write computes
        return bs.result_json(result)
    presets, bpl, band_app = _store_presets()
    p = presets[arg]
    if kind == 'app_causes':
        case, _, _ = band_app.RunStore.build_case({}, p, for_run=True)
        eng, _ = bpl.apply_profile(case, prof)
        if bpl.along_coil_asked(eng):
            eng['setup_check']['along_coil'] = None
        return bd.result_json(bd.diagnose(eng))
    if kind == 'app_setup_blank':
        answers = {'values': {'product': 'battery_collector_foil'},
                   'origins': {'product': 'estimated'}, 'way_in': 'setup'}
        case, _, _ = band_app.RunStore.build_case(answers, p, for_run=True)
        eng, _ = bpl.apply_profile(case, prof)
        return bd.result_json(bd.diagnose(eng, path='setup'))
    if kind in ('app_setup_example', 'app_setup_example_sens'):
        answers = bpl.answers_from_case(p['case'])
        answers['way_in'] = 'setup'
        case, _, _ = band_app.RunStore.build_case(answers, p, for_run=True)
        if bpl.sensitivity_asked(case):             # the table run never carries it (app rule)
            case['setup_check']['sensitivity'] = None
        if kind == 'app_setup_example_sens':
            case = bpl.with_sensitivity(case)
        eng, _ = bpl.apply_profile(case, prof)
        return bd.result_json(bd.diagnose(eng, path='setup'))
    raise ValueError(kind)
