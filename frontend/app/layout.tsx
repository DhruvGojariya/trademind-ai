import type { Metadata } from "next";
import "./globals.css";
import { Providers } from "@/components/Providers";

export const metadata: Metadata = {
  title: "TradeMind AI — Multi-Asset Market Analysis & Forecasting Platform",
  description:
    "Institutional-grade quantitative market research, technical analysis, and calibrated 1m/2m/5m probabilistic forecasting.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
