from __future__ import annotations

import concurrent.futures
import csv
import os
import statistics as stats
import time
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import List, Dict, Any, Sequence, Tuple

from django.db import close_old_connections

from analytics import repository


# Directory where all benchmark CSVs are stored
BENCHMARKS_DIR = os.path.normpath(os.path.dirname(__file__))


@dataclass
class BenchmarkRunResult:
    """
    Aggregated metrics for a single (func, mode, workers) configuration.
    """

    func: str
    mode: str  # "thread" or "process"
    workers: int
    total_requests: int
    total_time_s: float
    throughput_req_s: float
    mean_ms: float
    median_ms: float
    timestamp: str  # ISO 8601


def _ensure_benchmarks_dir() -> None:
    os.makedirs(BENCHMARKS_DIR, exist_ok=True)


def _call_repository_function(func_name: str) -> float:
    close_old_connections()

    fn = getattr(repository, func_name, None)
    if fn is None:
        raise ValueError(f"Unknown repository function: {func_name}")

    t0 = time.perf_counter()
    fn()
    t1 = time.perf_counter()
    return (t1 - t0) * 1000.0


def _run_single_mode(
    func_name: str,
    total_requests: int,
    workers: int,
    mode: str,
) -> Tuple[BenchmarkRunResult, List[float]]:
    if workers <= 0:
        raise ValueError("workers must be > 0")
    if total_requests <= 0:
        raise ValueError("total_requests must be > 0")

    executor_cls = {
        "thread": concurrent.futures.ThreadPoolExecutor,
        "process": concurrent.futures.ProcessPoolExecutor,
    }.get(mode)

    if executor_cls is None:
        raise ValueError(f"Unsupported mode: {mode}. Use 'thread' or 'process'.")

    durations_ms: List[float] = []

    t_start = time.perf_counter()
    with executor_cls(max_workers=workers) as executor:
        futures = [
            executor.submit(_call_repository_function, func_name)
            for _ in range(total_requests)
        ]
        for fut in concurrent.futures.as_completed(futures):
            durations_ms.append(float(fut.result()))
    t_end = time.perf_counter()

    total_time_s = t_end - t_start
    throughput_req_s = total_requests / total_time_s if total_time_s > 0 else 0.0

    mean_ms = stats.mean(durations_ms) if durations_ms else 0.0
    median_ms = stats.median(durations_ms) if durations_ms else 0.0

    timestamp = datetime.utcnow().isoformat(timespec="seconds") + "Z"

    summary = BenchmarkRunResult(
        func=func_name,
        mode=mode,
        workers=workers,
        total_requests=total_requests,
        total_time_s=total_time_s,
        throughput_req_s=throughput_req_s,
        mean_ms=mean_ms,
        median_ms=median_ms,
        timestamp=timestamp,
    )
    return summary, durations_ms


def _safe_timestamp_for_filename(ts: str) -> str:
    if not ts:
        return datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    return (
        ts.replace(":", "")
        .replace("-", "")
        .replace("T", "_")
        .replace("Z", "")
        .split(".")[0]
    )


def _write_results_csv(
    func_name: str,
    mode: str,
    workers: int,
    durations_ms: Sequence[float],
    timestamp: str,
) -> str:
    _ensure_benchmarks_dir()
    safe_ts = _safe_timestamp_for_filename(timestamp)
    filename = f"results_{func_name}_{mode}_{workers}_{safe_ts}.csv"
    path = os.path.join(BENCHMARKS_DIR, filename)

    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["request_index", "duration_ms", "workers", "mode", "func", "timestamp"])
        for idx, d in enumerate(durations_ms):
            writer.writerow([idx, float(d), workers, mode, func_name, timestamp])

    return os.path.normpath(path)


def _append_summary_csv(func_name: str, summaries: Sequence[BenchmarkRunResult]) -> str:
    if not summaries:
        raise ValueError("summaries must not be empty")

    _ensure_benchmarks_dir()
    filename = f"summary_{func_name}.csv"
    path = os.path.join(BENCHMARKS_DIR, filename)

    # If file does not exist, create it with header
    file_exists = os.path.exists(path)

    # Ensure a stable column order
    fieldnames = [
        "timestamp",
        "func",
        "mode",
        "workers",
        "total_requests",
        "total_time_s",
        "throughput_req_s",
        "mean_ms",
        "median_ms",
    ]

    with open(path, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        for s in summaries:
            data = asdict(s)
            row = {k: data.get(k) for k in fieldnames}
            writer.writerow(row)

    return os.path.normpath(path)


def run_benchmark(
    func_name: str,
    total_requests: int,
    workers_list: Sequence[int],
    modes: Sequence[str] | None = None,
) -> Dict[str, Any]:
    if modes is None:
        modes = ["thread"]

    # Normalise modes
    allowed_modes = {"thread", "process"}
    modes_clean = [m for m in (modes or []) if m in allowed_modes]
    if not modes_clean:
        raise ValueError("No valid modes provided. Use 'thread' and/or 'process'.")

    # Normalise workers list (unique, sorted, > 0)
    cleaned_workers: List[int] = sorted(
        {int(w) for w in workers_list if int(w) > 0}
    )
    if not cleaned_workers:
        raise ValueError("workers_list must contain at least one positive integer.")

    all_summaries: List[BenchmarkRunResult] = []

    for mode in modes_clean:
        for workers in cleaned_workers:
            summary, per_request = _run_single_mode(
                func_name=func_name,
                total_requests=total_requests,
                workers=workers,
                mode=mode,
            )
            all_summaries.append(summary)
            _write_results_csv(
                func_name=func_name,
                mode=mode,
                workers=workers,
                durations_ms=per_request,
                timestamp=summary.timestamp,
            )

    _append_summary_csv(func_name, all_summaries)

    result_payload: Dict[str, Any] = {
        "func": func_name,
        "total_requests": int(total_requests),
        "results": [asdict(s) for s in all_summaries],
    }
    return result_payload