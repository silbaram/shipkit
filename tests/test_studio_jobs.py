"""Run real Studio process trees without requiring Blender, Godot or a display."""
from pathlib import Path
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'shipkit'))
from studio_jobs import Worker


# Each grandchild holds a file lock for its lifetime. This also works when the
# interpreter is hidden behind a Windows virtual-environment launcher.
SCRIPT = """
from pathlib import Path
import subprocess, sys, time
path = Path(sys.argv[1])
if len(sys.argv) == 2:
    subprocess.run([sys.executable, __file__, path, 'renderer'], check=True)
else:
    with path.open('r+b') as stream:
        if sys.platform == 'win32':
            import msvcrt
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        print('[studio] 렌더 중', flush=True)
        time.sleep(25)
"""


def locked(path):
    with path.open('r+b') as stream:
        try:
            if sys.platform == 'win32':
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return True
    return False


class StudioJobs(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.script = self.folder / '작업.py'
        self.script.write_text(SCRIPT, encoding='utf8')

    def wait_for(self, predicate):
        deadline = time.monotonic() + 10
        while not predicate():
            self.assertLess(time.monotonic(), deadline)
            time.sleep(.02)

    def start(self, name):
        path = self.folder / name
        path.write_bytes(b'0')
        job = Worker()
        job.launch([self.script, path], self.folder / 'run.log', '준비 중')
        self.addCleanup(self.stop, job)
        return job, path

    def stop(self, job):
        if job.poll() is None:
            job.cancel()
            self.wait_for(lambda: job.poll() is not None)

    def test_cancel_only_this_tree_and_keep_diagnostics(self):
        one, first = self.start('one')
        two, second = self.start('two')
        self.wait_for(lambda: locked(first) and locked(second))
        self.wait_for(lambda: one.poll() is None and one.phase == '렌더 중')
        self.assertNotEqual(one.log, two.log)
        self.stop(one)
        self.wait_for(lambda: not locked(first))
        one.cancel()
        self.assertTrue(locked(second))
        self.assertIsNone(two.poll())
        self.assertIn('렌더 중', one.log.read_text('utf8'))
        with self.assertRaises(RuntimeError):
            one.result()

    def test_cancel_during_interpreter_startup(self):
        job, path = self.start('early')
        job.cancel()
        self.wait_for(lambda: job.poll() is not None)
        self.assertTrue(job.cancelled)
        self.assertFalse(locked(path))

    def test_late_cancel_discards_even_a_zero_exit(self):
        self.script.write_text("print('finished')", encoding='utf8')
        job, _ = self.start('pending')
        self.assertEqual(job.process.wait(timeout=10), 0)
        job.cancel()
        self.assertEqual(job.poll(), 0)
        with self.assertRaises(RuntimeError):
            job.result()
