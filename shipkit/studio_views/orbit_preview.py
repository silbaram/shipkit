"""Scaled orbit diagram. The generated Godot scene owns the detailed sprite artwork."""
import math
import time
import tkinter as tk

from pixels import orbits, spec
from .widgets import ACCENT, BG, FONT, LINE, MUTED, PANEL, WHITE, button, label

from studio_i18n import tr


class OrbitPreview(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=PANEL)
        self.data = self.timer = None
        self.seconds = 0.
        self.canvas = tk.Canvas(self, bg='#0c1725', highlightthickness=1, highlightbackground=LINE,
                                width=1, height=1)
        self.canvas.pack(fill='both', expand=True)
        self.canvas.bind('<Configure>', self.draw)
        self.bind('<Unmap>', lambda _: self.pause())
        bar = tk.Frame(self, bg=PANEL)
        bar.pack(fill='x', pady=(9, 0))
        self.play = button(bar, tr('Play orbits'), self.toggle)
        self.play.pack(side='left')
        button(bar, tr('Reset'), self.reset).pack(side='left', padx=6)
        self.clock = label(bar, tr('0.0s'), color=ACCENT, bold=True)
        self.clock.pack(side='left', padx=6)
        label(bar, tr('0° points right  ·  Positive angles run clockwise'), 12, MUTED).pack(side='right')

    def show(self, data, selected):
        self.data, self.selected = data, selected
        self.play.config(state='normal' if data['bodies'] else 'disabled')
        if not data['bodies']:
            self.reset()
        else:
            self.draw()

    def toggle(self):
        if self.timer is None:
            self.started = time.monotonic() - self.seconds
            self.play.config(text=tr('Pause'))
            self.tick()
        else:
            self.pause()

    def tick(self):
        self.seconds = time.monotonic() - self.started
        self.draw()
        self.timer = self.after(33, self.tick)

    def pause(self):
        if self.timer is not None:
            self.after_cancel(self.timer)
            self.timer = None
            self.play.config(text=tr('Play orbits'))

    def reset(self):
        self.pause()
        self.seconds = 0.
        self.draw()

    def draw(self, event=None):
        canvas = self.canvas
        w, h = canvas.winfo_width(), canvas.winfo_height()
        if not self.data or min(w, h) < 60:
            return
        self.clock.config(text=tr('{0:.1f}s', self.seconds))
        canvas.delete('all')
        cx, cy = w / 2, h / 2
        points = orbits.positions(self.data, self.seconds)
        bodies = list(orbits.ordered(self.data))
        distance = {bodies[0]['name']: 0.}
        for b in bodies[1:]:
            distance[b['name']] = distance[b['around']] + b['orbit']
        reach = max(1., *(distance[b['name']] + orbits.extent(b) for b in bodies))
        scale = (min(w, h) / 2 - 25) / reach
        positions = {name: (cx + x * scale, cy + y * scale) for name, (x, y) in points.items()}
        canvas.create_line(cx, 12, cx, h - 12, fill='#182a3e', dash=(2, 5))
        canvas.create_line(12, cy, w - 12, cy, fill='#182a3e', dash=(2, 5))
        unit = 10 ** math.floor(math.log10(85 / scale))
        unit *= max(n for n in (1, 2, 5) if n * unit * scale <= 86)
        canvas.create_line(14, h - 14, 14 + scale * unit, h - 14, fill=MUTED, width=2)
        canvas.create_text(14, h - 18, anchor='sw', text=f'{unit:g} px', font=(FONT, -11), fill=MUTED)
        for b in bodies[1:]:
            x, y = positions[b['around']]
            r = b['orbit'] * scale
            active = b['name'] == self.selected
            canvas.create_oval(x-r, y-r, x+r, y+r, outline='#428b90' if active else '#354f68')
            if active:
                canvas.create_line(x, y, *positions[b['name']], fill='#428b90', dash=(3, 4))
        # Draw labels after all discs so a close moon remains readable.
        labels = []
        for b in bodies:
            name = b['name']
            x, y = positions[name]
            radius = max(3, orbits.diameter(b) * scale / 2)
            self.disc(b['spec'], x, y, radius)
            if name == self.selected:
                r = radius + 5
                canvas.create_oval(x-r, y-r, x+r, y+r, outline=ACCENT, width=2)
            labels.append((name, x, y, radius))
        occupied = [(x-r-4, y-r-4, x+r+4, y+r+4) for _, x, y, r in labels]
        occupied.append((10, h-35, 104, h-8))
        for name, x, y, radius in labels:
            tag = canvas.create_text(0, 0, text=name if len(name) <= 18 else name[:16] + '…',
                                     font=(FONT, -13, 'bold'), fill=ACCENT if name == self.selected else WHITE)
            left, top, right, bottom = canvas.bbox(tag)
            dx, dy = (right - left) / 2 + 3, (bottom - top) / 2 + 2
            side = -1 if y <= cy else 1
            for sx, sy in ((0, side), (0, -side), (1, 0), (-1, 0), (1, side), (-1, side)):
                tx = max(dx, min(w - dx, x + sx * (radius + dx + 6)))
                ty = max(dy, min(h - dy, y + sy * (radius + dy + 6)))
                if not any(tx + dx > a and tx - dx < c and ty + dy > b and ty - dy < d
                           for a, b, c, d in occupied):
                    break
            canvas.coords(tag, tx, ty)
            occupied.append((tx-dx, ty-dy, tx+dx, ty+dy))

    def disc(self, settings, x, y, r):
        kind = settings['type']
        colors = settings.get('colors') or spec.CATALOG[kind]['default_colors']
        light, shade = ('#' + col.lstrip('#') for col in (colors[0], colors[2]))
        canvas = self.canvas
        if kind in orbits.CENTRE_TYPES:
            for extra, color in ((1.6, '#302835'), (1.25, '#594036')):
                d = extra * r
                canvas.create_oval(x-d, y-d, x+d, y+d, outline='', fill=color)
            if kind == 'Black Hole':
                light, shade = shade, BG
        canvas.create_oval(x-r, y-r, x+r, y+r, outline=light, fill=shade, width=2)
        if kind == 'Gas giant 2' and settings.get('layers', {}).get('Ring', True):
            canvas.create_oval(x-2*r, y-r*.45, x+2*r, y+r*.45, outline=light, width=2)
