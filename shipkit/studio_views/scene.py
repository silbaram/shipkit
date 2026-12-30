"""Arrange independent instances in logical pixels. Real rendering stays in Godot."""
from dataclasses import replace
import math
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from uuid import uuid4

from studio_results import Result, inspect_result
from ship_projections import PROJECTIONS
from studio_scene import Asset, Layout, PLACEMENT_TYPES, SHIPS
from .game import GameWindow, ERRORS, choose_stack
from .results import ResultPicker
from .tasks import TaskStatus
from .widgets import ACCENT, BG, FIELD, FONT, LINE, MUTED, PANEL, WARN, WHITE, button, label

from studio_i18n import tr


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
        for text, cmd in [(tr('New scene'), self.new), (tr('Open'), self.open), (tr('Save'), self.save),
                          (tr('Save as'), lambda: self.save(True)), (tr('Undo'), self.undo)]:
            self.btn(header, text, cmd).pack(side='left', padx=2)
        self.apply_btn = self.btn(header, tr('Apply to game…'), self.publish, True)
        self.apply_btn.pack(side='right', padx=2)
        self.preview_btn = self.btn(header, tr('Preview ↗'), lambda: self.publish(True))
        self.preview_btn.pack(side='right', padx=3)
        self.status = label(self, color=MUTED, width=1)
        self.status.pack(side='bottom', fill='x', pady=(8, 0))
        self.area = tk.Frame(self, bg=BG)
        self.area.pack(fill='both', expand=True)
        self.area.columnconfigure(1, weight=1)
        self.area.rowconfigure(1, weight=1)
        self.tabs = tk.Frame(self.area, bg=BG)
        for i, text in enumerate((tr('Assets'), tr('Properties'))):
            self.btn(self.tabs, text, lambda n=i: self.pane(n)).pack(side='left', fill='x', expand=True, padx=1)
        self.mode = 0
        self.list_side = left = self.side()
        self.details = right = self.side()
        label(left, tr('Assets'), 16, bold=True).pack(anchor='w')
        label(left, tr('The top item appears in front.'), 12, MUTED).pack(anchor='w', pady=4)
        self.btn(left, tr('＋ Add asset'), lambda: self.pick('add'), True).pack(fill='x', pady=4)
        self.rows = tk.Listbox(left, height=3, bg=BG, fg=WHITE, font=(FONT, -13), relief='flat',
                               bd=4, exportselection=False, selectbackground=LINE, selectforeground=ACCENT)
        self.rows.pack(fill='both', expand=True, pady=4)
        self.rows.bind('<<ListboxSelect>>', self.choose)
        self.pair(left, tr('Forward'), lambda: self.move(1), tr('Back'), lambda: self.move(-1))
        self.pair(left, tr('Duplicate'), self.duplicate, tr('Remove'), self.remove)
        self.pair(left, tr('Replace'), lambda: self.pick('replace'), tr('Relink'), lambda: self.pick('link'))
        self.info = label(right, tr('Select an item'), 14, ACCENT, True, wraplength=196, justify='left')
        self.info.pack(fill='x', pady=(0, 6))
        self.fields = {}
        self.groups = {}
        for name, title in [('x', tr('Center X')), ('y', tr('Center Y')), ('diameter', tr('Diameter px')), ('turn', tr('Period s')),
                            ('angle', tr('Angle °'))]:
            row = self.groups[name] = tk.Frame(right, bg=PANEL)
            label(row, title, width=11).pack(side='left')
            var = self.fields[name] = tk.StringVar(self)
            field = ttk.Entry(row, textvariable=var, width=8)
            field.pack(fill='x', expand=True)
            field.bind('<Return>', lambda _: self.flush())
            var.trace_add('write', self.describe)
        self.field_btn = self.btn(right, tr('Update'), self.flush)
        self.reset_btn = self.btn(right, tr('Use source'), self.reset)
        self.help = label(right, color=MUTED, wraplength=195, justify='left')
        self.help.pack(side='bottom', fill='x', pady=4)
        middle = tk.Frame(self.area, bg=PANEL, padx=10, pady=10)
        middle.grid(row=0, column=1, rowspan=2, sticky='nsew', padx=8)
        strip = tk.Frame(middle, bg=PANEL)
        strip.pack(fill='x', pady=(0, 8))
        label(strip, tr('Layout preview'), 15, bold=True).pack(side='left')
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
        label(middle, tr('Drag to move  ·  Use Preview to check size and motion.'), 12,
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
        name = self.path.name if self.path else tr('New scene')
        saved = tr('Unsaved') if self.dirty() else tr('Saved') if self.path else tr('Empty scene')
        state = tr('Ready for preview or export') if self.layout.items else tr('Add an asset.')
        if self.applied is not None:
            state = tr('Game update pending')
        if self.applied == self.layout and self.values() == self.initial:
            state = tr('Game updated')
        self.status.config(text=tr('{0}  ·  {1}  ·  Assets {2}  ·  {3}', name, saved, len(self.layout.items), state),
                           fg=WARN if self.dirty() else MUTED)

    def refresh(self):
        self.size.set(f'{self.layout.width} × {self.layout.height}')
        self.rows.delete(0, 'end')
        for i, item in reversed(list(enumerate(self.layout.items))):
            hint = item.asset.detail.split(' · ')[0]
            self.rows.insert('end', f'{i+1:02}  {item.asset.name}  ·  {hint}')
            if not item.asset.path.is_file() or item.asset.needs_relink:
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
            hint = tr('Position from the top-left corner.')
            if a.kind == 'backdrop':
                self.reset_btn.pack(fill='x')
                hint = tr('Blank uses source values.\nDiameter {0:g} px · Period {1:g}s\n0 stops, negative reverses.', a.size, a.turn)
            elif a.kind in SHIPS:
                preset = PROJECTIONS.get(a.variant.partition(':')[0])
                hint = (tr('0° points down-right') if preset and preset.azimuth else
                        tr('0° points right, increasing clockwise.'))
            elif a.kind == 'system':
                hint = tr('Edit orbits and periods in 2D System.')
            if not a.path.is_file() or a.needs_relink:
                hint = tr('Missing source. Relink it in Assets.')
            self.help.config(text=hint)
        else:
            self.info.config(text=tr('Add an asset to get started.'))
            self.help.config(text=tr('Arrange planets, ship sheets, slices and systems in one scene.'))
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
            messagebox.showerror(tr('Placement'), tr('Enter numbers for position, angle and period. Diameter must be an integer from 16 to 4096.'), parent=self)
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
                raise ValueError(tr('Source mismatch. Choose Replace to use a different result.'))
            self.put(old.exchange(asset))
        self.feedback.complete(tr('Add to scene') if mode == 'add' else tr('Layout updated'))
        return True

    def pick(self, mode):
        if mode != 'add' and not self.current:
            return
        def accept(path, previous):
            chosen = choose_stack(self, path)
            return bool(chosen and self.insert(Asset.open(chosen), mode))
        entries = [r for r in self.library.entries if r.kind in PLACEMENT_TYPES]
        title = {'add': tr('Add another'), 'replace': tr('Replace selection'), 'link': tr('Relink')}[mode]
        ResultPicker(self.winfo_toplevel(), entries, accept, action=title)

    def discard(self):
        if not self.dirty():
            return True
        choice = messagebox.askyesnocancel(tr('2D Scene'), tr('Save scene changes?\nChoose No to discard them.'), parent=self)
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
        path = filedialog.askopenfilename(parent=self, filetypes=[(tr('Shipkit scene'), '*.json')])
        if path:
            try:
                item, layout = inspect_result(path)
                if item.kind != 'scene':
                    raise ValueError(tr('Choose a scene JSON file. Use Assets to add individual items.'))
                self.restore(layout, item.path)
            except ERRORS as exc:
                messagebox.showerror(tr('Open scene'), str(exc), parent=self)

    def save(self, another=False):
        if not self.flush():
            return False
        path = self.path
        if not path or another:
            selected = filedialog.asksaveasfilename(parent=self, defaultextension='.json',
                                                    initialfile='scene.shipkit.json', filetypes=[(tr('2D Scene'), '*.json')])
            if not selected:
                return False
            path = Path(selected).absolute()
        try:
            if path.exists():
                prev, existing = inspect_result(path)
                if prev.kind != 'scene' or (path == self.path and existing.record() != self.saved.record()):
                    raise ValueError(tr('The file differs or changed on disk. Use Save as.'))
            self.layout.save(path)
        except ERRORS as exc:
            messagebox.showerror(tr('Save scene'), str(exc), parent=self)
            return False
        self.saved, self.path = self.layout, path
        self.library.remember(Result('scene', path, path.stem))
        self.describe()
        self.feedback.complete(tr('Scene saved'))
        return True

    def publish(self, preview=False):
        if self.layout.items and self.flush():
            GameWindow(self, self.layout, self.library, preview=preview, applied=self.mark_applied)

    def mark_applied(self, path):
        self.applied = self.layout if path else None
        self.describe()
        self.feedback.complete(tr('Files applied') if path else tr('Last update undone'))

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
            c.create_text(w/2, h/2, text=tr('Click Add asset or use Add to scene on a result.'),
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
                view, _, count = a.variant.partition(':')
                if view in PROJECTIONS and PROJECTIONS[view].azimuth:
                    step = math.tau / int(count)
                    yaw = PROJECTIONS[view].screen_angle(math.floor(yaw / step + .5 + 1e-9) * step)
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
