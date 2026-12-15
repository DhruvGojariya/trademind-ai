import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./features/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        tm: {
          bg: "#0B1120",
          sidebar: "#111827",
          card: "#172033",
          primary: "#6366F1",
          bull: "#16A34A",
          bear: "#EF4444",
          warn: "#F59E0B",
          text: "#F9FAFB",
          muted: "#94A3B8",
          border: "#263247",
        },
      },
    },
  },
  plugins: [],
};
export default config;
