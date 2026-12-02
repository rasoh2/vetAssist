"""Filtro regex de datos personales (PII) para cumplimiento RNF03 / Leyes 19.628 y 21.719."""

import re

_RUT_RE = re.compile(r"\b\d{1,2}\.?\d{3}\.?\d{3}-[\dkK]\b")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?:\+?56\s*)?(?:9\s*)?\d{4}[\s-]?\d{4}\b")
_TUTOR_RE = re.compile(
    r"\b(?:tutor(?:a)?|dueñ[oa]|propietari[oa]|sr\.?|sra\.?)\s*[:\-]?\s*[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+(?:\s+[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+){0,2}",
    flags=re.IGNORECASE,
)


def sanear_pii(texto: str) -> str:
    """Enmascara RUT, teléfonos, correos y nombres de tutor antes de salir al ProveedorIA."""
    if not texto:
        return ""
    limpio = _RUT_RE.sub("[RUT_OMITIDO]", texto)
    limpio = _EMAIL_RE.sub("[EMAIL_OMITIDO]", limpio)
    limpio = _PHONE_RE.sub("[TELEFONO_OMITIDO]", limpio)
    limpio = _TUTOR_RE.sub("[TUTOR_OMITIDO]", limpio)
    return limpio
