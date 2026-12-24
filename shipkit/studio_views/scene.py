"""Arrange independent instances in logical pixels. Real rendering stays in Godot."""
from dataclasses import replace
import math
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from uuid import uuid4

from studio_results import Result, inspect_result
from studio_scene import Asset, Layout, PLACEMENT_TYPES, SHIPS
from .game import GameWindow, ERRORS, choose_stack
from .results import ResultPicker
from .tasks import TaskStatus
from .widgets import ACCENT, BG, FIELD, FONT, LINE, MUTED, PANEL, WARN, WHITE, button, label


class ScenePanel(tk.Frame):
    def __init__(self, parent, open_path, bar, library):
        super().__init__(parent, bg=BG)
        self.open_path, self.library = open_path, library
        self.feedback = TaskStatus(bar, lambda: None)
        self.job = None
        self.compact = None
        self.drag = None
        self.applied = None
        self.undo_list = []
        self.layout = self.saved = Layout.empty()
        self.path, self.index = None, -1
        self.initial = ()
        header = tk.Frame(self, bg=PANEL, padx=8, pady=8)
        header.pack(fill='x', pady=(0, 8))
        for text, cmd in [('새 장면', self.new), ('열기', self.open), ('저장', self.save),
                          ('다른 이름', lambda: self.save(True)), ('실행 취소', self.undo)]:
            self.btn(header, text, cmd).pack(side='left', padx=2)
        self.apply_btn = self.btn(header, '게임에 적용…', self.publish, True)
        self.apply_btn.pack(side='right', padx=2)
        self.preview_btn = self.btn(header, '미리보기 ↗', lambda: self.publish(True))
        self.preview_btn.pack(side='right', padx=3)
        self.status = label(self, color=MUTED, width=1)
        self.status.pack(side='bottom', fill='x', pady=(8, 0))
        self.area = tk.Frame(self, bg=BG)
        self.area.pack(fill='both', expand=True)
        self.area.columnconfigure(1, weight=1)
        self.area.rowconfigure(1, weight=1)
        self.tabs = tk.Frame(self.area, bg=BG)
        for i, text in enumerate(('배치 목록', '속성')):
            self.btn(self.tabs, text, lambda n=i: self.pane(n)).pack(side='left', fill='x', expand=True, padx=1)
        self.mode = 0
        self.list_side = left = self.side()
        self.details = right = self.side()
        label(left, '배치 목록', 16, bold=True).pack(anchor='w')
        label(left, '맨 위 항목이 가장 앞에 보입니다.', 12, MUTED).pack(anchor='w', pady=4)
        self.btn(left, '＋ 에셋 추가', lambda: self.pick('add'), True).pack(fill='x', pady=4)
        self.rows = tk.Listbox(left, height=3, bg=BG, fg=WHITE, font=(FONT, -13), relief='flat',
                               bd=4, exportselection=False, selectbackground=LINE, selectforeground=ACCENT)
        self.rows.pack(fill='both', expand=True, pady=4)
        self.rows.bind('<<ListboxSelect>>', self.choose)
        self.pair(left, '앞으로', lambda: self.move(1), '뒤로', lambda: self.move(-1))
        self.pair(left, '복제', self.duplicate, '제거', self.remove)
        self.pair(left, '교체', lambda: self.pick('replace'), '다시 연결', lambda: self.pick('link'))
        self.info = label(right, '항목 선택', 14, ACCENT, True, wraplength=196, justify='left')
        self.info.pack(fill='x', pady=(0, 6))
        self.fields = {}
        self.groups = {}
        for name, title in [('x', '중심 X'), ('y', '중심 Y'), ('diameter', '지름 px'), ('turn', '주기 초'),
                            ('angle', '방향 °')]:
            row = self.groups[name] = tk.Frame(right, bg=PANEL)
            label(row, title, width=8).pack(side='left')
            var = self.fields[name] = tk.StringVar(self)
            field = ttk.Entry(row, textvariable=var, width=8)
            field.pack(fill='x', expand=True)
            field.bind('<Return>', lambda _: self.flush())
            var.trace_add('write', self.describe)
        self.field_btn = self.btn(right, '입력 반영', self.flush)
        self.reset_btn = self.btn(right, '원본 값 사용', self.reset)
        self.help = label(right, color=MUTED, wraplength=195, justify='left')
        self.help.pack(side='bottom', fill='x', pady=4)
        middle = tk.Frame(self.area, bg=PANEL, padx=10, pady=10)
        middle.grid(row=0, column=1, rowspan=2, sticky='nsew', padx=8)
        strip = tk.Frame(middle, bg=PANEL)
        strip.pack(fill='x', pady=(0, 8))
        label(strip, '배치 미리보기', 15, bold=True).pack(side='left')
        self.size = ttk.Combobox(strip, values=['960 × 540', '1280 × 720', '1920 × 1080',
                                                '1024 × 768', '720 × 1280'], width=14, state='readonly')
        self.size.pack(side='right')
        self.size.bind('<<ComboboxSelected>>', self.resize)
        self.canvas = tk.Canvas(middle, bg=BG, bd=0, highlightthickness=0, width=1, height=1, takefocus=True)
        self.canvas.pack(fill='both', expand=True)
        self.canvas.bind('<Configure>', self.draw)
        self.canvas.bind('<ButtonPress-1>', self.press)
        self.canvas.bind('<B1-Motion>', self.motion)
        self.canvas.bind('<ButtonRelease-1>', self.release)
        self.canvas.bind('<Delete>', lambda _: self.remove())
        self.canvas.bind('<Control-z>', lambda _: self.undo())
        label(middle, '드래그로 이동  ·  실제 크기와 움직임은 미리보기에서 확인하세요.', 12,
              MUTED, wraplength=365, justify='left').pack(pady=(8, 0))
        self.bind('<Configure>', self.fit)
        self.refresh()

    def btn(self, parent, text, action, primary=False):
        b = button(parent, text, action, primary)
        b.config(padx=8, pady=5)
        return b

    def pair(self, parent, a, first, b, second):
        row = tk.Frame(parent, bg=PANEL)
        row.pack(fill='x', pady=2)
        self.btn(row, a, first).pack(side='left', expand=True, fill='x', padx=1)
        self.btn(row, b, second).pack(side='left', expand=True, fill='x', padx=1)

    def side(self):
        frame = tk.Frame(self.area, width=226, bg=PANEL, padx=12, pady=12)
        frame.pack_propagate(False)
        return frame

    def fit(self, event):
        small = event.width < 1040
        if self.compact != small:
            self.compact = small
            self.pane(self.mode)

    def pane(self, mode):
        self.mode = mode
        self.tabs.grid_forget()
        self.details.grid_forget()
        self.list_side.grid_forget()
        if self.compact:
            self.tabs.grid(row=0, column=0, sticky='ew', pady=(0, 5))
            (self.details if mode else self.list_side).grid(row=1, column=0, sticky='nsew')
        else:
            self.list_side.grid(row=0, column=0, rowspan=2, sticky='nsew')
            self.details.grid(row=0, column=2, rowspan=2, sticky='nsew')

    @property
    def current(self):
        return self.layout.items[self.index] if 0 <= self.index < len(self.layout.items) else None

    def values(self):
        return tuple(v.get() for v in self.fields.values())

    def dirty(self):
        return self.layout != self.saved or self.initial != self.values()

    def describe(self, *_):
        if not self.initial:
            return
        name = self.path.name if self.path else '새 장면'
        saved = '저장 전' if self.dirty() else '저장됨' if self.path else '빈 장면'
        state = '미리보기 또는 게임에 적용 가능' if self.layout.items else '에셋을 추가하세요.'
        if self.applied is not None:
            state = '게임에 적용할 변경 있음'
        if self.applied == self.layout and self.values() == self.initial:
            state = '게임 파일 반영 완료'
        self.status.config(text=f'{name}  ·  {saved}  ·  {len(self.layout.items)}개  ·  {state}',
                           fg=WARN if self.dirty() else MUTED)

    def refresh(self):
        self.size.set(f'{self.layout.width} × {self.layout.height}')
        self.rows.delete(0, 'end')
        for i, item in reversed(list(enumerate(self.layout.items))):
            hint = item.asset.detail.split(' · ')[0]
            self.rows.insert('end', f'{i+1:02}  {item.asset.name}  ·  {hint}')
            if not item.asset.path.is_file() or item.asset.detail == '다시 연결 필요':
                self.rows.itemconfigure('end', fg=WARN)
        self.initial = ()
        p = self.current
        for group in (*self.groups.values(), self.field_btn, self.reset_btn):
            group.pack_forget()
        if p:
            n = len(self.layout.items)-1-self.index
            self.rows.selection_set(n)
            self.rows.see(n)
            a = p.asset
            self.info.config(text=a.name + '\n' + a.detail)
            for k, v in self.fields.items():
                value = getattr(p, k)
                v.set('' if value is None else str(value))
                if k in ('x', 'y') or (a.kind == 'backdrop' and k in ('diameter', 'turn')) or (
                        k == 'angle' and a.kind in SHIPS):
                    self.groups[k].pack(fill='x', pady=3)
            self.field_btn.pack(fill='x', pady=(8, 4))
            hint = '중심 위치는 장면 좌상단을 기준으로 합니다.'
            if a.kind == 'backdrop':
                self.reset_btn.pack(fill='x')
                hint = f'빈칸은 원본 값입니다.\n지름 {a.size:g} px · 주기 {a.turn:g}초\n0은 정지, 음수는 역회전입니다.'
            elif a.kind in SHIPS:
                hint = '0°는 오른쪽입니다. 시계 방향으로 증가합니다.'
            elif a.kind == 'system':
                hint = '공전 대상과 주기는 2D 항성계 화면에서 편집하세요.'
            if not a.path.is_file() or a.detail == '다시 연결 필요':
                hint = '원본을 찾지 못했습니다. 배치 목록에서 다시 연결하세요.'
            self.help.config(text=hint)
        else:
            self.info.config(text='배치할 에셋을 추가하세요.')
            self.help.config(text='행성, 함선 시트, 슬라이스, 항성계를 한 화면에 배치합니다.')
        self.initial = self.values()
        self.describe()
        for btn in (self.apply_btn, self.preview_btn):
            btn.config(state='normal' if p else 'disabled')
        self.draw()

    def change(self, layout, index):
        if layout != self.layout:
            self.undo_list = [*self.undo_list[-49:], (self.layout, self.index)]
        self.layout, self.index = layout, index
        self.refresh()

    def put(self, item):
        items = list(self.layout.items)
        items[self.index] = item
        self.change(replace(self.layout, items=tuple(items)), self.index)

    def flush(self):
        if not self.current or self.initial == self.values():
            return True
        try:
            x, y, d, t, a = self.values()
            self.put(replace(self.current, x=float(x), y=float(y), diameter=int(d) if d.strip() else None,
                             turn=float(t) if t.strip() else None, angle=float(a)))
            return True
        except (ValueError, OverflowError):
            messagebox.showerror('배치 설정', '좌표와 방향, 주기는 숫자로 입력하세요. 지름은 16~4096 정수입니다.', parent=self)
            return False

    def reset(self):
        if self.current:
            self.fields['turn'].set('')
            self.fields['diameter'].set('')
            self.flush()

    def undo(self):
        if self.initial != self.values():
            self.refresh()
        elif self.undo_list:
            self.layout, self.index = self.undo_list.pop()
            self.refresh()

    def choose(self, event):
        chosen = self.rows.curselection()
        if chosen:
            i = len(self.layout.items)-1-chosen[0]
            if i != self.index and self.flush():
                self.index = i
                self.refresh()

    def resize(self, event):
        w, h = map(int, self.size.get().split(' × '))
        if self.flush():
            self.change(replace(self.layout, width=w, height=h), self.index)

    def move(self, step):
        n = self.index + step
        if self.current and 0 <= n < len(self.layout.items) and self.flush():
            items = list(self.layout.items)
            items.insert(n, items.pop(self.index))
            self.change(replace(self.layout, items=tuple(items)), n)

    def duplicate(self):
        if self.current and self.flush():
            p = self.current
            clone = replace(p, x=min(1000000, p.x+24), y=min(1000000, p.y+24), id=uuid4().hex)
            self.change(replace(self.layout, items=(*self.layout.items, clone)), len(self.layout.items))

    def remove(self):
        if self.current:
            items = list(self.layout.items)
            items.pop(self.index)
            self.change(replace(self.layout, items=tuple(items)), min(self.index, len(items)-1))

    def insert(self, asset, mode='add'):
        if not self.flush():
            return False
        if mode == 'add':
            self.change(self.layout.add(asset), len(self.layout.items))
        else:
            old = self.current
            if mode == 'link' and (asset.kind != old.asset.kind or asset.version != old.asset.version):
                raise ValueError('원본과 다릅니다. 다른 결과를 사용하려면 교체를 선택하세요.')
            self.put(old.exchange(asset))
        self.feedback.complete('장면에 추가' if mode == 'add' else '배치 변경 완료')
        return True

    def pick(self, mode):
        if mode != 'add' and not self.current:
            return
        def accept(path, previous):
            chosen = choose_stack(self, path)
            return bool(chosen and self.insert(Asset.open(chosen), mode))
        entries = [r for r in self.library.entries if r.kind in PLACEMENT_TYPES]
        title = {'add': '하나 더 추가', 'replace': '선택한 항목 교체', 'link': '다시 연결'}[mode]
        ResultPicker(self.winfo_toplevel(), entries, accept, action=title)

    def discard(self):
        if not self.dirty():
            return True
        choice = messagebox.askyesnocancel('2D 장면', '변경한 장면을 저장할까요?\n아니요를 선택하면 변경을 버립니다.', parent=self)
        return choice is False or choice is True and self.save()

    def restore(self, layout, path=None, previous=None):
        if not self.discard():
            return False
        self.layout = self.saved = layout
        self.path = path
        self.applied = None
        self.undo_list.clear()
        self.index = len(layout.items)-1
        if path:
            self.library.remember(Result('scene', path, path.stem), previous)
        self.refresh()
        return True

    def new(self):
        self.restore(Layout.empty())

    def open(self):
        path = filedialog.askopenfilename(parent=self, filetypes=[('Shipkit 장면', '*.json')])
        if path:
            try:
                item, layout = inspect_result(path)
                if item.kind != 'scene':
                    raise ValueError('장면 JSON을 선택하세요. 에셋은 배치 목록에서 추가하세요.')
                self.restore(layout, item.path)
            except ERRORS as exc:
                messagebox.showerror('장면 열기', str(exc), parent=self)

    def save(self, another=False):
        if not self.flush():
            return False
        path = self.path
        if not path or another:
            selected = filedialog.asksaveasfilename(parent=self, defaultextension='.json',
                                                    initialfile='scene.shipkit.json', filetypes=[('2D 장면', '*.json')])
            if not selected:
                return False
            path = Path(selected).absolute()
        try:
            if path.exists():
                prev, existing = inspect_result(path)
                if prev.kind != 'scene' or (path == self.path and existing.record() != self.saved.record()):
                    raise ValueError('다른 파일 또는 외부 변경이 있습니다. 다른 이름으로 저장하세요.')
            self.layout.save(path)
        except ERRORS as exc:
            messagebox.showerror('장면 저장', str(exc), parent=self)
            return False
        self.saved, self.path = self.layout, path
        self.library.remember(Result('scene', path, path.stem))
        self.describe()
        self.feedback.complete('장면 저장 완료')
        return True

    def publish(self, preview=False):
        if self.layout.items and self.flush():
            GameWindow(self, self.layout, self.library, preview=preview, applied=self.mark_applied)

    def mark_applied(self, path):
        self.applied = self.layout if path else None
        self.describe()
        self.feedback.complete('파일 반영 완료' if path else '직전 적용 되돌림')

    def draw(self, event=None):
        c = self.canvas
        c.delete('all')
        w, h = c.winfo_width(), c.winfo_height()
        s = self.scale = max(.01, min((w-24)/self.layout.width, (h-24)/self.layout.height))
        x0, y0 = self.origin = (w-self.layout.width*s)/2, (h-self.layout.height*s)/2
        c.create_rectangle(x0, y0, w-x0, h-y0, fill='#101d30', outline=LINE)
        for i in range(1, 8):
            x = x0 + i*(w-2*x0)/8
            y = y0 + i*(h-2*y0)/8
            c.create_line(x, y0, x, h-y0, fill='#17293e')
            c.create_line(x0, y, w-x0, y, fill='#17293e')
        if not self.layout.items:
            c.create_text(w/2, h/2, text='에셋 추가 또는 제작 결과의 장면에 추가를 누르세요.',
                          fill=MUTED, font=(FONT, -13))
        self.targets = []
        for n, p in enumerate(self.layout.items):
            a = p.asset
            x, y = x0+p.x*s, y0+p.y*s
            r = max(4, (p.diameter or a.size)*s/2)
            self.targets.append((x, y, r))
            color = ACCENT if self.index == n else '#8da8cf'
            if a.kind in SHIPS:
                yaw = math.radians(p.angle)
                vertices = [(x+r*length*math.cos(yaw+t), y+r*length*math.sin(yaw+t))
                            for t, length in ((0,1),(2.5,.94),(math.pi,.52),(-2.5,.94))]
                c.create_polygon(*vertices, fill='#6193a9', outline=color)
            else:
                if a.extent > 1:
                    c.create_oval(x-a.extent*r, y-r, x+a.extent*r, y+r, outline=LINE, dash=(3,3))
                c.create_oval(x-r,y-r,x+r,y+r,fill='#264564',outline=color)
                c.create_arc(x-r,y-r,x+r,y+r,start=70,extent=180,style='chord',fill='#386888',outline='')
            c.create_text(x,y-r-12,text=f'{n+1} · {a.name}', fill=color, font=(FONT,-12,'bold'))
            if self.index == n:
                c.create_rectangle(x-r-4,y-r-4,x+r+4,y+r+4,outline=color,dash=(4,3))

    def press(self, event):
        self.canvas.focus_set()
        if not self.flush():
            return
        for i in reversed(range(len(self.targets))):
            x, y, r = self.targets[i]
            if abs(event.x-x) <= r+4 and abs(event.y-y) <= r+4:
                self.index = i
                self.refresh()
                self.pane(1)
                self.drag = (event.x, event.y, self.layout, self.scale)
                break

    def motion(self, event):
        if self.drag:
            x, y, layout, s = self.drag
            items = list(layout.items)
            p = items[self.index]
            def shifted(value, delta):
                return max(-1000000, min(1000000, round(value + delta/s)))
            items[self.index] = replace(p, x=shifted(p.x, event.x-x), y=shifted(p.y, event.y-y))
            self.layout = replace(layout, items=tuple(items))
            self.draw()

    def release(self, event):
        if self.drag:
            layout, self.layout = self.layout, self.drag[2]
            self.drag = None
            self.change(layout, self.index)
