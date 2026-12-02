import "@testing-library/jest-dom/vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App";

describe("VetAssist Fase 1", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("muestra ClinicalRibbon, P01Login y permite alternar visibilidad de contraseña", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue({
      ok: false,
      status: 401,
      json: async () => ({ detail: "Sesión no iniciada" }),
    });

    render(<App />);
    expect(await screen.findByText(/Ingreso a VetAssist/i)).toBeInTheDocument();
    expect(screen.getByText(/Sugerencia Clínica/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Correo institucional/i)).toBeInTheDocument();

    const pwdInput = screen.getByLabelText(/^Contraseña$/i);
    expect(pwdInput).toHaveAttribute("type", "password");

    const toggleBtn = screen.getByRole("button", { name: /Mostrar contraseña/i });
    fireEvent.click(toggleBtn);
    expect(pwdInput).toHaveAttribute("type", "text");
    expect(screen.getByRole("button", { name: /Ocultar contraseña/i })).toBeInTheDocument();
  });
});
