"""Consistent task feedback, recovery actions and on-demand logs for Studio."""
import tkinter as tk
from tkinter import messagebox
from tkinter.scrolledtext import ScrolledText

from .widgets import ACCENT, BG, DANGER, FIELD, FONT, MUTED, WARN, WHITE, button, label


def diagnostic_task(exc, action=None):
    """Route missing tools to their own checks. Keep input and renderer failures separate."""
    text = str(exc)
    if isinstance(exc, PermissionError) or any(s in text for s in ('Permission denied', 'WinError 5', '액세스가 거부')):
        return None
    if any(s in text for s in ("No module named 'bpy'", "No module named 'bmesh'", 'bpy가 필요', 'while importing bpy')):
        return 'build'
    if any(s in text for s in ('GODOT 실행 파일', 'GODOT not found', 'Godot 4가 필요')):
        return 'ships' if action == 'ships' else 'planet'
    # Worker.result keeps the error line, which can name a version before the install hint.
    if any(s in text for s in ('Node.js 20', '슬라이스 제작용 ply2d', 'ply2d 설치', 'ply2d 설정 파일', 'ply2d@')):
        return 'stack'
    if any(s in text for s in ('NumPy와 Pillow', "No module named 'PIL", "No module named 'numpy",
                                'while importing _imaging', 'numpy.core.multiarray failed to import')):
        return 'images'
    return None


def guidance(exc):
    text = str(exc)
    if isinstance(exc, PermissionError) or any(t in text for t in ('Permission denied', 'WinError 5', '액세스가 거부')):
        return '저장 권한을 확인하세요. 쓰기 가능한 다른 폴더를 선택하고 다시 시도하세요.'
    task = diagnostic_task(exc)
    if task == 'build':
        return '3D 함선을 만드는 Blender 모듈(bpy)을 불러오지 못했습니다. 전체 설치 환경을 확인하세요.'
    if task == 'planet':
        return 'Godot 4 실행 파일을 찾지 못했습니다. GODOT 환경 변수 또는 out/tools/godot 폴더를 확인하세요.'
    if task == 'images':
        return '이미지를 처리할 수 없습니다. Studio를 실행한 환경에 NumPy와 Pillow가 필요합니다.'
    if task == 'stack':
        return '새 슬라이스를 만들려면 Node.js 20 이상과 ply2d가 필요합니다. 설치 상태를 확인하세요.'
    if isinstance(exc, FileNotFoundError) or 'No such file' in text:
        if '.glb' in text.lower():
            return 'GLB 파일이 없습니다. 외부 GLB를 다시 선택하거나 3D 모델을 다시 생성하세요.'
        return '필요한 파일이 없습니다. 원본과 저장 위치를 확인하고 다시 시도하세요.'
    if 'a backdrop has one size' in text:
        return '실시간 장면의 크기는 16~4096 px 중 하나만 입력하세요.'
    for key, hint in [('PixelPlanets 2D system', '2D 항성계의 system.json이 있는 폴더를 선택하세요. 3D 배경은 열 수 없습니다.'),
                      ('system already exists', '기존 항성계는 폴더 열기로 불러오세요. 새 항성계는 별도 폴더에 저장하세요.'),
                      ('duplicate name', '이미 사용 중인 이름입니다. 대소문자까지 확인하세요.'),
                      ('cyclic orbit', '자신이나 자신의 위성은 공전 대상으로 선택할 수 없습니다. 공전 대상을 확인하세요.'),
                      ('orbit node name', '이름이 공전 노드와 겹칩니다. 다른 이름을 선택하세요.'),
                      ('StarLight is reserved', 'StarLight는 광원 이름입니다. 중심 천체에 다른 이름을 입력하세요.'),
                      ('missing or edited spec', '천체 설정 파일이 없거나 외부에서 바뀌었습니다. 저장된 설정을 먼저 확인하세요.'),
                      ('output already exists', '같은 이름의 파일이 있습니다. 다른 이름을 선택하세요.'),
                      ('--orbit must', '공전 반경은 0보다 큰 숫자로 입력하세요.'),
                      ('invalid diameter', '지름은 0보다 큰 숫자로 입력하거나 비워 두세요.'),
                      ('invalid period', '주기는 초 단위 숫자로 입력하세요.'),
                      ('invalid phase', '위상은 각도 단위 숫자로 입력하세요.')]:
        if key in text:
            return hint
    if 'turn_seconds' in text:
        return '자전 주기는 초 단위 숫자로 입력하세요. 0이면 자전을 멈춥니다.'
    if 'pixels lists a size twice' in text:
        return '크기에서 중복된 값을 지우세요.'
    if 'pixels must be' in text:
        maximum = 4096 if '16 to 4096' in text else 2048
        return f'크기는 16~{maximum} px 사이의 정수로 입력하세요.'
    if 'past Godot' in text:
        return '시트 한 변이 16384 px를 넘습니다. 크기 또는 프레임 수를 줄이고 한 줄 칸 수를 조정하세요.'
    for field, hint in [('export.frames', '프레임 수는 1~256 사이의 정수로 입력하세요.'),
                        ('export.columns', '한 줄 칸 수는 1 이상의 정수로 입력하세요.'),
                        ('export.fps', '재생 FPS는 0보다 크고 60 이하인 수로 입력하세요.'),
                        ('seed must be', '천체 씨앗은 절댓값이 2⁵³ 미만인 정수로 입력하세요.')]:
        if field in text:
            return hint
    if 'Godot 실행 오류' in text:
        return 'Godot에서 장면을 처리하지 못했습니다. 상세 보기에서 원본 파일과 렌더링 오류를 확인하세요.'
    if isinstance(exc, ValueError) and any('가' <= c <= '힣' for c in text):
        return text[:400]
    return '입력값과 저장 위치를 확인하세요.\n\n' + text[:400]


class TaskStatus(tk.Frame):
    def __init__(self, bar, cancel):
        super().__init__(bar, bg=BG)
        self.cancel = button(self, '작업 취소', cancel)
        self.message = label(self, '●   준비 완료', 13, ACCENT, True, wraplength=266, justify='right')
        self.message.pack(anchor='e')
        self.actions = tk.Frame(self, bg=BG)
        self.on_check = None
        self.check = button(self.actions, '도구 확인', self.inspect)
        self.check.config(pady=2, padx=6, fg=WARN)
        self.detail = button(self.actions, '상세 보기', self.show_log)
        self.retry = button(self.actions, '다시 시도', self.repeat)
        for btn in (self.detail, self.retry):
            btn.config(pady=2, padx=10)
            btn.pack(side='left', padx=(5, 0))
        self.retry.config(fg=ACCENT)
        self.clear()

    def clear(self):
        self.log = self.reason = self.retry_action = None
        self.check_task = None
        self.check.pack_forget()
        self.actions.pack_forget()
        self.cancel.pack_forget()
        self.message.config(wraplength=266)

    def prepare(self):
        self.clear()
        self.message.config(text='준비 중', fg=ACCENT)

    def running(self, action):
        self.clear()
        self.message.config(wraplength=158)
        self.cancel.config(text=action + ' 취소', state='normal')
        self.cancel.pack(side='left', before=self.message, padx=(0, 10))
        self.message.pack(side='right')

    def progress(self, job, prefix=''):
        if job.cancelled:
            self.cancel.config(state='disabled')
        self.message.config(text=f'{prefix}{job.phase}  ·  {job.elapsed}초', fg=WARN if job.cancelled else ACCENT)

    def complete(self, text, job=None):
        self.clear()
        self.message.config(text=text + (f'  ·  {job.elapsed}초' if job else ''), fg=ACCENT)

    def recover(self, retry, job=None, exc=None):
        self.clear()
        self.retry_action = retry
        self.log = job.log if job else None
        self.reason = str(exc) if exc is not None else '작업을 취소했습니다.'
        state = '작업 실패' if exc is not None else '작업 취소'
        elapsed = f'  ·  {job.elapsed}초' if job else ''
        self.message.config(text=state + elapsed, fg=DANGER if exc is not None else WARN)
        self.message.pack(side='top', anchor='e')
        self.actions.pack(anchor='e', pady=(3, 0))
        if exc is not None:
            self.check_task = diagnostic_task(exc, getattr(job, 'action', None))
            prompt = '수정 후 ‘다시 시도’를 누르세요.'
            if self.check_task and self.on_check:
                self.check.pack(side='left', before=self.detail)
                prompt = '오른쪽 위 ‘도구 확인’에서 설치 방법을 확인한 뒤 ‘다시 시도’를 누르세요.'
            messagebox.showerror('작업 실패', guidance(exc) + '\n\n' + prompt, parent=self)

    def inspect(self):
        if self.on_check and self.check_task:
            self.on_check(self.check_task, self.repeat)

    def repeat(self):
        if self.retry_action:
            self.retry_action()

    def show_log(self):
        text = self.reason
        if self.log:
            text += f'\n\n{self.log}\n\n'
            try:
                text += self.log.read_text('utf8', errors='replace')
            except OSError as exc:
                text += f'작업 기록을 읽을 수 없습니다.\n{exc}'
        win = tk.Toplevel(self, bg=BG)
        win.title('작업 상세 보기')
        win.transient(self.winfo_toplevel())
        view = ScrolledText(win, width=86, height=24, wrap='word', bg=FIELD, fg=WHITE,
                            selectbackground=MUTED, font=(FONT, -13), padx=10, pady=10)
        view.pack(fill='both', expand=True, padx=12, pady=12)
        view.insert('1.0', text)
        view.config(state='disabled')
        button(win, '닫기', win.destroy).pack(anchor='e', padx=12, pady=(0, 12))
        win.bind('<Escape>', lambda _: win.destroy())
        win.grab_set()
        return view
