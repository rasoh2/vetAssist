"""Pruebas Fase 3 (ODD-MVP-03): MotorReglas determinista (PU-01), RF12 (PI-01), PI-02 y PF-01."""

from fastapi.testclient import TestClient
from sqlalchemy import select, text

from app.core.config import settings
from app.core.rate_limit import limiter
from app.db.models import Enfermedad, Fuente, Signo
from app.db.seed_clinico import seed_base_clinica_completa
from app.db.session import SessionLocal
from app.main import app

limiter.enabled = False


def _login(client: TestClient, email: str, password: str) -> None:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200


def _csrf(client: TestClient) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies.get("vetassist_csrf", "")}


def test_pu01_pf01_motor_reglas_determinista_y_citas() -> None:
    """PU-01 / PF-01: MotorReglas determinista ordena FLUTD / IRA Posrenal con citas reales."""
    seed_base_clinica_completa()

    vet = TestClient(app)
    _login(vet, settings.seed_demo_email, settings.seed_demo_password)

    with SessionLocal() as db:
        signos = {
            s.codigo: s.id
            for s in db.scalars(
                select(Signo).where(
                    Signo.codigo.in_(
                        ["DISURIA", "ESTRANGURIA", "HEMATURIA", "GLOBO_VESICAL", "ANURIA"]
                    )
                )
            ).all()
        }

    r_caso = vet.post(
        "/api/v1/casos",
        json={"tipo": "emergencia", "peso_kg": "4.50", "texto_libre": "Gato macho obstruido"},
        headers=_csrf(vet),
    )
    assert r_caso.status_code == 201
    caso_id = r_caso.json()["id"]

    r_sig = vet.post(
        f"/api/v1/casos/{caso_id}/signos",
        json=[
            {"signo_id": sid, "valor": "presente", "origen": "guiado"}
            for sid in signos.values()
        ],
        headers=_csrf(vet),
    )
    assert r_sig.status_code == 200

    # Ejecutar 2 veces MotorReglas -> resultado idéntico (determinismo estricto PU-01)
    r_run1 = vet.post(f"/api/v1/casos/{caso_id}/sugerencias", headers=_csrf(vet))
    r_run2 = vet.post(f"/api/v1/casos/{caso_id}/sugerencias", headers=_csrf(vet))
    assert r_run1.status_code == 200
    assert r_run2.status_code == 200
    assert r_run1.json() == r_run2.json()

    top = r_run1.json()[0]
    assert top["enfermedad_codigo"] == "FLUTD"
    assert top["es_emergencia"] is True
    assert top["rotulo"] == "Sugerencia Clínica"
    assert "Manual clínico del perro y el gato" in top["citas"][0]["fuente"]

    with SessionLocal() as db:
        db.execute(text("DELETE FROM casos WHERE id = :cid"), {"cid": caso_id})
        db.commit()


def test_pi01_pi02_rf12_revision_cruzada_y_publicacion_pgvector() -> None:
    """PI-01 / PI-02: rechazo de auto-publicación sin revisor distinto e indexación pgvector."""
    seed_base_clinica_completa()

    admin = TestClient(app)
    _login(admin, settings.seed_admin_email, settings.seed_admin_password)
    vet = TestClient(app)
    _login(vet, settings.seed_demo_email, settings.seed_demo_password)

    with SessionLocal() as db:
        enf = db.scalar(select(Enfermedad).where(Enfermedad.codigo == "FLUTD"))
        fuente = db.scalar(select(Fuente))
        assert enf is not None and fuente is not None
        enf_id = enf.id
        fuente_id = fuente.id

    # Admin redacta nueva versión en_revision
    r_ficha = admin.post(
        "/api/v1/admin/fichas",
        json={
            "enfermedad_id": enf_id,
            "contenido": (
                "Actualización clínica FLUTD.\n"
                "En cuadros obstructivos evaluar potasio sérico y permeabilidad uretral."
            ),
            "fuente_id": fuente_id,
            "pagina": "142-143",
            "enviar_a_revision": True,
        },
        headers=_csrf(admin),
    )
    assert r_ficha.status_code == 201
    ficha_id = r_ficha.json()["id"]

    # Intentar publicar sin revisión RF12 -> 400
    assert (
        admin.post(f"/api/v1/admin/fichas/{ficha_id}/publicar", headers=_csrf(admin)).status_code
        == 400
    )

    # Revisión cruzada por usuario_salud distinto del redactor (RF12)
    r_val = vet.post(f"/api/v1/fichas/{ficha_id}/validar", headers=_csrf(vet))
    assert r_val.status_code == 200
    assert r_val.json()["revisor_id"] is not None

    # Ahora Admin publica e indexa fragmentos en pgvector en transacción ACID
    r_pub = admin.post(f"/api/v1/admin/fichas/{ficha_id}/publicar", headers=_csrf(admin))
    assert r_pub.status_code == 200
    assert r_pub.json()["estado"] == "publicada"

    with SessionLocal() as db:
        frag_count = db.execute(
            text("SELECT count(*) FROM ficha_fragmentos WHERE ficha_id = :fid"),
            {"fid": ficha_id},
        ).scalar()
        assert frag_count is not None and frag_count >= 1
        # Restaurar ficha v1 original de FLUTD para no alterar el catálogo clínico base
        db.execute(
            text(
                "UPDATE fichas SET estado = 'archivada' "
                "WHERE enfermedad_id = :eid AND version > 1"
            ),
            {"eid": enf_id},
        )
        db.execute(
            text(
                "UPDATE fichas SET estado = 'publicada' "
                "WHERE enfermedad_id = :eid AND version = 1"
            ),
            {"eid": enf_id},
        )
        db.commit()
