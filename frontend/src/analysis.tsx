import { useState } from "react";
import { ArrowUpRight, Play, Plus, X } from "lucide-react";
import { useWork } from "./context";
import { num, sign, pct, stamp, dailyNews, type RecordData as R } from "./lib";
import { Card, Export, LinePlot, KPIs, Table, palette } from "./visuals";
export function Analysis() {
  const { m, page, item: r, busy, generate } = useWork();
  const [settings, set] = useState<R>({
    steps: 10,
    threshold: 3,
    fast: 10,
    slow: 30,
    cost: 10,
    engine: "Lexicon",
  });
  const input = (
    key: string,
    label: string,
    min: number,
    max: number,
    step = 1,
  ) => (
    <label>
      {label}
      <input
        type="number"
        min={min}
        max={max}
        step={step}
        required
        value={settings[key]}
        onChange={(e) => set({ ...settings, [key]: e.target.value })}
      />
    </label>
  );
  const captions: R = {
    forecast:
      "Each model trains on past sessions only. Compare expanding-window predictions against the last observed close.",
    anomaly:
      "Flag unusual returns, volume and intraday ranges. Isolation Forest analyzes the full sample. Z-scores use the previous 20 sessions.",
    sentiment:
      "Classify recent ticker headlines. Lexicon uses keywords. FinBERT requires the optional AI installation and a first-time model download.",
    backtest:
      "Trade long or hold cash. The signal uses simple moving averages and trades at the next close. Fees apply on every entry and exit.",
  };
  const labels: R = {
    forecast: "Evaluate models",
    anomaly: "Detect anomalies",
    sentiment: "Analyze news",
    backtest: "Run backtest",
  };
  return (
    <>
      <Card title="Analysis settings">
        <p>{captions[page]}</p>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            generate(
              "analyze",
              { market: m?.id, kind: page, ...settings },
              page === "forecast"
                ? "Fitting models and validating each prediction…"
                : "Analyzing data…",
            );
          }}
        >
          {page === "forecast" && input("steps", "Test sessions", 5, 40)}
          {page === "anomaly" &&
            input("threshold", "Z-score threshold", 1, 8, 0.1)}
          {page === "backtest" && (
            <>
              {input("fast", "Fast window", 2, 150)}
              {input("slow", "Slow window", 3, 300)}
              {input("cost", "Fee per trade (bps)", 0, 500, 0.1)}
            </>
          )}
          {page === "sentiment" && (
            <label>
              Classifier
              <select
                value={settings.engine}
                onChange={(e) => set({ ...settings, engine: e.target.value })}
              >
                <option>Lexicon</option>
                <option>FinBERT</option>
              </select>
            </label>
          )}
          <button className="primary" disabled={!!busy}>
            <Play size={15} />
            {labels[page]}
          </button>
        </form>
      </Card>
      {r && (
        <>
          <div className="between">
            <small>
              {r.name} · {stamp(r.created)} · Run #{r.id}
            </small>
            <Export id={r.id} />
          </div>
          {page === "forecast" && (
            <>
              <Card title="Walk-forward evaluation">
                <p>
                  {r.training} initial training sessions · {r.rows.length}{" "}
                  one-step tests · Prices in {r.currency}. Sorted by RMSE. The
                  next-session estimate has no observed outcome yet.
                </p>
                <Table
                  headers={[
                    "Model",
                    "MAE",
                    "RMSE",
                    "MAPE",
                    "Direction",
                    "Next estimate",
                  ]}
                  rows={r.scores.map((s: R) => [
                    s.model,
                    num(s.mae, 4),
                    num(s.rmse, 4),
                    pct(s.mape),
                    pct(s.direction),
                    num(s.next, 4),
                  ])}
                />
                {!!r.skipped.length && (
                  <p>
                    Fit failed for {r.skipped.join(", ")}. Excluded from
                    ranking.
                  </p>
                )}
              </Card>
              <Card title="Observed and predicted closes">
                <LinePlot
                  rows={r.rows}
                  area={false}
                  keys={["actual", ...r.scores.map((s: R) => s.model)]}
                />
              </Card>
            </>
          )}
          {page === "backtest" && (
            <>
              <KPIs
                values={[
                  ["Strategy return", pct(r.net, true)],
                  ["Buy and hold", pct(r.buyHold, true)],
                  ["Max drawdown", pct(r.drawdown)],
                  ["One-way trades", r.trades],
                ]}
              />
              <Card title="Growth of 100">
                <p>
                  Windows {r.fast} / {r.slow} · Fee {r.cost} bps per side · Both
                  strategies exit at the final close.
                </p>
                <LinePlot rows={r.rows} keys={["strategy", "benchmark"]} />
              </Card>
            </>
          )}
          {page === "anomaly" && (
            <>
              <Card title={r.events.length + " flagged sessions"}>
                <LinePlot rows={r.rows} flags keys={["close"]} />
              </Card>
              <Card title="Review queue">
                <p>
                  Rolling threshold ±{r.threshold}σ. Negative forest scores
                  signal outliers. Severity is a review heuristic.
                </p>
                <Table
                  headers={[
                    "Date",
                    "Return",
                    "Reason",
                    "Forest score",
                    "Severity",
                  ]}
                  rows={r.events.map((x: R) => [
                    x.date,
                    pct(x.change, true),
                    x.reason,
                    num(x.score, 3),
                    x.severity,
                  ])}
                />
              </Card>
            </>
          )}
          {page === "sentiment" && (
            <>
              <KPIs
                values={Object.entries(r.counts).map(([k, v]) => [
                  k,
                  String(v),
                  r.engine,
                  k,
                ])}
              />
              <Card title="Headlines by publication date">
                <p>
                  {r.symbol} · {r.rows.length} articles retrieved{" "}
                  {stamp(r.asof)}. Counts cover only the retrieved headlines,
                  independently of the selected price range.
                </p>
                <LinePlot
                  rows={dailyNews(r.rows)}
                  bars
                  keys={["positive", "neutral", "negative"]}
                  height={155}
                />
              </Card>
              <Card title="Source articles">
                {r.rows.map((a: R, i: number) => (
                  <div key={i} className="article">
                    <div>
                      {a.link ? (
                        <a href={a.link} target="_blank" rel="noreferrer">
                          {a.title} <ArrowUpRight size={14} />
                        </a>
                      ) : (
                        a.title
                      )}
                      <small>
                        {a.publisher} · {a.date}
                      </small>
                    </div>
                    <span className={"badge " + a.label}>
                      {a.label} {a.confidence != null && pct(a.confidence)}
                    </span>
                  </div>
                ))}
              </Card>
            </>
          )}
        </>
      )}
    </>
  );
}
export function Portfolio() {
  const { item: r, entries, m, busy, generate, open } = useWork();
  const markets = entries.filter((e) => e.kind === "market");
  const available = entries.filter((e) => e.kind === "portfolio");
  const ids = markets.map((e) => e.id);
  const defaults = Array.from(new Set([m?.id, ...ids].filter(Boolean))).slice(
    0,
    2,
  );
  const [assets, setAssets] = useState<number[]>(r?.ids || defaults);
  const [weights, setWeights] = useState<string[]>(
    r?.weights.map((n: number) => String(n * 100)) ||
      (defaults.length === 2 ? ["60", "40"] : ["100"]),
  );
  const [bench, benchmark] = useState<number>(
    r?.benchmarkId || ids.find((i) => !assets.includes(i)) || ids[0],
  );
  const [rate, setRate] = useState((r?.rate || 0) * 100);
  const [name, setName] = useState(r?.name || "Core allocation");
  const options = markets.map((e) => (
    <option key={e.id} value={e.id}>
      #{e.id} {e.name}
    </option>
  ));
  return (
    <>
      <Card
        title="Portfolio builder"
        action={
          available.length > 0 && (
            <select
              aria-label="Saved portfolios"
              value={r?.id || ""}
              onChange={(e) => open(+e.target.value)}
            >
              <option disabled value="">
                Saved portfolios
              </option>
              {available.map((e) => (
                <option key={e.id} value={e.id}>
                  #{e.id} {e.name}
                </option>
              ))}
            </select>
          )
        }
      >
        <p>
          Load each symbol in Markets first. Use common dates, a shared currency
          and weights totaling 100%. Saving creates a new snapshot.
        </p>
        <form
          className="vertical"
          onSubmit={(e) => {
            e.preventDefault();
            generate("portfolio", {
              name,
              ids: assets,
              weights: weights.map(Number),
              benchmark: bench,
              rate,
            });
          }}
        >
          <div className="fields">
            <label>
              Name
              <input
                required
                value={name}
                maxLength={60}
                onChange={(e) => setName(e.target.value)}
              />
            </label>
            <label>
              Annual risk-free rate (%)
              <input
                type="number"
                step=".01"
                required
                min={0}
                max={50}
                value={rate}
                onChange={(e) => setRate(+e.target.value)}
              />
            </label>
          </div>
          {assets.map((v, i) => (
            <div className="fields" key={i}>
              <label className="grow">
                Asset {i + 1}
                <select
                  required
                  value={v}
                  onChange={(e) =>
                    setAssets(
                      assets.map((x, j) => (i === j ? +e.target.value : x)),
                    )
                  }
                >
                  {!ids.includes(v) && <option value="">Choose again</option>}
                  {options}
                </select>
              </label>
              <label>
                Weight (%)
                <input
                  type="number"
                  required
                  min=".01"
                  step=".01"
                  max="100"
                  value={weights[i]}
                  onChange={(e) =>
                    setWeights(
                      weights.map((x, j) => (i === j ? e.target.value : x)),
                    )
                  }
                />
              </label>
              <button
                type="button"
                aria-label="Remove asset"
                disabled={assets.length <= 1}
                onClick={() => {
                  setAssets(assets.filter((_, j) => i !== j));
                  setWeights(weights.filter((_, j) => i !== j));
                }}
              >
                <X size={16} />
              </button>
            </div>
          ))}
          <div className="fields">
            <button
              type="button"
              disabled={assets.length >= Math.min(10, ids.length)}
              onClick={() => {
                setAssets([...assets, ids.find((i) => !assets.includes(i))!]);
                setWeights([...weights, "0"]);
              }}
            >
              <Plus size={15} />
              Add asset
            </button>
            <label className="grow">
              Benchmark
              <select
                required
                value={bench}
                onChange={(e) => benchmark(+e.target.value)}
              >
                {!ids.includes(bench) && <option value="">Choose again</option>}
                {options}
              </select>
            </label>
            <button className="primary" disabled={!!busy || !assets.length}>
              Analyze & save
            </button>
          </div>
        </form>
      </Card>
      {r && (
        <>
          <div className="between">
            <h2>
              {r.name} · #{r.id} {r.mode === "sample" && " · Synthetic test"}
            </h2>
            <Export id={r.id} />
          </div>
          <KPIs
            values={[
              ["Return", pct(r.net, true)],
              ["Volatility", pct(r.volatility), "Annualized"],
              ["Sharpe ratio", num(r.sharpe)],
              ["Beta", num(r.beta), "vs " + r.benchmark],
              ["Maximum drawdown", pct(r.drawdown)],
              ["Historical VaR", pct(r.var), "95% · One day"],
              ["Expected shortfall", pct(r.cvar), "95% · One day"],
              ["Effective holdings", num(r.effective), "Inverse concentration"],
            ]}
          />
          <Card title="Daily rebalanced performance">
            <p>
              Starting value 100, with no trading costs. Worst 20-session window
              returned {pct(r.stress.net)} between {r.stress.start} and{" "}
              {r.stress.end}.
            </p>
            <LinePlot rows={r.rows} keys={["portfolio", "benchmark"]} />
          </Card>
          <div className="split">
            <Card title="Allocation">
              {r.symbols.map((s: string, i: number) => (
                <div className="allocation" key={s}>
                  <div className="between">
                    {s}
                    <b>{pct(r.weights[i])}</b>
                  </div>
                  <div
                    style={{
                      width: r.weights[i] * 100 + "%",
                      background: palette[i],
                    }}
                  />
                </div>
              ))}
            </Card>
            <Card title="Return correlation">
              <Table
                headers={["Asset", ...r.symbols]}
                rows={r.correlation.map((x: R, i: number) => [
                  r.symbols[i],
                  ...r.symbols.map((s: string) => num(x[s])),
                ])}
              />
            </Card>
          </div>
        </>
      )}
    </>
  );
}
