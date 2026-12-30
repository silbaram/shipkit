"""Studio's 2D handoff. Prepare in isolation before the user chooses any destination."""
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from pixels.engine import godot
from studio_game import GamePreview
from studio_publish import connection_label, connections, install_example, next_example, plan_change, project_info
from studio_scene import Asset, Layout
from .widgets import ACCENT, BG, FIELD, FONT, MUTED, PANEL, WARN, WHITE, button, label

from studio_i18n import tr

ERRORS = (OSError, RuntimeError, ValueError, TypeError, KeyError, IndexError, OverflowError)


def choose_stack(parent, path):
    """Resolve a multi-ship pack to one .tscn without touching the other ships."""
    if path.name != 'ships.json':
        return path
    import json
    if json.loads(path.read_text('utf-8-sig')).get('projection') != 'stack':
        return path
    from pixels.delivery import stack_entries
    entries, _ = stack_entries(path)
    if len(entries) == 1:
        return path.with_name(next(iter(entries)) + '.tscn')
    win = tk.Toplevel(parent, bg=PANEL, padx=16, pady=14)
    win.title(tr('Select a sliced ship'))
    win.transient(parent.winfo_toplevel())
    choice = ttk.Combobox(win, values=list(entries), state='readonly', width=30)
    choice.current(0)
    choice.pack(pady=6)
    selected = []
    def accept():
        selected.append(path.with_name(choice.get() + '.tscn'))
        win.destroy()
    button(win, tr('Use this ship'), accept, True).pack(fill='x')
    win.bind('<Escape>', lambda _: win.destroy())
    win.bind('<Return>', lambda _: accept())
    win.grab_set()
    choice.focus_set()
    parent.wait_window(win)
    return selected[0] if selected else None


def show_asset(parent, path, action):
    try:
        asset = Asset.open(path)
        action(asset)
    except ERRORS as exc:
        messagebox.showerror(tr('Check asset'), str(exc), parent=parent)


def use_asset(panel, asset, action):
    if action == 'add':
        panel.add_to_scene(asset)
    else:
        GameWindow(panel, Layout.one(asset), panel.library, preview=action == 'view')


def stack_dialog(panel, path):
    def offer(asset):
        win = tk.Toplevel(panel, bg=PANEL, padx=18, pady=16)
        win.title(tr('Game slices'))
        win.transient(panel.winfo_toplevel())
        label(win, asset.name, 16, bold=True).pack(anchor='w')
        label(win, asset.detail, color=ACCENT).pack(anchor='w', pady=(3, 10))
        def select(action):
            win.destroy()
            use_asset(panel, asset, action)
        for name, action in [(tr('Preview ↗'), 'view'), (tr('Add to scene'), 'add'), (tr('Apply to game…'), 'apply')]:
            button(win, name, lambda a=action: select(a), action == 'apply').pack(fill='x', pady=2)
        win.bind('<Escape>', lambda _: win.destroy())
        win.grab_set()
    show_asset(panel, path, offer)


class GameActions(tk.Frame):
    def __init__(self, parent, panel):
        super().__init__(parent, bg=PANEL)
        self.panel = panel
        self.apply = button(self, tr('Apply to game…'), lambda: self.use('apply'), True)
        self.add = button(self, tr('Add to scene'), lambda: self.use('add'))
        self.view = button(self, tr('Preview ↗'), lambda: self.use('view'))
        for btn in (self.apply, self.add, self.view):
            btn.config(pady=4)
        self.apply.pack(side='right', fill='x', expand=True)
        self.add.pack(side='right', fill='x', expand=True, padx=5)

    def sync(self, visible, enabled, *, live=False):
        if not visible:
            self.pack_forget()
            return
        self.pack(fill='x', pady=(6, 0))
        if live:
            self.view.pack_forget()
        else:
            self.view.pack(side='right', fill='x', expand=True)
        for btn in (self.view, self.add, self.apply):
            btn.config(state='normal' if enabled else 'disabled')
        self.apply.config(bg=ACCENT if enabled else FIELD)

    def use(self, action):
        panel = self.panel
        if panel.job or not panel.item or panel.export_btn['state'] != 'normal':
            return
        if panel.item.kind == 'system':
            from pixels import systems
            try:
                systems.check_target(panel.folder, panel.data)
            except ERRORS as exc:
                messagebox.showerror(tr('Check system'), str(exc), parent=panel)
                return
        show_asset(panel, panel.item.path, lambda a: use_asset(panel, a, action))


class GameWindow(tk.Toplevel):
    def __init__(self, parent, layout, library, *, preview=False, applied=None):
        super().__init__(parent, bg=PANEL, padx=18, pady=16)
        self.transient(parent.winfo_toplevel())
        self.title('Shipkit  ·  ' + (tr('Preview') if preview else tr('Apply to game')))
        self.store = library.path.parent / 'connections'
        self.logs = library.path.parent / 'previews'
        self.layout, self.applied = layout, applied
        self.job = self.build = self.change = self.target = self.project = None
        self.links = []
        self.closing = False
        self.grab_set()
        self.protocol('WM_DELETE_WINDOW', self.close)
        self.bind('<Escape>', lambda _: self.close())
        self.label_data = layout.label_data()
        label(self, connection_label(self.label_data), 16, bold=True, wraplength=600).pack(anchor='w')
        self.note = label(self, color=ACCENT, wraplength=610, justify='left')
        self.note.pack(fill='x', pady=(6, 10))
        self.body = tk.Frame(self, bg=PANEL)
        self.body.pack(fill='x')
        self.dismiss = button(self, tr('Cancel'), self.close)
        self.dismiss.pack(anchor='e', pady=(10, 0))
        self.start('preview' if preview else 'build')

    def start(self, mode):
        if self.job:
            return
        try:
            engine = '-'
            if mode != 'build':
                try:
                    engine = godot()
                except ValueError:
                    engine = filedialog.askopenfilename(parent=self, title=tr('Choose the Godot 4 executable'))
                    if not engine:
                        if mode == 'preview':
                            self.close()
                        return
            self.mode = mode
            self.job = GamePreview(self.target if mode == 'run' else self.layout, engine, self.logs,
                                   installed=mode == 'run', build_only=mode == 'build')
        except ERRORS as exc:
            messagebox.showerror(tr('Setup failed'), str(exc), parent=self)
            if not self.build:
                self.close()
            return
        if mode == 'run':
            self.run_btn.config(state='disabled')
        self.dismiss.config(text=tr('Cancel task'))
        self.poll()

    def poll(self):
        job = self.job
        if job.poll() is None:
            self.note.config(text=tr('{0}  ·  {1}s', job.phase, job.elapsed))
            self.after(100, self.poll)
            return
        self.job = None
        if self.closing:
            job.temp.cleanup()
            self.close()
            return
        try:
            job.result()
        except ERRORS as exc:
            messagebox.showerror(tr('Game setup failed'), f'{exc}\n{job.log}', parent=self)
            if self.mode != 'run':
                self.close()
                return
        if self.mode == 'preview':
            self.close()
        elif self.mode == 'run':
            self.note.config(text=str(self.target))
            self.dismiss.config(text=tr('Close'))
            self.run_btn.config(state='normal')
        else:
            self.build = job
            self.options()

    def close(self):
        if self.job:
            self.closing = True
            self.job.cancel()
            return
        if self.build:
            self.build.temp.cleanup()
        self.destroy()

    def options(self):
        self.note.config(text=tr('Create a project or choose a scene to add to your game.'))
        self.dismiss.config(text=tr('Close'))
        actions = tk.Frame(self.body, bg=PANEL)
        actions.pack(fill='x')
        button(actions, tr('New example'), self.example).pack(side='left', fill='x', expand=True, padx=(0, 4))
        button(actions, tr('Link existing game'), self.connect).pack(side='right', fill='x', expand=True)
        self.title_line = label(self.body, color=WHITE, wraplength=605, justify='left')
        self.title_line.pack(fill='x', pady=6)
        self.choices = ttk.Combobox(self.body, width=62, state='readonly')
        self.choices.bind('<<ComboboxSelected>>', lambda _: self.review())
        self.files = tk.Listbox(self.body, width=75, height=9, font=(FONT, -13), bg=BG, fg=MUTED,
                                selectbackground=FIELD, relief='flat', bd=6)
        self.files.pack(fill='both', expand=True, pady=(4, 8))
        self.apply = button(self.body, tr('Choose a target first'), self.commit, True)
        self.apply.config(state='disabled', bg=FIELD)
        self.apply.pack(side='right')
        self.undo = button(self.body, tr('Undo last update…'), lambda: self.review(undo=True))

    def clear(self):
        self.target = self.change = None
        self.title_line.config(text='')
        self.files.delete(0, 'end')
        self.apply.config(state='disabled', bg=FIELD, text=tr('Choose a target first'))
        self.undo.pack_forget()

    def example(self):
        parent = filedialog.askdirectory(parent=self, title=tr('Select a parent folder for the new example'))
        if not parent:
            return
        self.clear()
        self.choices.pack_forget()
        try:
            self.target = next_example(parent)
        except ERRORS as exc:
            self.note.config(text=str(exc), fg=WARN)
            return
        self.note.config(text=tr('Run the project after creation. It starts with preview.tscn.'), fg=ACCENT)
        self.title_line.config(text=str(self.target))
        for p in sorted(self.build.prepared.rglob('*')):
            if p.is_file():
                self.files.insert('end', tr('Add   ') + p.relative_to(self.build.prepared).as_posix())
        self.apply.config(state='normal', text=tr('New example'), bg=ACCENT)

    def connect(self):
        config = filedialog.askopenfilename(parent=self, title=tr('Choose project.godot in your game'),
                                            filetypes=[('Godot 4', 'project.godot')])
        if not config:
            return
        self.clear()
        self.choices.pack_forget()
        self.project = Path(config).parent
        try:
            if Path(config).name != 'project.godot':
                raise ValueError(tr('Select project.godot.'))
            info = project_info(self.project)
            self.links = list(connections(self.store, self.project))
        except ERRORS as exc:
            self.note.config(text=str(exc), fg=WARN)
            return
        self.title_line.config(text=f"{info['name']}  ·  {self.project}")
        choices = [tr('Add separately') if self.links else tr('First connection')]
        for link in self.links:
            name = connection_label(link['label'])
            choices.append(tr('Replace existing connection  ·  {0}  ·  {1}', name, link['slot'][:8]))
        self.choices.config(values=choices)
        self.choices.pack(fill='x', before=self.files)
        if self.links:
            self.choices.set(tr('Replace an existing connection or add separately'))
            self.note.config(text=tr('Select a connection to update its scene or undo the last update.'), fg=ACCENT)
            return
        self.choices.current(0)
        self.review()

    def review(self, undo=False):
        self.clear()
        self.title_line.config(text=str(self.project))
        i = self.choices.current()
        if i < 0:
            return
        link = self.links[i-1] if i > 0 else None
        if link and link.get('previous'):
            self.undo.pack(side='left')
        try:
            self.change = plan_change(self.store, self.project, self.build.prepared / 'content',
                                      self.label_data, link=link, undo=undo)
        except ERRORS as exc:
            self.note.config(text=str(exc), fg=WARN)
            return
        changes = self.change.changes
        self.title_line.config(text=f"{self.change.project['name']}  ·  {self.project}")
        self.note.config(text=f'{self.change.scene_path}\n{connection_label(self.change.label)}  ·  ' +
                         (tr('Files to change · {0}', len(changes)) if changes else tr('The game is already up to date.')), fg=ACCENT)
        for path, kind in changes.items():
            self.files.insert('end', f'{kind}   {path}')
        title = tr('Confirm rollback') if undo else tr('Apply changes') if link else tr('Add separately') if self.links else tr('First connection')
        self.apply.config(text=title, state='normal' if changes else 'disabled', bg=ACCENT if changes else FIELD)

    def commit(self):
        if self.job:
            return
        try:
            if self.target:
                install_example(self.build.prepared, self.target)
            elif self.change:
                self.change.commit()
            else:
                return
        except ERRORS as exc:
            messagebox.showerror(tr('Update failed'), str(exc), parent=self)
            return
        for child in self.body.winfo_children():
            child.destroy()
        if self.target:
            self.note.config(text=tr('Created a new example.\n{0}', self.target))
            self.run_btn = button(self.body, tr('Run'), lambda: self.start('run'), True)
            self.run_btn.pack(side='left', padx=4)
            button(self.body, tr('Open project folder'), lambda: self.master.open_path(self.target)).pack(side='left')
        else:
            path = self.change.scene_path
            hint = (tr('In Godot, add this scene under the desired parent once and save.') if not self.change.before
                    else tr('Reopen the linked scene in Godot to check the update.'))
            self.note.config(text=tr('Files applied  ·  {0}\n{1}', hint, path))
            def copy_path():
                self.clipboard_clear()
                self.clipboard_append(path)
            button(self.body, tr('Copy scene path'), copy_path, True).pack(side='left')
            button(self.body, tr('Open directory'), lambda: self.master.open_path(self.change.folder)).pack(side='right')
        if self.applied:
            self.applied(None if self.change and self.change.undo else self.target or self.change.scene_path)
