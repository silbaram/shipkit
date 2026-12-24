"""Local project, optional dependencies and Godot process boundary."""
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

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
            raise ValueError(f'GODOT 실행 파일을 찾지 못했습니다. {requested}')
        return path
    path = shutil.which('godot4') or shutil.which('godot')
    if path:
        return path
    # Optional portable installation in a dedicated directory.
    for exe in sorted((ROOT / 'out/tools/godot').glob('Godot_v4*.exe'), key=_portable_version, reverse=True):
        if exe.is_file():
            return str(exe)
    raise ValueError('Godot 4가 필요합니다. GODOT 환경 변수에 실행 파일의 전체 경로를 지정하세요.')


def require_images():
    try:
        import numpy
        import PIL.Image
    except ImportError as exc:
        raise ValueError('이미지 처리에 NumPy와 Pillow가 필요합니다. python -m pip install numpy Pillow') from exc


def asset_name(value):
    if (not isinstance(value, str) or not re.fullmatch(r'[\w-]+', value)
            or (hasattr(os.path, 'isreserved') and os.path.isreserved(value))):
        raise ValueError(f'에셋 이름에는 글자, 숫자, _ 또는 -를 사용하세요. {value!r}')
    return value


def output_folder(folder):
    out = Path(folder).resolve()
    if out == ROOT or any(s == out or s in out.parents for s in
                          (PROJECT, ROOT / 'shipkit', ROOT / 'godot', ROOT / 'backdrop')):
        raise ValueError(f'소스와 다른 출력 폴더를 선택하세요. {out}')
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
            raise ValueError(f'Godot 실행 오류 ({result.returncode})\n{output[-2000:]}')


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
            raise ValueError('편집기 입력 설정과 다른 출력 폴더를 선택하세요.')
    out.mkdir(parents=True, exist_ok=True)
    report_stage('편집기 준비 중')
    _run(['--headless', '--import'], 120)
    report_stage('천체 편집 중')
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
