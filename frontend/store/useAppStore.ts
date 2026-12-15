import { create } from "zustand";
import type { UserProfile } from "@/types";

interface ToastItem {
  id: string;
  title: string;
  type: "info" | "success" | "error";
}

function getStorage(): Storage | null {
  if (typeof window !== "undefined" && typeof window.localStorage !== "undefined") {
    return window.localStorage;
  }
  return null;
}

interface AppState {
  token: string | null;
  refreshToken: string | null;
  user: UserProfile | null;
  theme: "dark" | "light";
  toasts: ToastItem[];
  setAuth: (token: string, refreshToken: string, user: UserProfile) => void;
  logout: () => void;
  toggleTheme: () => void;
  addToast: (title: string, type?: "info" | "success" | "error") => void;
  removeToast: (id: string) => void;
}

const storage = getStorage();

export const useAppStore = create<AppState>((set) => ({
  token: storage ? storage.getItem("tm_token") : null,
  refreshToken: storage ? storage.getItem("tm_refresh") : null,
  user:
    storage && storage.getItem("tm_user")
      ? JSON.parse(storage.getItem("tm_user") as string)
      : null,
  theme: "dark",
  toasts: [],
  setAuth: (token, refreshToken, user) => {
    const s = getStorage();
    if (s) {
      s.setItem("tm_token", token);
      s.setItem("tm_refresh", refreshToken);
      s.setItem("tm_user", JSON.stringify(user));
    }
    set({ token, refreshToken, user });
  },
  logout: () => {
    const s = getStorage();
    if (s) {
      s.removeItem("tm_token");
      s.removeItem("tm_refresh");
      s.removeItem("tm_user");
    }
    set({ token: null, refreshToken: null, user: null });
  },
  toggleTheme: () =>
    set((s) => {
      const next = s.theme === "dark" ? "light" : "dark";
      if (typeof document !== "undefined") {
        document.documentElement.classList.toggle("dark", next === "dark");
      }
      return { theme: next };
    }),
  addToast: (title, type = "info") => {
    const id = `${Date.now()}-${Math.random()}`;
    set((s) => ({
      toasts: [...s.toasts.slice(-2), { id, title, type }],
    }));
    if (typeof window !== "undefined") {
      setTimeout(() => {
        set((s) => ({ toasts: s.toasts.filter((t) => t.id !== id) }));
      }, 3500);
    }
  },
  removeToast: (id) =>
    set((s) => ({ toasts: s.toasts.filter((t) => t.id !== id) })),
}));
