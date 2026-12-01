import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import LoginPage from "@/app/login/page";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
  usePathname: () => "/login",
}));

describe("CivicPredict UI Components & Login", () => {
  it("renders Badge variants with design tokens", () => {
    render(<Badge variant="critical">High Risk</Badge>);
    expect(screen.getByText("High Risk")).toHaveClass("bg-critical-container");
  });

  it("renders Button with accessible label", () => {
    render(<Button variant="primary">Trigger Escalation</Button>);
    expect(screen.getByRole("button", { name: "Trigger Escalation" })).toBeInTheDocument();
  });

  it("renders LoginPage with email/phone toggle and demo login", () => {
    render(<LoginPage />);
    expect(screen.getByText("Officer Sign In")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Gmail \/ Email/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Mobile Number/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /One-Click Demo Officer Login/i })).toBeInTheDocument();
  });
});
