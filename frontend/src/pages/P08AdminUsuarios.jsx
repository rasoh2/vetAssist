import { useCallback, useEffect, useState } from "react";
import { apiRequest } from "../api/client";

export default function P08AdminUsuarios() {
  const [users, setUsers] = useState([]);
  const [error, setError] = useState("");
  const [tempInfo, setTempInfo] = useState(null);
  const [email, setEmail] = useState("");
  const [nombre, setNombre] = useState("");
  const [rol, setRol] = useState("usuario_salud");
  const [perfil, setPerfil] = useState("veterinario");

  const loadUsers = useCallback(async () => {
    try {
      const data = await apiRequest("/admin/usuarios");
      setUsers(data);
    } catch (err) {
      setError(err.message);
    }
  }, []);

  useEffect(() => {
    loadUsers();
  }, [loadUsers]);

  async function handleCreate(e) {
    e.preventDefault();
    setError("");
    setTempInfo(null);
    try {
      const res = await apiRequest("/admin/usuarios", {
        method: "POST",
        body: JSON.stringify({
          email,
          nombre,
          rol,
          perfil_clinico: rol === "usuario_salud" ? perfil : null,
        }),
      });
      setTempInfo(res);
      setEmail("");
      setNombre("");
      await loadUsers();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleUnlock(id) {
    setError("");
    try {
      await apiRequest(`/admin/usuarios/${id}/desbloquear`, { method: "POST" });
      await loadUsers();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleReset(id) {
    setError("");
    setTempInfo(null);
    try {
      const res = await apiRequest(`/admin/usuarios/${id}/restablecer-clave`, { method: "POST" });
      setTempInfo(res);
      await loadUsers();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleToggleActive(u) {
    setError("");
    try {
      await apiRequest(`/admin/usuarios/${u.id}`, {
        method: "PATCH",
        body: JSON.stringify({ activo: !u.activo }),
      });
      await loadUsers();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <h1 style={{ marginBottom: 14 }}>Gestión de usuarios</h1>

      {error && (
        <div className="alert alert-danger" role="alert">
          {error}
        </div>
      )}

      {tempInfo && (
        <div className="alert alert-warning" role="status">
          <div>
            <strong>Clave temporal única (válida 24 h, sin envío SMTP):</strong>{" "}
            <code>{tempInfo.clave_temporal}</code> para <strong>{tempInfo.usuario.email}</strong>
          </div>
          <div style={{ fontSize: 12, marginTop: 4 }}>
            Entrégala al profesional por canal interno; deberá cambiarla obligatoriamente al ingresar.
          </div>
        </div>
      )}

      <section className="card" style={{ marginBottom: 20 }}>
        <h2 style={{ fontSize: 16, marginBottom: 12 }}>Crear nuevo usuario</h2>
        <form
          onSubmit={handleCreate}
          style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 180px), 1fr))", gap: 12 }}
        >
          <div className="field">
            <label htmlFor="new-u-email">Correo</label>
            <input
              id="new-u-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="new-u-name">Nombre completo</label>
            <input
              id="new-u-name"
              required
              value={nombre}
              onChange={(e) => setNombre(e.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="new-u-rol">Rol</label>
            <select id="new-u-rol" value={rol} onChange={(e) => setRol(e.target.value)}>
              <option value="usuario_salud">usuario_salud</option>
              <option value="administrador">administrador</option>
            </select>
          </div>
          {rol === "usuario_salud" && (
            <div className="field">
              <label htmlFor="new-u-perfil">Perfil clínico</label>
              <select id="new-u-perfil" value={perfil} onChange={(e) => setPerfil(e.target.value)}>
                <option value="veterinario">Médico veterinario (Dr./Dra.)</option>
                <option value="enfermero">Técnico veterinario</option>
              </select>
            </div>
          )}
          <div style={{ display: "flex", alignItems: "flex-end", marginBottom: 14 }}>
            <button type="submit" className="btn btn-brand">
              Crear + generar clave
            </button>
          </div>
        </form>
      </section>

      <section className="card table-wrap">
        <h2 style={{ fontSize: 16, marginBottom: 12 }}>Usuarios registrados ({users.length})</h2>
        <table className="table-cards">
          <thead>
            <tr>
              <th>Nombre / Correo</th>
              <th>Rol / Perfil</th>
              <th>Estado</th>
              <th>Acciones</th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id}>
                <td data-label="Usuario">
                  <strong>{u.nombre}</strong>
                  <div style={{ fontSize: 12, color: "var(--ink-secondary)" }}>{u.email}</div>
                </td>
                <td data-label="Perfil">
                  {u.rol}
                  {u.perfil_clinico
                    ? ` · ${u.perfil_clinico === "enfermero" ? "técnico veterinario" : "veterinario"}`
                    : ""}
                </td>
                <td data-label="Estado">
                  <span className={`badge ${u.activo ? "badge-ok" : "badge-danger"}`}>
                    {u.activo ? "Activo" : "Inactivo"}
                  </span>{" "}
                  {u.bloqueada && <span className="badge badge-danger">Bloqueada (5x)</span>}{" "}
                  {u.debe_cambiar_clave && <span className="badge badge-warning">Clave temporal</span>}
                </td>
                <td data-label="Acciones" style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  {u.bloqueada && (
                    <button type="button" className="btn btn-brand" onClick={() => handleUnlock(u.id)}>
                      Desbloquear
                    </button>
                  )}
                  <button type="button" className="btn btn-outline" onClick={() => handleReset(u.id)}>
                    Restablecer clave
                  </button>
                  <button type="button" className="btn btn-outline" onClick={() => handleToggleActive(u)}>
                    {u.activo ? "Deshabilitar" : "Habilitar"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
