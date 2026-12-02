"""Interfaz abstracta ProveedorIA (aislamiento de adaptadores LLM y embeddings)."""

from abc import ABC, abstractmethod
from typing import Any


class ProveedorIA(ABC):
    """Contrato común para MockProveedorIA, GeminiAdapter y OpenAI+Gemini."""

    @abstractmethod
    def extraer_signos(
        self,
        texto_saneado: str,
        catalogo_signos: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Sugiere códigos de signos presentes en texto saneado (sin PII)."""

    @abstractmethod
    def generar_embedding(self, texto: str) -> list[float]:
        """Genera vector de 1536 dimensiones compatible con pgvector HNSW."""

    @abstractmethod
    def redactar_respuesta_rag(
        self,
        pregunta_saneada: str,
        fragmentos: list[dict[str, Any]],
    ) -> str:
        """Redacta respuesta clínica estrictamente acotada a fragmentos recuperados."""
