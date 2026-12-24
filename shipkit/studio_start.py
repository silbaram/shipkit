"""First-use preference and tool status for Studio. No Tk objects cross threads."""
import json

import tool_checks
from studio_files import write_json_atomic


def preference(folder):
    path = folder / 'startup.json'
    try:
        data = json.loads(path.read_text('utf8'))
    except (OSError, ValueError):
        return None
    if isinstance(data, dict) and set(data) == {'show_welcome'} and type(data['show_welcome']) is bool:
        return data['show_welcome']
    return None


def should_open(folder, has_history):
    show = preference(folder)
    return not has_history if show is None else show


def remember(folder, show):
    path = folder / 'startup.json'
    current = preference(folder)
    if current == show:
        return
    if path.is_symlink() or (path.exists() and current is None):
        raise FileExistsError(f'기존 파일을 보존했습니다. {path}')
    folder.mkdir(parents=True, exist_ok=True)
    write_json_atomic(path, {'show_welcome': show})


def scan(queue, stopped, first, godot_path=None):
    """Check the requested task first. Studio itself has already started Tk."""
    priority = tool_checks.TASKS[first][1]
    for tool in dict.fromkeys((*priority, *tool_checks.PROBES)):
        if stopped.is_set():
            return
        if tool != 'Tkinter':
            queue.put(tool_checks.probe(tool, godot_path=godot_path))


def status(task, results):
    tools = tool_checks.TASKS[task][1]
    if any(tool not in results for tool in tools):
        return None
    return [tool for tool in tools if results[tool].problem]


def report(task, results):
    """Explain just this workflow, keeping commands selectable for manual use."""
    lines = []
    problems = set()
    for tool in tool_checks.TASKS[task][1]:
        result = results.get(tool)
        if not result:
            lines.append(f'{tool}  ·  확인 중…')
        elif result.problem:
            problems.add(tool)
            lines.append(f'{tool}  ·  확인 필요\n{result.problem}')
            hint = tool_checks.hint(tool)
            if hint:
                lines.append(hint)
        else:
            lines.append(f'{tool}  ·  {result.version}')
    if problems & {'bpy', 'Pillow', 'NumPy'}:
        lines.append('프로젝트 폴더에서 설치 환경을 확인하세요.')
        lines.append(tool_checks.package_hint(problems, [task]))
    if 'Godot' in problems:
        lines.append('‘Godot 지정’으로 이번 실행에 사용할 Godot 4를 고르세요. '
                     '환경 변수를 사용한다면 실제 경로로 바꾸고 같은 터미널에서 Studio를 다시 여세요. '
                     'Windows에서는 out/tools/godot 폴더에 Godot_v4로 시작하는 실행 파일을 두어도 됩니다.')
    elif 'Node.js' in problems:
        lines.append('Node.js를 새로 설치했다면 Studio를 다시 여세요.')
    if task == 'stack':
        lines.append('자유 회전 미리보기에는 Godot 4도 필요합니다. 이미 내보낸 장면은 Node.js 없이 실행됩니다.')
    elif task == 'planet':
        lines.append('노멀맵을 만들 때는 이미지 처리 도구도 확인하세요. 실시간 배경 파일은 Godot 없이 만들 수 있습니다.')
    return '\n\n'.join(lines)
