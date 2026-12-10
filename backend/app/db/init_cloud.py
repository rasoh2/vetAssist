"""Bootstrap idempotente de base de datos para despliegue en la nube (Neon + Render).

Ejecutar desde backend/:
    python -m app.db.init_cloud
"""

from decimal import Decimal
from pathlib import Path

from alembic.config import Config
from sqlalchemy import select, text

from alembic import command
from app.ai.factory import get_ai_provider
from app.core.config import PROJECT_ROOT, settings
from app.core.security import hash_password
from app.db.models import CargaDatos, Caso, CasoSigno, Ficha, FichaFragmento, Signo, Usuario
from app.db.seed import seed_initial_users
from app.db.seed_clinico import seed_base_clinica_completa
from app.db.session import SessionLocal
from app.domain.sag_csv import importar_sag_csv

EXTRA_CLINICOS = [
    ("dr.andres@vetassist.cl", "Dr. Andrés Valdivia", "veterinario"),
    ("tec.carla@vetassist.cl", "Téc. Vet. Carla Mendoza", "enfermero"),
    ("tec.diego@vetassist.cl", "Téc. Vet. Diego Fuentes", "enfermero"),
]

DEMO_PATIENTS = [
    {
        "nombre": "Milo",
        "sexo": "macho",
        "esterilizado": True,
        "tutor_nombre": "Camila Rojas",
        "tutor_contacto": "+56 9 7412 8831",
        "tipo": "emergencia",
        "peso_kg": Decimal("4.60"),
        "texto_libre": (
            "Gato macho castrado con dolor al orinar, esfuerzo marcado, "
            "globo vesical tenso y horas sin orinar."
        ),
        "signos": ["DISURIA", "ESTRANGURIA", "HEMATURIA", "GLOBO_VESICAL", "ANURIA"],
    },
    {
        "nombre": "Luna",
        "sexo": "hembra",
        "esterilizado": True,
        "tutor_nombre": "Felipe Contreras",
        "tutor_contacto": "+56 9 6320 4419",
        "tipo": "consulta",
        "peso_kg": Decimal("3.85"),
        "texto_libre": (
            "Orina turbia con sangre, disuria y esfuerzo frecuente en la caja sanitaria."
        ),
        "signos": ["DISURIA", "ESTRANGURIA", "HEMATURIA"],
    },
    {
        "nombre": "Simba",
        "sexo": "macho",
        "esterilizado": False,
        "tutor_nombre": "Valentina Muñoz",
        "tutor_contacto": "+56 9 9185 2204",
        "tipo": "emergencia",
        "peso_kg": Decimal("5.10"),
        "texto_libre": (
            "Anuria desde ayer, globo vesical palpable, letargia y dos episodios de vómitos."
        ),
        "signos": ["ANURIA", "GLOBO_VESICAL", "LETARGICO", "VOMITOS"],
    },
    {
        "nombre": "Nala",
        "sexo": "hembra",
        "esterilizado": True,
        "tutor_nombre": "Matías Silva",
        "tutor_contacto": "+56 9 8541 7760",
        "tipo": "consulta",
        "peso_kg": Decimal("3.20"),
        "texto_libre": (
            "Estornudos frecuentes, secreción nasal mucopurulenta, fiebre e inapetencia."
        ),
        "signos": ["SECRECION_NASAL", "ESTORNUDOS", "FIEBRE", "ANOREXIA"],
    },
    {
        "nombre": "Tomás",
        "sexo": "macho",
        "esterilizado": False,
        "tutor_nombre": "Francisca Herrera",
        "tutor_contacto": "+56 9 5209 3318",
        "tipo": "emergencia",
        "peso_kg": Decimal("2.75"),
        "texto_libre": (
            "Cachorro febril muy decaído, rechazo al alimento, vómitos y diarrea hemorrágica."
        ),
        "signos": ["LETARGICO", "FIEBRE", "ANOREXIA", "VOMITOS", "DIARREA_HEMORRAGICA"],
    },
]


def _run_migrations() -> None:
    alembic_ini = Path(__file__).resolve().parents[2] / "alembic.ini"
    cfg = Config(str(alembic_ini))
    cfg.set_main_option("script_location", str(alembic_ini.parent / "alembic"))
    command.upgrade(cfg, "head")


def _seed_extra_clinicians() -> None:
    pwd_hash = hash_password(settings.seed_demo_password)
    with SessionLocal() as db:
        for email, nombre, perfil in EXTRA_CLINICOS:
            db.execute(
                text(
                    """
                    INSERT INTO usuarios (
                        email, nombre, password_hash, rol_id, perfil_clinico, activo
                    )
                    VALUES (:email, :nombre, :pwd_hash, 1, :perfil, true)
                    ON CONFLICT (email) DO NOTHING
                    """
                ),
                {"email": email, "nombre": nombre, "pwd_hash": pwd_hash, "perfil": perfil},
            )
        db.commit()


def _seed_demo_patients_if_empty() -> None:
    with SessionLocal() as db:
        existing = db.execute(text("SELECT count(*) FROM pacientes")).scalar()
        if existing and int(existing) > 0:
            return
        demo_u = db.scalar(
            select(Usuario).where(Usuario.email == settings.seed_demo_email.lower().strip())
        )
        if demo_u is None:
            return
        signos_map = {s.codigo: s.id for s in db.scalars(select(Signo)).all()}
        for item in DEMO_PATIENTS:
            pac_id = db.execute(
                text(
                    """
                    INSERT INTO pacientes (
                        nombre, sexo, esterilizado, tutor_nombre,
                        tutor_contacto_cifrado, creado_por
                    )
                    VALUES (
                        :nombre, :sexo, :esterilizado, :tutor_nombre,
                        pgp_sym_encrypt(:tutor_contacto, :key, 'cipher-algo=aes256'),
                        :creado_por
                    )
                    RETURNING id
                    """
                ),
                {
                    "nombre": item["nombre"],
                    "sexo": item["sexo"],
                    "esterilizado": item["esterilizado"],
                    "tutor_nombre": item["tutor_nombre"],
                    "tutor_contacto": item["tutor_contacto"],
                    "key": settings.pgcrypto_key,
                    "creado_por": str(demo_u.id),
                },
            ).scalar()

            caso = Caso(
                paciente_id=pac_id,
                usuario_id=demo_u.id,
                tipo=str(item["tipo"]),
                estado="abierto",
                peso_kg=item["peso_kg"],
                texto_libre=str(item["texto_libre"]),
                anamnesis={"modo": item["tipo"]},
            )
            db.add(caso)
            db.flush()
            for sig_code in item["signos"]:  # type: ignore[attr-defined]
                db.add(
                    CasoSigno(
                        caso_id=caso.id,
                        signo_id=signos_map[sig_code],
                        valor="presente",
                        origen="guiado",
                    )
                )
        db.commit()


def _import_sag_if_present() -> None:
    candidates = [
        Path("/app/docs/referencias/BusquedaMedicamentosExcel.xls"),
        PROJECT_ROOT / "docs" / "referencias" / "BusquedaMedicamentosExcel.xls",
    ]
    xls_path = next((p for p in candidates if p.is_file()), None)
    if xls_path is None:
        return
    with SessionLocal() as db:
        already = db.scalar(
            select(CargaDatos).where(
                CargaDatos.archivo_nombre == xls_path.name,
                CargaDatos.estado == "completada",
            )
        )
        if already is not None:
            return
        admin = db.scalar(
            select(Usuario).where(Usuario.email == settings.seed_admin_email.lower().strip())
        )
        if admin is None:
            return
        importar_sag_csv(
            db,
            usuario_id=admin.id,
            filename=xls_path.name,
            raw_bytes=xls_path.read_bytes(),
        )


def _reindex_pending_if_gemini() -> None:
    if settings.ai_provider_mode != "gemini" or not settings.gemini_api_key.strip():
        return
    provider = get_ai_provider()
    with SessionLocal() as db:
        frags = db.scalars(
            select(FichaFragmento)
            .join(Ficha, FichaFragmento.ficha_id == Ficha.id)
            .where(
                Ficha.estado == "publicada",
                FichaFragmento.embedding_modelo != settings.embedding_model_name,
            )
        ).all()
        if not frags:
            return
        for fr in frags:
            fr.embedding = provider.generar_embedding(fr.texto)
            fr.embedding_modelo = settings.embedding_model_name
        db.commit()
        print(f"GEMINI_REINDEX_OK: {len(frags)} fragmentos nuevos indexados en pgvector.")


def init_cloud() -> None:
    _run_migrations()
    seed_initial_users()
    _seed_extra_clinicians()
    seed_base_clinica_completa()
    _seed_demo_patients_if_empty()
    _import_sag_if_present()
    _reindex_pending_if_gemini()
    print("INIT_CLOUD_OK: migraciones, usuarios, fichas, pacientes y SAG verificados.")


if __name__ == "__main__":
    init_cloud()
