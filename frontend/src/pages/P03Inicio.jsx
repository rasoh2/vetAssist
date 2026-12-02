import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function P03Inicio() {
  const { user } = useAuth();
  const [casos, setCasos] = useState([]);
  const [fichasRevision, setFichasRevision] = useState([]);
  const [statusMsg, setStatusMsg] = useState("");
  const [error, setError] = useState("");

  const loadData = useCallback(async () => {
    try {
      const [casosData, fichasData] = await Promise.all([
        apiRequest("/casos"),
        apiRequest("/fichas?estado=en_revision"),
      ]);
      setCasos(casosData);
      setFichasRevision(fichasData);
    } catch (err) {
      setError(err.message);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  async function handleValidarFicha(fichaId) {
    setError("");
    setStatusMsg("");
    try {
      await apiRequest(`/fichas/${fichaId}/validar`, { method: "POST" });
      setStatusMsg(`Ficha #${fichaId} validada por revisión cruzada RF12.`);
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: 12,
          marginBottom: 18,
        }}
      >
        <h1 style={{ fontSize: 22 }}>P03 · Inicio / Bandeja Clínica</h1>
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <Link to="/casos/nuevo" className="btn btn-brand">
            + Nuevo Caso (P05)
          </Link>
          <Link to="/pacientes" className="btn btn-outline">
            Pacientes (P04)
          </Link>
        </div>
      </div>

      {error && <div className="alert alert-danger" role="alert">{error}</div>}
      {statusMsg && <div className="alert alert-ok" role="status">{statusMsg}</div>}

      <section className="card table-wrap" style={{ marginBottom: 20 }}>
        <h2 style={{ fontSize: 16, marginBottom: 12 }}>Casos recientes ({casos.length})</h2>
        {casos.length === 0 ? (
          <p style={{ color: "var(--ink-secondary)" }}>
            Aún no tienes casos registrados. Crea uno en <strong>P05 · Nuevo Caso</strong>.
          </p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Tipo</th>
                <th>Estado</th>
                <th>Peso (kg)</th>
                <th>Signos</th>
                <th>Fecha</th>
              </tr>
            </thead>
            <tbody>
              {casos.map((c) => (
                <tr key={c.id}>
                  <td>
                    <span className={`badge ${c.tipo === "emergencia" ? "badge-danger" : "badge-neutral"}`}>
                      {c.tipo}
                    </span>
                  </td>
                  <td>{c.estado}</td>
                  <td>{c.peso_kg ?? "—"}</td>
                  <td>{c.signos?.length || 0} confirmados</td>
                  <td>{new Date(c.creado_en).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      <section className="card table-wrap">
        <h2 style={{ fontSize: 16, marginBottom: 12 }}>
          Fichas pendientes de revisión cruzada RF12 ({fichasRevision.length})
        </h2>
        {fichasRevision.length === 0 ? (
          <p style={{ color: "var(--ink-secondary)" }}>No hay fichas esperando validación clínica.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Enfermedad</th>
                <th>Fuente / Pág.</th>
                <th>Estado</th>
                <th>Acción</th>
              </tr>
            </thead>
            <tbody>
              {fichasRevision.map((f) => {
                const canValidate = !f.revisor_id && f.redactor_id !== user?.id;
                return (
                  <tr key={f.id}>
                    <td>
                      <strong>{f.enfermedad_nombre}</strong> (v{f.version})
                    </td>
                    <td>{f.fuente_titulo} · p. {f.pagina}</td>
                    <td>
                      {f.revisor_id ? (
                        <span className="badge badge-ok">Validada RF12</span>
                      ) : (
                        <span className="badge badge-warning">Pendiente</span>
                      )}
                    </td>
                    <td>
                      {canValidate ? (
                        <button
                          type="button"
                          className="btn btn-brand"
                          onClick={() => handleValidarFicha(f.id)}
                        >
                          Validar (RF12)
                        </button>
                      ) : (
                        <span style={{ fontSize: 12, color: "var(--ink-secondary)" }}>
                          {f.revisor_id ? "Lista para publicar en P09" : "Redactor no puede auto-validar"}
                        </span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </section>
    </div>
  );
}
