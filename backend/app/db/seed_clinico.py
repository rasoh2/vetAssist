# ruff: noqa: E501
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
    ("DIARREA", "Diarrea no hemorrágica", "digestivo"),
    ("DOLOR_ABDOMINAL", "Dolor abdominal agudo", "digestivo"),
    ("DISTENSION_ABDOMINAL", "Distensión abdominal / ascitis", "digestivo"),
    ("ICTERICIA", "Ictericia (mucosas amarillas)", "digestivo"),
    ("DISNEA", "Disnea / dificultad respiratoria", "respiratorio"),
    ("SECRECION_NASAL", "Secreción nasal mucopurulenta", "respiratorio"),
    ("ESTORNUDOS", "Estornudos frecuentes", "respiratorio"),
    ("TOS", "Tos / sibilancias respiratorias", "respiratorio"),
    ("FIEBRE", "Fiebre (> 39.2 °C)", "general"),
    ("HIPOTERMIA", "Hipotermia (< 37.5 °C)", "general"),
    ("LETARGICO", "Letargia / postración", "general"),
    ("ANOREXIA", "Anorexia / inapetencia", "general"),
    ("PERDIDA_PESO", "Pérdida de peso progresiva", "general"),
    ("HALITOSIS_ULCERAS", "Halitosis / úlceras orales o gingivitis", "general"),
    ("LINFADENOPATIA", "Linfadenopatía (ganglios aumentados)", "general"),
    ("POLIDIPSIA", "Polidipsia (aumento de sed)", "renal_metabolico"),
    ("POLIURIA", "Poliuria (aumento de micción)", "renal_metabolico"),
    ("POLIFAGIA", "Polifagia (aumento marcado de apetito)", "renal_metabolico"),
    ("MUCOSAS_PALIDAS", "Mucosas pálidas", "cardiovascular"),
    ("SOPLO_CARDIACO", "Soplo cardíaco / ritmo de galope", "cardiovascular"),
    ("TAQUICARDIA", "Taquicardia / hiperactividad", "cardiovascular"),
    ("ALOPECIA_LESIONES", "Alopecia circular / descamación / prurito", "dermatologico"),
    ("OTORREA_PRURITO_OTICO", "Secreción ótica / sacudida de cabeza", "dermatologico"),
    ("CONVULSIONES_TEMBLORES", "Convulsiones / temblores / ataxia", "neurologico"),
    ("HIPERSALIVACION", "Hipersalivación / ptialismo", "neurologico"),
    ("SECRECION_OCULAR", "Secreción ocular / ojo rojo / quemosis", "oftalmologico"),
]

FICHAS_REALES = [
    # --- URINARIO Y RENAL ---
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
        "codigo": "ERC_FELINA",
        "nombre": "Enfermedad Renal Crónica (ERC) Felina — Estadios IRIS",
        "es_emergencia": False,
        "pagina": "136-137",
        "reglas": [
            ("POLIDIPSIA", Decimal("0.900")),
            ("POLIURIA", Decimal("0.900")),
            ("PERDIDA_PESO", Decimal("0.850")),
            ("ANOREXIA", Decimal("0.800")),
            ("VOMITOS", Decimal("0.700")),
            ("HALITOSIS_ULCERAS", Decimal("0.750")),
            ("MUCOSAS_PALIDAS", Decimal("0.650")),
        ],
        "contenido": (
            "La enfermedad renal crónica (ERC) felina se clasifica según IRIS por creatinina "
            "plasmática (Estadio I <1,6; II 1,6-2,8; III 2,9-5; IV >5 mg/dl), proteinuria "
            "(UPC >0,4 en gatos) e hipertensión arterial (PAS >160 mmHg).\n"
            "Signos clínicos más comunes en el gato: poliuria-polidipsia (PU/PD), anorexia, "
            "vómitos, pérdida de peso y condición corporal, palidez de mucosas por anemia no "
            "regenerativa, úlceras bucales, halitosis urémica, debilidad muscular y ceguera aguda.\n"
            "Manejo basado en evidencia: dieta renal en estadios III-IV, control de hiperfosfatemia, "
            "IECA (benazepril) si UPC >0,4, control de hipertensión (amlodipino), suplemento de potasio y fluidos."
        ),
    },
    {
        "codigo": "ITU_CISTITIS",
        "nombre": "Infección del Tracto Urinario (Cistitis / Pielonefritis) Felina",
        "es_emergencia": False,
        "pagina": "138",
        "reglas": [
            ("DISURIA", Decimal("0.850")),
            ("ESTRANGURIA", Decimal("0.800")),
            ("HEMATURIA", Decimal("0.800")),
            ("FIEBRE", Decimal("0.600")),
            ("DOLOR_ABDOMINAL", Decimal("0.600")),
        ],
        "contenido": (
            "Infección del tracto urinario (ITU) abarcando cistitis aguda o crónica, uretritis "
            "y pielonefritis en gatos, a menudo secundaria a litiasis, diabetes o ERC.\n"
            "Signos clínicos: disuria, polaquiuria, periuria, estranguria con o sin hematuria, "
            "vejiga pequeña y dolorosa en cistitis, orina turbia maloliente; en pielonefritis "
            "aguda destaca fiebre, dolor sublumbar y mal estado general.\n"
            "Diagnóstico y tratamiento: tira y sedimento urinario (piuria, hematuria, bacterias), "
            "cultivo con antibiograma y antibioterapia dirigida (8-10 días en cistitis aguda; >1 mes en pielonefritis)."
        ),
    },
    # --- INFECCIOSAS FELINAS ---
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
            ("HALITOSIS_ULCERAS", Decimal("0.550")),
            ("SECRECION_OCULAR", Decimal("0.750")),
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
        "pagina": "71-72",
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
            "Manejo y prevención: rehidratación electrolítica, antieméticos, antibióticos de "
            "amplio espectro para infecciones secundarias e inmunización vacunal desde las 8 semanas."
        ),
    },
    {
        "codigo": "PIF_FELINA",
        "nombre": "Peritonitis Infecciosa Felina (PIF — Forma Húmeda y Seca)",
        "es_emergencia": True,
        "pagina": "72-73",
        "reglas": [
            ("FIEBRE", Decimal("0.850")),
            ("DISTENSION_ABDOMINAL", Decimal("0.900")),
            ("PERDIDA_PESO", Decimal("0.800")),
            ("ANOREXIA", Decimal("0.800")),
            ("ICTERICIA", Decimal("0.750")),
            ("DISNEA", Decimal("0.700")),
            ("LETARGICO", Decimal("0.750")),
        ],
        "contenido": (
            "La peritonitis infecciosa felina (PIF) es producida por un coronavirus felino (FCoV) "
            "que se replica en macrófagos desencadenando vasculitis inmunológica en dos formas: "
            "exudativa (húmeda, en cavidades) y no exudativa (seca, en órganos diana).\n"
            "Signos clínicos: fiebre crónica que no responde, anorexia, depresión y pérdida de peso "
            "inexplicable; distensión abdominal por derrame o disnea por derrame pleural; ictericia, "
            "hepatomegalia, uveítis, linfadenopatía mesentérica y signos neurológicos progresivos.\n"
            "Diagnóstico sugerente: tríada de hiperglobulinemia policlonal, linfopenia y título FCoV "
            ">160, líquido de derrame piogranulomatoso (proteína >3,5 g/dl, densidad >1.030) y RT-PCR."
        ),
    },
    {
        "codigo": "FIV_FELINA",
        "nombre": "Inmunodeficiencia Felina (FIV)",
        "es_emergencia": False,
        "pagina": "73-75",
        "reglas": [
            ("PERDIDA_PESO", Decimal("0.800")),
            ("FIEBRE", Decimal("0.750")),
            ("LINFADENOPATIA", Decimal("0.850")),
            ("HALITOSIS_ULCERAS", Decimal("0.850")),
            ("ANOREXIA", Decimal("0.750")),
            ("SECRECION_NASAL", Decimal("0.550")),
            ("MUCOSAS_PALIDAS", Decimal("0.550")),
        ],
        "contenido": (
            "La inmunodeficiencia felina (FIV) es causada por un lentivirus con tropismo por "
            "linfocitos T y macrófagos, transmitido principalmente por saliva en mordeduras "
            "(mayor incidencia en machos adultos no castrados con acceso al exterior).\n"
            "Signos clínicos: tras una fase latente prolongada aparecen enfermedades recurrentes "
            "o persistentes: malestar, pérdida de peso, inapetencia, fiebre, linfadenopatía, "
            "gingivitis, rinitis, anemia, uveítis, piodermas y alteraciones neurológicas.\n"
            "Diagnóstico y manejo: serología ELISA (repetir tras los 6 meses en gatitos por "
            "anticuerpos maternos), PCR y testar simultáneamente FeLV; confinar y controlar infecciones oportunistas."
        ),
    },
    {
        "codigo": "FELV_FELINA",
        "nombre": "Leucemia Felina (FeLV)",
        "es_emergencia": False,
        "pagina": "75-78",
        "reglas": [
            ("LETARGICO", Decimal("0.800")),
            ("FIEBRE", Decimal("0.750")),
            ("ANOREXIA", Decimal("0.800")),
            ("PERDIDA_PESO", Decimal("0.850")),
            ("MUCOSAS_PALIDAS", Decimal("0.800")),
            ("LINFADENOPATIA", Decimal("0.800")),
        ],
        "contenido": (
            "La leucemia felina (FeLV) es producida por un retrovirus presente en saliva, lágrimas, "
            "orina y heces, transmitido por contacto estrecho directo entre gatos. Se recomienda "
            "investigar simultáneamente FeLV y FIV en todo gato con clínica recurrente.\n"
            "Signos clínicos: deterioro progresivo con fiebre, letargia, pérdida de apetito y de peso, "
            "linfadenopatía, infecciones respiratorias/cutáneas/intestinales concurrentes; anemia en "
            "un 25% de los gatos infectados y neoplasias (linfoma principalmente) en un 15%.\n"
            "Diagnóstico y manejo: ELISA (antígeno p27 en plasma), IFA/RT-PCR en sangre o médula ósea; "
            "aislar gatos positivos, mantener en interior, evitar carnes crudas y revisar cada 6 meses."
        ),
    },
    # --- CARDIORRESPIRATORIO FELINO ---
    {
        "codigo": "CMH_FELINA",
        "nombre": "Cardiomiopatía Hipertrófica Felina (CMH / Tromboembolismo)",
        "es_emergencia": True,
        "pagina": "115-116",
        "reglas": [
            ("SOPLO_CARDIACO", Decimal("0.950")),
            ("DISNEA", Decimal("0.900")),
            ("TAQUICARDIA", Decimal("0.800")),
            ("LETARGICO", Decimal("0.700")),
            ("MUCOSAS_PALIDAS", Decimal("0.650")),
        ],
        "contenido": (
            "La cardiomiopatía hipertrófica (CMH) es la cardiopatía adquirida más frecuente del gato, "
            "caracterizada por hipertrofia del ventrículo izquierdo y dilatación del atrio izquierdo "
            "(con posible movimiento anterior sistólico de la válvula mitral).\n"
            "Exploración y signos clínicos: algunos gatos permanecen asintomáticos, mientras que "
            "otros presentan soplo sistólico mitral, sonido de galope, taquipnea o disnea por edema "
            "pulmonar o derrame pleural, arritmias y tromboembolismo en el tercio posterior.\n"
            "Diagnóstico y tratamiento ISACHC: ecocardiografía, radiografía torácica y ECG; reducir "
            "estrés, oxigenoterapia en crisis, furosemida, diltiazem o betabloqueantes y toracocentesis si hay derrame."
        ),
    },
    {
        "codigo": "ASMA_FELINO",
        "nombre": "Enfermedad Bronquial / Asma Felino",
        "es_emergencia": True,
        "pagina": "124",
        "reglas": [
            ("TOS", Decimal("0.950")),
            ("DISNEA", Decimal("0.900")),
            ("LETARGICO", Decimal("0.600")),
        ],
        "contenido": (
            "El asma felino es una de las enfermedades respiratorias más comunes en gatos jóvenes "
            "y de edad media, debida a inflamación de vías respiratorias bajas agravada por alérgenos "
            "o irritantes ambientales.\n"
            "Signos clínicos: tos, sibilancias, respiración dificultosa (disnea espiratoria "
            "prolongada), letargia y empeoramiento con el estrés o el ejercicio.\n"
            "Diagnóstico y manejo: auscultación con sibilancias y sensibilidad traqueal, radiografía "
            "con engrosamiento bronquial y atrapamiento aéreo, descartar parásitos pulmonares "
            "(Aelurostrongylus); tratamiento con prednisona oral, fluticasona y salbutamol inhalados."
        ),
    },
    {
        "codigo": "DERRAME_PLEURAL",
        "nombre": "Patología Pleural Felina (Derrame Pleural / Neumotórax)",
        "es_emergencia": True,
        "pagina": "127",
        "reglas": [
            ("DISNEA", Decimal("0.950")),
            ("MUCOSAS_PALIDAS", Decimal("0.750")),
            ("LETARGICO", Decimal("0.700")),
            ("HIPOTERMIA", Decimal("0.550")),
        ],
        "contenido": (
            "Las patologías del espacio pleural (derrame pleural, neumotórax o rotura diafragmática) "
            "comprometen de forma súbita la expansión pulmonar y constituyen una urgencia respiratoria.\n"
            "Signos y examen físico: disnea de inicio súbito, sonidos respiratorios y cardíacos "
            "apagados ventralmente en derrame pleural o hiperresonancia dorsal con disminución de "
            "sonidos en neumotórax tras traumatismo.\n"
            "Diagnóstico y urgencia: radiografía torácica (retracción de lóbulos pulmonares o zona "
            "radiolúcida) y ecografía torácica; estabilización con oxígeno y toracocentesis."
        ),
    },
    # --- DIGESTIVO Y HEPÁTICO FELINO ---
    {
        "codigo": "PANCREATITIS_FELINA",
        "nombre": "Pancreatitis Aguda Felina",
        "es_emergencia": True,
        "pagina": "107",
        "reglas": [
            ("VOMITOS", Decimal("0.850")),
            ("DOLOR_ABDOMINAL", Decimal("0.900")),
            ("ANOREXIA", Decimal("0.850")),
            ("LETARGICO", Decimal("0.800")),
            ("FIEBRE", Decimal("0.700")),
            ("DIARREA", Decimal("0.650")),
            ("PERDIDA_PESO", Decimal("0.600")),
        ],
        "contenido": (
            "La pancreatitis aguda felina es un proceso inflamatorio del parénquima pancreático "
            "(leve edematosa o grave necrótico-hemorrágica) asociado en gatos a reflujo del conducto "
            "biliar, obesidad, fármacos, toxoplasmosis, PIF o causa idiopática.\n"
            "Signos clínicos: anorexia, vómitos intensos, dolor abdominal, depresión, fiebre, "
            "deshidratación, pérdida de peso, diarrea y en cuadros graves shock o disnea.\n"
            "Diagnóstico y manejo: lipasa pancreática específica felina (fPLI >12 ng/ml), fTLI (>50 ng/ml), "
            "ecografía abdominal; fluidoterapia IV, analgesia (butorfanol), antieméticos (maropitant) y soporte nutricional."
        ),
    },
    {
        "codigo": "INSUFICIENCIA_HEPATICA",
        "nombre": "Insuficiencia Hepática y Lipidosis Hepática Felina",
        "es_emergencia": True,
        "pagina": "108",
        "reglas": [
            ("ICTERICIA", Decimal("0.950")),
            ("ANOREXIA", Decimal("0.900")),
            ("VOMITOS", Decimal("0.800")),
            ("PERDIDA_PESO", Decimal("0.800")),
            ("LETARGICO", Decimal("0.800")),
            ("DISTENSION_ABDOMINAL", Decimal("0.700")),
            ("DOLOR_ABDOMINAL", Decimal("0.650")),
        ],
        "contenido": (
            "La insuficiencia hepática aguda o crónica en el gato incluye lipidosis hepática "
            "(especialmente tras periodos de anorexia), colangiohepatitis, pancreatitis asociada "
            "y toxicidad farmacológica.\n"
            "Signos clínicos: ictericia marcada, anorexia o apetito caprichoso, pérdida de peso, "
            "vómitos, diarrea, dolor abdominal, fiebre, letargia, ascitis y signos neurológicos "
            "por encefalopatía hepática o tendencia a hemorragias.\n"
            "Diagnóstico y terapia: elevación de ALT, AST, ALP, GGT, bilirrubina y ácidos biliares, "
            "ecografía; fluidoterapia, antieméticos, ácido ursodesoxicólico (10-15 mg/kg/día), "
            "S-adenosilmetionina (20 mg/kg/día), taurina y tiamina en gatos."
        ),
    },
    # --- ENDOCRINO FELINO ---
    {
        "codigo": "HIPERTIROIDISMO_FELINO",
        "nombre": "Hipertiroidismo Felino",
        "es_emergencia": False,
        "pagina": "182-183",
        "reglas": [
            ("PERDIDA_PESO", Decimal("0.950")),
            ("POLIFAGIA", Decimal("0.950")),
            ("TAQUICARDIA", Decimal("0.900")),
            ("POLIDIPSIA", Decimal("0.750")),
            ("POLIURIA", Decimal("0.750")),
            ("SOPLO_CARDIACO", Decimal("0.750")),
            ("VOMITOS", Decimal("0.650")),
            ("DIARREA", Decimal("0.650")),
            ("ALOPECIA_LESIONES", Decimal("0.550")),
        ],
        "contenido": (
            "El hipertiroidismo es una endocrinopatía frecuente en gatos adultos/geriátricos causada "
            "por adenoma o hiperplasia tiroidea (raramente carcinoma).\n"
            "Signos clínicos típicos (Tabla 16-3): pérdida de peso marcada con polifagia, "
            "hiperactividad, taquicardia, soplos cardíacos o ritmo de galope, PU/PD, vómitos, "
            "diarrea, pelo seco con alopecia a parches y masa cervical tiroidea palpable.\n"
            "Diagnóstico y tratamiento: determinación de T4 total sérica (elevada) y prueba de "
            "supresión con T3 en casos dudosos; tratamiento con metimazol o carbimazol (2,5-5 mg BID), "
            "cirugía o yodo radiactivo."
        ),
    },
    {
        "codigo": "DIABETES_MELLITUS_FELINA",
        "nombre": "Diabetes Mellitus Felina",
        "es_emergencia": False,
        "pagina": "184-185",
        "reglas": [
            ("POLIDIPSIA", Decimal("0.950")),
            ("POLIURIA", Decimal("0.950")),
            ("POLIFAGIA", Decimal("0.900")),
            ("PERDIDA_PESO", Decimal("0.900")),
            ("LETARGICO", Decimal("0.600")),
        ],
        "contenido": (
            "La diabetes mellitus felina se asemeja a la diabetes tipo II humana (déficit de insulina "
            "más resistencia a la insulina), con factores de riesgo como obesidad, inactividad física "
            "y machos castrados; el tratamiento rápido puede lograr remisión clínica.\n"
            "Signos clínicos: tríada clásica de poliuria-polidipsia (PU/PD), polifagia y pérdida "
            "de peso; en cuadros avanzados puede observarse neuropatía diabética con posición "
            "plantígrada, debilidad o cetoacidosis.\n"
            "Diagnóstico y manejo: hiperglucemia en ayuno + glucosuria (diferenciar de hiperglucemia "
            "postestrés felina mediante fructosamina); dieta baja en carbohidratos y rica en proteínas "
            "e insulinoterapia (0,25-0,5 UI/kg BID) con curva de glucosa."
        ),
    },
    # --- DERMATOLOGÍA, OTOLOGÍA Y ODONTOLOGÍA FELINA ---
    {
        "codigo": "DERMATOFITOSIS_TINA",
        "nombre": "Dermatofitosis / Tiña Felina (Microsporum canis / Trichophyton)",
        "es_emergencia": False,
        "pagina": "89",
        "reglas": [
            ("ALOPECIA_LESIONES", Decimal("0.950")),
        ],
        "contenido": (
            "La dermatofitosis (tiña) es una micosis superficial cutánea zoonótica frecuente en "
            "gatos causada principalmente por Microsporum canis y Trichophyton mentagrophytes.\n"
            "Signos clínicos en el gato: placas circulares de alopecia escamosa con cicatrización "
            "central y dermatitis miliar (pápulas costrosas multifocales).\n"
            "Diagnóstico: aspecto macroscópico de las lesiones, tricograma microscópico y lámpara "
            "de Wood (positiva en cepas fluorescentes de M. canis), complementado con cultivo micológico."
        ),
    },
    {
        "codigo": "OTITIS_EXTERNA_FELINA",
        "nombre": "Otitis Externa Felina (Otodectes cynotis / Multifactorial)",
        "es_emergencia": False,
        "pagina": "242",
        "reglas": [
            ("OTORREA_PRURITO_OTICO", Decimal("0.950")),
            ("ALOPECIA_LESIONES", Decimal("0.500")),
        ],
        "contenido": (
            "La otitis externa felina presenta etiología multifactorial con factores primarios como "
            "ácaros auriculares (Otodectes cynotis), alergias alimentarias o ambientales, pólipos "
            "nasofaríngeos y cuerpos extraños, perpetuados por bacterias y levaduras.\n"
            "Signos clínicos: secreción ótica oscura o purulenta, prurito auricular, sacudida de "
            "cabeza, eritema del conducto y lesiones por autotraumatismo.\n"
            "Manejo: otoscopia, citología auricular para identificar ácaros, bacterias o levaduras "
            "y abordaje sistemático de causas primarias y perpetuantes."
        ),
    },
    {
        "codigo": "GINGIVOESTOMATITIS_FELINA",
        "nombre": "Complejo Gingivoestomatitis Felina",
        "es_emergencia": False,
        "pagina": "264",
        "reglas": [
            ("HALITOSIS_ULCERAS", Decimal("0.950")),
            ("ANOREXIA", Decimal("0.850")),
            ("HIPERSALIVACION", Decimal("0.800")),
            ("FIEBRE", Decimal("0.650")),
            ("PERDIDA_PESO", Decimal("0.650")),
        ],
        "contenido": (
            "La gingivoestomatitis crónica felina es una de las patologías orales más frecuentes "
            "y dolorosas en el gato, frecuentemente asociada a inflamación inmunomediada o coinfección viral.\n"
            "Signos clínicos (p. 264): halitosis marcada, hinchazón y pápulas eritematosas, úlceras "
            "orales muy dolorosas, disminución del apetito (anorexia), ptialismo y fiebre.\n"
            "Manejo terapéutico: profilaxis e higiene oral con lavados de clorhexidina, antibioterapia "
            "(amoxicilina + ácido clavulánico, metronidazol o clindamicina) e inmunosupresores como prednisona."
        ),
    },
    # --- OFTALMOLOGÍA FELINA ---
    {
        "codigo": "CONJUNTIVITIS_FELINA",
        "nombre": "Conjuntivitis Felina (Infecciosa / HVF-1 / Chlamydophila / Alérgica)",
        "es_emergencia": False,
        "pagina": "256",
        "reglas": [
            ("SECRECION_OCULAR", Decimal("0.950")),
            ("ESTORNUDOS", Decimal("0.600")),
            ("SECRECION_NASAL", Decimal("0.550")),
        ],
        "contenido": (
            "La conjuntivitis felina es la inflamación de la conjuntiva ocular de etiología infecciosa "
            "(vírica como HVF-1, bacteriana como Chlamydophila/Mycoplasma, fúngica o parasitaria), "
            "no infecciosa (alérgica, química o mecánica) o por alteraciones de la lágrima.\n"
            "Signos clínicos (p. 256): hiperemia conjuntival, edema (quemosis), secreción ocular, "
            "prurito-escozor, lagrimeo e hipertrofia folicular, sin alteración pupilar ni variación "
            "de la presión intraocular (PIO) ni fijación de fluoresceína.\n"
            "Diagnóstico y tratamiento: examen físico, test de Schirmer, citología, PCR, tinción con "
            "fluoresceína para descartar úlcera; tratamiento etiológico, irrigaciones de limpieza y lágrimas artificiales."
        ),
    },
    {
        "codigo": "UVEITIS_FELINA",
        "nombre": "Uveítis Felina (Anterior / Posterior)",
        "es_emergencia": True,
        "pagina": "253",
        "reglas": [
            ("SECRECION_OCULAR", Decimal("0.900")),
            ("FIEBRE", Decimal("0.550")),
            ("LETARGICO", Decimal("0.550")),
        ],
        "contenido": (
            "La uveítis es la inflamación del tracto uveal (iris, cuerpos ciliares o coroides) de "
            "origen endógeno (infecciosas sistémicas felinas como PIF/FIV/FeLV/Toxoplasma, inmunomediadas "
            "o tumorales) o exógeno (traumatismos o lesiones corneales).\n"
            "Signos clínicos (p. 253): dolor ocular, ojo rojo, quemosis, miosis, reducción característica "
            "de la PIO, efecto Tyndall, hipopión, hifema, precipitados corneales, edema corneal y "
            "posible pérdida de visión en uveítis posteriores.\n"
            "Diagnóstico: exploración con lámpara de hendidura, tonometría (PIO disminuida) y "
            "oftalmoscopia; descartar siempre causas sistémicas felinas para prevenir glaucoma o sinequias."
        ),
    },
    # --- INTOXICACIONES FELINAS ---
    {
        "codigo": "INTOX_INSECTICIDAS",
        "nombre": "Intoxicación por Insecticidas (Piretrinas / Piretroides / Organofosforados)",
        "es_emergencia": True,
        "pagina": "418",
        "reglas": [
            ("CONVULSIONES_TEMBLORES", Decimal("0.950")),
            ("HIPERSALIVACION", Decimal("0.900")),
            ("VOMITOS", Decimal("0.750")),
            ("DIARREA", Decimal("0.700")),
            ("TAQUICARDIA", Decimal("0.700")),
            ("LETARGICO", Decimal("0.650")),
        ],
        "contenido": (
            "Intoxicación aguda muy frecuente en gatos tras exposición a baños, champús, pipetas "
            "caninas con piretrinas/piretroides o sprays/collares con organofosforados y carbamatos "
            "(tiempo de latencia de 15 minutos a 1 hora).\n"
            "Signos clínicos: temblores musculares, convulsiones, hipersalivación, excitación o "
            "depresión, vómitos, diarrea, miosis, taquicardia e hipertermia.\n"
            "Urgencia toxicológica: lavar inmediatamente la piel para descontaminar, anticonvulsivos, "
            "carbón activado, fluidoterapia y atropina (en organofosforados/carbamatos)."
        ),
    },
    {
        "codigo": "INTOX_RODENTICIDAS",
        "nombre": "Intoxicación por Rodenticidas Anticoagulantes",
        "es_emergencia": True,
        "pagina": "419",
        "reglas": [
            ("DIARREA_HEMORRAGICA", Decimal("0.850")),
            ("MUCOSAS_PALIDAS", Decimal("0.950")),
            ("DISNEA", Decimal("0.850")),
            ("LETARGICO", Decimal("0.850")),
        ],
        "contenido": (
            "Intoxicación por ingestión directa o secundaria de rodenticidas anticoagulantes con "
            "tiempo de latencia de 2 a 5 días tras la exposición.\n"
            "Signos clínicos: hemorragias externas o cavitarias, hematomas, mucosas pálidas, "
            "letargia y disnea (por hemotórax o hemorragia pulmonar).\n"
            "Tratamiento de urgencia: descontaminación temprana con emético y carbón activado, "
            "vitamina K1 (2,5 mg/kg SC) y transfusión sanguínea en anemia o hemorragia severa."
        ),
    },
    {
        "codigo": "INTOX_ASPIRINA_AINE",
        "nombre": "Intoxicación por Ácido Acetilsalicílico / AINEs en Gatos",
        "es_emergencia": True,
        "pagina": "420",
        "reglas": [
            ("VOMITOS", Decimal("0.900")),
            ("ANOREXIA", Decimal("0.800")),
            ("DOLOR_ABDOMINAL", Decimal("0.850")),
            ("DIARREA_HEMORRAGICA", Decimal("0.800")),
            ("LETARGICO", Decimal("0.800")),
            ("FIEBRE", Decimal("0.700")),
            ("MUCOSAS_PALIDAS", Decimal("0.750")),
        ],
        "contenido": (
            "Los gatos presentan alta sensibilidad toxicológica al ácido acetilsalicílico (aspirina) "
            "y otros AINEs debido a su limitada capacidad de glucuronidación hepática.\n"
            "Signos clínicos (p. 420): vómitos, hematemesis, melena, anorexia, dolor abdominal "
            "(cólico), depresión, hipertermia, deshidratación y metahemoglobinemia característica en gatos.\n"
            "Urgencia: descontaminación temprana (carbón activado/lavado gástrico), fluidoterapia IV "
            "y protectores gástricos con monitorización hematológica."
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
    """Siembra signos, fuente real, 23 enfermedades felinas, fichas publicadas y fragmentos."""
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
                            embedding_modelo="mock-deterministic-1536",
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
            {
                "nombre_comercial": "Prednisona Felina Susp. 5 mg/mL",
                "principio_activo": "Prednisona",
                "registro_sag": "SAG-VET-2015-003",
                "concentracion_mg_ml": Decimal("5.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO",
                "dosis_min": Decimal("1.0000"),
                "dosis_max": Decimal("2.0000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Furosemida Sol. 10 mg/mL",
                "principio_activo": "Furosemida",
                "registro_sag": "SAG-VET-2015-004",
                "concentracion_mg_ml": Decimal("10.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO/IV",
                "dosis_min": Decimal("1.0000"),
                "dosis_max": Decimal("2.0000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Metronidazol Susp. 25 mg/mL",
                "principio_activo": "Metronidazol",
                "registro_sag": "SAG-VET-2015-005",
                "concentracion_mg_ml": Decimal("25.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO",
                "dosis_min": Decimal("7.0000"),
                "dosis_max": Decimal("15.0000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Clindamicina Sol. 25 mg/mL",
                "principio_activo": "Clindamicina",
                "registro_sag": "SAG-VET-2015-006",
                "concentracion_mg_ml": Decimal("25.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO",
                "dosis_min": Decimal("11.0000"),
                "dosis_max": Decimal("11.0000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Ácido Ursodesoxicólico Susp. 25 mg/mL",
                "principio_activo": "Ácido Ursodesoxicólico",
                "registro_sag": "SAG-VET-2015-007",
                "concentracion_mg_ml": Decimal("25.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO",
                "dosis_min": Decimal("10.0000"),
                "dosis_max": Decimal("15.0000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Vitamina K1 Inyectable 10 mg/mL",
                "principio_activo": "Fitomenadiona (Vitamina K1)",
                "registro_sag": "SAG-VET-2015-008",
                "concentracion_mg_ml": Decimal("10.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "SC",
                "dosis_min": Decimal("2.5000"),
                "dosis_max": Decimal("2.5000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Meloxicam Sol. 5 mg/mL",
                "principio_activo": "Meloxicam",
                "registro_sag": "SAG-VET-2015-009",
                "concentracion_mg_ml": Decimal("5.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "SC/PO",
                "dosis_min": Decimal("0.1000"),
                "dosis_max": Decimal("0.2000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Robenacoxib Sol. Iny. 20 mg/mL",
                "principio_activo": "Robenacoxib",
                "registro_sag": "SAG-VET-2015-010",
                "concentracion_mg_ml": Decimal("20.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "SC/PO",
                "dosis_min": Decimal("1.0000"),
                "dosis_max": Decimal("2.0000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Maropitant Sol. Iny. 10 mg/mL",
                "principio_activo": "Maropitant",
                "registro_sag": "SAG-VET-2015-011",
                "concentracion_mg_ml": Decimal("10.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO/SC",
                "dosis_min": Decimal("0.5000"),
                "dosis_max": Decimal("1.0000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Metoclopramida Sol. 5 mg/mL",
                "principio_activo": "Metoclopramida",
                "registro_sag": "SAG-VET-2015-012",
                "concentracion_mg_ml": Decimal("5.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO/SC/IV",
                "dosis_min": Decimal("0.1000"),
                "dosis_max": Decimal("0.5000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Ondansetrón Sol. 2 mg/mL",
                "principio_activo": "Ondansetrón",
                "registro_sag": "SAG-VET-2015-013",
                "concentracion_mg_ml": Decimal("2.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO/IV",
                "dosis_min": Decimal("0.5000"),
                "dosis_max": Decimal("1.0000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Omeprazol Sol. 4 mg/mL",
                "principio_activo": "Omeprazol",
                "registro_sag": "SAG-VET-2015-014",
                "concentracion_mg_ml": Decimal("4.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO",
                "dosis_min": Decimal("0.7500"),
                "dosis_max": Decimal("1.0000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Famotidina Sol. 10 mg/mL",
                "principio_activo": "Famotidina",
                "registro_sag": "SAG-VET-2015-015",
                "concentracion_mg_ml": Decimal("10.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO",
                "dosis_min": Decimal("0.5000"),
                "dosis_max": Decimal("1.0000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Enrofloxacino Sol. 25 mg/mL",
                "principio_activo": "Enrofloxacino",
                "registro_sag": "SAG-VET-2015-016",
                "concentracion_mg_ml": Decimal("25.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO/SC/IV",
                "dosis_min": Decimal("5.0000"),
                "dosis_max": Decimal("5.0000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Marbofloxacino Sol. 10 mg/mL",
                "principio_activo": "Marbofloxacino",
                "registro_sag": "SAG-VET-2015-017",
                "concentracion_mg_ml": Decimal("10.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO/SC/IV",
                "dosis_min": Decimal("2.0000"),
                "dosis_max": Decimal("2.0000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Cefalexina Susp. 50 mg/mL",
                "principio_activo": "Cefalexina",
                "registro_sag": "SAG-VET-2015-018",
                "concentracion_mg_ml": Decimal("50.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO/SC",
                "dosis_min": Decimal("10.0000"),
                "dosis_max": Decimal("30.0000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Cefovecina Sol. Iny. 80 mg/mL",
                "principio_activo": "Cefovecina",
                "registro_sag": "SAG-VET-2015-019",
                "concentracion_mg_ml": Decimal("80.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "SC",
                "dosis_min": Decimal("8.0000"),
                "dosis_max": Decimal("8.0000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Ampicilina Sol. 50 mg/mL",
                "principio_activo": "Ampicilina",
                "registro_sag": "SAG-VET-2015-020",
                "concentracion_mg_ml": Decimal("50.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "IM/SC/PO/IV",
                "dosis_min": Decimal("10.0000"),
                "dosis_max": Decimal("20.0000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Azitromicina Susp. 40 mg/mL",
                "principio_activo": "Azitromicina",
                "registro_sag": "SAG-VET-2015-021",
                "concentracion_mg_ml": Decimal("40.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO",
                "dosis_min": Decimal("5.0000"),
                "dosis_max": Decimal("5.0000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Itraconazol Sol. Oral 10 mg/mL",
                "principio_activo": "Itraconazol",
                "registro_sag": "SAG-VET-2015-022",
                "concentracion_mg_ml": Decimal("10.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO",
                "dosis_min": Decimal("5.0000"),
                "dosis_max": Decimal("5.0000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Benazepril Sol. Oral 5 mg/mL",
                "principio_activo": "Benazepril",
                "registro_sag": "SAG-VET-2015-023",
                "concentracion_mg_ml": Decimal("5.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO",
                "dosis_min": Decimal("0.5000"),
                "dosis_max": Decimal("1.0000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Enalapril Sol. Oral 2 mg/mL",
                "principio_activo": "Enalapril",
                "registro_sag": "SAG-VET-2015-024",
                "concentracion_mg_ml": Decimal("2.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO",
                "dosis_min": Decimal("0.2500"),
                "dosis_max": Decimal("0.5000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Diltiazem Sol. Oral 10 mg/mL",
                "principio_activo": "Diltiazem",
                "registro_sag": "SAG-VET-2015-025",
                "concentracion_mg_ml": Decimal("10.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO",
                "dosis_min": Decimal("0.5000"),
                "dosis_max": Decimal("2.5000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Butorfanol Sol. Iny. 10 mg/mL",
                "principio_activo": "Butorfanol",
                "registro_sag": "SAG-VET-2015-026",
                "concentracion_mg_ml": Decimal("10.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "IM/SC",
                "dosis_min": Decimal("0.0500"),
                "dosis_max": Decimal("0.5000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Diazepam Sol. Iny. 5 mg/mL",
                "principio_activo": "Diazepam",
                "registro_sag": "SAG-VET-2015-027",
                "concentracion_mg_ml": Decimal("5.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "IV/PO",
                "dosis_min": Decimal("0.5000"),
                "dosis_max": Decimal("2.0000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Fenobarbital Sol. 15 mg/mL",
                "principio_activo": "Fenobarbital",
                "registro_sag": "SAG-VET-2015-028",
                "concentracion_mg_ml": Decimal("15.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO",
                "dosis_min": Decimal("2.0000"),
                "dosis_max": Decimal("5.0000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Praziquantel Sol. 56.8 mg/mL",
                "principio_activo": "Praziquantel",
                "registro_sag": "SAG-VET-2015-029",
                "concentracion_mg_ml": Decimal("56.8000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO",
                "dosis_min": Decimal("5.0000"),
                "dosis_max": Decimal("5.0000"),
                "unidad": "mg/kg",
            },
            {
                "nombre_comercial": "Fenbendazol Susp. 100 mg/mL",
                "principio_activo": "Fenbendazol",
                "registro_sag": "SAG-VET-2015-030",
                "concentracion_mg_ml": Decimal("100.0000"),
                "condicion_venta": "Receta médico veterinaria",
                "via": "PO",
                "dosis_min": Decimal("20.0000"),
                "dosis_max": Decimal("20.0000"),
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
