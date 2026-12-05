"""Pruebas base de Fase 0 (seguridad Argon2id/PyJWT y manejador global de errores)."""

from fastapi.testclient import TestClient

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_jwt_token,
    generate_temporary_password,
    hash_password,
    verify_password,
)
from app.main import app


def test_argon2id_hash_and_verify() -> None:
    pwd = generate_temporary_password(16)
    assert len(pwd) == 16
    hashed = hash_password(pwd)
    assert hashed.startswith("$argon2id$")
    assert verify_password(pwd, hashed) is True
    assert verify_password(pwd + "x", hashed) is False


def test_jwt_access_and_refresh_claims() -> None:
    acc = create_access_token(
        "u-1",
        "usuario_salud",
        "veterinario",
        token_version=2,
        debe_cambiar_clave=False,
    )
    ref = create_refresh_token("u-1", token_version=2)
    acc_data = decode_jwt_token(acc)
    ref_data = decode_jwt_token(ref)
    assert acc_data["sub"] == "u-1"
    assert acc_data["role"] == "usuario_salud"
    assert acc_data["tv"] == 2
    assert acc_data["type"] == "access"
    assert ref_data["type"] == "refresh"
    assert ref_data["tv"] == 2


def test_health_endpoint_responds_with_request_id() -> None:
    client = TestClient(app)
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert "X-Request-ID" in resp.headers
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"
    body = resp.json()
    assert body["service"] == "vetassist-backend"
    assert "database" in body


def test_normalize_neon_database_url() -> None:
    from app.core.config import _normalize_pg_url

    assert _normalize_pg_url("postgres://u:p@host/db").startswith("postgresql+psycopg://")
    assert _normalize_pg_url("postgresql://u:p@host/db").startswith("postgresql+psycopg://")
    assert (
        _normalize_pg_url("postgresql+psycopg://u:p@host/db")
        == "postgresql+psycopg://u:p@host/db"
    )
