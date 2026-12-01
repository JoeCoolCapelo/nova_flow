import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter, Route, Routes } from "react-router";
import { describe, expect, it, vi } from "vitest";
import { ProtectedRoute } from "../ProtectedRoute";
import * as AuthModule from "@/features/auth/AuthContext";

describe("ProtectedRoute", () => {
  it("redirige un stagiaire tentant d'accéder à une route Admin", () => {
    vi.spyOn(AuthModule, "useAuth").mockReturnValue({
      user: {
        id: "u1",
        email: "intern@novatec.com",
        first_name: "Awa",
        last_name: "Test",
        phone: "",
        role: { id: "r1", code: "INTERN", name: "Stagiaire", description: "" },
        is_read_only: false,
        force_password_change: false,
        mfa_enabled: false,
        last_activity_at: null,
      },
      isLoading: false,
      refetchUser: async () => {},
      logout: async () => {},
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={["/admin/users"]}>
          <Routes>
            <Route element={<ProtectedRoute allowedRoles={["ADMIN"]} />}>
              <Route path="/admin/users" element={<div>Page Admin</div>} />
            </Route>
            <Route path="/intern/dashboard" element={<div>Espace Stagiaire</div>} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>,
    );

    expect(screen.queryByText("Page Admin")).not.toBeInTheDocument();
    expect(screen.getByText("Espace Stagiaire")).toBeInTheDocument();
  });
});
