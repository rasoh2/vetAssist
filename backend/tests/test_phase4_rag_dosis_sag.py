"""Pruebas Fase 4 (ODD-MVP-04): Decimal (PU-02), SEC-010 (PU-03), RAG (PI-03), SAG (PI-06/PF-03)."""

from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import select, text

from app.core.config import settings
from app.core.rate_limit import limiter
from app.db.models import DosisReferencia
from app.db.seed_clinico import seed_base_clinica_completa
from app.db.session import SessionLocal
from app.main import app

limiter.enabled = False


def _login(client: TestClient, email: str, password: str) -> None:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200


def _csrf(client: TestClient) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies.get("vetassist_csrf", "")}


def test_pu02_pf03_calculadora_dosis_decimal() -> None:
    """PU-02 / PF-03: cálculo exacto en Decimal (mg y mL), validación rango 0.1–15.0 kg."""
    seed_base_clinica_completa()

    vet = TestClient(app)
    _login(vet, settings.seed_demo_email, settings.seed_demo_password)

    r_caso = vet.post(
        "/api/v1/casos",
        json={"tipo": "consulta", "peso_kg": "4.25", "texto_libre": "Control respiratorio"},
        headers=_csrf(vet),
    )
    assert r_caso.status_code == 201
    caso_id = r_caso.json()["id"]

    with SessionLocal() as db:
        dref = db.scalar(select(DosisReferencia).order_by(DosisReferencia.id))
        assert dref is not None
        dref_id = dref.id

    # Fuera de rango (> 15.0 kg) -> 422
    r_bad = vet.post(
        "/api/v1/dosis/calcular",
        json={"caso_id": caso_id, "dosis_referencia_id": dref_id, "peso_kg": "18.0"},
        headers=_csrf(vet),
    )
    assert r_bad.status_code == 422

    # Cálculo exacto en Decimal: 4.25 kg * 12.5 mg/kg = 53.1250 mg; / 50 mg/mL = 1.0625 mL
    r_ok = vet.post(
        "/api/v1/dosis/calcular",
        json={"caso_id": caso_id, "dosis_referencia_id": dref_id, "peso_kg": "4.25"},
        headers=_csrf(vet),
    )
    assert r_ok.status_code == 200
    body = r_ok.json()
    assert Decimal(body["resultado_min_mg"]) == Decimal("53.1250")
    assert Decimal(body["resultado_max_mg"]) == Decimal("106.2500")
    assert Decimal(body["resultado_min_ml"]) == Decimal("1.0625")
    assert Decimal(body["resultado_max_ml"]) == Decimal("2.1250")
    assert "SAG-VET" in body["alerta_sag"]

    with SessionLocal() as db:
        db.execute(text("DELETE FROM casos WHERE id = :cid"), {"cid": caso_id})
        db.commit()


def test_pi03_rag_umbral_y_negacion_controlada() -> None:
    """PI-03: bajo umbral < 0.75 niega sin alucinar; sobre umbral cita fragmento_id real."""
    from app.ai.adapter_mock import deterministic_embedding_1536
    from app.db.models import Enfermedad, Ficha, FichaFragmento, Fuente, Usuario

    seed_base_clinica_completa()

    texto_ficha_rag = (
        "Protocolo clínico felino de prueba RAG sobre cardiomiopatía hipertrófica felina "
        "con soplo sistólico taquipnea y evaluación ecocardiográfica."
    )
    with SessionLocal() as db:
        admin_u = db.scalar(
            select(Usuario).where(Usuario.email == settings.seed_admin_email.lower())
        )
        demo_u = db.scalar(
            select(Usuario).where(Usuario.email == settings.seed_demo_email.lower())
        )
        fuente = db.scalar(select(Fuente))
        assert admin_u is not None and demo_u is not None and fuente is not None

        enf = db.scalar(select(Enfermedad).where(Enfermedad.codigo == "TEST_RAG_CMH"))
        if enf is None:
            enf = Enfermedad(
                codigo="TEST_RAG_CMH",
                nombre="Cardiomiopatía Hipertrófica Felina (Test RAG)",
                es_emergencia=False,
            )
            db.add(enf)
            db.flush()

        ficha = db.scalar(
            select(Ficha).where(Ficha.enfermedad_id == enf.id, Ficha.estado == "publicada")
        )
        if ficha is None:
            ficha = Ficha(
                enfermedad_id=enf.id,
                version=1,
                contenido=texto_ficha_rag,
                fuente_id=fuente.id,
                pagina="99",
                estado="publicada",
                redactor_id=admin_u.id,
                revisor_id=demo_u.id,
            )
            db.add(ficha)
            db.flush()
            db.add(
                FichaFragmento(
                    ficha_id=ficha.id,
                    orden=1,
                    texto=texto_ficha_rag,
                    embedding=deterministic_embedding_1536(texto_ficha_rag),
                    embedding_modelo=settings.embedding_model_name,
                )
            )
            db.commit()

    vet = TestClient(app)
    _login(vet, settings.seed_demo_email, settings.seed_demo_password)

    r_caso = vet.post(
        "/api/v1/casos",
        json={"tipo": "emergencia", "peso_kg": "4.0", "texto_libre": "FLUTD"},
        headers=_csrf(vet),
    )
    caso_id = r_caso.json()["id"]

    # Pregunta totalmente fuera de dominio -> similitud < 0.75 -> sin_respaldo=True
    r_no = vet.post(
        f"/api/v1/casos/{caso_id}/chat",
        json={"pregunta": "Receta de cocina cuántica espacial para satélites orbitales"},
        headers=_csrf(vet),
    )
    assert r_no.status_code == 200
    assert r_no.json()["sin_respaldo"] is True
    assert r_no.json()["citas"] == []

    # Pregunta con alta densidad de términos de la ficha indexada -> similitud >= 0.75
    r_yes = vet.post(
        f"/api/v1/casos/{caso_id}/chat",
        json={"pregunta": texto_ficha_rag},
        headers=_csrf(vet),
    )
    assert r_yes.status_code == 200
    yes_body = r_yes.json()
    assert yes_body["sin_respaldo"] is False
    assert len(yes_body["citas"]) >= 1
    assert "fragmento_id" in yes_body["citas"][0]

    with SessionLocal() as db:
        db.execute(text("DELETE FROM casos WHERE id = :cid"), {"cid": caso_id})
        db.commit()


def test_pu03_pi06_sag_csv_sec010_y_upsert() -> None:
    """PU-03 / PI-06: SEC-010 rechaza inyección '=' y acepta CSV válido con UPSERT."""
    admin = TestClient(app)
    _login(admin, settings.seed_admin_email, settings.seed_admin_password)

    bad_csv = (
        b"registro_sag,nombre_comercial,principio_activo,"
        b"concentracion_mg_ml,condicion_venta,activo\n"
        b"SAG-BAD-1,=CMD|' /C calc'!A0,Meloxicam,5.0,Receta,true\n"
    )
    r_bad = admin.post(
        "/api/v1/admin/cargas/sag-csv",
        files={"file": ("bad.csv", bad_csv, "text/csv")},
        headers=_csrf(admin),
    )
    assert r_bad.status_code == 400

    good_csv = (
        b"registro_sag,nombre_comercial,principio_activo,"
        b"concentracion_mg_ml,condicion_venta,activo\n"
        b"SAG-TEST-999,Meloxicam Felino 0.5,Meloxicam,0.5000,Receta retenida,true\n"
    )
    r_ok = admin.post(
        "/api/v1/admin/cargas/sag-csv",
        files={"file": ("sag_ok.csv", good_csv, "text/csv")},
        headers=_csrf(admin),
    )
    assert r_ok.status_code == 201
    assert r_ok.json()["estado"] == "completada"
    assert r_ok.json()["filas_cargadas"] == 1

    # Verificar bitácora auditoría en P09
    r_aud = admin.get("/api/v1/admin/auditoria?limit=10")
    assert r_aud.status_code == 200
    assert len(r_aud.json()) >= 1

    # Formato Listado Excel HTML oficial del SAG (.xls) con especie Gato y rechazo SEC-010
    sag_html_ok = (
        b"<html><body><table><tr>"
        b"<td>Registro</td><td>Nombre comercial</td><td>Nombre Gen\xc3\xa9rico</td>"
        b"<td>Especies</td><td>Principios Activos</td><td>Condici\xc3\xb3n de Venta</td>"
        b"</tr><tr>"
        b"<td>99901</td><td>No tiene</td><td>Amoxicilina 50 mg/mL</td>"
        b"<td>Perro | Gato</td><td>Amoxicilina</td><td>BAJO RECETA</td>"
        b"</tr><tr>"
        b"<td>99902</td><td>Solo Bovinos</td><td>Oxitetraciclina</td>"
        b"<td>Bovino</td><td>Oxitetraciclina</td><td>BAJO RECETA</td>"
        b"</tr></table></body></html>"
    )
    r_xls_ok = admin.post(
        "/api/v1/admin/cargas/sag-csv",
        files={"file": ("sag.xls", sag_html_ok, "application/vnd.ms-excel")},
        headers=_csrf(admin),
    )
    assert r_xls_ok.status_code == 201
    assert r_xls_ok.json()["filas_cargadas"] == 1

    sag_html_bad = sag_html_ok.replace(b"Amoxicilina", b"=HYPERLINK(\"http://evil\")", 1)
    r_xls_bad = admin.post(
        "/api/v1/admin/cargas/sag-csv",
        files={"file": ("sag_bad.xls", sag_html_bad, "application/vnd.ms-excel")},
        headers=_csrf(admin),
    )
    assert r_xls_bad.status_code == 400

    with SessionLocal() as db:
        db.execute(
            text(
                "DELETE FROM medicamentos "
                "WHERE registro_sag IN ('SAG-99901', 'SAG-TEST-999')"
            )
        )
        db.execute(
            text(
                "DELETE FROM cargas_datos "
                "WHERE archivo_nombre IN ('bad.csv', 'sag_ok.csv', 'sag.xls', 'sag_bad.xls')"
            )
        )
        db.commit()
