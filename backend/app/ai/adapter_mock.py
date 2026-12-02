"""Adaptador MockProveedorIA determinista para desarrollo offline y pytest."""

import hashlib
import math
from typing import Any

from app.ai.proveedor_ia import ProveedorIA

_SINONIMOS_CLINICOS: dict[str, list[str]] = {
    "DISURIA": ["disuria", "dolor al orinar", "dificultad para orinar", "maulla en la caja"],
    "ESTRANGURIA": ["estranguria", "esfuerzo al orinar", "puja para orinar"],
    "HEMATURIA": ["hematuria", "sangre en la orina", "orina con sangre", "orina roja"],
    "ANURIA": ["anuria", "no orina", "sin orinar", "lleva horas sin orinar"],
    "GLOBO_VESICAL": ["globo vesical", "vejiga distendida", "vejiga dura", "vejiga llena"],
    "VOMITOS": ["vomito", "vómito", "vomitos", "vómitos", "arcadas"],
    "DISNEA": ["disnea", "dificultad respiratoria", "respira con la boca abierta", "jadeo"],
    "SECRECION_NASAL": ["secrecion nasal", "secreción nasal", "mocos", "rinorrea"],
    "ESTORNUDOS": ["estornudo", "estornudos"],
    "FIEBRE": ["fiebre", "hipertermia", "temperatura elevada"],
    "HIPOTERMIA": ["hipotermia", "temperatura baja", "frio"],
    "LETARGICO": ["letargia", "letárgico", "decaido", "decaído", "prostrado", "postrado"],
    "ANOREXIA": ["anorexia", "no come", "dejo de comer", "dejó de comer", "inapetencia"],
    "PERDIDA_PESO": ["perdida de peso", "pérdida de peso", "bajo de peso", "bajó de peso"],
    "POLIDIPSIA": ["polidipsia", "toma mucha agua", "mucha sed"],
    "POLIURIA": ["poliuria", "orina mucho", "orina en exceso"],
    "DIARREA_HEMORRAGICA": ["diarrea con sangre", "diarrea hemorragica", "diarrea hemorrágica"],
    "MUCOSAS_PALIDAS": ["mucosas palidas", "mucosas pálidas", "encias palidas", "encías pálidas"],
}


def deterministic_embedding_1536(texto: str) -> list[float]:
    """Genera un embedding unitario determinista de 1536 dimensiones basado en tokens."""
    vec = [0.0] * 1536
    tokens = [t.strip(".,;:!?()[]{}").lower() for t in texto.split() if len(t) > 2]
    if not tokens:
        vec[0] = 1.0
        return vec
    for tok in tokens:
        digest = hashlib.sha256(tok.encode("utf-8")).digest()
        idx1 = int.from_bytes(digest[0:2], "big") % 1536
        idx2 = int.from_bytes(digest[2:4], "big") % 1536
        vec[idx1] += 1.0
        vec[idx2] += 0.5
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


class MockProveedorIA(ProveedorIA):
    """Implementación determinista sin red ni costo para desarrollo y pruebas."""

    def __init__(self) -> None:
        self.last_prompts: list[str] = []

    def extraer_signos(
        self,
        texto_saneado: str,
        catalogo_signos: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        self.last_prompts.append(texto_saneado)
        lowered = texto_saneado.lower()
        sugeridos: list[dict[str, Any]] = []
        for signo in catalogo_signos:
            codigo = str(signo["codigo"])
            nombre = str(signo["nombre"]).lower()
            keywords = [nombre, *_SINONIMOS_CLINICOS.get(codigo, [])]
            if any(kw in lowered for kw in keywords):
                sugeridos.append(
                    {
                        "signo_id": signo["id"],
                        "codigo": codigo,
                        "nombre": signo["nombre"],
                        "sistema": signo["sistema"],
                        "confianza": 0.9,
                    }
                )
        return sugeridos

    def generar_embedding(self, texto: str) -> list[float]:
        self.last_prompts.append(texto)
        return deterministic_embedding_1536(texto)

    def redactar_respuesta_rag(
        self,
        pregunta_saneada: str,
        fragmentos: list[dict[str, Any]],
    ) -> str:
        self.last_prompts.append(pregunta_saneada)
        resumen = " ".join(f["texto"] for f in fragmentos[:2])
        citas = ", ".join(
            f"[{f['ficha_titulo']} p.{f['pagina']} #{f['fragmento_id']}]"
            for f in fragmentos[:2]
        )
        return (
            f"Sugerencia Clínica basada en fuentes indexadas {citas}: "
            f"{resumen[:420]}"
        )
