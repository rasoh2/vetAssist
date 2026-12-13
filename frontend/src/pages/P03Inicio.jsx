import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiRequest } from "../api/client";
import TriageAssistant from "../components/TriageAssistant";
import { useAuth } from "../context/AuthContext";

export default function P03Inicio() {
  const { user } = useAuth();
  const [casos, setCasos] = useState([]);
  const [pacientesMap, setPacientesMap] = useState({});
  const [fichasRevision, setFichasRevision] = useState([]);
  const [statusMsg, setStatusMsg] = useState("");
  const [error, setError] = useState("");

  const loadData = useCallback(async () => {
    try {
      const [casosData, fichasData, pacientesData] = await Promise.all([
        apiRequest("/casos"),
        apiRequest("/fichas?estado=en_revision"),
        apiRequest("/pacientes"),
      ]);
      setCasos(casosData);
      setFichasRevision(fichasData);
      const map = {};
      pacientesData.forEach((p) => {
        map[p.id] = p.nombre;
      });
      setPacientesMap(map);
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
      setStatusMsg(`Ficha #${fichaId} validada por revisión clínica cruzada.`);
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
        <h1 style={{ fontSize: 24 }}>Inicio clínico</h1>
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <Link to="/pacientes" className="btn btn-outline">
            + Pacientes y tutores
          </Link>
          <Link to="/casos/nuevo" className="btn btn-outline">
            Nueva atención
          </Link>
        </div>
      </div>

      {error && <div className="alert alert-danger" role="alert">{error}</div>}
      {statusMsg && <div className="alert alert-ok" role="status">{statusMsg}</div>}

      <TriageAssistant />

      <section className="card table-wrap" style={{ marginBottom: 20 }}>
        <h2 style={{ fontSize: 16, marginBottom: 12 }}>Casos recientes ({casos.length})</h2>
        {casos.length === 0 ? (
          <p style={{ color: "var(--ink-secondary)" }}>
            Aún no tienes casos registrados. Responde el asistente de arriba para iniciar una atención guiada.
          </p>
        ) : (
          <table className="table-cards">
            <thead>
              <tr>
                <th>Paciente</th>
                <th>Tipo</th>
                <th>Estado</th>
                <th>Peso (kg)</th>
                <th>Signos</th>
                <th>Fecha</th>
                <th>Acción</th>
              </tr>
            </thead>
            <tbody>
              {casos.map((c) => (
                <tr key={c.id}>
                  <td data-label="Paciente">
                    <strong>{c.paciente_id ? pacientesMap[c.paciente_id] || "Paciente felino" : "Sin vincular"}</strong>
                  </td>
                  <td data-label="Tipo">
                    <span className={`badge ${c.tipo === "emergencia" ? "badge-danger" : "badge-neutral"}`}>
                      {c.tipo}
                    </span>
                  </td>
                  <td data-label="Estado">{c.estado}</td>
                  <td data-label="Peso (kg)">{c.peso_kg ?? "—"}</td>
                  <td data-label="Signos">{c.signos?.length || 0} confirmados</td>
                  <td data-label="Fecha">{new Date(c.creado_en).toLocaleString()}</td>
                  <td data-label="Acción">
                    <Link to={`/asistencia?caso=${c.id}`} className="btn btn-outline">
                      Revisar caso →
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      <section className="card table-wrap">
        <h2 style={{ fontSize: 16, marginBottom: 12 }}>
          Fichas clínicas pendientes de revisión ({fichasRevision.length})
        </h2>
        {fichasRevision.length === 0 ? (
          <p style={{ color: "var(--ink-secondary)" }}>No hay fichas esperando validación clínica.</p>
        ) : (
          <table className="table-cards">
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
                    <td data-label="Enfermedad">
                      <strong>{f.enfermedad_nombre}</strong> (v{f.version})
                    </td>
                    <td data-label="Fuente">{f.fuente_titulo} · p. {f.pagina}</td>
                    <td data-label="Estado">
                      {f.revisor_id ? (
                        <span className="badge badge-ok">Validada</span>
                      ) : (
                        <span className="badge badge-warning">Pendiente</span>
                      )}
                    </td>
                    <td data-label="Acción">
                      {canValidate ? (
                        <button
                          type="button"
                          className="btn btn-brand"
                          onClick={() => handleValidarFicha(f.id)}
                        >
                          Validar ficha
                        </button>
                      ) : (
                        <span style={{ fontSize: 12, color: "var(--ink-secondary)" }}>
                          {f.revisor_id ? "Lista para publicar por administración" : "Requiere validación de otro profesional"}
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
