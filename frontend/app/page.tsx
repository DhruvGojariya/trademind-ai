import Link from "next/link";
import {
  Activity,
  ArrowRight,
  BarChart3,
  BrainCircuit,
  CandlestickChart,
  CheckCircle2,
  ShieldCheck,
  TrendingUp,
} from "lucide-react";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-tm-bg text-tm-text">
      {/* Navbar */}
      <header className="border-b border-tm-border bg-tm-sidebar/80 backdrop-blur sticky top-0 z-30">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-tm-primary/20 text-tm-primary">
              <TrendingUp className="h-5 w-5" />
            </div>
            <span className="text-lg font-bold tracking-tight">TradeMind AI</span>
          </div>
          <nav className="hidden md:flex items-center gap-6 text-sm text-tm-muted">
            <a href="#features" className="hover:text-tm-text">Features</a>
            <a href="#methodology" className="hover:text-tm-text">Methodology</a>
            <a href="#pricing" className="hover:text-tm-text">Plans</a>
            <a href="#faq" className="hover:text-tm-text">FAQ</a>
          </nav>
          <div className="flex items-center gap-3">
            <Link href="/auth/login" className="text-sm text-tm-muted hover:text-tm-text">
              Sign In
            </Link>
            <Link
              href="/dashboard"
              className="rounded-lg bg-tm-primary px-4 py-2 text-sm font-medium text-white hover:bg-tm-primary/90"
            >
              Launch Terminal
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="mx-auto max-w-7xl px-6 py-20 text-center">
        <div className="inline-flex items-center gap-2 rounded-full border border-tm-primary/30 bg-tm-primary/10 px-3 py-1 text-xs font-medium text-tm-primary mb-6">
          <BrainCircuit className="h-3.5 w-3.5" />
          Calibrated 1m • 2m • 5m Probabilistic Market Research
        </div>
        <h1 className="mx-auto max-w-4xl text-4xl font-bold tracking-tight sm:text-6xl">
          Quantitative Market Intelligence &amp;{" "}
          <span className="text-tm-primary">Multi-Asset Forecasting</span>
        </h1>
        <p className="mx-auto mt-6 max-w-2xl text-base text-tm-muted leading-relaxed">
          TradeMind AI combines live market-data pipelines, 25+ technical indicators, candlestick
          pattern recognition, and calibrated XGBoost/LightGBM ensembles to estimate directional
          probabilities across Forex, Metals, Crypto, and Commodities.
        </p>
        <div className="mt-10 flex flex-wrap justify-center gap-4">
          <Link
            href="/signals"
            className="inline-flex items-center gap-2 rounded-xl bg-tm-primary px-6 py-3 text-sm font-semibold text-white hover:bg-tm-primary/90"
          >
            Open AI Signals <ArrowRight className="h-4 w-4" />
          </Link>
          <Link
            href="/analytics"
            className="inline-flex items-center gap-2 rounded-xl border border-tm-border bg-tm-card px-6 py-3 text-sm font-semibold text-tm-text hover:border-tm-primary/50"
          >
            Explore Walk-Forward Backtests
          </Link>
        </div>
        <p className="mt-6 text-xs text-tm-muted">
          Research &amp; paper-forecasting platform only. Probabilistic outputs never guarantee future market outcomes.
        </p>
      </section>

      {/* Features */}
      <section id="features" className="mx-auto max-w-7xl px-6 py-16 border-t border-tm-border">
        <h2 className="text-2xl font-bold text-center mb-12">Platform Architecture</h2>
        <div className="grid gap-6 md:grid-cols-3">
          {[
            {
              icon: Activity,
              title: "Provider-Independent Data Engine",
              desc: "Normalized tick ingestion, duplicate filtering, UTC candle aggregation (1m/2m/5m), and strict OTC feed verification.",
            },
            {
              icon: CandlestickChart,
              title: "Technical & Pattern Engine",
              desc: "EMA 9–200, Supertrend, ADX, RSI, MACD, Bollinger Bands, ATR, and 18+ validated candlestick patterns.",
            },
            {
              icon: BrainCircuit,
              title: "Leakage-Free ML & Calibration",
              desc: "Chronological splits with purging/embargo, Platt probability calibration, and risk-gated NO TRADE filtering.",
            },
            {
              icon: BarChart3,
              title: "Walk-Forward Backtesting",
              desc: "Out-of-sample evaluation with Brier score, Log Loss, calibration curves, spread modeling, and drawdown tracking.",
            },
            {
              icon: ShieldCheck,
              title: "Strict Separation of Metrics",
              desc: "Historical backtests, out-of-sample validation, and live paper-forecast results are never mixed.",
            },
            {
              icon: CheckCircle2,
              title: "Full Admin & Model Governance",
              desc: "Role-based access control, provider health monitoring, model training jobs, and audit logging.",
            },
          ].map((f) => {
            const Icon = f.icon;
            return (
              <div key={f.title} className="rounded-xl border border-tm-border bg-tm-card p-6">
                <div className="mb-4 inline-flex h-10 w-10 items-center justify-center rounded-lg bg-tm-primary/15 text-tm-primary">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="font-semibold text-tm-text mb-2">{f.title}</h3>
                <p className="text-sm text-tm-muted leading-relaxed">{f.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Methodology */}
      <section id="methodology" className="mx-auto max-w-7xl px-6 py-16 border-t border-tm-border">
        <div className="rounded-2xl border border-tm-border bg-tm-card p-8 md:p-10">
          <h2 className="text-2xl font-bold mb-4">Historical Performance Methodology</h2>
          <p className="text-sm text-tm-muted leading-relaxed max-w-3xl">
            Every model is trained exclusively on chronological historical windows with an embargo
            period equal to the prediction horizon to eliminate look-ahead bias. Probabilities are
            calibrated on a separate chronological slice and evaluated via Brier score, Log Loss,
            and simulated paper-trading expectancy. When data is stale or confidence falls below
            configured thresholds, the Decision Engine outputs <span className="text-tm-warn font-semibold">NO TRADE</span>.
          </p>
        </div>
      </section>

      {/* Pricing */}
      <section id="pricing" className="mx-auto max-w-7xl px-6 py-16 border-t border-tm-border">
        <h2 className="text-2xl font-bold text-center mb-10">Research Tiers</h2>
        <div className="grid gap-6 md:grid-cols-3">
          {[
            { name: "Researcher", price: "$0", desc: "Paper-forecasting & technical charts", items: ["1m, 2m & 5m AI Signals", "Technical Indicators & Patterns", "Prediction History"] },
            { name: "Quant Pro", price: "$49/mo", desc: "Walk-forward backtesting & analytics", items: ["Everything in Researcher", "Walk-Forward Backtesting", "Calibration & Brier Analytics"] },
            { name: "Institutional", price: "Custom", desc: "Dedicated feeds & custom ML pipelines", items: ["Multi-Provider Adapters", "Custom Model Governance", "Audit Logs & SLA"] },
          ].map((tier) => (
            <div key={tier.name} className="rounded-xl border border-tm-border bg-tm-card p-6 flex flex-col justify-between">
              <div>
                <h3 className="text-lg font-semibold">{tier.name}</h3>
                <p className="text-3xl font-bold mt-2">{tier.price}</p>
                <p className="text-xs text-tm-muted mt-1">{tier.desc}</p>
                <ul className="mt-6 space-y-2 text-sm text-tm-muted">
                  {tier.items.map((it) => (
                    <li key={it} className="flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4 text-tm-bull" />
                      {it}
                    </li>
                  ))}
                </ul>
              </div>
              <Link
                href="/dashboard"
                className="mt-8 block rounded-lg border border-tm-border bg-tm-bg py-2.5 text-center text-sm font-medium hover:border-tm-primary"
              >
                Get Started
              </Link>
            </div>
          ))}
        </div>
      </section>

      {/* FAQ */}
      <section id="faq" className="mx-auto max-w-4xl px-6 py-16 border-t border-tm-border">
        <h2 className="text-2xl font-bold text-center mb-8">Frequently Asked Questions</h2>
        <div className="space-y-4">
          {[
            ["Does TradeMind AI guarantee profits or execute live broker trades?", "No. TradeMind AI is an independent market research and paper-forecasting platform. It never executes real-money trades or guarantees future outcomes."],
            ["How are OTC assets handled?", "OTC assets are disabled by default unless an authorized, matching data provider is explicitly configured. Standard forex feeds are never misrepresented as OTC prices."],
            ["Why does the platform sometimes show NO TRADE?", "Our Decision Engine enforces data freshness, volatility, and calibrated probability thresholds. If conditions are insufficient, it abstains rather than forcing a prediction."],
          ].map(([q, a]) => (
            <div key={q} className="rounded-xl border border-tm-border bg-tm-card p-5">
              <h3 className="font-medium text-tm-text">{q}</h3>
              <p className="mt-2 text-sm text-tm-muted">{a}</p>
            </div>
          ))}
        </div>
      </section>

      <footer className="border-t border-tm-border py-8 text-center text-xs text-tm-muted">
        © {new Date().getFullYear()} TradeMind AI. Independent Quantitative Market Research Platform.
      </footer>
    </div>
  );
}
