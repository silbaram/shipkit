"""Format the shared tool checks for terminal users."""
import platform
import sys

from studio_i18n import tr
from tool_checks import TASKS, PROBES, hint, package_hint, probe

DEFAULT = ('studio', 'build', 'images')


def register(sub):
    parser = sub.add_parser('doctor', help='check the environment without installing anything',
                            description='Report all tools. By default only studio, build and images affect the exit code.')
    parser.add_argument('--only', choices=TASKS, nargs='+',
                        help='check only the selected tasks and fail if any is unavailable')


def run(only=None):
    print(f'Python {platform.python_version()} ({64 if sys.maxsize > 2**32 else 32}-bit)  {sys.executable}')
    selected = only or TASKS
    needed = {tool for key in selected for tool in TASKS[key][1]}
    required = {tool for key in (only or DEFAULT) for tool in TASKS[key][1]}
    if 'bpy' in needed:
        print('3D 설치 기준  Python 3.13 (64-bit), bpy 5.3.1')
    failed = set()
    for tool in PROBES:
        if tool not in needed:
            continue
        result = probe(tool)
        if result.problem:
            failed.add(tool)
            status = 'FAIL' if tool in required else 'OPTIONAL'
            print(f'[{status}] {tool}  {result.problem}')
            if action := hint(tool):
                print(f'  {action}')
        else:
            print(f'[OK] {tool}  {result.version}')
    if failed & {'bpy', 'NumPy', 'Pillow'}:
        print('\n' + package_hint(failed, only))
    print('\n작업별 도구 확인')
    for key, (label, tools) in TASKS.items():
        if key in selected:
            missing = ', '.join(tool for tool in tools if tool in failed)
            print(f'  {key:7} {tr(label)}  ' + (f'필요한 도구  {missing}' if missing else 'OK'))
    return int(bool(required & failed))
