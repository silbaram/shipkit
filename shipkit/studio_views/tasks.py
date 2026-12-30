"""Consistent task feedback, recovery actions and on-demand logs for Studio."""
import json
import tkinter as tk
from tkinter import messagebox
from tkinter.scrolledtext import ScrolledText

from .widgets import ACCENT, BG, DANGER, FIELD, FONT, MUTED, WARN, WHITE, button, label

from studio_i18n import language, tr


def diagnostic_task(exc, action=None):
    """Route missing tools to their own checks. Keep input and renderer failures separate."""
    text = str(exc)
    if isinstance(exc, PermissionError) or any(s in text for s in ('Permission denied', 'WinError 5', '액세스가 거부')):
        return None
    if any(s in text for s in ("No module named 'bpy'", "No module named 'bmesh'", 'bpy가 필요',
                               'bpy is required', 'while importing bpy')):
        return 'build'
    if any(s in text for s in ('GODOT 실행 파일', 'GODOT not found', 'Godot 4가 필요',
                               'GODOT executable', 'Godot 4 is required')):
        return 'ships' if action == 'ships' else 'planet'
    # Worker.result keeps the error line, which can name a version before the install hint.
    if any(s in text for s in ('Node.js 20', '슬라이스 제작용 ply2d', 'ply2d 설치', 'ply2d 설정 파일',
                               'ply2d@', 'Install ply2d', 'ply2d configuration')):
        return 'stack'
    if any(s in text for s in ('NumPy와 Pillow', 'NumPy and Pillow', "No module named 'PIL", "No module named 'numpy",
                                'while importing _imaging', 'numpy.core.multiarray failed to import')):
        return 'images'
    return None


def guidance(exc):
    if isinstance(exc, json.JSONDecodeError):
        return tr('Invalid JSON. Check the syntax at line {0}, column {1}.', exc.lineno, exc.colno)
    if isinstance(exc, UnicodeDecodeError):
        return tr('Cannot read this file. Save it as UTF-8 and try again.')
    text = str(exc)
    if isinstance(exc, PermissionError) or any(t in text for t in ('Permission denied', 'WinError 5', '액세스가 거부')):
        return tr('Check write permissions. Select a writable folder and try again.')
    task = diagnostic_task(exc)
    if task == 'build':
        return tr('Cannot load Blender (bpy) to build ships. Check the full installation.')
    if task == 'planet':
        return tr('Cannot find Godot 4. Check the GODOT environment variable or the out/tools/godot folder.')
    if task == 'images':
        return tr('Image processing requires NumPy and Pillow in the environment running Studio.')
    if task == 'stack':
        return tr('Creating slices requires Node.js 20 or later and ply2d. Check the installation.')
    if isinstance(exc, FileNotFoundError) or 'No such file' in text:
        if '.glb' in text.lower():
            return tr('GLB file missing. Select the external GLB again or rebuild the 3D model.')
        return tr('File missing. Check the source and destination, then try again.')
    if 'a backdrop has one size' in text:
        return tr('Enter a single live scene size from 16 to 4096 px.')
    if text.startswith(('expected a planet spec object', 'type must be one of:')):
        return tr('Choose a planet settings JSON file with a valid planet type.')
    for key, hint in [('PixelPlanets 2D system', tr('Choose the 2D system folder containing system.json. 3D backdrops cannot be opened here.')),
                      ('system already exists', tr('Use Open to load an existing system. Save a new system in its own folder.')),
                      ('duplicate name', tr('Name in use. Check the spelling and capitalization.')),
                      ('cyclic orbit', tr('A body cannot orbit itself or its satellites. Choose another parent.')),
                      ('orbit node name', tr('This name conflicts with an orbit node. Choose another name.')),
                      ('StarLight is reserved', tr('StarLight is reserved for the light. Rename the central body.')),
                      ('missing or edited spec', tr('Planet settings are missing or changed on disk. Check the saved settings first.')),
                      ('output already exists', tr('A file with this name exists. Choose another name.')),
                      ('--orbit must', tr('Enter an orbit radius greater than zero.')),
                      ('invalid diameter', tr('Enter a positive diameter or leave it blank.')),
                      ('invalid period', tr('Enter the period in seconds.')),
                      ('invalid phase', tr('Enter the phase in degrees.'))]:
        if key in text:
            return hint
    if 'turn_seconds' in text:
        return tr('Enter the rotation period in seconds. Use 0 to stop rotation.')
    if 'pixels lists a size twice' in text:
        return tr('Remove duplicate sizes.')
    if 'pixels must be' in text:
        maximum = 4096 if '16 to 4096' in text else 2048
        return tr('Enter a whole number from 16 to {0} px.', maximum)
    if 'past Godot' in text:
        return tr('The sheet exceeds 16384 px. Reduce size or frames, or adjust columns.')
    for field, hint in [('export.frames', tr('Enter a whole number from 1 to 256 for frames.')),
                        ('export.columns', tr('Enter at least one column using a whole number.')),
                        ('export.fps', tr('Enter an FPS greater than 0 and at most 60.')),
                        ('seed must be', tr('Enter a whole number with an absolute value below 2⁵³ for the planet seed.'))]:
        if field in text:
            return hint
    if 'Godot 실행 오류' in text or 'Godot failed' in text:
        return tr('Godot could not process the scene. Open Details to check source files and rendering errors.')
    if isinstance(exc, ValueError) and text and (language() == 'en' or any('가' <= c <= '힣' for c in text)):
        return text[:400]
    return tr('Check the inputs and output folder.\n\n') + text[:400]


class TaskStatus(tk.Frame):
    def __init__(self, bar, cancel):
        super().__init__(bar, bg=BG)
        self.cancel = button(self, tr('Cancel task'), cancel)
        self.message = label(self, tr('●   Ready'), 13, ACCENT, True, wraplength=266, justify='right')
        self.message.pack(anchor='e')
        self.actions = tk.Frame(self, bg=BG)
        self.on_check = None
        self.check = button(self.actions, tr('Check tools'), self.inspect)
        self.check.config(pady=2, padx=6, fg=WARN)
        self.detail = button(self.actions, tr('Details'), self.show_log)
        self.retry = button(self.actions, tr('Retry'), self.repeat)
        for btn in (self.detail, self.retry):
            btn.config(pady=2, padx=7)
            btn.pack(side='left', padx=(5, 0))
        self.retry.config(fg=ACCENT)
        self.clear()

    def clear(self):
        self.log = self.reason = self.retry_action = None
        self.check_task = None
        self.check.pack_forget()
        self.actions.pack_forget()
        self.cancel.pack_forget()
        self.message.config(wraplength=266)

    def prepare(self):
        self.clear()
        self.message.config(text=tr('Preparing'), fg=ACCENT)

    def running(self, action):
        self.clear()
        self.message.config(wraplength=146)
        self.cancel.config(text=tr('Cancel {0}', action.lower()), state='normal')
        self.cancel.pack(side='left', before=self.message, padx=(0, 10))
        self.message.pack(side='right')

    def progress(self, job, prefix=''):
        if job.cancelled:
            self.cancel.config(state='disabled')
        self.message.config(text=tr('{0}{1}  ·  {2}s', prefix, job.phase, job.elapsed), fg=WARN if job.cancelled else ACCENT)

    def complete(self, text, job=None):
        self.clear()
        self.message.config(text=text + (tr('  ·  {0}s', job.elapsed) if job else ''), fg=ACCENT)

    def recover(self, retry, job=None, exc=None):
        self.clear()
        self.retry_action = retry
        self.log = job.log if job else None
        self.reason = str(exc) if exc is not None else tr('Task canceled by user.')
        state = tr('Task failed') if exc is not None else tr('Canceled')
        elapsed = tr('  ·  {0}s', job.elapsed) if job else ''
        self.message.config(text=state + elapsed, fg=DANGER if exc is not None else WARN)
        self.message.pack(side='top', anchor='e')
        self.actions.pack(anchor='e', pady=(3, 0))
        if exc is not None:
            self.check_task = diagnostic_task(exc, getattr(job, 'action', None))
            prompt = tr('Fix the problem and click Retry.')
            if self.check_task and self.on_check:
                self.check.pack(side='left', before=self.detail)
                prompt = tr('Open Check tools for setup instructions, then click Retry.')
            messagebox.showerror(tr('Task failed'), guidance(exc) + '\n\n' + prompt, parent=self)

    def inspect(self):
        if self.on_check and self.check_task:
            self.on_check(self.check_task, self.repeat)

    def repeat(self):
        if self.retry_action:
            self.retry_action()

    def show_log(self):
        text = self.reason
        if self.log:
            text += f'\n\n{self.log}\n\n'
            try:
                text += self.log.read_text('utf8', errors='replace')
            except OSError as exc:
                text += tr('Cannot read the task log.\n{0}', exc)
        win = tk.Toplevel(self, bg=BG)
        win.title(tr('Task details'))
        win.transient(self.winfo_toplevel())
        view = ScrolledText(win, width=86, height=24, wrap='word', bg=FIELD, fg=WHITE,
                            selectbackground=MUTED, font=(FONT, -13), padx=10, pady=10)
        view.pack(fill='both', expand=True, padx=12, pady=12)
        view.insert('1.0', text)
        view.config(state='disabled')
        button(win, tr('Close'), win.destroy).pack(anchor='e', padx=12, pady=(0, 12))
        win.bind('<Escape>', lambda _: win.destroy())
        win.grab_set()
        return view
