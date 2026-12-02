"""Fábrica de ProveedorIA según `AI_PROVIDER_MODE` (`mock` | `gemini`)."""

from app.ai.adapter_gemini import GeminiAdapter
from app.ai.adapter_mock import MockProveedorIA
from app.ai.proveedor_ia import ProveedorIA
from app.core.config import settings

_mock_singleton = MockProveedorIA()


def get_ai_provider() -> ProveedorIA:
    """Retorna MockProveedorIA offline o GeminiAdapter si está configurado en .env."""
    if settings.ai_provider_mode == "gemini" and settings.gemini_api_key.strip():
        return GeminiAdapter(settings.gemini_api_key.strip())
    return _mock_singleton
