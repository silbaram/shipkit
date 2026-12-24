"""Recent work picker and progress for exporting the last successful result."""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from studio_results import KINDS
from .widgets import ACCENT, BG, FIELD, FONT, LINE, MUTED, PANEL, WHITE, button, label


class ResultPicker(tk.Toplevel):
    def __init__(self, root, entries, restore, *, action=None):
        super().__init__(root, bg=PANEL, padx=20, pady=18)
        self.title('Shipkit Studio  ·  최근 작업')
        self.transient(root)
        self.resizable(False, False)
        self.entries, self.restore = entries, restore
        label(self, action or '최근 작업', 18, bold=True).pack(anchor='w')
        hint = ('배치할 결과를 고르세요. 슬라이스는 게임용 묶음의 ships.json에서 한 척을 선택할 수 있습니다.'
                if action else '결과를 열면 해당 화면의 입력이 바뀝니다. 이동한 작업은 새 위치의 결과 파일을 선택하세요.')
        label(self, hint, color=MUTED).pack(anchor='w', pady=(5, 12))
        style = ttk.Style(self)
        style.configure('Recent.Treeview', fieldbackground=BG, background=BG, foreground=WHITE,
                        rowheight=29, font=(FONT, -13))
        style.configure('Recent.Treeview.Heading', background=FIELD, foreground=WHITE, font=(FONT, -13, 'bold'))
        style.map('Recent.Treeview', background=[('selected', LINE)], foreground=[('selected', ACCENT)])
        box = tk.Frame(self, bg=PANEL)
        box.pack(fill='x')
        self.tree = ttk.Treeview(box, columns=('kind', 'name', 'input', 'folder'), show='headings',
                                 style='Recent.Treeview', selectmode='browse', height=8)
        for key, title, width in [('kind', '작업', 110), ('name', '이름', 160),
                                  ('input', '씨앗 또는 원본 GLB', 205), ('folder', '결과 폴더', 245)]:
            self.tree.heading(key, text=title, anchor='w')
            self.tree.column(key, width=width, stretch=False)
        scroll = ttk.Scrollbar(box, command=self.tree.yview)
        scroll.pack(side='right', fill='y')
        self.tree.config(yscrollcommand=scroll.set)
        self.tree.pack(fill='x')
        for i, entry in enumerate(entries):
            value = entry.source.name if entry.source else '연결 안 됨' if entry.kind == 'ships' else entry.seed
            self.tree.insert('', 'end', iid=str(i), values=(entry.variant or KINDS[entry.kind],
                                                          entry.name, value, entry.folder.name))
        self.detail = label(self, color=ACCENT, justify='left', wraplength=720)
        self.detail.pack(fill='x', pady=9)
        self.tree.bind('<<TreeviewSelect>>', self.describe)
        self.tree.bind('<Double-Button-1>', lambda _: self.open())
        self.tree.bind('<Return>', lambda _: self.open())
        label(self, '설정 저장은 현재 입력을 JSON에 기록합니다. 결과 폴더 열기는 작업 파일을 탐색기에 표시합니다.\n'
              '게임용 묶음 내보내기는 마지막으로 저장한 결과를 새 폴더에 복사합니다. 최근 기록과 로그는 제외합니다.',
              12, MUTED, justify='left').pack(anchor='w', pady=(2, 12))
        bar = tk.Frame(self, bg=PANEL)
        bar.pack(fill='x')
        button(bar, '다른 결과 파일 열기', self.choose).pack(side='left')
        locate = button(bar, '이동한 결과 찾기', lambda: self.choose(self.selected()))
        locate.pack(side='left', padx=6)
        launch = button(bar, action or '선택한 결과 열기', self.open, True)
        launch.pack(side='right')
        button(bar, '닫기', self.destroy).pack(side='right', padx=6)
        if entries:
            self.tree.selection_set('0')
            self.tree.focus('0')
        else:
            locate.config(state='disabled')
            launch.config(state='disabled')
        self.describe()
        self.bind('<Escape>', lambda _: self.destroy())
        self.grab_set()
        self.tree.focus_set()

    def selected(self):
        rows = self.tree.selection()
        return self.entries[int(rows[0])] if rows else None

    def describe(self, event=None):
        item = self.selected()
        text = '아직 저장된 결과가 없습니다. 기존 결과 JSON이나 장면 파일을 직접 열 수 있습니다.'
        if item:
            text = f'결과   {item.path}'
            if item.source:
                text += f'\n원본   {item.source}'
        self.detail.config(text=text)

    def choose(self, previous=None):
        path = filedialog.askopenfilename(parent=self, title='결과 JSON 또는 Godot 장면 선택',
                                          filetypes=[('Shipkit 결과', '*.json *.tscn')])
        if path:
            self.open(path, previous)

    def open(self, path=None, previous=None):
        if not path:
            previous = self.selected()
            if not previous:
                return
            path = previous.path
        self.grab_release()
        try:
            if self.restore(path, previous):
                self.destroy()
        except (OSError, ValueError, KeyError, TypeError, IndexError, tk.TclError, SystemExit) as exc:
            messagebox.showerror('결과 열기', f'{exc}\n\n폴더가 이동했다면 ‘이동한 결과 찾기’를 사용하세요.', parent=self)
        finally:
            if self.winfo_exists():
                self.grab_set()


def export_game(panel):
    """Use the same cancellation, retry and navigation controls as a render."""
    if panel.job or panel.closing or not panel.item:
        return
    from studio_delivery import GameExport
    item = panel.item
    path = filedialog.askdirectory(parent=panel, title=f'{item.name} 게임용 묶음  ·  기존 파일을 유지하고 새 폴더에 저장')
    if not path:
        return
    try:
        panel.job = GameExport(item, path, panel.library.path.parent / 'exports')
    except (OSError, ValueError) as exc:
        panel.feedback.recover(panel.export, exc=exc)
        return
    panel.busy(True)
    panel.feedback.running('작업')
    panel.feedback.progress(panel.job)
    panel.after(100, _poll, panel, panel.job)


def _poll(panel, job):
    if panel.job is not job:
        return
    if job.poll() is None:
        panel.feedback.progress(job)
        panel.after(100, _poll, panel, job)
        return
    panel.job = None
    try:
        if panel.closing:
            panel.winfo_toplevel().destroy()
            return
        panel.busy(False)
        if job.cancelled:
            panel.feedback.recover(panel.export, job)
            return
        try:
            folder = job.result()
        except (OSError, RuntimeError, ValueError) as exc:
            panel.feedback.recover(panel.export, job, exc)
            return
        panel.feedback.complete('게임용 묶음 내보내기 완료', job)
        if messagebox.askyesno('게임용 묶음 내보내기', f'{folder}\n\n배포 시 CREDITS.txt를 포함하세요. 새 폴더를 열까요?', parent=panel):
            panel.open_path(folder)
    finally:
        job.temp.cleanup()
