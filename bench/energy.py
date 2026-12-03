"""Operational energy estimates. Sources and assumptions are in docs/energy-model.md."""

from __future__ import annotations

import argparse
import json
import math
import os
import platform
import subprocess
from dataclasses import dataclass
from pathlib import Path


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


def extrapolate(gain_j_per_call: float, calls_per_day: int) -> dict[str, object]:
    """Project a signed per-call estimate to a hypothetical 365-day workload."""
    if calls_per_day < 0:
        raise ValueError("calls_per_day must be non-negative")
    annual_j = gain_j_per_call * calls_per_day * 365
    return {
        "hypothetical": True,
        "gain_j_per_call": gain_j_per_call,
        "calls_per_day": calls_per_day,
        "kwh_per_year": annual_j / JOULES_PER_KWH,
        "kgco2e_per_year": {region: grams / 1000 for region, grams in carbon_g(annual_j).items()},
        "relative_uncertainty": RELATIVE_UNCERTAINTY,
    }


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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Project estimated gains under a hypothetical annual workload.")
    parser.add_argument("--gain-j-per-call", type=float, required=True)
    parser.add_argument("--calls-per-day", type=int, required=True)
    args = parser.parse_args()
    if args.calls_per_day < 0 or not math.isfinite(args.gain_j_per_call):
        parser.error("provide a finite gain and a non-negative number of calls")
    print(json.dumps(extrapolate(args.gain_j_per_call, args.calls_per_day), indent=2))
