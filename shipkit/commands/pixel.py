"""CLI for optional 2D authoring. Keep all rendering dependencies lazy."""
import json
import subprocess

from ship_projections import PROJECTIONS

STACK_QUALITY = ('low', 'standard', 'high', 'showcase')


def register(sub):
    root = sub.add_parser('pixel', help='create pixel planets, 2D systems and ship sprites')
    group = root.add_subparsers(dest='action', required=True)
    p = group.add_parser('editor', help='open the PixelPlanets visual editor')
    p.add_argument('spec', nargs='?')
    p.add_argument('--out', default='out/pixel/editor')
    group.add_parser('catalog', help='list planet types or palette slots').add_argument('type', nargs='?')
    p = group.add_parser('ramp', help='generate a palette from a hex colour')
    p.add_argument('hex')
    p.add_argument('count', type=int)
    p.add_argument('shift', nargs='?', type=float, default=.04)
    for action, help_text in [('validate', 'check a spec'), ('render', 'export PNG sheets and metadata'),
                              ('bundle', 'export a Godot Sprite2D'), ('backdrop', 'export a live shader scene')]:
        p = group.add_parser(action, help=help_text)
        p.add_argument('spec')
        if action == 'validate':
            p.add_argument('--live', action='store_true')
        else:
            p.add_argument('out')
        if action in ('bundle', 'backdrop'):
            p.add_argument('name', nargs='?')
        if action == 'backdrop':
            p.add_argument('--turn', type=float, help='seconds per rotation (overrides turn_seconds, default 120)')
    system = group.add_parser('system', help='edit a 2D planetary system').add_subparsers(dest='op', required=True)
    for op in ('new', 'show', 'add', 'remove'):
        p = system.add_parser(op)
        p.add_argument('folder')
        if op in ('new', 'add'):
            p.add_argument('spec')
        if op != 'show':
            p.add_argument('name', nargs='?' if op == 'new' else None)
        if op == 'add':
            p.add_argument('--around')
            p.add_argument('--orbit', type=float, required=True)
            p.add_argument('--period', type=float)
            p.add_argument('--phase', type=float)
            p.add_argument('--diameter', type=float)
    p = group.add_parser('ships', help='convert GLBs to directional sprite sheets')
    p.add_argument('inputs', nargs='+')
    p.add_argument('--out', required=True)
    p.add_argument('--mpp', type=float, default=.3)
    p.add_argument('--projection', choices=tuple(PROJECTIONS), default='top',
                   help='top (default), oblique, isometric (35.264°) or dimetric (30°, 2:1 tiles). '
                        'Both tile presets use 45° azimuth. Use a separate output folder per projection.')
    p.add_argument('--directions', type=int, help='defaults to 16 for top, 32 for other views')
    p.add_argument('--colors', type=int, default=16)
    p.add_argument('--supersample', type=int, default=8)
    p.add_argument('--no-outline', action='store_true')
    p = group.add_parser('stack', help='build or inspect a ply2d ship preview')
    p.add_argument('model')
    p.add_argument('--out', default='out/pixel/stack_cache', help='content-addressed preview cache')
    p.add_argument('--mpp', type=float, help='metres per pixel (default: first sheet or 0.3)')
    p.add_argument('--quality', choices=STACK_QUALITY, default='standard')
    p.add_argument('--view', action='store_true', help='drag to rotate in Godot')
    p.add_argument('--angle', type=float, default=0, help='initial clockwise degrees')
    p.add_argument('--sheet', action='append', help='compare a game sheet (once per projection)')
    p = group.add_parser('stack-pack', help='export continuously rotating Godot ship scenes')
    p.add_argument('inputs', nargs='+')
    p.add_argument('--out', required=True, help='empty game fleet folder')
    p.add_argument('--mpp', type=float, default=.3)
    p.add_argument('--cache', help='separate slice cache directory')
    p.add_argument('--sheet', help='verify one model against its existing sheet before export')
    p.add_argument('--quality', choices=STACK_QUALITY, default='standard')


def run(a, parser):
    from pixels import spec
    try:
        if a.action == 'catalog':
            return spec.catalog(a.type)
        if a.action == 'ramp':
            print(json.dumps(spec.ramp(a.hex, a.count, a.shift)))
            return 0
        if a.action == 'editor':
            from pixels.engine import editor
            return editor(a.out, a.spec)
        if a.action == 'ships':
            from pixels.ships import ships
            return ships(a)
        if a.action == 'stack':
            from pixels.stack import stack
            return stack(a)
        if a.action == 'stack-pack':
            from pixels.stack_pack import export_stacks
            return export_stacks(a.inputs, a.out, a.mpp, a.cache, a.quality, sheet=a.sheet)
        if a.action == 'system':
            from pixels.systems import system
            return system(a)
        if a.action == 'validate':
            spec.read(a.spec, live=a.live)
            print('ok')
            return 0
        if a.action == 'render':
            from pixels.render import render
            return render(a.spec, a.out)
        from pixels.scenes import bundle, backdrop
        if a.action == 'bundle':
            return bundle(a.spec, a.out, a.name)
        return backdrop(a.spec, a.out, a.name, a.turn)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        parser.error(f'pixel {a.action}: {exc}')
