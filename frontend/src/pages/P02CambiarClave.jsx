import { useState } from "react";
import { useNavigate } from "react-router-dom";
import PasswordInput from "../components/PasswordInput";
import { useAuth } from "../context/AuthContext";

export default function P02CambiarClave() {
  const { user, changePassword, logout } = useAuth();
  const navigate = useNavigate();
  const [currentPwd, setCurrentPwd] = useState("");
  const [newPwd, setNewPwd] = useState("");
  const [confirmPwd, setConfirmPwd] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    if (newPwd !== confirmPwd) {
      setError("La confirmación de contraseña no coincide.");
      return;
    }
    setSubmitting(true);
    try {
      const updated = await changePassword(currentPwd, newPwd);
      navigate(updated.rol === "administrador" ? "/admin/usuarios" : "/inicio", { replace: true });
    } catch (err) {
      setError(err.message || "No se pudo actualizar la contraseña.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main style={{ maxWidth: 480, margin: "40px auto", padding: "0 20px" }}>
      <section className="card">
        <h1 style={{ fontSize: 22, marginBottom: 6 }}>P02 · Cambio de Contraseña Obligatorio</h1>
        <p style={{ color: "var(--ink-secondary)", fontSize: 14, marginBottom: 16 }}>
          Cuenta: <strong>{user?.email}</strong>. Por seguridad, debes reemplazar tu clave temporal
          antes de operar en VetAssist.
        </p>

        {error && (
          <div className="alert alert-danger" role="alert">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div className="field">
            <label htmlFor="cur-pwd">Contraseña temporal / actual</label>
            <PasswordInput
              id="cur-pwd"
              required
              value={currentPwd}
              onChange={(e) => setCurrentPwd(e.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="new-pwd">Nueva contraseña (mínimo 12 caracteres, Aa1#)</label>
            <PasswordInput
              id="new-pwd"
              required
              minLength={12}
              value={newPwd}
              onChange={(e) => setNewPwd(e.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="conf-pwd">Confirmar nueva contraseña</label>
            <PasswordInput
              id="conf-pwd"
              required
              minLength={12}
              value={confirmPwd}
              onChange={(e) => setConfirmPwd(e.target.value)}
            />
          </div>

          <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
            <button type="submit" className="btn btn-brand" disabled={submitting}>
              {submitting ? "Guardando..." : "Guardar nueva clave"}
            </button>
            <button type="button" className="btn btn-outline" onClick={logout}>
              Cerrar sesión
            </button>
          </div>
        </form>
      </section>
    </main>
  );
}
