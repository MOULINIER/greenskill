"""Measure child commands. Keep the standalone skill's copy in sync."""

from __future__ import annotations

import base64
import ctypes
import json
import os
import signal
import statistics
import subprocess
import sys
import time
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


MIB = 1024**2
MEMORY_METRIC = "peak_commit_mb" if os.name == "nt" else "peak_rss_mb"
Command = str | list[str]


@dataclass(frozen=True)
class ProcessSample:
    wall_ms: float
    cpu_ms: float
    peak_mb: float
    stdout: bytes


def median_iqr(values: Sequence[float]) -> tuple[float, float]:
    quartiles = statistics.quantiles(values, n=4, method="inclusive") if len(values) > 1 else None
    return statistics.median(values), quartiles[2] - quartiles[0] if quartiles else 0.0


if os.name == "nt":
    CREATE_SUSPENDED = 0x00000004
    JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
    JOB_OBJECT_BASIC_ACCOUNTING = 1
    JOB_OBJECT_EXTENDED_LIMIT = 9
    TH32CS_SNAPTHREAD = 0x00000004
    THREAD_SUSPEND_RESUME = 0x0002
    INVALID_HANDLE = ctypes.c_void_p(-1).value

    class BasicAccounting(ctypes.Structure):
        _fields_ = [
            ("TotalUserTime", ctypes.c_int64),
            ("TotalKernelTime", ctypes.c_int64),
            ("ThisPeriodTotalUserTime", ctypes.c_int64),
            ("ThisPeriodTotalKernelTime", ctypes.c_int64),
            ("TotalPageFaultCount", wintypes.DWORD),
            ("TotalProcesses", wintypes.DWORD),
            ("ActiveProcesses", wintypes.DWORD),
            ("TotalTerminatedProcesses", wintypes.DWORD),
        ]

    class BasicLimit(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_int64),
            ("PerJobUserTimeLimit", ctypes.c_int64),
            ("LimitFlags", wintypes.DWORD),
            ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t),
            ("ActiveProcessLimit", wintypes.DWORD),
            ("Affinity", ctypes.c_size_t),
            ("PriorityClass", wintypes.DWORD),
            ("SchedulingClass", wintypes.DWORD),
        ]

    class ExtendedLimit(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", BasicLimit),
            ("IoInfo", ctypes.c_uint64 * 6),
            ("ProcessMemoryLimit", ctypes.c_size_t),
            ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t),
            ("PeakJobMemoryUsed", ctypes.c_size_t),
        ]

    class ThreadEntry(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD),
            ("cntUsage", wintypes.DWORD),
            ("th32ThreadID", wintypes.DWORD),
            ("th32OwnerProcessID", wintypes.DWORD),
            ("tpBasePri", wintypes.LONG),
            ("tpDeltaPri", wintypes.LONG),
            ("dwFlags", wintypes.DWORD),
        ]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    def bind(name: str, restype: type, *args: type):
        func = getattr(kernel32, name)
        func.restype = restype
        func.argtypes = args
        return func

    create_job = bind("CreateJobObjectW", wintypes.HANDLE, ctypes.c_void_p, wintypes.LPCWSTR)
    assign_job = bind("AssignProcessToJobObject", wintypes.BOOL, wintypes.HANDLE, wintypes.HANDLE)
    configure_job = bind(
        "SetInformationJobObject", wintypes.BOOL, wintypes.HANDLE, ctypes.c_int,
        ctypes.c_void_p, wintypes.DWORD,
    )
    query_job = bind(
        "QueryInformationJobObject", wintypes.BOOL, wintypes.HANDLE, ctypes.c_int,
        ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
    )
    close_handle = bind("CloseHandle", wintypes.BOOL, wintypes.HANDLE)
    snapshot_threads = bind("CreateToolhelp32Snapshot", wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD)
    first_thread = bind("Thread32First", wintypes.BOOL, wintypes.HANDLE, ctypes.POINTER(ThreadEntry))
    next_thread = bind("Thread32Next", wintypes.BOOL, wintypes.HANDLE, ctypes.POINTER(ThreadEntry))
    open_thread = bind("OpenThread", wintypes.HANDLE, wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    resume_thread = bind("ResumeThread", wintypes.DWORD, wintypes.HANDLE)

    def suspended_thread(pid: int) -> int:
        # Popen closes the primary thread handle, so reopen it through Tool Help.
        snapshot = snapshot_threads(TH32CS_SNAPTHREAD, 0)
        if snapshot == INVALID_HANDLE:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            entry = ThreadEntry(dwSize=ctypes.sizeof(ThreadEntry))
            found = first_thread(snapshot, ctypes.byref(entry))
            while found:
                if entry.th32OwnerProcessID == pid:
                    thread = open_thread(THREAD_SUSPEND_RESUME, False, entry.th32ThreadID)
                    if not thread:
                        raise ctypes.WinError(ctypes.get_last_error())
                    return thread
                entry.dwSize = ctypes.sizeof(ThreadEntry)
                found = next_thread(snapshot, ctypes.byref(entry))
            raise OSError(f"Could not locate suspended thread for PID {pid}")
        finally:
            close_handle(snapshot)

    def windows_sample(command: Command, cwd: Path, timeout: float, wait_for_tree: bool) -> ProcessSample:
        job = create_job(None, None)
        if not job:
            raise ctypes.WinError(ctypes.get_last_error())
        process = None
        assigned = False
        try:
            limits = ExtendedLimit()
            limits.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if not configure_job(job, JOB_OBJECT_EXTENDED_LIMIT, ctypes.byref(limits), ctypes.sizeof(limits)):
                raise ctypes.WinError(ctypes.get_last_error())
            start = time.perf_counter()
            process = subprocess.Popen(
                command, cwd=cwd, shell=isinstance(command, str), stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=CREATE_SUSPENDED,
            )
            spawn_s = time.perf_counter() - start
            if not assign_job(job, int(process._handle)):
                error = ctypes.WinError(ctypes.get_last_error())
                raise OSError(f"Could not assign PID {process.pid} to benchmark Job Object: {error}")
            assigned = True
            thread = suspended_thread(process.pid)
            try:
                start = time.perf_counter()
                if resume_thread(thread) == 0xFFFFFFFF:
                    raise ctypes.WinError(ctypes.get_last_error())
            finally:
                close_handle(thread)

            stdout, stderr = process.communicate(timeout=timeout)
            accounting = BasicAccounting()
            while True:
                if not query_job(job, JOB_OBJECT_BASIC_ACCOUNTING, ctypes.byref(accounting), ctypes.sizeof(accounting), None):
                    raise ctypes.WinError(ctypes.get_last_error())
                if accounting.ActiveProcesses == 0 or not wait_for_tree:
                    break
                if time.perf_counter() - start >= timeout:
                    raise subprocess.TimeoutExpired(command, timeout)
                time.sleep(0.001)
            wall_ms = (spawn_s + time.perf_counter() - start) * 1000
            checked_output(process.returncode, stderr)
            if not query_job(job, JOB_OBJECT_EXTENDED_LIMIT, ctypes.byref(limits), ctypes.sizeof(limits), None):
                raise ctypes.WinError(ctypes.get_last_error())
            cpu_ms = (accounting.TotalUserTime + accounting.TotalKernelTime) / 10_000
            return ProcessSample(wall_ms, cpu_ms, limits.PeakProcessMemoryUsed / MIB, stdout)
        finally:
            close_handle(job)
            if process is not None:
                if not assigned and process.poll() is None:
                    process.kill()
                # Job closure terminates any remaining children before joining pipe readers.
                process.communicate()


def checked_output(returncode: int, stderr: bytes) -> None:
    if returncode:
        detail = stderr.decode("utf-8", errors="replace").strip()[-1500:]
        raise RuntimeError(f"Process exited {returncode}" + (f": {detail}" if detail else ""))


def posix_worker() -> None:
    import resource

    command, cwd, timeout = json.load(sys.stdin)
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    start = time.perf_counter_ns()
    process = subprocess.Popen(
        command, cwd=cwd, shell=isinstance(command, str), stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True,
    )
    try:
        stdout, stderr = process.communicate(timeout=timeout)
    finally:
        # The group may outlive its leader or keep the capture pipes open.
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()
    wall_ms = (time.perf_counter_ns() - start) / 1e6
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu_ms = ((after.ru_utime - before.ru_utime) + (after.ru_stime - before.ru_stime)) * 1000
    rss_mb = after.ru_maxrss / (MIB if sys.platform == "darwin" else 1024)
    checked_output(process.returncode, stderr)
    json.dump([wall_ms, cpu_ms, rss_mb, base64.b64encode(stdout).decode("ascii")], sys.stdout)


def measure_process(command: Command, cwd: Path, timeout: float, *, wait_for_tree: bool = True) -> ProcessSample:
    """Run a command once, isolating CPU accounting and peak memory per sample."""
    if os.name == "nt":
        return windows_sample(command, cwd, timeout, wait_for_tree)
    # RUSAGE_CHILDREN.ru_maxrss is a lifetime high-water mark. Use a fresh
    # worker per command so earlier samples and builds cannot affect it.
    result = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--_posix-worker"],
        input=json.dumps([command, str(cwd), timeout]), text=True, encoding="utf-8",
        errors="replace", capture_output=True,
    )
    checked_output(result.returncode, result.stderr.encode("utf-8"))
    wall_ms, cpu_ms, peak_mb, stdout = json.loads(result.stdout)
    return ProcessSample(wall_ms, cpu_ms, peak_mb, base64.b64decode(stdout))


if __name__ == "__main__" and sys.argv[1:] == ["--_posix-worker"]:
    try:
        posix_worker()
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
        sys.exit(str(exc))
