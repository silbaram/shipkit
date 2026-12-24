"""A diagnosis must work even when the tools being checked cannot start."""
from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shipkit'))
from commands import cli
import tool_checks
from pixels import stack


class DoctorTests(unittest.TestCase):
    def setUp(self):
        self.probes = {name: Mock(return_value='version') for name in tool_checks.PROBES}

    def diagnose(self, *args):
        with patch.dict(tool_checks.PROBES, self.probes), redirect_stdout(StringIO()) as text:
            code = cli.main(['doctor', *args])
        return code, text.getvalue()

    def test_external_tools_are_optional_until_requested(self):
        self.probes['Godot'].side_effect = ValueError('bad GODOT')
        self.probes['Node.js'].side_effect = OSError('missing node')
        code, text = self.diagnose()
        self.assertEqual(code, 0)
        self.assertIn('[OPTIONAL] Godot', text)
        self.assertIn('[OPTIONAL] Node.js', text)
        self.assertIn('GODOT', text)
        code, text = self.diagnose('--only', 'planet')
        self.assertEqual(code, 1)
        self.assertIn('[FAIL] Godot', text)
        self.assertNotIn('Node.js', text)

    def test_only_selected_probes_run_once(self):
        code, text = self.diagnose('--only', 'ships', 'planet')
        self.assertEqual(code, 0)
        for name, probe in self.probes.items():
            self.assertEqual(probe.call_count, int(name in ('NumPy', 'Pillow', 'Godot')), name)
        self.assertNotIn('[OK] bpy', text)

    def test_stack_does_not_need_blender_or_a_running_game(self):
        code, _ = self.diagnose('--only', 'stack')
        self.assertEqual(code, 0)
        for name, probe in self.probes.items():
            self.assertEqual(probe.call_count, int(name in ('NumPy', 'Pillow', 'Node.js', 'ply2d')), name)

    def test_system_python_suggests_existing_environment_without_installing(self):
        self.probes['Pillow'].side_effect = ImportError('missing PIL')
        with tempfile.TemporaryDirectory() as tmp, patch.object(tool_checks, 'ROOT', Path(tmp)), \
                patch.object(sys, 'prefix', sys.base_prefix):
            folder = Path(tmp) / 'bpyenv'
            python = folder / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
            python.parent.mkdir(parents=True)
            python.touch()
            (folder / 'pyvenv.cfg').touch()
            code, text = self.diagnose('--only', 'images')
            self.assertEqual(code, 1)
            self.assertIn('shipkit.py doctor --only images', text)
            self.assertNotIn('pip install', text)
            self.assertNotIn('setup.cmd', text)

    def test_timeout_and_failed_import_do_not_hide_other_results(self):
        self.probes['bpy'].side_effect = subprocess.TimeoutExpired('probe', 45)
        self.probes['Tkinter'].side_effect = ImportError('missing tk')
        code, text = self.diagnose()
        self.assertEqual(code, 1)
        self.assertIn('[FAIL] bpy', text)
        self.assertIn('[FAIL] Tkinter', text)
        self.assertIn('[OK] Pillow', text)
        self.assertIn('[OK] ply2d', text)

    def test_real_cli_without_site_packages_or_working_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run([sys.executable, '-S', '-X', 'utf8', str(ROOT / 'shipkit.py'),
                                     'doctor', '--only', 'images'], cwd=tmp, encoding='utf8', capture_output=True,
                                    env={**os.environ, 'PYTHONPATH': '', 'PYTHONIOENCODING': 'utf8'}, timeout=30)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertNotIn('Traceback', result.stdout + result.stderr)
            self.assertIn('[FAIL] NumPy', result.stdout)
            self.assertIn('[FAIL] Pillow', result.stdout)
            self.assertNotIn('[FAIL] bpy', result.stdout)
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_portable_godot_orders_versions_numerically_and_prefers_gui(self):
        from pixels import engine
        with tempfile.TemporaryDirectory() as tmp, patch.object(engine, 'ROOT', Path(tmp)), \
                patch.dict(os.environ, GODOT=''), patch('shutil.which', return_value=None):
            folder = Path(tmp) / 'out/tools/godot'
            folder.mkdir(parents=True)
            for name in ('4.9.2-stable_win64', '4.10-stable_win64', '4.10.1-stable_win64_console',
                         '4.10.1-stable_win64', '4.10.1-rc1_win64'):
                (folder / f'Godot_v{name}.exe').touch()
            self.assertEqual(Path(engine.godot()).name, 'Godot_v4.10.1-stable_win64.exe')

    def test_godot_follows_runtime_override_and_requires_major_four(self):
        with patch.dict(os.environ, GODOT=str(ROOT / 'missing-godot.exe')):
            with self.assertRaisesRegex(ValueError, 'GODOT'):
                tool_checks._godot()
        with patch('pixels.engine.godot', return_value='game engine'), patch('subprocess.run') as run:
            run.return_value = subprocess.CompletedProcess([], 0, '3.6.stable\n', '')
            with self.assertRaisesRegex(ValueError, '3.6.stable'):
                tool_checks._godot()
            run.return_value = subprocess.CompletedProcess([], 0, '4.7.stable\n', '')
            self.assertIn('4.7.stable', tool_checks._godot())
            self.assertEqual(run.call_args.args[0], ['game engine', '--version'])
            run.return_value = subprocess.CompletedProcess([], 1, '4.7.stable\n', 'cannot start')
            with self.assertRaisesRegex(ValueError, 'cannot start'):
                tool_checks._godot()

    def test_slice_checks_match_the_runtime_and_reject_a_partial_install(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(stack, 'ROOT', Path(tmp)), \
                patch('shutil.which', return_value='node'), patch('subprocess.run') as run:
            for version in ('v18.0.0', 'broken'):
                run.return_value = subprocess.CompletedProcess([], 0, version, '')
                with self.assertRaisesRegex(ValueError, 'Node.js'):
                    tool_checks._node()
            run.return_value = subprocess.CompletedProcess([], 0, 'v20.1.0', '')
            package = Path(tmp) / 'out/tools/ply2d/node_modules/ply2d'
            (package / 'dist/importers').mkdir(parents=True)
            for data in ('broken', '[]', '{"version":"0.0.1"}', '{"version":"0.1.1"}'):
                (package / 'package.json').write_text(data, 'utf8')
                with self.assertRaisesRegex(ValueError, 'ply2d@0.1.1'):
                    tool_checks._ply2d()
            for file in ('dist/importers/glb.js', 'dist/importers/voxelize.js', 'LICENSE'):
                (package / file).touch()
            self.assertEqual(stack.dependency(), ('node', package))
            self.assertIn('0.1.1', tool_checks._ply2d())


@unittest.skipUnless(os.name == 'nt', 'Windows launchers')
class LauncherTests(unittest.TestCase):
    def test_launchers_do_not_replace_an_unrelated_directory_or_use_global_python(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / '설치 (Shipkit) & test!'
            env = home / 'bpyenv'
            env.mkdir(parents=True)
            marker = env / 'user.txt'
            marker.write_bytes(b'keep')
            for name in ('setup.cmd', 'studio.cmd'):
                script = home / name
                shutil.copyfile(ROOT / name, script)
                result = subprocess.run(['cmd.exe', '/d', '/c', 'call', str(script)], cwd=tmp,
                                        input=b'', capture_output=True, timeout=15)
                self.assertEqual(result.returncode, 1)
                self.assertIn(b'bpyenv' if name == 'setup.cmd' else b'setup.cmd', result.stdout)
                self.assertEqual(list(env.iterdir()), [marker])
                self.assertEqual(marker.read_bytes(), b'keep')
