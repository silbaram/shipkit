"""Studio's four-candidate view. The main window owns the single child process."""
from dataclasses import replace
import tkinter as tk
from tkinter import messagebox

from studio import Build, Render
from studio_views.preview import ImageCache
from studio_views.widgets import ACCENT, BG, DANGER, FONT, LINE, MUTED, PANEL, WARN, WHITE, button, label, title

ERRORS = (OSError, RuntimeError, ValueError, KeyError, TypeError, SystemExit, tk.TclError)


def preview_size(photo):
    """Estimate the visible extent once. Keep the original frame centre and leave a margin for thin parts."""
    n = photo.width()
    half = n // 2
    dx = dy = 0
    for y in range(0, n, 6):
        for x in range(0, n, 6):
            if not photo.transparency_get(x, y):
                dx = max(dx, abs(x - half))
                dy = max(dy, abs(y - half))
    return min(n, 2 * dx + 32), min(n, 2 * dy + 32)


class Gallery(tk.Frame):
    def __init__(self, app, design):
        super().__init__(app.right, bg=PANEL)
        self.app, self.design = app, design
        self.images = ImageCache(self)
        self.leaving = False
        self.place(relwidth=1, relheight=1)
        self.lift()
        bar = tk.Frame(self, bg=PANEL)
        bar.pack(fill='x', padx=14, pady=(12, 4))
        button(bar, '닫기', self.leave).pack(side='right')
        label(bar, title(design), 16, WHITE, True).pack(side='left')
        self.hint = label(self, color=MUTED)
        self.hint.pack(fill='x', padx=15, pady=(0, 6))
        bottom = tk.Frame(self, bg=PANEL)
        bottom.pack(side='bottom', fill='x', padx=14, pady=12)
        self.prev = button(bottom, '이전 4개', lambda: self.page(self.start - 4))
        self.next = button(bottom, '다음 4개', lambda: self.page(self.start + 4))
        self.resume = button(bottom, '다시 시도', self.advance)
        self.open_btn = button(bottom, '선택 열기', self.open_selected, True)
        self.prev.pack(side='left')
        self.next.pack(side='left', padx=6)
        self.open_btn.pack(side='right')
        grid = tk.Frame(self, bg=PANEL)
        grid.pack(fill='both', expand=True, padx=9)
        grid.grid_columnconfigure((0, 1), weight=1, uniform='card')
        grid.grid_rowconfigure((0, 1), weight=1, uniform='card')
        self.cards = []
        for i in range(4):
            card = tk.Canvas(grid, width=1, height=1, bg=BG, highlightthickness=1, highlightbackground=LINE,
                             highlightcolor=WHITE, takefocus=True)
            card.grid(row=i // 2, column=i % 2, sticky='nsew', padx=5, pady=5)
            card.bind('<Configure>', lambda e, n=i: self.draw_card(n))
            for event in ('<Button-1>', '<space>', '<Return>'):
                card.bind(event, lambda e, n=i: self.choose(n))
            self.cards.append(card)

    @property
    def current_seed(self):
        return self.start + self.index

    def page(self, seed):
        if self.app.job or seed < 0: return
        self.start = seed
        self.ships = [None] * 4
        self.photos = [None] * 4
        self.extents = [None] * 4
        self.errors = [None] * 4
        self.selected = []
        self.images.clear()
        self.advance()

    def advance(self):
        if self.app.job: return
        self.queue = []
        for i in range(4):
            if self.photos[i]: continue
            self.errors[i] = None
            design = replace(self.design, seed=self.start + i)
            ship = self.app.cached_ship(design)
            if ship:
                try:
                    self.photos[i] = self.app.load_photo(ship, 'persp')
                    self.ships[i] = ship
                    continue
                except (tk.TclError, ValueError):
                    pass  # Restore only the image from the verified GLB.
            self.queue.append((i, ship, design))
        self.launch_next()

    def launch_next(self):
        while self.queue:
            self.index, cached, design = self.queue.pop(0)
            try:
                self.app.job = Render([cached], 'persp') if cached else Build(design)
            except ERRORS as exc:
                self.errors[self.index] = str(exc)
                continue
            self.app.busy(True)
            self.refresh()
            self.app.tick()
            return
        self.app.busy(False)
        self.refresh()

    def finished(self, job):
        if job.cancelled or self.leaving:
            self.queue.clear()
        if not job.cancelled:
            try:
                ship = job.ships[0] if isinstance(job, Render) else job
                photo = None
                if not isinstance(job, Render) and job.process.returncode == 0:
                    photo = self.app.load_photo(ship, 'persp')
                job.result()
                if isinstance(job, Render): ship.load()
                self.photos[self.index] = photo or self.app.load_photo(ship, 'persp')
                self.ships[self.index] = ship
                self.app.remember([ship])
            except ERRORS as exc:
                self.errors[self.index] = f'{exc}\n\n작업 기록\n{job.log}'
        if self.leaving:
            self.leave()
        else:
            self.launch_next()

    def refresh(self):
        running = self.app.job is not None
        self.prev.config(state='normal' if not running and self.start >= 4 else 'disabled')
        self.next.config(state='disabled' if running else 'normal')
        self.open_btn.config(text='두 척 비교' if len(self.selected) == 2 else '선택 열기',
                             state='normal' if self.selected and not running else 'disabled')
        self.resume.pack_forget()
        if not running:
            count = sum(bool(ship) for ship in self.ships)
            self.app.status.config(text=f'씨앗 후보   ·   {count} / 4 완료', fg=ACCENT if count == 4 else WARN)
            if count < 4: self.resume.pack(side='left')
        hints = ['한 척을 열거나, 비교할 두 척을 순서대로 선택하세요.',
                 '한 척을 더 선택하면 두 배를 나란히 비교할 수 있어요.',
                 '첫 번째 배는 왼쪽에 고정하고 두 번째 배의 설정을 불러옵니다.']
        self.hint.config(text=hints[len(self.selected)])
        for i in range(4): self.draw_card(i)

    def draw_card(self, i):
        c = self.cards[i]
        c.delete('all')
        w, h = c.winfo_width(), c.winfo_height()
        ship = self.ships[i]
        chosen = i in self.selected
        color = (ACCENT, '#9cc6ff')[self.selected.index(i)] if chosen else MUTED
        c.config(bg='#142633' if chosen else '#101b29', highlightbackground=color if chosen else LINE,
                 cursor='hand2' if ship or self.errors[i] else '')
        c.create_text(14, 21, anchor='w', text=f'씨앗 {self.start+i}', fill=WHITE, font=(FONT, -14, 'bold'))
        if not ship:
            active = self.app.job and self.index == i
            text = '작업 중…' if active else '대기 중' if self.app.job else '중단됨'
            if self.errors[i]: text = '실패 원인 보기  ›'
            c.create_text(w//2, h//2, text=text, fill=DANGER if self.errors[i] else MUTED, font=(FONT, -13))
            return
        if chosen:
            tag = '선택' if len(self.selected) == 1 else ('왼쪽 고정' if self.selected[0] == i else '오른쪽 선택')
            c.create_text(w-14, 21, anchor='e', text=tag, fill=color, font=(FONT, -13, 'bold'))
        if self.extents[i] is None:
            self.extents[i] = preview_size(self.photos[i])
        dx, dy = self.extents[i]
        side = int(480 * min(1, (w-18)/dx, (h-64)/dy))
        if side > 0:
            c.create_image(w//2, h//2, image=self.images.resize(self.photos[i], side))
        length, width, _ = ship.row['size_m']
        c.create_text(w//2, h-19, text=f'전장 {length:g} m   ·   폭 {width:g} m   ·   무기 {len(ship.row["weapons"])}개',
                      font=(FONT, -12), fill=color)

    def choose(self, i):
        if self.errors[i]:
            messagebox.showerror(f'씨앗 {self.start+i} 생성 실패', self.errors[i], parent=self)
        elif self.ships[i]:
            if i in self.selected:
                self.selected.remove(i)
            else:
                self.selected = self.selected[:1] + [i]
            self.refresh()

    def open_selected(self):
        if self.app.job or not self.selected: return
        ships = [self.ships[i] for i in self.selected]
        for i in self.selected:
            try:
                self.ships[i].load()
            except ERRORS as exc:
                self.ships[i] = self.photos[i] = self.extents[i] = None
                self.errors[i] = str(exc)
                self.selected.remove(i)
                self.refresh()
                self.app.unavailable(exc)
                return
        self.leave()
        self.app.pinned = ships[0] if len(ships) == 2 else None
        self.app.view = 'persp'
        self.app.activate(ships[-1])

    def leave(self):
        if self.app.job:
            self.leaving = True
            self.app.cancel()
            return
        self.destroy()
        self.app.gallery = None
        self.images.clear()
        self.app.busy(False)
        self.app.draw()
