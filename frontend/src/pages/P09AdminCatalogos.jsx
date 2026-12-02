import { useCallback, useEffect, useState } from "react";
import { apiRequest } from "../api/client";

export default function P09AdminCatalogos() {
  const [cargas, setCargas] = useState([]);
  const [fichas, setFichas] = useState([]);
  const [auditoria, setAuditoria] = useState([]);
  const [file, setFile] = useState(null);
  const [statusMsg, setStatusMsg] = useState("");
  const [error, setError] = useState("");

  const loadAll = useCallback(async () => {
    try {
      const [cargasData, fichasData, audData] = await Promise.all([
        apiRequest("/admin/cargas"),
        apiRequest("/admin/fichas"),
        apiRequest("/admin/auditoria?limit=25"),
      ]);
      setCargas(cargasData);
      setFichas(fichasData);
      setAuditoria(audData);
    } catch (err) {
      setError(err.message);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  async function handleUploadCsv(e) {
    e.preventDefault();
    if (!file) return;
    setError("");
    setStatusMsg("");
    try {
      const formData = new FormData();
      formData.append("file", file);
      const res = await apiRequest("/admin/cargas/sag-csv", {
        method: "POST",
        body: formData,
      });
      setStatusMsg(`CSV SAG procesado: ${res.filas_cargadas} medicamento(s) actualizados.`);
      setFile(null);
      await loadAll();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handlePublicarFicha(fichaId) {
    setError("");
    setStatusMsg("");
    try {
      await apiRequest(`/admin/fichas/${fichaId}/publicar`, { method: "POST" });
      setStatusMsg(`Ficha #${fichaId} publicada e indexada en pgvector.`);
      await loadAll();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <h1 style={{ fontSize: 22, marginBottom: 14 }}>
        P09 · Catálogos SAG, Fichas Clínicas y Bitácora Inmutable
      </h1>

      {error && <div className="alert alert-danger" role="alert">{error}</div>}
      {statusMsg && <div className="alert alert-ok" role="status">{statusMsg}</div>}

      <section className="card" style={{ marginBottom: 20 }}>
        <h2 style={{ fontSize: 16, marginBottom: 10 }}>
          Carga Catálogo SAG (.csv o Listado Excel .xls oficial, SEC-010, máx. 5 MB)
        </h2>
        <form onSubmit={handleUploadCsv} style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
          <input
            aria-label="Archivo CSV o Excel SAG"
            type="file"
            accept=".csv,.xls,text/csv,application/vnd.ms-excel"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
          />
          <button type="submit" className="btn btn-brand" disabled={!file}>
            Subir y validar catálogo SAG
          </button>
        </form>
        {cargas.length > 0 && (
          <div style={{ marginTop: 14 }}>
            <div className="alert alert-ok" style={{ marginBottom: 8 }}>
              <strong>Catálogo SAG activo:</strong> {cargas[0].archivo_nombre} (
              {cargas[0].filas_cargadas}/{cargas[0].filas_leidas} registros felinos) — subido el{" "}
              {new Date(cargas[0].creado_en).toLocaleString()}.
            </div>
            {cargas.length > 1 && (
              <details>
                <summary style={{ cursor: "pointer", fontSize: 13, color: "var(--ink-secondary)" }}>
                  Ver historial anterior ({cargas.length - 1})
                </summary>
                <div className="table-wrap" style={{ marginTop: 8 }}>
                  <table>
                    <thead>
                      <tr>
                        <th>Archivo</th>
                        <th>Estado</th>
                        <th>Cargadas</th>
                        <th>Fecha</th>
                      </tr>
                    </thead>
                    <tbody>
                      {cargas.slice(1).map((c) => (
                        <tr key={c.id} title={`SHA-256: ${c.hash_sha256}`}>
                          <td>{c.archivo_nombre}</td>
                          <td>
                            <span className={`badge ${c.estado === "completada" ? "badge-ok" : "badge-danger"}`}>
                              {c.estado}
                            </span>
                          </td>
                          <td>{c.filas_cargadas}/{c.filas_leidas}</td>
                          <td>{new Date(c.creado_en).toLocaleString()}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </details>
            )}
          </div>
        )}
      </section>

      <section className="card table-wrap" style={{ marginBottom: 20 }}>
        <h2 style={{ fontSize: 16, marginBottom: 10 }}>Fichas clínicas ({fichas.length})</h2>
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
            {fichas.map((f) => (
              <tr key={f.id}>
                <td><strong>{f.enfermedad_nombre}</strong> (v{f.version})</td>
                <td>{f.fuente_titulo} · p. {f.pagina}</td>
                <td>
                  <span className={`badge ${f.estado === "publicada" ? "badge-ok" : "badge-warning"}`}>
                    {f.estado}
                  </span>
                </td>
                <td>
                  {f.estado === "en_revision" && f.revisor_id ? (
                    <button type="button" className="btn btn-brand" onClick={() => handlePublicarFicha(f.id)}>
                      Publicar + Indexar
                    </button>
                  ) : (
                    <span style={{ fontSize: 12, color: "var(--ink-secondary)" }}>
                      {f.estado === "publicada" ? "Activa en pgvector" : "Requiere validación RF12"}
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="card table-wrap">
        <h2 style={{ fontSize: 16, marginBottom: 10 }}>Bitácora Inmutable (últimos {auditoria.length} eventos)</h2>
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Acción</th>
              <th>Entidad</th>
              <th>Fecha</th>
            </tr>
          </thead>
          <tbody>
            {auditoria.map((a) => (
              <tr key={a.id}>
                <td>#{a.id}</td>
                <td><strong>{a.accion}</strong></td>
                <td>{a.entidad}</td>
                <td>{new Date(a.creado_en).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
