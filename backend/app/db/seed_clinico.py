"""Semilla idempotente de catálogo clínico felino basado en Muñoz Rascón et al. (2015)."""

from decimal import Decimal

from sqlalchemy import select, text

from app.ai.adapter_mock import deterministic_embedding_1536
from app.core.config import settings
from app.db.models import (
    DosisReferencia,
    Enfermedad,
    EnfermedadSigno,
    Ficha,
    FichaFragmento,
    Fuente,
    Medicamento,
    Signo,
    Usuario,
)
from app.db.session import SessionLocal

SIGNOS_BASE = [
    ("DISURIA", "Disuria (dolor al orinar)", "urinario"),
    ("ESTRANGURIA", "Estranguria (esfuerzo al orinar)", "urinario"),
    ("HEMATURIA", "Hematuria (sangre en orina)", "urinario"),
    ("ANURIA", "Anuria (ausencia de micción)", "urinario"),
    ("GLOBO_VESICAL", "Globo vesical palpable y tenso", "urinario"),
    ("VOMITOS", "Vómitos", "digestivo"),
    ("DIARREA_HEMORRAGICA", "Diarrea hemorrágica", "digestivo"),
    ("DISNEA", "Disnea / dificultad respiratoria", "respiratorio"),
    ("SECRECION_NASAL", "Secreción nasal mucopurulenta", "respiratorio"),
    ("ESTORNUDOS", "Estornudos frecuentes", "respiratorio"),
    ("FIEBRE", "Fiebre (> 39.2 °C)", "general"),
    ("HIPOTERMIA", "Hipotermia (< 37.5 °C)", "general"),
    ("LETARGICO", "Letargia / postración", "general"),
    ("ANOREXIA", "Anorexia / inapetencia", "general"),
    ("PERDIDA_PESO", "Pérdida de peso progresiva", "general"),
    ("POLIDIPSIA", "Polidipsia (aumento de sed)", "renal_metabolico"),
    ("POLIURIA", "Poliuria (aumento de micción)", "renal_metabolico"),
    ("MUCOSAS_PALIDAS", "Mucosas pálidas", "cardiovascular"),
]

FICHAS_REALES = [
    {
        "codigo": "FLUTD",
        "nombre": "Enfermedad del Tracto Urinario Inferior Felino (FLUTD / Obstrucción Uretral)",
        "es_emergencia": True,
        "pagina": "142",
        "reglas": [
            ("HEMATURIA", Decimal("0.850")),
            ("ESTRANGURIA", Decimal("0.900")),
            ("DISURIA", Decimal("0.850")),
            ("GLOBO_VESICAL", Decimal("0.950")),
            ("ANURIA", Decimal("0.900")),
        ],
        "contenido": (
            "La enfermedad del tracto urinario inferior felino (FLUTD) engloba patologías "
            "asociadas al tracto urinario inferior en gatos, con factores de riesgo como edad "
            "2-5 años, macho castrado, deshidratación, obesidad y estrés (cistitis idiopática).\n"
            "Signos clínicos: hematuria, polaquiuria, estranguria, periuria y lamido urogenital. "
            "En obstrucción uretral: vejiga distendida, turgente y dolorosa (globo vesical), "
            "material mucoso-cristalino protruyendo desde la uretra peneana y signos de "
            "insuficiencia renal aguda posrenal con depresión o shock.\n"
            "Diagnóstico: anamnesis, palpación vesical, análisis y cultivo de orina, "
            "hemograma, bioquímica con electrolitos (vigilar hiperpotasemia) y radiografía."
        ),
    },
    {
        "codigo": "UROLITIASIS",
        "nombre": "Urolitiasis Felina (Estruvita / Oxalato Cálcico)",
        "es_emergencia": True,
        "pagina": "140-141",
        "reglas": [
            ("DISURIA", Decimal("0.850")),
            ("ESTRANGURIA", Decimal("0.800")),
            ("HEMATURIA", Decimal("0.850")),
            ("ANURIA", Decimal("0.600")),
        ],
        "contenido": (
            "Formación de urolitos (cálculos policristalinos) en las vías urinarias del gato, "
            "principalmente estruvita (pH neutro a alcalino) u oxalato cálcico (pH ácido a "
            "neutro, gatos de interior esterilizados).\n"
            "Sintomatología dependiente de localización y tamaño: polaquiuria, disuria, "
            "estranguria, hematuria, orina turbia con mal olor y, si existe obstrucción "
            "uretral, signos de insuficiencia renal aguda posrenal.\n"
            "Diagnóstico: análisis y sedimento de orina, sondaje urinario, radiografía y "
            "ecografía; manejo médico dietético en estruvita o extracción en oxalato."
        ),
    },
    {
        "codigo": "IRA_POSRENAL",
        "nombre": "Insuficiencia Renal Aguda (IRA) Posrenal Felina",
        "es_emergencia": True,
        "pagina": "135",
        "reglas": [
            ("ANURIA", Decimal("0.950")),
            ("GLOBO_VESICAL", Decimal("0.900")),
            ("DISURIA", Decimal("0.750")),
            ("LETARGICO", Decimal("0.700")),
            ("VOMITOS", Decimal("0.650")),
        ],
        "contenido": (
            "La insuficiencia renal aguda posrenal en el gato se produce por retención de orina "
            "y obstrucción de vías urinarias (cálculos, coágulos, tapones mucosos o tumores).\n"
            "Signos clínicos: anuria u oliguria, disuria, estranguria, globo vesical palpable, "
            "hematuria, deshidratación, signos digestivos (vómitos) y depresión.\n"
            "Diagnóstico de urgencia: elevación marcada de urea, creatinina y potasio (K) "
            "con acidosis metabólica; requiere desobstrucción y restablecer perfusión renal."
        ),
    },
    {
        "codigo": "RESPIRATORIA_VIRICA",
        "nombre": "Enfermedad Respiratoria Vírica Felina (HVF-1 / Calicivirus)",
        "es_emergencia": False,
        "pagina": "70-71",
        "reglas": [
            ("SECRECION_NASAL", Decimal("0.900")),
            ("ESTORNUDOS", Decimal("0.850")),
            ("FIEBRE", Decimal("0.750")),
            ("ANOREXIA", Decimal("0.700")),
            ("DISNEA", Decimal("0.600")),
        ],
        "contenido": (
            "Enfermedad respiratoria vírica felina causada principalmente por virus herpes "
            "felino tipo 1 (HVF-1) y calicivirus felino (CVF), con coinfecciones frecuentes "
            "por Bordetella bronchiseptica o Chlamydophila felis en agrupaciones de gatos.\n"
            "Signos clínicos: rinitis, secreción nasal, estornudos, conjuntivitis, estomatitis, "
            "fiebre y anorexia grave en HVF-1; duración habitual de 5 a 10 días.\n"
            "Diagnóstico y manejo: altamente contagiosa, confirmación por PCR en HVF-1, "
            "antibioterapia dirigida si hay agente bacteriano secundario y profilaxis vacunal."
        ),
    },
    {
        "codigo": "PANLEUCOPENIA",
        "nombre": "Panleucopenia Felina (Parvovirus Felino)",
        "es_emergencia": True,
        "pagina": "71",
        "reglas": [
            ("LETARGICO", Decimal("0.850")),
            ("FIEBRE", Decimal("0.800")),
            ("ANOREXIA", Decimal("0.850")),
            ("VOMITOS", Decimal("0.850")),
            ("DIARREA_HEMORRAGICA", Decimal("0.900")),
            ("HIPOTERMIA", Decimal("0.700")),
        ],
        "contenido": (
            "La panleucopenia felina es una enfermedad vírica muy infecciosa causada por un "
            "parvovirus con afinidad por tejido linfoide, médula ósea y epitelio de criptas "
            "intestinales, cursando con enteritis, panleucopenia y alta mortalidad.\n"
            "Signos clínicos iniciales: letargo, fiebre y anorexia con sed aparente pero rechazo "
            "al agua, seguidos de vómitos, diarrea hemorrágica y posible hipotermia terminal.\n"
            "Prevención: inmunización mediante vacuna trivalente felina a partir de las 8 semanas."
        ),
    },
]


def seed_signos_base() -> None:
    """Siembra el catálogo base de signos clínicos felinos de forma idempotente."""
    with SessionLocal() as db:
        for codigo, nombre, sistema in SIGNOS_BASE:
            db.execute(
                text(
                    """
                    INSERT INTO signos (codigo, nombre, sistema)
                    VALUES (:codigo, :nombre, :sistema)
                    ON CONFLICT (codigo) DO NOTHING
                    """
                ),
                {"codigo": codigo, "nombre": nombre, "sistema": sistema},
            )
        db.commit()


def seed_base_clinica_completa() -> None:
    """Siembra signos, fuente real, 5 enfermedades, fichas publicadas y fragmentos pgvector."""
    seed_signos_base()
    with SessionLocal() as db:
        admin = db.scalar(select(Usuario).where(Usuario.email == settings.seed_admin_email.lower()))
        demo = db.scalar(select(Usuario).where(Usuario.email == settings.seed_demo_email.lower()))
        if admin is None or demo is None:
            raise RuntimeError("Ejecuta primero `python -m app.db.seed` para crear usuarios base.")

        fuente = db.scalar(
            select(Fuente).where(Fuente.titulo == "Manual clínico del perro y el gato")
        )
        if fuente is None:
            fuente = Fuente(
                titulo="Manual clínico del perro y el gato",
                autor="Muñoz Rascón, P. et al. (Coords.)",
                edicion="Elsevier España, 2015",
                tipo="libro",
            )
            db.add(fuente)
            db.flush()

        signos_map = {s.codigo: s.id for s in db.scalars(select(Signo)).all()}

        for item in FICHAS_REALES:
            enf = db.scalar(select(Enfermedad).where(Enfermedad.codigo == item["codigo"]))
            if enf is None:
                enf = Enfermedad(
                    codigo=str(item["codigo"]),
                    nombre=str(item["nombre"]),
                    es_emergencia=bool(item["es_emergencia"]),
                )
                db.add(enf)
                db.flush()

            for sig_code, peso in item["reglas"]:  # type: ignore[attr-defined]
                sid = signos_map[sig_code]
                exists_rule = db.get(EnfermedadSigno, (enf.id, sid))
                if exists_rule is None:
                    db.add(EnfermedadSigno(enfermedad_id=enf.id, signo_id=sid, peso_regla=peso))

            ficha = db.scalar(
                select(Ficha).where(Ficha.enfermedad_id == enf.id, Ficha.estado == "publicada")
            )
            if ficha is None:
                ficha = Ficha(
                    enfermedad_id=enf.id,
                    version=1,
                    contenido=str(item["contenido"]),
                    fuente_id=fuente.id,
                    pagina=str(item["pagina"]),
                    estado="publicada",
                    redactor_id=admin.id,
                    revisor_id=demo.id,
                )
                db.add(ficha)
                db.flush()

                paragraphs = [p.strip() for p in str(item["contenido"]).split("\n") if p.strip()]
                for orden, para in enumerate(paragraphs, start=1):
                    db.add(
                        FichaFragmento(
                            ficha_id=ficha.id,
                            orden=orden,
                            texto=para,
                            embedding=deterministic_embedding_1536(para),
                            embedding_modelo=settings.embedding_model_name,
                        )
                    )

        MEDICAMENTOS_BASE = [
            {
                "nombre_comercial": "Amoxicilina + Ácido Clavulánico Susp. 50 mg/mL",
                "principio_activo": "Amoxicilina / Ácido Clavulánico",
                "registro_sag": "SAG-VET-2015-001",
                "concentracion_mg_ml": Decimal("50.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO",
                "dosis_min": Decimal("12.5000"),
                "dosis_max": Decimal("25.0000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Doxiciclina Vet 20 mg/mL",
                "principio_activo": "Doxiciclina",
                "registro_sag": "SAG-VET-2015-002",
                "concentracion_mg_ml": Decimal("20.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO",
                "dosis_min": Decimal("5.0000"),
                "dosis_max": Decimal("10.0000"),
                "unidad": "mg/kg",
            },
        ]
        for med_data in MEDICAMENTOS_BASE:
            med = db.scalar(
                select(Medicamento).where(Medicamento.registro_sag == med_data["registro_sag"])
            )
            if med is None:
                med = Medicamento(
                    nombre_comercial=str(med_data["nombre_comercial"]),
                    principio_activo=str(med_data["principio_activo"]),
                    registro_sag=str(med_data["registro_sag"]),
                    concentracion_mg_ml=med_data["concentracion_mg_ml"],
                    condicion_venta=str(med_data["condicion_venta"]),
                    activo=True,
                )
                db.add(med)
                db.flush()
                db.add(
                    DosisReferencia(
                        medicamento_id=med.id,
                        fuente_id=fuente.id,
                        via=str(med_data["via"]),
                        dosis_min=med_data["dosis_min"],
                        dosis_max=med_data["dosis_max"],
                        unidad=str(med_data["unidad"]),
                    )
                )

        db.commit()
    print(f"SEED_CLINICO_OK: {len(SIGNOS_BASE)} signos y {len(FICHAS_REALES)} fichas publicadas.")


if __name__ == "__main__":
    seed_base_clinica_completa()
