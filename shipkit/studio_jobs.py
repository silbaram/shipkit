"""Background Python jobs shared by Studio's 3D and pixel tools. No Tk or rendering imports."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

from studio_i18n import language, tr


class Worker:
    """Keep each job's process tree, phase and diagnostic file together."""

    def launch(self, args, log, phase):
        self.log = log
        self.cancelled = False
        self.started = time.monotonic()
        self.phase = phase
        self.offset = 0
        self.group = None
        # Reopening a result can launch another render or export in the same folder.
        # Claim the log exclusively so a previous diagnostic or user file survives.
        index = 1
        while True:
            try:
                output = self.log.open('xb')
                break
            except FileExistsError:
                index += 1
                self.log = log.with_name(f'{log.stem}-{index}{log.suffix}')
        with output:
            if os.name == 'nt':
                from studio_winjob import WindowsJob
                self.group = WindowsJob()
                args = [Path(__file__).with_name('studio_winjob.py'), self.group.name, *args]
            try:
                self.process = subprocess.Popen(
                    [sys.executable, '-u', '-X', 'utf8', *args],
                    stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT,
                    env={**os.environ, 'PYTHONIOENCODING': 'utf-8', 'SHIPKIT_STUDIO': '1',
                         'SHIPKIT_STUDIO_LANG': language()},
                    start_new_session=os.name != 'nt',
                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            except BaseException:
                if self.group:
                    self.group.close()
                raise

    @property
    def elapsed(self):
        return int(time.monotonic() - self.started)

    def poll(self):
        code = self.process.poll()
        if self.group and code is not None:
            if not self.group.empty():
                self.group.stop()
                return None
            self.group.close()
        if not self.cancelled:
            self.read_phase()
        return code

    def read_phase(self):
        # A missing log must not strand a worker. Read complete lines only.
        try:
            with self.log.open('rb') as stream:
                stream.seek(self.offset)
                for line in stream:
                    if not line.endswith(b'\n'):
                        break
                    self.offset += len(line)
                    if line.startswith(b'[studio] '):
                        self.phase = line[9:].decode('utf8', errors='replace').strip()
                    elif line.startswith((b'[game] ', b'[hi] ')):
                        if b'] rendering ' in line:
                            self.phase = tr('Rendering preview')
                        elif b'] verifying ' in line:
                            self.phase = tr('Verifying GLB')
        except OSError:
            pass

    def cancel(self):
        # A completed process whose result hasn't been accepted by Tk can still be discarded.
        if self.cancelled:
            return
        self.cancelled = True
        self.phase = tr('Canceling')
        if self.group:
            # Close the registration window if the interpreter hasn't joined yet.
            if self.group.empty():
                self.group.close()
            else:
                self.group.stop()
        elif self.process.returncode is None:
            try:
                os.killpg(self.process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

    def result(self):
        if self.group and self.process.returncode is not None:
            self.group.close()
        if self.cancelled or self.process.returncode is None:
            raise RuntimeError(tr('The task did not finish.'))
        if self.process.returncode:
            with self.log.open('rb') as stream:
                stream.seek(max(0, self.log.stat().st_size - 16384))
                lines = stream.read().decode('utf8', errors='replace').splitlines()
            reason = next((s.strip() for s in reversed(lines)
                           if 'Error:' in s or 'FAIL' in s or 'error:' in s), '')
            if "No module named 'bpy'" in reason:
                reason = tr('bpy is required. Start Studio with the Python environment that has bpy installed.')
            if not reason:
                reason = next((s.strip() for s in reversed(lines) if s.strip()), tr('The build process exited.'))
            raise RuntimeError(tr('{0} failed ({1})\n{2}', self.phase, self.process.returncode, reason[:420]))
