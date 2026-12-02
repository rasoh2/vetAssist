"""Pruebas de integración Fase 1 (ODD-MVP-01): Auth, RBAC, CSRF, Bloqueo 5x y P08."""

import uuid

from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.rate_limit import limiter
from app.main import app

limiter.enabled = False


def _login(client: TestClient, email: str, password: str):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def _csrf_headers(client: TestClient) -> dict[str, str]:
    token = client.cookies.get("vetassist_csrf", "")
    return {"X-CSRF-Token": token} if token else {}


def test_pi05_unauthenticated_and_rbac_segregation() -> None:
    """Sin sesión -> 401; usuario_salud en /admin/usuarios -> 403; sin CSRF -> 403."""
    anon = TestClient(app)
    assert anon.get("/api/v1/auth/me").status_code == 401
    assert anon.get("/api/v1/admin/usuarios").status_code == 401

    demo = TestClient(app)
    r_login = _login(demo, settings.seed_demo_email, settings.seed_demo_password)
    assert r_login.status_code == 200
    assert r_login.json()["rol"] == "usuario_salud"

    # Usuario salud no puede acceder a P08 (/admin/usuarios)
    assert demo.get("/api/v1/admin/usuarios").status_code == 403

    # Logout sin cabecera CSRF debe fallar con 403
    assert demo.post("/api/v1/auth/logout").status_code == 403
    assert demo.post("/api/v1/auth/logout", headers=_csrf_headers(demo)).status_code == 200


def test_pi04_pi07_pi08_full_lifecycle_lockout_temp_password_and_token_version() -> None:
    """Admin crea usuario, bloqueo 5x, desbloqueo, clave temporal 24h, P02 y token_version."""
    admin = TestClient(app)
    r_admin = _login(admin, settings.seed_admin_email, settings.seed_admin_password)
    assert r_admin.status_code == 200
    assert r_admin.json()["rol"] == "administrador"

    unique_email = f"vet.{uuid.uuid4().hex[:8]}@vetassist.cl"
    r_create = admin.post(
        "/api/v1/admin/usuarios",
        json={
            "email": unique_email,
            "nombre": "Dra. Prueba ODD",
            "rol": "usuario_salud",
            "perfil_clinico": "veterinario",
        },
        headers=_csrf_headers(admin),
    )
    assert r_create.status_code == 201
    created = r_create.json()
    user_id = created["usuario"]["id"]
    temp_pwd = created["clave_temporal"]
    assert created["usuario"]["debe_cambiar_clave"] is True
    assert len(temp_pwd) >= 12

    # PI-04: 5 intentos fallidos bloquean la cuenta (423)
    user_client = TestClient(app)
    for idx in range(4):
        resp = _login(user_client, unique_email, f"WrongPass#{idx}")
        assert resp.status_code == 401
    resp_5 = _login(user_client, unique_email, "WrongPass#5")
    assert resp_5.status_code == 423

    # Admin desbloquea
    r_unlock = admin.post(
        f"/api/v1/admin/usuarios/{user_id}/desbloquear",
        headers=_csrf_headers(admin),
    )
    assert r_unlock.status_code == 200
    assert r_unlock.json()["bloqueada"] is False

    # PI-08: Usuario inicia con clave temporal y debe cambiarla antes de operar
    r_user = _login(user_client, unique_email, temp_pwd)
    assert r_user.status_code == 200
    assert r_user.json()["debe_cambiar_clave"] is True

    new_pwd = f"NuevaClaveSegura#{uuid.uuid4().hex[:6]}"
    r_chg = user_client.post(
        "/api/v1/auth/cambiar-clave",
        json={"current_password": temp_pwd, "new_password": new_pwd},
        headers=_csrf_headers(user_client),
    )
    assert r_chg.status_code == 200
    assert r_chg.json()["debe_cambiar_clave"] is False

    # Guardar cookie antigua y verificar PI-07 (restablecer-clave incrementa token_version)
    stale_access = user_client.cookies.get("vetassist_access")
    r_reset = admin.post(
        f"/api/v1/admin/usuarios/{user_id}/restablecer-clave",
        headers=_csrf_headers(admin),
    )
    assert r_reset.status_code == 200

    stale_client = TestClient(app)
    stale_client.cookies.set("vetassist_access", stale_access or "")
    assert stale_client.get("/api/v1/auth/me").status_code == 401

    # Desactivar usuario de prueba para mantener limpia la lista operativa
    r_deact = admin.patch(
        f"/api/v1/admin/usuarios/{user_id}",
        json={"activo": False},
        headers=_csrf_headers(admin),
    )
    assert r_deact.status_code == 200
    assert r_deact.json()["activo"] is False
