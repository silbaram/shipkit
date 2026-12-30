"""A fixed Blender reference and a player for the headings already in a ship sheet."""
import math
import tkinter as tk
from tkinter import messagebox, ttk

from pixels.sprite_sheet import SpriteSheet
from preview_frame import read_frame_m
from ship_projections import PROJECTIONS
from .preview import ImageCache
from .widgets import ACCENT, BG, FIELD, FONT, LINE, MUTED, PANEL, WARN, WHITE, button, label

from studio_i18n import Labels, tr

LAYERS = Labels({'image': 'Color', 'normal_map': 'Normal', 'glow_map': 'Glow'})
SOCKETS = {'weapon': ('Weapons', WARN), 'engine': ('Engines', ACCENT), 'light': ('Lights', '#a4bfff')}
ZOOMS = (0, 1, 2, 4, 8, 16)


def socket_group(name):
    if name.startswith('socket_engine'):
        return 'engine'
    if name.startswith('socket_light'):
        return 'light'
    return 'weapon'


class ShipPreview(tk.Frame):
    def __init__(self, parent, request_top):
        super().__init__(parent, bg=PANEL)
        self.sheet = self.image = self.frame = self.timer = None
        self.layer, self.index = 'image', 0
        self._exact_heading = None
        self.top = self.top_path = self.frame_m = None
        self.cache = ImageCache(self)
        self.pan = self.anchor = (0, 0)
        self.help_text = ''
        self.markers = []
        self.locked = False
        self.views = tk.Frame(self, bg=LINE)
        self.views.pack(fill='both', expand=True)
        self.views.columnconfigure((0, 1), weight=1, uniform='view')
        self.views.rowconfigure(0, weight=1)
        self.left, self.reference = self.pane(0, tr('3D top  ·  0°'))
        self.right, self.canvas = self.pane(1, tr('2D sheet'))
        self.top_btn = button(self.reference, tr('Build top view'), request_top)
        self.reference.bind('<Configure>', self.draw_top)
        self.canvas.bind('<Configure>', self.draw)
        self.canvas.bind('<Button-1>', self.begin_pan)
        self.canvas.bind('<B1-Motion>', self.drag)
        self.canvas.bind('<Motion>', self.inspect_socket)
        self.canvas.bind('<Leave>', lambda _: self.hint.config(text=self.help_text))
        self.canvas.bind('<Left>', lambda _: self.step(-1))
        self.canvas.bind('<Right>', lambda _: self.step(1))
        self.canvas.bind('<space>', lambda _: self.toggle())
        self.bind('<Unmap>', lambda _: self.pause())

        self.controls = controls = tk.Frame(self, bg=PANEL)
        self.prev = self.control(controls, tr('Prev'), lambda: self.step(-1))
        self.play = self.control(controls, tr('Play'), self.toggle)
        self.next = self.control(controls, tr('Next'), lambda: self.step(1))
        self.heading = label(controls, tr('Awaiting sheet'), color=ACCENT, bold=True)
        self.heading.pack(side='left', padx=8)
        self.zoom = ttk.Combobox(controls, state='readonly', values=[tr('Fit view'), *(f'{n}×' for n in ZOOMS[1:])],
                                 width=7, font=(FONT, -13))
        self.zoom.current(0)
        self.zoom.pack(side='right')
        self.zoom.bind('<<ComboboxSelected>>', self.reset_pan)
        label(controls, tr('Zoom'), color=MUTED).pack(side='right', padx=6)

        self.tools = tools = tk.Frame(self, bg=PANEL)
        self.layers = {k: self.control(tools, name, lambda key=k: self.change_layer(key))
                       for k, name in LAYERS.items()}
        self.sockets = tk.BooleanVar(self)
        self.socket_btn = ttk.Checkbutton(tools, text=tr('Sockets'), variable=self.sockets, command=self.draw)
        self.socket_btn.pack(side='left', padx=5)
        self.legend = tk.Frame(tools, bg=PANEL)
        for name, color in SOCKETS.values():
            label(self.legend, '● ' + tr(name), 12, color).pack(side='left', padx=4)
        self.set_busy(False)

    def pane(self, column, text):
        box = tk.Frame(self.views, bg='#101b29')
        box.grid(row=0, column=column, sticky='nsew', padx=(1, column), pady=1)
        title = label(box, text, 13, WHITE, True)
        title.pack(fill='x', padx=10, pady=(7, 0))
        canvas = tk.Canvas(box, bg=box['bg'], width=1, height=1, highlightthickness=0, takefocus=1)
        canvas.pack(fill='both', expand=True)
        if column:
            self.hint = label(box, size=12, color=MUTED, width=1)
            self.hint.pack(fill='x', padx=8, pady=(0, 4))
        else:
            label(box, tr('Reference angle'), 12, MUTED).pack(fill='x', padx=8, pady=(0, 4))
        box.title = title
        return box, canvas

    def control(self, parent, text, command):
        btn = button(parent, text, command)
        btn.config(padx=10, pady=4)
        btn.pack(side='left', padx=(0, 3))
        return btn

    def set_busy(self, locked):
        self.locked = locked
        if locked:
            self.pause()
        ready = self.sheet is not None and not locked
        for btn in (self.prev, self.next, self.play):
            btn.config(state='normal' if ready and self.sheet.directions > 1 else 'disabled')
        for key, btn in self.layers.items():
            active = key == self.layer
            btn.config(state='normal' if ready else 'disabled',
                       bg=ACCENT if active and ready else FIELD, fg=BG if active and ready else WHITE)
        self.zoom.config(state='readonly' if ready else 'disabled')
        self.socket_btn.state(['!disabled' if ready and self.sheet.sockets else 'disabled'])
        self.top_btn.config(state='disabled' if locked else 'normal')

    def reference_for(self, model, allow_render):
        path = model.with_name(f'preview_{model.stem}_top.png') if model else None
        if path != self.top_path:
            self.top_path, self.top, self.frame_m = path, None, None
            self.cache.clear()
        if path and not self.top and path.is_file():
            try:
                image = tk.PhotoImage(master=self, file=str(path))
                if (image.width(), image.height()) == (480, 480):
                    self.frame_m = read_frame_m(path)
                    # Blender's inspection view faces left. Turn only the displayed copy.
                    self.top = image.subsample(-1, -1)
            except (OSError, ValueError, tk.TclError):
                pass
        self.top_btn.place_forget()
        if self.top or allow_render:
            self.left.grid()
            self.right.grid(column=1, columnspan=1)
            if not self.top:
                self.top_btn.place(relx=.5, rely=.5, anchor='center')
        else:
            self.left.grid_remove()
            self.right.grid(column=0, columnspan=2)
        self.draw_top()
        return bool(self.top)

    def draw_top(self, event=None):
        c = self.reference
        c.delete('all')
        if not self.top:
            return
        w, h = c.winfo_width(), c.winfo_height()
        size = min(w - 12, h - 12, 480)
        if size > 0:
            if self.sheet and self.frame_m:
                size = min(size, max(1, round(self.frame_m / self.sheet.mpp * self.fit(w, h))))
            c.create_image(w // 2, h // 2, image=self.cache.resize(self.top, size))

    @property
    def angle_degrees(self):
        """The precise stack angle remains valid only until the sheet moves."""
        if self._exact_heading is not None:
            return self._exact_heading
        return self.index * 360 / self.sheet.directions if self.sheet else 0.0

    def align(self, angle):
        self.pause()
        self._exact_heading = angle % 360
        count = self.sheet.directions
        self.index = int(self._exact_heading * count / 360 + .5 + 1e-9) % count
        self.draw()

    def load(self, path, *, heading=0.0):
        # Fail before changing any current playback or image if the new sheet is invalid.
        sheet = SpriteSheet.read(path)
        image = tk.PhotoImage(master=self, file=str(sheet.layers['image']))
        self.pause()
        self.sheet, self.image = sheet, image
        self.controls.pack(fill='x', pady=(8, 0))
        self.tools.pack(fill='x', pady=(6, 0))
        self.layer = 'image'
        self.sockets.set(False)
        self.zoom.current(0)
        self.set_busy(False)
        self.pan = (0, 0)
        self.align(heading)
        self.draw_top()

    def change_layer(self, key):
        if not self.sheet or self.locked or self.layer == key:
            return
        try:
            image = tk.PhotoImage(master=self, file=str(self.sheet.layers[key]))
        except tk.TclError as exc:
            self.pause()
            messagebox.showerror(tr('Cannot open layer'), tr('Check the images in the result folder.\n{0}', exc), parent=self)
            return
        self.image, self.layer = image, key
        self.set_busy(False)
        self.draw()

    def pause(self):
        if self.timer is not None:
            self.after_cancel(self.timer)
            self.timer = None
        self.play.config(text=tr('Play'))

    def step(self, delta):
        if self.sheet and not self.locked:
            self.pause()
            self._exact_heading = None
            self.index = (self.index + delta) % self.sheet.directions
            self.draw()

    def toggle(self):
        if self.timer is not None:
            self.pause()
        elif self.sheet and self.sheet.directions > 1 and not self.locked:
            self.play.config(text=tr('Stop'))
            self.timer = self.after(160, self.advance)

    def advance(self):
        self._exact_heading = None
        self.index = (self.index + 1) % self.sheet.directions
        self.draw()
        self.timer = self.after(160, self.advance)

    def reset_pan(self, event=None):
        self.pan = (0, 0)
        self.draw()

    def begin_pan(self, event):
        self.canvas.focus_set()
        self.anchor = event.x - self.pan[0], event.y - self.pan[1]

    def drag(self, event):
        if not self.sheet or self.locked:
            return
        self.pan = event.x - self.anchor[0], event.y - self.anchor[1]
        self.draw()

    def fit(self, w, h):
        available = max(1, min(w, h) - 12)
        cell = self.sheet.cell
        return available // cell or 1 / math.ceil(cell / available)

    def draw(self, event=None):
        c = self.canvas
        w, h = c.winfo_width(), c.winfo_height()
        c.delete('all')
        self.markers = []
        if not self.sheet:
            c.create_text(w // 2, h // 2, text=tr('Convert a ship to view each direction.'),
                          width=max(1, w - 26), justify='center', fill=MUTED, font=(FONT, -13))
            return
        sheet, i = self.sheet, self.index
        angle = i * 360 / sheet.directions
        self.heading.config(text=tr('Direction {0}  ·  {1:.2f}', i, angle).rstrip('0').rstrip('.') + '°')
        scale = ZOOMS[self.zoom.current()] or self.fit(w, h)
        self.right.title.config(text=f'2D {LAYERS[self.layer]}  ·  {sheet.cell} px  ·  {scale:.2g}×')
        if self.sockets.get():
            self.legend.pack(side='right')
        else:
            self.legend.pack_forget()
        if min(w, h) < 2:
            return

        # Copy just the visible part, even for a large vessel at 16x.
        side = math.ceil(sheet.cell * scale)
        limits = max(0, (side - w) // 2), max(0, (side - h) // 2)
        self.pan = tuple(min(max(v, -limit), limit) for v, limit in zip(self.pan, limits))
        dx, dy = (w - side) // 2 + self.pan[0], (h - side) // 2 + self.pan[1]
        c.config(cursor='fleur' if any(limits) else '')
        self.help_text = (tr('Drag to pan') if any(limits) else
                          tr('Hover over a socket for its name') if self.sockets.get() else
                          tr('0° points down-right') if PROJECTIONS[sheet.projection].azimuth else
                          tr('Clockwise from right') if sheet.directions > 1 else tr('Single direction'))
        self.hint.config(text=self.help_text)
        sx, sy = sheet.origin(i)
        x, y = max(0, math.floor(-dx / scale)), max(0, math.floor(-dy / scale))
        x2 = min(sheet.cell, math.ceil((w - dx) / scale))
        y2 = min(sheet.cell, math.ceil((h - dy) / scale))
        self.frame = tk.PhotoImage(master=self)
        method = ('-zoom', int(scale)) if scale >= 1 else ('-subsample', round(1 / scale))
        self.tk.call(self.frame, 'copy', self.image, '-from', sx+x, sy+y, sx+x2, sy+y2, *method)
        c.create_image(dx + round(x * scale), dy + round(y * scale), anchor='nw', image=self.frame)
        if self.sockets.get():
            for name, (px, py) in sheet.turned_sockets(i).items():
                a = dx + scale * (sheet.cell / 2 + px)
                b = dy + scale * (sheet.cell / 2 + py)
                color = SOCKETS[socket_group(name)][1]
                c.create_oval(a-4, b-4, a+4, b+4, width=2, outline=color, fill=BG)
                self.markers.append((name, a, b))

    def inspect_socket(self, event):
        names = [name.removeprefix('socket_') for name, x, y in self.markers
                 if math.hypot(event.x - x, event.y - y) <= 6]
        self.hint.config(text=', '.join(names) or self.help_text)
