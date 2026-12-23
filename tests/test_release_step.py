"""The release step: version 0.4.0rc1, its notes, packaging/release_info.py, the jobs of
.github/workflows/windows-app.yml and the composite action .github/actions/windows-installer that
they share (read as text: the repository has no YAML parser).

Standard library only."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / '.github' / 'workflows' / 'windows-app.yml'
ACTION = ROOT / '.github' / 'actions' / 'windows-installer' / 'action.yml'


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


RI = load(ROOT / 'packaging' / 'release_info.py', 'release_info_under_test')
BI = load(ROOT / 'packaging' / 'build_info.py', 'build_info_for_release_test')


def jobs(text):
    """{job id: its lines} of the workflow's ``jobs:`` block."""
    body = text[text.index('\njobs:\n') + len('\njobs:\n'):]
    out, name = {}, None
    for line in body.splitlines():
        m = re.match(r'  ([A-Za-z0-9_-]+):\s*$', line)
        if m:
            name = m.group(1)
            out[name] = []
        elif name:
            out[name].append(line)
    return {k: '\n'.join(v) for k, v in out.items()}


def steps(job_text):
    """The steps of a job, each as its text, in order."""
    lines = job_text[job_text.index('    steps:\n'):].splitlines()[1:]
    out = []
    for line in lines:
        if line.startswith('      - '):
            out.append(line)
        elif out:
            out[-1] += '\n' + line
    return out


def run_scripts(text):
    """Every ``run:`` script of the workflow (one-line or block)."""
    out, lines = [], text.splitlines()
    for i, line in enumerate(lines):
        m = re.match(r'(\s*)(?:- )?run: ?(.*)$', line)
        if not m:
            continue
        if m.group(2) not in ('|', '>'):
            out.append(m.group(2))
            continue
        indent, block = len(m.group(1)), []
        for nxt in lines[i + 1:]:
            if nxt.strip() and len(nxt) - len(nxt.lstrip()) <= indent:
                break
            block.append(nxt)
        out.append('\n'.join(block))
    return out


def action_steps(text):
    """The steps of the composite action, each as its text, in order."""
    lines = text[text.index('\n  steps:\n') + len('\n  steps:\n'):].splitlines()
    out = []
    for line in lines:
        if line.startswith('    - '):
            out.append(line)
        elif out:
            out[-1] += '\n' + line
    return out


# the jobs' conditions: exactly one job runs for an event
IF = {'frozen-app': "github.event_name == 'pull_request' || (github.event_name == 'push' && "
                    "github.ref_type == 'branch')",
      'release': "github.event_name == 'push' && github.ref_type == 'tag'",
      'release-rehearsal': "github.event_name == 'workflow_dispatch'"}


def evaluate(condition, event_name, ref_type):
    """A job's ``if:`` for one event (only ==, &&, ||, brackets and the two context values)."""
    rest = re.sub(r"github\.(event_name|ref_type)|'[a-z_]*'|==|&&|\|\||[()\s]", '', condition)
    if rest:
        raise ValueError(f'cannot evaluate {condition!r}: {rest!r}')
    python = condition.replace('&&', ' and ').replace('||', ' or ')
    python = python.replace('github.event_name', 'event_name').replace('github.ref_type',
                                                                       'ref_type')
    return eval(python, {'__builtins__': {}}, {'event_name': event_name, 'ref_type': ref_type})


class VersionAndNotesTest(unittest.TestCase):
    def test_the_version_is_one_this_project_releases(self):
        # canonical PEP 440, read the same way by the plain reader and by tomllib
        RI.parse(RI.pyproject_version())
        if sys.version_info >= (3, 11):
            import tomllib
            with open(ROOT / 'pyproject.toml', 'rb') as f:
                self.assertEqual(tomllib.load(f)['project']['version'], RI.pyproject_version())

    def test_the_version_is_past_the_published_one(self):
        # 0.3.0rc1 is published: its tag and its files are taken
        self.assertGreater(RI.sort_key(RI.pyproject_version()), RI.sort_key('0.3.0rc1'))

    def test_the_version_has_its_notes(self):
        version = RI.pyproject_version()
        if '.dev' in version:
            self.skipTest('a development version between two releases needs no notes yet')
        notes = ROOT / 'docs' / 'releases' / f'{version}.md'
        self.assertTrue(notes.is_file(), notes)
        self.assertEqual(RI.notes_problems(version), [])
        text = notes.read_text(encoding='utf-8')
        self.assertIn(version, text)
        for word in ('TODO', 'TBD', 'FIXME', 'XXX', '<version>', '{{'):
            self.assertNotIn(word, text)

    def test_the_notes_say_what_an_installer_needs(self):
        version = RI.pyproject_version()
        if '.dev' in version:
            self.skipTest('a development version between two releases needs no notes yet')
        self.check_installer_notes(version)

    def test_the_published_notes_say_what_an_installer_needs(self):
        self.check_installer_notes('0.3.0rc1')

    def check_installer_notes(self, version):
        text = (ROOT / 'docs' / 'releases' / f'{version}.md').read_text(encoding='utf-8')
        info = RI.info(version)
        # issue 99: 0.3.0rc1 is published; its notes name the file it was released with, under the
        # app's earlier name. Every later version is held to the new one
        setup = info['setup'] if version != '0.3.0rc1' else 'band-screening-setup-0.3.0rc1'
        for want in (setup + '.exe', info['wheel'], 'SHA256SUMS.txt', 'More info',
                     'Run anyway', 'Python 3.10', 'pip install ' + info['wheel'],
                     'python -m physicroll.band_desktop', 'docs/limitations.md',
                     'compared with plant data'):
            self.assertIn(want, text)
        if 'rc' in version:
            self.assertIn('release candidate', text)

    def test_the_first_release_candidate_keeps_its_notes(self):
        # the notes of a published version stay in the repository
        self.assertEqual(RI.notes_problems('0.3.0rc1'), [])

    def test_the_notes_of_the_first_version_of_the_new_name(self):
        # what a person who has "Band Screening" 0.3.0rc1 installed must read first
        self.assertEqual(RI.notes_problems('0.4.0rc1'), [])
        text = (ROOT / 'docs' / 'releases' / '0.4.0rc1.md').read_text(encoding='utf-8')
        first = ' '.join(text.split('\n\n', 1)[0].split())
        for want in ('PhysicRoll', 'Band Screening up to 0.3.0rc1', 'replaces it',
                     r'%LOCALAPPDATA%\Band Screening\runs', 'are kept'):
            self.assertIn(want, first)
        # the files of this version carry the new name only
        self.assertNotIn('band-screening-setup', text)
        for heading in ('### Find causes', '### Check a set-up', '### Elsewhere',
                        '## What has not changed', '## Downloads', '## Install on Windows',
                        '## Install the Python wheel', '## Check a download', '## Known limits',
                        '## What the release step checks'):
            self.assertIn('\n' + heading + '\n', text)
        checks = ' '.join(text[text.index('## What the release step checks'):].split())
        for want in ('This version installs over the published Band Screening 0.3.0rc1.',
                     'a run made with the old app is still there and opens',
                     'It does not check any result against a mill.'):
            self.assertIn(want, checks)
        self.assertNotIn('does not install this version over', checks)

    def test_notes_problems_finds_what_is_missing(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(RI.notes_problems('9.9.9', d), ['docs/releases/9.9.9.md is missing'])
            notes = Path(d) / 'docs' / 'releases' / '9.9.9.md'
            notes.parent.mkdir(parents=True)
            notes.write_text('Version 9.9.9. TODO: the downloads.\n', encoding='utf-8')
            self.assertEqual(len(RI.notes_problems('9.9.9', d)), 1)
            notes.write_text('The downloads.\n', encoding='utf-8')
            self.assertIn('does not name the version', RI.notes_problems('9.9.9', d)[0])
            notes.write_text('Version 9.9.9.\n', encoding='utf-8')
            self.assertEqual(RI.notes_problems('9.9.9', d), [])

    def test_info(self):
        self.assertEqual(RI.info('0.3.0rc1'), {
            'version': '0.3.0rc1', 'tag': 'v0.3.0rc1', 'notes': 'docs/releases/0.3.0rc1.md',
            'prerelease': 'true', 'title': 'PhysicRoll 0.3.0rc1',
            'wheel': 'physicroll-0.3.0rc1-py3-none-any.whl',
            'setup': 'physicroll-setup-0.3.0rc1'})
        self.assertEqual(RI.info('0.3.0')['prerelease'], 'false')
        self.assertEqual(RI.info('0.4.0rc1'), {
            'version': '0.4.0rc1', 'tag': 'v0.4.0rc1', 'notes': 'docs/releases/0.4.0rc1.md',
            'prerelease': 'true', 'title': 'PhysicRoll 0.4.0rc1',
            'wheel': 'physicroll-0.4.0rc1-py3-none-any.whl',
            'setup': 'physicroll-setup-0.4.0rc1'})


class PreReleaseRuleTest(unittest.TestCase):
    def test_pre_releases(self):
        for v in ('0.3.0.dev1', '0.3.0a1', '0.3.0b2', '0.3.0rc1', '0.3.0rc1.dev2', '1.0a0'):
            self.assertTrue(RI.is_prerelease(v), v)
        for v in ('0.3.0', '1.0', '0.3.0.post1', '2.10.3'):
            self.assertFalse(RI.is_prerelease(v), v)

    def test_only_canonical_versions(self):
        for v in ('0.3.0-rc1', '0.3.0RC1', 'v0.3.0', '0.3.0rc', '0.3.0+local', '0.3.0.alpha1',
                  ''):
            with self.assertRaises(ValueError, msg=v):
                RI.is_prerelease(v)

    def test_pep440_order(self):
        order = ['0.3.0.dev1', '0.3.0a1', '0.3.0b1', '0.3.0rc1.dev1', '0.3.0rc1', '0.3.0rc2',
                 '0.3.0', '0.3.0.post1', '0.3.1.dev1', '0.3.1', '0.4.0rc1',
                 '0.4.0', '0.10.0']
        self.assertEqual(sorted(order, key=RI.sort_key), order)
        self.assertEqual(RI.sort_key('0.3'), RI.sort_key('0.3.0'))

    def test_windows_file_version_of_dev_rc_and_final(self):
        """Four numbers, each 0..65535, never going backwards from dev to rc to final (equal:
        the installer and smoke S11 compare neither the file version nor AppVersion)."""
        seen = []
        for v in ('0.3.0.dev1', '0.3.0rc1', '0.3.0'):
            fv = BI.file_version(v)
            self.assertRegex(fv, r'^\d+\.\d+\.\d+\.\d+$')
            self.assertTrue(all(0 <= int(x) <= 65535 for x in fv.split('.')), fv)
            seen.append(tuple(int(x) for x in fv.split('.')))
        self.assertEqual(seen, sorted(seen))
        self.assertEqual(BI.file_version(RI.pyproject_version()), '0.4.0.0')
        # S11 installs "<version>+s11" over "<version>" and asks only that the uninstall entry's
        # version changes
        self.assertIn('"/DAppVersion=$env:APP_VERSION+s11"', ACTION.read_text(encoding='utf-8'))


class CommandLineTest(unittest.TestCase):
    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = RI.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_the_tag_must_be_v_and_the_version(self):
        version = RI.pyproject_version()
        code, out, err = self.run_main('--tag', 'v' + version, '--check-notes')
        self.assertEqual((code, err), (0, ''))
        self.assertIn(f'tag=v{version}\n', out)
        self.assertIn('prerelease=true\n', out)
        code, out, err = self.run_main('--tag', 'v0.0.1')
        self.assertEqual(code, 1)
        self.assertIn('differs from the pyproject.toml version', err)

    def test_github_output_is_written_only_on_success(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / 'out.txt'
            self.assertEqual(self.run_main('--github-output', str(target))[0], 0)
            lines = target.read_text(encoding='utf-8').splitlines()
            self.assertIn('notes=docs/releases/' + RI.pyproject_version() + '.md', lines)
            target.unlink()
            self.assertEqual(self.run_main('--tag', 'v0', '--github-output', str(target))[0], 1)
            self.assertFalse(target.exists())


class WorkflowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = WORKFLOW.read_text(encoding='utf-8')
        cls.jobs = jobs(cls.text)
        cls.action = ACTION.read_text(encoding='utf-8')

    def job_head(self, job):
        """A job's lines before its steps (its if, permissions, env)."""
        return self.jobs[job][:self.jobs[job].index('    steps:\n')]

    def step(self, job, name):
        return next(s for s in steps(self.jobs[job]) if s.startswith(f'      - name: {name}\n'))

    def test_the_jobs(self):
        self.assertEqual(list(self.jobs), ['frozen-app', 'release', 'release-rehearsal'])
        for job, condition in IF.items():
            self.assertIn(f'    if: {condition}\n', self.job_head(job))
            self.assertEqual(self.job_head(job).count('    if:'), 1)
            self.assertIn('    runs-on: windows-latest\n', self.job_head(job))
            # each job builds what it needs: no job waits for another or fetches its files
            self.assertNotIn('needs:', self.jobs[job])

    def test_exactly_one_job_runs_for_an_event(self):
        events = {('pull_request', 'branch'): 'frozen-app',
                  ('push', 'branch'): 'frozen-app',
                  ('push', 'tag'): 'release',
                  ('workflow_dispatch', 'branch'): 'release-rehearsal',
                  ('workflow_dispatch', 'tag'): 'release-rehearsal'}
        for (event, ref_type), want in events.items():
            running = [job for job, condition in IF.items()
                       if evaluate(condition, event, ref_type)]
            self.assertEqual(running, [want], (event, ref_type))
        # a pull request's ref_type: whatever GitHub gives, the pull request runs frozen-app only
        for ref_type in ('tag', ''):
            self.assertEqual([job for job, condition in IF.items()
                              if evaluate(condition, 'pull_request', ref_type)], ['frozen-app'])

    def test_triggers_unchanged(self):
        head = self.text[:self.text.index('\npermissions:')]
        self.assertIn('on:\n  pull_request:\n  push:\n    branches:\n      - main\n'
                      '      - dev/**\n      - claude/**\n', head)
        self.assertIn("    tags:\n      - 'v[0-9]*'\n", head)
        self.assertIn('    paths:\n      - physicroll/band_desktop.py\n'
                      '      - physicroll/band_app.py\n'
                      '      - physicroll/band_app_assets.py\n'
                      '      - physicroll/_resources/vendor/**\n      - packaging/**\n'
                      '      - pyproject.toml\n      - .github/workflows/windows-app.yml\n'
                      '      - .github/actions/windows-installer/**\n'
                      '  workflow_dispatch:\n', head)

    def test_only_the_release_job_can_write(self):
        self.assertIn('\npermissions:\n  contents: read\n\njobs:\n', self.text)
        self.assertEqual(self.text.count('contents: write'), 1)
        self.assertIn('    permissions:\n      contents: write\n    env:\n',
                      self.job_head('release'))
        self.assertIn('    permissions:\n      contents: read\n    env:\n',
                      self.job_head('release-rehearsal'))
        self.assertNotIn('permissions:', self.jobs['frozen-app'])
        # no job fetches another run's files any more, so none needs actions: read
        self.assertNotIn('actions: read', self.text)
        self.assertNotIn('permissions', self.action)

    def test_checkouts_keep_no_credentials(self):
        self.assertEqual(self.text.count('uses: actions/checkout@v7'), 3)
        self.assertEqual(self.text.count('uses: actions/checkout@v7\n        with:\n'
                                         '          persist-credentials: false\n'), 3)
        for job in ('release', 'release-rehearsal'):
            # the full history: origin/main for the check that the commit is on main
            self.assertIn('          persist-credentials: false\n          fetch-depth: 0\n',
                          self.jobs[job])
        self.assertNotIn('uses: actions/checkout', self.action)

    def test_no_event_text_in_a_script(self):
        scripts = run_scripts(self.text)
        self.assertGreater(len(scripts), 20)
        action_scripts = run_scripts(self.action)
        self.assertEqual(len(action_scripts), 7)
        for script in scripts + action_scripts:
            self.assertNotIn('${{', script)

    def test_every_native_command_is_checked(self):
        """In the workflow's PowerShell scripts every python, gh and git call is followed by a
        test of $LASTEXITCODE (PowerShell does not stop on a failed native command)."""
        native = re.compile(r'^\s*(?:\$\w+ = )?(?:@\()?(?:python|gh|git) ')
        seen = 0
        for script in run_scripts(self.text):
            lines = script.splitlines()
            for i, line in enumerate(lines):
                if native.match(line):
                    seen += 1
                    self.assertTrue(any('$LASTEXITCODE' in nxt for nxt in lines[i + 1:i + 3]),
                                    line)
        self.assertGreaterEqual(seen, 16)

    def test_the_composite_action(self):
        act = self.action
        self.assertIn('runs:\n  using: composite\n', act)
        st = action_steps(act)
        self.assertEqual([s.splitlines()[0] for s in st], [
            '    - name: Build environment (a clean venv with the pinned build tools)',
            '    - name: Build information',
            '    - name: Freeze with PyInstaller (folder build)',
            '    - name: Find Inno Setup (ISCC.exe)',
            '    - name: Compile the installer',
            '    - name: Smoke test (install, start, run a worked example, quit, second start, '
            'update, uninstall)',
            '    - name: Smoke test of the update from the published 0.3.0rc1 (U1 to U7)'])
        # a composite action has no default shell: every step names its own
        for s in st:
            self.assertIn('\n      shell: pwsh\n      run: |\n', s)
        self.assertNotIn('uses:', act)
        self.assertNotIn('GH_TOKEN', act)
        self.assertNotIn('github.token', act)
        # the values later steps need: in GITHUB_ENV as before, and as the action's outputs
        for line in ('"BUILD_PY=$py" >> $env:GITHUB_ENV',
                     '"APP_VERSION=$($info.version)" >> $env:GITHUB_ENV',
                     '"FILE_VERSION=$($info.file_version)" >> $env:GITHUB_ENV',
                     '"SETUP_NAME=physicroll-setup-$($info.version)" >> $env:GITHUB_ENV',
                     '"SETUP_NAME=physicroll-setup-$($info.version)-$short" >> '
                     '$env:GITHUB_ENV',
                     '"INSTALLER_PATH=$($setup.FullName)" >> $env:GITHUB_ENV'):
            self.assertIn(line, act)
        for output, source in (('build_py', 'steps.build-env.outputs.build_py'),
                               ('app_version', 'steps.build-info.outputs.app_version'),
                               ('file_version', 'steps.build-info.outputs.file_version'),
                               ('setup_name', 'steps.build-info.outputs.setup_name'),
                               ('installer', 'steps.compile.outputs.installer')):
            self.assertIn(f'  {output}:\n', act[:act.index('\nruns:\n')])
            self.assertIn(f'    value: ${{{{ {source} }}}}\n', act)
        # the installer's name: without the commit on a tag, with it otherwise
        self.assertIn('"setup_name=physicroll-setup-$($info.version)" >> $env:GITHUB_OUTPUT',
                      act)
        self.assertIn('"setup_name=physicroll-setup-$($info.version)-$short" >> '
                      '$env:GITHUB_OUTPUT', act)
        self.assertIn('$short = $env:BAND_BUILD_COMMIT.Substring(0, 7)', act)

    def test_every_job_builds_with_the_action_and_the_same_environment(self):
        for job in IF:
            text = self.jobs[job]
            self.assertEqual(text.count('uses: ./.github/actions/windows-installer\n'), 1)
            self.assertIn("    env:\n      PYTHONUTF8: '1'\n      BAND_BUILD_COMMIT: "
                          "${{ github.event.pull_request.head.sha || github.sha }}\n"
                          "    defaults:\n      run:\n        shell: pwsh\n", self.job_head(job))
            st = steps(text)
            build = next(i for i, s in enumerate(st) if 'windows-installer' in s)
            # the checkout and the Python the action's smoke test runs on come first
            self.assertIn('uses: actions/checkout@v7', st[0])
            self.assertIn("uses: actions/setup-python@v7\n        with:\n"
                          "          python-version: '3.12'", st[1])
            self.assertGreater(build, 1)
            self.assertNotIn('continue-on-error', st[build])

    def test_the_check_of_the_update_from_the_published_version(self):
        head = self.action[:self.action.index('\nruns:\n')]
        inputs = head[head.index('\ninputs:\n'):head.index('\noutputs:\n')]
        self.assertEqual(re.findall(r'(?m)^  ([\w-]+):$', inputs), ['upgrade-check'])
        self.assertIn('    default: best-effort', inputs)
        for word in ('required (', 'best-effort (', 'off'):
            self.assertIn(word, inputs)
        # the last step: after the smoke test that leaves no version installed
        step = action_steps(self.action)[-1]
        self.assertIn("\n      if: inputs.upgrade-check != 'off'\n", step)
        self.assertIn('\n        UPGRADE_CHECK: ${{ inputs.upgrade-check }}\n', step)
        self.assertIn('python packaging/windows/smoke_upgrade.py --installer '
                      '"build\\installer\\$env:SETUP_NAME.exe" --version $env:APP_VERSION '
                      '--mode $env:UPGRADE_CHECK --out build\\smoke\\upgrade ', step)
        self.assertTrue(step.rstrip().endswith('if ($LASTEXITCODE) { exit $LASTEXITCODE }'))
        # a release must not go out unchecked; an ordinary build takes the default
        for job in ('release', 'release-rehearsal'):
            build = next(s for s in steps(self.jobs[job]) if 'windows-installer' in s)
            self.assertRegex(build, r'\n        with:\n(?: +#.*\n)*'
                                    r'          upgrade-check: required\s*\Z')
        self.assertNotIn('upgrade-check', self.jobs['frozen-app'])
        self.assertEqual(self.text.count('upgrade-check: required'), 2)

    def test_the_steps_of_that_check_and_its_pinned_installer(self):
        win = ROOT / 'packaging' / 'windows'
        script = (win / 'smoke_upgrade.py').read_text(encoding='utf-8')
        listed = script[script.index('    def steps(self):'):]
        self.assertEqual(re.findall(r"\('(U\d)', self\.(u\d)\)", listed),
                         [(f'U{i}', f'u{i}') for i in range(1, 8)])
        pin = json.loads((win / 'published_release.json').read_text(encoding='utf-8'))
        self.assertRegex(pin['sha256'], r'\A[0-9a-f]{64}\Z')
        self.assertIs(type(pin['size']), int)
        self.assertTrue(pin['url'].startswith(
            'https://github.com/Gravelaw/PhysicRollModel/releases/download/v0.3.0rc1/'))
        # in one place: neither the script, the action nor the workflow repeats them
        for text in (script, self.action, self.text):
            for value in (pin['sha256'], str(pin['size']), pin['url']):
                self.assertNotIn(value, text)

    def test_the_token_only_where_gh_runs(self):
        for job in IF:
            self.assertNotIn('GH_TOKEN:', self.job_head(job))
            self.assertNotIn('github.token', self.job_head(job))
        for job in ('frozen-app', 'release-rehearsal'):
            self.assertNotIn('GH_TOKEN', self.jobs[job])
            self.assertNotIn('github.token', self.jobs[job])
        calls = 0
        for s in steps(self.jobs['release']):
            calls_gh = re.search(r'(?m)^\s*(?:\$\w+ = )?(?:@\()?gh ', s) is not None
            calls += calls_gh
            self.assertEqual('GH_TOKEN: ${{ github.token }}' in s, calls_gh, s.splitlines()[0])
        self.assertEqual(calls, 5)
        self.assertEqual(self.text.count('GH_TOKEN:'), 5)

    def test_a_refused_upload_is_a_warning(self):
        st = steps(self.jobs['frozen-app'])
        names = [s.splitlines()[0] for s in st]
        keep = names.index('      - name: Keep the installer')
        self.assertEqual(names[keep:], [
            '      - name: Keep the installer',
            '      - name: Keep the logs, the warnings file and the folder listing',
            '      - name: Say what could not be kept'])
        self.assertIn('        id: keep-installer\n', st[keep])
        self.assertIn('        id: keep-diagnostics\n', st[keep + 1])
        for s in st[keep:keep + 2]:
            self.assertIn('        continue-on-error: true\n', s)
            self.assertIn('uses: actions/upload-artifact@v7', s)
        self.assertEqual(self.jobs['frozen-app'].count('continue-on-error'), 2)
        warn = st[keep + 2]
        self.assertIn("        if: always() && (steps.keep-installer.outcome == 'failure' || "
                      "steps.keep-diagnostics.outcome == 'failure')\n", warn)
        self.assertIn('Write-Host "::warning::$text"', warn)
        self.assertIn('>> $env:GITHUB_STEP_SUMMARY', warn)
        self.assertIn('The build and the smoke test themselves passed.', warn)
        self.assertIn('JOB_STATUS: ${{ job.status }}', warn)
        self.assertIn("        if: always() && hashFiles('build/installer/*.exe') != ''\n",
                      st[keep])
        self.assertIn('          name: frozen-app-diagnostics\n', st[keep + 1])

    def test_the_release_uses_no_artifact_storage(self):
        rel = self.jobs['release']
        for word in ('gh run download', 'upload-artifact', 'download-artifact', 'GITHUB_RUN_ID'):
            self.assertNotIn(word, rel)
        self.assertNotIn('gh run download', self.text)
        self.assertNotIn('download-artifact', self.text)

    def test_the_release_job_guards_and_order(self):
        rel = self.jobs['release']
        st = steps(rel)
        index = {key: next(i for i, s in enumerate(st) if key in s) for key in (
            '--tag "$env:REF_NAME" --check-notes',
            'git merge-base --is-ancestor $commit origin/main',
            '$existing -ccontains $env:TAG',
            'uses: ./.github/actions/windows-installer',
            'python -m pip wheel --disable-pip-version-check --no-deps',
            'python scripts/check_installed_wheel.py --wheel $env:WHEEL_PATH',
            'if ($env:SETUP_NAME -cne $env:EXPECTED_SETUP) {',
            "$sums = Join-Path $dir 'SHA256SUMS.txt'",
            'gh release create $env:TAG @flags',
            'gh release upload $env:TAG @files',
            "gh release view $env:TAG --json 'isDraft,assets'",
            'gh release edit $env:TAG --draft=false')}
        order = sorted(index, key=index.get)
        self.assertEqual(order, list(index))
        self.assertEqual(len(set(index.values())), len(index))
        # publishing is the last step, and the only one that turns the draft off
        self.assertEqual(index['gh release edit $env:TAG --draft=false'], len(st) - 1)
        self.assertEqual(self.text.count('--draft=false'), 1)
        self.assertEqual(self.text.count('gh release create'), 1)
        self.assertIn("$flags = @('--draft', '--verify-tag', '--title', $env:TITLE, "
                      "'--notes-file', $env:NOTES)", rel)
        self.assertIn("if ($env:PRERELEASE -eq 'true') { $flags += '--prerelease' }", rel)
        self.assertIn('$view.isDraft -ne $true -or $local.Count -ne 3', rel)
        # page 1 of the releases (drafts included) is enough for this repository
        self.assertIn('gh api "repos/$env:GITHUB_REPOSITORY/releases?per_page=100" '
                      "--jq '.[].tag_name'", rel)
        self.assertIn("$tagged = git rev-parse \"refs/tags/$env:REF_NAME^{commit}\"", rel)
        self.assertIn('REF_NAME: ${{ github.ref_name }}', rel)
        for output in ('tag', 'title', 'notes', 'prerelease', 'wheel', 'setup'):
            self.assertIn(f'${{{{ steps.rel.outputs.{output} }}}}', rel)

    def test_the_checksums(self):
        for job in ('release', 'release-rehearsal'):
            sums = self.step(job, 'Write and verify SHA256SUMS.txt')
            for want in ('$names = @("$env:SETUP_NAME.exe", $env:WHEEL_NAME)',
                         '(Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $dir $name))'
                         '.Hash.ToLowerInvariant()',
                         '"$hash  $name"',
                         '[IO.File]::WriteAllText($sums, (($lines -join "`n") + "`n"), '
                         '[Text.UTF8Encoding]::new($false))',
                         "-cnotmatch '^([0-9a-f]{64})  (\\S.*)$'",
                         '$again -cne $Matches[1]',
                         'starts with a byte-order mark', '$written.Contains("`r")'):
                self.assertIn(want, sums)
            # verified by computing again, not by a tool the runner may lack
            code = [l for l in sums.splitlines() if not l.strip().startswith('#')]
            self.assertFalse([l for l in code if 'sha256sum' in l])

    def test_the_release_and_the_rehearsal_build_the_same(self):
        for name in ('Build the wheel from a copy of the checkout',
                     'Install the wheel in a new venv outside the checkout and check it',
                     'Write and verify SHA256SUMS.txt'):
            self.assertEqual(self.step('release', name), self.step('release-rehearsal', name))
        wheel = self.step('release', 'Build the wheel from a copy of the checkout')
        self.assertIn('Copy-Item -LiteralPath pyproject.toml, LICENSE, NOTICE -Destination $src',
                      wheel)
        self.assertIn('Copy-Item -LiteralPath physicroll -Destination $src -Recurse', wheel)
        self.assertIn('python -m pip wheel --disable-pip-version-check --no-deps --wheel-dir $out '
                      '$src', wheel)
        self.assertIn('$found.Count -ne 1 -or $found[0] -cne $env:EXPECTED_WHEEL', wheel)
        self.assertIn('EXPECTED_WHEEL: ${{ steps.rel.outputs.wheel }}', wheel)

    def test_the_rehearsal_makes_no_release(self):
        reh = self.jobs['release-rehearsal']
        self.assertIsNone(re.search(r'(?m)^\s*(?:\$\w+ = )?(?:@\()?gh ', reh))
        self.assertNotIn('gh release', reh)
        self.assertNotIn('gh api', reh)
        self.assertNotIn('contents: write', reh)
        self.assertIn('python packaging/release_info.py --check-notes --github-output '
                      '"$env:GITHUB_OUTPUT"', reh)
        self.assertNotIn('--tag', reh)
        main = self.step('release-rehearsal', 'Is this commit on main (reported, not asserted)')
        self.assertIn('::warning::the commit $env:GITHUB_SHA is not on main', main)
        self.assertTrue(main.rstrip().endswith('exit 0'))
        folder = self.step('release-rehearsal', 'Put the installer and the wheel in one folder')
        self.assertIn('$env:SETUP_NAME.StartsWith("$env:EXPECTED_SETUP-", '
                      '[StringComparison]::Ordinal)', folder)
        summary = self.step('release-rehearsal', 'What a release would be')
        for word in ('"- title: $env:TITLE"', '"- tag: $env:TAG"',
                     '"- pre-release: $env:PRERELEASE"', '"- notes: $env:NOTES"',
                     '"  - $($_.Name): $($_.Length)"', "'SHA256SUMS.txt'",
                     'Add-Content -LiteralPath $env:GITHUB_STEP_SUMMARY'):
            self.assertIn(word, summary)
        keep = self.step('release-rehearsal', 'Keep the three files')
        self.assertIn('        continue-on-error: true\n', keep)
        self.assertIn('          name: release-rehearsal\n', keep)
        self.assertIn('          retention-days: 7\n', keep)
        names = [s.splitlines()[0] for s in steps(reh)]
        self.assertEqual(names[-2:], ['      - name: Keep the three files',
                                      '      - name: Say that the files could not be kept'])

    def test_the_release_build_is_named_without_the_commit(self):
        folder = self.step('release', 'Put the installer and the wheel in one folder')
        self.assertIn('if ($env:SETUP_NAME -cne $env:EXPECTED_SETUP) {', folder)
        self.assertNotIn('StartsWith', folder)
        self.assertIn('if ($env:GITHUB_REF_NAME -ne "v$($info.version)") {', self.action)


class ListedTest(unittest.TestCase):
    def test_listed_in_verify_tests(self):
        verify = (ROOT / 'docs' / 'dev' / 'gap-implementation' / 'verify_tests.sh').read_text(
            encoding='utf-8')
        self.assertIn('tests.test_release_step', verify)


if __name__ == '__main__':
    unittest.main()
