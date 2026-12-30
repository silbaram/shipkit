"""Parse the public CLI and route commands without importing a renderer."""
import argparse
import subprocess
import sys
from pathlib import Path

from profiles import ROLES, LOOK_OF
from godot_pack.project import PROJECTS, RENDERERS, godot_project
from . import doctor, fleet, pixel

CLI_PATH = Path(__file__).resolve().parents[2] / "shipkit.py"
SEED_EXAMPLE = 'python shipkit.py build --roles fighter --seed 1'


def seed_number(value):
    try:
        n = int(value)
    except ValueError:
        n = -1
    if n < 0:
        raise argparse.ArgumentTypeError(f'expected a non-negative integer, e.g. {SEED_EXAMPLE}')
    return n


def parser():
    ap = argparse.ArgumentParser(prog='shipkit')
    sub = ap.add_subparsers(dest='cmd', required=True)
    doctor.register(sub)
    pixel.register(sub)
    sub.add_parser('studio', help='open Shipkit Studio in English or Korean (optional Tkinter window)')
    b = sub.add_parser('build', help='build a fleet pack')
    b.add_argument('--profile', default='both', choices=['game', 'hi', 'both', 'ultra'],
                   help='both: game and hi (default). ultra (trial): 20-80k triangles (carriers, freighters and battleships up to 250k) and 4096 px textures for a few ships up close')
    b.add_argument('--per-role', type=int, help='seeds per role (default: 3)')
    b.add_argument('--seed', type=seed_number, metavar='N',
                   help='build only zero-based seed N per selected role, preserving batch numbers. '
                        'Uses a new folder under out/studio by default. Incompatible with --per-role and --only.')
    b.add_argument('--roles')
    b.add_argument('--part', help='override one part of a single --seed ship (miner drill or Vanguard fighter arm)')
    b.add_argument('--only', help='comma list like fighter_01,frigate_02')
    b.add_argument('--out')
    b.add_argument('--preview', nargs='?', const='small', choices=('small', 'studio'),
                   help='also render a preview PNG per ship (default 300 px, studio 480 px with transparency)')
    b.add_argument('--no-verify', action='store_true')
    b.add_argument('--no-balance', action='store_true', help='skip the balance check (ships as rolled)')
    b.add_argument('--look', choices=list(LOOK_OF), metavar='{vanguard,corsair,sovereign}',
                   help='every ship of this faction (vanguard = look regular: slate and off-white stealth plating; '
                        'corsair = outlaw: graphite, machinery, a one-sided ordnance boom; sovereign: white and gold, '
                        'smooth); default: the factions in turn (_01 vanguard, _02 corsair, _03 sovereign, ...)')
    b.add_argument('--embed-textures', action='store_true',
                   help='keep the textures inside each GLB (one self-contained file per ship) instead of sharing textures/')
    c = sub.add_parser('check', help='test role recipes'); c.add_argument('--per-role', type=int, default=15)
    c.add_argument('--roles')
    c.add_argument('--look', choices=list(LOOK_OF), help='test the specified faction only')
    for cmd in (b, c):
        cmd.add_argument('--variant', metavar='TYPE', help='interceptor, strike (fighter), escort, patrol (corvette), '
                         'early, refit, heavy, aa, missile, recon (larger combat ships), launch, service (carrier), '
                         'haul, fuel (cargo), bore, survey (miner), or all. Defaults to Vanguard frigates.')
        cmd.add_argument('--wear', action='store_true', help='apply faction-specific surface wear using vertex colors')
    c.add_argument('--contacts', metavar='CSV', help='write turret contacts excluded from the final layouts')
    q = sub.add_parser('quality', help='audit assembled ships and compare a fixed sample')
    q.add_argument('pack', help='primary pack folder containing fleet.json and GLBs')
    q.add_argument('--also', nargs='+', default=[], metavar='PACK', help='audit additional packs independently')
    q.add_argument('--baseline', metavar='JSON', help='compare the primary pack with a saved snapshot')
    q.add_argument('--rebuild', default='', metavar='NAMES', help='single-build comma-separated ship names or all in each pack')
    q.add_argument('--out', default='out/quality', help='report folder')
    v = sub.add_parser('verify', help='re-import GLBs of a pack folder')
    v.add_argument('dir')
    for kind, project in PROJECTS.items():
        k = sub.add_parser(kind, help='make ' + project.help)
        k.add_argument('--out', default=kind, help=f'new or empty folder, or a managed {kind} project '
                       'with no local edits to generated files (.shipkit-project.json)')
        k.add_argument('--per-role', type=int, default=project.per_role)
        k.add_argument('--roles', default=','.join(ROLES))
        k.add_argument('--pack', default='', help='copy the ships of a built game pack (e.g. out/game) instead of building one')
        k.add_argument('--system-seed', help='generate a star, 2-5 planets and their moons independently of --body-seed')
        bg = k.add_mutually_exclusive_group()
        bg.add_argument('--body-seed', help='regenerate the surfaces for this system (requires NumPy)')
        bg.add_argument('--backdrop', default='',
                       help='the space backdrop from a backdrop/bodies_test.py output folder (sky_nosun/, bodies/) instead '
                            'of the one in godot/benchmark/backdrop (seed shipkit-1, the owner\'s pick)')
        k.add_argument('--renderer', choices=RENDERERS,
                       help='Godot renderer on every platform (default: forward_plus on PC, mobile on phones)')
    return ap


def run_build(args):
    return subprocess.call([sys.executable, str(CLI_PATH), 'build', *args])


def main(argv=None):
    ap = parser()
    a = ap.parse_args(argv)
    if a.cmd == 'doctor':
        return doctor.run(a.only)
    if a.cmd == 'pixel':
        return pixel.run(a, ap)
    if a.cmd in PROJECTS:
        if a.system_seed is not None and a.backdrop:
            ap.error('--system-seed and --backdrop cannot be used together')
        return godot_project(a, a.cmd, run_build)
    if a.cmd == 'studio':
        from . import desktop
        return desktop.main()
    if a.cmd == 'verify':
        return fleet.verify(a.dir)
    if a.cmd == 'quality':
        import quality
        try:
            return quality.run(a)
        except (OSError, ValueError, KeyError, IndexError, TypeError, StopIteration) as exc:
            ap.error(f'quality: {exc or type(exc).__name__}')
    try:
        names, look = fleet.prepare(a)
    except (ValueError, OSError) as exc:
        direct = a.cmd == 'build' and a.seed is not None
        ap.error(f'{exc}. Example: {SEED_EXAMPLE}' if direct else str(exc))
    if a.cmd == 'check':
        return fleet.check(a, names, look)
    if a.profile == 'both':
        return fleet.build_both(a, names, run_build)
    return fleet.build(a, names, look)
