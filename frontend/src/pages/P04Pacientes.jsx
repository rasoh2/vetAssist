import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { apiRequest } from "../api/client";

export default function P04Pacientes() {
  const [pacientes, setPacientes] = useState([]);
  const [search, setSearch] = useState("");
  const [nombre, setNombre] = useState("");
  const [sexo, setSexo] = useState("macho");
  const [esterilizado, setEsterilizado] = useState(true);
  const [tutorNombre, setTutorNombre] = useState("");
  const [tutorContacto, setTutorContacto] = useState("");

  const [editingId, setEditingId] = useState(null);
  const [editNombre, setEditNombre] = useState("");
  const [editSexo, setEditSexo] = useState("macho");
  const [editEsterilizado, setEditEsterilizado] = useState(true);
  const [editTutorNombre, setEditTutorNombre] = useState("");
  const [editTutorContacto, setEditTutorContacto] = useState("");

  const [statusMsg, setStatusMsg] = useState("");
  const [error, setError] = useState("");

  const loadPacientes = useCallback(async () => {
    try {
      const data = await apiRequest("/pacientes");
      setPacientes(data);
    } catch (err) {
      setError(err.message);
    }
  }, []);

  useEffect(() => {
    loadPacientes();
  }, [loadPacientes]);

  const filteredPacientes = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return pacientes;
    return pacientes.filter(
      (p) =>
        p.nombre.toLowerCase().includes(q) ||
        p.tutor_nombre.toLowerCase().includes(q) ||
        p.tutor_contacto.toLowerCase().includes(q)
    );
  }, [pacientes, search]);

  async function handleCreate(e) {
    e.preventDefault();
    setError("");
    setStatusMsg("");
    try {
      const created = await apiRequest("/pacientes", {
        method: "POST",
        body: JSON.stringify({
          nombre,
          sexo,
          esterilizado,
          tutor_nombre: tutorNombre,
          tutor_contacto: tutorContacto,
        }),
      });
      setNombre("");
      setTutorNombre("");
      setTutorContacto("");
      setStatusMsg(`Paciente "${created.nombre}" y tutor "${created.tutor_nombre}" registrados correctamente.`);
      await loadPacientes();
    } catch (err) {
      setError(err.message);
    }
  }

  function startEdit(p) {
    setError("");
    setStatusMsg("");
    setEditingId(p.id);
    setEditNombre(p.nombre);
    setEditSexo(p.sexo);
    setEditEsterilizado(Boolean(p.esterilizado));
    setEditTutorNombre(p.tutor_nombre);
    setEditTutorContacto(p.tutor_contacto);
  }

  async function handleSaveEdit(e) {
    e.preventDefault();
    if (!editingId) return;
    setError("");
    setStatusMsg("");
    try {
      const updated = await apiRequest(`/pacientes/${editingId}`, {
        method: "PATCH",
        body: JSON.stringify({
          nombre: editNombre,
          sexo: editSexo,
          esterilizado: editEsterilizado,
          tutor_nombre: editTutorNombre,
          tutor_contacto: editTutorContacto,
        }),
      });
      setEditingId(null);
      setStatusMsg(`Datos de "${updated.nombre}" y su tutor actualizados correctamente.`);
      await loadPacientes();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <h1 style={{ marginBottom: 14 }}>Pacientes felinos y tutores</h1>

      {error && (
        <div className="alert alert-danger" role="alert">
          {error}
        </div>
      )}
      {statusMsg && (
        <div className="alert alert-ok" role="status">
          {statusMsg}
        </div>
      )}

      <section className="card" style={{ marginBottom: 20 }}>
        <h2 style={{ fontSize: 16, marginBottom: 12 }}>Registrar paciente y tutor</h2>
        <form
          onSubmit={handleCreate}
          style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 180px), 1fr))", gap: 12 }}
        >
          <div className="field">
            <label htmlFor="pac-nombre">Nombre del gato</label>
            <input id="pac-nombre" required value={nombre} onChange={(e) => setNombre(e.target.value)} placeholder="Ej. Pelusa" />
          </div>
          <div className="field">
            <label htmlFor="pac-sexo">Sexo</label>
            <select id="pac-sexo" value={sexo} onChange={(e) => setSexo(e.target.value)}>
              <option value="macho">Macho</option>
              <option value="hembra">Hembra</option>
              <option value="desconocido">Desconocido</option>
            </select>
          </div>
          <div className="field">
            <label htmlFor="pac-tutor">Tutor responsable</label>
            <input
              id="pac-tutor"
              required
              minLength={2}
              value={tutorNombre}
              onChange={(e) => setTutorNombre(e.target.value)}
              placeholder="Nombre y apellido"
            />
          </div>
          <div className="field">
            <label htmlFor="pac-contacto">Teléfono o correo del tutor</label>
            <input
              id="pac-contacto"
              required
              minLength={4}
              autoCapitalize="none"
              value={tutorContacto}
              onChange={(e) => setTutorContacto(e.target.value)}
              placeholder="+56 9 ..."
            />
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 14 }}>
            <input
              id="pac-ester"
              type="checkbox"
              checked={esterilizado}
              onChange={(e) => setEsterilizado(e.target.checked)}
            />
            <label htmlFor="pac-ester" style={{ fontSize: 14, fontWeight: 600 }}>
              Esterilizado
            </label>
          </div>
          <div style={{ display: "flex", alignItems: "flex-end", marginBottom: 14 }}>
            <button type="submit" className="btn btn-brand">
              Guardar paciente
            </button>
          </div>
        </form>
      </section>

      {editingId && (
        <section
          className="card"
          style={{ marginBottom: 20, borderLeft: "5px solid var(--brand)", background: "var(--brand-soft)" }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
            <h2 style={{ fontSize: 16 }}>Editar paciente y datos del tutor</h2>
            <button type="button" className="btn btn-outline" onClick={() => setEditingId(null)}>
              Cancelar
            </button>
          </div>
          <form
            onSubmit={handleSaveEdit}
            style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 180px), 1fr))", gap: 12 }}
          >
            <div className="field">
              <label htmlFor="edit-pac-nombre">Nombre del gato</label>
              <input id="edit-pac-nombre" required value={editNombre} onChange={(e) => setEditNombre(e.target.value)} />
            </div>
            <div className="field">
              <label htmlFor="edit-pac-sexo">Sexo</label>
              <select id="edit-pac-sexo" value={editSexo} onChange={(e) => setEditSexo(e.target.value)}>
                <option value="macho">Macho</option>
                <option value="hembra">Hembra</option>
                <option value="desconocido">Desconocido</option>
              </select>
            </div>
            <div className="field">
              <label htmlFor="edit-pac-tutor">Tutor responsable</label>
              <input
                id="edit-pac-tutor"
                required
                minLength={2}
                value={editTutorNombre}
                onChange={(e) => setEditTutorNombre(e.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="edit-pac-contacto">Teléfono o correo del tutor</label>
              <input
                id="edit-pac-contacto"
                required
                minLength={4}
                autoCapitalize="none"
                value={editTutorContacto}
                onChange={(e) => setEditTutorContacto(e.target.value)}
              />
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 14 }}>
              <input
                id="edit-pac-ester"
                type="checkbox"
                checked={editEsterilizado}
                onChange={(e) => setEditEsterilizado(e.target.checked)}
              />
              <label htmlFor="edit-pac-ester" style={{ fontSize: 14, fontWeight: 600 }}>
                Esterilizado
              </label>
            </div>
            <div style={{ display: "flex", alignItems: "flex-end", marginBottom: 14 }}>
              <button type="submit" className="btn btn-brand">
                Guardar cambios
              </button>
            </div>
          </form>
        </section>
      )}

      <section className="card table-wrap">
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
            Pacientes registrados ({filteredPacientes.length} de {pacientes.length})
          </h2>
          <input
            aria-label="Buscar paciente o tutor"
            style={{
              minHeight: 44,
              padding: "8px 12px",
              borderRadius: 10,
              border: "1.5px solid var(--border-strong)",
              width: "100%",
              maxWidth: 320,
              minWidth: 0,
            }}
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Buscar gato, tutor o teléfono..."
          />
        </div>
        <table className="table-cards">
          <thead>
            <tr>
              <th>Paciente</th>
              <th>Sexo / Estado</th>
              <th>Tutor</th>
              <th>Contacto</th>
              <th>Acciones</th>
            </tr>
          </thead>
          <tbody>
            {filteredPacientes.map((p) => (
              <tr key={p.id}>
                <td data-label="Paciente"><strong>{p.nombre}</strong></td>
                <td data-label="Sexo">{p.sexo} · {p.esterilizado ? "Esterilizado" : "Entero"}</td>
                <td data-label="Tutor">{p.tutor_nombre}</td>
                <td data-label="Contacto">{p.tutor_contacto}</td>
                <td data-label="Acciones" style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  <button type="button" className="btn btn-outline" onClick={() => startEdit(p)}>
                    Editar
                  </button>
                  <Link to={`/casos/nuevo?paciente=${p.id}`} className="btn btn-brand">
                    Nuevo caso →
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
