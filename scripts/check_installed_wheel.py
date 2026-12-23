"""Build, install, and run the offline package check outside the source tree.

    python scripts/check_installed_wheel.py                   # builds the wheel from the checkout
    python scripts/check_installed_wheel.py --wheel FILE.whl  # checks a wheel built elsewhere

With ``--wheel`` the given wheel is installed and checked instead of one built here (the jobs
``release`` and ``release-rehearsal`` of ``.github/workflows/windows-app.yml`` check the wheel
they build this way).
"""

import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import venv


ROOT = Path(__file__).resolve().parents[1]
# SPEC28 package 10.2 (R8): the vendored chart library and the licences that ship beside it; the
# installed wheel must carry all six, the library byte for byte as committed; issue 97: the 3D
# view's three.min.js and its licence, the library byte for byte as committed too
VENDOR_FILES = ('echarts.min.js', 'echarts.LICENSE', 'echarts.NOTICE', 'zrender.LICENSE',
                'tslib.LICENSE', 'echarts.LICENSE-d3', 'three.min.js', 'three.LICENSE')
VENDOR_CHECK = (
    "import hashlib, sys; from importlib.resources import files; "
    "d = files('physicroll').joinpath('_resources', 'vendor'); "
    "names = sys.argv[1].split(','); "
    "missing = [n for n in names if not d.joinpath(n).is_file() or not d.joinpath(n).read_bytes()]; "
    "assert not missing, 'the installed wheel lacks ' + ', '.join(missing); "
    "js = d.joinpath('echarts.min.js').read_bytes(); "
    "assert hashlib.sha256(js).hexdigest() == sys.argv[2], 'echarts.min.js differs'; "
    "assert b'eval(' not in js and b'new Function' not in js; "
    "t3 = d.joinpath('three.min.js').read_bytes(); "
    "assert hashlib.sha256(t3).hexdigest() == sys.argv[3], 'three.min.js differs'; "
    "assert b'eval(' not in t3 and b'new Function' not in t3; "
    "print('vendored files in the wheel:', len(names))")

# the credit travels with the wheel: the author, and the texts of LICENSE and NOTICE as committed
CREDIT_CHECK = (
    "import hashlib, sys; from importlib.metadata import distribution; "
    "from physicroll.app_name import AUTHOR; "
    "d = distribution('physicroll'); "
    "assert d.metadata['Author'] == AUTHOR, 'the wheel names the author ' "
    "+ repr(d.metadata['Author']); "
    "names = d.metadata.get_all('License-File') or []; "
    "assert sorted(names) == ['LICENSE', 'NOTICE'], 'License-File: ' + repr(names); "
    "held = {p.name: hashlib.sha256(p.locate().read_bytes()).hexdigest() for p in d.files "
    "if '.dist-info' in p.parts[0] and p.name in names}; "
    "assert held == dict(zip(('LICENSE', 'NOTICE'), sys.argv[1:])), "
    "'LICENSE or NOTICE is missing from the wheel or differs'; "
    "print('author and licence files in the wheel:', AUTHOR, *sorted(held))")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n', 1)[0])
    parser.add_argument('--wheel', type=Path,
                        help='check this wheel instead of building one from the checkout')
    args = parser.parse_args(argv)
    with TemporaryDirectory(prefix='physicroll-wheel-') as temporary:
        target = Path(temporary)
        if args.wheel is not None:
            wheels = [args.wheel.resolve()]
            if not wheels[0].is_file() or not wheels[0].name.startswith('physicroll-'):
                raise RuntimeError(f'not a physicroll wheel: {args.wheel}')
        else:
            source = target / 'source'
            source.mkdir()
            for name in ('pyproject.toml', 'LICENSE', 'NOTICE'):
                shutil.copyfile(ROOT / name, source / name)
            shutil.copytree(ROOT / 'physicroll', source / 'physicroll',
                            ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
            wheelhouse = target / 'wheels'
            wheelhouse.mkdir()
            subprocess.run([sys.executable, '-m', 'pip', 'wheel', '--no-deps',
                            '--wheel-dir', str(wheelhouse), str(source)],
                           cwd=target, check=True)
            wheels = list(wheelhouse.glob('physicroll-*.whl'))
            if len(wheels) != 1:
                raise RuntimeError('expected exactly one PhysicRollModel wheel')
        environment = target / 'venv'
        venv.EnvBuilder(with_pip=True).create(environment)
        python = environment / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
        clean_env = os.environ.copy()
        clean_env.pop('PYTHONPATH', None)
        subprocess.run([str(python), '-m', 'pip', 'install', '--no-index', '--no-deps',
                        str(wheels[0])], cwd=target, env=clean_env, check=True)
        outside = target / 'outside-checkout'
        outside.mkdir()
        subprocess.run([str(python), '-I', '-m', 'physicroll.package_check'],
                       cwd=outside, env=clean_env, check=True)
        sha = hashlib.sha256((ROOT / 'physicroll' / '_resources' / 'vendor' /
                              'echarts.min.js').read_bytes()).hexdigest()
        sha3 = hashlib.sha256((ROOT / 'physicroll' / '_resources' / 'vendor' /
                               'three.min.js').read_bytes()).hexdigest()
        subprocess.run([str(python), '-I', '-c', VENDOR_CHECK, ','.join(VENDOR_FILES), sha, sha3],
                       cwd=outside, env=clean_env, check=True)
        subprocess.run([str(python), '-I', '-c', CREDIT_CHECK,
                        *(hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                          for name in ('LICENSE', 'NOTICE'))],
                       cwd=outside, env=clean_env, check=True)
        subprocess.run([
            str(python), '-I', '-c',
            "from physicroll.editor import _template, guided_values, build_guided_checked; "
            "from physicroll.workflows import run_workflow; "
            "base=_template('checked_pass'); "
            "saved=build_guided_checked(base, guided_values(base)); "
            "assert run_workflow(saved).to_dict()['assessments']['execution']=='COMPLETED'",
        ], cwd=outside, env=clean_env, check=True)
        subprocess.run([
            str(python), '-I', '-c',
            "from physicroll.transient_t1 import T1Episode, T1Trajectory; "
            "case=T1Episode(times_s=(0.,1.),prescribed_strip_speed_m_s=(.1,.1),"
            "free_span_length_m=1.,thickness_m=.001,width_m=1.,density_kg_m3=1000.,"
            "left_core_radius_m=.1,right_core_radius_m=.1,left_initial_length_m=2.,"
            "right_initial_length_m=1.); "
            "result=T1Trajectory(case).result(); "
            "assert result['status']=='COMPLETED' and result['strip_speed_role']=='prescribed_input'",
        ], cwd=outside, env=clean_env, check=True)
        subprocess.run([
            str(python), '-I', '-c',
            "from physicroll.transient_t2a1 import T2A1Case, run_torque_driven; "
            "case=T2A1Case(duration_s=2.,step_s=.01,left_radius_m=.1,"
            "right_radius_m=.1,left_inertia_kg_m2=1.,right_inertia_kg_m2=1.,"
            "span_stiffness_n_m=100.,initial_extension_m=.01); "
            "result=run_torque_driven(case); "
            "assert result['episode_outcome']=='TERMINATED_TENSION_LOSS' "
            "and result['shaft_speed_role']=='predicted_from_applied_torque'",
        ], cwd=outside, env=clean_env, check=True)
        subprocess.run([
            str(python), '-I', '-c',
            "from physicroll.transient_t2a2 import T2A2Case, run_coupled_bar; "
            "result=run_coupled_bar(T2A2Case(16,.003125)); "
            "assert result['episode_outcome']=='COMPLETED_REQUESTED_DURATION' "
            "and result['bar_material_role']=='fixed_material_no_flux' "
            "and result['maximum_energy_defect_j']<1e-18",
        ], cwd=outside, env=clean_env, check=True)
        subprocess.run([
            str(python), '-I', '-c',
            "from physicroll.transient_t2a3 import T2A3Case, run_prescribed_reel_flux; "
            "result=run_prescribed_reel_flux(T2A3Case()); "
            "assert result['mode']=='constant_prescribed_transport_reaction' "
            "and result['maximum_reel_angular_impulse_defect_nm_s']['left']<1e-10 "
            "and result['maximum_reel_energy_defect_j']['right']<1e-10",
        ], cwd=outside, env=clean_env, check=True)
        subprocess.run([
            str(python), '-I', '-c',
            "from physicroll.transient_t2a4 import T2A4Case, run_torque_driven_reels; "
            "result=run_torque_driven_reels(T2A4Case(.04)); "
            "assert result['mode']=='torque_driven_inextensible_moving_web' "
            "and result['shaft_speed_role']=='predicted_from_applied_torque' "
            "and abs(result['completed_transfer_m']-.2)<1e-12",
        ], cwd=outside, env=clean_env, check=True)
        subprocess.run([
            str(python), '-I', '-c',
            "from physicroll.transient_t2a5 import T2A5Case, run_moving_elastic_span; "
            "result=run_moving_elastic_span(T2A5Case(64)); "
            "assert result['mode']=='distributed_moving_elastic_span_with_characteristic_inputs' "
            "and result['maximum_mass_balance_defect_kg']<1e-10 "
            "and result['maximum_reconstructed_stage_courant']<=result['cfl_limit']",
        ], cwd=outside, env=clean_env, check=True)
        subprocess.run([
            str(python), '-I', '-c',
            "from physicroll.transient_t2a6 import T2A6Case, run_append_only_reaction_reel; "
            "result=run_append_only_reaction_reel(T2A6Case(.0005)); "
            "assert result['mode']=='append_only_elastic_port_reaction_reel' "
            "and result['shaft_torque_role']=='reaction_not_applied_input' "
            "and result['maximum_storage_vs_flux_defect_j']<1e-11",
        ], cwd=outside, env=clean_env, check=True)
        subprocess.run([
            str(python), '-I', '-c',
            "from physicroll.transient_t2a7 import T2A7Case, run_torque_driven_elastic_coupling; "
            "result=run_torque_driven_elastic_coupling(T2A7Case(64)); "
            "assert result['mode']=='torque_driven_append_only_elastic_span_reel_coupling' "
            "and result['right_incoming_characteristic_role']=='predicted_from_reel_speed' "
            "and result['maximum_combined_inventory_defect_kg']<1e-12",
        ], cwd=outside, env=clean_env, check=True)
        subprocess.run([
            str(python), '-I', '-c',
            "from physicroll.transient_t2a8 import T2A8Case, run_reaction_release_first_tension_zero; "
            "result=run_reaction_release_first_tension_zero(T2A8Case(64)); "
            "assert result['episode_outcome']=='STOPPED_AT_FIRST_TENSION_ZERO' "
            "and result['event']['feasible_minimum_tension_n']<1e-9 "
            "and result['maximum_combined_inventory_defect_kg']<1e-11",
        ], cwd=outside, env=clean_env, check=True)
        subprocess.run([
            str(python), '-I', '-c',
            "from physicroll.transient_t2a9 import T2A9Case, run_matched_reaction_reversal; "
            "result=run_matched_reaction_reversal(T2A9Case(64)); "
            "assert result['episode_outcome']=='RETURNED_TO_OLD_LAYER_WITHOUT_CONSUMING_IT' "
            "and len(result['events'])==2 "
            "and result['maximum_new_strain_ownership_defect_j']<1e-14",
        ], cwd=outside, env=clean_env, check=True)
        subprocess.run([
            str(python), '-I', '-c',
            "import math; "
            "from physicroll.transient_t2 import WoundRecord; "
            "from physicroll.transient_t2_two_reel import "
            "ReelEnd, TwoReelEpisode, run_two_reel_episode, CONTINUE_ISOLATED_RECAPTURE; "
            "from physicroll.transient_t2a5 import _conserved; "
            "radius=math.sqrt(.1**2+.001/math.pi); "
            "cut=1/1.001-.5; "
            "left=ReelEnd(cut,1.,.01/radius,(WoundRecord(cut,cut+1,1.001),),"
            "((0.,.001),(.005,.001)),'wind'); "
            "right=ReelEnd(.5,1.,-.01,(WoundRecord(.5,1.5,1.02),),"
            "((0.,.1),(.005,.1)),'release'); "
            "case=TwoReelEpisode(64,.005,tuple(_conserved(1.001,-.01) for _ in range(64)),"
            "left,right,event_policy=CONTINUE_ISOLATED_RECAPTURE); "
            "result=run_two_reel_episode(case); "
            "assert result['episode_outcome']=='COMPLETED_DECLARED_DURATION' "
            "and [(e['side'],e['kind']) for e in result['transitions']]"
            "==[('right','release_to_wind')]",
        ], cwd=outside, env=clean_env, check=True)
        for name in ('v1_checked_pass.runspec.json',
                     'v1_operating_replay.runspec.json',
                     'v1_schedule_search.runspec.json',
                     'v1_prescribed_transport_t1.runspec.json',
                     'v1_torque_driven_span_reel_t2.runspec.json',
                     'v1_two_reel_span_t2.runspec.json',
                     'v1_shao_benchmark.runspec.json',
                     'v1_shao_sensitivity.runspec.json'):
            spec = outside / name
            result = outside / f'{name}.result.json'
            subprocess.run([
                str(python), '-I', '-c',
                "from pathlib import Path; import sys; "
                "from physicroll.resources import resource_file; "
                "Path(sys.argv[1]).write_bytes(resource_file('examples', "
                "sys.argv[2]).read_bytes())",
                str(spec), name,
            ], cwd=outside, env=clean_env, check=True)
            subprocess.run([str(python), '-I', '-m', 'physicroll', '--run-spec',
                            str(spec), '--output', str(result)],
                           cwd=outside, env=clean_env, check=True)
            subprocess.run([
                str(python), '-I', '-c',
                "from pathlib import Path; import sys; "
                "from physicroll.run_contract import RunSpec, ResultBundle; "
                "from physicroll.workflows import run_workflow; "
                "spec=RunSpec.from_json(Path(sys.argv[1]).read_bytes()); "
                "cli=ResultBundle.from_json(Path(sys.argv[2]).read_bytes()); "
                "cli.verify_run_spec(spec); "
                "assert cli.sha256 == run_workflow(spec).sha256",
                str(spec), str(result),
            ], cwd=outside, env=clean_env, check=True)
            if name in ('v1_checked_pass.runspec.json',
                        'v1_schedule_search.runspec.json',
                        'v1_prescribed_transport_t1.runspec.json',
                        'v1_torque_driven_span_reel_t2.runspec.json',
                        'v1_two_reel_span_t2.runspec.json'):
                bundle = outside / f'{name}.run'
                subprocess.run([str(python), '-I', '-m', 'physicroll.bundle_cli',
                                'create', '--run-spec', str(spec), '--out', str(bundle)],
                               cwd=outside, env=clean_env, check=True)
                for action in ('verify', 'replay'):
                    subprocess.run([str(python), '-I', '-m', 'physicroll.bundle_cli',
                                    action, str(bundle)],
                                   cwd=outside, env=clean_env, check=True)
                if name == 'v1_prescribed_transport_t1.runspec.json':
                    subprocess.run([
                        str(python), '-I', '-c',
                        "from pathlib import Path; import sys; "
                        "from physicroll.run_contract import RunSpec; "
                        "from physicroll.transient_workflow import episode_from_spec; "
                        "from physicroll.transient_t1 import T1Trajectory, continue_t1, "
                        "save_t1_checkpoint, load_t1_checkpoint; "
                        "spec=RunSpec.from_json(Path(sys.argv[1]).read_bytes()); "
                        "case=episode_from_spec(spec); direct=T1Trajectory(case); "
                        "cursor=direct.stop_time_s/2; "
                        "save_t1_checkpoint(sys.argv[2], direct.checkpoint_at(cursor,spec.sha256)); "
                        "suffix=continue_t1(case,load_t1_checkpoint(sys.argv[2]),spec.sha256).result(); "
                        "assert suffix['final_state']==direct.state_at(direct.stop_time_s); "
                        "assert suffix['remaining_events']==list(direct.events)["
                        "load_t1_checkpoint(sys.argv[2])['next_event_index']:]",
                        str(spec), str(outside / 't1-checkpoint.json'),
                    ], cwd=outside, env=clean_env, check=True)


if __name__ == '__main__':
    main()
