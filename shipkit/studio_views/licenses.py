"""Short, copyable distribution guidance available from every Studio page."""
import tkinter as tk

from credits import SHIP_CREDIT
from .widgets import ACCENT, MUTED, PANEL, button, label


def show(parent):
    window = tk.Toplevel(parent, bg=PANEL)
    window.title('Shipkit  ·  라이선스와 게임 배포')
    window.transient(parent)
    window.resizable(False, False)
    panel = tk.Frame(window, bg=PANEL)
    panel.pack(padx=24, pady=20)
    label(panel, '게임에 넣을 때', 18, bold=True).pack(anchor='w')
    for heading, detail in (
        ('Shipkit 함선  ·  CC BY 3.0',
         '상업 게임에도 사용할 수 있어요. 함선과 이를 변환한 시트·슬라이스를 배포할 때 '
         '출처와 라이선스 링크를 표시하고, 직접 변경한 내용도 적어 주세요.'),
        ('행성·배경과 게임용 코드',
         '코드의 MIT 고지와 함께 제공된 외부 라이선스를 유지하세요. '
         '외부에서 가져온 모델과 텍스처에는 원본의 이용 조건이 적용됩니다.'),
        ('배포 전 확인',
         '결과 폴더의 CREDITS.txt를 확인하고 게임 크레딧이나 배포 문서에 포함하세요. '
         'Godot으로 내보낸 뒤에도 고지를 읽을 수 있는지 확인하세요.'),
    ):
        label(panel, heading, 14, ACCENT, True).pack(anchor='w', pady=(14, 4))
        label(panel, detail, 13, wraplength=476, justify='left').pack(anchor='w')
    label(panel, '아래 문구는 Shipkit 함선에만 해당합니다.', 12, MUTED).pack(anchor='w', pady=(16, 4))
    label(panel, SHIP_CREDIT, 12, wraplength=476, justify='left').pack(anchor='w')
    actions = tk.Frame(panel, bg=PANEL)
    actions.pack(fill='x', pady=(16, 0))

    def copy():
        parent.clipboard_clear()
        parent.clipboard_append(SHIP_CREDIT)
        copy_btn.config(text='함선 출처 복사 완료')

    copy_btn = button(actions, '함선 출처 복사', copy, True)
    copy_btn.pack(side='left')
    button(actions, '닫기', window.destroy).pack(side='right')
    window.bind('<Escape>', lambda _: window.destroy())
    window.grab_set()
    copy_btn.focus_set()
