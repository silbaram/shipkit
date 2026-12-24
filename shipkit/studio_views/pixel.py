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
from studio import LOOKS_KO, ROLES_KO, Render
from studio_files import write_json_atomic
from studio_results import Result
from .planet_palette import PlanetPalette
from .planet_preview import PlanetPreview
from .game import GameActions, stack_dialog
from .ship_preview import ShipPreview
from .results import export_game
from .tasks import TaskStatus, guidance
from .widgets import ACCENT, BG, DANGER, FIELD, FONT, LINE, MUTED, PANEL, WARN, WHITE, button, label, ship_id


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
        self.form.pack(fill='both', expand=True, padx=18, pady=16)
        right = tk.Frame(self, bg=PANEL, padx=18, pady=16)
        right.pack(fill='both', expand=True)
        heading = tk.Frame(right, bg=PANEL)
        heading.pack(fill='x')
        self.heading = label(heading, '최근 결과 미리보기', 16, bold=True)
        self.heading.pack(side='left')
        summary = tk.Frame(right, bg=PANEL)
        summary.pack(fill='x', pady=(4, 10))
        self.previous_btn = button(summary, '이전 결과 선택', self.select_previous)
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
            ('저장 위치 선택', self.choose_folder), ('결과 폴더 열기', self.open_result),
            ('게임용 묶음 내보내기', self.export))]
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
            self.status.config(text=f'다음 저장 위치  ·  {self.folder}', fg=MUTED)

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
            self.previous_btn.config(text='선택 해제' if self.previous_selected else '이전 결과 선택')
            self.previous_btn.pack(side='right', before=self.caption, padx=(8, 0))
        else:
            self.previous_selected = False
            self.previous_btn.pack_forget()
        blocked = bool(change and not self.previous_selected)
        prefix = '이전 결과 선택됨  ·  ' if self.previous_selected else '이전 결과  ·  ' if change else ''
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
        self.open_btn.config(text='결과 폴더 열기')
        self.export_btn.config(text='시트 묶음 내보내기' if item.kind == 'ships' else '게임용 묶음 내보내기')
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
            self.feedback.complete('상면 준비 완료')
            return
        self.action = action
        self.busy(True)
        self.feedback.running('작업')
        self.feedback.progress(self.job)
        if action == 'editor':
            self.status.config(text='편집기에서 ‘Studio에 적용’을 누르면 설정을 불러옵니다.', fg=MUTED)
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
                self.feedback.complete('미리보기 종료', job)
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
                                  source=job.model.absolute(), variant=f'{self.projection.get()} {sheet.directions}방향')
                else:
                    filename = 'planet.json' if action == 'bundle' else 'planet.tscn'
                    data = self.result_settings
                    item = Result(action, job.folder / filename, data['type'], data['seed'])
                self.accept(item, caption)
            self.feedback.complete({'ships': '함선 변환 완료', 'top': '상면 준비 완료', 'stack': '자유 회전 종료',
                                    'bundle': '묶음 제작 완료', 'backdrop': '장면 제작 완료'}[action], job)
        except (OSError, RuntimeError, ValueError, KeyError, IndexError, TypeError, tk.TclError) as exc:
            self.feedback.recover(retry, job, exc)

    def error(self, exc):
        self.status.config(text='설정과 저장 위치를 확인하세요.', fg=DANGER)
        messagebox.showerror('픽셀 제작', guidance(exc), parent=self)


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
        combo = self.field(left, '천체 종류', self.kind, list(spec.CATALOG))
        combo.bind('<<ComboboxSelected>>', self.refresh)
        self.field(left, '씨앗', self.seed)
        self.actions(left, [('색상과 레이어', self.palette), ('상세 편집기', lambda: self.start('editor'))])
        modes = tk.Frame(left, bg=PANEL)
        modes.pack(fill='x', pady=(14, 4))
        for action, title in [('bundle', '시트 묶음'), ('backdrop', '실시간 배경')]:
            tab = tk.Radiobutton(modes, variable=self.mode, value=action, command=self.switch_mode, text=title,
                                 indicatoron=False, bd=0, highlightthickness=0, bg=BG, fg=WHITE, selectcolor=LINE,
                                 activebackground=FIELD, activeforeground=ACCENT, offrelief='flat', relief='flat',
                                 cursor='hand2', font=(FONT, -14, 'bold'), pady=6)
            tab.pack(side='left', fill='x', expand=True)
            self.inputs.append(tab)
        options = tk.Frame(left, bg=PANEL)
        options.pack(fill='x')
        self.sheet_fields = tk.Frame(options, bg=PANEL)
        self.field(self.sheet_fields, '크기 (px)', self.sizes)
        label(self.sheet_fields, '여러 크기는 32, 64처럼 쉼표로 구분합니다.', 12, MUTED).pack(anchor='w')
        self.field(self.sheet_fields, '프레임 수', self.frames)
        self.field(self.sheet_fields, '한 줄 칸 수', self.columns)
        self.field(self.sheet_fields, '재생 FPS', self.fps)
        self.normal_btn = ttk.Checkbutton(self.sheet_fields, variable=self.normals)
        self.normal_btn.pack(anchor='w', pady=4)
        self.inputs.append(self.normal_btn)
        self.live_fields = tk.Frame(options, bg=PANEL)
        self.field(self.live_fields, '지름 (px)', self.diameter)
        self.field(self.live_fields, '자전 주기 (초)', self.turn)
        label(self.live_fields, '지름은 16~4096 px입니다. 자전 주기가 0이면 멈추고\n음수이면 반대 방향으로 돕니다.',
              12, MUTED, justify='left').pack(anchor='w', pady=4)
        label(left, '설정 저장은 현재 입력을 JSON으로 보관합니다.', 12, MUTED).pack(anchor='w', pady=(6, 0))
        self.actions(left, [('설정 열기', self.load), ('설정 저장', self.save)])
        self.create, = self.actions(left, [('', lambda: self.start(self.mode.get()))], primary=0)
        self.set_spec(dict(type='Terran Wet', seed=21, extended_seed=True, pixels=96,
                           export=dict(frames=16, columns=8)))
        for field in (self.kind, self.seed, self.mode, self.sizes, self.diameter, self.turn,
                      self.frames, self.columns, self.fps, self.normals):
            field.trace_add('write', self.edited)

    def build_preview(self, right):
        self.play_btn = button(self.heading.master, '미리보기 ↗', self.play, True)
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
            return '입력값을 확인하고 다시 만드세요.'
        if self.mode.get() != self.item.kind:
            mode = '실시간 배경' if self.mode.get() == 'backdrop' else '시트 묶음'
            return f'{mode}으로 바꿨습니다. 새로 만들어 주세요.'
        if data['seed'] != self.item.seed:
            return f"입력 {data['seed']}  ·  마지막 결과 {self.item.seed}"
        if data != self.result_settings:
            return '변경한 설정은 아직 결과에 반영되지 않았습니다.'
        return ''

    def sync_result(self):
        changed = super().sync_result()
        if self.job:
            return
        live = self.mode.get() == 'backdrop'
        self.create.config(text=('실시간 배경' if live else '묶음') + (' 다시 만들기' if changed else ' 만들기'))
        if not self.item:
            title = '실시간 배경' if live else '천체 시트'
            if self.heading['text'] == title or self.player.sheet:
                return
            self.heading.config(text=title)
            self.caption.config(text='종류와 씨앗을 선택하거나 최근 작업에서 결과를 여세요.')
            self.player.message('지름과 자전 주기를 정하고 실시간 배경을 만드세요.' if live else
                                '프레임 이미지는 시트 묶음으로 만드세요.\n게임에서 자전하는 행성은 실시간 배경을 선택하세요.')
        else:
            self.heading.config(text='실시간 배경' if self.item.kind == 'backdrop' else '천체 시트')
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
                    parent=self, title='Godot 4를 찾지 못했습니다. 실행 파일을 선택하세요.')
                if not self.engine:
                    self.feedback.complete('Godot 선택 취소')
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
            self.feedback.complete('출력 방식 변경')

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
                    btn = button(self.folder_buttons[0].master, '편집기 파일 열기',
                                 lambda: self.open_path(self.editor_files))
                    btn.pack(side='left', fill='x', expand=True, padx=2)
                    self.folder_buttons.append(btn)
                    for control in self.folder_buttons:
                        control.config(padx=5)
            saved = job.folder / 'studio-apply.json'
            if saved.is_file():
                self.set_spec(spec.read(saved, live=self.mode.get() == 'backdrop'), applied=True)
                return '편집 적용 완료'
            return '적용 없이 편집 종료'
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
            detail = f'{len(sheet.sizes)}개 크기  ·  {sheet.frames}프레임  ·  {sheet.fps:g} FPS'
        else:
            turn = data['turn_seconds']
            rotation = '정지' if not turn else ('역회전 ' if turn < 0 else '자전 ') + f'{abs(turn):g}초'
            detail = f"{data['pixels']} px  ·  {rotation}"
        return f"{data['type']}  ·  씨앗 {data['seed']}  ·  {detail}"

    def show_live(self, data):
        motion = '자전이 멈춰 있습니다.' if not data['turn_seconds'] else 'Space로 자전을 멈추거나 다시 시작합니다.'
        self.player.message(f"미리보기는 임시 실행입니다. 게임 파일은 그대로 유지됩니다.\n{motion}\n\n1  실제 크기     F  화면 맞춤     Esc  닫기")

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
            self.status.config(text=f'원본 설정이 없어 색상·레이어 등은 기본값입니다.\n{item.folder}', fg=WARN)
        self.feedback.complete('천체 열기 완료')

    def refresh(self, event=None):
        if self.kind.get() != self.base['type']:
            for key in ('colors', 'extra', 'layers'):
                self.base.pop(key, None)
            self.base['type'] = self.kind.get()
        disabled = self.kind.get() in spec.NO_NORMALS
        if disabled and self.normals.get():
            self.normals.set(False)
        self.normal_btn.configure(text='노멀맵 미지원  ·  자체 발광 천체' if disabled else '노멀맵 포함')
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
                raise ValueError(f'{field} 항목에 숫자를 입력하세요.') from None

        data = dict(self.base, type=self.kind.get(), seed=number(self.seed.get(), '씨앗'))
        value = self.diameter.get() if live and self.mode.get() == 'backdrop' else self.sizes.get()
        sizes = [number(v.strip(), '크기') for v in value.split(',')]
        keep_list = not live and self.sheet_sizes == sizes
        data['pixels'] = sizes if len(sizes) > 1 or keep_list else sizes[0]
        if live:
            data.pop('export', None)
            data.pop('normal_map', None)
            data['turn_seconds'] = number(self.turn.get(), '자전 주기', float)
        else:
            data.pop('turn_seconds', None)
            data['normal_map'] = self.normals.get()
            data['export'] = dict(self.sheet_export,
                                  frames=number(self.frames.get(), '프레임 수'),
                                  columns=number(self.columns.get(), '한 줄 칸 수'),
                                  fps=number(self.fps.get(), '재생 FPS', float))
        return data

    def load(self):
        path = filedialog.askopenfilename(parent=self, filetypes=[('천체 설정', '*.json')])
        if path:
            try:
                self.set_spec(spec.read(path, allow_live=True))
                self.status.config(text=path, fg=ACCENT)
            except (OSError, ValueError) as exc:
                self.error(exc)

    def save(self):
        try:
            data = self.settings()
            path = filedialog.asksaveasfilename(parent=self, title='현재 천체 입력을 JSON으로 저장',
                                                initialfile='planet.spec.json', defaultextension='.json')
            if path:
                target = Path(path)
                if target.exists():
                    spec.read(target, allow_live=True)
                    if target.name.casefold() == 'source.spec.json' and (target.parent / 'planet.tscn').exists():
                        raise ValueError('제작 결과를 보존하려면 새 파일 이름이나 다른 폴더를 선택하세요.')
                write_json_atomic(target, data)
                self.status.config(text=path, fg=ACCENT)
        except (OSError, ValueError) as exc:
            self.error(exc)


def ship_summary(ship):
    if not ship:
        return '없음'
    return f'{ship_id(ship)}  ·  {LOOKS_KO[ship.design.look][0]}  ·  씨앗 {ship.design.seed}'


class ShipPanel(PixelPanel):
    PROJECTIONS = {'상면': 'top', '사선': 'oblique'}
    QUALITIES = {'경량': 'low', '표준': 'standard', '고품질': 'high', '전시용': 'showcase'}

    def __init__(self, parent, open_path, navigation, bar, library):
        super().__init__(parent, open_path, navigation, bar, library)
        self.result_model = None
        self.detached = False
        self.selected = self.external = None
        self.projection = tk.StringVar(self, '상면')
        self.directions = tk.StringVar(self, '16')
        self._last_projection = '상면'
        self._directions = {'상면': '16', '사선': '32'}
        self._standalone_pose = None
        self.mpp = tk.StringVar(self, '0.3')
        self.quality = tk.StringVar(self, '표준')
        left = self.form
        label(left, '2D 변환 대상', 16, bold=True).pack(anchor='w')
        self.source = label(left, color=ACCENT, bold=True, wraplength=308, justify='left')
        self.source.pack(fill='x', pady=(6, 4))
        self.filename = tk.StringVar(self)
        self.model_label = tk.Entry(left, textvariable=self.filename, state='readonly', relief='flat',
                                    readonlybackground=FIELD, fg=WHITE, font=(FONT, -14), bd=6)
        self.model_label.pack(fill='x')
        self.choose_btn, self.use_btn = self.actions(left, [('외부 GLB 선택', self.choose_model),
                                                           ('선택한 함선 사용', self.use_selected)])
        tk.Frame(left, height=1, bg=LINE).pack(fill='x', pady=7)
        choice = self.field(left, '게임용 시트', self.projection, list(self.PROJECTIONS))
        choice.bind('<<ComboboxSelected>>', self.change_projection)
        self.field(left, '방향 수', self.directions)
        self.field(left, 'm / px', self.mpp)
        self.field(left, '슬라이스 품질', self.quality, list(self.QUALITIES))
        label(left, 'm / px가 작을수록 배가 커집니다.  1 키로 실크기 확인', 12, MUTED).pack(anchor='w')
        self.convert_btn, self.stack_btn = self.actions(left, [('함선 변환', lambda: self.start('ships')),
                                                               ('자유 회전 ↗', lambda: self.start('stack'))], primary=0)
        self.pack_btn, = self.actions(left, [('게임용 슬라이스 내보내기', self.export_stack)])
        self.stack_result = button(self.pack_btn.master, '슬라이스 사용', lambda: stack_dialog(self, self.stack_path))
        self.stack_origin = None
        self.stack_result.config(padx=5, fg=ACCENT)
        tk.Frame(left, height=1, bg=LINE).pack(fill='x', pady=8)
        label(left, '3D 모델 작업', 14, bold=True).pack(anchor='w')
        self.context = {}
        for key, name in (('selected', '선택'), ('pinned', '고정'), ('draft', '입력')):
            row = tk.Frame(left, bg=PANEL)
            row.pack(fill='x', pady=(5, 0))
            label(row, name, 13, MUTED, True, width=6).pack(side='left')
            self.context[key] = label(row, wraplength=260, justify='left')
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
            return '변환 대상이 바뀌었습니다. 새 함선을 변환하세요.'
        sheet = self.preview.sheet
        try:
            directions, mpp = int(self.directions.get()), float(self.mpp.get())
        except ValueError:
            return '방향 수와 m / px를 확인하세요.'
        if (self.PROJECTIONS.get(self.projection.get()), directions, mpp) != (
                sheet.projection, sheet.directions, sheet.mpp):
            return '변경한 시점·방향 수·축척으로 다시 변환하세요.'
        return ''

    def sync_result(self):
        changed = super().sync_result()
        if not self.job:
            self.sync_stack()
            self.convert_btn.config(text='다시 변환' if changed else '함선 변환')

    def change_projection(self, event=None):
        count = self.directions.get().strip()
        if count.isdecimal() and len(count) <= 2 and 1 <= int(count) <= 64:
            self._directions[self._last_projection] = count
        self._last_projection = self.projection.get()
        self.directions.set(self._directions[self._last_projection])

    def export_stack(self):
        try:
            validate_scale(1, self.mpp.get())
        except ValueError as exc:
            self.feedback.recover(self.export_stack, exc=exc)
            return
        parent = filedialog.askdirectory(parent=self, title='슬라이스 장면을 새 폴더에 저장할 위치')
        if parent:
            self.stack_parent = Path(parent)
            self.start('stack-pack')

    @property
    def model(self):
        if self.detached:
            return None
        return self.external or (self.selected.model if self.selected else None)

    def build_preview(self, right):
        self.link_btn = button(self.heading.master, '원본 GLB 다시 연결', self.relink)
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
        self.heading.config(text='한 척 비교  ·  3D 상면과 2D 시트' if has_top or renderable else '2D 방향별 시트')
        if has_result:
            self.sync_result()
        elif self.model and not self.external:
            self.caption.config(text='기준 방향은 오른쪽입니다. 변환하면 방향별로 볼 수 있습니다.')
        else:
            self.caption.config(text='외부 GLB를 변환하세요.' if self.external else
                                '3D 모델에서 한 척을 만들거나 최근 작업에서 시트를 여세요.')

    def selection(self, selected, pinned, draft, seed_text):
        before = self.model
        self.selected = selected
        if before != self.model:
            self.previous_selected = False
        self.context['selected'].config(text=ship_summary(selected))
        self.context['pinned'].config(text=ship_summary(pinned))
        pending = not selected or draft != selected.design
        if draft:
            role = ROLES_KO.get(draft.role, (draft.role,))[0]
            text = f'{role} · {LOOKS_KO[draft.look][0]} · 씨앗 {draft.seed}'
            text += ' (미생성)' if pending else ' (동일)'
        else:
            text = '씨앗 입력 중  ·  ' + seed_text
        self.context['draft'].config(text=text, fg=WARN if pending else MUTED)
        self.refresh()
        self.sync_target()

    def refresh(self):
        if self.preview.sheet:
            self.link_btn.pack(side='right')
            self.link_btn.config(state='normal')
        if self.detached:
            source = '원본 GLB 없음  ·  시트만 열었습니다.'
        elif self.external:
            source = '외부 GLB'
        elif self.selected:
            source = '선택  ·  ' + ship_summary(self.selected)
        else:
            source = '먼저 함선을 만들거나 외부 GLB를 선택하세요.'
        self.source.config(text=source)
        self.filename.set(self.model.name if self.model else
                          self.result_model.name if self.detached and self.result_model else 'GLB 선택 대기')
        self.use_btn.config(state='normal' if (self.external or self.detached) and self.selected else 'disabled')
        self.convert_btn.config(state='normal' if self.model else 'disabled', bg=ACCENT if self.model else FIELD)
        self.stack_btn.config(state='normal' if self.model else 'disabled')
        self.pack_btn.config(state='normal' if self.model else 'disabled')

    def choose_model(self):
        path = filedialog.askopenfilename(parent=self, filetypes=[('GLB 모델', '*.glb')])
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
        self.projection.set('사선' if sheet.projection == 'oblique' else '상면')
        self.change_projection()
        self.directions.set(sheet.directions)
        self.mpp.set(sheet.mpp)
        self.result_caption = f'{item.name}  ·  {self.projection.get()} {sheet.directions}방향  ·  {sheet.mpp:g} m/px'
        self.accept(item, self.result_caption, previous=previous)
        self.connect_source(item.source)
        self.feedback.complete('함선 시트 열기 완료')

    def connect_source(self, path):
        self.result_model = path
        self.detached = not path or not path.is_file()
        self.external = None if self.detached or self.selected and self.selected.model == path else path
        self.refresh()
        self.sync_target()

    def relink(self):
        path = filedialog.askopenfilename(parent=self, title='이 시트를 만든 원본 GLB 선택',
                                          filetypes=[('GLB 모델', '*.glb')])
        if not path:
            return
        try:
            path = Path(path).absolute()
            with path.open('rb') as stream:
                if path.suffix.lower() != '.glb' or stream.read(8) != b'glTF\x02\x00\x00\x00':
                    raise ValueError('GLB 2.0 모델 파일을 선택하세요.')
            _, meta = SpriteSheet.read_with_metadata(self.item.path)
            check_source(path, meta)
            if 'source_id' not in meta and path.stem != self.item.name and not messagebox.askyesno(
                    '원본 GLB 다시 연결', f'이전 시트에는 원본 식별값이 없습니다. {path.name}을 연결할까요?', parent=self):
                return
            self.item = replace(self.item, source=path)
            self.connect_source(path)
            self.library.remember(self.item)
            self.feedback.complete('원본 GLB 연결 완료')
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
                                  quality=self.QUALITIES[self.quality.get()], sheet=linked)
        if action == 'stack':
            self.preview.pause()
            sheet = self.preview.sheet if linked else None
            return PixelJob.start(action, self.folder, model=self.model,
                                  mpp=self.mpp.get(), quality=self.QUALITIES[self.quality.get()],
                                  sheet=linked,
                                  alternate=self.comparison_sheet(sheet) if sheet else None,
                                  angle=self._heading_for(self.model))
        if action == 'top':
            if not self.selected or self.external or self.result_model not in (None, self.model):
                raise ValueError('3D 모델에서 비교할 함선을 선택하세요.')
            if self.preview.reference_for(self.model, True):
                return None
            self.selected.load()
            return Render([self.selected], 'top')
        return PixelJob.start(action, self.folder, model=self.model,
                              projection=self.PROJECTIONS[self.projection.get()],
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
            self.open_btn.config(text='슬라이스 폴더 열기')
            self.open_btn.pack(side='left', fill='x', expand=True, padx=2)
            self.status.config(text=str(job.folder), fg=ACCENT)
            if messagebox.askyesno('슬라이스 내보내기', f'{job.folder}\n\n배포 시 CREDITS.txt를 포함하세요. 저장한 폴더를 열까요?', parent=self):
                self.open_path(job.folder)
            return '슬라이스 내보내기 완료'
        if isinstance(job, PixelJob) and job.action == 'stack':
            if self.item and job.model == self.result_model and self.preview.sheet:
                self.preview.align(job.angle)
            else:
                self._standalone_pose = (job.model, job.angle)
            return None
        if isinstance(job, Render):
            if not self.preview.reference_for(self.model, True):
                raise ValueError('상면 이미지를 읽을 수 없습니다.')
            return None
        self.preview.load(job.folder / (job.model.stem + '.json'), heading=self._heading_for(job.model))
        self._standalone_pose = None
        self.result_model = job.model
        self.refresh()
        source = '외부 GLB' if self.external else ship_summary(self.selected)
        sheet = self.preview.sheet
        self.result_caption = f'{job.model.name}  ·  {source}  ·  {self.projection.get()} {sheet.directions}방향  ·  {sheet.mpp:g} m/px'
        self.sync_target()
        return self.result_caption
