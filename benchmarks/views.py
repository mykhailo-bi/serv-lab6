from __future__ import annotations

import glob
import os
from datetime import datetime
from typing import Dict, Any, List

from django.http import JsonResponse
from django.views.decorators.http import require_http_methods

from .runner import run_benchmark, BENCHMARKS_DIR

JOBS: Dict[str, Dict[str, Any]] = {}


def _parse_workers_param(raw: str | None) -> List[int]:
    if not raw:
        return [1]
    items = [p.strip() for p in str(raw).split(",")]
    workers: List[int] = []
    for item in items:
        if not item:
            continue
        try:
            v = int(item)
        except ValueError:
            continue
        if v > 0:
            workers.append(v)
    if not workers:
        workers = [1]
    return sorted(set(workers))


def _parse_modes_param(raw: str | None) -> List[str]:
    if not raw:
        return ["thread", "process"]
    allowed = {"thread", "process"}
    parts = [p.strip().lower() for p in str(raw).split(",")]
    modes = [p for p in parts if p in allowed]
    return modes or ["thread"]


@require_http_methods(["GET"])
def start_benchmark(request):
    func_name = request.GET.get("func", "top_selling_products")

    total_raw = request.GET.get("total_requests", "200")
    try:
        total_requests = int(total_raw)
    except (TypeError, ValueError):
        return JsonResponse(
            {"detail": "Invalid 'total_requests' value, must be integer"},
            status=400,
        )
    if total_requests <= 0:
        return JsonResponse(
            {"detail": "'total_requests' must be > 0"},
            status=400,
        )

    workers_raw = request.GET.get("workers", "1,2,4,8")
    workers_list = _parse_workers_param(workers_raw)

    modes_raw = request.GET.get("modes", "thread,process")
    modes_list = _parse_modes_param(modes_raw)

    try:
        result = run_benchmark(
            func_name=func_name,
            total_requests=total_requests,
            workers_list=workers_list,
            modes=modes_list,
        )
    except Exception as exc: 
        return JsonResponse(
            {"detail": "Benchmark failed", "error": str(exc)},
            status=500,
        )

    job_id = f"{func_name}-{int(datetime.utcnow().timestamp())}"
    job_data: Dict[str, Any] = {
        "job_id": job_id,
        "status": "completed",
        "params": {
            "func": func_name,
            "total_requests": total_requests,
            "workers": workers_list,
            "modes": modes_list,
        },
        "result": result,
    }
    JOBS[job_id] = job_data

    return JsonResponse(job_data)


@require_http_methods(["GET"])
def job_status(request, job_id: str):
    job = JOBS.get(job_id)
    if not job:
        return JsonResponse(
            {"detail": f"Job '{job_id}' not found"},
            status=404,
        )
    return JsonResponse(job)


def _build_file_listing(pattern: str) -> Dict[str, Any]:
    base = os.path.normpath(BENCHMARKS_DIR)
    files = sorted(glob.glob(os.path.join(base, pattern)), reverse=True)
    result = []
    for path in files:
        try:
            st = os.stat(path)
            result.append(
                {
                    "name": os.path.basename(path),
                    "size": st.st_size,
                    "modified": datetime.fromtimestamp(st.st_mtime).isoformat(),
                    "path": os.path.normpath(path),
                }
            )
        except OSError:
            continue
    return {"files": result}


@require_http_methods(["GET"])
def list_summaries(request):
    payload = _build_file_listing("summary_*.csv")
    return JsonResponse(payload)


@require_http_methods(["GET"])
def list_results(request):
    payload = _build_file_listing("results_*.csv")
    return JsonResponse(payload)