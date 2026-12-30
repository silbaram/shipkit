"""Tool discovery shared by the CLI and Studio. Never import the UI or a renderer here."""
from dataclasses import dataclass
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys

from studio_i18n import tr


ROOT = Path(__file__).resolve().parents[1]
TASKS = {
    'studio': ('Studio window', ('Tkinter',)),
    'build': ('Build 3D ships', ('bpy', 'NumPy')),
    'images': ('Image tools', ('NumPy', 'Pillow')),
    'ships': ('GLB → 2D sheet', ('NumPy', 'Pillow', 'Godot')),
    'planet': ('Planet tools', ('Godot',)),
    'stack': ('Create slices', ('NumPy', 'Pillow', 'Node.js', 'ply2d')),
}


def _output(command, timeout):
    result = subprocess.run(command, cwd=ROOT, capture_output=True, timeout=timeout,
                            encoding='utf8', errors='replace',
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if result.returncode or not result.stdout.strip():
        detail = (result.stderr.strip() or result.stdout.strip()).splitlines()
        raise ValueError(detail[-1][:300] if detail else f'exit code {result.returncode}')
    return result.stdout.strip().splitlines()[-1]


def _python(code):
    # Use this interpreter, including its site policy when run with python -S.
    flags = ['-S'] if sys.flags.no_site else []
    return _output([sys.executable, *flags, '-B', '-X', 'utf8', '-c', code], timeout=45)


def _godot(path=None):
    from pixels.engine import godot
    path = path or godot()
    version = _output([path, '--version'], timeout=10)
    if not re.match(r'^4\.\d+', version):
        raise ValueError(f'Godot 4 required, found {version} ({path})')
    return f'{version} ({path})'


def _node():
    from pixels.stack import node_runtime
    path, version = node_runtime()
    return f'{version} ({path})'


def _ply2d():
    from pixels.stack import VERSION, ply2d_package
    return f'{VERSION} ({ply2d_package()})'


PROBES = {
    'Tkinter': lambda: _python('import tkinter as tk; w=tk.Tk(); w.withdraw(); print(tk.TkVersion); w.destroy()'),
    'bpy': lambda: _python('import bpy, bmesh; print(bpy.app.version_string)'),
    'NumPy': lambda: _python('import numpy as np; np.zeros(1); print(np.__version__)'),
    'Pillow': lambda: _python('from PIL import Image; Image.new("RGBA", (1,1)); print(Image.__version__)'),
    'Godot': _godot,
    'Node.js': _node,
    'ply2d': _ply2d,
}


def package_hint(failed, only=None):
    """Offer one repair, preferring the existing project environment over global pip."""
    full = 'bpy' in failed
    if sys.prefix == sys.base_prefix:
        local = Path('bpyenv') / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
        if (ROOT / local).is_file() and (ROOT / 'bpyenv/pyvenv.cfg').is_file():
            args = ' --only ' + ' '.join(only) if only else ''
            return tr('Check again in the project environment.\n  .{0}{1} shipkit.py doctor{2}', os.sep, local, args)
        if os.name == 'nt':
            setup = r'.\setup.cmd' if full else r'.\setup.cmd --2d'
            return tr('Run in the project folder.  {0}', setup)
        return tr('Create a virtual environment and install the required packages. See docs/guide/README.en.md')
    if full and (sys.version_info[:2] != (3, 13) or sys.maxsize < 2**32):
        return tr('Install requirements.txt in a 64-bit Python 3.13 environment. See docs/guide/README.en.md')
    if os.name == 'nt':
        python = "& '" + sys.executable.replace("'", "''") + "'"
    else:
        python = shlex.quote(sys.executable)
    file = 'requirements.txt' if full else 'requirements-2d.txt'
    return f'{python} -m pip install -r {file}'


def hint(tool):
    return {
        'Tkinter': tr('Check Python’s Tcl/Tk component and the display connection.'),
        'Godot': (tr("Example  $env:GODOT = 'C:\\Tools\\Godot.exe'") if os.name == 'nt' else tr('Example  export GODOT=/path/to/godot4')),
        'Node.js': tr('Install Node.js 20 or later and reopen the terminal.'),
    }.get(tool)


@dataclass(frozen=True)
class Check:
    tool: str
    version: str = ''
    problem: str = ''


def probe(tool, *, godot_path=None):
    try:
        if tool == 'Godot' and godot_path:
            return Check(tool, version=_godot(godot_path))
        return Check(tool, version=PROBES[tool]())
    except (OSError, ValueError, ImportError, subprocess.TimeoutExpired) as exc:
        return Check(tool, problem=str(exc) or type(exc).__name__)
