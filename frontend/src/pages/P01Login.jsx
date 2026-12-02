import { useState } from "react";
import { useNavigate } from "react-router-dom";
import PasswordInput from "../components/PasswordInput";
import { useAuth } from "../context/AuthContext";

export default function P01Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const profile = await login(email, password);
      if (profile.debe_cambiar_clave) {
        navigate("/cambiar-clave", { replace: true });
      } else if (profile.rol === "administrador") {
        navigate("/admin/usuarios", { replace: true });
      } else {
        navigate("/inicio", { replace: true });
      }
    } catch (err) {
      setError(err.message || "No fue posible iniciar sesión.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main style={{ maxWidth: 440, margin: "48px auto", padding: "0 20px" }}>
      <section className="card">
        <h1 style={{ fontSize: 22, marginBottom: 6 }}>Ingreso a VetAssist</h1>
        <p style={{ color: "var(--ink-secondary)", fontSize: 14, marginBottom: 18 }}>
          Acceso restringido a personal veterinario y administradores autorizados.
        </p>

        {error && (
          <div className="alert alert-danger" role="alert">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div className="field">
            <label htmlFor="login-email">Correo institucional</label>
            <input
              id="login-email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="profesional@vetassist.cl"
            />
          </div>

          <div className="field">
            <label htmlFor="login-password">Contraseña</label>
            <PasswordInput
              id="login-password"
              required
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••••••"
            />
          </div>

          <button type="submit" className="btn btn-brand" style={{ width: "100%" }} disabled={submitting}>
            {submitting ? "Verificando..." : "Iniciar sesión"}
          </button>
        </form>
      </section>
    </main>
  );
}
