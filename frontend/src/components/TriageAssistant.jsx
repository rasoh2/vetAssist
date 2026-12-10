import { useState } from "react";
import { useNavigate } from "react-router-dom";

const STEPS = [
  {
    id: "consciencia",
    etapa: "Paso 1 de 4 · Consciencia",
    pregunta: "¿El gato está consciente, alerta y responde a estímulos?",
    ayuda: "Evalúa respuesta visual/auditiva, tono postural y nivel de alerta.",
    opciones: [
      {
        label: "Sí, está consciente y alerta",
        redFlag: false,
        signos: [],
        nota: "",
      },
      {
        label: "No — inconsciente, postrado o con letargo severo",
        redFlag: true,
        signos: ["LETARGICO"],
        nota: "Alteración de consciencia/postración: priorizar estabilización ABC y descartar shock.",
      },
    ],
  },
  {
    id: "respiracion",
    etapa: "Paso 2 de 4 · Respiración y Perfusión",
    pregunta: "¿Presenta dificultad respiratoria (disnea), jadeo con boca abierta o mucosas pálidas?",
    ayuda: "En gatos, respirar con la boca abierta en reposo siempre es señal de alarma.",
    opciones: [
      {
        label: "No, respira normal y mucosas rosadas",
        redFlag: false,
        signos: [],
        nota: "",
      },
      {
        label: "Sí — disnea, jadeo o mucosas pálidas/azuladas",
        redFlag: true,
        signos: ["DISNEA", "MUCOSAS_PALIDAS"],
        nota: "Compromiso respiratorio/perfusión: minimizar manipulación, reducir estrés y aportar oxígeno.",
      },
    ],
  },
  {
    id: "hemorragia",
    etapa: "Paso 3 de 4 · Hemorragia, Trauma, Intoxicación o Shock",
    pregunta: "¿Presenta hemorragia activa, diarrea con sangre, convulsiones/temblores, vómitos severos o hipotermia?",
    ayuda: "Detecta pérdida de volumen, intoxicación aguda, trauma o cuadro infeccioso grave.",
    opciones: [
      {
        label: "No presenta sangrado, convulsiones ni signos de shock",
        redFlag: false,
        signos: [],
        nota: "",
      },
      {
        label: "Sí — hemorragia activa o diarrea hemorrágica",
        redFlag: true,
        signos: ["DIARREA_HEMORRAGICA", "MUCOSAS_PALIDAS"],
        nota: "Hemorragia o enteritis hemorrágica: controlar sangrado, vigilar perfusión y descartar rodenticidas/panleucopenia.",
      },
      {
        label: "Sí — convulsiones, temblores o salivación excesiva",
        redFlag: true,
        signos: ["CONVULSIONES_TEMBLORES", "HIPERSALIVACION"],
        nota: "Cuadro neurológico/tóxico agudo: descartar intoxicación por piretroides/insecticidas y estabilizar.",
      },
      {
        label: "Sí — vómitos persistentes, dolor abdominal o hipotermia",
        redFlag: true,
        signos: ["VOMITOS", "DOLOR_ABDOMINAL", "HIPOTERMIA"],
        nota: "Riesgo de deshidratación, pancreatitis o shock: estabilizar temperatura e hidratación.",
      },
    ],
  },
  {
    id: "urinario",
    etapa: "Paso 4 de 4 · Obstrucción Urinaria Felina",
    pregunta: "¿Lleva horas sin orinar (anuria), puja con dolor o tiene la vejiga dura y tensa?",
    ayuda: "La obstrucción uretral felina (globo vesical) es una emergencia vital por riesgo de hiperpotasemia.",
    opciones: [
      {
        label: "No, orina sin signos de obstrucción",
        redFlag: false,
        signos: [],
        nota: "",
      },
      {
        label: "Sí — anuria, dolor al orinar o globo vesical palpable",
        redFlag: true,
        signos: ["ANURIA", "GLOBO_VESICAL", "DISURIA", "ESTRANGURIA"],
        nota: "Sospecha de obstrucción uretral (FLUTD / IRA posrenal): evaluar electrolitos y descompresión.",
      },
    ],
  },
];

const SINTOMAS_SUTILES = [
  { label: "No come / inapetencia", signos: ["ANOREXIA"] },
  { label: "Decaído / duerme más de lo normal", signos: ["LETARGICO"] },
  { label: "Estornudos o mocos (resfriado)", signos: ["ESTORNUDOS", "SECRECION_NASAL"] },
  { label: "Ojo rojo, lagañas o secreción ocular", signos: ["SECRECION_OCULAR"] },
  { label: "Tos o silbido al respirar", signos: ["TOS"] },
  { label: "Toma mucha agua / orina mucho", signos: ["POLIDIPSIA", "POLIURIA"] },
  { label: "Baja de peso", signos: ["PERDIDA_PESO"] },
  { label: "Come demasiado pero baja de peso", signos: ["POLIFAGIA", "PERDIDA_PESO", "TAQUICARDIA"] },
  { label: "Molestia o sangre al orinar", signos: ["DISURIA", "HEMATURIA", "ESTRANGURIA"] },
  { label: "Fiebre", signos: ["FIEBRE"] },
  { label: "Vómitos o diarrea leve", signos: ["VOMITOS", "DIARREA"] },
  { label: "Mal aliento / encías rojas / babeo", signos: ["HALITOSIS_ULCERAS", "HIPERSALIVACION"] },
  { label: "Mucosas u ojos amarillos (ictericia)", signos: ["ICTERICIA"] },
  { label: "Ganglios inflamados", signos: ["LINFADENOPATIA"] },
  { label: "Caída de pelo / costras / picazón", signos: ["ALOPECIA_LESIONES"] },
  { label: "Sacude la cabeza / secreción en oídos", signos: ["OTORREA_PRURITO_OTICO"] },
];

export default function TriageAssistant({ onComplete = null, onSkip = null }) {
  const navigate = useNavigate();
  const [stepIdx, setStepIdx] = useState(0);
  const [answers, setAnswers] = useState([]);
  const [relatoLibre, setRelatoLibre] = useState("");
  const [sutilesIdx, setSutilesIdx] = useState([]);
  const [finished, setFinished] = useState(false);

  const redFlags = answers.filter((a) => a.redFlag);
  const isEmergency = redFlags.length > 0;

  function handleAnswer(opcion) {
    const nextAnswers = [...answers, { stepId: STEPS[stepIdx].id, ...opcion }];
    setAnswers(nextAnswers);
    if (stepIdx < STEPS.length - 1) {
      setStepIdx(stepIdx + 1);
    } else {
      const hasEmergency = nextAnswers.some((a) => a.redFlag);
      if (hasEmergency) {
        setFinished(true);
      } else {
        setStepIdx(STEPS.length);
      }
    }
  }

  function toggleSutil(idx) {
    setSutilesIdx((prev) => (prev.includes(idx) ? prev.filter((i) => i !== idx) : [...prev, idx]));
  }

  function handleBack() {
    if (finished) {
      setFinished(false);
      if (!isEmergency) {
        setStepIdx(STEPS.length);
      } else {
        setAnswers((prev) => prev.slice(0, -1));
        setStepIdx(STEPS.length - 1);
      }
      return;
    }
    if (stepIdx === STEPS.length) {
      setAnswers((prev) => prev.slice(0, -1));
      setStepIdx(STEPS.length - 1);
      return;
    }
    if (stepIdx > 0) {
      setAnswers((prev) => prev.slice(0, -1));
      setStepIdx(stepIdx - 1);
    }
  }

  function handleReset() {
    setStepIdx(0);
    setAnswers([]);
    setRelatoLibre("");
    setSutilesIdx([]);
    setFinished(false);
  }

  function goToCaso(tipoForzado) {
    const tipoFinal = tipoForzado || (isEmergency ? "emergencia" : "consulta");
    const signosSet = new Set();
    answers.forEach((a) => (a.signos || []).forEach((s) => signosSet.add(s)));
    sutilesIdx.forEach((idx) => {
      (SINTOMAS_SUTILES[idx]?.signos || []).forEach((s) => signosSet.add(s));
    });
    const signosList = Array.from(signosSet);
    const sutilesTexto = sutilesIdx.map((idx) => SINTOMAS_SUTILES[idx]?.label).join(", ");
    const resumen = isEmergency
      ? redFlags.map((r) => r.nota).join(" ")
      : relatoLibre.trim() ||
        (sutilesTexto
          ? `Consulta estable felina: ${sutilesTexto}.`
          : "Consulta clínica felina sin signos de alarma vital inmediatos.");

    if (onComplete) {
      onComplete({
        tipo: tipoFinal,
        signos: signosList,
        resumen,
        redFlags,
      });
      return;
    }

    const params = new URLSearchParams();
    params.set("tipo", tipoFinal);
    params.set("triage", "1");
    if (signosList.length > 0) params.set("signos", signosList.join(","));
    if (resumen) params.set("resumen", resumen);
    navigate(`/casos/nuevo?${params.toString()}`);
  }

  const showingMotivo = !finished && stepIdx === STEPS.length;
  const currentStep = !finished && stepIdx < STEPS.length ? STEPS[stepIdx] : null;
  const progressPct = finished ? 100 : showingMotivo ? 85 : Math.round((stepIdx / STEPS.length) * 80);

  return (
    <section
      className="card"
      style={{
        marginBottom: 20,
        borderLeft: `5px solid ${finished ? (isEmergency ? "var(--danger)" : "var(--ok)") : "var(--brand)"}`,
      }}
      aria-label="Asistente guiado de triage felino"
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: 10,
          marginBottom: 10,
        }}
      >
        <div>
          <span className="badge badge-ok" style={{ marginRight: 8 }}>
            Asistente Guiado · Sugerencia Clínica
          </span>
          <h2 style={{ fontSize: 18, display: "inline" }}>
            Evaluación Inicial de Triage Felino (ABC)
          </h2>
        </div>
        {(stepIdx > 0 || finished) && (
          <div style={{ display: "flex", gap: 8 }}>
            <button type="button" className="btn btn-outline" onClick={handleBack}>
              ← Atrás
            </button>
            <button type="button" className="btn btn-outline" onClick={handleReset}>
              Reiniciar
            </button>
          </div>
        )}
      </div>

      <div
        style={{
          height: 6,
          background: "#e2e8f0",
          borderRadius: 999,
          overflow: "hidden",
          marginBottom: 14,
        }}
      >
        <div
          style={{
            width: `${progressPct}%`,
            height: "100%",
            background: finished && isEmergency ? "var(--danger)" : "var(--brand)",
            transition: "width 0.2s ease",
          }}
        />
      </div>

      {currentStep && (
        <div>
          <div style={{ fontSize: 12, fontWeight: 700, color: "var(--brand)", textTransform: "uppercase" }}>
            {currentStep.etapa}
          </div>
          <p style={{ fontSize: 17, fontWeight: 700, margin: "6px 0 4px" }}>{currentStep.pregunta}</p>
          <p style={{ fontSize: 13, color: "var(--ink-secondary)", marginBottom: 14 }}>{currentStep.ayuda}</p>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
            {currentStep.opciones.map((op) => (
              <button
                key={op.label}
                type="button"
                className={`btn ${op.redFlag ? "btn-danger" : "btn-brand"}`}
                onClick={() => handleAnswer(op)}
              >
                {op.label}
              </button>
            ))}
          </div>
          {onSkip && (
            <div style={{ marginTop: 12 }}>
              <button
                type="button"
                style={{
                  background: "none",
                  border: "none",
                  color: "var(--ink-secondary)",
                  textDecoration: "underline",
                  cursor: "pointer",
                  fontSize: 12,
                }}
                onClick={onSkip}
              >
                Saltar preguntas y clasificar manualmente (criterio veterinario directo)
              </button>
            </div>
          )}
        </div>
      )}

      {showingMotivo && (
        <div>
          <div className="alert alert-ok" style={{ marginBottom: 12 }}>
            <strong>Todo en verde en triage ABC:</strong> no se detectan signos de riesgo vital inmediato.
          </div>
          <p style={{ fontSize: 17, fontWeight: 700, marginBottom: 4 }}>
            Ahora cuéntame, ¿qué le notas al gato?
          </p>
          <p style={{ fontSize: 13, color: "var(--ink-secondary)", marginBottom: 12 }}>
            Puedes describir los síntomas sutiles con tus palabras (luego podrás extraer signos con IA RF04) y/o marcar uno o varios síntomas rápidos abajo:
          </p>

          <div className="field">
            <label htmlFor="triage-relato">Relato breve (opcional)</label>
            <textarea
              id="triage-relato"
              rows={2}
              value={relatoLibre}
              onChange={(e) => setRelatoLibre(e.target.value)}
              placeholder="Ej. Lleva 2 días comiendo poco, está medio decaído, estornuda o está tomando mucha agua..."
            />
          </div>

          <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 8 }}>
            Síntomas sutiles frecuentes (puedes marcar varios):
          </div>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 16 }}>
            {SINTOMAS_SUTILES.map((item, idx) => {
              const active = sutilesIdx.includes(idx);
              return (
                <button
                  key={item.label}
                  type="button"
                  className={`btn ${active ? "btn-brand" : "btn-outline"}`}
                  onClick={() => toggleSutil(idx)}
                >
                  {active ? "✓ " : "+ "}{item.label}
                </button>
              );
            })}
          </div>

          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
            <button type="button" className="btn btn-brand" onClick={() => goToCaso("consulta")}>
              Continuar a Consulta Guiada (P05-B) →
            </button>
            <button type="button" className="btn btn-outline" onClick={() => goToCaso("emergencia")}>
              Marcar como Emergencia (criterio veterinario)
            </button>
          </div>
        </div>
      )}

      {finished && (
        <div>
          <div className={`alert ${isEmergency ? "alert-danger" : "alert-ok"}`} role="status">
            <div style={{ fontSize: 16, fontWeight: 800, marginBottom: 6 }}>
              {isEmergency
                ? "ORIENTACIÓN: EMERGENCIA FELINA DETECTADA (Flujo P05-A recomendado)"
                : "ORIENTACIÓN: CONSULTA CLÍNICA ESTABLE (Flujo P05-B recomendado)"}
            </div>
            <ul style={{ marginLeft: 18, fontSize: 14, fontWeight: 500 }}>
              {redFlags.map((rf) => (
                <li key={rf.stepId} style={{ marginBottom: 4 }}>
                  {rf.nota}
                </li>
              ))}
            </ul>
          </div>

          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
            <button
              type="button"
              className={`btn ${isEmergency ? "btn-danger" : "btn-brand"}`}
              onClick={() => goToCaso()}
            >
              Iniciar Caso de Emergencia (P05-A) con signos precargados →
            </button>
            <button
              type="button"
              className="btn btn-outline"
              onClick={() => goToCaso("consulta")}
            >
              Cambiar a Consulta (criterio veterinario)
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
