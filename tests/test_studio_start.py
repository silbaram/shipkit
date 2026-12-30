"""Check first-use routing, optional dependencies and recovery in the real Tk shell."""
import contextlib
import gc
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shipkit'))
import studio_start
import tool_checks


class StartupPreferences(unittest.TestCase):
    def test_first_launch_existing_work_and_explicit_choice(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'studio'
            self.assertTrue(studio_start.should_open(folder, False))
            self.assertFalse(studio_start.should_open(folder, True))
            self.assertFalse(folder.exists())
            studio_start.remember(folder, True)
            self.assertTrue(studio_start.should_open(folder, True))
            studio_start.remember(folder, False)
            self.assertFalse(studio_start.should_open(folder, False))

    def test_foreign_settings_file_survives(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for original in ('broken', '{"show_welcome":1}', '{"unrelated":true}'):
                path = folder / 'startup.json'
                path.write_text(original, 'utf8')
                with self.assertRaises(FileExistsError):
                    studio_start.remember(folder, False)
                self.assertEqual(path.read_text('utf8'), original)


class StudioStart(unittest.TestCase):
    def setUp(self):
        # These tests create independent roots without the desktop session loop.
        # Collect prior Tk objects on the main thread before starting any probes.
        gc.collect()
        try:
            import tkinter as tk
            from studio_ui import Studio
        except ImportError as exc:
            self.skipTest(str(exc))
        try:
            self.root = root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.enterContext(contextlib.chdir(self.enterContext(tempfile.TemporaryDirectory())))
        self.probes = {name: Mock(return_value='test') for name in tool_checks.PROBES}
        self.enterContext(patch.dict(tool_checks.PROBES, self.probes))
        self.error = self.enterContext(patch('tkinter.messagebox.showerror'))
        self.addCleanup(root.destroy)
        self.callbacks = []
        root.report_callback_exception = lambda kind, exc, tb: self.callbacks.append(exc)
        root.attributes('-alpha', 0)
        studio_start.remember(Path('out/studio'), language='ko')
        self.app = Studio(root)
        root.geometry('950x645+50+50')
        root.update_idletasks()

    def tearDown(self):
        self.assertEqual(self.callbacks, [])

    def wait(self, dialog):
        dialog.attributes('-alpha', 0)
        deadline = time.monotonic() + 6
        while dialog.timer is not None:
            self.assertLess(time.monotonic(), deadline)
            self.root.update()
            time.sleep(.01)
        self.root.update()

    def test_first_run_routes_and_manual_reopen_at_minimum_width(self):
        app = self.app
        self.root.after_idle(app.first_run)
        self.root.update()
        welcome = self.root.grab_current()
        self.wait(welcome)
        self.assertGreaterEqual(welcome.winfo_rootx(), self.root.winfo_rootx())
        self.assertGreaterEqual(welcome.winfo_rooty(), self.root.winfo_rooty())
        self.assertTrue(self.root.bind('<F2>'))
        self.assertTrue(app.guide_btn.winfo_ismapped())
        for item in (*welcome.links.values(), *welcome.indicators.values(), welcome.toggle):
            self.assertTrue(item.winfo_ismapped())
            self.assertGreaterEqual(item.winfo_width(), item.winfo_reqwidth())
            self.assertLessEqual(item.winfo_rooty() + item.winfo_height(),
                                 welcome.winfo_rooty() + welcome.winfo_height())
        self.assertFalse(welcome.show_again.get())
        welcome.links['planet'].invoke()
        self.assertEqual(app.task, 'planet')
        app.pages['planet'].seed.set('34')
        app.first_run()
        self.assertIsNone(self.root.grab_current())
        app.guide_btn.invoke()
        welcome = self.root.grab_current()
        self.wait(welcome)
        welcome.toggle.invoke()
        with patch('tkinter.filedialog.askopenfilename', return_value='ship.glb'):
            welcome.links['convert'].invoke()
        self.assertEqual(app.pages['convert'].model, Path('ship.glb'))
        self.assertEqual(app.task, 'convert')
        self.assertEqual(app.pages['planet'].seed.get(), '34')
        app.first_run()
        welcome = self.root.grab_current()
        self.wait(welcome)
        self.assertTrue(welcome.show_again.get())
        welcome.links['model'].invoke()
        self.assertEqual(app.task, 'model')
        self.assertIsNone(self.root.grab_current())
        self.error.assert_not_called()

    def test_tool_failure_recheck_retry_and_unchanged_form(self):
        app = self.app
        app.seed_text.set('24')
        self.probes['bpy'].side_effect = ImportError('missing bpy')
        with patch('studio_ui.Build', side_effect=ValueError("No module named 'bpy'")) as start:
            app.start()
            self.root.update()
            self.assertIn('도구 확인', self.error.call_args.args[1])
            self.assertTrue(app.feedback.check.winfo_ismapped())
            self.assertGreaterEqual(app.feedback.winfo_width(), app.feedback.winfo_reqwidth())
            app.feedback.check.invoke()
            dialog = self.root.grab_current()
            self.wait(dialog)
            self.assertEqual(dialog.selected, 'build')
            self.assertIn('missing bpy', dialog.info.get('1.0', 'end'))
            self.assertEqual(dialog.retry_btn['state'], 'disabled')
            self.assertIn('다시 확인', dialog.info.get('1.0', 'end'))
            dialog.retry_btn.invoke()
            self.assertEqual(start.call_count, 1)
            self.assertIs(self.root.grab_current(), dialog)
            self.assertEqual(dialog.links['convert']['bg'], dialog.tabs['tools']['bg'])
            self.assertIn('준비 완료', dialog.indicators['ships']['text'])
            self.probes['bpy'].side_effect = None
            dialog.recheck.invoke()
            self.wait(dialog)
            self.assertIn('준비 완료', dialog.heading['text'])
            self.assertEqual(dialog.retry_btn['state'], 'normal')
            self.assertEqual(start.call_count, 1)
            dialog.retry_btn.invoke()
            self.assertEqual(start.call_count, 2)
            self.assertEqual(start.call_args.args[0].seed, 24)
            self.assertIsNone(self.root.grab_current())
        app.feedback.recover(app.start, exc=ValueError('크기를 확인하세요.'))
        self.root.update()
        self.assertFalse(app.feedback.check.winfo_ismapped())

    def test_godot_selection_is_validated_and_applied_only_to_this_process(self):
        self.probes['Godot'].side_effect = ValueError('GODOT not found')
        retry = Mock()
        page = self.app.switch('convert')
        job = Mock(action='ships', log=None, elapsed=1)
        page.feedback.recover(retry, job, RuntimeError('error: GODOT not found'))
        page.feedback.check.invoke()
        dialog = self.root.grab_current()
        self.wait(dialog)
        self.assertEqual(dialog.selected, 'ships')
        self.assertIn('Godot', dialog.info.get('1.0', 'end'))
        with patch.dict(os.environ, GODOT='old'), patch('tkinter.filedialog.askopenfilename',
                side_effect=['', 'wrong', 'godot4']), patch.object(tool_checks, '_godot',
                side_effect=[ValueError('version 3'), '4.7']) as version:
            dialog.engine_btn.invoke()
            version.assert_not_called()
            dialog.engine_btn.invoke()
            self.wait(dialog)
            self.assertIn('version 3', dialog.info.get('1.0', 'end'))
            self.assertEqual(dialog.retry_btn['state'], 'disabled')
            self.assertEqual(os.environ['GODOT'], 'old')
            dialog.engine_btn.invoke()
            self.wait(dialog)
            version.assert_called_with('godot4')
            self.assertEqual(os.environ['GODOT'], 'godot4')
            dialog.retry_btn.invoke()
            retry.assert_called_once()
        self.assertNotIn('godot4', (self.app.library.path.parent / 'startup.json').read_text('utf8'))

    def test_missing_versioned_ply2d_opens_slice_checks_from_worker_log(self):
        from pixels import stack
        from studio_jobs import Worker
        with patch.object(stack, 'ROOT', Path.cwd()), self.assertRaises(ValueError) as missing:
            stack.ply2d_package()
        job = Worker()
        job.action, job.phase = 'stack-pack', '슬라이스 제작'
        job.started, job.cancelled, job.group = time.monotonic(), False, None
        job.process = Mock(returncode=2)
        job.log = Path('pixel.log')
        job.log.write_text(f'shipkit: error: pixel stack-pack: {missing.exception}\n', 'utf8')
        with self.assertRaises(RuntimeError) as failed:
            job.result()
        feedback = self.app.switch('convert').feedback
        feedback.recover(Mock(), job, failed.exception)
        self.assertEqual(feedback.check_task, 'stack')
        self.assertIn('도구 확인', self.error.call_args.args[1])
        self.assertIn(stack.INSTALL, job.log.read_text('utf8'))

    def test_close_during_diagnosis_does_not_block_or_affect_next_dialog(self):
        entered, release = threading.Event(), threading.Event()

        def slow():
            entered.set()
            release.wait(5)
            return 'outdated'

        self.probes['bpy'].side_effect = slow
        first = self.app.guide()
        try:
            self.assertTrue(entered.wait(2))
            first.close()
            self.assertTrue(first.stopped.is_set())
            self.probes['bpy'].side_effect = None
            second = self.app.guide()
            self.wait(second)
        finally:
            release.set()
            first.worker.join(2)
        self.root.update()
        self.assertEqual(second.results['bpy'].version, 'test')
        self.assertIs(self.root.grab_current(), second)
        second.close()

    def test_busy_or_existing_dialog_blocks_another_guide(self):
        with patch.object(self.app, 'job', object()):
            self.assertIsNone(self.app.guide())
        dialog = self.app.guide()
        self.wait(dialog)
        self.assertIsNone(self.app.guide())
        self.assertIs(self.root.grab_current(), dialog)
        dialog.close()
