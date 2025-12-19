from django.shortcuts import render
from django.views import View
from django.http import JsonResponse
import os
import glob
import csv
from typing import Dict, Any, Optional

try:
    from bokeh_dashboards import v2 as bokeh_builder
except Exception:
    bokeh_builder = None


class DashboardPlotlyView(View):
    def get(self, request):
        return render(request, "dashboard_plotly.html")


class DashboardBokehView(View):
    def get(self, request):
        params = {
            "start": request.GET.get("start"),
            "end": request.GET.get("end"),
            "limit": request.GET.get("limit"),
            "threshold": request.GET.get("threshold"),
            "months": request.GET.get("months"),
            "min_avg": request.GET.get("min_avg"),
            "bins": request.GET.get("bins"),
        }
        figs = {}
        if bokeh_builder:
            try:
                figs = bokeh_builder.build_all_figures(params)
            except Exception:
                figs = {}
        return render(request, "dashboard_bokeh.html", {"figs": figs})


class BenchmarkResultsView(View):
    def get(self, request):
        project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        benchmarks_dir = os.path.join(project_root, "benchmarks")
        pattern = os.path.join(benchmarks_dir, "results_*.csv")
        files = sorted(glob.glob(pattern), reverse=True)
        results = []
        latest = None
        if files:
            latest = files[0]
            try:
                with open(latest, newline='') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        results.append(row)
            except Exception:
                results = []
        context = {"results": results, "results_file": os.path.basename(latest) if latest else None}
        return render(request, "benchmark_results.html", context)


def bokeh_figures_api(request):
    params = {
        "start": request.GET.get("start"),
        "end": request.GET.get("end"),
        "limit": request.GET.get("limit"),
        "threshold": request.GET.get("threshold"),
        "months": request.GET.get("months"),
        "min_avg": request.GET.get("min_avg"),
        "bins": request.GET.get("bins"),
    }
    if bokeh_builder:
        try:
            figs = bokeh_builder.build_all_figures(params)
            return JsonResponse(figs)
        except Exception:
            return JsonResponse({}, status=500)
    return JsonResponse({}, status=501)