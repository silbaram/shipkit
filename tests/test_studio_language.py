"""Studio language preferences, translated controls and locale-neutral results."""
import ast
from contextlib import chdir
import gc
import json
from pathlib import Path
from string import Formatter
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shipkit'))
import catalog
import studio_i18n as i18n
import studio_start
from studio_ko import MESSAGES, PALETTE_EN
from studio_results import Result


class LanguageTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(i18n.set_language, i18n.language())
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def test_preferences_coexist_with_old_welcome_setting(self):
        self.assertEqual(studio_start.language(self.folder), 'en')
        file = self.folder / 'startup.json'
        self.assertFalse(file.exists())
        file.write_text('{"show_welcome": false}', 'utf8')
        studio_start.remember(self.folder, language='ko')
        self.assertFalse(studio_start.preference(self.folder))
        studio_start.remember(self.folder, True)
        self.assertEqual(json.loads(file.read_text('utf8')), {'language': 'ko', 'show_welcome': True})
        studio_start.remember(self.folder, language='en')
        self.assertEqual(studio_start.language(self.folder), 'en')
        self.assertTrue(studio_start.preference(self.folder))

    def test_bad_preferences_are_preserved(self):
        path = self.folder / 'startup.json'
        for data in ('broken', '{"language":"unknown"}', '{"language":"ko","foreign":1}'):
            path.write_text(data, 'utf8')
            self.assertEqual(studio_start.language(self.folder), 'en')
            with self.assertRaises(FileExistsError):
                studio_start.remember(self.folder, language='ko')
            self.assertEqual(path.read_text('utf8'), data)

    def test_catalog_covers_messages_and_preserves_formatting(self):
        from pixels.spec import CATALOG

        def fields(text):
            return sorted((key, spec, conversion) for _, key, spec, conversion in Formatter().parse(text)
                          if key is not None)

        for key, translated in MESSAGES.items():
            self.assertEqual(fields(key), fields(translated), key)
        for path in (ROOT / 'shipkit').rglob('*.py'):
            if 'from studio_i18n import' not in (source := path.read_text('utf8')):
                continue
            for node in ast.walk(ast.parse(source)):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'tr':
                    if isinstance(node.args[0], ast.Constant):
                        key = node.args[0].value
                        self.assertIn(key, MESSAGES, f'{path}:{node.lineno}')
                        self.assertEqual({int(k) for k, *_ in fields(key)}, set(range(len(node.args)-1)), key)
        self.assertEqual({s['meaning'] for x in CATALOG.values() for s in x['color_slots']}, set(PALETTE_EN))

    def test_history_works_in_both_languages_without_changing_paths(self):
        for variant in ('사선 32방향', 'oblique:32'):
            item = Result('ships', self.folder / '사선.json', '사선', variant=variant)
            for lang, label in [('en', 'Oblique · 32 directions'), ('ko', '사선 32방향')]:
                i18n.set_language(lang)
                self.assertEqual(Result.parse(item.record()).label, label)
                self.assertEqual(item.record()['variant'], variant)
                self.assertEqual(item.name, '사선')

    def test_worker_language_and_error_routing(self):
        from studio_jobs import Worker
        from studio_views.tasks import diagnostic_task, guidance
        i18n.set_language('en')
        job = Worker()
        script = self.folder / 'language.py'
        script.write_text("import os\nprint(os.environ['SHIPKIT_STUDIO_LANG'])", 'utf8')
        job.launch([script], self.folder / 'worker.log', 'Build')
        self.addCleanup(job.cancel)
        job.process.wait(timeout=20)
        job.poll()
        job.result()
        self.assertEqual(job.log.read_text('utf8').strip(), 'en')
        for message, target in [('Godot 4 is required.', 'planet'), ('Godot 4가 필요합니다.', 'planet'),
                                ('bpy is required.', 'build'), ('Install ply2d', 'stack'),
                                ('NumPy and Pillow', 'images')]:
            self.assertEqual(diagnostic_task(ValueError(message)), target)
        self.assertIn('write permissions', guidance(PermissionError()))

    def test_localized_validation_guidance(self):
        from studio_views.tasks import guidance
        i18n.set_language('ko')
        self.assertIn('천체', guidance(ValueError('expected a planet spec object')))
        self.assertIn('입력값', guidance(ValueError('invalid literal for int()')))
        self.assertEqual(guidance(ValueError('숫자를 입력하세요.')), '숫자를 입력하세요.')
        self.assertIn('UTF-8', guidance(UnicodeDecodeError('utf8', b'\xff', 0, 1, 'invalid')))


class LanguageWindowTests(unittest.TestCase):
    def setUp(self):
        gc.collect()  # Release old Tk variables before a welcome worker starts.
        try:
            import tkinter as tk
            import studio_ui
            self.root = tk.Tk()
        except ImportError as exc:
            self.skipTest(str(exc))
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(i18n.set_language, i18n.language())
        self.enterContext(chdir(self.enterContext(tempfile.TemporaryDirectory())))
        self.root.attributes('-alpha', 0)
        self.addCleanup(self.cleanup_window)
        self.app = studio_ui.Studio(self.root)
        self.root.geometry('950x645')
        self.root.update()

    def cleanup_window(self):
        if not self.app.restart:
            self.root.destroy()

    def test_recent_fits_grid_projection_labels_in_both_languages(self):
        from tkinter import font, ttk
        from studio_views.results import ResultPicker
        for language in ('ko', 'en'):
            i18n.set_language(language)
            entries = [Result('ships', Path('ship.json'), 'ship', variant=view + ':32')
                       for view in ('top', 'oblique', 'isometric', 'dimetric')]
            picker = ResultPicker(self.root, entries, None)
            picker.attributes('-alpha', 0)
            self.root.update()
            tree = picker.tree
            face = font.Font(root=self.root, font=ttk.Style(tree).lookup(tree['style'], 'font'))
            for entry in entries:
                self.assertGreaterEqual(tree.column('kind', 'width'), face.measure(entry.label) + 8)
            self.assertLessEqual(picker.winfo_reqwidth(), 950)
            picker.destroy()

    def test_new_user_and_english_controls(self):
        app = self.app
        self.assertEqual(app.make['text'], 'Build ship')
        self.assertEqual(app.role.get(), 'Fighter')
        self.assertEqual(app.language_btn['text'], '한국어')
        for task in app.tabs:
            page = app.switch(task)
            self.root.update()
            for btn in (*app.tabs.values(), app.language_btn, app.guide_btn, app.license_btn):
                self.assertTrue(btn.winfo_ismapped(), btn)
                self.assertGreaterEqual(btn.winfo_width(), btn.winfo_reqwidth(), btn)
            if task == 'convert':
                page.projection.set('Oblique')
                page.change_projection()
                self.assertEqual(page.directions.get(), '32')
                self.assertEqual(page.projections[page.projection.get()], 'oblique')
                self.assertEqual(page.qualities[page.quality.get()], 'standard')
                self.assertEqual(page.convert_btn['text'], 'Convert ship')
                for title, key, count in [('Isometric', 'isometric', '8'), ('2:1 Pixel Isometric', 'dimetric', '12')]:
                    page.projection_box.set(title)
                    page.change_projection()
                    self.assertEqual(page.directions.get(), '32')
                    self.assertEqual(page.projections[page.projection.get()], key)
                    page.directions.set(count)
                page.projection_box.set('Isometric')
                page.change_projection()
                self.assertEqual(page.directions.get(), '8')
            elif task == 'planet':
                self.assertEqual(page.create['text'], 'Build bundle')
        app.switch('model')
        self.assertEqual(app.settings().role, 'fighter')
        with patch('tkinter.messagebox.showerror') as error:
            app.feedback.recover(app.start, exc=ValueError('GODOT executable not found.'))
        self.root.update()
        self.assertIn('Check tools', error.call_args.args[1])
        self.assertGreaterEqual(app.feedback.winfo_width(), app.feedback.winfo_reqwidth())
        self.assertTrue(app.feedback.retry.winfo_ismapped())

    def test_first_run_language_reopens_guide_and_survives_restart(self):
        import tool_checks
        from studio_ui import Studio
        with patch.dict(tool_checks.PROBES, {k: Mock(return_value='ok') for k in tool_checks.PROBES}):
            self.app.first_run()
            guide = self.root.grab_current()
            self.assertEqual(guide.links['model']['text'], 'Open 3D')
            guide.language_btn.invoke()
            self.assertTrue(self.app.restart)
            self.assertEqual(studio_start.language(catalog.STUDIO_DIR), 'ko')
            self.assertTrue(studio_start.should_open(catalog.STUDIO_DIR, False))
            import tkinter as tk
            self.root = tk.Tk()
            self.root.attributes('-alpha', 0)
            self.app = Studio(self.root)
            self.assertEqual(self.app.make['text'], '한 척 만들기')
            self.assertEqual(self.app.role.get(), '전투기')
            self.assertEqual(self.app.switch('convert').projection.get(), '상면')
            page = self.app.switch('convert')
            self.assertEqual(page.projections['아이소메트릭'], 'isometric')
            self.assertEqual(page.projections['2:1 픽셀 아이소메트릭'], 'dimetric')
            with patch('tkinter.messagebox.askyesno', return_value=True):
                self.app.language_btn.invoke()
            self.assertTrue(self.app.restart)
            self.assertEqual(studio_start.language(catalog.STUDIO_DIR), 'en')

    def test_switch_language_saves_changed_guide_checkbox_together(self):
        import tool_checks
        folder = catalog.STUDIO_DIR
        studio_start.remember(folder, True, language='en')
        with patch.dict(tool_checks.PROBES, {k: Mock(return_value='ok') for k in tool_checks.PROBES}):
            self.app.first_run()
            guide = self.root.grab_current()
            guide.toggle.invoke()
            with patch('studio_start.write_json_atomic', side_effect=PermissionError), \
                    patch('tkinter.messagebox.showerror') as show:
                guide.language_btn.invoke()
                show.assert_called_once()
            self.assertFalse(self.app.restart)
            self.assertFalse(guide.show_again.get())
            self.assertTrue(studio_start.preference(folder))
            self.assertEqual(studio_start.language(folder), 'en')
            guide.language_btn.invoke()
            self.assertTrue(self.app.restart)
            self.assertFalse(studio_start.should_open(folder, False))
            self.assertEqual(studio_start.language(folder), 'ko')

    def test_manual_guide_enable_then_switch(self):
        import tool_checks
        studio_start.remember(catalog.STUDIO_DIR, False)
        with patch.dict(tool_checks.PROBES, {k: Mock(return_value='ok') for k in tool_checks.PROBES}), \
                patch('tkinter.messagebox.askyesno', return_value=True):
            guide = self.app.guide()
            guide.toggle.invoke()
            guide.language_btn.invoke()
            self.assertTrue(self.app.restart)
            self.assertTrue(studio_start.should_open(catalog.STUDIO_DIR, True))
            self.assertEqual(studio_start.language(catalog.STUDIO_DIR), 'ko')

    def test_planet_json_error_has_localized_location(self):
        path = Path('invalid.json')
        path.write_text('{\n  ?}', 'utf8')
        panel = self.app.switch('planet')
        for lang, location in [('ko', '2행 3열'), ('en', 'line 2, column 3')]:
            i18n.set_language(lang)
            with patch('tkinter.filedialog.askopenfilename', return_value=str(path)), \
                    patch('tkinter.messagebox.showerror') as error:
                panel.load()
                error.assert_called_once()
                message = error.call_args.args[1]
                self.assertIn(location, message)
                self.assertNotIn('Expecting property name', message)

    def test_cancel_and_failed_save_keep_current_work(self):
        app = self.app
        app.seed_text.set('123')
        with patch('tkinter.messagebox.askyesno', return_value=False):
            app.language_btn.invoke()
        self.assertFalse(app.restart)
        with patch('tkinter.messagebox.askyesno', return_value=True), \
                patch('studio_start.write_json_atomic', side_effect=PermissionError), \
                patch('tkinter.messagebox.showerror') as show:
            app.language_btn.invoke()
            show.assert_called_once()
        self.assertFalse(app.restart)
        self.assertEqual(app.settings().seed, 123)
        self.assertEqual(i18n.language(), 'en')
