import { useCallback, useEffect, useState } from "react";
import { apiRequest } from "../api/client";

export default function P09AdminCatalogos() {
  const [cargas, setCargas] = useState([]);
  const [fichas, setFichas] = useState([]);
  const [enfermedades, setEnfermedades] = useState([]);
  const [fuentes, setFuentes] = useState([]);
  const [auditoria, setAuditoria] = useState([]);

  const [file, setFile] = useState(null);
  const [enfId, setEnfId] = useState("");
  const [fuenteId, setFuenteId] = useState("");
  const [pagina, setPagina] = useState("");
  const [contenido, setContenido] = useState("");

  const [statusMsg, setStatusMsg] = useState("");
  const [error, setError] = useState("");

  const loadAll = useCallback(async () => {
    try {
      const [cargasData, fichasData, audData, enfData, fuentesData] = await Promise.all([
        apiRequest("/admin/cargas"),
        apiRequest("/admin/fichas"),
        apiRequest("/admin/auditoria?limit=25"),
        apiRequest("/admin/enfermedades"),
        apiRequest("/admin/fuentes"),
      ]);
      setCargas(cargasData);
      setFichas(fichasData);
      setAuditoria(audData);
      setEnfermedades(enfData);
      setFuentes(fuentesData);
      if (enfData.length > 0) setEnfId((prev) => prev || String(enfData[0].id));
      if (fuentesData.length > 0) setFuenteId((prev) => prev || String(fuentesData[0].id));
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
      setStatusMsg(`Catálogo SAG procesado: ${res.filas_cargadas} medicamento(s) felinos cargados.`);
      setFile(null);
      await loadAll();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleCreateFicha(e) {
    e.preventDefault();
    setError("");
    setStatusMsg("");
    try {
      const created = await apiRequest("/admin/fichas", {
        method: "POST",
        body: JSON.stringify({
          enfermedad_id: Number(enfId),
          fuente_id: Number(fuenteId),
          pagina,
          contenido,
          enviar_a_revision: true,
        }),
      });
      setStatusMsg(
        `Ficha #${created.id} enviada a revisión clínica cruzada. Un médico veterinario debe validarla antes de publicar.`
      );
      setPagina("");
      setContenido("");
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
      setStatusMsg(`Ficha #${fichaId} publicada e indexada para consulta clínica.`);
      await loadAll();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <h1 style={{ marginBottom: 14 }}>
        Catálogo SAG, fichas clínicas y auditoría
      </h1>

      {error && <div className="alert alert-danger" role="alert">{error}</div>}
      {statusMsg && <div className="alert alert-ok" role="status">{statusMsg}</div>}

      <section className="card" style={{ marginBottom: 20 }}>
        <h2 style={{ fontSize: 16, marginBottom: 10 }}>
          Carga de catálogo SAG (.csv o Listado Excel .xls oficial, máx. 5 MB)
        </h2>
        <form onSubmit={handleUploadCsv} style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
          <input
            aria-label="Archivo CSV o Excel SAG"
            type="file"
            accept=".csv,.xls,text/csv,application/vnd.ms-excel"
            style={{ maxWidth: "100%" }}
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

      <section className="card" style={{ marginBottom: 20 }}>
        <h2 style={{ fontSize: 16, marginBottom: 10 }}>
          Redactar nueva versión de ficha clínica (revisión cruzada)
        </h2>
        <form onSubmit={handleCreateFicha}>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 180px), 1fr))", gap: 12 }}>
            <div className="field">
              <label htmlFor="ficha-enf">Enfermedad felina</label>
              <select id="ficha-enf" value={enfId} onChange={(e) => setEnfId(e.target.value)}>
                {enfermedades.map((e) => (
                  <option key={e.id} value={e.id}>{e.nombre}</option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="ficha-fuente">Fuente bibliográfica</label>
              <select id="ficha-fuente" value={fuenteId} onChange={(e) => setFuenteId(e.target.value)}>
                {fuentes.map((f) => (
                  <option key={f.id} value={f.id}>{f.titulo}</option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="ficha-pag">Página exacta</label>
              <input
                id="ficha-pag"
                required
                value={pagina}
                onChange={(e) => setPagina(e.target.value)}
                placeholder="Ej. 142-143"
              />
            </div>
          </div>
          <div className="field">
            <label htmlFor="ficha-cont">Contenido clínico (mínimo 20 caracteres)</label>
            <textarea
              id="ficha-cont"
              rows={3}
              required
              minLength={20}
              value={contenido}
              onChange={(e) => setContenido(e.target.value)}
              placeholder="Resumen clínico respaldado en Muñoz Rascón et al. (2015)..."
            />
          </div>
          <button type="submit" className="btn btn-brand" disabled={!enfId || !fuenteId}>
            Enviar a revisión clínica
          </button>
        </form>
      </section>

      <section className="card table-wrap" style={{ marginBottom: 20 }}>
        <h2 style={{ fontSize: 16, marginBottom: 10 }}>Fichas clínicas ({fichas.length})</h2>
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
            {fichas.map((f) => (
              <tr key={f.id}>
                <td data-label="Enfermedad"><strong>{f.enfermedad_nombre}</strong> (v{f.version})</td>
                <td data-label="Fuente">{f.fuente_titulo} · p. {f.pagina}</td>
                <td data-label="Estado">
                  <span className={`badge ${f.estado === "publicada" ? "badge-ok" : "badge-warning"}`}>
                    {f.estado}
                  </span>
                </td>
                <td data-label="Acción">
                  {f.estado === "en_revision" && f.revisor_id ? (
                    <button type="button" className="btn btn-brand" onClick={() => handlePublicarFicha(f.id)}>
                      Publicar + Indexar
                    </button>
                  ) : (
                    <span style={{ fontSize: 12, color: "var(--ink-secondary)" }}>
                      {f.estado === "publicada" ? "Publicada" : "Pendiente de validación médica"}
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="card table-wrap">
        <h2 style={{ fontSize: 16, marginBottom: 10 }}>Registro de auditoría (últimos {auditoria.length} eventos)</h2>
        <table className="table-cards">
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
                <td data-label="ID">#{a.id}</td>
                <td data-label="Acción"><strong>{a.accion}</strong></td>
                <td data-label="Entidad">{a.entidad}</td>
                <td data-label="Fecha">{new Date(a.creado_en).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
