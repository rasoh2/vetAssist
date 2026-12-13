import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { apiRequest } from "../api/client";

function renderSafeFormattedText(text) {
  const lines = String(text || "").split("\n");
  return lines.map((line, i) => {
    const trimmed = line.trim();
    const isBullet = trimmed.startsWith("* ") || trimmed.startsWith("- ");
    const clean = isBullet ? trimmed.slice(2) : line;
    const parts = clean.split(/(\*\*[^*]+\*\*)/g).map((part, j) => {
      if (part.startsWith("**") && part.endsWith("**")) {
        return <strong key={j}>{part.slice(2, -2)}</strong>;
      }
      return <span key={j}>{part}</span>;
    });
    if (isBullet) {
      return (
        <div key={i} style={{ paddingLeft: 14, marginTop: 2 }}>
          • {parts}
        </div>
      );
    }
    return (
      <div key={i} style={{ marginTop: i > 0 ? 4 : 0 }}>
        {parts}
      </div>
    );
  });
}

function matchDrugRegForDisease(enfermedadNombre) {
  const n = String(enfermedadNombre || "").toLowerCase();
  if (n.includes("asma") || n.includes("bronquial")) return { reg: "SAG-VET-2015-003", sagSearch: "predniso" };
  if (n.includes("cardiomiopat")) return { reg: "SAG-VET-2015-025", sagSearch: "diltiazem" };
  if (n.includes("pleural") || n.includes("edema")) return { reg: "SAG-VET-2015-004", sagSearch: "furosemida" };
  if (n.includes("renal crónica") || n.includes("erc")) return { reg: "SAG-VET-2015-023", sagSearch: "benazepril" };
  if (n.includes("infección del tracto urinario") || n.includes("cistitis") || n.includes("pielonefritis")) {
    return { reg: "SAG-VET-2015-016", sagSearch: "enrofloxacino" };
  }
  if (n.includes("pancreatitis")) return { reg: "SAG-VET-2015-011", sagSearch: "maropitant" };
  if (n.includes("panleucopenia")) return { reg: "SAG-VET-2015-020", sagSearch: "ampicilina" };
  if (n.includes("dermatofitosis") || n.includes("tiña")) return { reg: "SAG-VET-2015-022", sagSearch: "itraconazol" };
  if (n.includes("insecticida")) return { reg: "SAG-VET-2015-027", sagSearch: "diazepam" };
  if (n.includes("aspirina") || n.includes("aine")) return { reg: "SAG-VET-2015-014", sagSearch: "omeprazol" };
  if (n.includes("hepátic") || n.includes("hepatic") || n.includes("lipidosis")) {
    return { reg: "SAG-VET-2015-007", sagSearch: "ursodesoxi" };
  }
  if (n.includes("rodenticida")) return { reg: "SAG-VET-2015-008", sagSearch: "vitamina" };
  if (n.includes("gingivoestomatitis")) return { reg: "SAG-VET-2015-006", sagSearch: "clindamicina" };
  if (n.includes("inmunodeficiencia") || n.includes("fiv")) {
    return { reg: "SAG-VET-2015-005", sagSearch: "metronidazol" };
  }
  if (n.includes("respiratoria") || n.includes("conjuntivitis") || n.includes("leucemia") || n.includes("felv")) {
    return { reg: "SAG-VET-2015-002", sagSearch: "doxiciclina" };
  }
  return { reg: "SAG-VET-2015-001", sagSearch: "amoxicilina" };
}

export default function P07DosisRag() {
  const [searchParams] = useSearchParams();
  const enfermedadElegida = searchParams.get("enfermedad") || "";
  const autoCalc = searchParams.get("autocalc") === "1";
  const [casos, setCasos] = useState([]);
  const [pacientesMap, setPacientesMap] = useState({});
  const [medicamentos, setMedicamentos] = useState([]);
  const [casoId, setCasoId] = useState("");
  const [dosisRefId, setDosisRefId] = useState("");
  const [pesoKg, setPesoKg] = useState("4.0");
  const [calculo, setCalculo] = useState(null);

  const [pregunta, setPregunta] = useState("");
  const [mensajes, setMensajes] = useState([]);
  const [loadingChat, setLoadingChat] = useState(false);
  const [sagQuery, setSagQuery] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    const paramCaso = searchParams.get("caso");
    Promise.all([apiRequest("/casos"), apiRequest("/medicamentos"), apiRequest("/pacientes")])
      .then(([casosData, medsData, pacsData]) => {
        const map = {};
        pacsData.forEach((p) => {
          map[p.id] = p;
        });
        setPacientesMap(map);
        setCasos(casosData);

        let selected = null;
        if (paramCaso && casosData.some((c) => c.id === paramCaso)) {
          selected = casosData.find((c) => c.id === paramCaso);
        } else if (casosData.length > 0) {
          selected = casosData[0];
        }
        if (selected) {
          setCasoId(selected.id);
          if (selected.peso_kg) setPesoKg(String(selected.peso_kg));
        }
        setMedicamentos(medsData);

        let chosenRef = null;
        if (enfermedadElegida) {
          const hint = matchDrugRegForDisease(enfermedadElegida);
          const matchedMed = medsData.find(
            (m) => m.registro_sag === hint.reg && m.dosis_referencia?.length > 0
          );
          if (matchedMed) {
            chosenRef = matchedMed.dosis_referencia[0];
            setSagQuery(hint.sagSearch);
          }
        }
        if (!chosenRef) {
          const firstMedWithRef = medsData.find((m) => m.dosis_referencia?.length > 0);
          if (firstMedWithRef) chosenRef = firstMedWithRef.dosis_referencia[0];
        }
        if (chosenRef) {
          setDosisRefId(String(chosenRef.id));
          if (autoCalc && selected) {
            const pesoCalculo = selected.peso_kg ? String(selected.peso_kg) : "4.0";
            apiRequest("/dosis/calcular", {
              method: "POST",
              body: JSON.stringify({
                caso_id: selected.id,
                dosis_referencia_id: Number(chosenRef.id),
                peso_kg: pesoCalculo,
              }),
            })
              .then(setCalculo)
              .catch((err) => setError(err.message));
          }
        }
      })
      .catch((err) => setError(err.message));
  }, [searchParams, enfermedadElegida, autoCalc]);

  useEffect(() => {
    if (!casoId) return;
    apiRequest(`/casos/${casoId}/chat`)
      .then(setMensajes)
      .catch((err) => setError(err.message));
  }, [casoId]);

  const filteredSag = useMemo(() => {
    const q = sagQuery.trim().toLowerCase();
    if (!q) return medicamentos.slice(0, 12);
    return medicamentos
      .filter(
        (m) =>
          m.nombre_comercial.toLowerCase().includes(q) ||
          m.principio_activo.toLowerCase().includes(q) ||
          m.registro_sag.toLowerCase().includes(q)
      )
      .slice(0, 20);
  }, [medicamentos, sagQuery]);

  async function handleCalcularDosis(e) {
    e.preventDefault();
    setError("");
    try {
      const res = await apiRequest("/dosis/calcular", {
        method: "POST",
        body: JSON.stringify({
          caso_id: casoId,
          dosis_referencia_id: Number(dosisRefId),
          peso_kg: pesoKg,
        }),
      });
      setCalculo(res);
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleEnviarPregunta(e) {
    e.preventDefault();
    if (!casoId || !pregunta.trim() || loadingChat) return;
    setError("");
    setLoadingChat(true);
    try {
      await apiRequest(`/casos/${casoId}/chat`, {
        method: "POST",
        body: JSON.stringify({ pregunta }),
      });
      setPregunta("");
      const updated = await apiRequest(`/casos/${casoId}/chat`);
      setMensajes(updated);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingChat(false);
    }
  }

  function handleSelectCaso(nextId) {
    setCasoId(nextId);
    setCalculo(null);
    const found = casos.find((c) => c.id === nextId);
    if (found?.peso_kg) setPesoKg(String(found.peso_kg));
  }

  function formatCasoLabel(c) {
    const pac = c.paciente_id ? pacientesMap[c.paciente_id] : null;
    const pacTxt = pac ? `${pac.nombre} (${pac.tutor_nombre})` : "Sin paciente";
    return `${pacTxt} · ${c.tipo.toUpperCase()} · ${c.peso_kg ?? "s/p"} kg · ${new Date(c.creado_en).toLocaleDateString()}`;
  }

  return (
    <div>
      <h1 style={{ marginBottom: 14 }}>
        Dosificación y consulta bibliográfica
      </h1>

      {error && (
        <div className="alert alert-danger" role="alert">
          {error}
        </div>
      )}

      {enfermedadElegida && (
        <div className="alert alert-ok" role="status">
          <strong>Orientación seleccionada:</strong> {enfermedadElegida} — dosis de referencia del manual calculada según peso del paciente (validar siempre criterio médico veterinario).
        </div>
      )}

      <div className="field" style={{ maxWidth: 520 }}>
        <label htmlFor="p07-caso">Caso clínico activo</label>
        <select id="p07-caso" value={casoId} onChange={(e) => handleSelectCaso(e.target.value)}>
          {casos.map((c) => (
            <option key={c.id} value={c.id}>
              {formatCasoLabel(c)}
            </option>
          ))}
        </select>
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 280px), 1fr))",
          gap: 18,
          marginBottom: 20,
        }}
      >
        <section className="card">
          <h2 style={{ fontSize: 16, marginBottom: 10 }}>Calculadora de dosis por peso (0.1 – 15.0 kg)</h2>
          <form onSubmit={handleCalcularDosis}>
            <div className="field">
              <label htmlFor="p07-med">Medicamento y vía (referencia)</label>
              <select
                id="p07-med"
                value={dosisRefId}
                onChange={(e) => setDosisRefId(e.target.value)}
              >
                {medicamentos.flatMap((m) =>
                  (m.dosis_referencia || []).map((r) => (
                    <option key={r.id} value={r.id}>
                      {m.nombre_comercial} ({r.via}: {r.dosis_min}–{r.dosis_max} {r.unidad})
                    </option>
                  ))
                )}
              </select>
            </div>
            <div className="field">
              <label htmlFor="p07-peso">Peso felino (kg)</label>
              <input
                id="p07-peso"
                type="number"
                inputMode="decimal"
                step="0.01"
                min="0.1"
                max="15.0"
                required
                value={pesoKg}
                onChange={(e) => setPesoKg(e.target.value)}
              />
            </div>
            <button type="submit" className="btn btn-brand" disabled={!casoId || !dosisRefId}>
              Calcular dosis exacta
            </button>
          </form>

          {calculo && (
            <div className="alert alert-ok" style={{ marginTop: 14 }}>
              <div>
                <strong>{calculo.medicamento}</strong> ({calculo.via})
              </div>
              <div>
                Rango: <strong>{calculo.resultado_min_mg} – {calculo.resultado_max_mg} mg</strong>
                {calculo.resultado_min_ml && (
                  <> ({calculo.resultado_min_ml} – {calculo.resultado_max_ml} mL)</>
                )}
              </div>
              <div style={{ fontSize: 12, marginTop: 4 }}>{calculo.alerta_sag}</div>
            </div>
          )}
        </section>

        <section className="card">
          <h2 style={{ fontSize: 16, marginBottom: 10 }}>Consulta al manual clínico</h2>
          <div
            style={{
              maxHeight: 280,
              overflowY: "auto",
              border: "1px solid var(--border)",
              borderRadius: 10,
              padding: 12,
              marginBottom: 12,
              background: "#f8fafc",
            }}
          >
            {mensajes.length === 0 ? (
              <p style={{ color: "var(--ink-secondary)", fontSize: 13 }}>
                Consulta sobre fichas publicadas del manual clínico.
              </p>
            ) : (
              mensajes.map((m) => (
                <div key={m.id} style={{ marginBottom: 10 }}>
                  <strong>{m.autor === "usuario" ? "Profesional" : "Asistente bibliográfico"}:</strong>
                  <div style={{ marginTop: 2 }}>{renderSafeFormattedText(m.contenido)}</div>
                  {m.sin_respaldo && (
                    <div>
                      <span className="badge badge-warning">Sin respaldo en el manual</span>
                    </div>
                  )}
                  {m.citas?.length > 0 && (
                    <div style={{ fontSize: 12, color: "var(--ink-secondary)", marginTop: 2 }}>
                      Referencia:{" "}
                      {m.citas
                        .map((c) => `${c.fuente} (p. ${c.pagina})`)
                        .join(" · ")}
                    </div>
                  )}
                </div>
              ))
            )}
          </div>

          <form onSubmit={handleEnviarPregunta} style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <input
              aria-label="Pregunta clínica RAG"
              style={{
                flex: "1 1 200px",
                minHeight: 44,
                padding: "10px 12px",
                borderRadius: 10,
                border: "1.5px solid var(--border)",
              }}
              value={pregunta}
              onChange={(e) => setPregunta(e.target.value)}
              placeholder="Ej. ¿Qué signos presenta la obstrucción uretral felina?"
            />
            <button type="submit" className="btn btn-brand" disabled={!casoId || loadingChat}>
              {loadingChat ? "Buscando en el manual..." : "Consultar"}
            </button>
          </form>
        </section>
      </div>

      <section className="card">
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            flexWrap: "wrap",
            gap: 10,
            marginBottom: 12,
          }}
        >
          <h2 style={{ fontSize: 16 }}>
            Catálogo Oficial SAG Felino ({medicamentos.length} medicamentos autorizados)
          </h2>
          <input
            aria-label="Buscar medicamento SAG"
            style={{
              minHeight: 44,
              padding: "8px 12px",
              borderRadius: 10,
              border: "1.5px solid var(--border-strong)",
              width: "100%",
              maxWidth: 320,
              minWidth: 0,
            }}
            value={sagQuery}
            onChange={(e) => setSagQuery(e.target.value)}
            placeholder="Buscar por nombre, principio o SAG..."
          />
        </div>

        <div className="table-wrap">
          <table className="table-cards">
            <thead>
              <tr>
                <th>Registro SAG</th>
                <th>Nombre Comercial</th>
                <th>Principio Activo</th>
                <th>Condición de Venta</th>
              </tr>
            </thead>
            <tbody>
              {filteredSag.map((m) => (
                <tr key={m.id}>
                  <td data-label="Registro SAG"><strong>{m.registro_sag}</strong></td>
                  <td data-label="Producto">{m.nombre_comercial}</td>
                  <td data-label="Principio">{m.principio_activo}</td>
                  <td data-label="Condición">
                    <span className={`badge ${m.activo ? "badge-ok" : "badge-danger"}`}>
                      {m.condicion_venta}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
