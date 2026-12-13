import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { apiRequest } from "../api/client";

export default function P06Asistencia() {
  const [searchParams] = useSearchParams();
  const [casos, setCasos] = useState([]);
  const [pacientesMap, setPacientesMap] = useState({});
  const [selectedId, setSelectedId] = useState("");
  const [sugerencias, setSugerencias] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const calcularParaCaso = useCallback(async (id) => {
    if (!id) return;
    setError("");
    setLoading(true);
    try {
      const res = await apiRequest(`/casos/${id}/sugerencias`, { method: "POST" });
      setSugerencias(res);
    } catch (err) {
      setSugerencias([]);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const paramCaso = searchParams.get("caso");
    Promise.all([apiRequest("/casos"), apiRequest("/pacientes")])
      .then(([casosData, pacsData]) => {
        const map = {};
        pacsData.forEach((p) => {
          map[p.id] = p;
        });
        setPacientesMap(map);
        setCasos(casosData);

        let target = null;
        if (paramCaso && casosData.some((c) => c.id === paramCaso)) {
          target = casosData.find((c) => c.id === paramCaso);
        } else if (casosData.length > 0) {
          target = casosData[0];
        }
        if (target) {
          setSelectedId(target.id);
          if ((target.signos?.length || 0) > 0) {
            calcularParaCaso(target.id);
          }
        }
      })
      .catch((err) => setError(err.message));
  }, [searchParams, calcularParaCaso]);

  const activeCaso = casos.find((c) => c.id === selectedId) || null;

  function formatCasoLabel(c) {
    const pac = c.paciente_id ? pacientesMap[c.paciente_id] : null;
    const pacTxt = pac ? `${pac.nombre} (${pac.tutor_nombre})` : "Sin paciente";
    return `${pacTxt} · ${c.tipo.toUpperCase()} · ${c.signos?.length || 0} signos · ${new Date(c.creado_en).toLocaleDateString()}`;
  }

  return (
    <div>
      <h1 style={{ fontSize: 22, marginBottom: 14 }}>
        P06 · Asistencia Diagnóstica (MotorReglas Determinista)
      </h1>

      {error && (
        <div className="alert alert-danger" role="alert">
          {error}
        </div>
      )}

      <section className="card" style={{ marginBottom: 20 }}>
        <div style={{ display: "flex", gap: 12, flexWrap: "wrap", alignItems: "flex-end" }}>
          <div className="field" style={{ flex: 1, minWidth: 260, marginBottom: 0 }}>
            <label htmlFor="p06-caso">Seleccionar caso clínico</label>
            <select
              id="p06-caso"
              value={selectedId}
              onChange={(e) => {
                const nextId = e.target.value;
                setSelectedId(nextId);
                const found = casos.find((c) => c.id === nextId);
                if (found && (found.signos?.length || 0) > 0) {
                  calcularParaCaso(nextId);
                } else {
                  setSugerencias([]);
                }
              }}
            >
              {casos.map((c) => (
                <option key={c.id} value={c.id}>
                  {formatCasoLabel(c)}
                </option>
              ))}
            </select>
          </div>
          <button
            type="button"
            className="btn btn-brand"
            disabled={!selectedId || loading}
            onClick={() => calcularParaCaso(selectedId)}
          >
            {loading ? "Calculando..." : "Recalcular ranking determinista"}
          </button>
          {selectedId && (
            <Link to={`/dosis-rag?caso=${selectedId}`} className="btn btn-outline">
              Ir a Dosis y RAG (P07) →
            </Link>
          )}
        </div>

        {activeCaso && activeCaso.signos?.length > 0 && (
          <div style={{ marginTop: 12, display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
            <span style={{ fontSize: 12, fontWeight: 700, color: "var(--ink-secondary)" }}>
              Signos confirmados:
            </span>
            {activeCaso.signos.map((s) => (
              <span key={s.signo_id} className="badge badge-neutral">
                {s.nombre}
              </span>
            ))}
          </div>
        )}
      </section>

      {sugerencias.length === 0 ? (
        <section className="card">
          <p style={{ color: "var(--ink-secondary)" }}>
            {loading
              ? "Calculando ranking determinista..."
              : "Selecciona un caso con signos confirmados para ver el ranking determinista con citas del manual clínico."}
          </p>
        </section>
      ) : (
        <div style={{ display: "grid", gap: 14 }}>
          {sugerencias.map((s) => (
            <article key={s.enfermedad_id} className="card">
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  flexWrap: "wrap",
                  gap: 8,
                  marginBottom: 8,
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                  <span className="badge badge-warning">{s.rotulo}</span>
                  <strong style={{ fontSize: 16 }}>
                    #{s.posicion} · {s.enfermedad_nombre}
                  </strong>
                  {s.es_emergencia && <span className="badge badge-danger">Emergencia</span>}
                </div>
                <strong style={{ fontSize: 18, color: "var(--brand)" }}>
                  {Number(s.puntaje).toFixed(1)} %
                </strong>
              </div>
              <p style={{ marginBottom: 8 }}>{s.explicacion}</p>
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  flexWrap: "wrap",
                  gap: 10,
                }}
              >
                <div style={{ fontSize: 13, color: "var(--ink-secondary)" }}>
                  Fuente:{" "}
                  {s.citas
                    .map((c) => `${c.fuente} (${c.autor}, p. ${c.pagina})`)
                    .join(" · ")}
                </div>
                <Link
                  to={`/dosis-rag?caso=${selectedId}&enfermedad=${encodeURIComponent(s.enfermedad_nombre)}&autocalc=1`}
                  className="btn btn-brand"
                >
                  Elegir y calcular medicamento →
                </Link>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
