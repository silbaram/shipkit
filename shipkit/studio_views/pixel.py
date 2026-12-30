"""Persistent Studio workspaces for ship sprites and PlanetSpec exports."""
from dataclasses import replace
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from pixels import spec
from pixels.engine import ROOT, godot
from pixels.jobs import PixelJob
from pixels.ships import validate_scale
from pixels.sprite_sheet import SpriteSheet
from pixels.stack_source import check_source
from ship_projections import PROJECTIONS
from studio import FACTION_TEXT, ROLE_TEXT, Render
from studio_files import write_json_atomic
from studio_results import Result
from .planet_palette import PlanetPalette
from .planet_preview import PlanetPreview
from .game import GameActions, stack_dialog
from .ship_preview import ShipPreview
from .results import export_game
from .tasks import TaskStatus, guidance
from .widgets import ACCENT, BG, DANGER, FIELD, FONT, LINE, MUTED, PANEL, WARN, WHITE, button, label, ship_id

from studio_i18n import tr


class PixelPanel(tk.Frame):
    def __init__(self, parent, open_path, navigation, bar, library):
        super().__init__(parent, bg=BG)
        self.open_path, self.navigation = open_path, navigation
        self.library, self.item = library, None
        self.previous_selected = False
        self.job = self.result = None
        self.display_folder = None
        self.closing = False
        self.feedback = TaskStatus(bar, self.cancel)
        self.folder = ROOT / 'out' / 'pixel'
        self.inputs = []
        self.left = tk.Frame(self, bg=PANEL, width=348)
        self.left.pack(side='left', fill='y', padx=(0, 14))
        self.left.pack_propagate(False)
        self.form = tk.Frame(self.left, bg=PANEL)
        self.form.pack(fill='both', expand=True, padx=18, pady=10)
        right = tk.Frame(self, bg=PANEL, padx=18, pady=16)
        right.pack(fill='both', expand=True)
        heading = tk.Frame(right, bg=PANEL)
        heading.pack(fill='x')
        self.heading = label(heading, tr('Recent preview'), 16, bold=True)
        self.heading.pack(side='left')
        summary = tk.Frame(right, bg=PANEL)
        summary.pack(fill='x', pady=(4, 10))
        self.previous_btn = button(summary, tr('Select previous'), self.select_previous)
        self.previous_btn.config(padx=8, pady=4, fg=ACCENT)
        self.caption = label(summary, color=MUTED, justify='left', wraplength=460)
        self.caption.pack(side='left', fill='x', expand=True)
        self.caption.bind('<Configure>', lambda e: self.caption.config(wraplength=max(1, e.width)))
        self.build_preview(right)
        actions = tk.Frame(right, bg=PANEL)
        actions.pack(fill='x')
        self.game = GameActions(actions, self)
        footer = tk.Frame(right, bg=PANEL)
        footer.pack(fill='x', pady=(6, 0))
        self.folder_buttons = [button(footer, text, fn) for text, fn in (
            (tr('Choose output folder'), self.choose_folder), (tr('Open folder'), self.open_result),
            (tr('Export game pack'), self.export))]
        self.folder_buttons[0].pack(side='left', fill='x', expand=True, padx=2)
        self.open_btn, self.export_btn = self.folder_buttons[1:]
        self.export_btn.config(state='disabled')
        self.status = label(right, str(self.folder), color=MUTED, wraplength=490, justify='left')
        self.status.pack(fill='x', pady=(8, 0))

    def field(self, panel, text, variable, choices=None):
        row = tk.Frame(panel, bg=PANEL)
        row.pack(fill='x', pady=4)
        label(row, text, width=13).pack(side='left')
        widget = (ttk.Combobox(row, values=choices, state='readonly', width=12, font=(FONT, -14), textvariable=variable)
                  if choices else ttk.Entry(row, width=12, font=(FONT, -14), textvariable=variable))
        widget.pack(fill='x', expand=True)
        self.inputs.append(widget)
        return widget

    def actions(self, panel, items, primary=None):
        row = tk.Frame(panel, bg=panel['bg'])
        row.pack(fill='x', pady=(6, 0))
        buttons = []
        for i, (text, command) in enumerate(items):
            btn = button(row, text, command, i == primary)
            btn.pack(side='left', fill='x', expand=True, padx=2)
            self.inputs.append(btn)
            buttons.append(btn)
        return buttons

    def choose_folder(self):
        path = filedialog.askdirectory(parent=self)
        if path:
            self.folder = Path(path)
            self.status.config(text=tr('Next output  ·  {0}', self.folder), fg=MUTED)

    def open_result(self):
        self.open_path(self.display_folder or self.result or self.folder)

    def export(self):
        if self.export_btn['state'] == 'normal':
            export_game(self)

    def select_previous(self):
        if not self.job and self.item:
            self.previous_selected = not self.previous_selected
            self.sync_result()

    def edited(self, *_):
        self.previous_selected = False
        self.sync_result()

    def sync_result(self):
        """Keep the draft separate from the immutable result used by export and playback."""
        if self.job or not self.item:
            return
        change = self.pending_change()
        if change:
            self.previous_btn.config(text=tr('Deselect') if self.previous_selected else tr('Select previous'))
            self.previous_btn.pack(side='right', before=self.caption, padx=(8, 0))
        else:
            self.previous_selected = False
            self.previous_btn.pack_forget()
        blocked = bool(change and not self.previous_selected)
        prefix = tr('Previous selected  ·  ') if self.previous_selected else tr('Previous  ·  ') if change else ''
        text = prefix + self.result_caption
        if change:
            text += '\n' + change
        self.caption.config(text=text, fg=WARN if blocked else ACCENT if change else WHITE)
        self.export_btn.config(state='normal' if self.has_scene and not blocked else 'disabled')
        self.game.sync(self.has_scene, not blocked, live=self.item.kind == 'backdrop')
        return bool(change)

    def accept(self, item, caption, *, previous=None):
        self.item, self.result = item, item.folder
        self.display_folder = self.result
        self.result_caption = caption
        self.previous_selected = False
        self.has_scene = item.path.with_suffix('.tscn').is_file()
        self.open_btn.config(text=tr('Open folder'))
        self.export_btn.config(text=tr('Export sheets') if item.kind == 'ships' else tr('Export game pack'))
        self.open_btn.pack(side='left', fill='x', expand=True, padx=2)
        if self.has_scene:
            self.export_btn.pack(side='left', fill='x', expand=True, padx=2)
        else:
            self.export_btn.pack_forget()
        self.status.config(text=str(self.result), fg=ACCENT)
        self.sync_result()
        self.library.remember(item, previous)

    def start(self, action):
        if self.job or self.closing:
            return
        self.feedback.prepare()
        try:
            self.job = self.make_job(action)
        except (OSError, ValueError, KeyError, TypeError, SystemExit) as exc:
            self.feedback.recover(self.retry_for(action), exc=exc)
            return
        if self.job is None:
            self.feedback.complete(tr('Top view ready'))
            return
        self.action = action
        self.busy(True)
        self.feedback.running(tr('Task'))
        self.feedback.progress(self.job)
        if action == 'editor':
            self.status.config(text=tr('Click “Apply to Studio” in the editor to load settings.'), fg=MUTED)
        self.after(100, self.poll, self.job)

    def retry_for(self, action):
        return lambda: self.start(action)

    def busy(self, active):
        self.navigation(active)
        if active and self.item:
            self.game.sync(self.has_scene, False, live=self.item.kind == 'backdrop')
        for widget in (*self.inputs, *self.folder_buttons, self.previous_btn):
            enabled = 'readonly' if isinstance(widget, ttk.Combobox) else 'normal'
            widget.configure(state='disabled' if active else enabled)
        if not active:
            if not self.item:
                self.export_btn.config(state='disabled')
            self.refresh()
            self.sync_result()

    def cancel(self, closing=False):
        if self.job:
            self.closing = self.closing or closing
            self.job.cancel()
            self.feedback.progress(self.job)

    def poll(self, expected=None):
        job = self.job
        if job is None or (expected is not None and job is not expected):
            return
        if job.poll() is None:
            self.feedback.progress(job)
            self.after(100, self.poll, job)
            return
        self.job = None
        if self.closing:
            self.winfo_toplevel().destroy()
            return
        self.busy(False)
        self.status.config(text=str(self.display_folder or self.result or self.folder), fg=ACCENT if self.result else MUTED)
        action = self.action
        retry = self.retry_for(action)
        if job.cancelled:
            self.feedback.recover(retry, job)
            return
        try:
            job.result()
            if action == 'play':
                self.feedback.complete(tr('Preview closed'), job)
                return
            caption = self.show_result(job)
            if isinstance(job, PixelJob):
                job.discard_stack_log()
            if action in ('editor', 'stack-pack'):
                self.feedback.complete(caption, job)
                return
            if caption is not None:
                if action == 'ships':
                    sheet = self.preview.sheet
                    item = Result(action, job.folder / (job.model.stem + '.json'), job.model.stem,
                                  source=job.model.absolute(), variant=f'{sheet.projection}:{sheet.directions}')
                else:
                    filename = 'planet.json' if action == 'bundle' else 'planet.tscn'
                    data = self.result_settings
                    item = Result(action, job.folder / filename, data['type'], data['seed'])
                self.accept(item, caption)
            self.feedback.complete({'ships': tr('Ship converted'), 'top': tr('Top view ready'), 'stack': tr('Rotation closed'),
                                    'bundle': tr('Bundle ready'), 'backdrop': tr('Scene ready')}[action], job)
        except (OSError, RuntimeError, ValueError, KeyError, IndexError, TypeError, tk.TclError) as exc:
            self.feedback.recover(retry, job, exc)

    def error(self, exc):
        self.status.config(text=tr('Check the settings and output folder.'), fg=DANGER)
        messagebox.showerror(tr('Pixel tools'), guidance(exc), parent=self)


class PlanetPanel(PixelPanel):
    def __init__(self, parent, open_path, navigation, bar, library):
        super().__init__(parent, open_path, navigation, bar, library)
        self.kind, self.seed = tk.StringVar(self), tk.StringVar(self)
        self.mode = tk.StringVar(self, 'bundle')
        self.sizes, self.diameter, self.turn = tk.StringVar(self), tk.StringVar(self), tk.StringVar(self)
        self.frames, self.columns, self.fps = tk.StringVar(self), tk.StringVar(self), tk.StringVar(self)
        self.normals = tk.BooleanVar(self)
        self.editor_files = None
        self.engine = None
        left = self.form
        combo = self.field(left, tr('Planet type'), self.kind, list(spec.CATALOG))
        combo.bind('<<ComboboxSelected>>', self.refresh)
        self.field(left, tr('Seed'), self.seed)
        self.actions(left, [(tr('Colors & layers'), self.palette), (tr('Advanced editor'), lambda: self.start('editor'))])
        modes = tk.Frame(left, bg=PANEL)
        modes.pack(fill='x', pady=(14, 4))
        for action, title in [('bundle', tr('Sheet bundle')), ('backdrop', tr('Live backdrop'))]:
            tab = tk.Radiobutton(modes, variable=self.mode, value=action, command=self.switch_mode, text=title,
                                 indicatoron=False, bd=0, highlightthickness=0, bg=BG, fg=WHITE, selectcolor=LINE,
                                 activebackground=FIELD, activeforeground=ACCENT, offrelief='flat', relief='flat',
                                 cursor='hand2', font=(FONT, -14, 'bold'), pady=6)
            tab.pack(side='left', fill='x', expand=True)
            self.inputs.append(tab)
        options = tk.Frame(left, bg=PANEL)
        options.pack(fill='x')
        self.sheet_fields = tk.Frame(options, bg=PANEL)
        self.field(self.sheet_fields, tr('Sizes (px)'), self.sizes)
        label(self.sheet_fields, tr('Separate sizes with commas, e.g. 32, 64.'), 12, MUTED).pack(anchor='w')
        self.field(self.sheet_fields, tr('Frames'), self.frames)
        self.field(self.sheet_fields, tr('Columns'), self.columns)
        self.field(self.sheet_fields, tr('Playback FPS'), self.fps)
        self.normal_btn = ttk.Checkbutton(self.sheet_fields, variable=self.normals)
        self.normal_btn.pack(anchor='w', pady=4)
        self.inputs.append(self.normal_btn)
        self.live_fields = tk.Frame(options, bg=PANEL)
        self.field(self.live_fields, tr('Diameter (px)'), self.diameter)
        self.field(self.live_fields, tr('Rotation (s)'), self.turn)
        label(self.live_fields, tr('Diameter 16–4096 px. Use 0 to stop rotation\nor a negative period to reverse it.'),
              12, MUTED, justify='left').pack(anchor='w', pady=4)
        label(left, tr('Save settings writes the inputs to JSON.'), 12, MUTED).pack(anchor='w', pady=(6, 0))
        self.actions(left, [(tr('Open settings'), self.load), (tr('Save settings'), self.save)])
        self.create, = self.actions(left, [('', lambda: self.start(self.mode.get()))], primary=0)
        self.set_spec(dict(type='Terran Wet', seed=21, extended_seed=True, pixels=96,
                           export=dict(frames=16, columns=8)))
        for field in (self.kind, self.seed, self.mode, self.sizes, self.diameter, self.turn,
                      self.frames, self.columns, self.fps, self.normals):
            field.trace_add('write', self.edited)

    def build_preview(self, right):
        self.play_btn = button(self.heading.master, tr('Preview ↗'), self.play, True)
        self.play_btn.config(pady=4, state='disabled')
        self.player = PlanetPreview(right)
        self.player.pack(fill='both', expand=True)
        self.preview = self.player.canvas

    def palette(self):
        def apply(**changes):
            self.base.update(changes)
            self.edited()
        return PlanetPalette(self, self.base, apply)

    def pending_change(self):
        try:
            data = self.form_data(self.mode.get() == 'backdrop')
        except ValueError:
            return tr('Check the inputs and rebuild.')
        if self.mode.get() != self.item.kind:
            mode = tr('Live backdrop') if self.mode.get() == 'backdrop' else tr('Sheet bundle')
            return tr('Changed to {0}. Rebuild to apply.', mode)
        if data['seed'] != self.item.seed:
            return tr('Input {0}  ·  Last result {1}', data['seed'], self.item.seed)
        if data != self.result_settings:
            return tr('Rebuild to apply the new settings.')
        return ''

    def sync_result(self):
        changed = super().sync_result()
        if self.job:
            return
        live = self.mode.get() == 'backdrop'
        if live:
            action = tr('Rebuild backdrop') if changed else tr('Build backdrop')
        else:
            action = tr('Rebuild bundle') if changed else tr('Build bundle')
        self.create.config(text=action)
        if not self.item:
            title = tr('Live backdrop') if live else tr('Planet sheet')
            if self.heading['text'] == title or self.player.sheet:
                return
            self.heading.config(text=title)
            self.caption.config(text=tr('Select a type and seed or open a result from Recent.'))
            self.player.message(tr('Set the diameter and rotation, then build a live backdrop.') if live else
                                tr('Use Sheet bundle for animation frames.\nUse Live backdrop for a planet that rotates in game.'))
        else:
            self.heading.config(text=tr('Live backdrop') if self.item.kind == 'backdrop' else tr('Planet sheet'))
            if self.item.kind == 'backdrop':
                self.play_btn.pack(side='right')
                enabled = self.export_btn['state'] == 'normal'
                self.play_btn.config(state='normal' if enabled else 'disabled', bg=ACCENT if enabled else FIELD)
            else:
                self.play_btn.pack_forget()
                self.play_btn.config(state='disabled')

    def busy(self, active):
        if active:
            self.play_btn.config(state='disabled', bg=FIELD)
        super().busy(active)

    def play(self):
        if self.job or self.play_btn['state'] != 'normal':
            return
        # A verified session override from the setup guide supersedes the last preview.
        try:
            self.engine = godot()
        except ValueError:
            if not self.engine or not Path(self.engine).is_file():
                self.engine = filedialog.askopenfilename(
                    parent=self, title=tr('Godot 4 not found. Choose its executable.'))
                if not self.engine:
                    self.feedback.complete(tr('Godot selection canceled'))
                    return
        self.start('play')

    def retry_for(self, action):
        return self.play if action == 'play' else super().retry_for(action)

    def switch_mode(self):
        live = self.mode.get() == 'backdrop'
        hidden, shown = (self.sheet_fields, self.live_fields) if live else (self.live_fields, self.sheet_fields)
        hidden.pack_forget()
        shown.pack(fill='x')
        self.sync_result()
        if self.feedback.retry_action:
            self.feedback.complete(tr('Output mode changed'))

    def make_job(self, action):
        if action == 'play':
            from studio_game import GamePreview
            return GamePreview(self.item.path, self.engine, self.library.path.parent / 'previews')
        live = self.mode.get() == 'backdrop' if action == 'editor' else action == 'backdrop'
        return PixelJob.start(action, self.folder, data=self.settings(live))

    def show_result(self, job):
        if job.action == 'editor':
            if (job.folder / 'planet.spec.json').is_file():
                self.editor_files = job.folder
                if len(self.folder_buttons) == 3:
                    btn = button(self.folder_buttons[0].master, tr('Open editor file'),
                                 lambda: self.open_path(self.editor_files))
                    btn.pack(side='left', fill='x', expand=True, padx=2)
                    self.folder_buttons.append(btn)
                    for control in self.folder_buttons:
                        control.config(padx=5)
            saved = job.folder / 'studio-apply.json'
            if saved.is_file():
                self.set_spec(spec.read(saved, live=self.mode.get() == 'backdrop'), applied=True)
                return tr('Edits applied')
            return tr('Closed without applying')
        data = spec.read(job.folder / 'source.spec.json', live=job.action == 'backdrop')
        if job.action == 'bundle':
            self.player.load(job.folder / 'planet.json')
        else:
            self.show_live(data)
        self.result_settings = data
        return self.describe_result(data)

    def describe_result(self, data):
        if self.player.sheet:
            sheet = self.player.sheet
            detail = tr('Sizes {0}  ·  Frames {1}  ·  {2:g} FPS', len(sheet.sizes), sheet.frames, sheet.fps)
        else:
            turn = data['turn_seconds']
            rotation = tr('Stopped') if not turn else (tr('Reverse ') if turn < 0 else tr('Rotation ')) + tr('{0:g}s', abs(turn))
            detail = f"{data['pixels']} px  ·  {rotation}"
        return tr('{0}  ·  Seed {1}  ·  {2}', data['type'], data['seed'], detail)

    def show_live(self, data):
        motion = tr('Rotation is stopped.') if not data['turn_seconds'] else tr('Press Space to pause or resume rotation.')
        self.player.message(tr('Temporary preview. Your game files stay unchanged.\n{0}\n\n1  Actual size     F  Fit     Esc  Close', motion))

    def restore_result(self, item, payload, *, previous=None):
        data, full = payload
        if item.kind == 'bundle':
            self.player.load(item.path)
        self.set_spec(data)
        if item.kind == 'backdrop':
            self.show_live(data)
        self.result_settings = self.settings()
        self.accept(item, self.describe_result(self.result_settings), previous=previous)
        if not full:
            self.status.config(text=tr('No source settings. Using default colors and layers.\n{0}', item.folder), fg=WARN)
        self.feedback.complete(tr('Planet opened'))

    def refresh(self, event=None):
        if self.kind.get() != self.base['type']:
            for key in ('colors', 'extra', 'layers'):
                self.base.pop(key, None)
            self.base['type'] = self.kind.get()
        disabled = self.kind.get() in spec.NO_NORMALS
        if disabled and self.normals.get():
            self.normals.set(False)
        self.normal_btn.configure(text=tr('Self-lit body  ·  No normal map') if disabled else tr('Include normal map'))
        self.normal_btn.state(['disabled' if disabled else '!disabled'])
        self.sync_result()

    def set_spec(self, data, *, applied=False):
        self.base = dict(data)
        self.kind.set(data['type'])
        self.seed.set(data.get('seed', 0))
        sizes = data.get('pixels', 100)
        if not applied:
            live = not isinstance(sizes, list) and ('turn_seconds' in data or bool(spec.validate(data)[0]))
            self.mode.set('backdrop' if live else 'bundle')
        if not applied or self.mode.get() == 'backdrop':
            self.diameter.set(max(sizes) if isinstance(sizes, list) else sizes)
            self.turn.set(data.get('turn_seconds', 120))
        if not applied or self.mode.get() == 'bundle':
            self.sheet_export = data.get('export', {})
            self.sheet_sizes = sizes
            self.sizes.set(', '.join(map(str, sizes)) if isinstance(sizes, list) else sizes)
            self.frames.set(self.sheet_export.get('frames', 1))
            self.columns.set(self.sheet_export.get('columns', 1))
            self.fps.set(self.sheet_export.get('fps', 10))
            self.normals.set(data.get('normal_map', False))
        self.switch_mode()
        self.refresh()

    def settings(self, live=None):
        if live is None:
            live = self.mode.get() == 'backdrop'
        data = self.form_data(live)
        spec.check(data, live)
        return data

    def form_data(self, live):
        """Compare edits without emitting validation warnings for every keystroke."""
        def number(value, field, convert=int):
            try:
                return convert(value)
            except ValueError:
                raise ValueError(tr('Enter a number for {0}.', field)) from None

        data = dict(self.base, type=self.kind.get(), seed=number(self.seed.get(), tr('Seed')))
        value = self.diameter.get() if live and self.mode.get() == 'backdrop' else self.sizes.get()
        sizes = [number(v.strip(), tr('Size')) for v in value.split(',')]
        keep_list = not live and self.sheet_sizes == sizes
        data['pixels'] = sizes if len(sizes) > 1 or keep_list else sizes[0]
        if live:
            data.pop('export', None)
            data.pop('normal_map', None)
            data['turn_seconds'] = number(self.turn.get(), tr('Rotation period'), float)
        else:
            data.pop('turn_seconds', None)
            data['normal_map'] = self.normals.get()
            data['export'] = dict(self.sheet_export,
                                  frames=number(self.frames.get(), tr('Frames')),
                                  columns=number(self.columns.get(), tr('Columns')),
                                  fps=number(self.fps.get(), tr('Playback FPS'), float))
        return data

    def load(self):
        path = filedialog.askopenfilename(parent=self, filetypes=[(tr('Planet settings'), '*.json')])
        if path:
            try:
                self.set_spec(spec.read(path, allow_live=True))
                self.status.config(text=path, fg=ACCENT)
            except (OSError, ValueError) as exc:
                self.error(exc)

    def save(self):
        try:
            data = self.settings()
            path = filedialog.asksaveasfilename(parent=self, title=tr('Save planet inputs as JSON'),
                                                initialfile='planet.spec.json', defaultextension='.json')
            if path:
                target = Path(path)
                if target.exists():
                    spec.read(target, allow_live=True)
                    if target.name.casefold() == 'source.spec.json' and (target.parent / 'planet.tscn').exists():
                        raise ValueError(tr('Choose another filename or folder to keep the existing results.'))
                write_json_atomic(target, data)
                self.status.config(text=path, fg=ACCENT)
        except (OSError, ValueError) as exc:
            self.error(exc)


def ship_summary(ship):
    if not ship:
        return tr('None')
    return tr('{0}  ·  {1}  ·  Seed {2}', ship_id(ship), FACTION_TEXT[ship.design.look][0], ship.design.seed)


class ShipPanel(PixelPanel):
    def __init__(self, parent, open_path, navigation, bar, library):
        super().__init__(parent, open_path, navigation, bar, library)
        self.projections = {preset.label: key for key, preset in PROJECTIONS.items()}
        self.qualities = {tr('Low'): 'low', tr('Standard'): 'standard', tr('High'): 'high', tr('Showcase'): 'showcase'}
        self.result_model = None
        self.detached = False
        self.selected = self.external = None
        self.projection = tk.StringVar(self, tr('Top'))
        self.directions = tk.StringVar(self, '16')
        self._last_projection = tr('Top')
        self._directions = {p.label: str(p.directions) for p in PROJECTIONS.values()}
        self._standalone_pose = None
        self.mpp = tk.StringVar(self, '0.3')
        self.quality = tk.StringVar(self, tr('Standard'))
        left = self.form
        label(left, tr('Source for 2D'), 16, bold=True).pack(anchor='w')
        self.source = label(left, color=ACCENT, bold=True, wraplength=308, justify='left')
        self.source.pack(fill='x', pady=(6, 4))
        self.filename = tk.StringVar(self)
        self.model_label = tk.Entry(left, textvariable=self.filename, state='readonly', relief='flat',
                                    readonlybackground=FIELD, fg=WHITE, font=(FONT, -14), bd=6)
        self.model_label.pack(fill='x')
        self.choose_btn, self.use_btn = self.actions(left, [(tr('Choose GLB'), self.choose_model),
                                                           (tr('Use selection'), self.use_selected)])
        tk.Frame(left, height=1, bg=LINE).pack(fill='x', pady=7)
        self.projection_box = self.field(left, tr('Game sheet'), self.projection, list(self.projections))
        self.projection_box.bind('<<ComboboxSelected>>', self.change_projection)
        self.field(left, tr('Directions'), self.directions)
        self.field(left, 'm / px', self.mpp)
        self.field(left, tr('Slice quality'), self.quality, list(self.qualities))
        label(left, tr('Lower m/px gives a larger ship. Press 1 for 1×.'), 12, MUTED).pack(anchor='w')
        self.convert_btn, self.stack_btn = self.actions(left, [(tr('Convert ship'), lambda: self.start('ships')),
                                                               (tr('Free rotation ↗'), lambda: self.start('stack'))], primary=0)
        self.pack_btn, = self.actions(left, [(tr('Export slices'), self.export_stack)])
        self.stack_result = button(self.pack_btn.master, tr('Use slices'), lambda: stack_dialog(self, self.stack_path))
        self.stack_origin = None
        self.stack_result.config(padx=5, fg=ACCENT)
        tk.Frame(left, height=1, bg=LINE).pack(fill='x', pady=8)
        label(left, tr('3D workspace'), 14, bold=True).pack(anchor='w')
        self.context = {}
        for key, name in (('selected', tr('Selected')), ('pinned', tr('Pinned')), ('draft', tr('Input'))):
            row = tk.Frame(left, bg=PANEL)
            row.pack(fill='x', pady=(3, 0))
            label(row, name, 13, MUTED, True, width=8).pack(side='left')
            self.context[key] = label(row, size=12, wraplength=242, justify='left')
            self.context[key].pack(fill='x')
        for field in (self.projection, self.directions, self.mpp):
            field.trace_add('write', self.edited)
        self.quality.trace_add('write', self.sync_stack)

    def sync_stack(self, *_):
        if self.stack_origin == (self.model, self.mpp.get(), self.quality.get()):
            self.stack_result.pack(side='right', padx=2)
        else:
            self.stack_result.pack_forget()

    def pending_change(self):
        if not self.detached and self.model != self.result_model:
            return tr('Source changed. Convert the new ship.')
        sheet = self.preview.sheet
        try:
            directions, mpp = int(self.directions.get()), float(self.mpp.get())
        except ValueError:
            return tr('Check directions and m/px.')
        if (self.projections.get(self.projection.get()), directions, mpp) != (
                sheet.projection, sheet.directions, sheet.mpp):
            return tr('Convert again to apply view, directions or scale.')
        return ''

    def sync_result(self):
        changed = super().sync_result()
        if not self.job:
            self.sync_stack()
            self.convert_btn.config(text=tr('Convert again') if changed else tr('Convert ship'))

    def change_projection(self, event=None):
        count = self.directions.get().strip()
        if count.isdecimal() and len(count) <= 2 and 1 <= int(count) <= 64:
            self._directions[self._last_projection] = count
        self._last_projection = self.projection.get()
        self.directions.set(self._directions[self._last_projection])
        if not self.item:
            self.sync_target()

    def export_stack(self):
        try:
            validate_scale(1, self.mpp.get())
        except ValueError as exc:
            self.feedback.recover(self.export_stack, exc=exc)
            return
        parent = filedialog.askdirectory(parent=self, title=tr('Choose where to save a new slice folder'))
        if parent:
            self.stack_parent = Path(parent)
            self.start('stack-pack')

    @property
    def model(self):
        if self.detached:
            return None
        return self.external or (self.selected.model if self.selected else None)

    def build_preview(self, right):
        self.link_btn = button(self.heading.master, tr('Relink source GLB'), self.relink)
        self.link_btn.config(pady=3, state='disabled')
        self.preview = ShipPreview(right, lambda: self.start('top'))
        self.preview.pack(fill='both', expand=True)

    def busy(self, active):
        super().busy(active)
        if active:
            self.link_btn.config(state='disabled')
        self.preview.set_busy(active)

    def sync_target(self):
        self.sync_stack()
        # Keep both panes tied to the last conversion even when two source
        # folders contain identically named GLBs.
        has_result = self.item is not None or self.result_model is not None
        stale = has_result and not self.detached and self.model != self.result_model
        renderable = bool(not self.detached and not stale and not self.external and self.selected)
        target = self.result_model if has_result else self.model
        has_top = self.preview.reference_for(None if self.detached else target, renderable)
        self.heading.config(text=tr('Compare  ·  3D top view and 2D sheet') if has_top or renderable else tr('Directional sheet'))
        if has_result:
            self.sync_result()
        elif self.model and PROJECTIONS[self.projections[self.projection.get()]].azimuth:
            preset = PROJECTIONS[self.projections[self.projection.get()]]
            self.caption.config(text=tr('Elevation {0:g}° · Azimuth 45° · 0° points down-right.',
                                        round(preset.camera['elevation_deg'], 3)))
        elif self.model and not self.external:
            self.caption.config(text=tr('0° points right. Convert to browse directions.'))
        else:
            self.caption.config(text=tr('Convert an external GLB.') if self.external else
                                tr('Build a ship in 3D Model or open a sheet from Recent.'))

    def selection(self, selected, pinned, draft, seed_text):
        before = self.model
        self.selected = selected
        if before != self.model:
            self.previous_selected = False
        self.context['selected'].config(text=ship_summary(selected))
        self.context['pinned'].config(text=ship_summary(pinned))
        pending = not selected or draft != selected.design
        if draft:
            role = ROLE_TEXT.get(draft.role, (draft.role,))[0]
            text = tr('{0} · {1} · Seed {2}', role, FACTION_TEXT[draft.look][0], draft.seed)
            text += tr(' (unbuilt)') if pending else tr(' (same)')
        else:
            text = tr('Editing seed  ·  ') + seed_text
        self.context['draft'].config(text=text, fg=WARN if pending else MUTED)
        self.refresh()
        self.sync_target()

    def refresh(self):
        if self.preview.sheet:
            self.link_btn.pack(side='right')
            self.link_btn.config(state='normal')
        if self.detached:
            source = tr('Source GLB missing  ·  Sheet only.')
        elif self.external:
            source = tr('External GLB')
        elif self.selected:
            source = tr('Selected  ·  ') + ship_summary(self.selected)
        else:
            source = tr('Build a ship or choose an external GLB first.')
        self.source.config(text=source)
        self.filename.set(self.model.name if self.model else
                          self.result_model.name if self.detached and self.result_model else tr('Waiting for GLB'))
        self.use_btn.config(state='normal' if (self.external or self.detached) and self.selected else 'disabled')
        self.convert_btn.config(state='normal' if self.model else 'disabled', bg=ACCENT if self.model else FIELD)
        self.stack_btn.config(state='normal' if self.model else 'disabled')
        self.pack_btn.config(state='normal' if self.model else 'disabled')

    def choose_model(self):
        path = filedialog.askopenfilename(parent=self, filetypes=[(tr('GLB model'), '*.glb')])
        if path:
            self.previous_selected = False
            self.detached = False
            self.external = Path(path)
            self.refresh()
            self.sync_target()

    def use_selected(self):
        self.previous_selected = False
        self.detached = False
        self.external = None
        self.refresh()
        self.sync_target()

    def restore_result(self, item, sheet, *, previous=None):
        self.preview.load(item.path)
        self._standalone_pose = None
        self.projection.set(PROJECTIONS[sheet.projection].label)
        self.change_projection()
        self.directions.set(sheet.directions)
        self.mpp.set(sheet.mpp)
        self.result_caption = tr('{0}  ·  {1} · {2} dirs  ·  {3:g} m/px', item.name, self.projection.get(), sheet.directions, sheet.mpp)
        self.accept(item, self.result_caption, previous=previous)
        self.connect_source(item.source)
        self.feedback.complete(tr('Ship sheet opened'))

    def connect_source(self, path):
        self.result_model = path
        self.detached = not path or not path.is_file()
        self.external = None if self.detached or self.selected and self.selected.model == path else path
        self.refresh()
        self.sync_target()

    def relink(self):
        path = filedialog.askopenfilename(parent=self, title=tr('Choose the original GLB for this sheet'),
                                          filetypes=[(tr('GLB model'), '*.glb')])
        if not path:
            return
        try:
            path = Path(path).absolute()
            with path.open('rb') as stream:
                if path.suffix.lower() != '.glb' or stream.read(8) != b'glTF\x02\x00\x00\x00':
                    raise ValueError(tr('Select a GLB 2.0 file.'))
            _, meta = SpriteSheet.read_with_metadata(self.item.path)
            check_source(path, meta)
            if 'source_id' not in meta and path.stem != self.item.name and not messagebox.askyesno(
                    tr('Relink source GLB'), tr('This older sheet has no source ID. Link {0}?', path.name), parent=self):
                return
            self.item = replace(self.item, source=path)
            self.connect_source(path)
            self.library.remember(self.item)
            self.feedback.complete(tr('Source GLB linked'))
        except (OSError, ValueError, KeyError, TypeError, IndexError, RecursionError) as exc:
            self.error(exc)

    def comparison_sheet(self, sheet):
        """Offer the latest other projection from this model without rendering again."""
        _, current_meta = SpriteSheet.read_with_metadata(self.item.path)
        current = current_meta.get('source_id')
        if not current:
            return None
        for other in self.library.entries:
            if other.kind != 'ships' or other.path == self.item.path or other.source != self.item.source:
                continue
            try:
                alternate, meta = SpriteSheet.read_with_metadata(other.path)
                if meta.get('source_id') == current and alternate.projection != sheet.projection:
                    return other.path
            except (OSError, ValueError):
                continue
        return None

    def _heading_for(self, model):
        if self.preview.sheet and model == self.result_model:
            return self.preview.angle_degrees
        if self._standalone_pose and model == self._standalone_pose[0]:
            return self._standalone_pose[1]
        return 0.0

    def make_job(self, action):
        linked = self.item.path if self.item and self.model == self.result_model else None
        if action == 'stack-pack':
            return PixelJob.start(action, self.stack_parent, model=self.model, mpp=self.mpp.get(),
                                  quality=self.qualities[self.quality.get()], sheet=linked)
        if action == 'stack':
            self.preview.pause()
            sheet = self.preview.sheet if linked else None
            return PixelJob.start(action, self.folder, model=self.model,
                                  mpp=self.mpp.get(), quality=self.qualities[self.quality.get()],
                                  sheet=linked,
                                  alternate=self.comparison_sheet(sheet) if sheet else None,
                                  angle=self._heading_for(self.model))
        if action == 'top':
            if not self.selected or self.external or self.result_model not in (None, self.model):
                raise ValueError(tr('Select a ship in 3D Model to compare.'))
            if self.preview.reference_for(self.model, True):
                return None
            self.selected.load()
            return Render([self.selected], 'top')
        return PixelJob.start(action, self.folder, model=self.model,
                              projection=self.projections[self.projection.get()],
                              directions=self.directions.get(), mpp=self.mpp.get())

    def show_result(self, job):
        if isinstance(job, PixelJob) and job.action == 'stack-pack':
            self.display_folder = job.folder
            if (job.folder / 'ships.json').is_file():
                self.stack_path = (job.folder / (job.model.stem + '.tscn')).absolute()
                self.library.remember(Result('stack', self.stack_path, job.model.stem))
                self.stack_origin = (job.model, self.mpp.get(), self.quality.get())
                self.sync_stack()
                if self.stack_result not in self.inputs:
                    self.inputs.append(self.stack_result)
            self.open_btn.config(text=tr('Open slice folder'))
            self.open_btn.pack(side='left', fill='x', expand=True, padx=2)
            self.status.config(text=str(job.folder), fg=ACCENT)
            if messagebox.askyesno(tr('Export slice pack'), tr('{0}\n\nInclude CREDITS.txt when distributing. Open the output folder?', job.folder), parent=self):
                self.open_path(job.folder)
            return tr('Slices exported')
        if isinstance(job, PixelJob) and job.action == 'stack':
            if self.item and job.model == self.result_model and self.preview.sheet:
                self.preview.align(job.angle)
            else:
                self._standalone_pose = (job.model, job.angle)
            return None
        if isinstance(job, Render):
            if not self.preview.reference_for(self.model, True):
                raise ValueError(tr('Cannot read the top view.'))
            return None
        self.preview.load(job.folder / (job.model.stem + '.json'), heading=self._heading_for(job.model))
        self._standalone_pose = None
        self.result_model = job.model
        self.refresh()
        source = tr('External GLB') if self.external else ship_summary(self.selected)
        sheet = self.preview.sheet
        self.result_caption = tr('{0}  ·  {1}  ·  {2} · {3} dirs  ·  {4:g} m/px', job.model.name, source, self.projection.get(), sheet.directions, sheet.mpp)
        self.sync_target()
        return self.result_caption
