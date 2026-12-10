import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { apiRequest } from "../api/client";

export default function P05NuevoCaso() {
  const [searchParams] = useSearchParams();
  const initialTipo = searchParams.get("tipo") === "consulta" ? "consulta" : "emergencia";
  const fromTriage = searchParams.get("triage") === "1";
  const initialResumen = searchParams.get("resumen") || "";
  const initialPacienteParam = searchParams.get("paciente") || "";
  const initialSignoCodes = (searchParams.get("signos") || "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);

  const [pacientes, setPacientes] = useState([]);
  const [catalogoSignos, setCatalogoSignos] = useState([]);
  const [tipo, setTipo] = useState(initialTipo);
  const [manualOverride, setManualOverride] = useState(false);
  const [pacienteId, setPacienteId] = useState(initialPacienteParam);
  const [pesoKg, setPesoKg] = useState("4.0");
  const [textoLibre, setTextoLibre] = useState(initialResumen);
  const [casoActivo, setCasoActivo] = useState(null);
  const [sugeridos, setSugeridos] = useState([]);
  const [seleccionados, setSeleccionados] = useState([]);
  const [statusMsg, setStatusMsg] = useState("");
  const [error, setError] = useState("");

  // Alta rápida de paciente felino inline sin salir de P05
  const [showNewPac, setShowNewPac] = useState(false);
  const [newNombre, setNewNombre] = useState("");
  const [newSexo, setNewSexo] = useState("macho");
  const [newEsterilizado, setNewEsterilizado] = useState(true);
  const [urgenciaSinTutor, setUrgenciaSinTutor] = useState(false);
  const [newTutorNombre, setNewTutorNombre] = useState("");
  const [newTutorContacto, setNewTutorContacto] = useState("");
  const [savingPac, setSavingPac] = useState(false);

  useEffect(() => {
    Promise.all([apiRequest("/pacientes"), apiRequest("/signos")])
      .then(([pacs, sigs]) => {
        setPacientes(pacs);
        setCatalogoSignos(sigs);
        if (initialSignoCodes.length > 0) {
          const pre = sigs
            .filter((s) => initialSignoCodes.includes(s.codigo))
            .map((s) => ({ signo_id: s.id, nombre: s.nombre, origen: "guiado" }));
          setSeleccionados(pre);
        }
      })
      .catch((err) => setError(err.message));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function handleQuickCreatePaciente(e) {
    e.preventDefault();
    if (!newNombre.trim()) return;
    setError("");
    setStatusMsg("");
    setSavingPac(true);
    try {
      const created = await apiRequest("/pacientes", {
        method: "POST",
        body: JSON.stringify({
          nombre: newNombre.trim(),
          sexo: newSexo,
          esterilizado: newEsterilizado,
          tutor_nombre: urgenciaSinTutor ? "Tutor por registrar" : newTutorNombre.trim(),
          tutor_contacto: urgenciaSinTutor ? "Pendiente urgencia" : newTutorContacto.trim(),
        }),
      });
      setPacientes((prev) => [created, ...prev]);
      setPacienteId(created.id);
      setShowNewPac(false);
      setNewNombre("");
      setNewTutorNombre("");
      setNewTutorContacto("");
      setUrgenciaSinTutor(false);
      setStatusMsg(`Paciente "${created.nombre}" agregado y seleccionado (contacto cifrado AES-256).`);
    } catch (err) {
      setError(err.message);
    } finally {
      setSavingPac(false);
    }
  }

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
          anamnesis: { modo: tipo, origen_triage: fromTriage },
        }),
      });
      setCasoActivo(created);
      setStatusMsg(
        seleccionados.length > 0
          ? `Caso ${created.tipo} creado con ${seleccionados.length} signos precargados del triage. Revísalos abajo y presiona "Guardar signos confirmados".`
          : `Caso ${created.tipo} creado. Ahora extrae o selecciona signos clínicos.`
      );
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
      const id = signo.signo_id || signo.id;
      const exists = prev.find((x) => x.signo_id === id);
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
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: 10,
          marginBottom: 14,
        }}
      >
        <h1 style={{ fontSize: 22 }}>
          P05 · Nuevo Caso ({tipo === "emergencia" ? "P05-A Emergencia" : "P05-B Consulta"})
        </h1>
        {!fromTriage && (
          <Link to="/inicio" className="btn btn-outline">
            ← Usar Asistente de Triage en Inicio
          </Link>
        )}
      </div>

      {fromTriage && (
        <div
          className={`alert ${tipo === "emergencia" ? "alert-danger" : "alert-ok"}`}
          style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}
        >
          <span>
            <strong>Asistente de Triage:</strong> caso orientado automáticamente como{" "}
            <strong>{tipo === "emergencia" ? "EMERGENCIA (P05-A)" : "CONSULTA ESTABLE (P05-B)"}</strong>
            {seleccionados.length > 0 ? ` con ${seleccionados.length} signo(s) precargado(s).` : "."}
          </span>
          <button
            type="button"
            className="btn btn-outline"
            onClick={() => setManualOverride((v) => !v)}
          >
            {manualOverride ? "Ocultar ajuste" : "Ajustar modalidad"}
          </button>
        </div>
      )}

      {error && <div className="alert alert-danger" role="alert">{error}</div>}
      {statusMsg && <div className="alert alert-ok" role="status">{statusMsg}</div>}

      <section className="card" style={{ marginBottom: 20 }}>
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
          <h2 style={{ fontSize: 16 }}>Datos del paciente y atención</h2>
          <button
            type="button"
            className="btn btn-outline"
            onClick={() => setShowNewPac((v) => !v)}
          >
            {showNewPac ? "Cancelar nuevo paciente" : "+ Agregar paciente nuevo"}
          </button>
        </div>

        {showNewPac && (
          <form
            onSubmit={handleQuickCreatePaciente}
            style={{
              background: "var(--brand-soft)",
              border: "1px solid var(--brand-light)",
              borderRadius: 10,
              padding: 14,
              marginBottom: 16,
            }}
          >
            <div style={{ fontWeight: 700, fontSize: 14, marginBottom: 10, color: "var(--brand)" }}>
              Registro rápido de paciente felino (se selecciona automáticamente)
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(170px, 1fr))", gap: 10 }}>
              <div className="field">
                <label htmlFor="quick-pac-nombre">Nombre del gato *</label>
                <input
                  id="quick-pac-nombre"
                  required
                  placeholder="Ej. Pelusa"
                  value={newNombre}
                  onChange={(e) => setNewNombre(e.target.value)}
                />
              </div>
              <div className="field">
                <label htmlFor="quick-pac-sexo">Sexo</label>
                <select id="quick-pac-sexo" value={newSexo} onChange={(e) => setNewSexo(e.target.value)}>
                  <option value="macho">Macho</option>
                  <option value="hembra">Hembra</option>
                  <option value="desconocido">Desconocido</option>
                </select>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 14 }}>
                <input
                  id="quick-pac-ester"
                  type="checkbox"
                  checked={newEsterilizado}
                  onChange={(e) => setNewEsterilizado(e.target.checked)}
                />
                <label htmlFor="quick-pac-ester" style={{ fontSize: 13, fontWeight: 600 }}>
                  Esterilizado
                </label>
              </div>
            </div>

            <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 10 }}>
              <input
                id="quick-pac-urg"
                type="checkbox"
                checked={urgenciaSinTutor}
                onChange={(e) => setUrgenciaSinTutor(e.target.checked)}
              />
              <label htmlFor="quick-pac-urg" style={{ fontSize: 13, fontWeight: 600 }}>
                Urgencia rápida (completar datos del tutor después)
              </label>
            </div>

            {!urgenciaSinTutor && (
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 10 }}>
                <div className="field">
                  <label htmlFor="quick-tutor-nombre">Tutor responsable *</label>
                  <input
                    id="quick-tutor-nombre"
                    required
                    placeholder="Nombre y apellido"
                    value={newTutorNombre}
                    onChange={(e) => setNewTutorNombre(e.target.value)}
                  />
                </div>
                <div className="field">
                  <label htmlFor="quick-tutor-contacto">Contacto tutor (AES-256) *</label>
                  <input
                    id="quick-tutor-contacto"
                    required
                    placeholder="+56 9 ..."
                    value={newTutorContacto}
                    onChange={(e) => setNewTutorContacto(e.target.value)}
                  />
                </div>
              </div>
            )}

            <button type="submit" className="btn btn-brand" disabled={savingPac}>
              {savingPac ? "Guardando..." : "Guardar y seleccionar gato"}
            </button>
          </form>
        )}

        <form onSubmit={handleCreateCaso}>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 12 }}>
            {(!fromTriage || manualOverride) && (
              <div className="field">
                <label htmlFor="caso-tipo">Modalidad</label>
                <select id="caso-tipo" value={tipo} onChange={(e) => setTipo(e.target.value)}>
                  <option value="emergencia">P05-A · Emergencia</option>
                  <option value="consulta">P05-B · Consulta</option>
                </select>
              </div>
            )}
            <div className="field">
              <label htmlFor="caso-pac">Paciente felino</label>
              <select id="caso-pac" value={pacienteId} onChange={(e) => setPacienteId(e.target.value)}>
                <option value="">Sin vincular (o usa "+ Agregar paciente nuevo")</option>
                {pacientes.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.nombre} ({p.tutor_nombre})
                  </option>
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
          <h2 style={{ fontSize: 16, marginBottom: 10 }}>Confirmación humana de signos (RF04)</h2>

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

          <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 6 }}>
            Catálogo guiado {fromTriage && seleccionados.length > 0 ? "(signos del triage precargados):" : ":"}
          </div>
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
