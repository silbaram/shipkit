"""Portable 2D deliveries and Studio's local result pointers, without a renderer."""
from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shipkit'))

from pixels import delivery, orbits, scenes, systems
from studio_delivery import GameExport
from studio_results import History, Result, inspect_result


class StudioResults(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.out = self.root / '결과 폴더'
        self.out.mkdir()
        self.cache = self.root / 'studio/recent.json'

    def test_local_index_is_bounded_and_relocatable(self):
        self.cache.parent.mkdir()
        self.cache.write_text('broken', 'utf8')
        history = History(self.cache)
        self.assertEqual(history.entries, [])
        with patch.object(history, 'LIMIT', 3):
            for index in range(5):
                item = Result('ships', self.out / f'ship{index}.json', f'ship{index}',
                              source=self.root / '원본 함선.glb')
                history.remember(item)
        moved = Result('ships', self.root / '다른 폴더/ship4.json', 'ship4', source=item.source)
        history.remember(moved, item)
        history.remember(moved)
        data = json.loads(self.cache.read_text('utf8'))
        data['results'].extend([None, {'kind': 'other'}, {'kind': 'bundle', 'path': '../unsafe'}])
        self.cache.write_text(json.dumps(data), 'utf8')
        reopened = History(self.cache)
        self.assertEqual(reopened.entries, history.entries)
        self.assertEqual([item.name for item in reopened.entries], ['ship4', 'ship3', 'ship2'])
        self.assertFalse(list(self.out.iterdir()))

    def test_history_retries_same_result_after_a_write_error(self):
        errors = []
        history = History(self.cache, errors.append)
        item = Result('ships', self.out / 'fighter.json', 'fighter')
        with patch.object(Path, 'replace', side_effect=PermissionError('busy')):
            history.remember(item)
        self.assertEqual(len(errors), 1)
        self.assertEqual(list(self.cache.parent.iterdir()), [])
        history.remember(item)
        self.assertEqual(History(self.cache).entries, [item])

    def test_live_seed_survives_missing_or_mismatched_source(self):
        original = self.out / 'source.spec.json'
        data = dict(type='Islands', seed=1021, pixels=64, extended_seed=True)
        original.write_text(json.dumps(data), 'utf8')
        scenes.backdrop(original, self.out, 'planet')
        for source in (dict(data, extended_seed=False), None):
            if source is None:
                original.unlink()
            else:
                original.write_text(json.dumps(source), 'utf8')
            _, (restored, full) = inspect_result(self.out / 'planet.tscn')
            self.assertFalse(full)
            self.assertIs(restored['extended_seed'], True)
            self.assertEqual(restored['seed'], 1021)

    def test_source_free_live_and_clean_versioned_game_pack(self):
        original = self.out / 'source.spec.json'
        original.write_text(json.dumps(dict(type='Gas giant 2', pixels=512, seed=13, turn_seconds=0)), 'utf8')
        scenes.backdrop(original, self.out, 'planet')
        (self.out / 'pixel.log').write_text('studio trace', 'utf8')
        (self.out / 'Planets/unrelated.gd').write_text('unrelated', 'utf8')
        path = self.out / 'planet.tscn'
        item, (data, full) = inspect_result(path)
        self.assertTrue(full)
        self.assertEqual(data['turn_seconds'], 0)
        History(self.cache).remember(item)
        parent = self.root / '게임 배포'
        for i in range(2):
            job = GameExport(item, parent, self.cache.parent)
            try:
                job.process.wait(timeout=15)
                folder = job.result()
            finally:
                job.temp.cleanup()
            self.assertEqual(folder.name, 'backdrop-Gas_giant_2-13' + ('-2' if i else ''))
            self.assertTrue((folder / 'PixelPlanets-LICENSE.txt').is_file())
            notice = (folder / 'CREDITS.txt').read_text('utf8')
            self.assertIn('Deep-Fold', notice)
            self.assertNotIn('CC BY', notice)
            self.assertTrue((folder / 'Planets/Rivers/Rivers.tscn').is_file())
            self.assertFalse((folder / 'Planets/unrelated.gd').exists())
            self.assertFalse(list(folder.rglob('*.json')))
            self.assertFalse(list(folder.rglob('*.log')))
            _, (basic, recovered) = inspect_result(folder / 'planet.tscn')
            self.assertFalse(recovered)
            self.assertEqual(basic, data)
        self.assertEqual(len(list(parent.iterdir())), 2)
        with self.assertRaises(ValueError):
            GameExport(item, self.out, self.cache.parent)

    def test_missing_runtime_file_and_late_cancel_publish_nothing(self):
        path = self.out / 'planet.tscn'
        path.write_text('path="planet_live.gd"', 'utf8')
        item = Result('backdrop', path, 'Star', 21)
        parent = self.root / '게임'
        with self.assertRaises(FileNotFoundError):
            delivery.copy_game_files(item.kind, path, parent)
        self.assertFalse(parent.exists())
        with patch('subprocess.Popen') as proc:
            proc.return_value.returncode = 0
            job = GameExport(item, parent, self.cache.parent)
            try:
                job.stage.mkdir()
                (job.stage / 'partial').touch()
                job.cancel()
                with self.assertRaises(RuntimeError):
                    job.result()
            finally:
                job.temp.cleanup()
        self.assertFalse(list(parent.iterdir()))

    def test_system_pack_uses_only_saved_bodies_and_runtime_assets(self):
        data = orbits.create('sun', {'type': 'Star', 'pixels': 32})
        data = orbits.put(data, 'earth', {'type': 'Terran Wet', 'pixels': [16, 32]}, 150)
        data = orbits.put(data, 'moon', {'type': 'Asteroid', 'pixels': 16}, 35, around='earth')
        (self.out / 'system.json').write_text(json.dumps(data), 'utf8')
        systems._sys_write_scene(self.out, data)
        for script in ('planet_sprite.gd', 'planet_lit.gdshader', 'orbit.gd', 'PixelPlanets-LICENSE.txt'):
            (self.out / script).touch()
        for body in orbits.ordered(data):
            name, settings = body['name'], body['spec']
            folder = self.out / name
            folder.mkdir()
            (folder / f'{name}.tscn').touch()
            (folder / 'user.txt').touch()
            sizes = []
            for px in ([16, 32] if name == 'earth' else [settings['pixels']]):
                cell = 2 * px if name == 'sun' else px
                png = f'{name}_{px}.png'
                normal = f'{name}_{px}_normal.png' if settings.get('normal_map') else None
                sizes.append(dict(image=png, pixels=px, cell=cell, normal_map=normal))
                for image in filter(None, (png, normal)):
                    (folder / image).write_bytes(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR' + cell.to_bytes(4, 'big') * 2)
            meta = dict(frames=1, columns=1, rows=1, fps=10, sizes=sizes)
            (folder / (name + '.json')).write_text(json.dumps(meta), 'utf8')
        target = self.root / 'game'
        item, payload = inspect_result(self.out / 'system.tscn')
        self.assertEqual(payload, data)
        # Normal maps must accept the same directory aliases as the colour sheets.
        delivery.copy_game_files(item.kind, self.out / 'earth' / '..' / item.path.name, target)
        self.assertTrue((target / 'earth/earth_32_normal.png').exists())
        self.assertEqual(len(list(target.rglob('*.tscn'))), 4)
        self.assertFalse(list(target.rglob('*.json')))
        self.assertFalse(list(target.rglob('user.txt')))
        meta['sizes'][0]['image'] = '../outside.png'
        (folder / (name + '.json')).write_text(json.dumps(meta), 'utf8')
        with self.assertRaises(ValueError):
            delivery.copy_game_files(item.kind, item.path, self.root / 'unsafe')
        self.assertFalse((self.root / 'unsafe').exists())
