"""Offline layout, handoff and rollback checks. No blender, renderer or existing user data."""
from contextlib import chdir, redirect_stderr, redirect_stdout
from io import StringIO
from dataclasses import replace
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time
import tkinter as tk
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'shipkit'))
from file_publish import publish_files
from pixels.engine import PROJECT
from pixels.scenes import backdrop
import studio_i18n as i18n
from studio_game import prepare_game
from studio_publish import connection_label, connections, install_example, inventory, next_example, plan_change, project_info
from studio_results import inspect_result
from studio_scene import Asset, Layout


def planet(parent, seed):
    spec = parent / f'planet{seed}.json'
    spec.write_text(json.dumps(dict(type='Terran Wet', seed=seed, pixels=256, turn_seconds=120)), 'utf8')
    folder = parent / f'행성 {seed}'
    with redirect_stderr(StringIO()), redirect_stdout(StringIO()):
        backdrop(spec, folder, 'planet')
        return Asset.open(folder / 'planet.tscn')


class LayoutTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(i18n.set_language, i18n.language())
        temp = tempfile.TemporaryDirectory(prefix='Shipkit 게임 ')
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.a = planet(self.root, 1234)
        self.b = planet(self.root, 1235)

    def test_layout_round_trip_with_an_alternate_directory_spelling(self):
        alias = self.b.path.parent / '..' / self.a.path.parent.name
        asset = Asset.open(alias / self.a.path.name)
        self.assertEqual(asset, self.a)
        scene = Layout.one(asset)
        saved = scene.record(self.root)
        self.assertEqual(Path(saved['items'][0]['path']), Path(alias.name) / self.a.path.name)
        self.assertEqual(Layout.parse(saved, self.root), scene)

    def test_copy_swap_and_relink(self):
        path = self.root / 'layout.json'
        scene = Layout.empty().add(self.a).add(self.a)
        left = replace(scene.items[0], x=-12, y=75.5, turn=0, diameter=310)
        right = scene.items[1]
        self.assertNotEqual(left.id, right.id)
        scene = replace(scene, items=(left, right))
        scene.save(path)
        self.assertNotIn(str(self.root), path.read_text('utf8'))
        self.assertEqual(inspect_result(path)[1], scene)
        prepare_game(scene, self.root / 'game')
        node = (self.root / 'game/content/main.tscn').read_text('utf8')
        self.assertEqual(node.count('ext_resource '), 1)
        self.assertEqual(node.count('instance=ExtResource'), 2)
        self.assertIn('Vector2(-12, 75.5)', node)
        self.assertEqual(node.count('pixels = 310'), 1)
        self.assertEqual(node.count('turn_seconds = 0.0'), 1)
        changed = left.exchange(self.b)
        self.assertEqual(replace(changed, asset=self.a), left)
        self.assertEqual(right.asset, self.a)
        moved = self.root / '경로 변경'
        self.a.path.parent.rename(moved)
        missing = inspect_result(path)[1]
        self.assertIn('다시 연결', missing.items[0].asset.detail)
        with self.assertRaises(OSError):
            prepare_game(missing, self.root / 'bad')
        restored = missing.items[0].exchange(Asset.open(moved / 'planet.tscn'))
        self.assertEqual(restored.id, left.id)
        self.assertEqual(restored.asset.version, self.a.version)

    def test_validation_and_source_protection(self):
        scene = Layout.empty().add(self.a)
        with self.assertRaises(ValueError):
            replace(scene, items=scene.items * 2)
        for value in (False, float('nan'), float('inf')):
            with self.assertRaises(ValueError):
                replace(scene.items[0], turn=value)
        with self.assertRaises(ValueError):
            scene.save(self.a.path)
        with self.assertRaises(ValueError):
            Layout.parse({'format': 'shipkit.scene', 'schema': 2}, self.root)
        shutil.copyfile(self.b.path, self.a.path)
        with self.assertRaisesRegex(ValueError, '다시 연결'):
            prepare_game(scene, self.root / 'moved')
        ship = replace(self.a, kind='ships', source='glb', mpp=.25)
        ship.compatible(replace(ship, kind='stack'))
        for bad in (dict(source='different'), dict(mpp=.5)):
            with self.assertRaises(ValueError):
                ship.compatible(replace(ship, kind='stack', **bad))

    def test_example_language_stays_with_preview_only(self):
        for layout in (Layout.one(self.a), Layout.empty().add(self.a)):
            files = []
            for language, value in [('en', 'true'), ('ko', 'false')]:
                i18n.set_language(language)
                prepared = self.root / f'{layout.id}-{language}'
                prepare_game(layout, prepared)
                game = next_example(self.root)
                install_example(prepared, game)
                self.assertIn(f'english = {value}', (game / 'preview.tscn').read_text('utf8'))
                self.assertNotIn('SHIPKIT_STUDIO_LANG', (game / 'preview.gd').read_text('utf8'))
                files.append(inventory(game / 'content'))
            self.assertEqual(*files)

    def test_saved_and_legacy_connection_names(self):
        scene = Layout.empty().add(self.a)
        for layout, ko, en in [
            (scene, f'2D 장면 · 1개 · {scene.id[:6]}', f'2D Scene · 1 asset · {scene.id[:6]}'),
            (Layout.one(self.a), 'Terran Wet · 실시간 배경 · 씨앗 1234', 'Terran Wet · Live backdrop · Seed 1234'),
            (Layout.one(replace(self.a, kind='bundle', seed=-2)),
             'Terran Wet · 천체 시트 · 씨앗 -2', 'Terran Wet · Planet sheet · Seed -2'),
            (Layout.one(replace(self.a, kind='system', name='별 · Sol', bodies=2)),
             '별 · Sol · 항성계 · 2개', '별 · Sol · System · 2 bodies'),
            (Layout.one(replace(self.a, kind='ships', name='사선', variant='oblique:32', mpp=.25)),
             '사선 · 사선 32방향 · 0.25 m/px', '사선 · Oblique · 32 directions · 0.25 m/px'),
            (Layout.one(replace(self.a, kind='stack', name='Top', mpp=1)),
             'Top · 슬라이스 · 1 m/px', 'Top · Slices · 1 m/px'),
        ]:
            for lang, expected in [('en', en), ('ko', ko)]:
                i18n.set_language(lang)
                for stored in (layout.label_data(), ko, en):
                    self.assertEqual(connection_label(stored), expected)
                self.assertEqual(connection_label('내 작업 · Top'), '내 작업 · Top')

    def test_new_project_never_merges(self):
        prepared = self.root / 'prepared'
        prepare_game(self.a.path, prepared)
        target = next_example(self.root)
        install_example(prepared, target)
        self.assertTrue((target / 'project.godot').is_file())
        self.assertIn('Vector2(0, 0)', (target / 'content/main.tscn').read_text('utf8'))
        self.assertNotEqual(target, next_example(self.root))
        with self.assertRaises(ValueError):
            install_example(prepared, target)
        with self.assertRaises(ValueError):
            next_example(target / 'data')
        with self.assertRaises(ValueError):
            project_info(PROJECT)
        (prepared / 'content/a0/planet_live.gd').unlink()
        with self.assertRaisesRegex(ValueError, 'planet_live.gd'):
            install_example(prepared, next_example(self.root))

    def test_editor_save_cancel_and_real_publish_dialog(self):
        from studio_ui import Studio
        from studio_views.game import GameWindow
        with chdir(self.root), patch('tkinter.messagebox.showerror') as dialog:
            root = tk.Tk()
            root.withdraw()
            try:
                import studio_start
                studio_start.remember(Path('out/studio'), language='ko')
                app = Studio(root)
                panel = app.switch('scene')
                panel.insert(self.a)
                panel.fields['turn'].set('-120')
                panel.duplicate()
                self.assertEqual(panel.current.turn, -120)
                panel.insert(self.b, 'replace')
                panel.move(-1)
                self.assertEqual(panel.index, 0)
                panel.reset()
                self.assertIsNone(panel.current.turn)
                panel.undo()
                panel.remove()
                panel.undo()
                with patch('tkinter.messagebox.askyesnocancel', return_value=None):
                    panel.new()
                    self.assertEqual(len(panel.layout.items), 2)
                path = self.root / '내 장면.json'
                with patch('tkinter.filedialog.asksaveasfilename', return_value=str(path)):
                    self.assertTrue(panel.save())
                saved = panel.layout
                panel.fields['x'].set('550')
                with patch('studio_scene.write_json_atomic', side_effect=PermissionError):
                    self.assertFalse(panel.save())
                self.assertTrue(panel.dirty())
                self.assertEqual(inspect_result(path)[1], saved)
                dialog.assert_called_once()
                dialog.reset_mock()
                panel.undo()
                panel.new()
                self.assertTrue(app.restore_result(path))
                self.assertEqual(panel.layout, saved)
                panel.canvas.config(width=720, height=400)
                panel.draw()
                x, y, _ = panel.targets[-1]
                panel.press(SimpleNamespace(x=x, y=y))
                panel.motion(SimpleNamespace(x=x+20*panel.scale, y=y))
                panel.release(None)
                self.assertEqual(panel.current.x, saved.items[-1].x + 20)
                panel.undo()
                def prepare(cancel=False):
                    win = GameWindow(panel, panel.layout, app.library, applied=panel.mark_applied)
                    work = win.job.prepared
                    if cancel:
                        win.close()
                    deadline = time.monotonic() + 20
                    while win.job and time.monotonic() < deadline:
                        root.update()
                        time.sleep(.03)
                    self.assertIsNone(win.job)
                    dialog.assert_not_called()
                    self.assertEqual(work.exists(), not cancel)
                    return win
                prepare(cancel=True)
                win = prepare()
                with patch('tkinter.filedialog.askdirectory', return_value=str(self.root)):
                    win.example()
                win.apply.invoke()
                self.assertTrue((win.target / 'content/main.tscn').is_file())
                self.assertEqual(panel.applied, saved)
                game = win.target
                win.close()
                self.assertFalse(win.build.prepared.exists())
                with patch('tkinter.filedialog.askopenfilename', return_value=str(game / 'project.godot')):
                    win = prepare()
                    win.connect()
                    win.apply.invoke()
                    slot = win.change.folder
                    first = inventory(slot)
                    win.close()
                    panel.fields['turn'].set('90')
                    panel.flush()
                    i18n.set_language('en')
                    for undo in (False, True):
                        win = prepare()
                        win.connect()
                        self.assertIn('2D Scene', win.choices['values'][1])
                        self.assertNotIn('장면', win.choices['values'][1])
                        self.assertEqual(win.apply['state'], 'disabled')
                        win.choices.current(1)
                        win.review()
                        if undo:
                            win.undo.invoke()
                            self.assertIn('2D Scene', win.note['text'])
                        win.apply.invoke()
                        self.assertEqual(inventory(slot) == first, undo)
                        self.assertEqual(panel.current.turn, 90)
                        self.assertEqual(panel.applied is None, undo)
                        win.close()
                    dialog.assert_not_called()
            finally:
                root.destroy()


class ApplyTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.game, self.store = self.root / 'my game', self.root / 'studio'
        self.game.mkdir()
        (self.game / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="Game"', 'utf8')
        self.sources = {}
        for seed in (1234, 1235):
            folder = self.root / str(seed)
            prepare_game(planet(self.root, seed).path, folder)
            self.sources[seed] = folder / 'content'
        self.first = plan_change(self.store, self.game, self.sources[1234], '1234')
        self.first.commit()

    def update(self, seed=1235, **kwargs):
        link, = connections(self.store, self.game)
        return plan_change(self.store, self.game, self.sources[seed], str(seed), link=link, **kwargs)

    def test_legacy_label_survives_update_and_undo(self):
        self.addCleanup(i18n.set_language, i18n.language())
        i18n.set_language('en')
        record = self.first.record
        data = json.loads(record.read_text('utf8'))
        data['label'] = 'Terran Wet · 실시간 배경 · 씨앗 1234'
        record.write_text(json.dumps(data), 'utf8')
        link, = connections(self.store, self.game)
        self.assertIn('Seed 1234', connection_label(link['label']))
        label = dict(kind='backdrop', name='Terran Wet', seed=1235)
        self.assertTrue(plan_change(self.store, self.game, self.sources[1235], label, link=link).commit())
        updated, = connections(self.store, self.game)
        self.assertEqual(updated['label'], label)
        undo = self.update(undo=True)
        self.assertIn('Seed 1234', connection_label(undo.label))
        self.assertTrue(undo.commit())
        restored, = connections(self.store, self.game)
        self.assertEqual(restored['label'], data['label'])

    def test_existing_reapply_no_op_undo(self):
        folder = self.first.folder
        self.assertEqual((folder / 'CREDITS.txt').read_bytes(), (self.sources[1234].parent / 'CREDITS.txt').read_bytes())
        for name in ('custom.gd', 'main.tscn.uid', 'art.png.import'):
            (folder / name).write_text('keep')
        change = self.update()
        self.assertEqual(change.scene_path, self.first.scene_path)
        self.assertTrue(change.commit())
        self.assertFalse(self.update().commit())
        self.assertTrue(self.update(undo=True).commit())
        self.assertFalse(self.update(1234).changes)
        with self.assertRaisesRegex(ValueError, '버전'):
            self.update(undo=True)
        for name in ('custom.gd', 'main.tscn.uid', 'art.png.import'):
            self.assertEqual((folder / name).read_text(), 'keep')
        self.assertEqual(list(folder.parent.iterdir()), [folder])

    def test_conflict_after_review_and_new_slot(self):
        change = self.update()
        file = self.first.folder / 'main.tscn'
        file.write_text('manual')
        with self.assertRaisesRegex(ValueError, 'main.tscn'):
            change.commit()
        with self.assertRaisesRegex(ValueError, 'main.tscn'):
            self.update()
        other = plan_change(self.store, self.game, self.sources[1235], 'second')
        other.commit()
        self.assertNotEqual(other.scene_path, self.first.scene_path)
        self.assertEqual(file.read_text(), 'manual')

    def test_edit_between_final_review_and_file_publication_survives(self):
        change = self.update()
        before = self.first.record.read_bytes()
        original = inventory(self.first.folder)
        edited = next(name for name in change.changes if name in change.old)

        def save_locally(folder, stage, changes, **options):
            (folder / edited).write_bytes(b'local')
            publish_files(folder, stage, changes, **options)

        with patch('pixels.output.publish_files', save_locally), self.assertRaisesRegex(ValueError, 'changed'):
            change.commit()
        self.assertEqual(self.first.record.read_bytes(), before)
        self.assertEqual((self.first.folder / edited).read_bytes(), b'local')
        for name in original:
            if name != edited:
                self.assertEqual((self.first.folder / name).read_bytes(), (self.sources[1234] / name).read_bytes())

    def test_failed_registration_rolls_back_changed_and_removed_files(self):
        # A replacement may shrink a pack, or add a file during the same transaction.
        old = self.first.folder / 'a0/PixelPlanets-LICENSE.txt'
        license_file = self.sources[1235] / 'a0/PixelPlanets-LICENSE.txt'
        license_file.rename(license_file.with_name('new-license.txt'))
        change = self.update()
        original = inventory(self.first.folder)
        record = self.first.record.read_bytes()
        with patch('studio_publish.write_json_atomic', side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                change.commit()
            new = plan_change(self.store, self.game, self.sources[1235], 'new')
            with self.assertRaises(PermissionError):
                new.commit()
            self.assertFalse(new.folder.exists())
        self.assertEqual(inventory(self.first.folder), original)
        self.assertEqual(self.first.record.read_bytes(), record)
        self.assertTrue(old.exists())
        self.assertTrue(change.commit())
        self.assertFalse(old.exists())

    def test_stale_game_and_untracked_changes(self):
        change = self.update()
        other = self.root / 'moved'
        self.game.rename(other)
        shutil.copytree(other, self.game)
        self.assertEqual(list(connections(self.store, self.game)), [])
        with self.assertRaises(ValueError):
            change.commit()
        with self.assertRaises(ValueError):
            plan_change(self.store, other, self.sources[1235], 'other', link=change.before)
        with self.assertRaises(ValueError):
            plan_change(self.store, other, self.sources[1235], 'other', link=dict(change.before, slot='..'))
