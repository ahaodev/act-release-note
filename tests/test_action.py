"""Action contract and CHANGELOG.md resolution regressions."""
import os
from pathlib import Path
import subprocess
import tempfile
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[1]
RESOLVER = ROOT / 'scripts/resolve-changelog.sh'
BASH = os.environ.get('TEST_BASH', '/bin/bash')


class ResolveChangelogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='changelog-action-resolve-')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.output = self.base / 'notes.md'
        self.env = os.environ.copy()
        for key in list(self.env):
            if key.startswith(('GIT_', 'DRONE_', 'GITHUB_', 'PMS_')):
                self.env.pop(key)
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)

    def resolve(self, version='v1', success=True):
        result = subprocess.run([BASH, str(RESOLVER), version, str(self.output)],
                                cwd=self.base, env=self.env, capture_output=True, text=True)
        if success:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertFalse(self.output.exists(), 'must not write partial notes on errors')
        return result

    def test_extracts_versioned_section_and_normalizes_v_prefix(self):
        (self.base / 'CHANGELOG.md').write_text(
            '# History\n\n'
            '## [1.0.0] - 2026-12-14\n\n- Fixed release notes\n\n'
            '## 0.9.0 - 2026-11-10\n\n- Old release\n'
        )
        result = self.resolve('v1.0.0')
        self.assertIn('Using CHANGELOG.md section', result.stderr)
        notes = self.output.read_text()
        self.assertIn('- Fixed release notes', notes)
        self.assertNotIn('- Old release', notes)

    def test_missing_section_falls_back_to_git_collection(self):
        (self.base / 'CHANGELOG.md').write_text('## 0.9.0\n\n- Old release\n')
        subprocess.run(['git', 'init', '-b', 'main'], cwd=self.base, env=self.env,
                       check=True, capture_output=True)
        subprocess.run(['git', 'config', 'user.name', 'Release Test'], cwd=self.base,
                       env=self.env, check=True)
        subprocess.run(['git', 'config', 'user.email', 'test@example.invalid'], cwd=self.base,
                       env=self.env, check=True)
        subprocess.run(['git', 'commit', '--allow-empty', '-m', 'feat: new release'], cwd=self.base,
                       env=self.env, check=True, capture_output=True)
        result = self.resolve('v1')
        self.assertIn('No CHANGELOG.md section', result.stderr)
        self.assertIn('feat: new release', self.output.read_text())

    def test_invalid_or_duplicate_sections_fail(self):
        for content in ('## v1\n\n', '## v1\n- A\n## [1]\n- B\n'):
            with self.subTest(content=content):
                (self.base / 'CHANGELOG.md').write_text(content)
                self.resolve('v1', success=False)


class ActionContractTests(unittest.TestCase):
    def test_action_metadata_is_composite_and_exposes_output(self):
        action = (ROOT / 'action.yml').read_text()
        self.assertIn("using: 'composite'", action)
        self.assertIn('value: ${{ steps.collect.outputs.changelog_file }}', action)
        self.assertIn('RELEASE_VERSION: ${{ inputs.version }}', action)
        self.assertIn('COLLECTOR: ${{ github.action_path }}/scripts/resolve-changelog.sh', action)

    def test_composite_step_emits_workspace_relative_file(self):
        action = (ROOT / 'action.yml').read_text()
        command = textwrap.dedent(action.split('      run: |\n', 1)[1])
        with tempfile.TemporaryDirectory(prefix='changelog-action-wiring-') as temp:
            base = Path(temp)
            output = base / 'action-output'
            env = dict(os.environ, WORKSPACE=str(base), GITHUB_OUTPUT=str(output),
                       RELEASE_VERSION='v1', COLLECTOR=str(RESOLVER))
            for key in list(env):
                if key.startswith(('GIT_', 'PMS_')):
                    env.pop(key)
            result = subprocess.run([BASH, '-c', command], cwd=base, env=env,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            key, path = output.read_text().strip().split('=', 1)
            self.assertEqual(key, 'changelog_file')
            self.assertFalse(Path(path).is_absolute(), 'output must remain reusable in the workspace')
            self.assertIn('- Release v1', (base / path).read_text())


if __name__ == '__main__':
    unittest.main()
