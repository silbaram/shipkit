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

from studio_i18n import tr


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
        self.buttons(form, [(tr('New'), self.new), (tr('Open directory'), self.open)])
        self.build_tree(form)
        self.add_btn, self.remove_btn = self.buttons(form, [(tr('Add body'), self.add), (tr('Delete'), self.remove)])
        self.remove_btn.config(fg=WARN)
        self.title = label(form, size=14, bold=True, color=ACCENT, width=1)
        self.title.pack(fill='x', pady=(10, 4))
        self.name_entry = self.row(form, [(tr('Name'), self.name)])[0]
        self.source_buttons = self.buttons(form, [(tr('Use current planet'), self.current), (tr('Choose settings'), self.choose)])
        self.options = tk.Frame(form, bg=PANEL)
        self.options.pack(fill='x')
        self.presets = tk.Frame(self.options, bg=PANEL)
        self.buttons(self.presets, [(tr('Default star'), lambda: self.preset('Star')),
                                    (tr('Default black hole'), lambda: self.preset('Black Hole'))])
        self.motion = tk.Frame(self.options, bg=PANEL)
        self.parent_box = self.row(self.motion, [(tr('Orbit around'), self.around)])[0]
        self.row(self.motion, [(tr('Radius (px)'), self.orbit), (tr('Diameter (px)'), self.diameter)])
        self.row(self.motion, [(tr('Period (s)'), self.period), (tr('Phase (°)'), self.phase)])
        self.reset_btn, self.save_btn = self.buttons(form, [(tr('Discard edits'), self.reset), (tr('Save'), self.save)], 1)
        right = tk.Frame(self, bg=PANEL, padx=18, pady=16)
        right.pack(fill='both', expand=True)
        top = tk.Frame(right, bg=PANEL)
        top.pack(fill='x')
        label(top, tr('Orbit preview'), 16, bold=True).pack(side='left')
        self.export_btn = button(top, tr('Export game pack'), self.export)
        self.export_btn.config(pady=4)
        self.location = button(top, tr('Open folder'), lambda: self.open_path(self.folder))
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
            label(cell, title, width=12 if len(items) == 1 else 10).pack(side='left')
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
            tr('Edit system'), tr('Discard unsaved changes to this body?'), parent=self)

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
        path = filedialog.askdirectory(parent=self, title=tr('Folder containing system.json for a 2D system'), mustexist=True)
        if path:
            try:
                folder = output_folder(path)
                data = systems.load(folder)
                if self.discard():
                    self.accept(folder, data, data['centre']['name'])
                    self.feedback.complete(tr('System opened'))
            except (OSError, ValueError) as exc:
                messagebox.showerror(tr('Open 2D system'), guidance(exc), parent=self)

    def accept(self, folder, data, selected, *, previous=None):
        self.data, self.folder, self.selected = data, folder, selected
        self.preview.reset()
        self.items = {b['name']: b for b in orbits.ordered(data)}
        self.reset()
        self.item = Result.system(folder, data)
        self.library.remember(self.item, previous)

    def export(self):
        if self.dirty() or self.mode != 'edit':
            messagebox.showinfo(tr('Export game pack'), tr('Save or discard changes before exporting.'), parent=self)
            return
        try:
            systems.check_target(self.folder, self.data)
        except (ValueError, OSError) as exc:
            messagebox.showerror(tr('Export game pack'), guidance(exc), parent=self)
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
            self.feedback.complete(tr('Change selection'))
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
        self.path.config(text=tr('Select a center and save in a new folder.') if mode == 'new' else str(self.folder))
        self.save_btn.config(text={'new': tr('Save new system'), 'add': tr('Save addition'), 'edit': tr('Save changes')}[mode])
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
            text = tr('Save a new system or open one from Recent.')
        else:
            self.export_btn.pack(side='right')
            self.location.pack(side='right', padx=6)
            count = len(self.data['bodies']) + 1
            text = (tr('Saved  ·  Center {0}  ·  Bodies {1}  ·  Game pack exports to a new folder.', self.data['centre']['name'], count)
                    if saved else tr('Unsaved preview  ·  Save or discard edits before exporting.'))
        self.summary.config(text=text, fg=WARN if not saved and self.mode != 'new' else MUTED)

    def preset(self, kind):
        settings = self.default('sun') if kind == 'Star' else dict(type=kind, seed=7, pixels=100,
                                                                   export=dict(frames=16, columns=8, fps=6))
        self.use(settings)

    def current(self):
        try:
            page = self.planet_page()
            if not page:
                raise ValueError(tr('Set up a body in Planets first.'))
            self.use(page.settings())
        except ValueError as exc:
            messagebox.showerror(tr('Use current planet'), guidance(exc), parent=self)

    def choose(self):
        path = filedialog.askopenfilename(parent=self, title=tr('Choose planet settings'), filetypes=[(tr('Planet settings'), '*.json')])
        if path:
            try:
                self.use(spec.read(path), Path(path))
            except (ValueError, OSError) as exc:
                messagebox.showerror(tr('Planet settings'), guidance(exc), parent=self)

    def use(self, settings, source=None):
        spec.check(settings)
        if self.centre and settings['type'] not in orbits.CENTRE_TYPES:
            raise ValueError(tr('Choose a Star or Black Hole for the center.'))
        if not self.centre and settings['type'] in spec.NO_NORMALS:
            raise ValueError(tr('Choose a planet, gas giant or asteroid for the orbit.'))
        self.settings, self.source = settings, source
        self.changed()

    def candidate(self):
        name = self.name.get().strip()
        if self.mode == 'new':
            return orbits.create(name, self.settings)
        if self.mode == 'add' and name in self.items:
            raise ValueError(tr('This name is in use. Enter a different name.'))
        if self.centre:
            data = dict(self.data, centre=dict(self.data['centre'], spec=self.settings))
            orbits.check_tree(data)
            return data
        try:
            orbit, period, phase = (float(v.get()) for v in (self.orbit, self.period, self.phase))
            diameter = float(self.diameter.get()) if self.diameter.get().strip() else None
        except ValueError:
            raise ValueError(tr('Enter numbers for radius, diameter, period and phase. Leave diameter blank for automatic sizing.')) from None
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
        action = tr('Center') if self.centre else tr('Add') if self.mode == 'add' else tr('Edit')
        if self.mode != 'edit':
            self.tree.item('@draft', text=tr('{0}  (draft)', self.name.get()), values=(kind,))
            if self.mode == 'add' and self.tree.exists(self.around.get()):
                self.tree.move('@draft', self.around.get(), 'end')
                self.tree.see('@draft')
        self.title.config(text=tr('{0}    ·    {1}    ·    Seed {2}', action, kind, self.settings.get('seed', 0)))
        try:
            data = self.candidate()
        except ValueError as exc:
            self.hint.config(text=guidance(exc), fg=DANGER)
            return
        self.preview.show(data, self.name.get().strip())
        warning = next(orbits.overlaps(data), None)
        if warning:
            a, b, gap = warning
            self.hint.config(text=tr('{0} and {1} may overlap. Allow at least {2:g} px between orbits.', a, b, gap), fg=WARN)
        elif self.centre:
            self.hint.config(text=tr('Save a star or black hole as the center before adding bodies.') if self.mode == 'new'
                             else tr('Select a parent in the list and click Add body.'), fg=MUTED)
        else:
            self.hint.config(text=tr('0 stops, negative reverses. Blank diameter uses the smallest sheet.'), fg=MUTED)

    def remove(self):
        name = self.selected
        body = self.items[name]
        children = [b['name'] for b in self.data['bodies'] if b['around'] == name]
        if children:
            messagebox.showwarning(tr('Cannot delete'), tr('Move or delete bodies orbiting {0} first.\n', name)
                                   + ', '.join(children), parent=self)
            return
        if self.centre or self.job or not self.discard():
            return
        if not messagebox.askyesno(tr('Delete body'), tr('Delete {1} orbiting {0}?\nThis removes the body from the system and deletes its settings, sheets and scenes.\nOther files you added will remain.', body['around'], name), parent=self):
            return
        try:
            after = orbits.remove(self.data, name)
            SystemJob.start(self.folder, self.data, after, name)
            self.accept(self.folder, after, body['around'])
            self.feedback.complete(tr('Body deleted'))
        except (OSError, ValueError) as exc:
            messagebox.showerror(tr('Delete body'), guidance(exc), parent=self)

    def save(self):
        if self.job or self.closing:
            return
        try:
            after = self.candidate()
            before, folder = self.data, self.folder
            if self.mode == 'new':
                path = filedialog.askdirectory(parent=self, title=tr('Folder for the new system'))
                if not path:
                    return
                before, folder = None, output_folder(path)
            name = self.name.get().strip()
            self.job = SystemJob.start(folder, before, after, name, self.source)
            if not self.job:
                self.accept(folder, after, name)
                self.feedback.complete(tr('System saved'))
                return
        except (OSError, ValueError) as exc:
            self.feedback.recover(self.save, exc=exc)
            return
        self.busy(True)
        self.feedback.running(tr('Task'))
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
            self.feedback.complete(tr('System saved'), job)
        except (OSError, ValueError, RuntimeError) as exc:
            self.feedback.recover(self.save, job, exc)
        finally:
            job.temp.cleanup()
