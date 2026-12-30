"""Shared theme, controls and localized display text."""
import sys
import tkinter as tk
from tkinter import ttk

from studio import FACTION_TEXT, ROLE_TEXT, VARIANT_TEXT

from studio_i18n import Labels, tr

BG, PANEL, FIELD = '#0c121c', '#141e2b', '#202e40'
LINE, MUTED, WHITE = '#2c4054', '#a6b9cf', '#eff5fc'
ACCENT, WARN, DANGER = '#62e1ce', '#ffd285', '#ff9998'
VIEWS = Labels({'persp': 'Oblique', 'top': 'Top', 'side': 'Side', 'bottom': 'Bottom'})
PARTS = Labels({None: 'Auto', 'arm_canted_short': 'Short angled arm', 'arm_canted': 'Angled arm',
         'arm_canted_long': 'Long angled arm', 'drill_head': 'Standard drill', 'drill_long': 'Long drill'})
FONT = 'Malgun Gothic' if sys.platform == 'win32' else 'sans-serif'


def label(parent, text='', size=13, color=WHITE, bold=False, **kw):
    return tk.Label(parent, text=text, anchor='w', bd=0, padx=0, pady=0, bg=parent['bg'],
                    fg=color, font=(FONT, -size, 'bold' if bold else 'normal'), **kw)


def button(parent, text, cmd, primary=False):
    return tk.Button(parent, text=text, command=cmd, relief='flat', overrelief='flat', bd=0,
                     padx=12, pady=7, font=(FONT, -15 if primary else -13, 'bold'),
                     bg=ACCENT if primary else FIELD, fg=BG if primary else WHITE,
                     activebackground='#93f7e6' if primary else LINE, activeforeground=BG if primary else WHITE,
                     disabledforeground='#50657a', highlightthickness=1, highlightcolor=ACCENT,
                     highlightbackground=parent['bg'], cursor='hand2')


def title(design):
    return '  ·  '.join((FACTION_TEXT[design.look][0], ROLE_TEXT.get(design.role, (design.role,))[0],
                        VARIANT_TEXT.get(design.variant, (design.variant,))[0]))


def ship_id(ship):
    # Some Corsair hulls deliberately have no painted number.
    number = (ship.spec.get('marks') or {}).get('number')
    return tr('Hull {0}', number) if number else ship.model.stem


def selected_part(ship):
    if ship.design.part:
        return PARTS[ship.design.part]
    if not ship.design.variant:
        for item in ship.spec['parts']:
            if item['use'] in PARTS:
                return PARTS[item['use']] + tr(' (auto)')
    return ''


def describe(design):
    return tr('Seed {0}    /    ', design.seed) + (tr('High') if design.profile == 'hi' else tr('Game')) + (
        '    /    ' + PARTS[design.part] if design.part else '') + (
        tr('    /    Wear') if design.wear else '') + (tr('    /    Embedded textures') if design.embed else '')


def apply_style(root):
    style = ttk.Style(root)
    style.theme_use('clam')
    style.configure('Vertical.TScrollbar', background=LINE, troughcolor=PANEL,
                    arrowcolor=ACCENT, bordercolor=PANEL, lightcolor=LINE, darkcolor=LINE)
    style.configure('.', font=(FONT, -14), background=PANEL, foreground=WHITE,
                    selectbackground=LINE, selectforeground=WHITE)
    for name in ('TCombobox', 'TEntry'):
        style.configure(name, fieldbackground=FIELD, foreground=WHITE, arrowcolor=ACCENT,
                        insertcolor=WHITE, bordercolor=LINE, lightcolor=FIELD, darkcolor=FIELD,
                        background=FIELD, padding=(9, 6), arrowsize=16)
        style.map(name, fieldbackground=[('disabled', PANEL), ('readonly', FIELD)],
                  foreground=[('disabled', MUTED), ('readonly', WHITE)],
                  bordercolor=[('focus', ACCENT)], background=[('active', LINE)],
                  selectbackground=[('readonly', FIELD)], selectforeground=[('readonly', WHITE)])
    for name, val in (('background', FIELD), ('foreground', WHITE), ('selectBackground', ACCENT),
                      ('selectForeground', BG), ('font', (FONT, -14))):
        root.option_add('*TCombobox*Listbox.' + name, val)
    style.configure('TCheckbutton', background=PANEL, foreground=WHITE,
                    indicatorbackground=FIELD, indicatorforeground=ACCENT, font=(FONT, -13))
    style.map('TCheckbutton', background=[('active', PANEL)], foreground=[('disabled', MUTED)],
              indicatorbackground=[('selected', ACCENT), ('active', LINE)], indicatorforeground=[('selected', BG)])
    style.configure('Horizontal.TProgressbar', troughcolor=FIELD, background=ACCENT, borderwidth=0,
                    lightcolor=ACCENT, darkcolor=ACCENT, thickness=3)
