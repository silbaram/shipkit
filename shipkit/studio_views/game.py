"""Studio's 2D handoff. Prepare in isolation before the user chooses any destination."""
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from pixels.engine import godot
from studio_game import GamePreview
from studio_publish import connections, install_example, next_example, plan_change, project_info
from studio_scene import Asset, Layout
from .widgets import ACCENT, BG, FIELD, FONT, MUTED, PANEL, WARN, WHITE, button, label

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
    win.title('슬라이스 함선 선택')
    win.transient(parent.winfo_toplevel())
    choice = ttk.Combobox(win, values=list(entries), state='readonly', width=30)
    choice.current(0)
    choice.pack(pady=6)
    selected = []
    def accept():
        selected.append(path.with_name(choice.get() + '.tscn'))
        win.destroy()
    button(win, '이 함선 사용', accept, True).pack(fill='x')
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
        messagebox.showerror('에셋 확인', str(exc), parent=parent)


def use_asset(panel, asset, action):
    if action == 'add':
        panel.add_to_scene(asset)
    else:
        GameWindow(panel, Layout.one(asset), panel.library, preview=action == 'view')


def stack_dialog(panel, path):
    def offer(asset):
        win = tk.Toplevel(panel, bg=PANEL, padx=18, pady=16)
        win.title('게임용 슬라이스')
        win.transient(panel.winfo_toplevel())
        label(win, asset.name, 16, bold=True).pack(anchor='w')
        label(win, asset.detail, color=ACCENT).pack(anchor='w', pady=(3, 10))
        def select(action):
            win.destroy()
            use_asset(panel, asset, action)
        for name, action in [('미리보기 ↗', 'view'), ('장면에 추가', 'add'), ('게임에 적용…', 'apply')]:
            button(win, name, lambda a=action: select(a), action == 'apply').pack(fill='x', pady=2)
        win.bind('<Escape>', lambda _: win.destroy())
        win.grab_set()
    show_asset(panel, path, offer)


class GameActions(tk.Frame):
    def __init__(self, parent, panel):
        super().__init__(parent, bg=PANEL)
        self.panel = panel
        self.apply = button(self, '게임에 적용…', lambda: self.use('apply'), True)
        self.add = button(self, '장면에 추가', lambda: self.use('add'))
        self.view = button(self, '미리보기 ↗', lambda: self.use('view'))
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
                messagebox.showerror('항성계 확인', str(exc), parent=panel)
                return
        show_asset(panel, panel.item.path, lambda a: use_asset(panel, a, action))


class GameWindow(tk.Toplevel):
    def __init__(self, parent, layout, library, *, preview=False, applied=None):
        super().__init__(parent, bg=PANEL, padx=18, pady=16)
        self.transient(parent.winfo_toplevel())
        self.title('Shipkit  ·  ' + ('미리보기' if preview else '게임에 적용'))
        self.store = library.path.parent / 'connections'
        self.logs = library.path.parent / 'previews'
        self.layout, self.applied = layout, applied
        self.job = self.build = self.change = self.target = self.project = None
        self.links = []
        self.closing = False
        self.grab_set()
        self.protocol('WM_DELETE_WINDOW', self.close)
        self.bind('<Escape>', lambda _: self.close())
        a = layout.items[0].asset
        self.name = f'{a.name} · {a.detail}' if layout.single else f'2D 장면 · {len(layout.items)}개 · {layout.id[:6]}'
        label(self, self.name, 16, bold=True, wraplength=600).pack(anchor='w')
        self.note = label(self, color=ACCENT, wraplength=610, justify='left')
        self.note.pack(fill='x', pady=(6, 10))
        self.body = tk.Frame(self, bg=PANEL)
        self.body.pack(fill='x')
        self.dismiss = button(self, '취소', self.close)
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
                    engine = filedialog.askopenfilename(parent=self, title='Godot 4 실행 파일 선택')
                    if not engine:
                        if mode == 'preview':
                            self.close()
                        return
            self.mode = mode
            self.job = GamePreview(self.target if mode == 'run' else self.layout, engine, self.logs,
                                   installed=mode == 'run', build_only=mode == 'build')
        except ERRORS as exc:
            messagebox.showerror('준비 실패', str(exc), parent=self)
            if not self.build:
                self.close()
            return
        if mode == 'run':
            self.run_btn.config(state='disabled')
        self.dismiss.config(text='작업 취소')
        self.poll()

    def poll(self):
        job = self.job
        if job.poll() is None:
            self.note.config(text=f'{job.phase}  ·  {job.elapsed}초')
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
            messagebox.showerror('게임 준비 실패', f'{exc}\n{job.log}', parent=self)
            if self.mode != 'run':
                self.close()
                return
        if self.mode == 'preview':
            self.close()
        elif self.mode == 'run':
            self.note.config(text=str(self.target))
            self.dismiss.config(text='닫기')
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
        self.note.config(text='새 프로젝트를 만들거나 기존 게임에 추가할 장면을 선택하세요.')
        self.dismiss.config(text='닫기')
        actions = tk.Frame(self.body, bg=PANEL)
        actions.pack(fill='x')
        button(actions, '새 예제 만들기', self.example).pack(side='left', fill='x', expand=True, padx=(0, 4))
        button(actions, '기존 게임에 연결', self.connect).pack(side='right', fill='x', expand=True)
        self.title_line = label(self.body, color=WHITE, wraplength=605, justify='left')
        self.title_line.pack(fill='x', pady=6)
        self.choices = ttk.Combobox(self.body, width=62, state='readonly')
        self.choices.bind('<<ComboboxSelected>>', lambda _: self.review())
        self.files = tk.Listbox(self.body, width=75, height=9, font=(FONT, -13), bg=BG, fg=MUTED,
                                selectbackground=FIELD, relief='flat', bd=6)
        self.files.pack(fill='both', expand=True, pady=(4, 8))
        self.apply = button(self.body, '대상을 먼저 선택하세요', self.commit, True)
        self.apply.config(state='disabled', bg=FIELD)
        self.apply.pack(side='right')
        self.undo = button(self.body, '직전 적용 되돌리기…', lambda: self.review(undo=True))

    def clear(self):
        self.target = self.change = None
        self.title_line.config(text='')
        self.files.delete(0, 'end')
        self.apply.config(state='disabled', bg=FIELD, text='대상을 먼저 선택하세요')
        self.undo.pack_forget()

    def example(self):
        parent = filedialog.askdirectory(parent=self, title='새 예제 프로젝트를 저장할 상위 폴더')
        if not parent:
            return
        self.clear()
        self.choices.pack_forget()
        try:
            self.target = next_example(parent)
        except ERRORS as exc:
            self.note.config(text=str(exc), fg=WARN)
            return
        self.note.config(text='프로젝트 생성 후 실행할 수 있습니다. 시작 장면은 preview.tscn입니다.', fg=ACCENT)
        self.title_line.config(text=str(self.target))
        for p in sorted(self.build.prepared.rglob('*')):
            if p.is_file():
                self.files.insert('end', '추가   ' + p.relative_to(self.build.prepared).as_posix())
        self.apply.config(state='normal', text='새 예제 만들기', bg=ACCENT)

    def connect(self):
        config = filedialog.askopenfilename(parent=self, title='기존 게임의 project.godot 선택',
                                            filetypes=[('Godot 4', 'project.godot')])
        if not config:
            return
        self.clear()
        self.choices.pack_forget()
        self.project = Path(config).parent
        try:
            if Path(config).name != 'project.godot':
                raise ValueError('project.godot을 선택하세요.')
            info = project_info(self.project)
            self.links = list(connections(self.store, self.project))
        except ERRORS as exc:
            self.note.config(text=str(exc), fg=WARN)
            return
        self.title_line.config(text=f"{info['name']}  ·  {self.project}")
        self.choices.config(values=['별도로 추가' if self.links else '처음 연결'] +
                            [f"기존 연결 교체  ·  {r['label']}  ·  {r['slot'][:8]}" for r in self.links])
        self.choices.pack(fill='x', before=self.files)
        if self.links:
            self.choices.set('기존 연결 교체 또는 별도로 추가를 선택하세요')
            self.note.config(text='기존 장면을 갱신하거나 직전 적용을 되돌리려면 해당 연결을 선택하세요.', fg=ACCENT)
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
                                      self.name, link=link, undo=undo)
        except ERRORS as exc:
            self.note.config(text=str(exc), fg=WARN)
            return
        changes = self.change.changes
        self.title_line.config(text=f"{self.change.project['name']}  ·  {self.project}")
        self.note.config(text=f'{self.change.scene_path}\n{self.change.label}  ·  ' +
                         (f'{len(changes)}개 파일 변경 예정' if changes else '이미 같은 결과가 적용되어 있습니다.'), fg=ACCENT)
        for path, kind in changes.items():
            self.files.insert('end', f'{kind}   {path}')
        title = '되돌리기 확인' if undo else '변경 적용' if link else '별도로 추가' if self.links else '처음 연결'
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
            messagebox.showerror('적용 실패', str(exc), parent=self)
            return
        for child in self.body.winfo_children():
            child.destroy()
        if self.target:
            self.note.config(text=f'새 예제를 만들었습니다.\n{self.target}')
            self.run_btn = button(self.body, '실행', lambda: self.start('run'), True)
            self.run_btn.pack(side='left', padx=4)
            button(self.body, '프로젝트 폴더 열기', lambda: self.master.open_path(self.target)).pack(side='left')
        else:
            path = self.change.scene_path
            hint = ('처음 한 번 Godot에서 아래 장면을 원하는 부모에 넣고 저장하세요.' if not self.change.before
                    else 'Godot에서 연결한 장면을 다시 열어 확인하세요.')
            self.note.config(text=f'파일 반영 완료  ·  {hint}\n{path}')
            def copy_path():
                self.clipboard_clear()
                self.clipboard_append(path)
            button(self.body, '장면 경로 복사', copy_path, True).pack(side='left')
            button(self.body, '폴더 열기', lambda: self.master.open_path(self.change.folder)).pack(side='right')
        if self.applied:
            self.applied(None if self.change and self.change.undo else self.target or self.change.scene_path)
