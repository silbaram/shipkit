"""Recent work picker and progress for exporting the last successful result."""
import tkinter as tk
from tkinter import filedialog, font, messagebox, ttk

from .widgets import ACCENT, BG, FIELD, FONT, LINE, MUTED, PANEL, WHITE, button, label

from studio_i18n import tr


class ResultPicker(tk.Toplevel):
    def __init__(self, root, entries, restore, *, action=None):
        super().__init__(root, bg=PANEL, padx=20, pady=18)
        self.title(tr('Shipkit Studio  ·  Recent'))
        self.transient(root)
        self.resizable(False, False)
        self.entries, self.restore = entries, restore
        label(self, action or tr('Recent'), 18, bold=True).pack(anchor='w')
        hint = (tr('Choose an asset. To place a sliced ship, select ships.json in the exported folder.')
                if action else tr('Opening a result replaces the inputs on its tab. For moved files, select the result in its new location.'))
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
        face = font.Font(root=self, font=style.lookup('Recent.Treeview', 'font'))
        longest = max((face.measure(entry.label) for entry in entries), default=0)
        kind_width = max(160, min(260, longest + 16))
        for key, title, width in [('kind', tr('Task'), kind_width), ('name', tr('Name'), 160),
                                  ('input', tr('Seed or source GLB'), 205), ('folder', tr('Result folder'), 195)]:
            self.tree.heading(key, text=title, anchor='w')
            self.tree.column(key, width=width, stretch=False)
        scroll = ttk.Scrollbar(box, command=self.tree.yview)
        scroll.pack(side='right', fill='y')
        self.tree.config(yscrollcommand=scroll.set)
        self.tree.pack(fill='x')
        for i, entry in enumerate(entries):
            value = entry.source.name if entry.source else tr('Missing') if entry.kind == 'ships' else entry.seed
            self.tree.insert('', 'end', iid=str(i), values=(entry.label, entry.name, value, entry.folder.name))
        self.detail = label(self, color=ACCENT, justify='left', wraplength=720)
        self.detail.pack(fill='x', pady=9)
        self.tree.bind('<<TreeviewSelect>>', self.describe)
        self.tree.bind('<Double-Button-1>', lambda _: self.open())
        self.tree.bind('<Return>', lambda _: self.open())
        label(self, tr('Save settings records the inputs in JSON. Open folder shows your work files.\nExport game pack copies the last saved result into a new folder without history or logs.'),
              12, MUTED, justify='left').pack(anchor='w', pady=(2, 12))
        bar = tk.Frame(self, bg=PANEL)
        bar.pack(fill='x')
        button(bar, tr('Open other file'), self.choose).pack(side='left')
        locate = button(bar, tr('Locate moved result'), lambda: self.choose(self.selected()))
        locate.pack(side='left', padx=6)
        launch = button(bar, action or tr('Open selected result'), self.open, True)
        launch.pack(side='right')
        button(bar, tr('Close'), self.destroy).pack(side='right', padx=6)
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
        text = tr('No saved results yet. Open an existing JSON result or scene file.')
        if item:
            text = tr('Result   {0}', item.path)
            if item.source:
                text += tr('\nSource   {0}', item.source)
        self.detail.config(text=text)

    def choose(self, previous=None):
        path = filedialog.askopenfilename(parent=self, title=tr('Choose a JSON result or Godot scene'),
                                          filetypes=[(tr('Shipkit results'), '*.json *.tscn')])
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
            messagebox.showerror(tr('Open result'), tr('{0}\n\nIf the folder moved, use Locate moved result.', exc), parent=self)
        finally:
            if self.winfo_exists():
                self.grab_set()


def export_game(panel):
    """Use the same cancellation, retry and navigation controls as a render."""
    if panel.job or panel.closing or not panel.item:
        return
    from studio_delivery import GameExport
    item = panel.item
    path = filedialog.askdirectory(parent=panel, title=tr('{0} game pack  ·  Save to a new folder and keep existing files', item.name))
    if not path:
        return
    try:
        panel.job = GameExport(item, path, panel.library.path.parent / 'exports')
    except (OSError, ValueError) as exc:
        panel.feedback.recover(panel.export, exc=exc)
        return
    panel.busy(True)
    panel.feedback.running(tr('Task'))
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
        panel.feedback.complete(tr('Game pack exported'), job)
        if messagebox.askyesno(tr('Export game pack'), tr('{0}\n\nInclude CREDITS.txt when distributing. Open the new folder?', folder), parent=panel):
            panel.open_path(folder)
    finally:
        job.temp.cleanup()
