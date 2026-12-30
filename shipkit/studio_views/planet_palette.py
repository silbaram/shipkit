"""Edit a private copy of a single planet's palette and visible layers."""
import tkinter as tk
from tkinter import colorchooser, ttk

from pixels import spec
from .widgets import ACCENT, DANGER, FONT, MUTED, PANEL, button, label

from studio_i18n import language, tr
from studio_ko import PALETTE_EN


class PlanetPalette(tk.Toplevel):
    def __init__(self, parent, data, apply):
        super().__init__(parent, bg=PANEL, padx=18, pady=16)
        self.title(tr('Planet colors & layers'))
        self.transient(parent.winfo_toplevel())
        self.resizable(False, False)
        self.commit = apply
        self.kind = data['type']
        self.catalog = spec.CATALOG[self.kind]
        label(self, self.kind, 16, bold=True).pack(anchor='w')
        label(self, tr('Click a swatch to pick a color or enter a hex code.'), color=MUTED).pack(pady=5)
        self.colors = []
        self.swatches = []
        for slot in self.catalog['color_slots']:
            meaning = slot['meaning']
            if language() == 'en':
                meaning = PALETTE_EN.get(meaning, meaning)
            label(self, f"{slot['layer']}    ·    {meaning}", color=ACCENT).pack(anchor='w', pady=(6, 3))
            row = tk.Frame(self, bg=PANEL)
            row.pack(fill='x')
            for i in range(slot['from'], slot['to']):
                cell = tk.Frame(row, bg=PANEL)
                cell.pack(side='left', padx=(0, 5))
                var = tk.StringVar(self)
                swatch = tk.Button(cell, bd=0, relief='flat', cursor='hand2', command=lambda n=i: self.choose(n))
                swatch.pack(fill='x')
                ttk.Entry(cell, textvariable=var, font=(FONT, -12), width=8).pack(pady=(2, 0))
                self.colors.append(var)
                self.swatches.append(swatch)
                var.trace_add('write', lambda *_, n=i: self.update_color(n))

        label(self, tr('Visible layers'), color=ACCENT).pack(anchor='w', pady=(12, 4))
        row = tk.Frame(self, bg=PANEL)
        row.pack(fill='x')
        self.layers = {}
        for name in self.catalog['layers']:
            var = tk.BooleanVar(self)
            self.layers[name] = var
            ttk.Checkbutton(row, text=name, variable=var).pack(side='left', padx=(0, 14))
        self.note = label(self, color=DANGER)
        self.note.pack(fill='x', pady=4)
        footer = tk.Frame(self, bg=PANEL)
        footer.pack(fill='x')
        button(footer, tr('Restore defaults'), self.reset).pack(side='left')
        button(footer, tr('Apply'), self.apply, True).pack(side='right')
        button(footer, tr('Cancel'), self.destroy).pack(side='right', padx=6)
        self.reset(data)
        self.bind('<Escape>', lambda _: self.destroy())
        self.grab_set()

    def reset(self, data=None):
        data = data or {}
        for var, value in zip(self.colors, data.get('colors', self.catalog['default_colors'])):
            var.set('#' + value.lstrip('#'))
        for name, var in self.layers.items():
            var.set(data.get('layers', {}).get(name, True))
        self.note.config(text='')

    def update_color(self, i):
        value = self.colors[i].get()
        valid = spec.HEX.fullmatch(value)
        color = '#' + value.lstrip('#') if valid else PANEL
        self.swatches[i].config(bg=color, activebackground=color, text='' if valid else '!', fg=DANGER)

    def choose(self, i):
        color = colorchooser.askcolor(self.swatches[i]['bg'], parent=self, title=tr('Planet color'))[1]
        if color:
            self.colors[i].set(color)

    def apply(self):
        colors = []
        for i, var in enumerate(self.colors):
            if not spec.HEX.fullmatch(var.get()):
                self.note.config(text=tr('Enter color {0} as #rrggbb.', i + 1))
                return
            colors.append('#' + var.get().lstrip('#'))
        layers = {name: var.get() for name, var in self.layers.items()}
        spec.check(dict(type=self.kind, colors=colors, layers=layers))
        self.commit(colors=colors, layers=layers)
        self.destroy()
