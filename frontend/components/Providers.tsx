"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import React, { useState } from "react";
import { useAppStore } from "@/store/useAppStore";

export function Providers({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 10_000,
            retry: 1,
          },
        },
      })
  );
  const { toasts, removeToast } = useAppStore();

  return (
    <QueryClientProvider client={queryClient}>
      {children}
      <div className="fixed bottom-4 right-4 z-50 flex flex-col gap-2">
        {toasts.map((t) => (
          <div
            key={t.id}
            onClick={() => removeToast(t.id)}
            className={`cursor-pointer rounded-lg border px-4 py-3 text-sm shadow-lg transition-all ${
              t.type === "error"
                ? "border-red-500/40 bg-red-950/90 text-red-100"
                : t.type === "success"
                ? "border-emerald-500/40 bg-emerald-950/90 text-emerald-100"
                : "border-tm-border bg-tm-card text-tm-text"
            }`}
          >
            {t.title}
          </div>
        ))}
      </div>
    </QueryClientProvider>
  );
}
