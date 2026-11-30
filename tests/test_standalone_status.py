"""Synthetic checks for harness filtering and installer verification."""
import os
import shutil
import subprocess
import unittest

try:
    import test_standalone as fixture
except ModuleNotFoundError:
    from tests import test_standalone as fixture


class StandaloneStatusTests(unittest.TestCase):
    # Reuse the synthetic target and release fixtures, not the parent test suite.
    setUpClass = classmethod(fixture.StandaloneTests.setUpClass.__func__)
    tearDownClass = classmethod(fixture.StandaloneTests.tearDownClass.__func__)
    setUp = fixture.StandaloneTests.setUp
    call = fixture.StandaloneTests.call
    call_overview = fixture.StandaloneTests.call_overview
    install = fixture.StandaloneTests.install
    bootstrap_installer_fixture = fixture.StandaloneTests.bootstrap_installer_fixture

    def exercise_installer_verification_failure(self, argv):
        work, home, user_home, git, pinned, installer, env = self.bootstrap_installer_fixture(argv)
        self.assertEqual(installer().returncode, 0)
        # Make the downloaded CLI return an unhealthy status after a real refresh.
        # This fault is in the synthetic upstream, never in user state.
        cli = work/'omh/standalone.py'
        cli.write_text(cli.read_text(encoding='utf-8').replace(
            "        if args.command == 'status':\n",
            "        if args.command == 'status':\n            return 1\n"),
            encoding='utf-8')
        skill = work/'plugins/workflow/skills/example/SKILL.md'
        skill.write_text(skill.read_text(encoding='utf-8')+'Refreshed before verification\n', encoding='utf-8')
        git('add','-A'); git('commit','-q','-m','fixture failure'); git('tag','v0.2.0')
        git('push','--quiet',env['OMH_REPO'],'refs/tags/v0.2.0')
        result = installer(OMH_VERSION='v0.2.0',OMH_REF_URL=str(pinned('v0.2.0')))
        output = result.stdout + result.stderr
        self.assertNotEqual(result.returncode,0,output)
        self.assertIn('Target writes completed',output)
        self.assertIn('verification failed for codex',output)
        self.assertNotIn('done: v0.2.0',output)
        self.assertIn('Refreshed before verification',
            (user_home/'.codex/skills/example/SKILL.md').read_text(encoding='utf-8'))

    @unittest.skipIf(os.name=='nt','POSIX bootstrap script')
    def test_installer_verification_failure_sh(self):
        self.exercise_installer_verification_failure(['/bin/sh',str(fixture.ROOT/'install.sh')])

    def test_installer_verification_failure_ps1(self):
        program = shutil.which('powershell') or shutil.which('pwsh')
        if program is None: self.skipTest('Windows bootstrap requires powershell or pwsh')
        self.exercise_installer_verification_failure([program,'-NoProfile','-ExecutionPolicy','Bypass','-File',str(fixture.ROOT/'install.ps1')])

    def exercise_legacy_bootstrap_layouts(self, argv):
        work, _, user_home, git, pinned, installer, env = self.bootstrap_installer_fixture(argv)
        program = """import argparse
import sys
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('command', choices=('install', 'refresh', 'status'))
parser.add_argument('--home', required=True)
parser.add_argument('--harness', choices=('codex', 'claude-code'), required=True)
parser.add_argument('--skills-root', required=True, type=Path)
parser.add_argument('--python')
args = parser.parse_args()
marker = args.skills_root / 'legacy-cli-result'
if args.command == 'status':
    sys.exit(0 if marker.read_text(encoding='utf-8') == args.harness else 1)
marker.parent.mkdir(parents=True, exist_ok=True)
marker.write_text(args.harness, encoding='utf-8')
"""
        package = work / 'omh'
        (package / 'standalone.py').write_text(
            "HARNESS_ROOTS = {'codex': '.codex', 'claude-code': '.claude'}\n",
            encoding='utf-8',
        )
        (package / '__main__.py').write_text(program, encoding='utf-8')
        (package / 'harness.py').unlink()
        (package / 'parameters.py').unlink()
        for tag, harness, root in (
            ('v0.2.0', 'codex', '.codex'),
            ('v0.3.0', 'claude', '.claude'),
        ):
            with self.subTest(tag=tag):
                if harness == 'claude':
                    (package / 'parameters.py').write_text(
                        "def harness_name(value):\n"
                        "    return 'claude-code' if value == 'claude' else value\n",
                        encoding='utf-8',
                    )
                git('add', '-A')
                git('commit', '-q', '-m', 'legacy package layout')
                git('tag', tag)
                git('push', '--quiet', env['OMH_REPO'], f'refs/tags/{tag}')
                result = installer(
                    OMH_VERSION=tag, OMH_REF_URL=str(pinned(tag)),
                    OMH_HARNESS=harness, OMH_HOME=str(user_home / tag),
                )
                output = result.stdout + result.stderr
                self.assertEqual(result.returncode, 0, output)
                self.assertIn('Target writes completed; verifying selected targets.', output)
                marker = user_home / root / 'skills' / 'legacy-cli-result'
                self.assertEqual(marker.read_text(encoding='utf-8'),
                                 'claude-code' if harness == 'claude' else harness)

    @unittest.skipIf(os.name == 'nt', 'POSIX bootstrap script')
    def test_legacy_bootstrap_layouts_sh(self):
        self.exercise_legacy_bootstrap_layouts(['/bin/sh', str(fixture.ROOT / 'install.sh')])

    def test_legacy_bootstrap_layouts_ps1(self):
        program = shutil.which('powershell') or shutil.which('pwsh')
        if program is None:
            self.skipTest('Windows bootstrap requires powershell or pwsh')
        self.exercise_legacy_bootstrap_layouts(
            [program, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
             str(fixture.ROOT / 'install.ps1')],
        )

    @unittest.skipUnless(os.environ.get('OMH_VERIFY_PUBLISHED_BOOTSTRAP') == '1',
                         'requires the published v1.4.0 and v1.5.0 Git tags')
    def test_published_bootstrap_upgrade_and_rollback(self):
        if os.name == 'nt':
            powershell = shutil.which('powershell') or shutil.which('pwsh')
            self.assertIsNotNone(powershell)
            argv = [powershell, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                    str(fixture.ROOT / 'install.ps1')]
        else:
            argv = ['/bin/sh', str(fixture.ROOT / 'install.sh')]
        _, _, user_home, _, _, install, _ = self.bootstrap_installer_fixture(argv)
        upstream = self.root / 'published.git'

        def git(*args, cwd=fixture.ROOT):
            return subprocess.check_output(
                ['git', '-C', str(cwd), *args], text=True, encoding='utf-8', timeout=60,
            ).strip()

        git('clone', '--quiet', '--bare', '--no-hardlinks', '.', str(upstream))
        candidate = 'v9.0.0'
        git('tag', candidate, git('rev-parse', 'HEAD'), cwd=upstream)

        def run_installer(tag, manager_home, **extra):
            ref = self.root / f'{tag}-published.ref'
            ref.write_text(git('rev-parse', f'{tag}^{{commit}}', cwd=upstream) + '\n',
                           encoding='utf-8')
            return install(
                OMH_REPO=str(upstream), OMH_VERSION=tag,
                OMH_REF_URL=str(ref), OMH_HOME=str(manager_home), **extra,
            )

        def apply(tag, manager_home):
            with self.subTest(tag=tag, manager=manager_home.name):
                sha = git('rev-parse', f'{tag}^{{commit}}', cwd=upstream)
                result = run_installer(tag, manager_home)
                output = result.stdout + result.stderr
                self.assertEqual(result.returncode, 0, output)
                self.assertIn(f'done: {tag}', output)
                self.assertEqual(git('rev-parse', 'HEAD', cwd=manager_home / 'repo'), sha)
                relative = 'doc-alignment/SKILL.md'
                expected = git(
                    'show', f'{sha}:plugins/maintenance/skills/{relative}', cwd=upstream,
                )
                actual = (user_home / '.codex/skills' / relative).read_text(encoding='utf-8')
                self.assertEqual(actual.strip(), expected)

        manager = self.root / 'published manager'
        for tag in ('v1.5.0', candidate, 'v1.5.0', 'v1.4.0'):
            apply(tag, manager)

        # Separate profile so the two-target case cannot reuse the Codex receipt
        # from the successful lifecycle test.
        dual_profile = self.root / 'dual profile'
        dual_manager = dual_profile / 'manager'
        profile_env = dict(HOME=str(dual_profile), USERPROFILE=str(dual_profile))
        result = run_installer(candidate, dual_manager, OMH_HARNESS='codex,copilot',
                               **profile_env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        repo = dual_manager / 'repo'
        candidate_head = git('rev-parse', 'HEAD', cwd=repo)
        self.assertEqual(candidate_head, git('rev-parse', candidate, cwd=upstream))
        index = dual_manager / 'targets.json'
        self.assertTrue((dual_profile / '.codex/.omh-owner.json').is_file())
        self.assertTrue((dual_profile / '.copilot/.omh-owner.json').is_file())
        before_index = index.read_bytes()
        before_targets = {name: fixture.environment_snapshot(dual_profile / name)
                          for name in ('.codex', '.copilot', '.local/bin')}
        if os.name != 'nt':
            self.assertIn('omh', before_targets['.local/bin'])

        for tag in ('v1.5.0', 'v1.4.0'):
            with self.subTest(tag=tag, manager='Codex and Copilot'):
                # OMH_HARNESS cannot override the persisted Copilot target.
                result = run_installer(tag, dual_manager, OMH_HARNESS='codex',
                                       **profile_env)
                output = result.stdout + result.stderr
                self.assertNotEqual(result.returncode, 0, output)
                self.assertIn(f'release {tag} does not support OMH harness(es): copilot', output)
                self.assertIn('leaving the checkout and installed targets unchanged', output)
                self.assertNotIn('refresh target:', output)
                self.assertEqual(git('rev-parse', 'HEAD', cwd=repo), candidate_head)
                self.assertEqual(git('status', '--porcelain', '--ignored', cwd=repo), '')
                self.assertEqual(index.read_bytes(), before_index)
                self.assertEqual({name: fixture.environment_snapshot(dual_profile / name)
                                  for name in before_targets}, before_targets)

    def test_status_filters_explicit_harness_without_changing_schema(self):
        self.install()
        second = self.root/'claude secondary/skills'
        self.assertEqual(self.call('install','--harness','claude-code','--skills-root',str(second))[0],0)
        (second/'example/SKILL.md').write_text('drift', encoding='utf-8')
        code, unfiltered = self.call_overview()
        self.assertEqual(code,1)
        self.assertEqual(len(unfiltered['targets']),2)
        code, filtered = self.call_overview('--harness','codex')
        self.assertEqual(code,0)
        self.assertEqual(set(filtered),set(unfiltered))
        self.assertEqual(filtered['targets'],[t for t in unfiltered['targets'] if t['harness']=='codex'])
        code, filtered = self.call_overview('--harness','claude-code')
        self.assertEqual(code,1)
        self.assertEqual(filtered['targets'],[t for t in unfiltered['targets'] if t['harness']=='claude-code'])
        code, missing = self.call_overview('--harness','grok')
        self.assertEqual(code,1)
        self.assertEqual(missing['targets'],[])
