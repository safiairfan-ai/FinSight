import { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  LayoutDashboard,
  ChartCandlestick,
  Newspaper,
  ChartNoAxesCombined,
  History,
  BriefcaseBusiness,
  ScanLine,
  Files,
  MessageSquareText,
  FileChartColumn,
  Settings,
  Sun,
  Moon,
  Search,
  Menu,
  X,
  ArrowRight,
  ArrowUpRight,
  Database,
  Activity,
  Upload,
  ChevronRight,
  FlaskConical,
  LoaderCircle,
  RefreshCcw,
  type LucideIcon,
} from "lucide-react";
import {
  api,
  num,
  sign,
  pct,
  stamp,
  type Entry,
  type RecordData as R,
} from "./lib";
import { Card, KPIs, Price } from "./visuals";
import { Analysis, Portfolio } from "./analysis";
import { Assistant, Documents, Reports, Saved } from "./research";
import { Workspace, useWork } from "./context";
import "@fontsource-variable/inter";
import "./styles.css";

const pages: [string, string, LucideIcon, string?][] = [
  ["home", "Overview", LayoutDashboard, "Workspace"],
  ["market", "Markets", ChartCandlestick],
  ["sentiment", "News sentiment", Newspaper],
  ["forecast", "Forecasting", ChartNoAxesCombined, "Quantitative tools"],
  ["backtest", "Backtesting", RefreshCcw],
  ["portfolio", "Portfolio risk", BriefcaseBusiness],
  ["anomaly", "Anomalies", ScanLine],
  ["document", "Documents", Files, "Research"],
  ["chat", "Research assistant", MessageSquareText],
  ["report", "Reports", FileChartColumn],
  ["history", "History", History, "Library"],
  ["settings", "Settings", Settings],
];
const symbols = [
  ["MSFT", "Microsoft"],
  ["AAPL", "Apple"],
  ["RELIANCE.NS", "Reliance Industries"],
  ["TCS.NS", "Tata Consultancy"],
  ["^NSEI", "NIFTY 50"],
  ["SPY", "S&P 500 ETF"],
  ["BTC-USD", "Bitcoin"],
  ["NVDA", "NVIDIA"],
  ["^GSPC", "S&P 500"],
  ["INFY.NS", "Infosys"],
  ["HDFCBANK.NS", "HDFC Bank"],
  ["GOOGL", "Alphabet"],
  ["AMZN", "Amazon"],
  ["TSLA", "Tesla"],
];
function MarketPicker() {
  const { m, busy, generate, run, show, entries, open } = useWork();
  const [symbol, setSymbol] = useState(m?.mode === "yahoo" ? m.symbol : "MSFT");
  const [period, range] = useState("1y");
  const [start, from] = useState("");
  const [end, to] = useState("");
  const [panel, reveal] = useState(false);
  const [ticker, setTicker] = useState("");
  const [currency, setCurrency] = useState("USD");
  const [annual, year] = useState("252");
  const [file, select] = useState<File>();
  const markets = entries.filter((e) => e.kind === "market");
  function load(s: string) {
    setSymbol(s);
    generate(
      "market",
      {
        symbol: s.trim().toUpperCase(),
        period,
        ...(period === "custom" ? { start, end } : {}),
      },
      "Loading daily prices…",
    );
  }
  return (
    <div className="picker">
      <form
        onSubmit={(e) => {
          e.preventDefault();
          load(symbol);
        }}
      >
        <div className="search">
          <Search size={17} />
          <input
            aria-label="Ticker"
            required
            list="tickers"
            maxLength={20}
            value={symbol}
            placeholder="Search ticker"
            onChange={(e) => setSymbol(e.target.value.toUpperCase())}
          />
          <datalist id="tickers">
            {symbols.map(([a, b]) => (
              <option key={a} value={a}>
                {b}
              </option>
            ))}
          </datalist>
        </div>
        <select
          aria-label="Date range"
          value={period}
          onChange={(e) => range(e.target.value)}
        >
          {[
            ["1mo", "1 month"],
            ["3mo", "3 months"],
            ["6mo", "6 months"],
            ["1y", "1 year"],
            ["2y", "2 years"],
            ["5y", "5 years"],
            ["custom", "Custom"],
          ].map(([x, t]) => (
            <option key={x} value={x}>
              {t}
            </option>
          ))}
        </select>
        {period === "custom" && (
          <>
            <input
              aria-label="From"
              type="date"
              value={start}
              required
              onChange={(e) => from(e.target.value)}
            />
            <input
              aria-label="To"
              type="date"
              value={end}
              required
              onChange={(e) => to(e.target.value)}
            />
          </>
        )}
        <button className="primary" disabled={!!busy}>
          Load prices <ArrowRight size={15} />
        </button>
        <div className="spacer" />
        {markets.length > 0 && (
          <select
            className="series"
            aria-label="Saved series"
            value={m?.id || ""}
            onChange={(e) => open(+e.target.value)}
          >
            <option value="" disabled>
              Saved series
            </option>
            {markets.map((x) => (
              <option key={x.id} value={x.id}>
                #{x.id} {x.name}
              </option>
            ))}
          </select>
        )}
        <button type="button" onClick={() => reveal(!panel)}>
          <Upload size={15} />
          Import CSV
        </button>
        <button
          type="button"
          disabled={!!busy}
          onClick={() =>
            run("Loading fictional test series…", async () => {
              const rows = await api("samples", {});
              show(rows.at(-1));
            })
          }
        >
          <FlaskConical size={15} />
          Offline test
        </button>
      </form>
      {panel && (
        <Card title="Import historical prices">
          <p>
            UTF-8 CSV up to 2 MB with date (YYYY-MM-DD), open, high, low, close,
            volume. Use consistent price adjustments.
          </p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (file)
                generate(
                  "csv?" +
                    new URLSearchParams({ symbol: ticker, currency, annual }),
                  file,
                );
            }}
          >
            <label>
              Ticker
              <input
                required
                value={ticker}
                onChange={(e) => setTicker(e.target.value.toUpperCase())}
              />
            </label>
            <label>
              Currency
              <input
                required
                maxLength={3}
                value={currency}
                onChange={(e) => setCurrency(e.target.value.toUpperCase())}
              />
            </label>
            <label>
              Sessions per year
              <select value={annual} onChange={(e) => year(e.target.value)}>
                <option>252</option>
                <option>365</option>
              </select>
            </label>
            <input
              type="file"
              required
              accept=".csv"
              onChange={(e) => select(e.target.files?.[0])}
            />
            <button className="primary" disabled={!!busy}>
              Import
            </button>
          </form>
        </Card>
      )}
      {!m && (
        <>
          <section className="intro">
            <svg
              aria-hidden="true"
              viewBox="0 0 540 250"
              preserveAspectRatio="none"
            >
              {Array.from({ length: 32 }, (_, i) => (
                <path
                  key={i}
                  stroke="#72eabd"
                  strokeWidth=".95"
                  opacity={0.3 + i * 0.008}
                  fill="none"
                  d={
                    "M0 " +
                    (250 + i * 4) +
                    " C 185 " +
                    (240 - i * 8) +
                    " 218 " +
                    (12 + i * 11) +
                    " 345 " +
                    (92 + i * 3) +
                    " S 496 " +
                    (-20 + i * 3) +
                    " 555 " +
                    (14 + i * 4)
                  }
                />
              ))}
            </svg>
            <div>
              <span className="eyebrow">
                <Activity size={17} />
                MARKET RESEARCH
              </span>
              <h2>Start with a symbol</h2>
              <p>
                Load daily prices to inspect trends, compare forecasts and test
                a strategy. Use the offline test to explore three fictional
                assets.
              </p>
              <div className="fields">
                {["MSFT", "RELIANCE.NS", "^NSEI", "BTC-USD"].map((s) => (
                  <button
                    key={s}
                    disabled={!!busy || period === "custom"}
                    onClick={() => load(s)}
                  >
                    {s}
                    <ArrowUpRight size={13} />
                  </button>
                ))}
              </div>
            </div>
          </section>
          <div className="split">
            <Card title="Market coverage">
              <p>
                Search by ticker for stocks, indices, ETFs and crypto. For
                Indian listings, use the .NS or .BO suffix. Data from Yahoo
                Finance may be delayed.
              </p>
            </Card>
            <Card title="Work with your own data">
              <p>
                Import OHLCV prices above or open Documents to search financial
                reports with source citations. Research stays in this local
                workspace by default.
              </p>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
function Dashboard({ m }: { m: R }) {
  const { go, page } = useWork();
  const x = m.metrics,
    latest = m.rows.at(-1);
  if (page === "market") return <Price key={m.id} m={m} full />;
  return (
    <>
      <KPIs
        values={[
          [
            "Period return",
            pct(x.net, true),
            m.rows.length + " trading sessions",
            sign(x.net),
          ],
          [
            "Volatility",
            pct(x.volatility),
            "Annualized · " + m.annual + " days",
          ],
          ["Max drawdown", pct(x.drawdown), "Peak to trough", "down"],
          ["RSI (14)", num(latest.rsi), "Latest session"],
        ]}
      />
      <div className="gridmain">
        <Price key={m.id} m={m} />
        <Card title="Snapshot" cls="snapshot">
          {[
            ["Open", num(latest.open)],
            ["High", num(latest.high)],
            ["Low", num(latest.low)],
            ["Volume", num(latest.volume, 0)],
            ["Period high", num(x.high)],
            ["Period low", num(x.low)],
            ["SMA (20)", num(latest.sma)],
          ].map(([k, v]) => (
            <div className="between stat" key={k}>
              {k}
              <b>{v}</b>
            </div>
          ))}
          <button className="wide" onClick={() => go("market")}>
            All market data <ArrowRight size={15} />
          </button>
        </Card>
      </div>
      <h2>Research tools</h2>
      <div className="quick">
        {pages
          .filter(([id]) => ["sentiment", "forecast", "anomaly"].includes(id))
          .map(([id, title, Icon]) => (
            <button key={id} onClick={() => go(id)}>
              <Icon size={20} />
              {title}
              <ChevronRight size={16} />
            </button>
          ))}
      </div>
    </>
  );
}

function App() {
  const [page, setPage] = useState("home");
  const [m, market] = useState<R | null>(null);
  const [item, setItem] = useState<R | null>(null);
  const [doc, setDoc] = useState<number>();
  const [entries, list] = useState<Entry[]>([]);
  const [busy, wait] = useState("");
  const [error, warn] = useState("");
  const [dark, theme] = useState(localStorage.theme === "dark");
  const [menu, toggle] = useState(false);
  const [status, server] = useState<R>({});
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    localStorage.theme = dark ? "dark" : "light";
  }, [dark]);
  async function refresh() {
    const listRows: Entry[] = await api("items");
    list(listRows);
    return listRows;
  }
  useEffect(() => {
    void run("Opening workspace…", async () => {
      server(await api("status"));
      const saved = await refresh();
      const last = saved.find((e) => e.kind === "market");
      if (last) market(await api("items/" + last.id));
    });
  }, []);
  function go(p: string) {
    setPage(p);
    setItem(null);
    warn("");
    toggle(false);
    window.scrollTo(0, 0);
  }
  function show(row: R) {
    if (row.kind === "market") {
      market(row);
      if (
        ![
          "market",
          "home",
          "portfolio",
          "forecast",
          "anomaly",
          "sentiment",
          "backtest",
        ].includes(page)
      )
        go("home");
      setItem(null);
    } else {
      if (page !== row.kind) go(row.kind);
      setItem(row);
      if (row.kind === "document") setDoc(row.id);
    }
  }
  async function run(message: string, fn: () => Promise<void>) {
    if (busy) return;
    wait(message);
    warn("");
    try {
      await fn();
      await refresh();
    } catch (e) {
      warn(e instanceof Error ? e.message : "Operation failed. Please retry.");
      window.scrollTo(0, 0);
    } finally {
      wait("");
    }
  }
  function generate(path: string, q: any, msg = "Saving analysis…") {
    void run(msg, async () => show(await api(path, q)));
  }
  function open(id: number) {
    void run("Opening saved item…", async () => {
      const row = await api("items/" + id);
      if (
        row.parent &&
        ["forecast", "sentiment", "anomaly", "backtest", "report"].includes(
          row.kind,
        )
      ) {
        if (entries.some((e) => e.id === row.parent))
          market(await api("items/" + row.parent));
        else market(null);
      }
      show(row);
    });
  }
  function remove(id: number) {
    if (
      !confirm(
        "Delete this item? Other saved results, answers and reports keep their own data and excerpts.",
      )
    )
      return;
    void run("Deleting…", async () => {
      await api("items/" + id, undefined, "DELETE");
      if (m?.id === id) market(null);
      if (item?.id === id) setItem(null);
      if (doc === id) setDoc(undefined);
    });
  }
  const title = pages.find((p) => p[0] === page)![1];
  const needsMarket = [
    "home",
    "market",
    "forecast",
    "backtest",
    "anomaly",
    "sentiment",
    "portfolio",
  ].includes(page);
  const viewMarket = needsMarket || ["report", "chat"].includes(page);
  const current = m && viewMarket;
  return (
    <Workspace.Provider
      value={{
        page,
        m,
        item,
        entries,
        busy,
        go,
        show,
        generate,
        open,
        remove,
        run,
      }}
    >
      {menu && <div className="shade" onClick={() => toggle(false)} />}
      <aside className={menu ? "shown" : ""}>
        <div className="logo">
          <img src="/mark.svg" alt="" />
          FinSight AI
        </div>
        {pages.map(([id, label, Icon, group]) => (
          <div key={id}>
            {group && <div className="groupLabel">{group}</div>}
            <button
              className={page === id ? "selected" : ""}
              onClick={() => go(id)}
              disabled={!!busy}
            >
              <Icon size={17} />
              {label}
            </button>
          </div>
        ))}
        <div className="bottom">
          <Database size={16} />
          <div>
            Local workspace<small>SQLite storage</small>
          </div>
        </div>
      </aside>
      <main>
        <div className="top">
          <button
            className="mobile"
            aria-label="Menu"
            onClick={() => toggle(!menu)}
          >
            <Menu size={19} />
          </button>
          <span className="crumb">
            Financial intelligence <ChevronRight size={14} />
          </span>
          <b>{title}</b>
          <div className="spacer" />
          <span className="status">
            <i className={status.name ? "connected" : ""} />
            {status.name ? "Connected" : "Connecting"}
          </span>
          <button aria-label="Toggle theme" onClick={() => theme(!dark)}>
            {dark ? <Sun size={17} /> : <Moon size={17} />}
          </button>
        </div>
        <div className="content">
          <div className="between heading">
            <h1>{title}</h1>
            {m && current && (
              <small className={m.mode === "sample" ? "test badge" : ""}>
                {m.mode === "sample" ? "SYNTHETIC TEST  ·  " : ""}
                {m.symbol} · {m.start} – {m.end}
              </small>
            )}
          </div>
          {error && (
            <div className="error" role="alert">
              {error}
              <button aria-label="Dismiss" onClick={() => warn("")}>
                <X size={15} />
              </button>
            </div>
          )}
          {busy && (
            <div role="status" className="loading">
              <LoaderCircle size={17} className="animate-spin" />
              {busy}
            </div>
          )}
          {needsMarket && <MarketPicker key={m?.id} />}
          {m && current && (
            <small className="source">
              #{m.id} · {m.source} · Retrieved {stamp(m.asof)}
              {m.dropped ? " · " + m.dropped + " incomplete rows excluded" : ""}
              {m.mode === "yahoo" ? " · May be delayed" : ""}
            </small>
          )}
          {m && (page === "home" || page === "market") && <Dashboard m={m} />}
          {(m || item) &&
            ["forecast", "anomaly", "backtest", "sentiment"].includes(page) && (
              <Analysis key={page} />
            )}
          {page === "portfolio" && (m || item) && (
            <Portfolio
              key={
                String(item?.id) +
                "-" +
                entries.filter((x) => x.kind === "market").length
              }
            />
          )}
          {page === "document" && <Documents />}
          {page === "chat" && <Assistant doc={doc} />}
          {page === "report" && <Reports />}
          {page === "history" && <Saved />}
          {page === "settings" && (
            <>
              <Card title="Appearance">
                <button onClick={() => theme(!dark)}>
                  Switch to {dark ? "light" : "dark"} theme
                </button>
              </Card>
              <Card title="Model configuration">
                <p>
                  Local extracts and keyword sentiment are available without
                  keys. For FinBERT and MiniLM, follow the optional AI setup in
                  the README.
                </p>
                <h3>
                  OpenAI ·{" "}
                  {status.openai ? "Key configured" : "No key configured"}
                </h3>
                <p>
                  Add OPENAI_API_KEY to the backend .env file and restart. Only
                  the OpenAI answer method submits passages to this provider.
                </p>
                <h3>Ollama · {status.ollama}</h3>
                <p>
                  Start the local Ollama service and install the selected model
                  before using this method.
                </p>
              </Card>
              <Card title="Storage and privacy">
                <p>
                  Data is saved locally in your user folder under .finsight-ai.
                  Delete saved entries individually in History. Delete related
                  exports, reports and questions separately to remove copied
                  excerpts. Use this server only on a trusted private computer.
                </p>
              </Card>
            </>
          )}
          <footer>
            Educational research only · Data may be incomplete or delayed ·
            Forecasts are uncertain
          </footer>
        </div>
      </main>
    </Workspace.Provider>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
