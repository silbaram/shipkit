"""First steps and per-task setup checks, available on demand from the Studio header."""
import os
from queue import Empty, SimpleQueue
from threading import Event, Thread
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

import studio_start
from tool_checks import TASKS, Check
from .widgets import ACCENT, BG, FIELD, FONT, LINE, MUTED, PANEL, WARN, WHITE, button, label

from studio_i18n import tr


STARTS = (
    ('model', 'build', 'Build a 3D ship', 'Choose a class and seed, then click Build ship.', 'Open 3D'),
    ('convert', 'ships', 'Convert a GLB to 2D', 'Choose a ship to create a top or oblique sheet.', 'Choose GLB…'),
    ('planet', 'planet', 'Create a planet', 'Choose a type and seed for a sheet or live backdrop.', 'Open planets'),
)


def _icon(row, page):
    canvas = tk.Canvas(row, bg=PANEL, width=54, height=54, highlightthickness=0)
    canvas.pack(side='left', padx=(0, 16))
    if page == 'model':
        canvas.create_polygon(27, 4, 46, 43, 27, 35, 8, 43, fill=FIELD, outline=ACCENT, width=2)
        canvas.create_line(27, 8, 27, 34, fill=ACCENT)
        canvas.create_line(20, 44, 27, 49, 34, 44, fill='#78a8ec', width=2)
    elif page == 'convert':
        for y, pattern in enumerate(('00100', '01110', '01110', '11111', '10001')):
            for x, block in enumerate(pattern):
                color = (ACCENT if x == 2 else '#78a8ec') if block == '1' else FIELD
                canvas.create_rectangle(6+x*9, 6+y*9, 13+x*9, 13+y*9, fill=color, outline='')
    else:
        canvas.create_oval(10, 10, 44, 44, outline=ACCENT, fill=FIELD, width=2)
        canvas.create_line(11, 27, 0, 39, 6, 43, 49, 21, 51, 12, 40, 15,
                           smooth=True, width=2, fill='#78a8ec')
        canvas.create_oval(21, 16, 26, 21, fill=ACCENT, outline='')


class Welcome(tk.Toplevel):
    def __init__(self, parent, folder, begin, check=None, retry=None, *, change_language=None, language_label=None):
        super().__init__(parent, bg=BG, padx=22, pady=18)
        self.withdraw()
        self.title(tr('Shipkit Studio  ·  Start and check tools'))
        self.transient(parent)
        self.resizable(False, False)
        self.folder, self.begin = folder, begin
        self.check, self.retry = check, retry
        self.selected = check or 'build'
        self.initial_show = studio_start.preference(folder) is True
        self.show_again = tk.BooleanVar(self, self.initial_show)
        self.timer = self.stopped = None
        self.bind('<Destroy>', self._destroyed)
        self.protocol('WM_DELETE_WINDOW', self.close)
        self.bind('<Escape>', lambda _: self.close())
        top = tk.Frame(self, bg=BG)
        top.pack(fill='x', pady=(0, 16))
        label(top, 'Shipkit', 21, bold=True).pack(side='left')
        label(top, ' Studio', 21, ACCENT).pack(side='left')
        if change_language:
            self.language_btn = button(top, language_label, lambda: change_language(self))
            self.language_btn.config(fg=ACCENT)
            self.language_btn.pack(side='left', padx=14)
        self.tabs = {}
        for key, name in (('tools', tr('Check tools')), ('start', tr('Get started'))):
            tab = button(top, name, lambda k=key: self.page(k))
            tab.pack(side='right', padx=(6, 0))
            self.tabs[key] = tab
        body = tk.Frame(self, bg=BG, width=650, height=336)
        body.pack()
        body.pack_propagate(False)
        self.home = tk.Frame(body, bg=BG)
        self.tools = tk.Frame(body, bg=BG)
        self._home()
        self._tools()
        footer = tk.Frame(self, bg=BG)
        footer.pack(fill='x', pady=(14, 0))
        self.toggle = ttk.Checkbutton(footer, variable=self.show_again, text=tr('Show this guide on startup'))
        self.toggle.pack(side='left')
        label(footer, tr('F2 to reopen'), 12, MUTED).pack(side='left', padx=14)
        button(footer, tr('Close'), self.close).pack(side='right')
        self.retry_btn = button(footer, tr('Retry'), self.repeat, True)
        self.refresh()
        self.page('tools' if check else 'start')
        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - self.winfo_reqwidth()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - self.winfo_reqheight()) // 2
        self.geometry(f'+{x}+{y}')
        self.deiconify()
        self.grab_set()

    def _home(self):
        self.links, self.indicators = {}, {}
        label(self.home, tr('What would you like to make?'), 18, bold=True).pack(anchor='w', pady=(0, 6))
        for page, task, title, description, action in STARTS:
            row = tk.Frame(self.home, bg=PANEL, padx=16, pady=12)
            row.pack(fill='x', pady=(7, 0))
            _icon(row, page)
            btn = button(row, tr(action), lambda p=page: self.open(p))
            btn.config(width=12, padx=4, fg=ACCENT)
            btn.pack(side='right')
            self.links[page] = btn
            content = tk.Frame(row, bg=PANEL)
            content.pack(side='left', fill='x', expand=True)
            label(content, tr(title), 16, bold=True).pack(anchor='w')
            label(content, tr(description), 13, MUTED).pack(anchor='w', pady=(3, 2))
            status = button(content, '', lambda k=task: self.page('tools', k))
            status.config(padx=0, pady=0, bg=PANEL, anchor='w')
            status.pack(anchor='w')
            self.indicators[task] = status

    def _tools(self):
        side = tk.Frame(self.tools, bg=BG)
        side.pack(side='left', fill='y', padx=(0, 12))
        self.tasks = {}
        for key in ('build', 'ships', 'planet', 'stack', 'images', 'studio'):
            item = button(side, tr(TASKS[key][0]), lambda k=key: self.page('tools', k))
            item.config(anchor='w', width=21)
            item.pack(fill='x', pady=(0, 4))
            self.tasks[key] = item
        self.recheck = button(side, tr('Check again'), self.refresh)
        self.recheck.pack(side='bottom', fill='x')
        panel = tk.Frame(self.tools, bg=PANEL, padx=14, pady=12)
        panel.pack(fill='both', expand=True)
        self.heading = label(panel, size=16, bold=True)
        self.heading.pack(anchor='w')
        actions = tk.Frame(panel, bg=PANEL)
        actions.pack(side='bottom', fill='x')
        self.copy_btn = button(actions, tr('Copy steps'), self.copy)
        self.copy_btn.pack(side='right')
        self.engine_btn = button(actions, tr('Choose Godot…'), self.choose_engine)
        self.info = ScrolledText(panel, bg=PANEL, fg=WHITE, selectbackground=LINE, relief='flat',
                                 font=(FONT, -13), padx=0, wrap='word', width=1, height=1)
        self.info.pack(fill='both', expand=True, pady=10)

    def page(self, key, task=None):
        if task:
            self.selected = task
        for name, tab in self.tabs.items():
            tab.config(bg=ACCENT if key == name else FIELD, fg=BG if key == name else WHITE)
        self.home.pack_forget()
        self.tools.pack_forget()
        (self.home if key == 'start' else self.tools).pack(fill='both', expand=True)
        self.retry_btn.pack_forget()
        if self.retry and key == 'tools' and self.selected == self.check:
            self.retry_btn.pack(side='right', padx=8)
        self.render()
        if key == 'tools':
            self.tasks[self.selected].focus_set()
        else:
            page = next((p for p, task, *_ in STARTS if task == self.selected), 'model')
            self.links[page].focus_set()

    def choose_engine(self):
        path = filedialog.askopenfilename(parent=self, title=tr('Select a Godot 4 executable for this session'))
        if path:
            self.refresh(path)

    def refresh(self, candidate=None):
        if self.timer is not None:
            return
        self.candidate = candidate
        self.results = {'Tkinter': Check('Tkinter', str(tk.TkVersion))}
        self.queue, self.stopped = SimpleQueue(), Event()
        self.recheck.config(state='disabled', text=tr('Checking…'))
        self.engine_btn.config(state='disabled')
        self.worker = Thread(target=studio_start.scan, args=(self.queue, self.stopped, self.selected, candidate),
                             daemon=True)
        self.worker.start()
        self.render()
        self.poll()

    def poll(self):
        running = self.worker.is_alive()
        changed = False
        while True:
            try:
                result = self.queue.get_nowait()
            except Empty:
                break
            if result.tool == 'Godot' and self.candidate and not result.problem:
                # Only a verified Godot 4 can replace this process's environment override.
                os.environ['GODOT'] = self.candidate
            self.results[result.tool] = result
            changed = True
        if changed:
            self.render()
        self.timer = self.after(70, self.poll) if running else None
        if not running:
            self.recheck.config(state='normal', text=tr('Check again'))
            self.engine_btn.config(state='normal')

    def render(self):
        statuses = {key: studio_start.status(key, self.results) for key in self.tasks}
        for task, item in self.tasks.items():
            missing = statuses[task]
            state, color = (tr('Checking…'), MUTED) if missing is None else (
                (tr('Needs attention'), WARN) if missing else (tr('Ready'), ACCENT))
            item.config(fg=color, bg=LINE if task == self.selected else FIELD,
                        text=('…' if missing is None else '!' if missing else '✓') + '   ' + tr(TASKS[task][0]))
            if task == self.selected:
                self.heading.config(text=f'{tr(TASKS[task][0])}  ·  {state}', fg=color)
            if task in self.indicators:
                tools = ', '.join(missing) + tr(' setup') if missing else tr('Check tools')
                self.indicators[task].config(text=f'{state}  ·  {tools}  ›', fg=color)
        # Mark one ready route without stealing focus when a background check finishes.
        first = next((page for page, task, *_ in STARTS if statuses[task] == []), None)
        for page, link in self.links.items():
            primary = page == first
            link.config(bg=ACCENT if primary else FIELD, fg=BG if primary else WHITE,
                        activebackground='#93f7e6' if primary else LINE,
                        activeforeground=BG if primary else WHITE)
        selected = statuses[self.selected]
        report = studio_start.report(self.selected, self.results)
        if 'Godot' in TASKS[self.selected][1]:
            self.engine_btn.pack(side='left')
            if self.candidate and 'Godot' in self.results and not self.results['Godot'].problem:
                report += tr('\n\nStudio will use this Godot 4 executable until you exit.')
        else:
            self.engine_btn.pack_forget()
        if self.retry and self.selected == self.check:
            self.retry_btn.config(state='normal' if selected == [] else 'disabled')
            if selected:
                report = tr('Set up the tools below and click Check again. Your inputs will be kept.\n\n') + report
        if self.info.get('1.0', 'end-1c') != report:
            self.copy_btn.config(text=tr('Copy steps'))
            self.info.config(state='normal')
            self.info.delete('1.0', 'end')
            self.info.insert('1.0', report)
            self.info.config(state='disabled')

    def copy(self):
        self.master.clipboard_clear()
        self.master.clipboard_append(self.info.get('1.0', 'end-1c'))
        self.copy_btn.config(text=tr('Copied'))

    def _destroyed(self, event):
        if event.widget is self:
            if self.stopped:
                self.stopped.set()
            if self.timer is not None:
                self.after_cancel(self.timer)

    def close(self):
        try:
            studio_start.remember(self.folder, self.show_again.get())
        except OSError as exc:
            messagebox.showwarning(tr('Startup guide'), tr('Cannot save startup preferences.\n{0}', exc), parent=self)
        self.destroy()

    def open(self, page):
        self.close()
        self.begin(page)

    def repeat(self):
        if self.selected != self.check or studio_start.status(self.check, self.results) != []:
            return
        self.close()
        self.retry()
