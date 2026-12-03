"""Standalone GreenBench CLI (stdlib only).

Process accounting and energy constants mirror bench/process_metrics.py and
bench/energy.py in GreenSkill. The energy model uses CCF, SWDM v4, RTE and Ember.
"""

from __future__ import annotations

import argparse
import base64
import copy
import ctypes
import hashlib
import importlib
import inspect
import json
import math
import os
import platform
import signal
import statistics
import subprocess
import sys
import tempfile
import time
import tracemalloc
from contextlib import redirect_stdout
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Sequence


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



JOULES_PER_KWH = 3_600_000
MEMORY_W_PER_GB = 0.392
NETWORK_KWH_PER_GB = 0.059
CARBON_G_PER_KWH = {"fr": 21.7, "eu": 213.0, "world": 473.0}
CARBON_YEAR = 2024
RELATIVE_UNCERTAINTY = 0.5
# Vendor default package TDP in watts. Unknown models use the CCF coefficient.
CPU_TDP_W = {"ryzen 7 5825u": 15.0}
# AWS mean peak minus mean idle draw per vCPU (Cloud Carbon Footprint).
DEFAULT_WATTS_PER_CORE = 3.50 - 0.74


@dataclass(frozen=True)
class CpuModel:
    cpu: str
    logical_cores: int
    watts_per_core: float
    power_source: str


def cpu_name() -> str:
    if os.name == "nt":
        try:
            output = subprocess.check_output(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                 "(Get-CimInstance Win32_Processor | Select-Object -ExpandProperty Name) -join ' / '"],
                text=True, stderr=subprocess.DEVNULL, timeout=5,
            ).strip()
            if output:
                return output
        except (OSError, UnicodeError, subprocess.SubprocessError):
            pass
    elif platform.system() == "Linux":
        try:
            for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
                key, _, value = line.partition(":")
                if key.strip() == "model name":
                    return value.strip()
        except (OSError, UnicodeError):
            pass
    elif platform.system() == "Darwin":
        try:
            return subprocess.check_output(
                ["sysctl", "-n", "machdep.cpu.brand_string"],
                text=True, stderr=subprocess.DEVNULL, timeout=5,
            ).strip()
        except (OSError, UnicodeError, subprocess.SubprocessError):
            pass
    return platform.processor() or platform.machine()


def cpu_model(override: float | None = None) -> CpuModel:
    name = cpu_name()
    logical_cores = os.cpu_count() or 1
    if override is not None:
        return CpuModel(name, logical_cores, override, "override")
    for model, watts in CPU_TDP_W.items():
        if model in name.lower():
            return CpuModel(name, logical_cores, watts / logical_cores, f"AMD default TDP ({watts:g} W)")
    return CpuModel(name, logical_cores, DEFAULT_WATTS_PER_CORE, "CCF AWS peak minus idle per vCPU")


def energy_terms(
    cpu_ms: float, wall_ms: float, peak_mib: float | None, watts_per_core: float, byte_count: float = 0,
) -> dict[str, float]:
    """Return joules by component, treating peak memory as a proxy for average."""
    memory_gb = (peak_mib or 0) * 1024**2 / 1e9
    return {
        "cpu": cpu_ms / 1000 * watts_per_core,
        "memory": wall_ms / 1000 * memory_gb * MEMORY_W_PER_GB,
        "network": byte_count / 1e9 * NETWORK_KWH_PER_GB * JOULES_PER_KWH,
    }


def carbon_g(energy_j: float) -> dict[str, float]:
    return {region: energy_j / JOULES_PER_KWH * factor for region, factor in CARBON_G_PER_KWH.items()}



def positive_float(value: str) -> float:
    try:
        number = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError("expected a positive finite number") from None
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("expected a positive finite number")
    return number


def model_metadata(model: CpuModel) -> dict[str, object]:
    return {
        "watts_per_core": model.watts_per_core,
        "power_source": model.power_source,
        "logical_cores": model.logical_cores,
        "memory_w_per_gb": MEMORY_W_PER_GB,
        "network_kwh_per_gb": NETWORK_KWH_PER_GB,
        "carbon_g_per_kwh": CARBON_G_PER_KWH,
        "carbon_year": CARBON_YEAR,
        "relative_uncertainty": RELATIVE_UNCERTAINTY,
    }



def summarize(samples: list[dict[str, float]]) -> dict[str, dict[str, float]]:
    result = {}
    for metric in samples[0]:
        median, iqr = median_iqr([sample[metric] for sample in samples])
        result[metric] = {"median": median, "iqr": iqr}
    return result


def command_samples(args: argparse.Namespace) -> tuple[dict[str, list[dict[str, float]]], bool | None]:
    samples: dict[str, list[dict[str, float]]] = {"before": [], "after": []}
    reference = None
    equal = None if args.no_check else True
    for _ in range(args.runs):
        for label in samples:
            process = measure_process(getattr(args, label), args.cwd, args.timeout)
            samples[label].append({
                "wall_ms": process.wall_ms, "cpu_ms": process.cpu_ms, MEMORY_METRIC: process.peak_mb,
            })
            if not args.no_check:
                if reference is None:
                    reference = process.stdout
                equal = equal and process.stdout == reference
    return samples, equal


def load_function(spec: str) -> Callable[..., Any]:
    module, separator, name = spec.partition(":")
    if not separator or not module or not name:
        raise ValueError(f"{spec!r} must use module:function")
    result = importlib.import_module(module)
    for part in name.split("."):
        result = getattr(result, part)
    if not callable(result):
        raise ValueError(f"{spec!r} is not callable")
    return result


def function_samples(args: argparse.Namespace) -> tuple[dict[str, list[dict[str, float]]], bool | None]:
    values = json.loads(args.args_json)
    if not isinstance(values, list):
        raise ValueError("--args-json must be a JSON array")
    sys.path.insert(0, str(Path.cwd()))
    functions = {"before": load_function(args.before), "after": load_function(args.after)}
    samples: dict[str, list[dict[str, float]]] = {"before": [], "after": []}
    equal = None if args.no_check else True
    for _ in range(args.repeat):
        outputs = []
        for label, func in functions.items():
            arguments = copy.deepcopy(values)
            tracemalloc.start()
            try:
                wall_start = time.perf_counter_ns()
                cpu_start = time.process_time_ns()
                value = func(*arguments)
                cpu_ms = (time.process_time_ns() - cpu_start) / 1e6
                wall_ms = (time.perf_counter_ns() - wall_start) / 1e6
                _, peak_bytes = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
            if inspect.isawaitable(value):
                if inspect.iscoroutine(value):
                    value.close()
                raise ValueError("py mode requires synchronous callables")
            outputs.append(value)
            samples[label].append({"wall_ms": wall_ms, "cpu_ms": cpu_ms, "peak_python_mib": peak_bytes / MIB})
        if not args.no_check:
            equal = equal and bool(outputs[0] == outputs[1])
    return samples, equal


def comparison(args: argparse.Namespace) -> int:
    if args.mode == "cmd":
        args.cwd = args.cwd.resolve()
        samples, equal = command_samples(args)
        memory = MEMORY_METRIC
        count = args.runs
    else:
        with open(os.devnull, "w", encoding="utf-8") as output, redirect_stdout(output):
            samples, equal = function_samples(args)
        memory = "peak_python_mib"
        count = args.repeat
    model = cpu_model(args.watts_per_core)
    for variant in samples.values():
        for sample in variant:
            terms = energy_terms(sample["cpu_ms"], sample["wall_ms"], sample[memory], model.watts_per_core)
            sample["energy_j_est"] = sum(terms.values())
            sample["gco2e_fr_est"] = carbon_g(sample["energy_j_est"])["fr"]
    before, after = (summarize(samples[label]) for label in ("before", "after"))
    stats = {
        "mode": args.mode, "runs_per_variant": count, "equal": equal, "before": before, "after": after,
        "samples": samples, "energy_model": model_metadata(model),
        "gco2e_est": {
            "before": carbon_g(before["energy_j_est"]["median"]),
            "after": carbon_g(after["energy_j_est"]["median"]),
        },
    }
    if args.json:
        print(json.dumps(stats, separators=(",", ":"), allow_nan=False))
    else:
        status = "skipped" if equal is None else "OK" if equal else "DIFFERENT"
        checked = "Stdout" if args.mode == "cmd" else "Results"
        print(f"{checked} {status} · {count} per variant · energy estimates ±50%")
        print()
        print("| Median | Before | After | B/A |")
        print("| --- | ---: | ---: | ---: |")
        labels = {
            "wall_ms": "Wall ms", "cpu_ms": "CPU ms", "peak_commit_mb": "Peak commit MiB",
            "peak_rss_mb": "Peak RSS MiB", "peak_python_mib": "Peak Python allocations MiB",
            "energy_j_est": "Est. J", "gco2e_fr_est": "Est. gCO₂e (FR)",
        }
        for metric, stat in before.items():
            a, b = stat["median"], after[metric]["median"]
            ratio = f"{a / b:.3g}x" if b > 0 else "-"
            print(f"| {labels[metric]} | {a:.4g} | {b:.4g} | {ratio} |")
    return int(equal is False)


def fingerprint(stdout: bytes) -> str:
    return hashlib.sha256(stdout).hexdigest()


def snapshot_command(args: argparse.Namespace) -> int:
    command = args.command
    if command[:1] == ["--"]:
        command = command[1:]
    if args.mode == "snapshot":
        if not command:
            raise ValueError("Pass a command after --")
        stdout = measure_process(command, args.cwd.resolve(), args.timeout).stdout
        summary = {"sha256": fingerprint(stdout), "command": command}
        args.file.parent.mkdir(parents=True, exist_ok=True)
        staged = tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=args.file.parent, delete=False,
        )
        path = Path(staged.name)
        try:
            with staged:
                json.dump(summary, staged, indent=2)
                staged.write("\n")
            path.replace(args.file)
        finally:
            path.unlink(missing_ok=True)
        print(f"Snapshot {summary['sha256'][:12]} · {args.file}")
        return 0

    snapshot = json.loads(args.file.read_text(encoding="utf-8"))
    if not isinstance(snapshot, dict) or not isinstance(snapshot.get("sha256"), str):
        raise ValueError(f"Invalid snapshot {args.file}")
    command = command or snapshot.get("command")
    if not isinstance(command, list) or not command or not all(isinstance(part, str) for part in command):
        raise ValueError("Snapshot has no valid command")
    stdout = measure_process(command, args.cwd.resolve(), args.timeout).stdout
    actual = fingerprint(stdout)
    if actual == snapshot["sha256"]:
        print(f"Snapshot OK · {actual[:12]}")
        return 0
    print(f"Snapshot DIFFERENT · expected {snapshot['sha256'][:12]}, got {actual[:12]}")
    return 1


def cli() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="GreenBench measures the impact of a code change.")
    modes = parser.add_subparsers(dest="mode", required=True)
    cmd = modes.add_parser("cmd", help="compare two shell commands in alternating child processes")
    py = modes.add_parser("py", help="compare synchronous Python functions in the current process")
    for mode in (cmd, py):
        mode.add_argument("--before", required=True, help="shell command or module:function")
        mode.add_argument("--after", required=True, help="shell command or module:function")
        mode.add_argument("--no-check", action="store_true", help="skip stdout or return-value comparison")
        mode.add_argument("--json", action="store_true", help="emit compact JSON instead of Markdown")
        mode.add_argument("--watts-per-core", type=positive_float, help="override estimated watts per logical core")
    cmd.add_argument("--runs", type=int, default=7, help="runs per command (default: 7)")
    cmd.add_argument("--cwd", type=Path, default=Path.cwd(), help="working directory for the commands")
    cmd.add_argument("--timeout", type=positive_float, default=120.0, help="timeout per command, in seconds")
    py.add_argument("--args-json", default="[]", help="JSON array of positional arguments")
    py.add_argument("--repeat", type=int, default=7, help="calls per variant, with allocation tracing active")
    for name in ("snapshot", "verify"):
        mode = modes.add_parser(name, help=f"{name.capitalize()} the SHA-256 of exact command stdout")
        mode.add_argument("--file", type=Path, default=Path(".greenbench-snapshot.json"), help="snapshot JSON path")
        mode.add_argument("--cwd", type=Path, default=Path.cwd(), help="working directory for the command")
        mode.add_argument("--timeout", type=positive_float, default=120.0, help="timeout in seconds")
        mode.add_argument("command", nargs=argparse.REMAINDER, help="executable and arguments after --")
    args = parser.parse_args()
    if getattr(args, "runs", 1) < 1 or getattr(args, "repeat", 1) < 1:
        parser.error("--runs and --repeat must be positive")
    try:
        if args.mode in {"cmd", "py"}:
            return comparison(args)
        return snapshot_command(args)
    except Exception as exc:
        print(f"greenbench: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    if sys.argv[1:] == ["--_posix-worker"]:
        try:
            posix_worker()
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
            sys.exit(str(exc))
    else:
        raise SystemExit(cli())
