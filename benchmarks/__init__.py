"""
Parallel database benchmarking utilities package.

This package contains:
- runner: core parallel benchmark logic for Django ORM repository functions
- views: API endpoints to trigger benchmarks and inspect results
"""

from .runner import run_benchmark  # noqa: F401