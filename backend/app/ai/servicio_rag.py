"""Servicio RAG con pgvector coseno, umbral >= 0.75 y validación de fragmento_id (PI-03)."""

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.ai.factory import get_ai_provider
from app.core.audit import registrar_auditoria
from app.core.config import settings
from app.core.pii_filter import sanear_pii
from app.db.models import Caso, ChatMensaje

_NO_EVIDENCE_MSG = (
    "No existe respaldo clínico suficiente en la base documental indexada (similitud < 0.75) "
    "para responder con certeza. Revisa las fichas publicadas o reformula la consulta."
)


def consultar_rag(db: Session, caso: Caso, pregunta: str) -> dict[str, Any]:
    """Ejecuta búsqueda vectorial pgvector sobre fichas publicadas y redacta respuesta citada."""
    pregunta_saneada = sanear_pii(pregunta.strip())
    provider = get_ai_provider()
    query_vec = provider.generar_embedding(pregunta_saneada)
    vec_literal = "[" + ",".join(str(x) for x in query_vec) + "]"

    rows = db.execute(
        text(
            """
            SELECT ff.id AS fragmento_id,
                   ff.texto AS texto,
                   f.id AS ficha_id,
                   f.pagina AS pagina,
                   e.nombre AS ficha_titulo,
                   fu.titulo AS fuente_titulo,
                   fu.autor AS fuente_autor,
                   (1 - (ff.embedding <=> CAST(:qvec AS vector))) AS similitud
            FROM ficha_fragmentos ff
            JOIN fichas f ON ff.ficha_id = f.id
            JOIN enfermedades e ON f.enfermedad_id = e.id
            JOIN fuentes fu ON f.fuente_id = fu.id
            WHERE f.estado = 'publicada'
              AND ff.embedding_modelo = :modelo
            ORDER BY ff.embedding <=> CAST(:qvec AS vector) ASC
            LIMIT :top_k
            """
        ),
        {
            "qvec": vec_literal,
            "modelo": settings.embedding_model_name,
            "top_k": settings.rag_top_k,
        },
    ).mappings().all()

    threshold = float(settings.rag_similarity_threshold)
    relevantes = [dict(r) for r in rows if float(r["similitud"]) >= threshold]

    db.add(
        ChatMensaje(
            caso_id=caso.id,
            autor="usuario",
            contenido=pregunta_saneada,
            citas=[],
            sin_respaldo=False,
        )
    )

    if not relevantes:
        respuesta_msg = ChatMensaje(
            caso_id=caso.id,
            autor="asistente",
            contenido=_NO_EVIDENCE_MSG,
            citas=[],
            sin_respaldo=True,
        )
        db.add(respuesta_msg)
        registrar_auditoria(
            db,
            usuario_id=caso.usuario_id,
            accion="RAG_NO_EVIDENCE",
            entidad="chat_mensajes",
            detalle={"caso_id": str(caso.id)},
        )
        db.commit()
        db.refresh(respuesta_msg)
        return {
            "id": respuesta_msg.id,
            "autor": "asistente",
            "contenido": respuesta_msg.contenido,
            "citas": [],
            "sin_respaldo": True,
            "creado_en": respuesta_msg.creado_en,
        }

    texto_respuesta = provider.redactar_respuesta_rag(pregunta_saneada, relevantes)
    citas = [
        {
            "fragmento_id": int(r["fragmento_id"]),
            "ficha_id": int(r["ficha_id"]),
            "fuente": r["fuente_titulo"],
            "autor": r["fuente_autor"],
            "pagina": r["pagina"],
            "similitud": round(float(r["similitud"]), 4),
        }
        for r in relevantes
    ]
    respuesta_msg = ChatMensaje(
        caso_id=caso.id,
        autor="asistente",
        contenido=texto_respuesta,
        citas=citas,
        sin_respaldo=False,
    )
    db.add(respuesta_msg)
    registrar_auditoria(
        db,
        usuario_id=caso.usuario_id,
        accion="RAG_ANSWERED",
        entidad="chat_mensajes",
        detalle={"caso_id": str(caso.id), "citas": [c["fragmento_id"] for c in citas]},
    )
    db.commit()
    db.refresh(respuesta_msg)
    return {
        "id": respuesta_msg.id,
        "autor": "asistente",
        "contenido": respuesta_msg.contenido,
        "citas": citas,
        "sin_respaldo": False,
        "creado_en": respuesta_msg.creado_en,
    }
