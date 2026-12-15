import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { Providers } from "@/components/Providers";
import LandingPage from "@/app/page";
import LoginPage from "@/app/auth/login/page";
import SignalsPage from "@/app/signals/page";
import AdminPage from "@/app/admin/page";

describe("TradeMind AI Frontend", () => {
  beforeEach(() => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => [
        {
          id: 1,
          symbol: "EUR/USD",
          name: "Euro / US Dollar",
          category_id: 1,
          category_name: "Forex",
          is_otc: false,
          is_active: true,
          forecasting_enabled: true,
          quote_precision: 5,
          typical_spread: 0.00012,
          supported_horizons: [1, 2, 5],
          market_status: "open",
        },
      ],
    }) as any;
  });

  it("renders the marketing landing page without guaranteed-profit claims", () => {
    render(
      <Providers>
        <LandingPage />
      </Providers>
    );
    expect(screen.getAllByText(/TradeMind AI/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/Probabilistic outputs never guarantee/i)).toBeInTheDocument();
  });

  it("renders the login form", () => {
    render(
      <Providers>
        <LoginPage />
      </Providers>
    );
    expect(screen.getByText(/Sign in to your terminal/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Sign In/i })).toBeInTheDocument();
  });

  it("renders AI Signals page with 1m, 2m, 5m horizon selectors and search", async () => {
    render(
      <Providers>
        <SignalsPage />
      </Providers>
    );
    expect(screen.getByText(/1 Minute/i)).toBeInTheDocument();
    expect(screen.getByText(/2 Minute/i)).toBeInTheDocument();
    expect(screen.getByText(/5 Minute/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/Search symbol/i)).toBeInTheDocument();
  });

  it("enforces admin access guard when unauthenticated", () => {
    render(
      <Providers>
        <AdminPage />
      </Providers>
    );
    expect(screen.getByText(/Admin Access Required/i)).toBeInTheDocument();
  });
});
