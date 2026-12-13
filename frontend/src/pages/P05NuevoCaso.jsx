import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { apiRequest } from "../api/client";
import TriageAssistant from "../components/TriageAssistant";

export default function P05NuevoCaso() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const initialTipo = searchParams.get("tipo") === "consulta" ? "consulta" : "emergencia";
  const fromTriageParam = searchParams.get("triage") === "1";
  const initialResumen = searchParams.get("resumen") || "";
  const initialPacienteParam = searchParams.get("paciente") || "";
  const initialSignoCodes = (searchParams.get("signos") || "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);

  const [pacientes, setPacientes] = useState([]);
  const [catalogoSignos, setCatalogoSignos] = useState([]);
  const [triageCompleted, setTriageCompleted] = useState(fromTriageParam);
  const [fromTriage, setFromTriage] = useState(fromTriageParam);
  const [tipo, setTipo] = useState(initialTipo);
  const [manualOverride, setManualOverride] = useState(false);
  const [pacienteId, setPacienteId] = useState(initialPacienteParam);
  const [pesoKg, setPesoKg] = useState("4.0");
  const [textoLibre, setTextoLibre] = useState(initialResumen);
  const [casoActivo, setCasoActivo] = useState(null);
  const [sugeridos, setSugeridos] = useState([]);
  const [seleccionados, setSeleccionados] = useState([]);
  const [showCatalogo, setShowCatalogo] = useState(initialSignoCodes.length === 0);
  const [savingCaso, setSavingCaso] = useState(false);
  const [loadingRF04, setLoadingRF04] = useState(false);
  const [statusMsg, setStatusMsg] = useState("");
  const [error, setError] = useState("");

  // Alta rápida de paciente felino y tutor inline sin salir de P05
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
          setShowCatalogo(pre.length === 0);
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
      setStatusMsg(
        `Paciente "${created.nombre}" (${created.tutor_nombre}) agregado y seleccionado. Puedes completar o editar los datos del tutor luego en Pacientes.`
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setSavingPac(false);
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

  async function handleExtraerIA() {
    if (!textoLibre.trim()) {
      setError("Escribe primero la anamnesis para sugerir signos desde el texto.");
      return;
    }
    setError("");
    setLoadingRF04(true);
    try {
      let active = casoActivo;
      if (!active) {
        active = await apiRequest("/casos", {
          method: "POST",
          body: JSON.stringify({
            paciente_id: pacienteId || null,
            tipo,
            peso_kg: pesoKg ? Number(pesoKg) : null,
            texto_libre: textoLibre,
            anamnesis: { modo: tipo, origen_triage: fromTriage },
          }),
        });
        setCasoActivo(active);
      }
      const res = await apiRequest(`/casos/${active.id}/signos/extraer`, {
        method: "POST",
        body: JSON.stringify({ texto_libre: textoLibre }),
      });
      setSugeridos(res.signos_sugeridos || []);
      setStatusMsg("Signos sugeridos listos. Haz clic sobre los que correspondan para confirmarlos.");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingRF04(false);
    }
  }

  async function handleGuardarYContinuar(e) {
    e.preventDefault();
    if (seleccionados.length === 0) {
      setError("Selecciona o confirma al menos un signo clínico antes de continuar.");
      setShowCatalogo(true);
      return;
    }
    setError("");
    setStatusMsg("");
    setSavingCaso(true);
    try {
      let active = casoActivo;
      if (!active) {
        active = await apiRequest("/casos", {
          method: "POST",
          body: JSON.stringify({
            paciente_id: pacienteId || null,
            tipo,
            peso_kg: pesoKg ? Number(pesoKg) : null,
            texto_libre: textoLibre || null,
            anamnesis: { modo: tipo, origen_triage: fromTriage },
          }),
        });
      }
      const updated = await apiRequest(`/casos/${active.id}/signos`, {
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
      navigate(`/asistencia?caso=${updated.id}`);
    } catch (err) {
      setError(err.message);
    } finally {
      setSavingCaso(false);
    }
  }

  function handleTriageComplete({ tipo: tipoSugerido, signos: codes, resumen }) {
    setTipo(tipoSugerido);
    setFromTriage(true);
    setTriageCompleted(true);
    setManualOverride(false);
    if (resumen) setTextoLibre(resumen);
    if (codes?.length > 0 && catalogoSignos.length > 0) {
      const pre = catalogoSignos
        .filter((s) => codes.includes(s.codigo))
        .map((s) => ({ signo_id: s.id, nombre: s.nombre, origen: "guiado" }));
      setSeleccionados(pre);
      setShowCatalogo(pre.length === 0);
    } else {
      setShowCatalogo(true);
    }
  }

  const sugeridosNuevos = sugeridos.filter(
    (s) => !seleccionados.some((x) => x.signo_id === s.signo_id)
  );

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
        <h1 style={{ fontSize: 24 }}>
          {triageCompleted
            ? `Nueva atención (${tipo === "emergencia" ? "Urgencia" : "Consulta"})`
            : "Nueva atención — Evaluación inicial de triage"}
        </h1>
        {triageCompleted && (
          <button
            type="button"
            className="btn btn-outline"
            onClick={() => {
              setTriageCompleted(false);
              setManualOverride(false);
            }}
          >
            ↺ Repetir preguntas de triage
          </button>
        )}
      </div>

      {!triageCompleted ? (
        <TriageAssistant
          onComplete={handleTriageComplete}
          onSkip={() => {
            setFromTriage(false);
            setManualOverride(true);
            setTriageCompleted(true);
            setShowCatalogo(true);
          }}
        />
      ) : (
        <>
          {fromTriage && (
            <div
              className={`alert ${tipo === "emergencia" ? "alert-danger" : "alert-ok"}`}
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                flexWrap: "wrap",
                gap: 10,
              }}
            >
              <span>
                <strong>Orientación de triage:</strong>{" "}
                <strong>{tipo === "emergencia" ? "Atención de urgencia" : "Consulta clínica estable"}</strong>
                {seleccionados.length > 0 ? ` · ${seleccionados.length} signo(s) ya precargado(s).` : "."}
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
              <h2 style={{ fontSize: 16 }}>Datos del paciente, peso y anamnesis</h2>
              <button
                type="button"
                className="btn btn-outline"
                onClick={() => setShowNewPac((v) => !v)}
              >
                {showNewPac ? "Cancelar nuevo paciente" : "+ Agregar paciente / tutor nuevo"}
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
                  Registro rápido de paciente felino y tutor (se selecciona automáticamente)
                </div>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 170px), 1fr))", gap: 10 }}>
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
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 180px), 1fr))", gap: 10 }}>
                    <div className="field">
                      <label htmlFor="quick-tutor-nombre">Tutor responsable *</label>
                      <input
                        id="quick-tutor-nombre"
                        required
                        minLength={2}
                        placeholder="Nombre y apellido"
                        value={newTutorNombre}
                        onChange={(e) => setNewTutorNombre(e.target.value)}
                      />
                    </div>
                    <div className="field">
                      <label htmlFor="quick-tutor-contacto">Teléfono o correo del tutor *</label>
                      <input
                        id="quick-tutor-contacto"
                        required
                        minLength={4}
                        autoCapitalize="none"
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

            <form onSubmit={handleGuardarYContinuar}>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 180px), 1fr))", gap: 12 }}>
                {(!fromTriage || manualOverride) && (
                  <div className="field">
                    <label htmlFor="caso-tipo">Modalidad</label>
                    <select id="caso-tipo" value={tipo} onChange={(e) => setTipo(e.target.value)}>
                      <option value="emergencia">Atención de urgencia</option>
                      <option value="consulta">Consulta clínica</option>
                    </select>
                  </div>
                )}
                <div className="field">
                  <label htmlFor="caso-pac">Paciente felino</label>
                  <select id="caso-pac" value={pacienteId} onChange={(e) => setPacienteId(e.target.value)}>
                    <option value="">Sin vincular (o usa &quot;+ Agregar paciente / tutor nuevo&quot;)</option>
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
                    inputMode="decimal"
                    step="0.1"
                    min="0.1"
                    max="15.0"
                    value={pesoKg}
                    onChange={(e) => setPesoKg(e.target.value)}
                  />
                </div>
              </div>

              <div className="field">
                <label htmlFor="caso-texto">Anamnesis y motivo de consulta</label>
                <textarea
                  id="caso-texto"
                  rows={3}
                  value={textoLibre}
                  onChange={(e) => setTextoLibre(e.target.value)}
                  placeholder="Ej. Gato macho con disuria, anuria y globo vesical palpable..."
                />
              </div>

              {/* Resumen único de signos clínicos seleccionados */}
              <div
                style={{
                  background: "#f8fafc",
                  border: "1px solid var(--border)",
                  borderRadius: 10,
                  padding: 12,
                  marginBottom: 14,
                }}
              >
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
                  <strong style={{ fontSize: 14 }}>
                    Signos clínicos confirmados ({seleccionados.length})
                  </strong>
                  <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                    <button
                      type="button"
                      className="btn btn-outline"
                      disabled={loadingRF04 || !textoLibre.trim()}
                      onClick={handleExtraerIA}
                    >
                      {loadingRF04 ? "Analizando anamnesis..." : "Sugerir signos desde anamnesis"}
                    </button>
                    <button
                      type="button"
                      className="btn btn-outline"
                      onClick={() => setShowCatalogo((v) => !v)}
                    >
                      {showCatalogo
                        ? "Ocultar catálogo completo"
                        : `+ Agregar más signos (${catalogoSignos.length})`}
                    </button>
                  </div>
                </div>

                {seleccionados.length === 0 ? (
                  <p style={{ fontSize: 13, color: "var(--ink-secondary)" }}>
                    Aún no hay signos seleccionados. Elige al menos uno del catálogo o usa las sugerencias desde anamnesis.
                  </p>
                ) : (
                  <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                    {seleccionados.map((s) => (
                      <button
                        key={s.signo_id}
                        type="button"
                        className="btn btn-brand"
                        title="Clic para quitar este signo"
                        onClick={() => toggleSigno(s, s.origen)}
                      >
                        ✓ {s.nombre} ×
                      </button>
                    ))}
                  </div>
                )}

                {sugeridosNuevos.length > 0 && (
                  <div style={{ marginTop: 12 }}>
                    <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 6 }}>
                      Signos sugeridos desde el relato (clic para confirmar):
                    </div>
                    <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                      {sugeridosNuevos.map((s) => (
                        <button
                          key={s.signo_id}
                          type="button"
                          className="btn btn-outline"
                          onClick={() => toggleSigno(s, "ia_confirmado")}
                        >
                          + {s.nombre}
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {showCatalogo && (
                  <div style={{ marginTop: 12, paddingTop: 12, borderTop: "1px solid var(--border)" }}>
                    <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 6 }}>
                      Catálogo completo de signos felinos (clic para agregar):
                    </div>
                    <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                      {catalogoSignos
                        .filter((s) => !seleccionados.some((x) => x.signo_id === s.id))
                        .map((s) => (
                          <button
                            key={s.id}
                            type="button"
                            className="btn btn-outline"
                            onClick={() => toggleSigno(s, "guiado")}
                          >
                            + {s.nombre}
                          </button>
                        ))}
                    </div>
                  </div>
                )}
              </div>

              <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
                <button type="submit" className="btn btn-advance" disabled={savingCaso}>
                  {savingCaso
                    ? "Guardando y evaluando..."
                    : "Guardar y ver diagnóstico diferencial →"}
                </button>
              </div>
            </form>
          </section>
        </>
      )}
    </div>
  );
}
