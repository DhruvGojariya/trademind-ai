"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  BarChart3,
  BrainCircuit,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  ShieldCheck,
  Sun,
  TrendingUp,
  X,
} from "lucide-react";
import { useAppStore } from "@/store/useAppStore";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/signals", label: "AI Signals", icon: BrainCircuit },
  { href: "/history", label: "Prediction History", icon: History },
  { href: "/analytics", label: "Performance & Backtest", icon: BarChart3 },
  { href: "/admin", label: "Admin Terminal", icon: ShieldCheck },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [mounted, setMounted] = useState(false);
  const { user, logout, theme, toggleTheme } = useAppStore();

  useEffect(() => {
    setMounted(true);
  }, []);

  return (
    <div className="min-h-screen bg-tm-bg text-tm-text flex">
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 transform border-r border-tm-border bg-tm-sidebar transition-transform lg:static lg:translate-x-0 ${
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-tm-border px-5">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-tm-primary/20 text-tm-primary">
              <TrendingUp className="h-5 w-5" />
            </div>
            <div>
              <span className="font-semibold tracking-tight text-tm-text">TradeMind</span>
              <span className="ml-1 rounded bg-tm-primary/20 px-1.5 py-0.5 text-[10px] font-semibold text-tm-primary">
                AI
              </span>
            </div>
          </Link>
          <button className="lg:hidden text-tm-muted" onClick={() => setMobileOpen(false)}>
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="space-y-1 p-3">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className={`flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                  active
                    ? "bg-tm-primary/15 text-tm-primary border border-tm-primary/30"
                    : "text-tm-muted hover:bg-tm-card hover:text-tm-text"
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="absolute bottom-0 left-0 right-0 border-t border-tm-border p-4">
          <div className="mb-3 rounded-lg border border-amber-500/20 bg-amber-500/5 p-2.5 text-[11px] text-amber-200/80">
            Independent Market Research & Paper Forecasting Platform. Not financial advice.
          </div>
          {mounted && user ? (
            <div className="flex items-center justify-between">
              <div className="truncate">
                <p className="truncate text-xs font-medium text-tm-text">{user.full_name}</p>
                <p className="truncate text-[11px] text-tm-muted">{user.role.toUpperCase()}</p>
              </div>
              <button
                onClick={logout}
                title="Logout"
                className="rounded-md p-1.5 text-tm-muted hover:bg-tm-card hover:text-tm-bear"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          ) : (
            <Link
              href="/auth/login"
              className="block w-full rounded-lg bg-tm-primary px-3 py-2 text-center text-xs font-medium text-white hover:bg-tm-primary/90"
            >
              Sign In
            </Link>
          )}
        </div>
      </aside>

      {/* Main content */}
      <div className="flex flex-1 flex-col min-w-0">
        <header className="flex h-16 items-center justify-between border-b border-tm-border bg-tm-sidebar/60 px-4 lg:px-6 backdrop-blur">
          <div className="flex items-center gap-3">
            <button
              className="rounded-lg border border-tm-border p-2 text-tm-muted lg:hidden"
              onClick={() => setMobileOpen(true)}
            >
              <Menu className="h-4 w-4" />
            </button>
            <div className="flex items-center gap-2 text-xs text-tm-muted">
              <Activity className="h-3.5 w-3.5 text-tm-bull" />
              <span>Probabilistic Forecast Engine Online</span>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={toggleTheme}
              aria-label="Toggle theme"
              className="rounded-lg border border-tm-border bg-tm-card p-2 text-tm-muted hover:text-tm-text"
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
          </div>
        </header>
        <main className="flex-1 p-4 lg:p-6 overflow-x-hidden">{children}</main>
      </div>
    </div>
  );
}
