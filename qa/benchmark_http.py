"""Benchmark HTTP reproducible de latencias PR-01 (MotorReglas) y PR-02 (RAG) en local."""

import json
import math
import pathlib
import sys
import time

import httpx

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings  # noqa: E402

BASE = "http://127.0.0.1:8000/api/v1"


def _p95(samples: list[float]) -> float:
    if not samples:
        return 0.0
    ordered = sorted(samples)
    idx = max(0, min(len(ordered) - 1, math.ceil(0.95 * len(ordered)) - 1))
    return round(ordered[idx], 1)


def main() -> None:
    evidencias_dir = pathlib.Path(__file__).resolve().parent / "evidencias"
    evidencias_dir.mkdir(parents=True, exist_ok=True)

    pr01_ms: list[float] = []
    pr02_ms: list[float] = []
    errors_500 = 0

    with httpx.Client(timeout=20.0) as client:
        r_login = client.post(
            f"{BASE}/auth/login",
            json={"email": settings.seed_demo_email, "password": settings.seed_demo_password},
        )
        r_login.raise_for_status()
        csrf = client.cookies.get("vetassist_csrf", "")
        headers = {"X-CSRF-Token": csrf}

        casos = client.get(f"{BASE}/casos").json()
        caso_id = casos[0]["id"]

        for _ in range(10):
            t0 = time.perf_counter()
            r1 = client.post(f"{BASE}/casos/{caso_id}/sugerencias", headers=headers)
            pr01_ms.append(round((time.perf_counter() - t0) * 1000, 1))
            if r1.status_code >= 500:
                errors_500 += 1

        for _ in range(5):
            t0 = time.perf_counter()
            r2 = client.post(
                f"{BASE}/casos/{caso_id}/chat",
                json={"pregunta": "¿Cuáles son los signos clínicos y diagnóstico del FLUTD?"},
                headers=headers,
            )
            pr02_ms.append(round((time.perf_counter() - t0) * 1000, 1))
            if r2.status_code >= 500:
                errors_500 += 1

    report = {
        "target": BASE,
        "errors_500": errors_500,
        "pr01_ranking": {
            "runs": len(pr01_ms),
            "p95_ms": _p95(pr01_ms),
            "max_ms": max(pr01_ms),
            "threshold_ms": 3000,
            "passed": _p95(pr01_ms) < 3000 and errors_500 == 0,
        },
        "pr02_rag": {
            "runs": len(pr02_ms),
            "p95_ms": _p95(pr02_ms),
            "max_ms": max(pr02_ms),
            "threshold_ms": 10000,
            "passed": _p95(pr02_ms) < 10000 and errors_500 == 0,
        },
    }
    out = evidencias_dir / "http_latency_report.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("HTTP_BENCHMARK_OK:", json.dumps(report))


if __name__ == "__main__":
    main()
