"""Evaluación reproducible de la batería de 20 preguntas RAG sobre Muñoz Rascón et al. (2015)."""

import json
import pathlib
import sys
import time

from sqlalchemy import select

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.ai.servicio_rag import consultar_rag  # noqa: E402
from app.core.config import settings  # noqa: E402
from app.db.models import Caso, Usuario  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402


def main() -> None:
    qa_dir = pathlib.Path(__file__).resolve().parent
    dataset = json.loads((qa_dir / "rag_dataset_20q.json").read_text(encoding="utf-8"))

    evidencias_dir = qa_dir / "evidencias"
    evidencias_dir.mkdir(parents=True, exist_ok=True)

    results = []
    passed = 0

    with SessionLocal() as db:
        demo_u = db.scalar(select(Usuario).where(Usuario.email == settings.seed_demo_email.lower()))
        assert demo_u is not None
        caso = Caso(
            usuario_id=demo_u.id,
            tipo="consulta",
            estado="abierto",
            texto_libre="Evaluación QA RAG 20 preguntas",
            anamnesis={"qa": True},
        )
        db.add(caso)
        db.commit()
        db.refresh(caso)

        try:
            for item in dataset:
                t0 = time.perf_counter()
                res = consultar_rag(db, caso, item["pregunta"])
                elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)

                tiene_respaldo = not res["sin_respaldo"]
                ok = tiene_respaldo == bool(item["espera_respaldo"])
                if item["espera_respaldo"] and res["citas"]:
                    ok = ok and len(res["citas"]) >= 1

                if ok:
                    passed += 1

                results.append(
                    {
                        "id": item["id"],
                        "espera_respaldo": item["espera_respaldo"],
                        "tiene_respaldo": tiene_respaldo,
                        "ok": ok,
                        "elapsed_ms": elapsed_ms,
                        "citas_count": len(res["citas"]),
                        "top_similitud": res["citas"][0]["similitud"] if res["citas"] else None,
                        "top_pagina": res["citas"][0]["pagina"] if res["citas"] else None,
                        "respuesta_preview": res["contenido"][:180],
                    }
                )
        finally:
            db.delete(caso)
            db.commit()

    report = {
        "ai_provider_mode": settings.ai_provider_mode,
        "embedding_model": settings.embedding_model_name,
        "generation_model": settings.gemini_generation_model,
        "threshold": float(settings.rag_similarity_threshold),
        "total": len(results),
        "passed": passed,
        "accuracy_pct": round((passed / len(results)) * 100, 1) if results else 0.0,
        "results": results,
    }
    out_path = evidencias_dir / "rag_eval_report.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"RAG_EVAL_DONE: {passed}/{len(results)} ({report['accuracy_pct']}%) -> {out_path}")


if __name__ == "__main__":
    main()
