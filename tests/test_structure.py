"""Integration boundaries between the CLI, the generator and Godot templates."""
import ast
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'shipkit'))
from commands import cli, fleet
from godot_pack import project
from godot_pack.project import godot_project


class ModuleBoundaries(unittest.TestCase):
    def test_shared_code_does_not_import_its_callers(self):
        # Local imports count too. Moving an import inside a function can hide a cycle at startup.
        callers = {
            'geometry': {'shipspec', 'roles', 'balance', 'export', 'checks'},
            'validation': {'assembly', 'balance', 'export', 'checks'},
            'godot_pack': {'commands', 'shipkit'},
            'studio_views': {'studio_ui', 'studio_gallery', 'commands'},
        }
        for package, forbidden in callers.items():
            for path in (ROOT / 'shipkit' / package).rglob('*.py'):
                with self.subTest(module=path.name):
                    tree = ast.parse(path.read_text('utf8'), filename=str(path))
                    imports = set()
                    for node in ast.walk(tree):
                        if isinstance(node, ast.Import):
                            imports.update(alias.name.split('.')[0] for alias in node.names)
                        elif isinstance(node, ast.ImportFrom) and not node.level:
                            imports.add(node.module.split('.')[0])
                    self.assertFalse(imports & forbidden, f'{package} depends on {imports & forbidden}')


class CommandBoundaries(unittest.TestCase):
    def test_3d_settings_and_recent_work_without_pixel_tools(self):
        program = """
import sys
sys.modules['pixels'] = None
import shipkit, studio, studio_files, studio_results
from commands import cli
from unittest.mock import patch
from pathlib import Path
design = studio.Design()
args = cli.parser().parse_args(design.args())
assert args.cmd == 'build' and args.seed == 0
ship = studio.Ship(design, Path('seed-0/game'))
with patch.object(studio, 'saved_ship', return_value=ship) as saved:
    result, reopened = studio_results.inspect_result(ship.folder / 'fleet.json')
    saved.assert_called_once_with(ship.folder.absolute().parent, 'game')
    assert result.kind == 'model' and reopened is ship
assert not {'tkinter', 'PIL', 'numpy', 'bpy'}.intersection(sys.modules)
"""
        subprocess.run([sys.executable, '-S', '-c', program], cwd=ROOT, check=True)

    def test_lightweight_imports(self):
        # Start clean even when the test runner has already imported bpy or Tk.
        program = """
import sys
import shipkit
from commands import cli
from geometry import blueprint
import studio
cli.parser().parse_args(['proto', '--pack', 'game'])
assert not {'bpy', 'bmesh', 'tkinter', 'numpy'}.intersection(sys.modules)
"""
        subprocess.run([sys.executable, '-S', '-c', program], cwd=ROOT, check=True)

    def test_seed_forwarded_to_both_profiles(self):
        with tempfile.TemporaryDirectory() as root, redirect_stdout(StringIO()):
            parser = cli.parser()
            args = parser.parse_args(['build', '--roles', 'fighter', '--seed', '0',
                                      '--wear', '--out', root])
            names, _ = fleet.prepare(args)
            build = Mock(side_effect=[1, 0])
            self.assertEqual(fleet.build_both(args, names, build), 1)
            calls = [parser.parse_args(['build', *call.args[0]]) for call in build.call_args_list]
            self.assertEqual([c.profile for c in calls], ['game', 'hi'])
            for call in calls:
                self.assertEqual((call.roles, call.seed, call.out), ('fighter', 0, root))
                self.assertTrue(call.wear)
                self.assertIsNone(call.per_role)


class ProjectAssembly(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(redirect_stdout(StringIO()))
        self.out = self.root / 'project'
        self.pack = self.root / 'pack'

    def args(self, *extra):
        return cli.parser().parse_args(['proto', '--out', str(self.out), *extra])

    def test_source_paths_rejected_before_asset_work_or_writes(self):
        source = self.root / 'godot'
        for template in project.PROJECTS.values():
            folder = source / template.folder
            folder.mkdir(parents=True)
            (folder / 'project.godot').write_text(template.folder, encoding='utf8')
        (source / 'examples').mkdir()

        def snapshot():
            return {p.relative_to(self.root): p.read_bytes() if p.is_file() else None
                    for p in self.root.rglob('*')}

        original = snapshot()
        build = Mock()
        with patch.object(project, 'ROOT', self.root), patch.object(project, 'GODOT', source), \
                patch.object(project, 'prepare_backdrop') as prepare:
            for command in project.PROJECTS:
                for dest in (source / 'prototype', source / 'benchmark',
                             source / 'examples', source, self.root, source / 'addons/shipkit/output'):
                    with self.subTest(command=command, output=dest), redirect_stdout(StringIO()) as text:
                        args = cli.parser().parse_args([command, '--out', str(dest / 'tmp' / '..')])
                        self.assertEqual(godot_project(args, command, build), 1)
                        self.assertIn('--out', text.getvalue())
                        self.assertIn(str(self.root / 'out' / command), text.getvalue())
                        self.assertEqual(snapshot(), original)
            prepare.assert_not_called()
        build.assert_not_called()

    def test_separate_output_still_refreshes_inside_template(self):
        source = self.root / 'godot'
        folder = source / 'prototype'
        folder.mkdir(parents=True)
        (folder / 'project.godot').write_text('original', encoding='utf8')
        out = folder / 'test-project'
        with patch.object(project, 'GODOT', source):
            target = project.project_output(out, 'proto')
            template = project.Template('prototype', 1, '', '', examples=())
            with self.assertRaisesRegex(ValueError, 'own source'):
                project.install_template(template, out / '..', None)
            for _ in range(2):
                project.install_template(template, target, None)
        self.assertEqual((out / 'project.godot').read_text('utf8'), 'original')
        self.assertFalse((out / out.name).exists())

    def test_invalid_pack_does_not_start_build_or_write_project(self):
        build = Mock()
        args = self.args('--pack', str(self.pack))
        self.assertEqual(godot_project(args, args.cmd, build), 1)
        build.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_installation_does_not_reuse_its_own_backdrop_as_input(self):
        args = self.args('--backdrop', str(self.out / 'backdrop'))
        self.assertEqual(godot_project(args, args.cmd, Mock()), 1)
        self.assertFalse(self.out.exists())

    def test_build_failure_propagates(self):
        args = self.args('--roles', 'fighter', '--per-role', '2')
        build = Mock(return_value=7)
        self.assertEqual(godot_project(args, args.cmd, build), 7)
        build.assert_called_once()
        command = build.call_args.args[0]
        self.assertEqual(command[:-1], ['--profile', 'game', '--per-role', '2', '--roles', 'fighter', '--out'])
        staging = Path(command[-1])
        self.assertEqual(staging.name, 'ships')
        self.assertFalse(staging.is_relative_to(self.out))
        self.assertFalse(staging.exists())
        self.assertFalse(self.out.exists())

    def test_refresh_includes_nested_resources_and_keeps_local_files(self):
        self.pack.mkdir()
        (self.pack / 'fighter_01.glb').write_bytes(b'model')
        build = Mock()
        first = self.args('--pack', str(self.pack))
        self.assertEqual(godot_project(first, first.cmd, build), 0)
        local_files = ('ui/local.gd', 'flight/dust.gdshader.uid', '.godot/local.cfg',
                       'addons/shipkit/local.gd')
        for name in local_files:
            path = self.out / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('local', encoding='utf8')
        args = self.args('--pack', str(self.pack), '--renderer', 'mobile')
        self.assertEqual(godot_project(args, args.cmd, build), 0)
        build.assert_not_called()
        for name in local_files:
            self.assertEqual((self.out / name).read_text('utf8'), 'local')
        self.assertEqual((self.out / 'ships/game/fighter_01.glb').read_bytes(), b'model')
        self.assertIn('renderer/rendering_method="mobile"', (self.out / 'project.godot').read_text('utf8'))
        source = ROOT / 'godot/prototype'
        for name in ('ui/hud.gd', 'battle/formation.gd', 'flight/dust.gdshader'):
            self.assertEqual((self.out / name).read_bytes(), (source / name).read_bytes())
        for script in self.out.rglob('*.gd'):
            for name in re.findall(r'preload\("res://([^"]+)"\)', script.read_text('utf8')):
                self.assertTrue((self.out / name).is_file(), f'{script} needs {name}')
