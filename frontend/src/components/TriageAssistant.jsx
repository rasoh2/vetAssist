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
    etapa: "Paso 3 de 4 · Hemorragia, Trauma o Shock",
    pregunta: "¿Presenta hemorragia activa, diarrea con sangre, vómitos severos o hipotermia?",
    ayuda: "Detecta pérdida de volumen, trauma agudo o cuadro infeccioso grave.",
    opciones: [
      {
        label: "No presenta sangrado ni signos de shock",
        redFlag: false,
        signos: [],
        nota: "",
      },
      {
        label: "Sí — hemorragia activa o diarrea hemorrágica",
        redFlag: true,
        signos: ["DIARREA_HEMORRAGICA", "MUCOSAS_PALIDAS"],
        nota: "Hemorragia o enteritis hemorrágica: controlar sangrado, vigilar perfusión y temperatura.",
      },
      {
        label: "Sí — vómitos persistentes o hipotermia (< 37.5 °C)",
        redFlag: true,
        signos: ["VOMITOS", "HIPOTERMIA"],
        nota: "Riesgo de deshidratación/hipotermia: estabilizar temperatura e hidratación.",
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

const MOTIVO_ESTABLE = {
  etapa: "Paso final · Orientación de Consulta",
  pregunta: "No se detectaron banderas rojas inmediatas. ¿Cuál es el motivo principal de la consulta?",
  ayuda: "Esto precargará los signos iniciales para agilizar la anamnesis en P05-B.",
  opciones: [
    {
      label: "Molestia o sangre al orinar (cuadro urinario sin obstrucción)",
      signos: ["DISURIA", "HEMATURIA", "ESTRANGURIA"],
      resumen: "Consulta estable con signos urinarios bajos (sin obstrucción evidente).",
    },
    {
      label: "Estornudos, secreción nasal o fiebre (cuadro respiratorio)",
      signos: ["ESTORNUDOS", "SECRECION_NASAL", "FIEBRE"],
      resumen: "Consulta estable por cuadro respiratorio felino.",
    },
    {
      label: "Fiebre, falta de apetito o decaimiento leve (cuadro general)",
      signos: ["FIEBRE", "ANOREXIA", "LETARGICO"],
      resumen: "Consulta estable por decaimiento, fiebre o inapetencia.",
    },
    {
      label: "Otro motivo / control clínico general",
      signos: [],
      resumen: "Consulta clínica general felina.",
    },
  ],
};

export default function TriageAssistant({ onComplete = null, onSkip = null }) {
  const navigate = useNavigate();
  const [stepIdx, setStepIdx] = useState(0);
  const [answers, setAnswers] = useState([]);
  const [motivo, setMotivo] = useState(null);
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

  function handleMotivo(opcion) {
    setMotivo(opcion);
    setFinished(true);
  }

  function handleBack() {
    if (finished) {
      setFinished(false);
      if (!isEmergency) {
        setMotivo(null);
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
    setMotivo(null);
    setFinished(false);
  }

  function goToCaso(tipoForzado) {
    const tipoFinal = tipoForzado || (isEmergency ? "emergencia" : "consulta");
    const signosSet = new Set();
    answers.forEach((a) => (a.signos || []).forEach((s) => signosSet.add(s)));
    (motivo?.signos || []).forEach((s) => signosSet.add(s));
    const signosList = Array.from(signosSet);
    const resumen = isEmergency
      ? redFlags.map((r) => r.nota).join(" ")
      : motivo?.resumen || "Consulta clínica felina.";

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
  const progressPct = finished ? 100 : Math.round((stepIdx / STEPS.length) * 100);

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
          <div style={{ fontSize: 12, fontWeight: 700, color: "var(--ok)", textTransform: "uppercase" }}>
            {MOTIVO_ESTABLE.etapa}
          </div>
          <p style={{ fontSize: 17, fontWeight: 700, margin: "6px 0 4px" }}>{MOTIVO_ESTABLE.pregunta}</p>
          <p style={{ fontSize: 13, color: "var(--ink-secondary)", marginBottom: 14 }}>
            {MOTIVO_ESTABLE.ayuda}
          </p>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: 10 }}>
            {MOTIVO_ESTABLE.opciones.map((op) => (
              <button
                key={op.label}
                type="button"
                className="btn btn-outline"
                style={{ justifyContent: "flex-start", textAlign: "left" }}
                onClick={() => handleMotivo(op)}
              >
                {op.label}
              </button>
            ))}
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
            {isEmergency ? (
              <ul style={{ marginLeft: 18, fontSize: 14, fontWeight: 500 }}>
                {redFlags.map((rf) => (
                  <li key={rf.stepId} style={{ marginBottom: 4 }}>
                    {rf.nota}
                  </li>
                ))}
              </ul>
            ) : (
              <div style={{ fontSize: 14, fontWeight: 500 }}>
                {motivo?.resumen} Sin banderas rojas ABC inmediatas; puedes continuar con anamnesis guiada.
              </div>
            )}
          </div>

          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
            <button
              type="button"
              className={`btn ${isEmergency ? "btn-danger" : "btn-brand"}`}
              onClick={() => goToCaso()}
            >
              {isEmergency
                ? "Iniciar Caso de Emergencia (P05-A) con signos precargados →"
                : "Iniciar Consulta Guiada (P05-B) con signos precargados →"}
            </button>
            <button
              type="button"
              className="btn btn-outline"
              onClick={() => goToCaso(isEmergency ? "consulta" : "emergencia")}
            >
              Cambiar a {isEmergency ? "Consulta" : "Emergencia"} (criterio veterinario)
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
