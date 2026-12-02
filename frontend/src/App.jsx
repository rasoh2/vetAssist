import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import AppLayout from "./components/AppLayout";
import ClinicalRibbon from "./components/ClinicalRibbon";
import { AuthProvider, useAuth } from "./context/AuthContext";
import P01Login from "./pages/P01Login";
import P02CambiarClave from "./pages/P02CambiarClave";
import P03Inicio from "./pages/P03Inicio";
import P04Pacientes from "./pages/P04Pacientes";
import P05NuevoCaso from "./pages/P05NuevoCaso";
import P06Asistencia from "./pages/P06Asistencia";
import P07DosisRag from "./pages/P07DosisRag";
import P08AdminUsuarios from "./pages/P08AdminUsuarios";
import P09AdminCatalogos from "./pages/P09AdminCatalogos";

function ProtectedRoute({ children, allowedRoles }) {
  const { user, loading } = useAuth();
  if (loading) return <p style={{ padding: 24 }}>Cargando sesión...</p>;
  if (!user) return <Navigate to="/login" replace />;
  if (user.debe_cambiar_clave) return <Navigate to="/cambiar-clave" replace />;
  if (allowedRoles && !allowedRoles.includes(user.rol)) {
    return <Navigate to={user.rol === "administrador" ? "/admin/usuarios" : "/inicio"} replace />;
  }
  return children;
}

function PasswordChangeRoute() {
  const { user, loading } = useAuth();
  if (loading) return <p style={{ padding: 24 }}>Cargando sesión...</p>;
  if (!user) return <Navigate to="/login" replace />;
  return <P02CambiarClave />;
}

function HomeRedirect() {
  const { user, loading } = useAuth();
  if (loading) return <p style={{ padding: 24 }}>Cargando sesión...</p>;
  if (!user) return <Navigate to="/login" replace />;
  if (user.debe_cambiar_clave) return <Navigate to="/cambiar-clave" replace />;
  return <Navigate to={user.rol === "administrador" ? "/admin/usuarios" : "/inicio"} replace />;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <ClinicalRibbon />
        <Routes>
          <Route path="/login" element={<P01Login />} />
          <Route path="/cambiar-clave" element={<PasswordChangeRoute />} />

          <Route element={<ProtectedRoute allowedRoles={["usuario_salud"]}><AppLayout /></ProtectedRoute>}>
            <Route path="/inicio" element={<P03Inicio />} />
            <Route path="/pacientes" element={<P04Pacientes />} />
            <Route path="/casos/nuevo" element={<P05NuevoCaso />} />
            <Route path="/asistencia" element={<P06Asistencia />} />
            <Route path="/dosis-rag" element={<P07DosisRag />} />
          </Route>

          <Route element={<ProtectedRoute allowedRoles={["administrador"]}><AppLayout /></ProtectedRoute>}>
            <Route path="/admin/usuarios" element={<P08AdminUsuarios />} />
            <Route path="/admin/catalogos" element={<P09AdminCatalogos />} />
          </Route>

          <Route path="*" element={<HomeRedirect />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
