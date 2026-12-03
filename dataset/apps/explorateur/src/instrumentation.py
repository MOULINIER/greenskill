import ctypes
import os
import sqlite3
import time
from threading import Lock


def peak_commit_mb():
    if os.name != "nt":
        return 0

    from ctypes import wintypes

    class ProcessMemoryCounters(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("page_faults", wintypes.DWORD),
            ("peak_working_set", ctypes.c_size_t),
            ("working_set", ctypes.c_size_t),
            ("peak_paged_pool", ctypes.c_size_t),
            ("paged_pool", ctypes.c_size_t),
            ("peak_nonpaged_pool", ctypes.c_size_t),
            ("nonpaged_pool", ctypes.c_size_t),
            ("commit", ctypes.c_size_t),
            ("peak_commit", ctypes.c_size_t),
        ]

    current_process = ctypes.WinDLL("kernel32").GetCurrentProcess
    current_process.restype = wintypes.HANDLE
    read_memory = ctypes.WinDLL("psapi").GetProcessMemoryInfo
    read_memory.argtypes = (
        wintypes.HANDLE, ctypes.POINTER(ProcessMemoryCounters), wintypes.DWORD,
    )
    read_memory.restype = wintypes.BOOL
    counters = ProcessMemoryCounters()
    counters.cb = ctypes.sizeof(counters)
    if not read_memory(current_process(), ctypes.byref(counters), counters.cb):
        raise ctypes.WinError()
    return round(counters.peak_commit / (1024 * 1024), 3)


class Metrics:
    def __init__(self):
        self.lock = Lock()
        self.reset()

    def reset(self):
        with self.lock:
            self.counts = dict.fromkeys(("requests", "bytes_in", "bytes_out", "sql_queries", "http_out"), 0)
            self.cpu_start = time.process_time()

    def add(self, name, count=1):
        with self.lock:
            self.counts[name] += count

    def response(self, bytes_in, bytes_out):
        with self.lock:
            self.counts["requests"] += 1
            self.counts["bytes_in"] += bytes_in
            self.counts["bytes_out"] += bytes_out

    def snapshot(self):
        with self.lock:
            return {
                **self.counts,
                "server_cpu_ms": round((time.process_time() - self.cpu_start) * 1000, 3),
                "peak_commit_mb": peak_commit_mb(),
            }


class MeasuredCursor(sqlite3.Cursor):
    def execute(self, sql, parameters=()):
        self.connection.metrics.add("sql_queries")
        return super().execute(sql, parameters)


class MeasuredConnection(sqlite3.Connection):
    def cursor(self):
        return super().cursor(factory=MeasuredCursor)

    def execute(self, sql, parameters=()):
        return self.cursor().execute(sql, parameters)


def open_database(path, metrics, *, check_same_thread=True):
    connection = sqlite3.connect(path, factory=MeasuredConnection, check_same_thread=check_same_thread)
    connection.metrics = metrics
    connection.row_factory = sqlite3.Row
    return connection


def request(connection, metrics, method, path, body=None, headers=None):
    metrics.add("http_out")
    connection.request(method, path, body, headers or {})
    response = connection.getresponse()
    return response.status, response.read()
