import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiRequest } from "../api/client";

export default function P05NuevoCaso() {
  const [pacientes, setPacientes] = useState([]);
  const [catalogoSignos, setCatalogoSignos] = useState([]);
  const [tipo, setTipo] = useState("emergencia");
  const [pacienteId, setPacienteId] = useState("");
  const [pesoKg, setPesoKg] = useState("4.0");
  const [textoLibre, setTextoLibre] = useState("");
  const [casoActivo, setCasoActivo] = useState(null);
  const [sugeridos, setSugeridos] = useState([]);
  const [seleccionados, setSeleccionados] = useState([]);
  const [statusMsg, setStatusMsg] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([apiRequest("/pacientes"), apiRequest("/signos")])
      .then(([pacs, sigs]) => {
        setPacientes(pacs);
        setCatalogoSignos(sigs);
      })
      .catch((err) => setError(err.message));
  }, []);

  async function handleCreateCaso(e) {
    e.preventDefault();
    setError("");
    setStatusMsg("");
    try {
      const created = await apiRequest("/casos", {
        method: "POST",
        body: JSON.stringify({
          paciente_id: pacienteId || null,
          tipo,
          peso_kg: pesoKg ? Number(pesoKg) : null,
          texto_libre: textoLibre || null,
          anamnesis: { modo: tipo },
        }),
      });
      setCasoActivo(created);
      setStatusMsg(`Caso ${created.tipo} creado. Ahora extrae o selecciona signos clínicos.`);
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleExtraerIA() {
    if (!casoActivo || !textoLibre.trim()) return;
    setError("");
    try {
      const res = await apiRequest(`/casos/${casoActivo.id}/signos/extraer`, {
        method: "POST",
        body: JSON.stringify({ texto_libre: textoLibre }),
      });
      setSugeridos(res.signos_sugeridos || []);
      setStatusMsg("Extracción RF04 lista (sin PII). Confirma los chips antes de guardar.");
    } catch (err) {
      setError(err.message);
    }
  }

  function toggleSigno(signo, origen) {
    setSeleccionados((prev) => {
      const exists = prev.find((x) => x.signo_id === signo.signo_id || x.signo_id === signo.id);
      const id = signo.signo_id || signo.id;
      if (exists) return prev.filter((x) => x.signo_id !== id);
      return [...prev, { signo_id: id, nombre: signo.nombre, origen }];
    });
  }

  async function handleGuardarSignos() {
    if (!casoActivo || seleccionados.length === 0) return;
    setError("");
    try {
      const updated = await apiRequest(`/casos/${casoActivo.id}/signos`, {
        method: "POST",
        body: JSON.stringify(
          seleccionados.map((s) => ({
            signo_id: s.signo_id,
            valor: "presente",
            origen: s.origen,
          }))
        ),
      });
      setCasoActivo(updated);
      setStatusMsg(`${updated.signos.length} signos clínicos confirmados y guardados.`);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <h1 style={{ fontSize: 22, marginBottom: 14 }}>
        P05 · Nuevo Caso ({tipo === "emergencia" ? "P05-A Emergencia" : "P05-B Consulta"})
      </h1>

      {error && <div className="alert alert-danger" role="alert">{error}</div>}
      {statusMsg && <div className="alert alert-ok" role="status">{statusMsg}</div>}

      <section className="card" style={{ marginBottom: 20 }}>
        <form onSubmit={handleCreateCaso}>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 12 }}>
            <div className="field">
              <label htmlFor="caso-tipo">Modalidad</label>
              <select id="caso-tipo" value={tipo} onChange={(e) => setTipo(e.target.value)}>
                <option value="emergencia">P05-A · Emergencia</option>
                <option value="consulta">P05-B · Consulta</option>
              </select>
            </div>
            <div className="field">
              <label htmlFor="caso-pac">Paciente (opcional)</label>
              <select id="caso-pac" value={pacienteId} onChange={(e) => setPacienteId(e.target.value)}>
                <option value="">Sin vincular</option>
                {pacientes.map((p) => (
                  <option key={p.id} value={p.id}>{p.nombre} ({p.tutor_nombre})</option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="caso-peso">Peso felino (0.1 – 15.0 kg)</label>
              <input
                id="caso-peso"
                type="number"
                step="0.1"
                min="0.1"
                max="15.0"
                value={pesoKg}
                onChange={(e) => setPesoKg(e.target.value)}
              />
            </div>
          </div>

          <div className="field">
            <label htmlFor="caso-texto">Anamnesis / motivo de consulta (se sanea PII antes de IA)</label>
            <textarea
              id="caso-texto"
              rows={3}
              value={textoLibre}
              onChange={(e) => setTextoLibre(e.target.value)}
              placeholder="Ej. Gato macho con disuria, anuria y globo vesical palpable..."
            />
          </div>

          <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
            <button type="submit" className="btn btn-brand">
              1. Crear caso clínico
            </button>
            {casoActivo && (
              <button type="button" className="btn btn-outline" onClick={handleExtraerIA}>
                2. Extraer signos asistido (RF04)
              </button>
            )}
          </div>
        </form>
      </section>

      {casoActivo && (
        <section className="card">
          <h2 style={{ fontSize: 16, marginBottom: 10 }}>Confirmación humana de signos (`RF04`)</h2>

          {sugeridos.length > 0 && (
            <div style={{ marginBottom: 14 }}>
              <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 6 }}>
                Sugeridos por IA (haz clic para confirmar):
              </div>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                {sugeridos.map((s) => {
                  const active = seleccionados.some((x) => x.signo_id === s.signo_id);
                  return (
                    <button
                      key={s.signo_id}
                      type="button"
                      className={`btn ${active ? "btn-brand" : "btn-outline"}`}
                      onClick={() => toggleSigno(s, "ia_confirmado")}
                    >
                      {active ? "✓ " : "+ "}{s.nombre}
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 6 }}>Catálogo guiado:</div>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 16 }}>
            {catalogoSignos.map((s) => {
              const active = seleccionados.some((x) => x.signo_id === s.id);
              return (
                <button
                  key={s.id}
                  type="button"
                  className={`btn ${active ? "btn-brand" : "btn-outline"}`}
                  onClick={() => toggleSigno(s, "guiado")}
                >
                  {active ? "✓ " : ""}{s.nombre}
                </button>
              );
            })}
          </div>

          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
            <button
              type="button"
              className="btn btn-brand"
              disabled={seleccionados.length === 0}
              onClick={handleGuardarSignos}
            >
              3. Guardar {seleccionados.length} signos confirmados
            </button>
            {casoActivo?.signos?.length > 0 && (
              <Link to={`/asistencia?caso=${casoActivo.id}`} className="btn btn-outline">
                Ir a Asistencia Diagnóstica (P06) →
              </Link>
            )}
          </div>
        </section>
      )}
    </div>
  );
}
