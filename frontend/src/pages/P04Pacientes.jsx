import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiRequest } from "../api/client";

export default function P04Pacientes() {
  const [pacientes, setPacientes] = useState([]);
  const [nombre, setNombre] = useState("");
  const [sexo, setSexo] = useState("macho");
  const [esterilizado, setEsterilizado] = useState(true);
  const [tutorNombre, setTutorNombre] = useState("");
  const [tutorContacto, setTutorContacto] = useState("");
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
      setStatusMsg(`Paciente "${created.nombre}" registrado con contacto cifrado AES-256.`);
      await loadPacientes();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <h1 style={{ fontSize: 22, marginBottom: 14 }}>P04 · Pacientes Felinos</h1>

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
        <h2 style={{ fontSize: 16, marginBottom: 12 }}>Registrar paciente (contacto cifrado AES-256)</h2>
        <form
          onSubmit={handleCreate}
          style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 12 }}
        >
          <div className="field">
            <label htmlFor="pac-nombre">Nombre del gato</label>
            <input id="pac-nombre" required value={nombre} onChange={(e) => setNombre(e.target.value)} />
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
              value={tutorNombre}
              onChange={(e) => setTutorNombre(e.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="pac-contacto">Contacto tutor (AES-256)</label>
            <input
              id="pac-contacto"
              required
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

      <section className="card table-wrap">
        <h2 style={{ fontSize: 16, marginBottom: 12 }}>Pacientes registrados ({pacientes.length})</h2>
        <table>
          <thead>
            <tr>
              <th>Paciente</th>
              <th>Sexo / Estado</th>
              <th>Tutor</th>
              <th>Contacto descifrado</th>
              <th>Acción</th>
            </tr>
          </thead>
          <tbody>
            {pacientes.map((p) => (
              <tr key={p.id}>
                <td><strong>{p.nombre}</strong></td>
                <td>{p.sexo} · {p.esterilizado ? "Esterilizado" : "Entero"}</td>
                <td>{p.tutor_nombre}</td>
                <td>{p.tutor_contacto}</td>
                <td>
                  <Link to={`/casos/nuevo?paciente=${p.id}`} className="btn btn-outline">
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
