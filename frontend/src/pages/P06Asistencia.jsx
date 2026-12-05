import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { apiRequest } from "../api/client";

export default function P06Asistencia() {
  const [searchParams] = useSearchParams();
  const [casos, setCasos] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [sugerencias, setSugerencias] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const paramCaso = searchParams.get("caso");
    apiRequest("/casos")
      .then((data) => {
        setCasos(data);
        if (paramCaso && data.some((c) => c.id === paramCaso)) {
          setSelectedId(paramCaso);
        } else if (data.length > 0) {
          setSelectedId(data[0].id);
        }
      })
      .catch((err) => setError(err.message));
  }, [searchParams]);

  async function handleCalcular() {
    if (!selectedId) return;
    setError("");
    setLoading(true);
    try {
      const res = await apiRequest(`/casos/${selectedId}/sugerencias`, { method: "POST" });
      setSugerencias(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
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
          <div className="field" style={{ flex: 1, minWidth: 240, marginBottom: 0 }}>
            <label htmlFor="p06-caso">Seleccionar caso clínico</label>
            <select
              id="p06-caso"
              value={selectedId}
              onChange={(e) => setSelectedId(e.target.value)}
            >
              {casos.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.tipo.toUpperCase()} · {c.signos?.length || 0} signos ·{" "}
                  {new Date(c.creado_en).toLocaleDateString()}
                </option>
              ))}
            </select>
          </div>
          <button
            type="button"
            className="btn btn-brand"
            disabled={!selectedId || loading}
            onClick={handleCalcular}
          >
            {loading ? "Calculando..." : "Calcular ranking determinista"}
          </button>
          {selectedId && (
            <Link to={`/dosis-rag?caso=${selectedId}`} className="btn btn-outline">
              Ir a Dosis y RAG (P07) →
            </Link>
          )}
        </div>
      </section>

      {sugerencias.length === 0 ? (
        <section className="card">
          <p style={{ color: "var(--ink-secondary)" }}>
            Selecciona un caso con signos confirmados y presiona calcular para ver el ranking
            determinista con citas del manual clínico.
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
              <div style={{ fontSize: 13, color: "var(--ink-secondary)" }}>
                Fuente:{" "}
                {s.citas
                  .map((c) => `${c.fuente} (${c.autor}, p. ${c.pagina})`)
                  .join(" · ")}
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
