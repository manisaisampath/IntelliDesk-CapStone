"""Reproducible local Phase 8 performance probe."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from statistics import mean
from time import perf_counter

from httpx import ASGITransport, AsyncClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "ai_engine" / "src"))

from app.main import create_app  # noqa: E402


def percentile(values: list[float], percentile_value: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    index = max(0, min(len(ordered) - 1, round(percentile_value * (len(ordered) - 1))))
    return ordered[index]


async def measure_health(request_count: int = 100) -> dict[str, float | int]:
    app = create_app()
    latencies: list[float] = []
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
    ) as client:
        for _ in range(request_count):
            started = perf_counter()
            response = await client.get("/health")
            latencies.append((perf_counter() - started) * 1000)
            if response.status_code != 200:
                raise RuntimeError("Health endpoint failed")
    return {
        "requests": request_count,
        "average_ms": round(mean(latencies), 2),
        "p50_ms": round(percentile(latencies, 0.50), 2),
        "p95_ms": round(percentile(latencies, 0.95), 2),
        "p99_ms": round(percentile(latencies, 0.99), 2),
    }


async def main() -> None:
    print({"health": await measure_health()})


asyncio.run(main())
