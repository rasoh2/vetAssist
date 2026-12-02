"""Adaptador Google Gemini API (ADR-001): embeddings 1536d + Gemini 2.5 Flash."""

import json
import re
import time
from typing import Any

import httpx

from app.ai.proveedor_ia import ProveedorIA
from app.core.config import settings

_GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta"
_JSON_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", flags=re.IGNORECASE)


class GeminiAdapter(ProveedorIA):
    """Adaptador unificado sobre Google Gemini API REST (header x-goog-api-key)."""

    def __init__(self, api_key: str) -> None:
        self._api_key = api_key

    def _headers(self) -> dict[str, str]:
        return {"x-goog-api-key": self._api_key, "Content-Type": "application/json"}

    def extraer_signos(
        self,
        texto_saneado: str,
        catalogo_signos: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        codigos_validos = {str(s["codigo"]): s for s in catalogo_signos}
        lista_txt = "\n".join(f"- {s['codigo']}: {s['nombre']}" for s in catalogo_signos)
        prompt = (
            "Eres un asistente de extracción de signos clínicos felinos. "
            "Devuelve SOLO un arreglo JSON válido con los códigos del catálogo presentes "
            "en el texto (sin explicaciones). "
            f"Catálogo:\n{lista_txt}\n\nTexto clínico saneado:\n{texto_saneado}"
        )
        raw = self._generate_text(prompt, temperature=0.0)
        cleaned = _JSON_FENCE_RE.sub("", raw.strip()).strip()
        try:
            codes = json.loads(cleaned)
        except json.JSONDecodeError:
            return []
        if not isinstance(codes, list):
            return []
        result: list[dict[str, Any]] = []
        for code in codes:
            s = codigos_validos.get(str(code))
            if s is not None:
                result.append(
                    {
                        "signo_id": s["id"],
                        "codigo": s["codigo"],
                        "nombre": s["nombre"],
                        "sistema": s["sistema"],
                        "confianza": 0.85,
                    }
                )
        return result

    def generar_embedding(self, texto: str) -> list[float]:
        url = f"{_GEMINI_BASE}/models/{settings.gemini_embedding_model}:embedContent"
        payload = {
            "model": f"models/{settings.gemini_embedding_model}",
            "content": {"parts": [{"text": texto}]},
            "outputDimensionality": 1536,
        }
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(url, headers=self._headers(), json=payload)
            resp.raise_for_status()
            data = resp.json()
        values = data["embedding"]["values"]
        return [float(v) for v in values]

    def redactar_respuesta_rag(
        self,
        pregunta_saneada: str,
        fragmentos: list[dict[str, Any]],
    ) -> str:
        contexto = "\n\n".join(
            (
                f"[fragmento_id={f['fragmento_id']} | "
                f"{f['ficha_titulo']} p.{f['pagina']}]\n{f['texto']}"
            )
            for f in fragmentos
        )
        prompt = (
            "Responde en español de forma concisa y clínica SOLO usando los fragmentos provistos. "
            "No calcules dosis ni inventes información fuera de los fragmentos. "
            "Cita siempre la fuente y página.\n\n"
            f"Fragmentos:\n{contexto}\n\nConsulta:\n{pregunta_saneada}"
        )
        return self._generate_text(prompt, temperature=0.1)

    def _generate_text(self, prompt: str, *, temperature: float) -> str:
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": temperature, "maxOutputTokens": 600},
        }
        models_to_try = list(
            dict.fromkeys(
                [
                    settings.gemini_generation_model,
                    "gemini-flash-lite-latest",
                    "gemini-3.8-flash",
                ]
            )
        )

        last_resp: httpx.Response | None = None
        last_exc: Exception | None = None
        with httpx.Client(timeout=12.0) as client:
            for model in models_to_try:
                url = f"{_GEMINI_BASE}/models/{model}:generateContent"
                for attempt in range(2):
                    try:
                        resp = client.post(url, headers=self._headers(), json=payload)
                    except httpx.TimeoutException as exc:
                        last_exc = exc
                        break
                    last_resp = resp
                    if resp.status_code == 200:
                        data = resp.json()
                        return str(data["candidates"][0]["content"]["parts"][0]["text"]).strip()
                    if resp.status_code in {429, 503} and attempt == 0:
                        time.sleep(0.8)
                        continue
                    break
        if last_resp is not None:
            last_resp.raise_for_status()
        if last_exc is not None:
            raise last_exc
        raise RuntimeError("No se obtuvo respuesta válida de Gemini API.")
