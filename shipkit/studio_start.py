"""First-use preference and tool status for Studio. No Tk objects cross threads."""
import json

import tool_checks
from studio_files import write_json_atomic

from studio_i18n import tr


def _settings(folder):
    try:
        data = json.loads((folder / 'startup.json').read_text('utf8'))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict) or data.keys() - {'show_welcome', 'language'}:
        return {}
    if 'show_welcome' in data and type(data['show_welcome']) is not bool:
        return {}
    if data.get('language', 'en') not in ('en', 'ko'):
        return {}
    return data


def preference(folder):
    return _settings(folder).get('show_welcome')


def language(folder):
    return _settings(folder).get('language', 'en')


def should_open(folder, has_history):
    show = preference(folder)
    return not has_history if show is None else show


def remember(folder, show=None, *, language=None):
    path = folder / 'startup.json'
    current = _settings(folder)
    updated = current.copy()
    if show is not None:
        updated['show_welcome'] = show
    if language is not None:
        if language not in ('en', 'ko'):
            raise ValueError(language)
        updated['language'] = language
    if current == updated:
        return
    if path.is_symlink() or (path.exists() and not current):
        raise FileExistsError(tr('Kept the existing file. {0}', path))
    folder.mkdir(parents=True, exist_ok=True)
    write_json_atomic(path, updated)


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
            lines.append(tr('{0}  ·  Checking…', tool))
        elif result.problem:
            problems.add(tool)
            lines.append(tr('{0}  ·  Needs attention\n{1}', tool, result.problem))
            hint = tool_checks.hint(tool)
            if hint:
                lines.append(hint)
        else:
            lines.append(f'{tool}  ·  {result.version}')
    if problems & {'bpy', 'Pillow', 'NumPy'}:
        lines.append(tr('Check your installation in the project folder.'))
        lines.append(tool_checks.package_hint(problems, [task]))
    if 'Godot' in problems:
        lines.append(tr('Use “Choose Godot” to select Godot 4 for this session. If you set GODOT, use the full path and restart Studio in the same terminal. On Windows, you can also put an executable starting with Godot_v4 in out/tools/godot.'))
    elif 'Node.js' in problems:
        lines.append(tr('Restart Studio after installing Node.js.'))
    if task == 'stack':
        lines.append(tr('Free rotation also requires Godot 4. Exported scenes run without Node.js.'))
    elif task == 'planet':
        lines.append(tr('Check image tools for normal maps. You can create live backdrop files without Godot.'))
    return '\n\n'.join(lines)
