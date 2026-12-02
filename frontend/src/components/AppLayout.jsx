import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const CLINIC_LINKS = [
  { to: "/inicio", label: "P03 · Inicio / Bandeja" },
  { to: "/pacientes", label: "P04 · Pacientes" },
  { to: "/casos/nuevo", label: "P05 · Nuevo Caso" },
  { to: "/asistencia", label: "P06 · Asistencia Diagnóstica" },
  { to: "/dosis-rag", label: "P07 · Dosis y RAG" },
];

const ADMIN_LINKS = [
  { to: "/admin/usuarios", label: "P08 · Usuarios" },
  { to: "/admin/catalogos", label: "P09 · Catálogos y Bitácora" },
];

export default function AppLayout() {
  const { user, logout } = useAuth();
  const links = user?.rol === "administrador" ? ADMIN_LINKS : CLINIC_LINKS;

  return (
    <div className="app-shell">
      <aside className="sidebar" aria-label="Navegación principal">
        <div style={{ padding: "4px 8px 14px", borderBottom: "1px solid rgba(255,255,255,0.12)" }}>
          <div style={{ fontWeight: 800, fontSize: 18 }}>VetAssist</div>
          <div style={{ fontSize: 12, color: "#94a3b8" }}>
            {user?.nombre} ({user?.perfil_clinico || user?.rol})
          </div>
        </div>

        <nav className="sidebar-nav">
          {links.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <button type="button" className="btn btn-outline" onClick={logout}>
          Cerrar sesión
        </button>
      </aside>

      <main className="main-content">
        <Outlet />
      </main>
    </div>
  );
}
