"""Short, copyable distribution guidance available from every Studio page."""
import tkinter as tk

from credits import SHIP_CREDIT
from .widgets import ACCENT, MUTED, PANEL, button, label

from studio_i18n import tr


def show(parent):
    window = tk.Toplevel(parent, bg=PANEL)
    window.title(tr('Shipkit  ·  Licenses and game distribution'))
    window.transient(parent)
    window.resizable(False, False)
    panel = tk.Frame(window, bg=PANEL)
    panel.pack(padx=24, pady=20)
    label(panel, tr('Using assets in a game'), 18, bold=True).pack(anchor='w')
    for heading, detail in (
        (tr('Shipkit ships  ·  CC BY 3.0'),
         tr('Commercial use is allowed. When distributing ships, sheets or slices, credit the source, link to the license and describe your changes.')),
        (tr('Planets, backdrops and game code'),
         tr('Keep the MIT notice and included third-party licenses. External models and textures retain their original terms.')),
        (tr('Before release'),
         tr('Include CREDITS.txt from the output folder in your credits or documentation. Check that the notices remain readable after exporting from Godot.')),
    ):
        label(panel, heading, 14, ACCENT, True).pack(anchor='w', pady=(14, 4))
        label(panel, detail, 13, wraplength=476, justify='left').pack(anchor='w')
    label(panel, tr('This credit applies only to Shipkit ships.'), 12, MUTED).pack(anchor='w', pady=(16, 4))
    label(panel, SHIP_CREDIT, 12, wraplength=476, justify='left').pack(anchor='w')
    actions = tk.Frame(panel, bg=PANEL)
    actions.pack(fill='x', pady=(16, 0))

    def copy():
        parent.clipboard_clear()
        parent.clipboard_append(SHIP_CREDIT)
        copy_btn.config(text=tr('Ship credit copied'))

    copy_btn = button(actions, tr('Copy ship credit'), copy, True)
    copy_btn.pack(side='left')
    button(actions, tr('Close'), window.destroy).pack(side='right')
    window.bind('<Escape>', lambda _: window.destroy())
    window.grab_set()
    copy_btn.focus_set()
