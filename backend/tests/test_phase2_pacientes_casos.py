"""Pruebas de integración Fase 2 (ODD-MVP-02): pgcrypto AES-256, filtro PII RNF03 y RF04."""

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.ai.factory import get_ai_provider
from app.core.config import settings
from app.core.rate_limit import limiter
from app.db.seed_clinico import seed_signos_base
from app.db.session import SessionLocal
from app.main import app

limiter.enabled = False


def _login(client: TestClient, email: str, password: str) -> None:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200


def _csrf(client: TestClient) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies.get("vetassist_csrf", "")}


def test_pi09_pgcrypto_aes256_and_zero_pii_to_ai() -> None:
    """PI-09: contacto cifrado en BYTEA y 0 PII (RUT/teléfono/email) llega al ProveedorIA."""
    seed_signos_base()

    vet = TestClient(app)
    _login(vet, settings.seed_demo_email, settings.seed_demo_password)

    tutor_phone = "+56 9 8765 4321"
    r_pac = vet.post(
        "/api/v1/pacientes",
        json={
            "nombre": "Michi Test",
            "sexo": "macho",
            "esterilizado": True,
            "tutor_nombre": "María Pérez",
            "tutor_contacto": tutor_phone,
        },
        headers=_csrf(vet),
    )
    assert r_pac.status_code == 201
    pac = r_pac.json()
    assert pac["tutor_contacto"] == tutor_phone

    # Verificar en PostgreSQL 16 real que la columna BYTEA NO contiene el teléfono en plano
    with SessionLocal() as db:
        raw_bytes = db.execute(
            text("SELECT tutor_contacto_cifrado FROM pacientes WHERE id = :pid"),
            {"pid": pac["id"]},
        ).scalar()
        assert isinstance(raw_bytes, (bytes, memoryview))
        assert b"8765" not in bytes(raw_bytes)

    # Crear caso con PII incrustada en texto_libre y extraer signos
    r_caso = vet.post(
        "/api/v1/casos",
        json={
            "paciente_id": pac["id"],
            "tipo": "emergencia",
            "peso_kg": "4.20",
            "texto_libre": (
                "Tutor: María Pérez, RUT 12.345.678-9, tel +56 9 8765 4321, "
                "correo maria@ejemplo.cl. Gato con anuria, globo vesical y dolor al orinar."
            ),
        },
        headers=_csrf(vet),
    )
    assert r_caso.status_code == 201
    caso_id = r_caso.json()["id"]

    provider = get_ai_provider()
    provider.last_prompts.clear()  # type: ignore[attr-defined]

    r_ext = vet.post(
        f"/api/v1/casos/{caso_id}/signos/extraer",
        json={
            "texto_libre": (
                "Tutor: María Pérez, RUT 12.345.678-9, tel +56 9 8765 4321, "
                "correo maria@ejemplo.cl. Gato con anuria y globo vesical."
            )
        },
        headers=_csrf(vet),
    )
    assert r_ext.status_code == 200
    body = r_ext.json()
    assert body["requiere_confirmacion"] is True
    assert "12.345.678-9" not in body["texto_saneado"]
    assert "8765" not in body["texto_saneado"]
    assert "maria@ejemplo.cl" not in body["texto_saneado"]
    assert len(provider.last_prompts) == 1  # type: ignore[attr-defined]
    prompt_recibido = provider.last_prompts[0]  # type: ignore[attr-defined]
    assert "12.345.678-9" not in prompt_recibido
    assert "8765" not in prompt_recibido
    assert "maria@ejemplo.cl" not in prompt_recibido

    # RF04: extraer NO debe haber guardado signos todavía en caso_signos
    r_get = vet.get(f"/api/v1/casos/{caso_id}")
    assert r_get.status_code == 200
    assert r_get.json()["signos"] == []

    # Confirmar signos manualmente -> ahora sí se persisten
    sugeridos = body["signos_sugeridos"]
    assert len(sugeridos) >= 2
    r_conf = vet.post(
        f"/api/v1/casos/{caso_id}/signos",
        json=[
            {"signo_id": s["signo_id"], "valor": "presente", "origen": "ia_confirmado"}
            for s in sugeridos
        ],
        headers=_csrf(vet),
    )
    assert r_conf.status_code == 200
    assert len(r_conf.json()["signos"]) == len(sugeridos)

    # Admin no puede acceder a pacientes ni casos clínicos (403)
    admin = TestClient(app)
    _login(admin, settings.seed_admin_email, settings.seed_admin_password)
    assert admin.get("/api/v1/pacientes").status_code == 403
    assert admin.get(f"/api/v1/casos/{caso_id}").status_code == 403

    with SessionLocal() as db:
        db.execute(text("DELETE FROM casos WHERE id = :cid"), {"cid": caso_id})
        db.execute(text("DELETE FROM pacientes WHERE id = :pid"), {"pid": pac["id"]})
        db.commit()
