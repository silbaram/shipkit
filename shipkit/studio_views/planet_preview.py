"""Play a completed planet sheet without rerendering or changing export inputs."""
import tkinter as tk
from tkinter import messagebox, ttk

from pixels.sprite_sheet import PlanetSheet
from .widgets import ACCENT, FONT, LINE, MUTED, PANEL, button, label

from studio_i18n import tr


class PlanetPreview(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=PANEL)
        self.sheet = self.image = self.frame = self.timer = None
        self.index = 0
        self.canvas = tk.Canvas(self, width=1, height=1, bg='#101b29', takefocus=1,
                                highlightbackground=LINE, highlightthickness=1)
        self.canvas.pack(fill='both', expand=True)
        self.canvas.bind('<Configure>', self.draw)
        self.canvas.bind('<Button-1>', lambda _: self.canvas.focus_set())
        self.canvas.bind('<Left>', lambda _: self.step(-1))
        self.canvas.bind('<Right>', lambda _: self.step(1))
        self.canvas.bind('<space>', lambda _: self.toggle())
        self.bind('<Unmap>', lambda _: self.pause())
        self.controls = tk.Frame(self, bg=PANEL)
        self.size = ttk.Combobox(self.controls, state='readonly', width=8, font=(FONT, -13))
        self.size.pack(side='left', padx=(0, 8))
        self.size.bind('<<ComboboxSelected>>', self.select)
        self.prev = button(self.controls, tr('Prev'), lambda: self.step(-1))
        self.play = button(self.controls, tr('Play'), self.toggle)
        self.next = button(self.controls, tr('Next'), lambda: self.step(1))
        for btn in (self.prev, self.play, self.next):
            btn.pack(side='left', padx=2)
        self.info = label(self.controls, color=ACCENT, bold=True)
        self.info.pack(side='right')
        self.message(tr('Build a bundle to play each sheet size.'))

    def message(self, text):
        self.pause()
        self.sheet = self.image = self.frame = None
        self.controls.pack_forget()
        self.canvas.delete('all')
        self.canvas.create_text(0, 0, text=text, justify='center', font=(FONT, -14), fill=MUTED)
        self.draw()

    def load(self, path):
        sheet = PlanetSheet.read(path)
        pixels = max(sheet.sizes)
        image = tk.PhotoImage(master=self, file=str(sheet.sizes[pixels][0]))
        self.pause()
        self.sheet, self.pixels, self.image, self.index = sheet, pixels, image, 0
        self.size.configure(values=[f'{p} px' for p in sheet.sizes])
        self.size.set(f'{pixels} px')
        for btn in (self.prev, self.play, self.next):
            btn.configure(state='normal' if sheet.frames > 1 else 'disabled')
        self.controls.pack(fill='x', pady=(8, 0))
        self.draw()

    def select(self, event=None):
        self.pause()
        pixels = list(self.sheet.sizes)[self.size.current()]
        try:
            self.image = tk.PhotoImage(master=self, file=str(self.sheet.sizes[pixels][0]))
        except tk.TclError as exc:
            self.size.set(f'{self.pixels} px')
            messagebox.showerror(tr('Read sheet'), tr('Check the image file.\n{0}', exc), parent=self)
            return
        self.pixels = pixels
        self.draw()

    def draw(self, event=None):
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        if not self.sheet:
            self.canvas.coords('all', w // 2, h // 2)
            return
        cell = self.sheet.sizes[self.pixels][1]
        row, col = divmod(self.index, self.sheet.columns)
        x, y = col * cell, row * cell
        fit = max(1, min(w, h) - 18)
        scale = ('-zoom', fit // cell) if fit >= cell else ('-subsample', -(-cell // fit))
        self.frame = tk.PhotoImage(master=self)
        self.tk.call(self.frame, 'copy', self.image, '-from', x, y, x + cell, y + cell, *scale)
        self.canvas.delete('all')
        self.canvas.create_image(w // 2, h // 2, image=self.frame)
        self.info.config(text=f'{self.index + 1} / {self.sheet.frames}   ·   {self.sheet.fps:g} FPS')
        self.canvas.create_text(12, 12, anchor='nw', text=tr('Cell  {0} × {1} px', cell, cell),
                                font=(FONT, -12), fill=MUTED)

    def step(self, delta):
        self.pause()
        if self.sheet:
            self.index = (self.index + delta) % self.sheet.frames
            self.draw()

    def pause(self):
        if self.timer is not None:
            self.after_cancel(self.timer)
            self.timer = None
            self.play.config(text=tr('Play'))

    def toggle(self):
        if self.timer is not None:
            self.pause()
        elif self.sheet and self.sheet.frames > 1:
            self.play.config(text=tr('Pause'))
            self.schedule()

    def schedule(self):
        delay = round(min(2_147_483_647, 1000 / self.sheet.fps))
        self.timer = self.after(delay, self.advance)

    def advance(self):
        self.index = (self.index + 1) % self.sheet.frames
        self.draw()
        self.schedule()
