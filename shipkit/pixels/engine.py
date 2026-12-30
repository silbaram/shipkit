"""Local project, optional dependencies and Godot process boundary."""
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from studio_i18n import tr

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / 'pixelplanets'


def report_stage(text):
    if os.environ.get('SHIPKIT_STUDIO') == '1':
        print('[studio]', text, flush=True)


def _portable_version(exe):
    """Sort portable builds numerically, preferring the GUI at the same version."""
    match = re.match(r'Godot_v4(?:\.(\d+))?(?:\.(\d+))?', exe.name, re.I)
    minor, patch = (int(part or 0) for part in match.groups())
    name = exe.name.lower()
    return minor, patch, '-stable' in name, not name.endswith('_console.exe'), name


def godot():
    requested = os.environ.get('GODOT')
    if requested:
        path = shutil.which(requested)
        if not path:
            raise ValueError(tr('GODOT executable not found. {0}', requested))
        return path
    path = shutil.which('godot4') or shutil.which('godot')
    if path:
        return path
    # Optional portable installation in a dedicated directory.
    for exe in sorted((ROOT / 'out/tools/godot').glob('Godot_v4*.exe'), key=_portable_version, reverse=True):
        if exe.is_file():
            return str(exe)
    raise ValueError(tr('Godot 4 is required. Set GODOT to the full path of the executable.'))


def require_images():
    try:
        import numpy
        import PIL.Image
    except ImportError as exc:
        raise ValueError(tr('Image processing requires NumPy and Pillow. Run python -m pip install numpy Pillow')) from exc


def asset_name(value):
    if (not isinstance(value, str) or not re.fullmatch(r'[\w-]+', value)
            or (hasattr(os.path, 'isreserved') and os.path.isreserved(value))):
        raise ValueError(tr('Use letters, numbers, underscores or hyphens in asset names. {0!r}', value))
    return value


def output_folder(folder):
    out = Path(folder).resolve()
    if out == ROOT or any(s == out or s in out.parents for s in
                          (PROJECT, ROOT / 'shipkit', ROOT / 'godot', ROOT / 'backdrop')):
        raise ValueError(tr('Choose an output folder separate from the source. {0}', out))
    return out


def notice(out):
    shutil.copyfile(PROJECT / 'LICENSE', Path(out) / 'PixelPlanets-LICENSE.txt')


def _run(args, timeout):
    # Godot's Windows GUI executable can send errors only to the log.
    with TemporaryDirectory() as temp:
        log = Path(temp) / 'engine.log'
        cmd = [godot(), '--path', str(PROJECT), '--log-file', str(log), *args]
        if os.name != 'nt' and not os.environ.get('DISPLAY') and shutil.which('xvfb-run'):
            cmd = ['xvfb-run', '-a', *cmd]
        options = {}
        if os.name == 'nt':
            si = subprocess.STARTUPINFO()
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            si.wShowWindow = subprocess.SW_HIDE
            options.update(startupinfo=si, creationflags=subprocess.CREATE_NO_WINDOW)
        result = subprocess.run(cmd, capture_output=True, encoding='utf8', errors='replace',
                                timeout=timeout, **options)
        output = result.stdout + result.stderr
        if log.exists():
            output += log.read_text('utf8', errors='replace')
        if result.returncode or 'ERROR:' in output:
            raise ValueError(tr('Godot failed ({0})\n{1}', result.returncode, output[-2000:]))


def run_script(script, *args, timeout=300):
    # A dummy --headless renderer cannot read back a viewport.
    _run(['--audio-driver', 'Dummy', '--disable-vsync', '--windowed', '--position', '-32000,-32000',
          '--rendering-driver', 'opengl3', '--rendering-method', 'gl_compatibility',
          '-s', 'res://' + script, '--', *map(str, args)], timeout)


def editor(folder, spec=None):
    out = output_folder(folder)
    if spec:
        from .spec import read
        data = read(spec, allow_live=True)
        if Path(spec).resolve() == (out / 'planet.spec.json').resolve():
            raise ValueError(tr('Choose an output folder separate from the editor input.'))
    out.mkdir(parents=True, exist_ok=True)
    report_stage(tr('Preparing editor'))
    _run(['--headless', '--import'], 120)
    report_stage(tr('Editing planet'))
    args = [godot(), '--path', str(PROJECT), '--', str(out)]
    if spec:
        # Godot JSON.parse_string expects UTF-8 without a BOM.
        import json
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / 'input.json'
            source.write_text(json.dumps(data), encoding='utf8')
            args.append(str(source))
            if os.environ.get('SHIPKIT_STUDIO') == '1':
                args.append('--studio')
            return subprocess.call(args)
    return subprocess.call(args)
