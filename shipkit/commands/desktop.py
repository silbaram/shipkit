"""Start the optional Tk window without the domain model depending on the UI."""
import sys

from studio import Design


def main():
    try:
        import tkinter as tk
        import studio_ui
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            raise RuntimeError(exc) from exc
    except (ImportError, RuntimeError) as exc:
        print(f'생성 화면을 열 수 없습니다. Tkinter와 화면 연결을 확인하세요.\n{exc}\n'
              '같은 기본 설정으로 한 척 만들기\npython shipkit.py ' + ' '.join(Design().args()), file=sys.stderr)
        return 1
    try:
        app = studio_ui.Studio(root)
        # Finish mapping the parent before centering the optional first-use window.
        root.update_idletasks()
        root.after_idle(app.first_run)
    except (ValueError, OSError, SystemExit) as exc:
        root.destroy()
        print(f'함종 레시피를 확인하세요.\n{exc}', file=sys.stderr)
        return 1
    root.mainloop()
    return 0
