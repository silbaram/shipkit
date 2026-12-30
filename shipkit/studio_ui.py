"""Optional Tk window. Only 'shipkit.py studio' imports this module."""
import os
from pathlib import Path
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import catalog
import studio_files
import studio_start
from studio_i18n import language, set_language, tr
from studio_results import History, Result, inspect_result
import studio_compare as compare
from preview_frame import read_frame_m
from studio import Render, next_seed, recent
from studio import Build, Design, FACTION_TEXT, ROLE_TEXT, VARIANT_TEXT, looks, parse_seed, role_names, variants
from studio_gallery import Gallery
from studio_views.preview import Preview, PreviewState
from studio_views.tasks import TaskStatus
from studio_views.widgets import (ACCENT, BG, DANGER, FIELD, FONT, LINE, MUTED, PANEL, PARTS,
                                  VIEWS, WARN, WHITE, apply_style, button, describe, label,
                                  selected_part, ship_id, title)


class Studio:
    def __init__(self, root):
        self.root = root
        self.restart = False
        set_language(studio_start.language(catalog.STUDIO_DIR))
        self.job = self.last = self.photo = None
        self.pinned = self.fixed_photo = None
        self.gallery = None
        self.view = 'persp'
        self.history = recent(catalog.STUDIO_DIR)
        self.library = History(catalog.STUDIO_DIR / 'recent.json', lambda exc: messagebox.showwarning(
            tr('Recent'), tr('Your results are safe. Could not save the recent list.\n{0}', exc), parent=root))
        self.closing = False
        self.controls = []
        self.task = 'model'
        root.title(tr('Shipkit Studio  ·  Ships and planets'))
        root.configure(bg=BG)
        root.geometry(f'{min(1180, root.winfo_screenwidth()-40)}x{min(780, root.winfo_screenheight()-90)}')
        root.minsize(950, 645)
        root.protocol('WM_DELETE_WINDOW', self.close)
        apply_style(root)
        self.header()
        self.workspace = tk.Frame(root, bg=BG)
        self.workspace.pack(fill='both', expand=True, padx=20, pady=(0, 20))
        body = tk.Frame(self.workspace, bg=BG)
        self.pages = {'model': body}
        body.pack(fill='both', expand=True)
        self.left = tk.Frame(body, width=348, bg=PANEL)
        self.left.pack(side='left', fill='y', padx=(0, 14))
        self.left.pack_propagate(False)
        self.history_box = ttk.Combobox(self.left, state='readonly', height=10, font=(FONT, -13))
        self.history_box.pack(fill='x', padx=20, pady=(14, 0))
        self.history_box.bind('<<ComboboxSelected>>', self.reopen)
        self.viewer(body)
        self.form()
        self.select(Design())
        self.history_menu()
        self.tools()
        self.seed_text.trace_add('write', lambda *_: self.update())

    def header(self):
        bar = tk.Frame(self.root, bg=BG, height=68)
        bar.pack(fill='x', padx=22)
        bar.pack_propagate(False)
        logo = tk.Canvas(bar, bg=BG, width=36, height=36, highlightthickness=0)
        logo.pack(side='left', padx=(0, 10))
        logo.create_polygon(2, 27, 18, 2, 34, 27, 18, 20, fill=ACCENT)
        logo.create_polygon(10, 32, 18, 24, 26, 32, 18, 30, fill='#5791c8')
        label(bar, 'Shipkit', 23, bold=True).pack(side='left')
        suffix = label(bar, ' Studio', 23, ACCENT)
        suffix.pack(side='left')
        gap = tk.Frame(bar, bg=BG, width=16)
        gap.pack(side='left')
        self.tabs = {}
        titles = {'model': tr('3D Model'), 'convert': tr('2D Convert'), 'planet': tr('Planets'), 'system': tr('2D System'),
                  'scene': tr('2D Scene')}
        for i, (key, name) in enumerate(titles.items(), 1):
            if key == 'planet':
                tk.Frame(bar, bg=LINE, width=1, height=24).pack(side='left', padx=10)
            tab = button(bar, f'{name}  Ctrl+{i}', lambda k=key: self.switch(k))
            tab.config(padx=9)
            tab.pack(side='left', padx=2)
            self.tabs[key] = tab
            self.root.bind(f'<Control-Key-{i}>', lambda event, k=key: self.switch(k))

        def fit_tabs(event):
            # Leave room for the progress label and all three recovery actions.
            compact = event.width < 1270
            narrow = event.width < 1080
            logo.config(width=0 if compact else 36)
            logo.pack_configure(padx=(0, 0 if compact else 10))
            gap.config(width=6 if compact else 16)
            suffix.config(text='' if compact else ' Studio')
            self.recent_btn.config(padx=5 if compact else 12)
            self.license_btn.config(padx=4 if narrow else 6)
            self.guide_btn.config(text=tr('Help') if compact else tr('Start & tools'))
            for i, (key, title) in enumerate(titles.items(), 1):
                if narrow:
                    title = {'model': '3D', 'convert': '2D', 'system': tr('System'), 'scene': tr('Scene')}.get(key, title)
                elif event.width >= 1580:
                    title = f'{title}  Ctrl+{i}'
                self.tabs[key].config(text=title, padx=4 if compact else 9)

        bar.bind('<Configure>', fit_tabs)
        self.recent_btn = button(bar, tr('Recent'), self.recent_dialog)
        self.recent_btn.pack(side='left', padx=(10, 0))
        self.guide_btn = button(bar, tr('Start & tools'), self.guide)
        self.guide_btn.config(padx=6)
        self.guide_btn.pack(side='left', padx=(5, 0))
        self.root.bind('<F2>', lambda _: self.guide())
        self.license_btn = button(bar, tr('Licenses'), self.licenses)
        self.license_btn.config(padx=6)
        self.license_btn.pack(side='left', padx=(5, 0))
        self.language_btn = button(bar, self.other_language(), self.change_language)
        self.language_btn.config(padx=6, fg=ACCENT)
        self.language_btn.pack(side='left', padx=(5, 0))
        self.root.bind('<F1>', lambda _: self.licenses())
        self.root.bind('<Control-o>', lambda _: self.recent_shortcut())
        self.navigation()
        self.feedback = TaskStatus(bar, self.cancel)
        self.feedback.on_check = self.guide
        self.feedback.pack(side='right')
        self.cancel_btn = self.feedback.cancel
        self.status = self.feedback.message
        self.task_status = {'model': self.feedback}

    def first_run(self):
        if studio_start.should_open(self.library.path.parent, bool(self.history or self.library.entries)):
            self.guide(first=True)

    def other_language(self):
        return '한국어' if language() == 'en' else 'English'

    def change_language(self, welcome=None, first=False):
        if self.closing or self.job or self.gallery or self.pixel_busy() or self.root.grab_current() != welcome:
            return
        if not first:
            prompt = tr('Restart Studio in Korean? Unsaved inputs will reset. Saved files will stay intact.')
            if not messagebox.askyesno(tr('Language'), prompt, parent=welcome or self.root):
                return
        if not self.confirm_close():
            return
        target = 'ko' if language() == 'en' else 'en'
        # An untouched first-run checkbox must still open the translated guide.
        show = None
        if welcome and welcome.show_again.get() != welcome.initial_show:
            show = welcome.show_again.get()
        try:
            studio_start.remember(self.library.path.parent, show, language=target)
        except OSError as exc:
            messagebox.showerror(tr('Language'), tr('Could not save the language. Studio will stay open.\n{0}', exc),
                                 parent=welcome or self.root)
            return
        self.restart = True
        self.root.destroy()

    def guide(self, check=None, retry=None, *, first=False):
        if self.closing or self.root.grab_current() or self.job or self.gallery or self.pixel_busy():
            return
        from studio_views.welcome import Welcome
        switch = None if retry else lambda win: self.change_language(win, first)
        return Welcome(self.root, self.library.path.parent, self.begin, check, retry,
                       change_language=switch, language_label=self.other_language())

    def begin(self, task):
        page = self.switch(task)
        if page is None:
            return
        if task == 'convert':
            page.choose_model()
            (page.convert_btn if page.model else page.choose_btn).focus_set()
        elif task == 'model':
            self.make.focus_set()
        else:
            page.create.focus_set()

    def licenses(self):
        from studio_views.licenses import show
        if not self.root.grab_current():
            show(self.root)

    def navigation(self, busy=False):
        self.language_btn.config(state='disabled' if busy else 'normal')
        self.guide_btn.config(state='disabled' if busy else 'normal')
        self.recent_btn.config(state='disabled' if busy else 'normal')
        for key, tab in self.tabs.items():
            active = key == self.task
            tab.config(state='disabled' if busy else 'normal', bg=ACCENT if active else FIELD,
                       fg=BG if active else WHITE, disabledforeground=BG if active else MUTED)

    def switch(self, task):
        if self.job or self.gallery or self.closing or self.root.grab_current() or self.pixel_busy():
            return
        if task not in self.pages:
            try:
                self.pages[task] = self.create_pixel_page(task)
            except (ModuleNotFoundError, OSError, ValueError) as exc:
                messagebox.showerror(tr('Open work'), tr('Check the files required for 2D tools.\n{0}', exc), parent=self.root)
                return
            self.task_status[task] = self.pages[task].feedback
            self.task_status[task].on_check = self.guide
        page = self.pages[task]
        if task == 'convert':
            # Incomplete edits belong to the form. Only a verified result supplies a GLB.
            try:
                draft = self.settings()
            except ValueError:
                draft = None
            page.selection(self.last, self.pinned, draft, self.seed_text.get())
        if task != self.task:
            self.pages[self.task].pack_forget()
            self.task_status[self.task].pack_forget()
            self.task = task
            page.pack(fill='both', expand=True)
            self.task_status[task].pack(side='right')
            self.navigation()
            self.tabs[task].focus_set()
        return page

    def create_pixel_page(self, task):
        args = self.workspace, self.open_path, self.navigation, self.feedback.master
        if task == 'scene':
            from studio_views.scene import ScenePanel
            return ScenePanel(self.workspace, self.open_path, self.feedback.master, self.library)
        if task == 'system':
            from studio_views.system import SystemPanel
            panel = SystemPanel(*args, lambda: self.pages.get('planet'), self.library)
        else:
            from studio_views.pixel import PlanetPanel, ShipPanel
            panel = {'convert': ShipPanel, 'planet': PlanetPanel}[task](*args, self.library)
        panel.add_to_scene = self.add_to_scene
        return panel

    def add_to_scene(self, asset):
        page = self.switch('scene')
        if page is not None:
            page.insert(asset)
            page.pane(1)

    def pixel_busy(self):
        return self.task != 'model' and self.pages[self.task].job is not None

    def recent_dialog(self):
        from studio_views.results import ResultPicker
        return ResultPicker(self.root, self.library.with_ships(self.history), self.restore_result)

    def recent_shortcut(self):
        if not self.closing and not self.root.grab_current() and self.recent_btn['state'] == 'normal':
            self.recent_dialog()
        return 'break'

    def convert_selected(self):
        # An explicit action on this result supersedes a previously selected external GLB.
        if self.last:
            page = self.switch('convert')
            if page is not None:
                page.use_selected()
                page.convert_btn.focus_set()

    def restore_result(self, path, previous=None):
        if self.job or self.pixel_busy() or self.closing or self.gallery or self.root.grab_current():
            return False
        if Path(path).name == 'ships.json':
            from studio_views.game import choose_stack
            path = choose_stack(self.root, Path(path))
            if not path:
                return False
        item, payload = inspect_result(path, previous)
        if previous is None and item.kind == 'ships':
            item = next((r for r in self.library.entries if r.path == item.path and r.kind == 'ships'), item)
        if previous and (previous.kind != item.kind or
                         previous.path != item.path and (previous.name, previous.seed) != (item.name, item.seed)):
            raise ValueError(tr('This result differs from your selection. Use Open other file to open it separately.'))
        if item.kind == 'model':
            self.switch('model')
            return self.activate(payload, previous=previous)
        elif item.kind == 'scene':
            page = self.switch('scene')
            return page is not None and page.restore(payload, item.path, previous)
        elif item.kind == 'stack':
            from studio_views.game import stack_dialog
            page = self.switch('convert')
            if page is None:
                return False
            self.library.remember(item, previous)
            stack_dialog(page, item.path)
        elif item.kind == 'system':
            page = self.switch('system')
            if page is None or not page.discard():
                return False
            page.accept(item.folder, payload, item.name, previous=previous)
            page.feedback.complete(tr('System opened'))
        else:
            page = self.switch('convert' if item.kind == 'ships' else 'planet')
            if page is None:
                return False
            page.restore_result(item, payload, previous=previous)
        return True

    def viewer(self, parent):
        self.right = right = tk.Frame(parent, bg=PANEL)
        right.pack(fill='both', expand=True)
        tools = tk.Frame(right, bg=PANEL)
        tools.pack(fill='x', padx=12, pady=10)
        self.angles = {}
        for key, name in VIEWS.items():
            btn = button(tools, name, lambda view=key: self.request_view(view))
            btn.config(padx=10, pady=5)
            btn.pack(side='left', padx=(0, 3))
            self.angles[key] = btn
        self.pin_btn = button(tools, tr('Pin to compare'), self.pin)
        self.pin_btn.config(pady=5)
        self.pin_btn.pack(side='right')
        self.swap_btn = button(tools, tr('Swap'), self.swap_pair)
        self.swap_btn.config(padx=8, pady=5)
        self.scale = ttk.Combobox(tools, state='readonly', values=(tr('Fit'), tr('True scale')),
                                  width=9, font=(FONT, -13))
        self.scale.current(0)
        self.scale.bind('<<ComboboxSelected>>', self.draw)
        details = tk.Frame(right, bg=PANEL)
        details.pack(side='bottom', fill='x', padx=21, pady=16)
        heading = tk.Frame(details, bg=PANEL)
        heading.pack(fill='x')
        self.restore = button(heading, tr('Restore'), self.restore_last)
        self.restore.config(pady=1, fg=ACCENT)
        self.export_btn = button(heading, tr('Export ship'), self.export_dialog)
        self.export_btn.config(pady=3, fg=ACCENT)
        self.export_btn.pack(side='right', padx=(8, 0))
        self.name = label(heading, size=18, bold=True, justify='left')
        self.name.pack(side='left', fill='x', expand=True, padx=(0, 6))
        self.name.bind('<Configure>', lambda e: self.name.config(wraplength=e.width))
        self.meta = label(details, color=MUTED, wraplength=500, justify='left')
        self.meta.pack(fill='x', pady=(4, 2))
        self.result_note = label(details, color=MUTED, wraplength=495, justify='left')
        self.result_note.pack(fill='x', pady=(0, 9))
        self.file_actions = files = tk.Frame(details, bg=PANEL)
        self.convert_btn = button(files, tr('Convert to 2D'), self.convert_selected)
        self.convert_btn.config(fg=ACCENT)
        self.open_btn = button(files, tr('Open folder'), self.open_folder)
        self.open_btn.pack(side='right', padx=(10, 0))
        self.spec_btn = button(files, tr('Blueprint'), lambda: self.open_path(self.last.blueprint))
        self.spec_btn.pack(side='right', padx=(8, 0))
        self.copy_btn = button(files, tr('Copy command'), self.copy_command)
        self.copy_btn.pack(side='right', padx=(8, 0))
        self.path = tk.Entry(files, readonlybackground=PANEL, fg=MUTED, relief='flat',
                             font=(FONT, -13), highlightthickness=0)
        self.path.bind('<Configure>', lambda e: e.widget.xview_moveto(1))
        self.path.pack(fill='x', expand=True, pady=6)
        self.canvas = tk.Canvas(right, bg='#101b29', highlightthickness=1, highlightbackground=LINE)
        self.preview = Preview(self.canvas)
        self.canvas.pack(fill='both', expand=True)
        self.canvas.bind('<Configure>', self.draw)
        self.canvas.tag_bind('diff', '<Button-1>', self.details)
        self.canvas.tag_bind('diff', '<Enter>', lambda _: self.canvas.config(cursor='hand2'))
        self.canvas.tag_bind('diff', '<Leave>', lambda _: self.canvas.config(cursor=''))

    def field(self, parent, caption, entry=False):
        row = tk.Frame(parent, bg=PANEL)
        row.pack(fill='x', pady=(0, 4))
        label(row, caption, 14, bold=True).pack(side='left')
        hint = label(row, size=12, color=MUTED)
        hint.pack(side='right')
        if entry:
            controls = tk.Frame(parent, bg=PANEL)
            controls.pack(fill='x', pady=(0, 8))
            widget = ttk.Entry(controls, width=5, font=(FONT, -15))
            widget.pack(side='left', fill='x', expand=True)
            self.steps = {}
            for step, text in ((-1, tr('Prev')), (1, tr('Next')), (None, tr('Random'))):
                btn = button(controls, text, lambda n=step: self.navigate(n))
                btn.config(padx=9, pady=6)
                btn.pack(side='left', padx=(4, 0))
                self.steps[step] = btn
        else:
            widget = ttk.Combobox(parent, state='readonly', font=(FONT, -14), height=12)
            widget.pack(fill='x', pady=(0, 8))
        self.controls.append(widget)
        return widget, hint

    def form(self):
        bottom = tk.Frame(self.left, bg=PANEL)
        bottom.pack(side='bottom', fill='x', padx=20, pady=(4, 14))
        actions = tk.Frame(bottom, bg=PANEL)
        actions.pack(side='bottom', fill='x')
        self.make = button(actions, tr('Build ship'), self.start, True)
        self.make.pack(side='left', expand=True, fill='x', ipady=4, padx=(0, 3))
        self.browse_btn = button(actions, tr('View 4 seeds'), self.browse)
        self.browse_btn.config(fg=ACCENT)
        self.browse_btn.pack(side='right', fill='both', padx=(3, 0))
        self.controls.append(self.browse_btn)
        self.save_btn = button(bottom, tr('Save settings'), self.save_settings)
        self.load_btn = button(bottom, tr('Open settings'), self.load_settings)
        self.save_btn.pack(side='left', expand=True, fill='x', padx=(0, 3), pady=(0, 8))
        self.load_btn.pack(side='right', expand=True, fill='x', padx=(3, 0), pady=(0, 8))
        self.controls += [self.save_btn, self.load_btn]
        self.scroll = tk.Canvas(self.left, bg=PANEL, highlightthickness=0)
        self.scroll.pack(fill='both', expand=True)
        scrollbar = ttk.Scrollbar(self.left, command=self.scroll.yview)
        self.scroll.config(yscrollcommand=scrollbar.set)
        form = tk.Frame(self.scroll, bg=PANEL)
        self.scroll.create_window(20, 14, window=form, width=308, anchor='nw')
        def fit(event):
            height = form.winfo_reqheight() + 20
            self.scroll.config(scrollregion=(0, 0, 348, height))
            if height > self.scroll.winfo_height():
                scrollbar.place(relx=1, anchor='ne', height=self.scroll.winfo_height())
            else:
                scrollbar.place_forget()
        form.bind('<Configure>', fit)
        self.scroll.bind('<Configure>', fit)
        def wheel(event):
            if str(event.widget).startswith(str(self.left) + '.') and not isinstance(event.widget, ttk.Combobox):
                self.scroll.yview_scroll(-int(event.delta / 120), 'units')
        self.root.bind('<MouseWheel>', wheel, add='+')
        self.role, self.role_hint = self.field(form, tr('Class'))
        self.faction, self.look_hint = self.field(form, tr('Faction'))
        self.variant, self.variant_hint = self.field(form, tr('Variant'))
        self.seed, hint = self.field(form, tr('Seed'), True)
        self.seed_text = tk.StringVar(self.root)
        self.seed.config(textvariable=self.seed_text)
        hint.config(text=tr('Buttons open or build a ship immediately.'))
        self.roles = role_names()
        self.role.config(values=[ROLE_TEXT.get(r, (r,))[0] for r in self.roles])
        self.role.bind('<<ComboboxSelected>>', self.refresh)
        self.faction.bind('<<ComboboxSelected>>', self.refresh)
        self.variant.bind('<<ComboboxSelected>>', self.update)
        self.seed.bind('<Return>', lambda e: self.start())
        self.part_key, self.parts = None, (None,)
        self.part_box, self.part_hint = self.field(form, tr('Part'))
        self.part_box.bind('<<ComboboxSelected>>', self.update)
        options = tk.Frame(form, bg=PANEL)
        options.pack(fill='x')
        self.auto_btn = button(options, tr('Reset to auto'), self.restore_auto)
        self.auto_btn.config(fg=ACCENT)
        self.auto_btn.pack(side='left', fill='x', expand=True, padx=(0, 3))
        self.controls += [self.auto_btn, self.part_box]
        self.toggle = button(options, tr('＋  Options'), self.expand)
        self.toggle.pack(side='right', fill='x', expand=True, padx=(3, 0))
        self.extra = tk.Frame(form, bg=PANEL)
        self.hi, self.wear, self.embed = (tk.BooleanVar(self.root) for _ in range(3))
        for i, (name, var) in enumerate(((tr('High quality'), self.hi), (tr('Wear'), self.wear),
                                         (tr('Embed textures in GLB'), self.embed))):
            cb = ttk.Checkbutton(self.extra, text=name, variable=var, command=self.update)
            cb.grid(row=i//2, column=i%2, sticky='w', pady=2)
            self.controls.append(cb)
        label(self.extra, tr('Output folder'), 13, bold=True).grid(row=2, column=0, sticky='w', pady=(6, 4))
        reset = button(self.extra, tr('Default'), self.default_parent)
        reset.config(pady=1, padx=6, fg=MUTED)
        reset.grid(row=2, column=1, sticky='e')
        self.extra.columnconfigure((0, 1), weight=1, uniform='option')
        choose = button(self.extra, tr('Browse'), self.choose_parent)
        choose.config(pady=3)
        choose.grid(row=3, column=1, sticky='e')
        self.location = tk.Entry(self.extra, readonlybackground=PANEL, fg=MUTED, relief='flat',
                                 width=1, font=(FONT, -12), highlightthickness=0)
        self.location.grid(row=3, column=0, columnspan=2, sticky='ew', padx=(0, 98))
        self.controls += [reset, choose]

    def expand(self):
        if self.extra.winfo_manager():
            self.extra.pack_forget()
            self.toggle.config(text=tr('＋  Options'))
        else:
            self.extra.pack(fill='x', pady=(6, 0))
            self.toggle.config(text=tr('－  Options'))
        self.root.after_idle(lambda: self.scroll.yview_moveto(1 if self.extra.winfo_manager() else 0))

    def default_parent(self):
        self.set_parent(catalog.STUDIO_DIR)

    def choose_parent(self):
        path = filedialog.askdirectory(parent=self.root, title=tr('Select a parent folder for your work'),
                                       initialdir=self.parent if self.parent.is_dir() else Path.cwd())
        if path:
            self.set_parent(Path(path))

    def set_parent(self, parent):
        self.parent = parent
        self.remember(recent(parent))
        self.update()

    def select(self, design):
        self.role.current(self.roles.index(design.role))
        self.hi.set(design.profile == 'hi')
        self.wear.set(design.wear)
        self.embed.set(design.embed)
        self.parent = design.parent
        self.seed_text.set(str(design.seed))
        self.refresh(design=design)
        self.part_box.current(self.parts.index(design.part))
        self.update()
        self.scroll.yview_moveto(0)

    def refresh(self, event=None, design=None):
        role = self.roles[self.role.current()]
        prev_look = design.look if design else self.looks[self.faction.current()]
        prev_variant = design.variant if design else self.variants[self.variant.current()]
        try:
            recipe = catalog.recipe(role)
        except (SystemExit, OSError) as exc:
            if design is not None: raise
            self.role.current(self.roles.index(self.current_role))
            self.faction.current(self.looks.index(self.current_look))
            self.failure(str(exc))
            return
        self.looks = looks(recipe)
        look = prev_look if prev_look in self.looks else self.looks[0]
        self.current_role, self.current_look = role, look
        self.faction.config(values=[FACTION_TEXT[k][0] for k in self.looks])
        self.faction.current(self.looks.index(look))
        self.variants = variants(recipe, look)
        variant = prev_variant if prev_variant in self.variants else None
        self.variant.config(values=[(tr('Family  ·  ') if k else '') + VARIANT_TEXT.get(k, (k,))[0]
                                    for k in self.variants])
        self.variant.current(self.variants.index(variant))
        length = '–'.join(map(str, recipe['size']))
        self.role_hint.config(text=f'{length} m  ·  ' + ROLE_TEXT.get(role, ('', role))[1])
        self.look_hint.config(text=FACTION_TEXT[look][1])
        self.update()
        changes = []
        if prev_look != look:
            changes.append(tr('Faction changed  ·  ') + FACTION_TEXT[look][0])
        if prev_variant != variant:
            name = VARIANT_TEXT.get(prev_variant, (prev_variant,))[0]
            changes.append(tr('{0} is unavailable. Using Standard hull.', name))
        if changes:
            self.status.config(text='    '.join(changes), fg=WARN)

    def settings(self):
        return Design(self.roles[self.role.current()], self.looks[self.faction.current()],
                      self.variants[self.variant.current()], parse_seed(self.seed_text.get()),
                      'hi' if self.hi.get() else 'game', self.wear.get(), self.embed.get(), self.parent,
                      self.parts[self.part_box.current()])

    def restore_auto(self):
        self.part_box.current(0)
        self.update()
        self.status.config(text=tr('Auto restored. Click Build ship to apply.'), fg=ACCENT)

    def part_options(self, variant):
        key = self.current_role, self.current_look, variant
        reset = False
        if key != self.part_key:
            prev = self.parts[self.part_box.current()]
            self.part_key = key
            self.parts = (None, *catalog.part_choices(*key))
            self.part_box.config(values=[PARTS[k] for k in self.parts])
            reset = prev not in self.parts
            self.part_box.current(0 if reset else self.parts.index(prev))
        enabled = len(self.parts) > 1
        self.part_box.config(state='readonly' if enabled else 'disabled')
        self.auto_btn.config(state='normal' if self.part_box.current() else 'disabled')
        self.part_hint.config(text=tr('Other parts and hull ID stay the same.') if enabled else tr('Standard Miner or Vanguard Fighter only'))
        return reset

    def update(self, event=None):
        if self.job: return
        variant = self.variants[self.variant.current()]
        reset = self.part_options(variant)
        self.variant_hint.config(text=VARIANT_TEXT.get(variant, ('', tr('Uses family-specific equipment.')))[1])
        self.show_path(self.location, self.parent)
        self.tools()
        try:
            design = self.settings()
        except ValueError as exc:
            if self.last: self.restore.pack(side='right', before=self.name)
            self.result_note.config(text=tr('Check the seed. Your result is unchanged.') if self.last else
                                    tr('Enter a seed or reopen a ship from Recent.'), fg=WARN)
            self.status.config(text=str(exc), fg=WARN)
            return
        if not self.last:
            self.name.config(text=title(design))
            self.meta.config(text=describe(design))
            self.show_path(self.path, self.parent.absolute())
        elif design != self.last.design:
            self.restore.pack(side='right', before=self.name)
        else:
            self.restore.pack_forget()
        self.show_selection(design)
        if reset:
            self.status.config(text=tr('Unsupported part. Using Auto.'), fg=WARN)
        elif self.last and self.last.design != design:
            self.status.config(text=tr('Settings changed   ·   Click Build ship to apply.'), fg=ACCENT)
        else:
            self.status.config(text=tr('●   Ready to build'), fg=ACCENT)

    def show_selection(self, design):
        if not self.last:
            text = tr('Save settings keeps inputs only. Click Build ship to create the GLB.')
        elif design != self.last.design:
            change = tr('Input {0} (unbuilt)', design.seed) if design.seed != self.last.design.seed else tr('Settings changed')
            text = tr('{0}  ·  Export and conversion use the selected ship (seed {1}).', change, self.last.design.seed)
            self.result_note.config(text=text, fg=WARN)
            return
        else:
            text = tr('Selected GLB  ·  {0}  ·  Convert to 2D or export this ship.', self.last.model.name)
        self.result_note.config(text=text, fg=MUTED)

    def show_path(self, entry, path):
        entry.config(state='normal')
        entry.delete(0, 'end')
        entry.insert(0, str(path))
        entry.xview_moveto(1)
        entry.config(state='readonly')

    def pair(self):
        return self.last and self.pinned and self.pinned.folder != self.last.folder

    def tools(self):
        idle = self.job is None and self.gallery is None
        ready = self.last is not None and idle
        if self.last:
            self.file_actions.pack(fill='x')
            self.convert_btn.pack(side='right', before=self.open_btn, padx=(8, 0))
            self.convert_btn.config(state='normal' if ready else 'disabled')
        for widget in (*self.angles.values(), self.pin_btn, self.open_btn, self.spec_btn, self.copy_btn, self.export_btn):
            widget.config(state='normal' if ready else 'disabled')
        for key, btn in self.angles.items():
            btn.config(bg=ACCENT if key == self.view else FIELD, fg=BG if key == self.view else WHITE)
        self.pin_btn.config(text=tr('Unpin') if self.pinned else tr('Pin to compare'),
                            fg=ACCENT if self.pinned else WHITE)
        if self.pair():
            self.swap_btn.pack(side='right', padx=(0, 6))
            self.scale.pack(side='right', padx=(0, 8))
        else:
            self.swap_btn.pack_forget()
            self.scale.pack_forget()
        self.swap_btn.config(state='normal' if ready else 'disabled')
        self.scale.config(state='readonly' if ready else 'disabled')
        self.history_box.config(state='readonly' if self.history and idle else 'disabled')
        try:
            number = parse_seed(self.seed_text.get())
        except ValueError:
            number = None
        for step, btn in self.steps.items():
            valid = step is None or (number is not None and (number > 0 or step > 0))
            btn.config(state='normal' if idle and valid else 'disabled')

    def history_menu(self):
        labels = [tr('{0:02}  Seed {1}  ·  {2}  ·  {3}  ·  {4}', i, s.design.seed, title(s.design), PARTS[s.design.part], s.design.profile)
                  for i, s in enumerate(self.history, 1)]
        self.history_box.config(values=labels)
        self.history_box.set(tr('Recent ships   ·   {0}', len(labels)))

    def remember(self, ships):
        folders = {s.folder for s in ships}
        self.history = (ships + [s for s in self.history if s.folder not in folders])[:20]
        self.history_menu()
        self.tools()

    def reopen(self, event):
        index = self.history_box.current()
        if not self.job and index >= 0:
            self.history_menu()
            self.activate(self.history[index])

    def navigate(self, step):
        if self.job or self.gallery: return
        try:
            n = parse_seed(self.seed.get())
        except ValueError:
            if step is not None: return
            n = 0
        if not n and step == -1: return
        self.seed_text.set(str(next_seed(n, step)))
        design = self.settings()
        ship = self.cached_ship(design)
        if ship:
            self.activate(ship)
        else:
            self.start()

    def cached_ship(self, design):
        for ship in self.history:
            if ship.design != design: continue
            try:
                ship.load()
            except (OSError, ValueError, KeyError, TypeError, SystemExit):
                continue
            return ship
        return None

    def browse(self):
        if self.job or self.gallery: return
        try:
            design = self.settings()
            design.filename()
        except (OSError, ValueError, SystemExit) as exc:
            self.failure(str(exc))
            return
        self.gallery = Gallery(self, design)
        self.gallery.page(design.seed)

    def swap_pair(self):
        if self.job or self.gallery or not self.pair(): return
        try:
            self.pinned.load()
            self.last.load()
        except (OSError, ValueError, KeyError, TypeError, SystemExit) as exc:
            self.unavailable(exc)
            return
        target, self.pinned = self.pinned, self.last
        self.activate(target)

    def activate(self, ship, generated=False, *, previous=None):
        try:
            if not generated: ship.load()
        except (OSError, ValueError, TypeError, KeyError, SystemExit) as exc:
            if self.last and ship.folder == self.last.folder:
                self.photo = self.fixed_photo = None
                self.draw()
            self.unavailable(exc)
            return False
        if previous and previous.folder != ship.folder:
            self.history = [s for s in self.history if s.folder != previous.folder]
            if self.pinned and self.pinned.folder == previous.folder:
                self.pinned = ship
        self.feedback.clear()
        self.last = ship
        if not generated: self.select(ship.design)
        self.name.config(text=title(ship.design))
        actual = selected_part(ship)
        details = ship_id(ship) + '    /    ' + describe(ship.design)
        self.meta.config(text=details + (f'    /    {actual}' if actual and not ship.design.part else ''))
        self.show_selection(ship.design)
        self.show_path(self.path, ship.folder)
        self.restore.pack_forget()
        self.remember([ship])
        self.library.remember(Result.ship(ship), previous)
        self.feedback.complete(tr('Built and verified') if generated else tr('Opened saved result.'),
                               ship if generated else None)
        self.request_view(self.view, reset=True, loaded=True)
        return True

    def pin(self):
        if not self.last or self.job: return
        self.pinned = None if self.pinned else self.last
        self.tools()
        self.request_view(self.view, reset=True)
        if self.pinned and self.photo:
            self.status.config(text=tr('Pinned. Select a ship to compare.'), fg=ACCENT)

    def unavailable(self, exc):
        self.status.config(text=tr('Cannot open the result. Check the source files.'), fg=WARN)
        messagebox.showerror(tr('Cannot open preview'), str(exc), parent=self.root)

    def load_photo(self, ship, view):
        path = ship.image(view)
        photo = tk.PhotoImage(master=self.root, file=str(path))
        if (photo.width(), photo.height()) != (480, 480):
            raise ValueError(tr('Invalid preview size.'))
        photo.frame_m = read_frame_m(path)
        return photo

    def request_view(self, view, reset=False, rendered=False, loaded=False):
        if self.job or not self.last: return
        if reset:
            self.photo = self.fixed_photo = None
            self.preview.images.clear()
            self.view = view
        ships = [self.pinned, self.last] if self.pair() else [self.last]
        images, missing = [], []
        try:
            for ship in ships:
                if not loaded or ship is not self.last: ship.load()
                try:
                    images.append(self.load_photo(ship, view))
                except (tk.TclError, ValueError):
                    if rendered: raise
                    missing.append(ship)
            if missing:
                # A newly selected ship has only its original perspective. Show the
                # current pair together while the requested angle renders, even if
                # the render later fails or is cancelled.
                if reset and view != 'persp':
                    try:
                        previews = [self.load_photo(ship, 'persp') for ship in ships]
                    except (tk.TclError, ValueError):
                        pass
                    else:
                        self.photo = previews[-1]
                        self.fixed_photo = previews[0] if self.pair() else None
                        self.view = 'persp'
                self.feedback.prepare()
                self.job = Render(missing, view)
                self.busy(True)
                self.tick()
            else:
                self.photo = images[-1]
                self.fixed_photo = images[0] if self.pair() else None
                self.view = view
                self.preview.images.clear()
                self.tools()
                if not reset:
                    self.feedback.clear()
                    self.status.config(text=VIEWS[view] + tr(' preview'), fg=ACCENT)
        except (OSError, ValueError, KeyError, TypeError, SystemExit, tk.TclError) as exc:
            if rendered:
                raise
            if isinstance(exc, FileNotFoundError):
                self.photo = self.fixed_photo = None
                self.preview.images.clear()
            self.feedback.recover(lambda: self.request_view(view), exc=exc)
        self.draw()

    def copy_command(self):
        try:
            self.last.load()
            command = self.last.command()
        except (OSError, ValueError, KeyError, TypeError, SystemExit) as exc:
            self.unavailable(exc)
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(command)
        self.status.config(text=tr('Copied the command to rebuild this ship.'), fg=ACCENT)

    def details(self, event):
        if self.pair():
            diff = compare.changes(self.pinned.spec, self.last.spec)
            messagebox.showinfo(tr('Details  ·  Pinned → Selected'), compare.dimensions(self.pinned.row, self.last.row)
                                + '\n\n' + (compare.change_text(diff) or tr('Identical mounts and part settings.')), parent=self.root)

    def restore_last(self):
        self.select(self.last.design)
        self.status.config(text=tr('Restored the last result’s settings.'), fg=ACCENT)

    def save_settings(self):
        if self.job: return
        try:
            design = self.settings()
            path = filedialog.asksaveasfilename(parent=self.root, title=tr('Save current settings'),
                initialfile=f'{design.role}-{design.seed}.shipkit.json', defaultextension='.shipkit.json',
                filetypes=[(tr('Shipkit settings'), '*.shipkit.json')])
            if not path: return
            studio_files.save_settings(Path(path), design, self.last)
        except (OSError, ValueError, SystemExit) as exc:
            messagebox.showerror(tr('Cannot save settings'), str(exc), parent=self.root)
            return
        self.status.config(text=tr('Settings saved.'), fg=ACCENT)

    def load_settings(self):
        if self.job: return
        path = filedialog.askopenfilename(parent=self.root, title=tr('Open settings or blueprint'),
            filetypes=[(tr('Shipkit settings and blueprints'), '*.json')])
        if not path: return
        try:
            design, notes = studio_files.load_settings(Path(path), self.parent)
            if notes and not messagebox.askokcancel(tr('Review before loading'),
                    '\n'.join(notes) + tr('\n\nLoad these settings?'), parent=self.root):
                return
            self.select(design)
        except (OSError, ValueError, SystemExit) as exc:
            messagebox.showerror(tr('Cannot open settings'), str(exc), parent=self.root)
            return
        self.status.config(text=tr('Settings loaded. Click Build ship to apply.'), fg=ACCENT)

    def export_dialog(self):
        if self.job or not self.last: return
        ship = self.last
        win = tk.Toplevel(self.root, bg=PANEL)
        win.title(tr('Export ship'))
        win.transient(self.root)
        win.resizable(False, False)
        win.geometry(f'+{self.root.winfo_rootx()+180}+{self.root.winfo_rooty()+120}')
        panel = tk.Frame(win, bg=PANEL)
        panel.pack(padx=24, pady=22)
        label(panel, title(ship.design), 16, bold=True).pack(anchor='w')
        label(panel, tr('Seed {0}  ·  {1}  ·  {2}', ship.design.seed, PARTS[ship.design.part], ship.filename),
              color=MUTED).pack(anchor='w', pady=(5, 18))
        profile = ttk.Combobox(panel, values=(tr('Game   ·   game'), tr('High   ·   hi')), state='readonly')
        profile.current(int(ship.design.profile == 'hi'))
        profile.pack(fill='x')
        embed = tk.BooleanVar(win, value=ship.design.embed)
        ttk.Checkbutton(panel, text=tr('Embed textures in GLB'), variable=embed).pack(anchor='w', pady=12)
        label(panel, tr('Save the model, blueprint, manifest and CREDITS.txt in a new folder.\nFor commercial or other releases, credit the ship source and include CC BY 3.0.'),
              size=12, color=MUTED).pack(anchor='w')
        def choose():
            path = filedialog.askdirectory(parent=win, title=tr('Choose a parent folder for this ship'))
            if not path: return
            quality = ('game', 'hi')[profile.current()]
            include = embed.get()
            win.destroy()
            self.export_result(Path(path), quality, include)
        button(panel, tr('Choose folder and export'), choose, True).pack(fill='x', pady=(18, 0))
        win.bind('<Escape>', lambda e: win.destroy())
        win.grab_set()

    def export_result(self, parent, profile, embed):
        if self.job or not self.last: return
        self.feedback.prepare()
        try:
            result = studio_files.export_ship(self.last, parent, profile, embed)
            if isinstance(result, Path):
                self.export_done(result)
            else:
                self.job = result
                self.busy(True)
                self.tick()
        except (OSError, ValueError, KeyError, TypeError, SystemExit) as exc:
            self.feedback.recover(self.export_dialog, exc=exc)

    def export_done(self, folder, job=None):
        self.feedback.complete(tr('Ship exported'), job)
        if messagebox.askyesno(tr('Export complete'), tr('{0}\n\nOpen the output folder?', folder), parent=self.root):
            self.open_path(folder)

    def busy(self, active):
        self.tools()
        locked = active or self.gallery is not None
        self.navigation(locked)
        for widget in self.controls:
            if isinstance(widget, ttk.Widget):
                widget.state(['disabled' if locked else '!disabled'])
            else:
                widget.config(state='disabled' if locked else 'normal')
        action = tr('Render') if isinstance(self.job, Render) else tr('Export') if isinstance(self.job, studio_files.Export) else tr('Build')
        self.make.config(state='disabled' if locked else 'normal', bg=FIELD if locked else ACCENT,
                         text=tr('{0}…', action) if active else tr('Build ship'))
        if active:
            self.restore.pack_forget()
            self.feedback.running(action)
        else:
            self.feedback.clear()
            if not self.gallery: self.update()

    def start(self):
        if self.job or self.gallery or self.closing or self.task != 'model': return
        self.feedback.prepare()
        try:
            self.job = Build(self.settings())
        except (OSError, ValueError, SystemExit) as exc:
            self.feedback.recover(self.start, exc=exc)
            return
        self.busy(True)
        self.draw()
        self.tick()

    def tick(self, expected=None):
        job = self.job
        if job is None or (expected is not None and job is not expected):
            return
        code = job.poll()
        if code is None:
            prefix = tr('Seed {0}  ·  ', self.gallery.current_seed) if self.gallery else ''
            self.feedback.progress(job, prefix)
            self.root.after(100, self.tick, job)
            return
        self.job = None
        exporting = isinstance(job, studio_files.Export)
        if self.closing:
            if exporting: job.temp.cleanup()
            self.root.destroy()
            return
        if self.gallery:
            self.gallery.finished(job)
            return
        self.busy(False)
        retry = self.export_dialog if exporting else self.start
        if isinstance(job, Render):
            retry = lambda: self.request_view(job.view)
        if job.cancelled:
            if exporting: job.temp.cleanup()
            self.feedback.recover(retry, job)
        else:
            try:
                if isinstance(job, Build) and code == 0:
                    # Validate the image before Build.result publishes this run to history.
                    self.load_photo(job, 'persp')
                result = job.result()
                if exporting:
                    self.export_done(result, job)
                elif isinstance(job, Render):
                    self.request_view(job.view, rendered=True)
                    self.feedback.complete(VIEWS[job.view] + tr(' rendered'), job)
                else:
                    self.activate(job, generated=True)
            except (OSError, RuntimeError, ValueError, KeyError, TypeError, SystemExit, tk.TclError) as exc:
                self.feedback.recover(retry, job, exc)
            finally:
                if exporting: job.temp.cleanup()
        self.draw()

    def failure(self, text):
        self.status.config(text=tr('Build failed   ·   Check settings.'), fg=DANGER)
        messagebox.showerror(tr('Cannot build ship'), text, parent=self.root)

    def cancel(self):
        if self.job:
            if self.gallery: self.gallery.queue.clear()
            self.job.cancel()
            self.feedback.progress(self.job)

    def confirm_close(self):
        return all(self.pages[key].discard() for key in ('scene', 'system') if key in self.pages)

    def close(self):
        if self.closing:
            return
        grab = self.root.grab_current()
        if grab and hasattr(grab, 'job') and grab.job:
            grab.close()
            return
        if not self.confirm_close():
            return
        if self.pixel_busy():
            self.closing = True
            self.pages[self.task].cancel(closing=True)
        elif not self.job:
            self.root.destroy()
        else:
            self.closing = True
            self.cancel()

    def open_folder(self):
        self.open_path(self.last.folder)

    def open_path(self, folder):
        try:
            if not folder.exists():
                raise FileNotFoundError(tr('Output folder not found.\n{0}', folder))
            if sys.platform == 'win32':
                os.startfile(folder)
            else:
                subprocess.Popen(['open' if sys.platform == 'darwin' else 'xdg-open', str(folder)])
        except OSError as exc:
            messagebox.showerror(tr('Cannot open output folder'), str(exc), parent=self.root)

    def draw(self, event=None):
        self.preview.draw(PreviewState(
            last=self.last, photo=self.photo, pinned=self.pinned, fixed_photo=self.fixed_photo,
            busy=bool(self.job), paired=bool(self.pair()), same_scale=self.scale.current() == 1,
        ))
