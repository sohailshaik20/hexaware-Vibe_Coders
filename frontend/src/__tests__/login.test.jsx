import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import api from "../api/client";
import { AuthProvider } from "../context/AuthContext";
import Login from "../pages/Login";

describe("Login page", () => {
  beforeEach(() => localStorage.clear());

  it("fills demo credentials and logs in", async () => {
    const spy = vi.spyOn(api, "post").mockResolvedValue({
      data: { access_token: "tok", user: { id: 1, role: "admin", full_name: "Admin", email: "admin@promptforge.dev" } },
    });
    render(<MemoryRouter><AuthProvider><Login /></AuthProvider></MemoryRouter>);
    fireEvent.click(screen.getByText("admin@promptforge.dev"));
    expect(screen.getByLabelText("Email")).toHaveValue("admin@promptforge.dev");
    fireEvent.click(screen.getByRole("button", { name: /sign in/i }));
    await waitFor(() => expect(spy).toHaveBeenCalledWith("/api/auth/login", { email: "admin@promptforge.dev", password: "Forge@Admin1" }));
    expect(localStorage.getItem("token")).toBe("tok");
    spy.mockRestore();
  });

  it("shows the server error message", async () => {
    const spy = vi.spyOn(api, "post").mockRejectedValue({ response: { status: 401, data: { detail: "Incorrect email or password" } } });
    render(<MemoryRouter><AuthProvider><Login /></AuthProvider></MemoryRouter>);
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "x@example.com" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "bad" } });
    fireEvent.click(screen.getByRole("button", { name: /sign in/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Incorrect email or password");
    spy.mockRestore();
  });
});
