"""Studio's 2D system workspace. Keep the last saved tree distinct from form edits."""
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from pixels import orbits, spec, systems
from pixels.engine import PROJECT, output_folder
from studio_system import SystemJob
from studio_results import Result
from .results import export_game
from .game import GameActions
from .orbit_preview import OrbitPreview
from .tasks import TaskStatus, guidance
from .widgets import ACCENT, BG, DANGER, FONT, LINE, MUTED, PANEL, WARN, WHITE, button, label


class SystemPanel(tk.Frame):
    def __init__(self, parent, open_path, navigation, bar, planet_page, library):
        # Check the bundled presets before allocating any widgets or header controls.
        self.presets_by_name = {name: spec.read(PROJECT / 'examples' / 'system' / f'{name}.json')
                                for name in ('sun', 'earth', 'moon')}
        super().__init__(parent, bg=BG)
        self.open_path, self.navigation, self.planet_page = open_path, navigation, planet_page
        self.library, self.item = library, None
        self.job = self.data = self.folder = self.selected = None
        self.closing = self.filling = False
        self.feedback = TaskStatus(bar, self.cancel)
        self.inputs = []
        self.name, self.around = tk.StringVar(self), tk.StringVar(self)
        self.orbit, self.diameter = tk.StringVar(self), tk.StringVar(self)
        self.period, self.phase = tk.StringVar(self), tk.StringVar(self)
        self.fields = (self.name, self.around, self.orbit, self.diameter, self.period, self.phase)
        left = tk.Frame(self, bg=PANEL, width=348)
        left.pack(side='left', fill='y', padx=(0, 14))
        left.pack_propagate(False)
        form = tk.Frame(left, bg=PANEL)
        form.pack(fill='both', expand=True, padx=16, pady=14)
        self.buttons(form, [('새로 만들기', self.new), ('폴더 열기', self.open)])
        self.build_tree(form)
        self.add_btn, self.remove_btn = self.buttons(form, [('천체 추가', self.add), ('삭제', self.remove)])
        self.remove_btn.config(fg=WARN)
        self.title = label(form, size=14, bold=True, color=ACCENT, width=1)
        self.title.pack(fill='x', pady=(10, 4))
        self.name_entry = self.row(form, [('이름', self.name)])[0]
        self.source_buttons = self.buttons(form, [('현재 천체 사용', self.current), ('설정 파일 선택', self.choose)])
        self.options = tk.Frame(form, bg=PANEL)
        self.options.pack(fill='x')
        self.presets = tk.Frame(self.options, bg=PANEL)
        self.buttons(self.presets, [('기본 별', lambda: self.preset('Star')),
                                    ('기본 블랙홀', lambda: self.preset('Black Hole'))])
        self.motion = tk.Frame(self.options, bg=PANEL)
        self.parent_box = self.row(self.motion, [('공전 대상', self.around)])[0]
        self.row(self.motion, [('반경 (px)', self.orbit), ('지름 (px)', self.diameter)])
        self.row(self.motion, [('주기 (초)', self.period), ('위상 (°)', self.phase)])
        self.reset_btn, self.save_btn = self.buttons(form, [('변경 취소', self.reset), ('저장', self.save)], 1)
        right = tk.Frame(self, bg=PANEL, padx=18, pady=16)
        right.pack(fill='both', expand=True)
        top = tk.Frame(right, bg=PANEL)
        top.pack(fill='x')
        label(top, '궤도 미리보기', 16, bold=True).pack(side='left')
        self.export_btn = button(top, '게임용 묶음 내보내기', self.export)
        self.export_btn.config(pady=4)
        self.location = button(top, '결과 폴더 열기', lambda: self.open_path(self.folder))
        self.location.config(pady=4)
        self.inputs.extend((self.location, self.export_btn))
        self.path = label(right, color=MUTED, wraplength=490, justify='left')
        self.path.pack(fill='x', pady=(5, 2))
        self.summary = label(right, color=MUTED, wraplength=490, justify='left')
        self.summary.pack(fill='x', pady=(0, 8))
        self.preview = OrbitPreview(right)
        self.preview.pack(fill='both', expand=True)
        self.game = GameActions(right, self)
        self.hint = label(right, color=MUTED, wraplength=490, justify='left', height=2)
        self.hint.pack(fill='x', pady=(9, 0))
        for var in self.fields:
            var.trace_add('write', self.changed)
        self.begin()

    def buttons(self, parent, items, primary=None):
        bar = tk.Frame(parent, bg=PANEL)
        bar.pack(fill='x', pady=3)
        buttons = []
        for i, (title, callback) in enumerate(items):
            btn = button(bar, title, callback, primary == i)
            btn.config(pady=5)
            btn.pack(side='left', expand=True, fill='x', padx=2)
            self.inputs.append(btn)
            buttons.append(btn)
        return buttons

    def row(self, parent, items):
        line = tk.Frame(parent, bg=PANEL)
        line.pack(fill='x', pady=2)
        entries = []
        for i, (title, var) in enumerate(items):
            cell = tk.Frame(line, bg=PANEL)
            cell.pack(side='left', expand=True, fill='x', padx=(8 if i else 0, 0))
            label(cell, title, width=10 if len(items) == 1 else 9).pack(side='left')
            cls = ttk.Combobox if var is self.around else ttk.Entry
            entry = cls(cell, width=5, textvariable=var, font=(FONT, -13))
            entry.pack(fill='x', expand=True)
            self.inputs.append(entry)
            entries.append(entry)
        return entries

    def build_tree(self, parent):
        style = ttk.Style(self)
        style.configure('System.Treeview', fieldbackground=BG, background=BG, foreground=WHITE,
                        rowheight=24, borderwidth=0, font=(FONT, -13))
        style.map('System.Treeview', background=[('selected', LINE)], foreground=[('selected', ACCENT)])
        box = tk.Frame(parent, bg=BG)
        box.pack(fill='both', expand=True, pady=4)
        self.tree = ttk.Treeview(box, columns=('kind',), show='tree', height=4,
                                 style='System.Treeview', selectmode='browse')
        self.tree.column('#0', width=150, minwidth=60)
        self.tree.column('kind', width=110, minwidth=80, anchor='e')
        self.tree.tag_configure('draft', foreground=WARN)
        scroll = ttk.Scrollbar(box, command=self.tree.yview)
        scroll.pack(side='right', fill='y')
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(fill='both', expand=True)
        self.tree.bind('<<TreeviewSelect>>', self.pick)

    def dirty(self):
        return self.snapshot() != self.initial

    def snapshot(self):
        return tuple(v.get() for v in self.fields), self.settings

    def discard(self):
        return not self.dirty() or messagebox.askyesno(
            '항성계 편집', '저장하지 않은 천체 변경을 버릴까요?', parent=self)

    def new(self):
        if not self.discard():
            return
        self.begin()

    def begin(self):
        self.tree.delete(*self.tree.get_children())
        self.edit('new', {'name': 'sun', 'spec': self.default('sun')})

    def default(self, name):
        return self.presets_by_name[name]

    def open(self):
        path = filedialog.askdirectory(parent=self, title='2D 항성계의 system.json이 있는 폴더', mustexist=True)
        if path:
            try:
                folder = output_folder(path)
                data = systems.load(folder)
                if self.discard():
                    self.accept(folder, data, data['centre']['name'])
                    self.feedback.complete('항성계 열기 완료')
            except (OSError, ValueError) as exc:
                messagebox.showerror('2D 항성계 열기', guidance(exc), parent=self)

    def accept(self, folder, data, selected, *, previous=None):
        self.data, self.folder, self.selected = data, folder, selected
        self.preview.reset()
        self.items = {b['name']: b for b in orbits.ordered(data)}
        self.reset()
        self.item = Result.system(folder, data)
        self.library.remember(self.item, previous)

    def export(self):
        if self.dirty() or self.mode != 'edit':
            messagebox.showinfo('게임용 묶음 내보내기', '변경을 저장하거나 취소한 뒤 내보내세요.', parent=self)
            return
        try:
            systems.check_target(self.folder, self.data)
        except (ValueError, OSError) as exc:
            messagebox.showerror('게임용 묶음 내보내기', guidance(exc), parent=self)
            return
        export_game(self)

    def busy(self, active):
        self.controls()
        self.navigation(active)

    def reset(self):
        if not self.data:
            self.begin()
            return
        self.tree.delete(*self.tree.get_children())
        for name, body in self.items.items():
            parent = '' if body is self.data['centre'] else body['around']
            self.tree.insert(parent, 'end', iid=name, text=name, open=True, values=(body['spec']['type'],))
        self.tree.selection_set(self.selected)
        self.tree.see(self.selected)
        self.edit('edit', self.items[self.selected])

    def pick(self, event=None):
        choice = self.tree.selection()
        if not choice or choice[0] == '@draft' or (self.mode == 'edit' and choice[0] == self.selected):
            return
        if self.job or not self.discard():
            self.tree.selection_set(self.selected if self.mode == 'edit' else '@draft')
            return
        self.selected = choice[0]
        self.reset()

    def add(self):
        if not self.discard():
            return
        moon = self.selected != self.data['centre']['name']
        root = 'moon' if moon else 'earth'
        name, n = root, 2
        names = {key.casefold() for key in self.items}
        while name.casefold() in names:
            name, n = f'{root}_{n}', n + 1
        radius = 45 if moon else 200
        siblings = [b for b in self.data['bodies'] if b['around'] == self.selected]
        if siblings:
            radius = max(b['orbit'] for b in siblings) + (40 if moon else 100)
        settings = self.default(root)
        self.edit('add', dict(name=name, spec=settings, around=self.selected, orbit=radius,
                              period=orbits.period_for(radius), phase=(len(self.items) - 1) * 137.5 % 360))

    def edit(self, mode, body):
        self.filling = True
        if self.feedback.retry_action:
            self.feedback.complete('편집 대상 변경')
        self.mode, self.settings, self.source = mode, body['spec'], None
        self.centre = mode == 'new' or (mode == 'edit' and body is self.data['centre'])
        self.name.set(body['name'])
        self.around.set(body.get('around', ''))
        self.orbit.set(body.get('orbit', ''))
        self.period.set(body.get('period', ''))
        self.phase.set(body.get('phase', ''))
        self.diameter.set(body.get('diameter', ''))
        self.presets.pack_forget()
        self.motion.pack_forget()
        if self.centre:
            self.presets.pack(fill='x')
        else:
            self.parent_box.config(values=[key for key in self.items if key != body['name']])
            self.motion.pack(fill='x')
        self.path.config(text='중심 천체를 정한 뒤 새 폴더에 저장하세요.' if mode == 'new' else str(self.folder))
        self.save_btn.config(text={'new': '새 항성계 저장', 'add': '추가 저장', 'edit': '수정 저장'}[mode])
        if mode != 'edit':
            self.tree.insert(self.around.get(), 'end', iid='@draft', tags=('draft',))
            self.tree.selection_set('@draft')
            self.tree.see('@draft')
        self.filling = False
        self.initial = self.snapshot()
        self.controls()
        self.changed()

    def controls(self):
        for w in self.inputs:
            w.config(state='disabled' if self.job else 'normal')
        if self.job:
            self.game.sync(self.mode != 'new', False)
            return
        self.parent_box.config(state='readonly')
        if self.mode == 'edit':
            self.name_entry.config(state='readonly')
        else:
            self.add_btn.config(state='disabled')
        if self.centre or self.mode != 'edit':
            self.remove_btn.config(state='disabled')
        if not self.folder:
            self.location.config(state='disabled')
        self.result_status()

    def result_status(self):
        saved = self.mode == 'edit' and not self.dirty()
        self.game.sync(self.mode != 'new', saved and not self.job)
        self.export_btn.config(state='normal' if saved and not self.job else 'disabled')
        if self.mode == 'new':
            self.export_btn.pack_forget()
            self.location.pack_forget()
            text = '새 항성계 저장으로 시작하거나 최근 작업에서 기존 항성계를 여세요.'
        else:
            self.export_btn.pack(side='right')
            self.location.pack(side='right', padx=6)
            count = len(self.data['bodies']) + 1
            text = (f"저장됨  ·  {self.data['centre']['name']} 중심  ·  천체 {count}개  ·  게임용 묶음은 새 폴더에 복사합니다."
                    if saved else '저장 전 미리보기  ·  변경을 저장하거나 취소한 뒤 게임용 파일을 내보내세요.')
        self.summary.config(text=text, fg=WARN if not saved and self.mode != 'new' else MUTED)

    def preset(self, kind):
        settings = self.default('sun') if kind == 'Star' else dict(type=kind, seed=7, pixels=100,
                                                                   export=dict(frames=16, columns=8, fps=6))
        self.use(settings)

    def current(self):
        try:
            page = self.planet_page()
            if not page:
                raise ValueError('먼저 천체 화면에서 사용할 천체를 설정하세요.')
            self.use(page.settings())
        except ValueError as exc:
            messagebox.showerror('현재 천체 사용', guidance(exc), parent=self)

    def choose(self):
        path = filedialog.askopenfilename(parent=self, title='천체 설정 선택', filetypes=[('천체 설정', '*.json')])
        if path:
            try:
                self.use(spec.read(path), Path(path))
            except (ValueError, OSError) as exc:
                messagebox.showerror('천체 설정', guidance(exc), parent=self)

    def use(self, settings, source=None):
        spec.check(settings)
        if self.centre and settings['type'] not in orbits.CENTRE_TYPES:
            raise ValueError('중심에는 별(Star) 또는 블랙홀(Black Hole)을 선택하세요.')
        if not self.centre and settings['type'] in spec.NO_NORMALS:
            raise ValueError('궤도에는 행성, 가스 행성 또는 소행성을 선택하세요.')
        self.settings, self.source = settings, source
        self.changed()

    def candidate(self):
        name = self.name.get().strip()
        if self.mode == 'new':
            return orbits.create(name, self.settings)
        if self.mode == 'add' and name in self.items:
            raise ValueError('이미 사용 중인 이름입니다. 다른 이름을 입력하세요.')
        if self.centre:
            data = dict(self.data, centre=dict(self.data['centre'], spec=self.settings))
            orbits.check_tree(data)
            return data
        try:
            orbit, period, phase = (float(v.get()) for v in (self.orbit, self.period, self.phase))
            diameter = float(self.diameter.get()) if self.diameter.get().strip() else None
        except ValueError:
            raise ValueError('반경·지름·주기·위상에 숫자를 입력하세요. 지름은 비워 두면 자동입니다.') from None
        data = orbits.put(self.data, name, self.settings, orbit, around=self.around.get(),
                          period=period, phase=phase, diameter=diameter)
        if diameter is None:
            next(b for b in data['bodies'] if b['name'] == name).pop('diameter', None)
        return data

    def changed(self, *_):
        if self.filling:
            return
        self.result_status()
        kind = self.settings['type']
        action = '중심' if self.centre else '추가' if self.mode == 'add' else '수정'
        if self.mode != 'edit':
            self.tree.item('@draft', text=f'{self.name.get()}  (작성 중)', values=(kind,))
            if self.mode == 'add' and self.tree.exists(self.around.get()):
                self.tree.move('@draft', self.around.get(), 'end')
                self.tree.see('@draft')
        self.title.config(text=f"{action}    ·    {kind}    ·    씨앗 {self.settings.get('seed', 0)}")
        try:
            data = self.candidate()
        except ValueError as exc:
            self.hint.config(text=guidance(exc), fg=DANGER)
            return
        self.preview.show(data, self.name.get().strip())
        warning = next(orbits.overlaps(data), None)
        if warning:
            a, b, gap = warning
            self.hint.config(text=f'{a} · {b} 궤도가 겹칠 수 있습니다. 약 {gap:g} px 이상 간격을 권장합니다.', fg=WARN)
        elif self.centre:
            self.hint.config(text='별이나 블랙홀을 중심으로 저장하면 천체를 추가할 수 있습니다.' if self.mode == 'new'
                             else '목록에서 공전 대상을 선택하고 천체 추가를 누르세요.', fg=MUTED)
        else:
            self.hint.config(text='주기 0은 정지, 음수는 역회전입니다. 빈 지름은 최소 시트 크기를 따릅니다.', fg=MUTED)

    def remove(self):
        name = self.selected
        body = self.items[name]
        children = [b['name'] for b in self.data['bodies'] if b['around'] == name]
        if children:
            messagebox.showwarning('삭제 불가', f"{name} 주위를 도는 천체를 먼저 옮기거나 삭제하세요.\n"
                                   + ', '.join(children), parent=self)
            return
        if self.centre or self.job or not self.discard():
            return
        if not messagebox.askyesno('천체 삭제', f"{body['around']} 주위를 도는 {name}을 삭제할까요?\n"
                                   '항성계에서 제외하고 이 천체의 설정·시트·장면 파일을 삭제합니다.\n'
                                   '직접 추가한 다른 파일은 유지합니다.', parent=self):
            return
        try:
            after = orbits.remove(self.data, name)
            SystemJob.start(self.folder, self.data, after, name)
            self.accept(self.folder, after, body['around'])
            self.feedback.complete('천체 삭제 완료')
        except (OSError, ValueError) as exc:
            messagebox.showerror('천체 삭제', guidance(exc), parent=self)

    def save(self):
        if self.job or self.closing:
            return
        try:
            after = self.candidate()
            before, folder = self.data, self.folder
            if self.mode == 'new':
                path = filedialog.askdirectory(parent=self, title='새 항성계를 저장할 폴더')
                if not path:
                    return
                before, folder = None, output_folder(path)
            name = self.name.get().strip()
            self.job = SystemJob.start(folder, before, after, name, self.source)
            if not self.job:
                self.accept(folder, after, name)
                self.feedback.complete('항성계 저장 완료')
                return
        except (OSError, ValueError) as exc:
            self.feedback.recover(self.save, exc=exc)
            return
        self.busy(True)
        self.feedback.running('작업')
        self.feedback.progress(self.job)
        self.after(100, self.poll, self.job)

    def cancel(self, closing=False):
        if self.job:
            self.closing = self.closing or closing
            self.job.cancel()
            self.feedback.progress(self.job)

    def poll(self, job):
        if self.job is not job:
            return
        if job.poll() is None:
            self.feedback.progress(job)
            self.after(100, self.poll, job)
            return
        self.job = None
        try:
            if self.closing:
                self.winfo_toplevel().destroy()
                return
            self.busy(False)
            if job.cancelled:
                self.feedback.recover(self.save, job)
                return
            job.result()
            self.accept(job.folder, job.after, job.body['name'])
            self.feedback.complete('항성계 저장 완료', job)
        except (OSError, ValueError, RuntimeError) as exc:
            self.feedback.recover(self.save, job, exc)
        finally:
            job.temp.cleanup()
