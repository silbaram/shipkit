"""Godot template assembly. Only the CLI decides how to start a Blender build."""
from dataclasses import dataclass
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import credits
from . import managed
from .assets import DEFAULT_SKY, ROOT, bench_backdrop, prepare_backdrop
from .ships import copy_pack, ship_files

GODOT = ROOT / 'godot'
RENDERERS = ('forward_plus', 'mobile', 'gl_compatibility')


@dataclass(frozen=True)
class Template:
    folder: str
    per_role: int
    help: str
    auto_hint: str
    examples: tuple = ('ship_lights.gd', 'turret_aim.gd')


PROJECTS = {
    'bench': Template('benchmark', 3,
                      'a Godot benchmark project: scene, add-on, light example and a game pack',
                      'prints the results'),
    'proto': Template('prototype', 6,
                      'a Godot fleet battle prototype: scenes, add-on, examples and a game pack '
                      '(6 per role: two ships of each faction)',
                      'the computer plays both sides, prints the result'),
}


def project_output(path, kind):
    """Reject in-place copies before preparing assets or writing any project files."""
    managed.check_links(Path(path).absolute())
    out = Path(path).resolve()
    # Both commands install project.godot, examples, the add-on and backdrop scripts.
    # A bench install can overwrite the prototype just as easily as its own template.
    sources = [GODOT / template.folder for template in PROJECTS.values()]
    sources.extend((GODOT / 'examples', GODOT, ROOT))
    # The add-on is copied recursively. An output beneath it would become a source on refresh.
    trees = [ROOT / 'pixelplanets', GODOT / 'addons' / 'shipkit']
    if any(out.is_relative_to(tree.resolve()) for tree in trees) or any(out == src.resolve() for src in sources):
        raise ValueError(f'--out points to a Shipkit source directory: {out}. '
                         f'Choose a separate project folder, e.g. --out "{ROOT / "out" / kind}".')
    return out


def install_template(template, out, renderer):
    source = (GODOT / template.folder).resolve()
    out = Path(out).resolve()
    # This helper can also install a standalone template outside the CLI registry.
    if out == source:
        raise ValueError(f'Cannot install a template over its own source: {source}')
    for path in sorted(source.rglob('*')):
        relative = path.relative_to(source)
        if source in out.parents and out in path.parents:
            continue
        if relative.parts[0] == 'backdrop' or any(part.startswith('.') for part in relative.parts):
            continue
        if path.is_file() and path.suffix in {'.gd', '.tscn', '.godot', '.gdshader', '.gdshaderinc'}:
            dest = out / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest)
    if renderer:
        path = out / 'project.godot'
        keys = ('renderer/rendering_method=', 'renderer/rendering_method.mobile=')
        lines = path.read_text(encoding='utf8').splitlines(keepends=True)
        for i, line in enumerate(lines):
            if line.startswith(keys):
                lines[i] = line.split('=', 1)[0] + '="' + renderer + '"\n'
        path.write_text(''.join(lines), encoding='utf8')
    for name in template.examples:
        shutil.copyfile(GODOT / 'examples' / name, out / name)


def install_addon(out):
    source = GODOT / 'addons' / 'shipkit'
    target = out / 'addons' / 'shipkit'
    shutil.copytree(source, target, copy_function=shutil.copyfile,
                    ignore=shutil.ignore_patterns('.*', '*.uid', '*.import'))


def godot_project(a, kind, run_build):
    template = PROJECTS[kind]
    try:
        out = project_output(a.out, kind)
        before = managed.inspect(out, kind)
        for flag, value in (('--backdrop', a.backdrop), ('--pack', a.pack)):
            if value and Path(value).resolve().is_relative_to(out):
                raise ValueError(f'{flag} must be outside --out')
        files = ship_files(a.pack) if a.pack else []
        inventory, generated, layout = prepare_backdrop(a.backdrop, a.system_seed, a.body_seed)

        out.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=out.parent, prefix='.shipkit-') as temp:
            stage = Path(temp) / 'project'
            ships = stage / 'ships' / 'game'
            install_template(template, stage, a.renderer)
            install_addon(stage)
            bench_backdrop(inventory, stage, generated, layout)
            if a.pack:
                copy_pack(Path(a.pack), ships, files)
                origins = {credits.origin(ships / name) for name in files}
            else:
                rc = run_build(['--profile', 'game', '--per-role', str(a.per_role),
                                '--roles', a.roles, '--out', str(ships.parent)])
                if rc:
                    return rc
                files = ship_files(ships)
                origins = {'shipkit'}
            custom = a.backdrop and Path(a.backdrop).resolve() != DEFAULT_SKY.resolve()
            credits.write(stage, credits.parts('custom-project' if custom else 'project', origins))
            managed.publish(stage, out, kind, before)
    except (ValueError, OSError) as exc:
        print(f'{kind}: {exc}')
        return 1
    print(f'{kind}: {len(files)} ships -> {out}\n'
          f'  open {out / "project.godot"} in Godot 4.6 (the first open imports the ships), then Run (F5)\n'
          f'  or: godot --headless --import --path "{out}"   (once), then godot --path "{out}" -- --auto   ({template.auto_hint})')
    return 0
