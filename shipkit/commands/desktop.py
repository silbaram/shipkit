"""Start the optional Tk window without the domain model depending on the UI."""
import gc
import sys

import catalog
import studio_start
from studio import Design
from studio_i18n import set_language, tr


def main():
    while True:
        result = _session()
        if result is not None:
            return result
        # Finalize the old window's cyclic Tk variables on this thread before
        # the next welcome screen starts its diagnostic worker.
        gc.collect()


def _session():
    """A language change closes the Tk session and starts a fresh one."""
    try:
        import tkinter as tk
        import studio_ui
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            raise RuntimeError(exc) from exc
    except (ImportError, RuntimeError) as exc:
        set_language(studio_start.language(catalog.STUDIO_DIR))
        message = tr('Cannot open Studio. Check Tkinter and your display connection.\n{0}\n'
                     'To build a ship with the default settings, run\npython shipkit.py ', exc)
        print(message + ' '.join(Design().args()), file=sys.stderr)
        return 1
    try:
        app = studio_ui.Studio(root)
        # Finish mapping the parent before centering the optional first-use window.
        root.update_idletasks()
        root.after_idle(app.first_run)
    except (ValueError, OSError, SystemExit) as exc:
        root.destroy()
        print(tr('Check the ship class recipes.\n{0}', exc), file=sys.stderr)
        return 1
    root.mainloop()
    return None if app.restart else 0
