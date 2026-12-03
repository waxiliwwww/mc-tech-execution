"""Storage explanations and real installed checks preserve unsubmitted data.

Real files, stdio and HTTP; no provider requests or solver submissions. The
optional runtime checks use the explicitly supplied existing OpenMC runtime.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'mcp'))
from storage_layout import describe, write_workspace_guide


class StorageLayout(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='layout 中文 ')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(('MC_', 'MCP_'))}
        self.env['MC_PERSONAL_CONFIG'] = str(self.root / 'personal.json')

    def test_read_only_layout_uses_saved_or_explicit_workspace_without_creating_it(self):
        profile = self.root / 'personal.json'
        saved = self.root / 'saved'; explicit = self.root / 'explicit'
        profile.write_text(json.dumps({'workspace': str(saved)}))
        for override, expected in (({}, saved), ({'MC_WORKSPACE': str(explicit)}, explicit)):
            result = subprocess.run([str(ROOT / 'cleanup.sh'), '--layout', '--json'], env={**self.env, **override}, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            layout = json.loads(result.stdout)
            self.assertEqual(layout['workspace'], str(expected))
            self.assertFalse(expected.exists())
            self.assertEqual(json.loads(profile.read_text())['workspace'], str(saved))
        refusal = subprocess.run([str(ROOT / 'cleanup.sh'), '--layout', '--apply'], env=self.env, capture_output=True, text=True)
        self.assertNotEqual(refusal.returncode, 0)
        self.assertFalse(saved.exists())

    def test_guide_preserves_custom_readme_and_unsubmitted_files(self):
        workspace = self.root / 'workspace'; workspace.mkdir()
        model = workspace / 'my custom model'; model.mkdir()
        original = model / 'geometry.xml'; original.write_bytes(b'original model')
        with patch.dict(os.environ, self.env, clear=True):
            guide = write_workspace_guide(ROOT, workspace)
            self.assertEqual(guide, str(workspace / 'README.md'))
            self.assertIn('未提交', Path(guide).read_text())
            self.assertIn('inbox/', Path(guide).read_text())
            Path(guide).write_text('user-edited explanation')
            self.assertIsNone(write_workspace_guide(ROOT, workspace))
        self.assertEqual(Path(guide).read_text(), 'user-edited explanation')
        self.assertEqual(original.read_bytes(), b'original model')
        self.assertFalse((workspace / '.mc-jobs').exists())

    def test_reused_runtime_reports_real_dependency_and_check_locations(self):
        previous = self.root / 'previous-runtime'; previous.mkdir()
        (self.root / '.runtime').symlink_to(previous, target_is_directory=True)
        with patch.dict(os.environ, {**self.env, 'MC_OPENMC_CONFIG': str(ROOT / 'config/openmc.json')}, clear=True):
            layout = describe(self.root)
        self.assertEqual(layout['managed_runtime'], str(previous))
        self.assertEqual(layout['installation_checks'], str(previous / 'install-checks'))
        self.assertFalse((previous / 'install-checks').exists())


@unittest.skipUnless(os.environ.get('MC_TEST_OPENMC_CONFIG'), 'explicit real OpenMC configuration required')
class InstalledChecks(unittest.TestCase):
    def setUp(self):
        StorageLayout.setUp(self)
        self.install = self.root / 'installation'; self.install.mkdir()
        for name in ('mcp', 'scripts', 'config', 'skills'):
            shutil.copytree(ROOT / name, self.install / name, ignore=shutil.ignore_patterns('.venv', 'logs', '__pycache__', '*.local.json'))
        shutil.copy2(ROOT / 'VERSION', self.install / 'VERSION')
        (self.install / 'mcp/.venv').symlink_to(Path(sys.prefix), target_is_directory=True)
        self.env['MC_OPENMC_CONFIG'] = os.environ['MC_TEST_OPENMC_CONFIG']

    def invoke(self, *args, **kwargs):
        return subprocess.run([sys.executable, str(self.install / 'scripts/check-install.py'), *args], env=kwargs.get('env', self.env), capture_output=True, text=True, timeout=150)

    def test_stdio_default_custom_and_override_keep_inputs_without_creating_jobs(self):
        saved = self.root / 'custom workspace'
        for mode in ('default', 'saved', 'override'):
            env = dict(self.env)
            if mode == 'default': expected = self.install / 'workspace'
            else:
                Path(env['MC_PERSONAL_CONFIG']).write_text(json.dumps({'workspace': str(saved)}))
                expected = saved
                if mode == 'override':
                    expected = self.root / 'explicit workspace'; env['MC_WORKSPACE'] = str(expected)
            expected.mkdir(exist_ok=True)
            original = expected / 'unsubmitted.txt'; original.write_text(mode)
            run = self.invoke('--transport', 'stdio', '--expect-workspace', str(expected), env=env)
            self.assertEqual(run.returncode, 0, run.stderr + run.stdout)
            report = json.loads((self.install / '.runtime/install-checks/stdio.json').read_text())
            self.assertEqual(report['storage']['workspace'], str(expected))
            self.assertFalse(report['job_submitted']); self.assertFalse(report['host_connection_verified'])
            self.assertFalse((expected / '.mc-jobs').exists())
            self.assertEqual(original.read_text(), mode)
        failed = self.invoke('--transport', 'stdio', '--expect-workspace', '/wrong/expected/path')
        self.assertNotEqual(failed.returncode, 0)
        self.assertEqual(json.loads((self.install / '.runtime/install-checks/stdio.json').read_text())['state'], 'failed')

    def test_http_uses_same_report_location_and_active_server_workspace(self):
        # Existing harness owns/drains a fresh HTTP service and injects its URL.
        launcher = self.root / 'invoke_http.py'
        launcher.write_text('import os,subprocess,sys\nraise SystemExit(subprocess.call([sys.executable,'
            + repr(str(self.install / 'scripts/check-install.py')) + ',"--transport","http","--url",os.environ["MC_TEST_MCP_URL"],"--expect-workspace",os.environ["MC_WORKSPACE"]]))\n')
        evidence = self.root / 'http evidence'
        run = subprocess.run([sys.executable, str(self.install / 'scripts/mcp_test_session.py'), '--output', str(evidence), '--', sys.executable, str(launcher)],
            env={**self.env, 'MC_TEST_OPENMC_CONFIG': self.env['MC_OPENMC_CONFIG']}, capture_output=True, text=True, timeout=150)
        self.assertEqual(run.returncode, 0, run.stderr + run.stdout)
        report = json.loads((self.install / '.runtime/install-checks/http.json').read_text())
        self.assertEqual(report['state'], 'passed')
        self.assertEqual(report['storage']['workspace'], str(evidence / 'workspace'))
        self.assertFalse((evidence / 'workspace/.mc-jobs').exists())


if __name__ == '__main__':
    unittest.main()
