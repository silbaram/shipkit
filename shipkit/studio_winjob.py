"""Keep each Windows Studio worker and its renderer children in a private Job Object."""
import ctypes as ct
from ctypes import wintypes as wt
from pathlib import Path
import runpy
import sys
from uuid import uuid4
import weakref


kernel = ct.WinDLL('kernel32', use_last_error=True)


def api(name, returns, *types):
    fn = getattr(kernel, name)
    fn.restype, fn.argtypes = returns, types
    return fn


create = api('CreateJobObjectW', wt.HANDLE, wt.LPVOID, wt.LPCWSTR)
open_job = api('OpenJobObjectW', wt.HANDLE, wt.DWORD, wt.BOOL, wt.LPCWSTR)
assign = api('AssignProcessToJobObject', wt.BOOL, wt.HANDLE, wt.HANDLE)
configure = api('SetInformationJobObject', wt.BOOL, wt.HANDLE, ct.c_int, wt.LPVOID, wt.DWORD)
query = api('QueryInformationJobObject', wt.BOOL, wt.HANDLE, ct.c_int, wt.LPVOID, wt.DWORD, wt.LPVOID)
terminate = api('TerminateJobObject', wt.BOOL, wt.HANDLE, wt.UINT)
close = api('CloseHandle', wt.BOOL, wt.HANDLE)


class BasicLimits(ct.Structure):
    _fields_ = [('user_time', ct.c_int64), ('job_time', ct.c_int64), ('flags', wt.DWORD),
                ('min_ws', ct.c_size_t), ('max_ws', ct.c_size_t), ('processes', wt.DWORD),
                ('affinity', ct.c_size_t), ('priority', wt.DWORD), ('scheduling', wt.DWORD)]


class Limits(ct.Structure):
    _fields_ = [('basic', BasicLimits), ('io', ct.c_uint64 * 6), ('memory', ct.c_size_t * 4)]


class Accounting(ct.Structure):
    _fields_ = [('times', ct.c_int64 * 4), ('faults', wt.DWORD), ('total', wt.DWORD),
                ('active', wt.DWORD), ('terminated', wt.DWORD)]


class WindowsJob:
    def __init__(self):
        self.name = 'Shipkit-' + uuid4().hex
        self.handle = create(None, self.name)
        if not self.handle:
            raise ct.WinError(ct.get_last_error())
        self.close = weakref.finalize(self, close, self.handle)
        limits = Limits()
        limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not configure(self.handle, 9, ct.byref(limits), ct.sizeof(limits)):
            raise ct.WinError(ct.get_last_error())

    def stop(self):
        if self.close.alive and not terminate(self.handle, 1):
            raise ct.WinError(ct.get_last_error())

    def empty(self):
        if not self.close.alive:
            return True
        stats = Accounting()
        if not query(self.handle, 1, ct.byref(stats), ct.sizeof(stats), None):
            raise ct.WinError(ct.get_last_error())
        return stats.active == 0


if __name__ == '__main__':
    # A venv launcher may already have forked the real interpreter by the time
    # Popen returns. Join from that interpreter before loading the target script.
    handle = open_job(1, False, sys.argv[1])  # JOB_OBJECT_ASSIGN_PROCESS
    if not handle:
        raise ct.WinError(ct.get_last_error())
    try:
        if not assign(handle, wt.HANDLE(-1)):  # current process pseudo-handle
            raise ct.WinError(ct.get_last_error())
    finally:
        close(handle)
    sys.argv = sys.argv[2:]
    sys.path[0] = str(Path(sys.argv[0]).resolve().parent)
    runpy.run_path(sys.argv[0], run_name='__main__')
