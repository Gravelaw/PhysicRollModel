"""Issue 99: the app is called PhysicRoll; its front page rebuilt with the same two ways in; the
runs of a person who used it under its earlier name are still found."""
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from physicroll import app_name
from physicroll import band_app
from physicroll import band_app_assets as assets
from physicroll import band_desktop as bdk
from physicroll import band_faults as bf
from physicroll import band_plain as bpl
from physicroll import band_report as breport
from physicroll import band_sheet

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / 'artifacts' / 'band_diagnosis'
PAGES = ROOT / 'docs' / 'dev' / 'gap-implementation' / 'app-page-sources'
WIN = ROOT / 'packaging' / 'windows'
OLD_NAME = re.compile(r'band[ _-]?screening', re.I)
# where the earlier name may stand, and why; every other line that holds it fails the search
ALLOWED = {
    'physicroll/app_name.py': [r'called "Band Screening"', r'^OLD_'],                 # history
    'physicroll/band_desktop.py': [r'"Band Screening" and its folder',                # history
                                   r"^APP_MUTEX = 'BandScreening-"],                  # internal
    # the name of the method the engine runs for bands (kept beside the other kinds of fault)
    'physicroll/band_report.py': [r"^ *'screening \(roll gap, scores\) was not run"],
    'physicroll/band_faults.py': [r'the band screening (as before|is not run)', r'docs/research/'],
    'physicroll/band_plain.py': [r"not a band screening result \(no hypotheses\)"],   # an error
    'packaging/release_info.py': [],
    'packaging/windows/band-app.iss': [r'^; ', r'BandScreening\.exe', r'dist\\BandScreening',
                                       r'^AppMutex=BandScreening-',
                                       r'^Type: files; Name: "\{autoprograms\}\\Band Screening'],
    'packaging/windows/band-app.spec': [r'^Output: ', r"^NAME = 'BandScreening'", r'^# '],
    'packaging/windows/smoke_installed.py': [r'dist/BandScreening', r'^OLD_',
                                             r"^EXE_NAME = 'BandScreening'"],
    'packaging/THIRD-PARTY-NOTICES.md': [r'BandScreening\.exe'],
    '.github/actions/windows-installer/action.yml': [r'dist[/\\]BandScreening'],
}
SEARCHED = [
    *(p.relative_to(ROOT).as_posix() for p in sorted(PAGES.glob('0*.js'))),
    (PAGES / 'app.css').relative_to(ROOT).as_posix(),
    'physicroll/band_app_assets.py', 'physicroll/band_app.py', 'physicroll/band_cli.py',
    'physicroll/band_sheet.py', 'physicroll/band_survey.py', 'start-band-app.sh',
    'start-band-app.command', 'start-band-app.bat', 'pyproject.toml',
    '.github/workflows/windows-app.yml', *ALLOWED]


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def meta():
    store = band_app.RunStore.__new__(band_app.RunStore)
    store.presets = {p['id']: p for p in bpl.presets(band_app.load_worked_examples())}
    return band_app.page_meta(store)


def result(name):
    return json.loads((RESULTS / f'{name}.result.json').read_text(encoding='utf-8'))


class NameTests(unittest.TestCase):
    def test_name_and_subtitle_in_meta_and_page(self):
        self.assertEqual(app_name.APP_NAME, 'PhysicRoll')
        self.assertEqual(app_name.APP_SUBTITLE, 'Screening for aluminium cold and foil rolling')
        app = meta()['engine']['app']
        self.assertEqual((app['name'], app['subtitle']),
                         (app_name.APP_NAME, app_name.APP_SUBTITLE))
        self.assertIn('not compared with plant data', app['line'])
        self.assertNotIn('shortlist', app['line'].lower())        # true for a set-up check too
        self.assertEqual(app['sentence'].count('.'), 1)
        self.assertIn('does not', app['sentence'])
        self.assertIn('<title>PhysicRoll</title>', assets.page_html('t'))
        for text in ("'<div class=\"brand\"><h1>' + esc(M.engine.app.name)",
                     'esc(M.engine.app.subtitle)', 'esc(M.engine.app.line)',
                     'esc(M.engine.app.sentence)'):
            self.assertIn(text, assets.APP_JS)

    def test_the_run_files_do_not_gain_the_name(self):
        self.assertEqual(set(band_app.engine_version()),
                         {'package', 'case_schema', 'status', 'plain_schema', 'code'})

    def test_no_earlier_name_left(self):
        left = []
        for f in dict.fromkeys(SEARCHED):
            for n, line in enumerate((ROOT / f).read_text(encoding='utf-8').splitlines(), 1):
                line = line.replace('docs/research/band-screening-2026-11', 'docs/research/')
                if OLD_NAME.search(line) and not any(re.search(a, line)
                                                     for a in ALLOWED.get(f, ())):
                    left.append(f'{f}:{n}: {line.strip()[:120]}')
        # the first line of a module's own description is for developers
        left = [x for x in left if not re.search(r':1: """', x)]
        self.assertEqual(left, [])

    def test_help_texts(self):
        for module in ('band_app', 'band_desktop', 'band_cli'):
            with self.subTest(module=module):
                r = subprocess.run([sys.executable, '-m', f'physicroll.{module}', '--help'],
                                   cwd=ROOT, capture_output=True, text=True, timeout=120)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn('PhysicRoll', r.stdout)
                self.assertNotRegex(r.stdout, OLD_NAME)

    def test_reports_carry_the_name(self):
        html = breport.render_band_report(result('bearing-order-demo'))
        self.assertIn('<title>PhysicRoll: ', html)
        self.assertIn('<body>' + breport.NAME_LINE + '<h1>', html)
        self.assertIn(app_name.APP_SUBTITLE, breport.NAME_LINE)
        for p in sorted(RESULTS.glob('*-demo.report.html')):
            text = p.read_text(encoding='utf-8')
            self.assertEqual(text.count(breport.NAME_LINE), 1, p.name)
            self.assertNotRegex(text, OLD_NAME, p.name)

    def test_results_do_not_hold_the_name(self):
        for p in RESULTS.glob('*.result.json'):
            self.assertNotIn('PhysicRoll"', p.read_text(encoding='utf-8'), p.name)

    def test_data_sheet_title(self):
        text = Path(band_sheet.__file__).read_text(encoding='utf-8')
        self.assertEqual(text.count("Data sheet for {APP_NAME}"), 2)

    def test_packaging_agrees(self):
        ri = load(ROOT / 'packaging' / 'release_info.py', 'release_info_99')
        self.assertEqual(ri.APP_NAME, app_name.APP_NAME)
        self.assertEqual(ri.info('0.3.0')['setup'], 'physicroll-setup-0.3.0')
        iss = (WIN / 'band-app.iss').read_text(encoding='utf-8')
        # the same product to Windows (an update, not a second program), the new name to a person
        self.assertIn('AppId={{2A96F7EC-F5DD-41F2-96A9-5B99410DE9DA}\n', iss)
        self.assertIn('AppMutex=' + bdk.APP_MUTEX + '\n', iss)
        self.assertIn('UsePreviousAppDir=yes\n', iss)
        self.assertIn('OutputBaseFilename=physicroll-setup-{#AppVersion}\n', iss)
        self.assertIn('UninstallDisplayName=PhysicRoll\n', iss)
        self.assertIn('[InstallDelete]\n', iss)
        self.assertIn('Type: files; Name: "{autoprograms}\\Band Screening.lnk"\n', iss)
        self.assertIn('Name: "{autoprograms}\\PhysicRoll"; Filename: "{app}\\BandScreening.exe"\n',
                      iss)
        self.assertNotIn('LOCALAPPDATA', re.sub(r'(?m)^;.*$', '', iss))   # the runs: untouched


class DataFolderTests(unittest.TestCase):
    """Both systems' folder names, in a temporary folder."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='band-99-'))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def systems(self):
        for system, var, new, old in (
                ('win32', 'LOCALAPPDATA', 'PhysicRoll', 'Band Screening'),
                ('linux', 'XDG_DATA_HOME', 'physicroll', 'band-screening')):
            base = self.tmp / system
            base.mkdir()
            with self.subTest(system=system):
                yield {var: str(base)}, system, base / new, base / old

    @staticmethod
    def a_run(data):
        (data / 'runs' / ('a' * 32)).mkdir(parents=True)

    def resolve(self, env, system, *argv):
        return bdk.resolve(bdk.parse_args(list(argv)), env, system, self.tmp)

    def test_fresh_machine(self):
        for env, system, new, old in self.systems():
            data, runs, _ = self.resolve(env, system)
            self.assertEqual((data, runs), (new, new / 'runs'))
            self.assertIsNone(bdk.data_folder_note(data, env, system, self.tmp))
            self.assertFalse(old.exists())
            self.assertEqual(self.resolve(env, system)[0], new)               # and next time

    def test_old_folder_is_used_in_place(self):
        for env, system, new, old in self.systems():
            self.a_run(old)
            (old / 'settings.json').write_text('{"window": "browser"}', encoding='utf-8')
            before = sorted(p.relative_to(old) for p in old.rglob('*'))
            data, runs, window = self.resolve(env, system)
            self.assertEqual((data, runs, window), (old, old / 'runs', 'browser'))
            self.assertFalse(new.exists())
            self.assertEqual(sorted(p.relative_to(old) for p in old.rglob('*')), before)
            self.assertIn(str(old), bdk.data_folder_note(data, env, system, self.tmp))

    def test_old_folder_without_runs_keeps_its_settings(self):
        for env, system, new, old in self.systems():
            old.mkdir()
            self.assertEqual(self.resolve(env, system)[0], old)

    def test_both_present(self):
        for env, system, new, old in self.systems():
            self.a_run(old)
            (new / 'runs').mkdir(parents=True)
            self.assertEqual(self.resolve(env, system)[0], old, 'the new one holds no runs')
            self.a_run(new)
            data = self.resolve(env, system)[0]
            self.assertEqual(data, new)
            note = bdk.data_folder_note(data, env, system, self.tmp)
            self.assertIn(str(old / 'runs'), note)

    def test_runs_dir_is_untouched(self):
        for env, system, new, old in self.systems():
            self.a_run(old)
            own = self.tmp / (system + '-own')
            data, runs, _ = self.resolve(env, system, '--runs-dir', str(own))
            self.assertEqual((data, runs), (old, own))
            self.assertEqual(list(own.iterdir()), [])

    def test_the_smoke_test_reads_the_same_folder(self):
        smoke = load(WIN / 'smoke_installed.py', 'smoke_99')
        for env, system, new, old in self.systems():
            if system == ('win32' if smoke.WINDOWS else 'linux'):
                base = new.parent
                self.assertEqual(smoke.data_folder(base), new)
                self.a_run(old)
                self.assertEqual(smoke.data_folder(base), old)
                self.a_run(new)
                self.assertEqual(smoke.data_folder(base), new)
                self.assertEqual(bdk.data_folder(env, system, self.tmp), new)

    def test_start_up_says_so_once(self):
        """``main`` on the old folder, stopped at once: one line on the console, one in the log."""
        for env, system, new, old in self.systems():
            if system != 'linux' or sys.platform == 'win32':
                continue
            self.a_run(old)
            code = ('import threading\nfrom physicroll import band_desktop as b\n'
                    'b.IdleWatch.run = lambda self, interval=0: self.stop("test")\n'
                    'b.main(["--window", "none"])\n')
            r = subprocess.run([sys.executable, '-c', code], cwd=ROOT, capture_output=True,
                               text=True, timeout=120, env=dict(os.environ, **env))
            self.assertEqual(r.returncode, 0, r.stderr)
            text = (old / 'logs' / 'band-app.log').read_text(encoding='utf-8')
            for out in (r.stdout, text):
                self.assertEqual(out.count('was called Band Screening before'), 1, out)
            self.assertFalse(new.exists())


class FrontPageTests(unittest.TestCase):
    def test_the_kinds_are_the_kind_question(self):
        m = meta()
        self.assertEqual([w['id'] for w in m['ways_in']], ['causes', 'setup'])
        causes, setup = m['ways_in']
        self.assertEqual(causes['button'], 'Start')
        self.assertIsNone(setup['kinds_question'])
        q = next(x for x in m['questions'] if x['id'] == causes['kinds_question'])
        self.assertEqual([(g['title'], tuple(g['values'])) for g in q['choice_groups']],
                         list(bf.KIND_GROUPS))
        self.assertEqual([(c['value'], c['label']) for c in q['choices']], list(bf.KINDS))
        # the page holds no second list: it draws that question's groups and labels
        js = assets.APP_JS
        self.assertIn('frontKinds(Q[w.kinds_question], on)', js)
        body = js[js.index('function frontKinds('):js.index('function frontExamples()')]
        self.assertIn('q.choice_groups.map', body)
        self.assertIn('<h4 class="wayh"', body)
        for _, label in bf.KINDS:
            self.assertNotIn(label, body)

    def test_what_a_set_up_check_covers_is_in_its_result(self):
        setup = meta()['ways_in'][1]
        self.assertEqual(setup['covers'], [w for w, _ in bpl.SETUP_COVERS])
        self.assertEqual(len(setup['covers']), 5)
        self.assertEqual(meta()['ways_in'][0]['covers'], [])
        for words, path in bpl.SETUP_COVERS:
            with self.subTest(words=words):
                got = bpl.setup_summary(result('recipe-demo' if 'recipe' in path[0]
                                               else 'along-coil-demo'))
                for key in path:
                    got = got[key]
                self.assertTrue(got)
                self.assertIsNot(got.get('available'), False, got)

    def test_no_top_level_key_was_added(self):
        schema = json.loads((ROOT / 'physicroll' / '_resources' / 'schemas'
                             / 'band-app-meta-v1.schema.json').read_text(encoding='utf-8'))
        self.assertLessEqual(set(meta()), set(schema['properties']))


if __name__ == '__main__':
    unittest.main()
