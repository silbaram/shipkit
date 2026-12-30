"""Studio tests. The window tests run only when Tk has a display."""
import contextlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shipkit'))
import catalog
import studio
import studio_compare as compare
from profiles import FACTIONS, ROLES


class StudioChoices(unittest.TestCase):
    def test_navigation_and_scale(self):
        self.assertEqual(studio.next_seed(0, -1), 0)
        self.assertEqual(studio.next_seed(108, 1), 109)
        with patch.object(studio.secrets, 'randbelow', return_value=42):
            self.assertNotEqual(studio.next_seed(42, None), 42)
        # The wider ship's frame is set by its wingspan, even when its length is shorter.
        rows = [{'size_m': [6, 12, 2]}, {'size_m': [8, 3, 1]}]
        self.assertEqual(compare.frame_sizes(rows, 300, False), [300, 300])
        self.assertEqual(compare.frame_sizes(rows, 300, True), [300, 200])

    def test_actual_scale_uses_each_views_frame_with_legacy_fallback(self):
        rows = [{'size_m': [10, 7, 3]}, {'size_m': [10, 7, 3]}]
        self.assertEqual(compare.frame_sizes(rows, 300, True, [15, 12]), [300, 240])
        self.assertEqual(compare.frame_sizes(rows, 300, False, [15, 12]), [300, 300])
        self.assertEqual(compare.frame_sizes(rows, 300, True, [15, None]), [300, 230])

    def test_same_station_retains_all_parts_and_parameter_changes(self):
        arm = {'at': 'R0', 'use': 'arm'}
        gun = {'at': 'R0', 'use': 'gun', 'length': 1}
        spec = {'parts': [arm, gun]}
        self.assertFalse(compare.changes(spec, {'parts': [gun, arm]}))
        changed = compare.changes(spec, {'parts': [arm, dict(gun, length=2)]})
        self.assertIn('세부 설정', compare.change_text(changed))
        moved = compare.changes(spec, {'parts': [arm, dict(gun, at='F1')]})
        self.assertEqual(set(moved), {'R0', 'F1'})
        self.assertIn('gun', compare.change_text(moved))
        self.assertEqual(compare.weapons({'weapons': [{'type': 'laser'}] * 2}), '레이저 ×2')

    def test_size_comparison_uses_finished_bounds_even_with_identical_equipment(self):
        text = compare.dimensions({'size_m': [7.4, 7.91, 2]}, {'size_m': [7.4, 6.53, 2.15]})
        self.assertIn('7.40 → 7.40 m    (동일)', text)
        self.assertIn('-1.38 m', text)
        self.assertIn('+0.15 m', text)

    def test_all_choices_come_from_the_recipes(self):
        self.assertEqual(set(studio.role_names()), set(ROLES))
        count = 0
        for role in studio.role_names():
            self.assertIn(role, studio.ROLE_TEXT)
            recipe = catalog.recipe(role)
            self.assertEqual(studio.looks(recipe), tuple(FACTIONS))
            for look in studio.looks(recipe):
                self.assertIn(look, studio.FACTION_TEXT)
                options = studio.variants(recipe, look)
                self.assertEqual(options, (None, *catalog.family_for(role, look, 'all')['variants']))
                for variant in options:
                    self.assertIn(variant, studio.VARIANT_TEXT)
                    d = studio.Design(role, look, variant, 2)
                    self.assertEqual(d.filename(), role + '_03.glb')
                    self.assertIn(FACTIONS[look], d.args())
                    self.assertEqual('--variant' in d.args(), variant is not None)
                    count += variant is not None
        self.assertEqual(count, 108)
        self.assertEqual(studio.variants({}, 'regular'), (None,))

    def test_one_ship_only_and_invalid_seed(self):
        for bad in ('', ' ', '1.5', '-1', 'a'):
            with self.assertRaises(ValueError): studio.parse_seed(bad)
        self.assertEqual(studio.parse_seed(' 000 '), 0)
        for design in (studio.Design(variant='all'), studio.Design(profile='both'),
                       studio.Design(role='fighter,miner'), studio.Design(variant='survey')):
            with self.assertRaises(ValueError): design.filename()

    def test_no_tk_shows_equivalent_command_and_cli_does_not_import_ui(self):
        source = ("import runpy,sys; sys.modules['tkinter']=None; "
                  "sys.argv=sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')")
        def run(*args):
            return subprocess.run([sys.executable, '-X', 'utf8', '-c', source, str(studio.CLI), *args],
                                  capture_output=True, encoding='utf-8', timeout=15)
        self.assertEqual(run('build', '--help').returncode, 0)
        p = run('studio')
        self.assertEqual(p.returncode, 1)
        self.assertIn('Tkinter', p.stderr)
        self.assertIn('python shipkit.py ' + ' '.join(studio.Design().args()), p.stderr)
        self.assertNotIn('Traceback', p.stderr)


class StudioWindow(unittest.TestCase):
    def setUp(self):
        try:
            import tkinter as tk
            import studio_ui
        except ImportError as exc:
            self.skipTest(str(exc))
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.enterContext(contextlib.chdir(self.enterContext(tempfile.TemporaryDirectory())))
        self.dialog = self.enterContext(patch.object(studio_ui.messagebox, 'showerror'))
        with patch('studio_start.language', return_value='ko'):
            self.app = studio_ui.Studio(self.root)
        self.root.update()
        self.addCleanup(self.stop_child)

    def stop_child(self):
        if self.app.job:
            self.app.job.cancel()
            self.app.job.process.wait(timeout=10)

    def choose(self, widget, index):
        widget.current(index)
        widget.event_generate('<<ComboboxSelected>>')
        self.root.update()

    def finish(self):
        deadline = time.monotonic() + 90
        while self.app.job:
            self.assertLess(time.monotonic(), deadline, 'studio build timed out')
            self.root.update()
            time.sleep(.02)

    def test_missing_or_broken_system_presets_keep_model_and_allow_retry(self):
        app = self.app
        app.seed_text.set('17')
        children = app.workspace.winfo_children()
        with patch('studio_views.system.PROJECT', Path.cwd()):
            for missing in (True, False):
                if not missing:
                    source = Path('examples/system/sun.json')
                    source.parent.mkdir(parents=True)
                    source.write_text('invalid', encoding='utf8')
                app.tabs['system'].invoke()
                self.assertEqual(app.task, 'model')
                self.assertEqual(app.settings().seed, 17)
                self.assertNotIn('system', app.pages)
                self.assertEqual(app.workspace.winfo_children(), children)
                self.dialog.assert_called_once()
                self.dialog.reset_mock()
        app.tabs['system'].invoke()
        self.assertEqual(app.task, 'system')
        self.dialog.assert_not_called()

    def test_planet_panel_preserves_settings_and_resets_type_specific_fields(self):
        window = self.app.switch('planet')
        window.set_spec({'type': 'Islands', 'pixels': [96], 'export': {'margin': 0}})
        self.assertEqual(window.settings()['pixels'], [96])
        self.assertEqual(window.settings(live=True)['pixels'], 96)
        self.assertEqual(window.settings()['export']['margin'], 0)
        window.set_spec({'type': 'Terran Wet', 'seed': 21, 'pixels': [48, 96],
                         'extra': {'Cloud': {'cloud_cover': .4}}, 'normal_map': True})
        self.assertEqual(window.settings()['pixels'], [48, 96])
        self.assertEqual(window.settings()['extra']['Cloud']['cloud_cover'], .4)
        window.kind.set('Star')
        window.refresh()
        self.assertNotIn('extra', window.settings())
        self.assertFalse(window.settings()['normal_map'])
        self.assertTrue(window.normal_btn.instate(['disabled']))
        window.sizes.set('4096')
        self.assertEqual(window.settings(live=True)['pixels'], 4096)
        with self.assertRaises(ValueError):
            window.settings()

    def test_planet_palette_is_typed_and_cancel_is_non_destructive(self):
        from pixels import spec
        panel = self.app.switch('planet')
        for kind, catalog in spec.CATALOG.items():
            panel.kind.set(kind)
            panel.refresh()
            self.assertTrue({'colors', 'layers', 'extra'}.isdisjoint(panel.settings()))
            self.assertEqual(panel.normal_btn.instate(['disabled']), kind in spec.NO_NORMALS)
            editor = panel.palette()
            self.assertEqual([var.get() for var in editor.colors], catalog['default_colors'])
            editor.colors[0].set('invalid')
            editor.apply()
            self.assertNotIn('colors', panel.settings())
            editor.colors[0].set('abcdef')
            layer = catalog['layers'][0]
            editor.layers[layer].set(False)
            editor.apply()
            data = panel.settings()
            self.assertEqual(data['colors'][0], '#abcdef')
            self.assertFalse(data['layers'][layer])
            editor = panel.palette()
            editor.reset()
            editor.destroy()
            self.assertEqual(panel.settings(), data)

    def test_planet_live_and_sheet_drafts_do_not_validate_hidden_fields(self):
        panel = self.app.switch('planet')
        panel.set_spec(dict(type='Gas giant 2', pixels=[32, 64], normal_map=True,
                            export=dict(frames=9, columns=4, fps=7.5)))
        original = panel.settings()
        panel.frames.set('')
        panel.mode.set('backdrop')
        panel.switch_mode()
        panel.diameter.set('4096')
        panel.turn.set('0')
        data = panel.settings()
        self.assertEqual(data['turn_seconds'], 0)
        self.assertEqual(data['pixels'], 4096)
        self.assertNotIn('export', data)
        self.assertNotIn('normal_map', data)
        panel.set_spec(data, applied=True)
        self.assertEqual(panel.frames.get(), '')
        panel.turn.set('nan')
        with self.assertRaises(ValueError):
            panel.settings()
        panel.mode.set('bundle')
        panel.switch_mode()
        panel.frames.set('9')
        self.assertEqual(panel.settings(), original)
        panel.set_spec(dict(data, pixels=64))
        self.assertEqual(panel.mode.get(), 'backdrop')
        self.assertEqual(panel.settings()['turn_seconds'], 0)

    def test_planet_editor_only_applies_an_explicit_valid_result(self):
        panel = self.app.switch('planet')
        panel.folder = Path.cwd()
        previous = panel.result = panel.folder / 'previous'
        panel.set_spec(dict(type='Gas giant 2', pixels=[32, 64], seed=21,
                            export=dict(frames=9, columns=4, fps=7.5)))
        before = panel.settings()
        after = dict(before, seed=28, colors=['#aabbcc'] * 6, layers={'Ring': False})
        with patch.object(panel, 'after'), patch('subprocess.Popen') as process:
            process.return_value.poll.return_value = process.return_value.returncode = 0
            for result in (None, dict(after, colors=[]), after):
                panel.start('editor')
                folder = panel.job.folder
                if result is None:
                    (folder / 'planet.spec.json').write_text(json.dumps(after), 'utf8')
                else:
                    (folder / 'studio-apply.json').write_text(json.dumps(result), 'utf8')
                panel.poll()
                self.assertEqual(panel.settings(), after if result is after else before)
                self.assertEqual(panel.result, previous)
        self.dialog.assert_called_once()

    def test_planet_player_uses_cell_size_and_skips_empty_cells(self):
        import tkinter as tk
        from pixels.render import sheet_info
        self.root.attributes('-alpha', 0)
        self.root.geometry('950x645')
        self.root.deiconify()
        panel = self.app.switch('planet')
        player = panel.player
        self.root.update()
        path = Path('planet.json')
        meta = sheet_info(dict(type='Gas giant 2', export=dict(frames=5, columns=3, fps=7.5)),
                          [(32, 'small.png'), (64, 'big.png')])
        for item in meta['sizes']:
            cell = item['cell']
            png = tk.PhotoImage(master=self.root, width=cell * 3, height=cell * 2)
            for i in range(5):
                x, y = (i % 3) * cell, (i // 3) * cell
                png.put(f"#{item['pixels']:02x}{i:02x}ff", to=(x, y, x + cell, y + cell))
            png.write(item['image'], format='png')
        path.write_text(json.dumps(meta), 'utf8')
        player.load(path)
        self.root.update()
        self.assertEqual(player.pixels, 64)
        self.assertIn('7.5 FPS', player.info['text'])
        for index, pixels in enumerate((32, 64)):
            self.choose(player.size, index)
            for i in range(5):
                self.assertEqual(player.frame.get(0, 0), (pixels, i, 255))
                player.next.invoke()
            self.assertEqual(player.index, 0)
        player.prev.invoke()
        self.assertEqual(player.index, 4)
        player.play.invoke()
        deadline = time.monotonic() + 3
        while player.index == 4:
            self.assertLess(time.monotonic(), deadline)
            self.root.update()
            time.sleep(.01)
        player.play.invoke()
        self.assertIsNone(player.timer)
        player.play.invoke()
        self.app.switch('model')
        self.root.update()
        self.assertIsNone(player.timer)
        previous = player.image
        for name in ('../bad.png', 'big.png'):
            meta['sizes'][0]['image'] = name
            path.write_text(json.dumps(meta), 'utf8')
            with self.assertRaises(ValueError):
                player.load(path)
            self.assertIs(player.image, previous)

    def test_planet_export_requires_a_choice_after_edits_and_cancellation(self):
        from studio_results import History
        app = self.app
        page = app.switch('planet')
        page.folder = Path.cwd()
        page.set_spec(dict(type='Terran Wet', seed=1234, pixels=256, turn_seconds=120))
        with patch.object(page, 'after'), patch('subprocess.Popen') as process:
            process.return_value.poll.return_value = process.return_value.returncode = 0
            page.create.invoke()
            (page.job.folder / 'planet.tscn').touch()
            page.poll()
            saved = page.item
            self.assertEqual(saved.seed, 1234)
            self.assertEqual(page.export_btn['state'], 'normal')
            self.assertIn('256 px', page.caption['text'])
            self.assertIn('120초', page.caption['text'])
            page.seed.set('1235')
            self.assertIn('다시 만들기', page.create['text'])
            self.assertIn('입력 1235', page.caption['text'])
            self.assertIn('마지막 결과 1234', page.caption['text'])
            app.switch('convert')
            self.assertIs(app.switch('planet'), page)
            self.assertEqual(process.call_count, 1)
            page.create.invoke()
            page.cancel()
            page.poll()
        self.assertEqual(History(app.library.path).entries, [saved])
        self.assertIs(page.item, saved)
        self.assertEqual(page.export_btn['state'], 'disabled')
        with patch('studio_views.pixel.export_game') as export:
            page.export()
            export.assert_not_called()
            page.previous_btn.invoke()
            self.assertEqual(page.seed.get(), '1235')
            self.assertIn('선택됨', page.caption['text'])
            page.export_btn.invoke()
            export.assert_called_once_with(page)
            self.assertEqual(page.item.seed, 1234)
        page.turn.set('0')
        self.assertEqual(page.export_btn['state'], 'disabled')
        page.turn.set('120.00')
        page.seed.set('1234')
        self.assertEqual(page.export_btn['state'], 'normal')
        page.frames.set('')
        self.assertEqual(page.export_btn['state'], 'normal')  # Hidden sheet fields are unrelated.
        palette = page.palette()
        palette.layers['Cloud'].set(False)
        palette.apply()
        self.assertEqual(page.export_btn['state'], 'disabled')
        self.dialog.assert_not_called()

    def test_live_game_uses_selected_scene_and_preserves_draft_on_retry(self):
        from pixels.scenes import backdrop
        source = Path('earth.spec.json')
        source.write_text('{"type":"Terran Wet","pixels":96,"seed":32}', 'utf8')
        folder = Path('작업 결과')
        with patch("builtins.print"):
            backdrop(source, folder, 'Earth', turn=-120)
        scene = (folder / 'Earth.tscn').absolute()
        with patch('subprocess.Popen') as launch:
            self.assertTrue(self.app.restore_result(scene))
            page = self.app.pages['planet']
            self.assertIn('임시 실행', page.preview.itemcget('all', 'text'))
            self.assertIn('역회전', page.caption['text'])
            self.assertEqual(page.play_btn['state'], 'normal')
            launch.assert_not_called()
        item = page.item
        page.seed.set('33')
        self.assertEqual(page.play_btn['state'], 'disabled')
        page.previous_btn.invoke()
        with patch('studio_views.pixel.godot', side_effect=ValueError('Godot 4')), \
                patch('tkinter.filedialog.askopenfilename', side_effect=['', sys.executable]), \
                patch('studio_game.GamePreview') as preview, patch.object(page, 'after'):
            page.play_btn.invoke()
            preview.assert_not_called()
            job = preview.return_value
            job.poll.return_value = 1
            job.cancelled = False
            job.result.side_effect = [RuntimeError('Godot 실행 오류'), None]
            page.play_btn.invoke()
            self.assertEqual(preview.call_args.args[:2], (scene, sys.executable))
            self.assertEqual(page.play_btn['state'], 'disabled')
            page.poll()
            self.dialog.assert_called_once()
            self.assertIs(page.item, item)
            page.feedback.retry.invoke()
            self.assertEqual(preview.call_count, 2)
            page.poll()
        self.assertEqual(page.seed.get(), '33')
        self.assertIs(page.item, item)
        self.assertEqual(self.app.library.entries, [item])
        self.assertEqual(page.play_btn['state'], 'normal')

    def test_planet_panel_keeps_last_success_on_error_or_unsaved_editor_exit(self):
        window = self.app.switch('planet')
        window.folder = Path.cwd()
        window.result = Path.cwd() / 'previous'
        previous = window.result
        window.preview.create_text(20, 20, text='previous')
        preview = window.preview.find_all()
        with patch.object(window, 'after'), patch('subprocess.Popen') as process:
            for action, code in [('bundle', 1), ('bundle', 0), ('editor', 0)]:
                job = process.return_value
                job.poll.return_value = job.returncode = code
                window.start(action)
                self.assertEqual(window.result, previous)
                self.app.switch('model')
                self.assertEqual(self.app.task, 'planet')
                if action == 'bundle' and not code:
                    (window.job.folder / 'planet.json').write_bytes(b'{"sizes":[]}')
                window.poll()
                self.assertIsNone(window.job)
                self.assertEqual(window.result, previous)
                self.assertEqual(window.preview.find_all(), preview)
        self.assertEqual(self.dialog.call_count, 2)
        self.app.tabs['model'].invoke()
        self.assertEqual(self.app.task, 'model')

    def test_switch_preserves_draft_selection_pin_and_external_override(self):
        app = self.app
        app.make.invoke()
        app.switch('planet')
        self.assertEqual(app.task, 'model')
        self.finish()
        app.pin_btn.invoke()
        first = app.last
        app.steps[1].invoke()
        self.finish()
        second = app.last
        app.seed_text.set('2')
        self.assertIn('설정 변경됨', app.status['text'])
        self.assertTrue(app.restore.winfo_manager())
        with patch('subprocess.Popen') as process:
            planet = app.switch('planet')
            planet.seed.set('21')
            planet.sizes.set('48, ')
            ships = app.switch('convert')
            self.assertEqual(ships.model, second.model)
            self.assertEqual(ships.filename.get(), second.model.name)
            self.assertIn(second.spec['marks']['number'], ships.source['text'])
            self.assertIn(studio.FACTION_TEXT[second.design.look][0], ships.source['text'])
            for i, key in enumerate(('pinned', 'selected', 'draft')):
                self.assertIn(f'씨앗 {i}', ships.context[key]['text'])
            self.assertIn('미생성', ships.context['draft']['text'])
            self.assertIs(app.switch('planet'), planet)
            self.assertEqual((planet.seed.get(), planet.sizes.get()), ('21', '48, '))
            app.switch('model')
            self.assertIs(app.pinned, first)
            self.assertIs(app.last, second)
            self.assertEqual(app.seed.get(), '2')
            app.switch('convert')
            external = Path.cwd() / 'other.glb'
            with patch('tkinter.filedialog.askopenfilename', return_value=str(external)):
                ships.choose_btn.invoke()
            self.assertEqual(ships.filename.get(), 'other.glb')
            ships.directions.set('7')
            app.switch('model')
            app.swap_btn.invoke()
            self.assertIs(app.switch('convert'), ships)
            self.assertEqual(ships.directions.get(), '7')
            self.assertEqual(ships.model, external)
            app.switch('model')
            app.convert_btn.invoke()
            self.assertEqual(app.task, 'convert')
            self.assertEqual(ships.model, first.model)
            self.assertEqual(ships.directions.get(), '7')
            self.assertIs(app.pinned, second)
            self.root.update()
            process.assert_not_called()
        self.dialog.assert_not_called()

    def test_switch_with_no_model_and_incomplete_input(self):
        app = self.app
        app.seed_text.set('')
        with patch('subprocess.Popen') as process:
            ships = app.switch('convert')
            self.assertIsNone(ships.model)
            self.assertEqual(ships.convert_btn['state'], 'disabled')
            self.assertEqual(ships.use_btn['state'], 'disabled')
            with patch('tkinter.filedialog.askopenfilename', return_value='missing.glb'):
                ships.choose_btn.invoke()
            self.assertEqual(ships.convert_btn['state'], 'normal')
            ships.convert_btn.invoke()
            self.dialog.assert_called_once()
            self.assertIsNone(ships.job)
            self.assertIsNone(ships.result)
            app.switch('planet')
            app.switch('model')
            self.assertEqual(app.seed.get(), '')
            process.assert_not_called()

    def make_sheet(self, folder, name, directions, cell=16):
        import tkinter as tk
        columns = min(8, directions)
        rows = -(-directions // columns)
        meta = dict(cell=cell, directions=directions, columns=columns, rows=rows,
                    metres_per_pixel=.3, sockets_px={'socket_cannon_0': [4, 0], 'socket_engine_0': [-4, 0]})
        for channel, key in enumerate(('image', 'normal_map', 'glow_map')):
            image = tk.PhotoImage(master=self.root, width=columns*cell, height=rows*cell)
            for i in range(directions):
                x, y = i % columns * cell, i // columns * cell
                image.put(f'#{channel+1:02x}{i+1:02x}10', to=(x, y, x+cell, y+cell))
            meta[key] = f'{name}_{key}.png'
            image.write(str(folder / meta[key]), format='png')
        path = folder / f'{name}.json'
        path.write_text(json.dumps(meta), encoding='utf8')
        (folder / f'{name}.tscn').touch()
        return path

    def test_external_ship_result_stays_with_its_source_after_switch_and_failure(self):
        app = self.app
        ships = app.switch('convert')
        ships.folder = Path.cwd()
        first, second = Path('first.glb'), Path('second.glb')
        first.touch()
        second.touch()
        with patch('tkinter.filedialog.askopenfilename', side_effect=[str(first), str(second)]), \
                patch.object(ships, 'after'), patch('subprocess.Popen') as process:
            ships.choose_btn.invoke()
            ships.convert_btn.invoke()
            self.assertIn(first, process.call_args.args[0])
            folder = ships.job.folder
            self.make_sheet(folder, 'first', 1)
            process.return_value.poll.return_value = process.return_value.returncode = 0
            ships.poll()
            self.assertEqual(ships.result, folder)
            preview = ships.preview.image
            self.assertIsNone(app.switch('planet').result)
            app.switch('convert')
            ships.choose_btn.invoke()
            self.assertIn('이전 결과', ships.caption['text'])
            ships.convert_btn.invoke()
            self.assertIn(second, process.call_args.args[0])
            process.return_value.poll.return_value = process.return_value.returncode = 1
            ships.poll()
            self.dialog.assert_called_once()
            self.assertIs(ships.preview.image, preview)
            self.assertEqual(ships.result, folder)
            self.assertIn(first.name, ships.caption['text'])
            self.assertEqual(ships.filename.get(), second.name)
            self.assertEqual(ships.export_btn['state'], 'disabled')
            ships.previous_btn.invoke()
            self.assertEqual(ships.export_btn['state'], 'normal')
            ships.mpp.set('0.15')
            self.assertEqual(ships.export_btn['state'], 'disabled')
            self.assertEqual(ships.convert_btn['text'], '다시 변환')

    def test_relocating_pinned_model_updates_preview_and_replaces_just_one_record(self):
        from studio_results import Result
        app = self.app
        app.make.invoke()
        self.finish()
        app.pin_btn.invoke()
        old = Result.ship(app.last)
        # Replacing a recent result must not evict an unrelated item at capacity.
        app.library.LIMIT = 2
        other = Result('bundle', Path.cwd() / 'planet.json', 'Star', 7)
        app.library.remember(other)
        app.library.remember(old)
        moved = Path.cwd() / '옮긴 위치' / old.folder.parent.name
        moved.parent.mkdir()
        old.folder.parent.rename(moved)
        new_path = moved / old.folder.name / 'fleet.json'
        with patch('subprocess.Popen') as render:
            self.assertTrue(app.restore_result(new_path, old))
            self.assertIs(app.pinned, app.last)
            self.assertFalse(app.pair())
            self.assertIsNotNone(app.photo)
            self.assertEqual(app.library.entries, [Result.ship(app.last), other])
            self.assertEqual([ship.folder for ship in app.history], [new_path.parent])
            render.assert_not_called()
        self.dialog.assert_not_called()

    def test_reopen_sheet_after_restart_without_glb_then_reconnect(self):
        from studio_results import History, Result
        output = Path.cwd() / '함선 시트'
        output.mkdir()
        path = self.make_sheet(output, 'fighter', 10)
        source = Path.cwd() / 'fighter.glb'
        record = Result('ships', path, 'fighter', source=source)
        self.app.library.remember(record)
        self.app.library = History(self.app.library.path)
        with patch('subprocess.Popen') as process:
            picker = self.app.recent_dialog()
            picker.open()
            self.assertFalse(picker.winfo_exists())
            panel = self.app.pages['convert']
            self.assertTrue(panel.detached)
            self.assertEqual(panel.convert_btn['state'], 'disabled')
            self.assertEqual(panel.directions.get(), '10')
            panel.preview.next.invoke()
            self.assertEqual(panel.preview.index, 1)
            original = panel.preview.image
            moved = Path.cwd() / '옮긴 모델' / source.name
            moved.parent.mkdir()
            import struct
            nodes = [dict(name='socket_cannon_0', translation=[1.2, 0, 0]),
                     dict(name='socket_engine_0', translation=[-1.2, 0, 0])]
            gltf = json.dumps(dict(nodes=nodes, scenes=[dict(nodes=[0, 1])])).encode()
            gltf += b' ' * (-len(gltf) % 4)
            moved.write_bytes(struct.pack('<4sIII4s', b'glTF', 2, 28+len(gltf), len(gltf), b'JSON') +
                              gltf + struct.pack('<I4s', 0, b'BIN\0'))
            with patch('tkinter.filedialog.askopenfilename', return_value=str(moved)):
                panel.link_btn.invoke()
            self.assertEqual(panel.model, moved)
            self.assertEqual(panel.convert_btn['state'], 'normal')
            self.assertIs(panel.preview.image, original)
            self.assertEqual(History(self.app.library.path).entries[0].source, moved)
            relocated = output.rename(Path.cwd() / '다른 폴더')
            old = panel.item
            self.assertTrue(self.app.restore_result(relocated / path.name, old))
            self.assertEqual(panel.model, moved)
            self.assertEqual(panel.result, relocated)
            self.assertEqual(len(self.app.library.entries), 1)
            self.assertEqual(History(self.app.library.path).entries, [panel.item])
            self.assertTrue(self.app.restore_result(relocated / 'fighter.tscn'))
            self.assertEqual(panel.model, moved)
            process.assert_not_called()
        self.dialog.assert_not_called()

    def test_reopen_planet_with_or_without_source_and_protect_sheet(self):
        import tkinter as tk
        from pixels.render import sheet_info
        folder = Path.cwd() / '다중 크기'
        folder.mkdir()
        source = folder / 'source.spec.json'
        settings = dict(type='Terran Wet', pixels=[64, 32], seed=1021, extended_seed=True, layers={'Cloud': False},
                        export=dict(frames=3, columns=2, fps=7.5))
        source.write_text(json.dumps(settings), 'utf8')
        meta = sheet_info(settings, [(32, 'small.png'), (64, 'large.png')])
        path = folder / 'planet.json'
        path.write_text(json.dumps(meta), 'utf8')
        for size in meta['sizes']:
            cell = size['cell']
            image = tk.PhotoImage(master=self.root, width=cell*2, height=cell*2)
            image.write(str(folder / size['image']), format='png')
        with patch('subprocess.Popen') as process:
            self.assertTrue(self.app.restore_result(path))
            page = self.app.pages['planet']
            self.assertEqual(page.settings()['layers'], {'Cloud': False})
            self.assertEqual(page.settings()['pixels'], [64, 32])
            self.assertEqual(page.export_btn['state'], 'disabled')
            source.unlink()
            self.assertTrue(self.app.restore_result(path))
            self.assertNotIn('layers', page.settings())
            self.assertIs(page.settings()['extended_seed'], True)
            self.assertIn('기본값', page.status['text'])
            self.assertEqual(page.settings()['export'], settings['export'])
            self.assertEqual(page.player.sheet.frames, 3)
            page.seed.set('52')
            draft = page.settings()
            with patch('tkinter.filedialog.askopenfilename', return_value=str(path)):
                page.load()
            self.dialog.assert_called_once()
            self.assertIn('최근 작업', self.dialog.call_args.args[1])
            self.assertEqual(page.settings(), draft)
            self.dialog.reset_mock()
            with patch('tkinter.filedialog.asksaveasfilename', return_value=str(path)):
                page.save()
            self.dialog.assert_called_once()
            self.assertEqual(json.loads(path.read_text('utf8')), meta)
            old = page.player.image
            (folder / 'small.png').unlink()
            with self.assertRaises(FileNotFoundError):
                self.app.restore_result(path)
            self.assertIs(page.player.image, old)
            process.assert_not_called()

    def test_planet_settings_write_failure_keeps_original_and_removes_temporary_file(self):
        page = self.app.switch('planet')
        target = Path.cwd() / 'planet.spec.json'
        target.write_text('{"type":"Islands"}', 'utf8')
        before = set(target.parent.iterdir())

        def interrupted(data, stream, **kwargs):
            stream.write('{"type":')
            raise OSError('interrupted write')

        with patch('tkinter.filedialog.asksaveasfilename', return_value=str(target)), \
                patch('studio_files.json.dump', side_effect=interrupted):
            page.save()
        self.dialog.assert_called_once()
        self.assertEqual(target.read_text('utf8'), '{"type":"Islands"}')
        self.assertEqual(set(target.parent.iterdir()), before)

    def test_ship_player_uses_the_drawn_cell_for_layers_and_sockets(self):
        app = self.app
        view = app.switch('convert').preview
        self.root.attributes('-alpha', 0)
        self.root.geometry('950x645')
        self.root.deiconify()
        self.root.update()
        with patch('subprocess.Popen') as process:
            for count in (16, 1, 10):
                view.load(self.make_sheet(Path.cwd(), 'ship', count))
                self.assertEqual(view.index, 0)
                self.assertEqual(view.play['state'], 'disabled' if count == 1 else 'normal')
                view.zoom.set('1×')
                view.reset_pan()
                view.socket_btn.invoke()
                for i in range(count):
                    self.assertEqual(view.index, i)
                    for channel, button in enumerate(view.layers.values()):
                        button.invoke()
                        self.assertEqual(view.frame.width(), 16)
                        self.assertEqual(view.frame.get(0, 0), (channel + 1, i + 1, 16))
                        _, x, y = view.markers[0]
                        if i in (0, 4) and count == 16:
                            center = view.canvas.winfo_width() // 2, view.canvas.winfo_height() // 2
                            self.assertAlmostEqual(x - center[0], 4 if i == 0 else 0)
                            self.assertAlmostEqual(y - center[1], 0 if i == 0 else 4)
                    view.next.invoke()
                self.assertEqual(view.index, 0)
                view.prev.invoke()
                self.assertEqual(view.index, count - 1)
                view.zoom.set('4×')
                view.reset_pan()
                self.assertEqual(view.frame.width(), 64)
            view.play.invoke()
            deadline = time.monotonic() + 3
            while view.index == 9:
                self.assertLess(time.monotonic(), deadline)
                self.root.update()
                time.sleep(.01)
            self.assertIsNotNone(view.timer)
            app.switch('planet')
            self.root.update()
            self.assertIsNone(view.timer)
            process.assert_not_called()
        self.dialog.assert_not_called()

    def test_oblique_sockets_and_preview_keep_the_visible_frame(self):
        panel = self.app.switch('convert')
        panel.folder = Path.cwd()
        model = Path.cwd() / 'ship.glb'
        model.touch()
        panel.external = model
        panel.projection.set('사선')
        panel.change_projection()
        self.assertEqual(panel.directions.get(), '32')
        panel.directions.set('48')
        panel.projection.set('상면')
        panel.change_projection()
        self.assertEqual(panel.directions.get(), '16')
        panel.projection.set('사선')
        panel.change_projection()
        self.assertEqual(panel.directions.get(), '48')
        panel.directions.set('32')
        with patch.object(panel, 'after'), patch('subprocess.Popen') as process:
            process.return_value.poll.return_value = process.return_value.returncode = 0
            panel.start('ships')
            self.assertIn('oblique', process.call_args.args[0])
            path = self.make_sheet(panel.job.folder, 'ship', 32)
            meta = json.loads(path.read_text('utf8'))
            frames = [meta['sockets_px']] + [{'socket_cannon_0': [i / 10, -1], 'socket_engine_0': [0, i / 10]}
                                            for i in range(1, 32)]
            meta.update(projection='oblique', squash=.68, sockets_by_frame_px=frames)
            path.write_text(json.dumps(meta), 'utf8')
            panel.poll()
            panel.preview.step(-1)
            self.assertEqual(panel.preview.sheet.turned_sockets(-1)['socket_cannon_0'], (3.1, -1))
            item = panel.item
            panel.mpp.set('0.03')
            panel.quality.set('고품질')
            with patch('pixels.jobs.ROOT', Path.cwd()):
                panel.stack_btn.invoke()
            log = panel.job.log
            self.assertEqual(log.parent, Path.cwd() / 'out/pixel/stack_logs')
            self.assertFalse(list(panel.folder.glob('stack_*')))
            args = process.call_args.args[0]
            self.assertEqual(args[args.index('--mpp')+1], '0.03')
            self.assertEqual(args[args.index('--quality')+1], 'high')
            self.assertIn('--view', args)
            self.assertTrue(all(isinstance(arg, (str, Path)) for arg in args))
            self.assertIn(item.path, args)
            self.assertEqual(float(args[args.index('--angle')+1]), 348.75)
            panel.job.log.write_text('SHIPKIT_ANGLE 9.0\n', 'utf8')
            panel.poll()
            self.assertFalse(log.exists())
            self.assertEqual(panel.preview.index, 1)
            self.assertIs(panel.item, item)
            with patch('pixels.jobs.PixelJob.start') as start:
                panel.make_job('stack')
                self.assertEqual(start.call_args.kwargs['angle'], 9)
                panel.preview.step(1)
                panel.make_job('stack')
                self.assertEqual(start.call_args.kwargs['angle'], 22.5)
                panel.preview.step(-1)
                panel.make_job('stack')
                self.assertEqual(start.call_args.kwargs['angle'], 11.25)
            with patch('tkinter.filedialog.askdirectory', return_value=str(Path.cwd())), \
                    patch('tkinter.messagebox.askyesno', return_value=False), \
                    patch('pixels.jobs.ROOT', Path.cwd()):
                panel.pack_btn.invoke()
                self.assertIn('stack-pack', process.call_args.args[0])
                self.assertIn(item.path, process.call_args.args[0])
                self.assertIn('high', process.call_args.args[0])
                folder = panel.job.folder
                folder.mkdir()
                (folder / 'ship.tscn').touch()
                panel.poll()
                self.assertIs(panel.item, item)
                self.assertEqual(panel.preview.index, 1)
                self.assertEqual(panel.result, item.folder)
                with patch.object(panel, 'open_path') as opened:
                    panel.folder_buttons[1].invoke()
                    opened.assert_called_once_with(folder)
                self.assertFalse((folder / 'pixel.log').exists())
            for field, value in (('source_id', 'bad'), ('center_m', [0, 0]), ('center_m', [0, 0, None])):
                path.write_text(json.dumps({**meta, field: value}), 'utf8')
                with self.assertRaises(ValueError):
                    panel.preview.load(path)
                self.assertEqual(panel.preview.index, 1)
            for bad in (frames[:-1], frames[:-1] + [{}], None):
                meta['sockets_by_frame_px'] = bad
                path.write_text(json.dumps(meta), 'utf8')
                with self.assertRaises(ValueError):
                    panel.preview.load(path)
                self.assertEqual(panel.preview.index, 1)
        self.dialog.assert_not_called()

    def test_conversion_keeps_continuous_heading_only_for_the_same_ship(self):
        panel = self.app.switch('convert')
        panel.folder = Path.cwd()
        panel.external = Path.cwd() / 'first.glb'
        panel.external.touch()
        with patch.object(panel, 'after'), patch('subprocess.Popen') as process:
            process.return_value.poll.return_value = process.return_value.returncode = 0
            with patch('pixels.jobs.ROOT', Path.cwd()):
                panel.start('stack')
            panel.job.log.write_text('SHIPKIT_ANGLE 37.25\n', 'utf8')
            panel.poll()
            for count, expected in ((16, 2), (32, 3)):
                panel.directions.set(str(count))
                panel.start('ships')
                self.make_sheet(panel.job.folder, 'first', count)
                panel.poll()
                self.assertEqual(panel.preview.index, expected)
                with patch('pixels.jobs.PixelJob.start') as start:
                    panel.make_job('stack')
                    self.assertEqual(start.call_args.kwargs['angle'], 37.25)
            panel.external = Path.cwd() / 'second.glb'
            panel.external.touch()
            panel.start('ships')
            self.make_sheet(panel.job.folder, 'second', 32)
            panel.poll()
            self.assertEqual(panel.preview.index, 0)
        self.dialog.assert_not_called()

    def test_stack_diagnostics_survive_failure_cancel_and_successful_retry(self):
        panel = self.app.switch('convert')
        panel.folder = Path.cwd() / 'unused'
        panel.external = Path.cwd() / 'fighter.glb'
        panel.external.touch()
        with patch('pixels.jobs.ROOT', Path.cwd()), patch.object(panel, 'after'), patch('subprocess.Popen') as child:
            process = child.return_value
            process.poll.return_value = process.returncode = 1
            panel.start('stack')
            failed = panel.job.log
            failed.write_text('ValueError: preview failed\n', 'utf8')
            panel.poll()
            self.assertEqual(panel.feedback.log, failed)
            process.poll.return_value = process.returncode = 0
            panel.feedback.retry_action()
            cancelled = panel.job.log
            panel.cancel()
            panel.poll()
            self.assertEqual(panel.feedback.log, cancelled)
            panel.feedback.retry_action()
            success = panel.job.log
            success.write_text('SHIPKIT_ANGLE 25.5\n', 'utf8')
            panel.poll()
            self.assertEqual(len({failed, cancelled, success}), 3)
            self.assertTrue(failed.is_file() and cancelled.is_file())
            self.assertFalse(success.exists())
            self.assertFalse(panel.folder.exists())
            self.assertIsNone(panel.feedback.retry_action)
            self.assertEqual(panel._heading_for(panel.model), 25.5)
            panel.start('stack')
            broken = panel.job.log
            broken.write_text('SHIPKIT_ANGLE nan\n', 'utf8')
            panel.poll()
            self.assertEqual(panel.feedback.log, broken)
            self.assertTrue(broken.is_file())
            self.assertEqual(panel._heading_for(panel.model), 25.5)

    def test_invalid_stack_scale_is_reported_before_choosing_the_destination(self):
        panel = self.app.switch('convert')
        panel.mpp.set('0')
        with patch('tkinter.filedialog.askdirectory') as ask:
            panel.export_stack()
            ask.assert_not_called()
            self.dialog.assert_called_once()
            self.assertIn('픽셀당 길이', self.dialog.call_args.args[1])

    def test_invalid_sheet_cannot_replace_a_working_comparison(self):
        view = self.app.switch('convert').preview
        path = self.make_sheet(Path.cwd(), 'ship', 10)
        view.load(path)
        view.step(-1)
        sheet, image = view.sheet, view.image
        data = json.loads(path.read_text('utf8'))
        for bad in [dict(directions=0), dict(columns=0), dict(rows=1), dict(cell=8),
                    dict(normal_map='../other.png'), dict(sockets_px={'gun': [0, float('nan')]})]:
            path.write_text(json.dumps(dict(data, **bad)), encoding='utf8')
            with self.assertRaises(ValueError):
                view.load(path)
            self.assertEqual(view.index, 9)
            self.assertIs(view.sheet, sheet)
            self.assertIs(view.image, image)

    def test_ship_comparison_only_requests_missing_top_for_the_converted_ship(self):
        import tkinter as tk
        app = self.app
        first, second = [studio.Ship(studio.Design(), Path.cwd() / name / 'game')
                         for name in ('first', 'second')]
        for ship in (first, second):
            ship.folder.mkdir(parents=True)
            ship.model.touch()
            ship.spec = {}
        app.last, app.pinned = first, second
        with patch('subprocess.Popen') as process, patch.object(first, 'load'):
            panel = app.switch('convert')
            panel.folder = Path.cwd()
            self.assertIsNone(panel.preview.top)
            process.assert_not_called()
            with patch.object(panel, 'after'):
                process.return_value.poll.return_value = process.return_value.returncode = 0
                panel.convert_btn.invoke()
                self.make_sheet(panel.job.folder, first.model.stem, 10)
                panel.poll()
                result = panel.result
                self.assertIsNotNone(result)
                panel.preview.step(3)
                panel.preview.top_btn.invoke()
                self.assertIsInstance(panel.job, studio.Render)
                self.assertEqual((panel.job.ships, panel.job.view), ([first], 'top'))
                image = tk.PhotoImage(master=self.root, width=480, height=480)
                image.put('#123456', to=(0, 0))
                image.write(str(first.image('top')), format='png')
                panel.poll()
                self.assertEqual(panel.preview.top.get(479, 479), (18, 52, 86))
                self.assertEqual(panel.result, result)
                self.assertEqual(panel.preview.index, 3)
                self.assertEqual(app.view, 'persp')
                self.assertIs(app.pinned, second)
                self.assertEqual(process.call_count, 2)
            process.reset_mock()
            panel.start('top')
            app.switch('model')
            app.last, app.pinned = second, first
            app.switch('convert')
            self.assertEqual(panel.model.name, first.model.name)
            self.assertIn('이전 결과', panel.caption['text'])
            self.assertEqual(panel.preview.top_path, first.image('top'))
            self.assertEqual(panel.preview.index, 3)
            process.assert_not_called()
        self.dialog.assert_not_called()

    def test_system_edits_preserve_the_current_planet_and_protect_parents(self):
        from pixels import systems
        from pixels.scenes import write_bundle
        planet = self.app.switch('planet')
        planet.set_spec(dict(type='Terran Wet', seed=45, pixels=[32, 64]))
        original = planet.settings()
        panel = self.app.switch('system')
        folder = Path.cwd() / '태양계 작업'
        self.enterContext(patch('studio_system.ROOT', Path.cwd()))
        self.enterContext(patch.object(panel, 'after'))
        self.enterContext(patch('tkinter.filedialog.askdirectory', return_value=str(folder)))
        process = self.enterContext(patch('subprocess.Popen')).return_value
        process.poll.return_value = process.returncode = 0

        def complete():
            panel.save_btn.invoke()
            job = panel.job
            self.assertIsNotNone(job)
            self.assertIsNone(self.app.switch('planet'))
            with patch('pixels.render.run_script', side_effect=lambda _, src, image: image.write_bytes(b'png')):
                write_bundle(job.body['spec'], Path(job.temp.name), job.body['name'], shared_script=True)
            panel.poll(job)
            self.root.update()
            self.assertIsNone(panel.job)
            self.assertEqual(panel.data, systems.load(folder))

        panel.preset('Black Hole')
        complete()
        self.assertEqual(panel.data['centre']['spec']['type'], 'Black Hole')
        panel.add_btn.invoke()
        panel.current()
        self.assertEqual(panel.candidate()['bodies'][0]['spec']['seed'], 45)
        complete()
        panel.add_btn.invoke()
        source = Path.cwd() / '달.json'
        source.write_text('{"type":"Asteroid","pixels":16,"normal_map":false}', 'utf8')
        with patch('tkinter.filedialog.askopenfilename', return_value=str(source)):
            panel.choose()
        panel.period.set('-2.5')
        complete()
        self.assertEqual(panel.tree.parent('moon'), 'earth')
        self.assertEqual(panel.data['bodies'][1]['period'], -2.5)
        panel.tree.selection_set('earth')
        self.root.update()
        with patch('tkinter.messagebox.showwarning') as warning:
            panel.remove_btn.invoke()
            self.assertIn('moon', warning.call_args.args[1])
        panel.around.set('moon')
        self.assertIn('위성', panel.hint['text'])
        self.assertEqual(panel.export_btn['state'], 'disabled')
        self.assertIn('저장 전', panel.summary['text'])
        with self.assertRaises(ValueError):
            panel.candidate()
        panel.around.set('sun')
        panel.orbit.set('20')
        self.assertIn('겹칠', panel.hint['text'])
        panel.orbit.set('275')
        panel.period.set('0')
        panel.save_btn.invoke()
        self.assertEqual(systems.load(folder)['bodies'][0]['orbit'], 275)
        panel.open()
        panel.tree.selection_set('moon')
        self.root.update()
        custom = folder / 'moon/keep.txt'
        custom.write_bytes(b'keep')
        with patch('tkinter.messagebox.askyesno', side_effect=[False, True]) as confirm:
            panel.remove_btn.invoke()
            self.assertIn('moon', confirm.call_args.args[1])
            self.assertIn('moon', panel.items)
            panel.remove_btn.invoke()
            self.assertNotIn('moon', panel.items)
        self.assertEqual(custom.read_bytes(), b'keep')
        self.assertEqual(planet.settings(), original)
        self.dialog.assert_not_called()

    def test_system_bad_input_and_cancel_do_not_publish(self):
        from pixels import orbits, systems
        panel = self.app.switch('system')
        self.enterContext(patch('studio_system.ROOT', Path.cwd()))
        folder = Path.cwd() / 'folder'
        folder.mkdir()
        path = folder / 'system.json'
        path.write_text('{"format":3,"star":{}}', 'utf8')
        with patch('tkinter.filedialog.askdirectory', return_value=str(folder)):
            panel.open()
        self.assertIn('3D', self.dialog.call_args.args[1])
        self.assertIsNone(panel.data)
        data = orbits.create('sun', panel.default('sun'))
        path.write_text(json.dumps(data), 'utf8')
        panel.accept(folder, data, 'sun')
        panel.add()
        for invalid in ('sun', 'SUN', '../x'):
            panel.name.set(invalid)
            with self.assertRaises(ValueError):
                panel.candidate()
        panel.name.set('earth')
        with patch.object(panel, 'after'), patch('subprocess.Popen') as process:
            process.return_value.poll.return_value = process.return_value.returncode = 0
            panel.save()
            job = panel.job
            panel.cancel()
            panel.poll(job)
            self.assertFalse(Path(job.temp.name).exists())
            self.assertEqual(systems.load(folder), data)
            self.assertEqual(panel.mode, 'add')
            panel.feedback.retry.invoke()
            retry = panel.job
            panel.poll(job)
            self.assertIs(panel.job, retry)
            changed = orbits.create('other', panel.default('sun'))
            path.write_text(json.dumps(changed), 'utf8')
            panel.poll(retry)
            self.assertIn('외부', self.dialog.call_args.args[1])
            self.assertEqual(systems.load(folder), changed)
            self.assertEqual(panel.data, data)
            self.assertFalse((folder / 'earth').exists())

    def test_license_dialog_and_copyable_ship_credit(self):
        from credits import SHIP_CREDIT
        self.assertTrue(self.root.bind('<F1>'))
        self.root.attributes('-alpha', 0)
        self.root.deiconify()
        self.root.update()
        self.app.license_btn.invoke()
        self.root.update()
        dialog = self.root.grab_current()
        self.assertIn('라이선스', dialog.title())
        panel, = dialog.winfo_children()
        copy = panel.winfo_children()[-1].winfo_children()[0]
        with patch.object(self.root, 'clipboard_clear'), patch.object(self.root, 'clipboard_append') as copied:
            copy.invoke()
            copied.assert_called_once_with(SHIP_CREDIT)
        dialog.destroy()

    def test_task_controls_at_minimum_size(self):
        app = self.app
        self.root.attributes('-alpha', 0)
        self.root.geometry('950x645')
        self.root.deiconify()

        def visible(widget):
            self.assertTrue(widget.winfo_ismapped(), widget)
            self.assertGreaterEqual(widget.winfo_width(), widget.winfo_reqwidth(), widget)
            self.assertGreaterEqual(widget.winfo_height(), widget.winfo_reqheight(), widget)
            bottom = widget.winfo_rooty() + widget.winfo_height() - self.root.winfo_rooty()
            self.assertLessEqual(bottom, self.root.winfo_height(), widget)

        for n, task in ((2, 'convert'), (3, 'planet'), (4, 'system'), (1, 'model')):
            self.assertTrue(self.root.bind(f'<Control-Key-{n}>'))
            app.tabs[task].invoke()
            self.root.update()
            self.assertEqual(app.task, task)
            for tab in app.tabs.values():
                visible(tab)
            if task == 'system':
                page = app.pages[task]
                visible(page.save_btn)
                visible(page.preview.play)
                visible(page.tree)
                from pixels import orbits
                page.accept(Path.cwd(), orbits.create('sun', page.default('sun')), 'sun')
                page.add()
                self.root.update()
                visible(page.save_btn)
                visible(page.preview.play)
                page.preview.play.invoke()
                self.assertIsNotNone(page.preview.timer)
            elif task != 'model':
                page = app.pages[task]
                visible(page.status)
                for widget in page.inputs:
                    if widget.winfo_class() == 'Button':
                        visible(widget)
        self.assertIsNone(app.pages['system'].preview.timer)
        for widget in (app.make, app.browse_btn, app.toggle, app.history_box, app.export_btn):
            visible(widget)
        app.select(studio.Design('freighter', 'regular', 'haul'))
        app.last = studio.Ship(app.settings(), Path.cwd())
        app.seed_text.set('1')
        self.root.update()
        visible(app.restore)
        visible(app.export_btn)
        visible(app.name)
        app.busy(True)
        app.status.config(text='씨앗 123456   ·   미리보기 렌더 중   ·   128초')
        self.root.update()
        visible(app.cancel_btn)
        visible(app.license_btn)
        visible(app.status)

    def test_result_actions_fit_and_reopen_from_keyboard(self):
        from pixels.scenes import backdrop
        source = Path('planet.json')
        source.write_text('{"type":"Terran Wet","seed":42,"pixels":256}', 'utf8')
        with patch("builtins.print"):
            backdrop(source, Path('planet'), 'planet', turn=120)
        app = self.app
        self.root.attributes('-alpha', 0)
        self.root.deiconify()
        self.assertTrue(app.restore_result(Path('planet/planet.tscn')))
        page = app.pages['planet']
        page.seed.set('43')
        for size in ('950x645', '1280x720'):
            self.root.geometry(size)
            self.root.update()
            for widget in (page.create, page.play_btn, page.previous_btn, page.export_btn,
                           page.open_btn, app.recent_btn, *app.tabs.values()):
                self.assertTrue(widget.winfo_ismapped(), widget)
                self.assertGreaterEqual(widget.winfo_width(), widget.winfo_reqwidth())
                self.assertGreaterEqual(widget.winfo_height(), widget.winfo_reqheight())
            self.assertLessEqual(page.caption.winfo_rootx() + page.caption.winfo_width(),
                                 page.previous_btn.winfo_rootx())
        self.assertTrue(self.root.bind('<Control-o>'))
        app.switch('model')
        with patch('subprocess.Popen') as launch:
            picker = app.recent_dialog()
            self.root.update()
            picker.tree.focus_force()
            picker.tree.event_generate('<Return>')
            self.root.update()
            self.assertEqual(app.task, 'planet')
            self.assertEqual(page.seed.get(), '42')
            launch.assert_not_called()

    def test_cancel_retry_ignores_old_callback_and_preserves_last_result(self):
        app = self.app
        page = app.switch('planet')
        page.folder = Path.cwd()
        page.result = old = page.folder / 'previous'
        preview = page.preview.find_all()
        with patch.object(page, 'after') as later, patch('subprocess.Popen') as process:
            process.return_value.poll.return_value = process.return_value.returncode = 0
            page.start('backdrop')
            first = page.job
            _, callback, token = later.call_args.args
            page.start('bundle')
            process.assert_called_once()
            self.assertIn('초', page.feedback.message['text'])
            page.feedback.cancel.invoke()
            self.assertEqual(page.feedback.cancel['state'], 'disabled')
            (first.folder / 'planet.tscn').touch()
            callback(token)
            self.assertTrue(first.cancelled)
            self.assertEqual(page.preview.find_all(), preview)
            self.assertEqual(page.result, old)
            self.assertEqual(page.feedback.log, first.log)
            page.seed.set('42')
            page.feedback.retry.invoke()
            second = page.job
            self.assertNotEqual(first.folder, second.folder)
            self.assertIn('"seed": 42', (second.folder / 'source.spec.json').read_text('utf8'))
            callback(token)
            self.assertIs(page.job, second)
            (second.folder / 'planet.tscn').touch()
            page.poll(second)
            callback(token)
            self.assertEqual(page.result, second.folder)
            self.assertIn('완료', page.feedback.message['text'])
            self.assertIsNone(page.feedback.retry_action)
        self.dialog.assert_not_called()

    def test_actionable_errors_retry_and_raw_log(self):
        app = self.app
        page = app.switch('planet')
        page.folder = Path.cwd()
        with patch.object(page, 'after'), patch('subprocess.Popen') as process:
            for sizes, action, hint in [('0', 'bundle', '2048'), ('48,', 'bundle', '크기'),
                                        ('48, 96', 'backdrop', '하나')]:
                page.sizes.set(sizes)
                page.start(action)
                self.assertIn(hint, self.dialog.call_args.args[1])
                self.assertIn('다시 시도', self.dialog.call_args.args[1])
            page.sizes.set('48')
            with patch('pixels.jobs.tempfile.mkdtemp', side_effect=PermissionError('locked')):
                page.feedback.retry.invoke()
            self.assertIn('저장 권한', self.dialog.call_args.args[1])
            process.assert_not_called()
            process.return_value.poll.return_value = process.return_value.returncode = 1
            page.feedback.retry.invoke()
            page.job.log.write_text('raw details\nerror: GODOT not found', encoding='utf8')
            page.poll()
            self.assertIn('Godot 4', self.dialog.call_args.args[1])
            self.assertNotIn('raw details', self.dialog.call_args.args[1])
            log = page.feedback.show_log()
            self.assertIn('raw details', log.get('1.0', 'end'))
            log.winfo_toplevel().destroy()
            self.assertIsNone(page.result)
            self.assertEqual(page.sizes.get(), '48')

    def test_close_checks_hidden_system_edits_before_cancelling_other_work(self):
        app = self.app
        system = app.switch('system')
        system.name.set('altair')
        app.switch('model')
        with patch.object(self.root, 'destroy') as destroy, patch('tkinter.messagebox.askyesno') as ask, \
                patch.object(app, 'cancel') as cancel, patch.object(app, 'job', object()):
            ask.return_value = False
            app.close()
            ask.assert_called_once()
            self.assertEqual(system.name.get(), 'altair')
            self.assertFalse(app.closing)
            cancel.assert_not_called()
            destroy.assert_not_called()
            ask.return_value = True
            app.close()
            app.close()
            self.assertTrue(app.closing)
            self.assertEqual(ask.call_count, 2)
            cancel.assert_called_once()

    def test_close_waits_for_pixel_job_and_never_applies_late_result(self):
        app = self.app
        page = app.switch('planet')
        page.folder = Path.cwd()
        with patch.object(page, 'after'), patch('subprocess.Popen') as process, \
                patch.object(self.root, 'destroy') as destroy, patch.object(page, 'show_result') as result:
            page.start('bundle')
            job = page.job
            app.close()
            self.assertTrue(job.cancelled)
            process.return_value.poll.return_value = None
            page.poll(job)
            destroy.assert_not_called()
            process.return_value.poll.return_value = process.return_value.returncode = 0
            page.poll(job)
            page.poll(job)
            destroy.assert_called_once()
            result.assert_not_called()

    def test_menus_keep_compatible_variant_and_explain_reset(self):
        app = self.app
        for i, role in enumerate(app.roles):
            self.choose(app.role, i)
            for j, look in enumerate(FACTIONS):
                self.choose(app.faction, j)
                self.assertEqual(app.settings().look, look)
                options = studio.variants(catalog.recipe(role), look)
                self.assertEqual(app.variants, options)
                self.assertEqual(len(app.variant['values']), len(options))
        self.choose(app.role, app.roles.index('frigate'))
        self.choose(app.variant, app.variants.index('recon'))
        self.choose(app.role, app.roles.index('cruiser'))
        self.assertEqual(app.settings().variant, 'recon')
        self.choose(app.role, app.roles.index('fighter'))
        self.assertIsNone(app.settings().variant)
        self.assertIn('정찰형', app.status['text'])
        self.assertIn('기본형', app.status['text'])
        self.choose(app.variant, 2)
        with patch.object(studio.secrets, 'randbelow', return_value=40), patch.object(app, 'start') as start:
            app.steps[None].invoke()
            start.assert_called_once()
        self.assertEqual(app.settings(), studio.Design('fighter', 'sovereign', 'strike', 41))
        self.assertFalse(catalog.STUDIO_DIR.exists())

    def test_one_click_cancel_failure_and_restore(self):
        app = self.app
        self.assertEqual(app.settings(), studio.Design())
        app.make.invoke()
        first = app.job
        self.assertIsNotNone(first)
        app.start()
        self.assertIs(first, app.job)
        self.finish()
        self.dialog.assert_not_called()
        self.assertIs(first, app.last)
        self.assertEqual(first.folder, Path.cwd() / 'out/studio/seed-0/game')
        self.assertEqual(app.photo.width(), 480)
        self.assertEqual(app.photo.transparency_get(0, 0), True)
        self.assertIn('verifying GLBs', first.log.read_text(encoding='utf-8', errors='replace'))
        original = (first.folder / first.filename).read_bytes()
        photo = app.photo
        app.seed_text.set('1')
        app.make.invoke()
        cancelled = app.job
        app.cancel_btn.invoke()
        self.finish()
        self.assertIn('취소', app.status['text'])
        self.assertEqual(app.feedback.log, cancelled.log)
        self.assertIs(app.last, first)
        self.assertEqual(app.settings().seed, 1)
        # Even a child that writes some files must not replace the last verified ship.
        failed = Path('렌더 실패.py').resolve()
        failed.write_text("print('[game] rendering fighter_02')\nraise RuntimeError('render failed')", encoding='utf-8')
        with patch.object(studio, 'CLI', failed):
            # Hold the first poll: the tiny failing script can finish before the
            # canvas redraw. Deliver the old callback while the retry is pending.
            with patch.object(studio.Build, 'poll', return_value=None):
                app.feedback.retry.invoke()
            retry = app.job
            self.assertIsNotNone(retry)
            app.tick(cancelled)
            self.assertIs(app.job, retry)
            self.finish()
        self.assertEqual(app.feedback.log, retry.log)
        self.assertIn('render failed', self.dialog.call_args.args[1])
        self.assertIn('렌더', self.dialog.call_args.args[1])
        self.assertIs(app.last, first)
        self.assertIs(app.photo, photo)
        self.assertEqual(app.settings().seed, 1)
        self.assertEqual((first.folder / first.filename).read_bytes(), original)
        app.restore.invoke()
        self.assertEqual(app.settings(), first.design)

    def test_manual_menu_restore_and_settings_file(self):
        app = self.app
        path = Path.cwd() / '전투기.shipkit.json'
        self.choose(app.part_box, app.parts.index('arm_canted_short'))
        expected = app.settings()
        with patch('studio_ui.filedialog.asksaveasfilename', return_value=str(path)):
            app.save_btn.invoke()
        app.auto_btn.invoke()
        self.assertIsNone(app.settings().part)
        self.choose(app.role, app.roles.index('miner'))
        self.assertEqual(app.parts, (None, 'drill_head', 'drill_long'))
        self.choose(app.part_box, 2)
        self.choose(app.variant, 1)
        self.assertIsNone(app.settings().part)
        self.assertTrue(app.part_box.instate(['disabled']))
        with patch('studio_ui.filedialog.askopenfilename', return_value=str(path)):
            app.load_btn.invoke()
        self.assertEqual(app.settings(), expected)
        self.assertIsNone(app.job)
        self.dialog.assert_not_called()
        path.write_text('{}', encoding='utf8')
        with patch('studio_ui.filedialog.askopenfilename', return_value=str(path)):
            app.load_btn.invoke()
        self.dialog.assert_called_once()
        self.assertEqual(app.settings(), expected)

    def test_failed_and_cancelled_comparison_render_keep_both_ships(self):
        app = self.app
        app.set_parent(Path.cwd() / '우주선 작업')
        app.make.invoke()
        self.finish()
        first = app.last
        app.pin_btn.invoke()
        app.angles['top'].invoke()
        self.finish()
        self.assertEqual(app.view, 'top')
        app.steps[1].invoke()
        self.finish()
        second = app.last
        self.assertTrue(app.pair())
        keep = second.folder.parent / 'render.log'
        original = keep.read_bytes()
        note = second.folder / '메모.txt'
        note.write_bytes(b'keep')
        second.image('top').unlink()
        # Return to the cached first result and switch ships while in top view.
        # The requested view must not replace the selected ship on failure.
        script = Path.cwd() / 'rend.py'
        script.write_text("raise RuntimeError('render failed')", encoding='utf-8')
        app.activate(first)
        with patch.object(studio, '__file__', str(script.parent / 'studio.py')):
            app.activate(second)
            self.finish()
        self.assertIn('render failed', self.dialog.call_args.args[1])
        self.assertEqual(app.view, 'persp')
        self.assertTrue(app.photo and app.fixed_photo)
        app.angles['side'].invoke()
        app.cancel_btn.invoke()
        self.finish()
        self.assertIn('취소', app.status['text'])
        self.assertTrue(app.photo and app.fixed_photo)
        self.assertIs(app.pinned, first)
        self.assertIs(app.last, second)
        self.assertEqual(keep.read_bytes(), original)
        self.assertEqual(note.read_bytes(), b'keep')
        self.assertEqual(len(studio.recent(app.parent)), 2)

    def test_gallery_resume_choose_swap_and_reuse(self):
        app = self.app
        app.set_parent(Path.cwd() / '내 후보')
        app.wear.set(True)
        app.make.invoke()
        self.finish()
        first = app.last
        original = first.model.read_bytes()
        app.browse_btn.invoke()
        grid = app.gallery
        self.assertIs(grid.ships[0], first)
        self.assertEqual(app.job.design.seed, 1)
        app.cancel_btn.invoke()
        self.finish()
        self.assertEqual(grid.ships, [first, None, None, None])
        self.assertIs(app.last, first)
        self.assertEqual(app.make['state'], 'disabled')
        grid.resume.invoke()
        self.finish()
        self.dialog.assert_not_called()
        self.assertEqual([s.design.seed for s in grid.ships], [0, 1, 2, 3])
        self.assertTrue(all(s.design.wear and s.design.parent == app.parent for s in grid.ships))
        self.assertEqual(len(studio.recent(app.parent)), 4)
        third = grid.ships[2]
        with patch.object(subprocess, 'Popen', side_effect=AssertionError('unexpected rebuild')):
            grid.choose(0)
            grid.choose(1)
            grid.choose(2)
            self.assertEqual(grid.selected, [0, 2])
            grid.open_btn.invoke()
            self.assertIsNone(app.gallery)
            self.assertIs(app.pinned, first)
            self.assertIs(app.last, third)
            app.swap_btn.invoke()
            self.assertIs(app.last, first)
            self.assertIs(app.pinned, third)
            self.assertEqual(app.settings(), first.design)
            self.assertEqual(app.view, 'persp')
            app.browse_btn.invoke()
            self.assertIsNone(app.job)
            self.assertTrue(all(app.gallery.ships))
            app.gallery.leave()
            self.assertEqual(app.settings(), first.design)
            self.assertTrue(app.pair())
        third.preview.unlink()
        app.browse_btn.invoke()
        self.assertIsInstance(app.job, studio.Render)
        self.assertEqual(app.job.ships, [third])
        self.finish()
        self.assertTrue(third.preview.is_file())
        app.gallery.choose(2)
        app.gallery.open_btn.invoke()
        self.assertIs(app.last, third)
        self.assertIsNone(app.pinned)
        self.assertEqual(first.model.read_bytes(), original)
        self.assertEqual(app.make['state'], 'normal')

    def test_gallery_bad_seed_failed_candidates_and_close_during_next_page(self):
        app = self.app
        app.seed_text.set('-1')
        app.browse_btn.invoke()
        self.assertIsNone(app.gallery)
        self.assertFalse(catalog.STUDIO_DIR.exists())
        self.dialog.assert_called_once()
        self.dialog.reset_mock()
        app.seed_text.set('8')
        self.choose(app.role, app.roles.index('miner'))
        self.choose(app.part_box, app.parts.index('drill_long'))
        app.hi.set(True)
        app.embed.set(True)
        original = app.settings()
        with patch('studio_gallery.Build', side_effect=ValueError('failed seed')) as build:
            app.browse_btn.invoke()
            grid = app.gallery
            self.assertEqual(grid.errors, ['failed seed'] * 4)
            self.assertEqual([call.args[0].seed for call in build.call_args_list], [8, 9, 10, 11])
            self.assertTrue(all(call.args[0].part == 'drill_long' and call.args[0].profile == 'hi'
                                and call.args[0].embed for call in build.call_args_list))
            grid.choose(0)
            self.assertIn('failed seed', self.dialog.call_args.args[1])
            grid.prev.invoke()
            self.assertEqual(grid.start, 4)
        grid.next.invoke()
        self.assertEqual(app.job.design, original)
        grid.leave()
        self.finish()
        self.assertIsNone(app.gallery)
        self.assertIsNone(app.last)
        self.assertEqual(app.settings(), original)
        self.assertEqual(app.make['state'], 'normal')

    def test_pin_lazy_views_and_reopen_without_a_build(self):
        app = self.app
        self.assertEqual(app.steps[-1]['state'], 'disabled')
        self.choose(app.faction, 2)
        self.choose(app.variant, 2)
        app.make.invoke()
        self.finish()
        first = app.last
        app.pin_btn.invoke()
        app.steps[1].invoke()
        self.finish()
        second = app.last
        self.assertIs(app.pinned, first)
        self.assertEqual(second.design, studio.Design('fighter', 'sovereign', 'strike', 1))
        self.assertIn('--variant strike', second.command())
        self.assertIn('--seed 1', second.command())
        self.assertNotIn('--only', second.command())
        with patch.object(self.root, 'clipboard_clear'), patch.object(self.root, 'clipboard_append') as copied:
            app.copy_btn.invoke()
            copied.assert_called_once_with(second.command())
        with patch.object(app, 'open_path') as opened:
            app.spec_btn.invoke()
            opened.assert_called_once_with(second.blueprint)
        self.assertEqual(len(list(first.folder.glob('preview_*.png'))), 1)
        app.angles['top'].invoke()
        self.assertIsInstance(app.job, studio.Render)
        self.finish()
        self.dialog.assert_not_called()
        self.assertEqual(app.view, 'top')
        self.assertTrue(app.fixed_photo and app.photo)
        self.assertGreater(app.fixed_photo.frame_m, 0)
        self.assertGreater(app.photo.frame_m, 0)
        self.assertTrue(all(s.image('top').is_file() and not s.image('bottom').exists()
                            for s in (first, second)))
        saved = studio.recent(catalog.STUDIO_DIR)
        self.assertEqual({s.folder for s in saved}, {first.folder, second.folder})
        with patch.object(subprocess, 'Popen', side_effect=AssertionError('unexpected new job')):
            app.angles['persp'].invoke()
            app.angles['top'].invoke()
            app.steps[-1].invoke()
            self.assertIs(app.last, first)
            self.choose(app.history_box, app.history.index(second))
            self.assertIs(app.last, second)
            self.assertEqual(app.seed.get(), '1')
            self.assertIsNone(app.job)
        # A missing angle is rendered from the GLB alone. A missing source clears both panes.
        second.image('top').unlink()
        app.request_view('top')
        self.assertIsInstance(app.job, studio.Render)
        self.assertEqual(app.job.ships, [second])
        self.finish()
        self.assertIsNotNone(app.photo)
        first.model.unlink()
        app.request_view('side')
        self.dialog.assert_called_once()
        self.assertIsNone(app.photo)
        self.assertIsNone(app.fixed_photo)
        self.assertEqual([s.folder for s in studio.recent(catalog.STUDIO_DIR)], [second.folder])
