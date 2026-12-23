import { useId, useState, type ReactNode } from "react";
import {
  Area,
  Line,
  Bar,
  ComposedChart,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  XAxis,
  YAxis,
  Scatter,
} from "recharts";
import { Download, ArrowUpRight } from "lucide-react";
import { num, sign, pct, type RecordData as R } from "./lib";

export const palette = [
  "#0ea480",
  "#6478d9",
  "#e29949",
  "#d55e73",
  "#9d74d2",
  "#58a8ca",
  "#97ad5e",
  "#c762a8",
  "#78888d",
  "#a87c51",
];
export function Export({ id, pdf = false }: { id: number; pdf?: boolean }) {
  return (
    <a
      className="btn"
      href={"/api/export/" + id + (pdf ? "/pdf" : "/csv")}
      download
    >
      <Download size={15} />
      {pdf ? "PDF" : "CSV"}
    </a>
  );
}
export function Card({
  title,
  action,
  children,
  cls = "",
}: {
  title?: string;
  action?: ReactNode;
  children: ReactNode;
  cls?: string;
}) {
  return (
    <section className={"card " + cls}>
      {(title || action) && (
        <header>
          <h2>{title}</h2>
          {action}
        </header>
      )}
      {children}
    </section>
  );
}
export function KPIs({
  values,
}: {
  values: [string, ReactNode, string?, string?][];
}) {
  return (
    <div className="kpis">
      {values.map(([label, value, hint, cl]) => (
        <div className="card kpi" key={label}>
          <span>{label}</span>
          <strong className={cl}>{value}</strong>
          {hint && <small>{hint}</small>}
        </div>
      ))}
    </div>
  );
}
export function Table({
  headers,
  rows,
}: {
  headers: string[];
  rows: ReactNode[][];
}) {
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {headers.map((h) => (
              <th key={h}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {r.map((cell, j) => (
                <td key={j}>{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {!rows.length && <p>No records to display.</p>}
    </div>
  );
}
export function LinePlot({
  rows,
  keys,
  area = true,
  bars = false,
  flags = false,
  height = 262,
}: {
  rows: R[];
  keys: string[];
  area?: boolean;
  bars?: boolean;
  flags?: boolean;
  height?: number;
}) {
  const uid = useId().replaceAll(":", "");
  const colors = bars ? [palette[0], "#9caaba", palette[3]] : palette;
  return (
    <div className="plot">
      <div style={{ height }}>
        <ResponsiveContainer
          width="100%"
          height="100%"
          minWidth={1}
          initialDimension={{ width: 360, height }}
        >
          <ComposedChart
            data={rows}
            margin={{ top: 10, right: 12, left: 1, bottom: 0 }}
          >
            <defs>
              <linearGradient id={uid} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={palette[0]} stopOpacity={0.23} />
                <stop
                  offset="100%"
                  stopColor={palette[0]}
                  stopOpacity={0.008}
                />
              </linearGradient>
            </defs>
            <CartesianGrid
              vertical={false}
              stroke="var(--border)"
              strokeDasharray="3 4"
            />
            <XAxis
              dataKey="date"
              tickLine={false}
              axisLine={false}
              minTickGap={35}
              tickFormatter={(s) => (s?.length === 10 ? s.slice(5) : s)}
            />
            <YAxis
              width={64}
              tickLine={false}
              axisLine={false}
              tickFormatter={(x) => num(x, bars || Math.abs(x) >= 100 ? 0 : 2)}
              domain={bars ? [0, "auto"] : ["auto", "auto"]}
            />
            <Tooltip
              contentStyle={{
                background: "var(--card)",
                border: "1px solid var(--border)",
                borderRadius: 10,
                fontSize: 12,
                color: "var(--ink)",
              }}
              formatter={(v) => num(Number(v), bars ? 0 : 3)}
              cursor={{ stroke: "var(--muted)", fill: "var(--wash)" }}
            />
            {keys.map((k, i) =>
              bars ? (
                <Bar
                  key={k}
                  dataKey={k}
                  stackId="news"
                  fill={colors[i]}
                  isAnimationActive={false}
                  maxBarSize={48}
                />
              ) : !i && area ? (
                <Area
                  key={k}
                  dataKey={k}
                  stroke={colors[i]}
                  strokeWidth={2}
                  type="linear"
                  fill={"url(#" + uid + ")"}
                  isAnimationActive={false}
                />
              ) : (
                <Line
                  key={k}
                  dataKey={k}
                  stroke={colors[i]}
                  strokeWidth={i ? 1.5 : 2}
                  dot={false}
                  isAnimationActive={false}
                />
              ),
            )}
            {flags && (
              <Scatter
                dataKey="flag"
                fill={palette[3]}
                isAnimationActive={false}
              />
            )}
          </ComposedChart>
        </ResponsiveContainer>
      </div>
      {(keys.length > 1 || flags) && (
        <div className="legend">
          {[...keys, ...(flags ? ["flag"] : [])].map((k, i) => (
            <span key={k}>
              <i
                style={{ background: k === "flag" ? palette[3] : colors[i] }}
              />
              {k}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
function Candles({ rows }: { rows: R[] }) {
  const [i, set] = useState(-1);
  const low = Math.min(...rows.map((x) => x.low)),
    high = Math.max(...rows.map((x) => x.high));
  const y = (n: number) => 12 + (220 * (high - n)) / (high - low || 1),
    w = 840 / rows.length;
  const selected = rows[i] || rows[rows.length - 1];
  return (
    <div>
      <div className="ohlc">
        {selected.date}　 O {num(selected.open)}　 H {num(selected.high)}　 L{" "}
        {num(selected.low)}　 C {num(selected.close)}
      </div>
      <svg
        viewBox="0 0 840 250"
        preserveAspectRatio="none"
        className="candle"
        onMouseMove={(e) => {
          const rect = e.currentTarget.getBoundingClientRect();
          set(Math.floor(((e.clientX - rect.left) * rows.length) / rect.width));
        }}
        onMouseLeave={() => set(-1)}
      >
        {rows.map((r, j) => {
          const x = (j + 0.5) * w,
            c = r.close >= r.open ? "#12a77d" : "#e06868";
          return (
            <g key={r.date}>
              <line
                x1={x}
                x2={x}
                y1={y(r.high)}
                y2={y(r.low)}
                stroke={c}
                strokeWidth={1}
              />
              <rect
                x={x - 0.32 * w}
                y={y(Math.max(r.close, r.open))}
                width={0.64 * w}
                height={Math.max(1, Math.abs(y(r.close) - y(r.open)))}
                fill={c}
              />
            </g>
          );
        })}
        {i >= 0 && (
          <line
            x1={(i + 0.5) * w}
            x2={(i + 0.5) * w}
            y1={0}
            y2={250}
            stroke="var(--muted)"
            strokeDasharray="3"
          />
        )}
      </svg>
      <div className="between">
        <small>{rows[0].date}</small>
        <small>{rows.at(-1)?.date}</small>
      </div>
    </div>
  );
}
export function Price({ m, full = false }: { m: R; full?: boolean }) {
  const [style, set] = useState("Price");
  const [n, windowSize] = useState(0);
  const rows: R[] = m.rows.slice(-n);
  const x = m.metrics,
    latest = m.rows.at(-1);
  return (
    <>
      <Card
        cls="price"
        title={m.symbol + " / " + m.currency}
        action={
          <div className="flex gap-2 flex-wrap">
            <select
              aria-label="Chart type"
              value={style}
              onChange={(e) => set(e.target.value)}
            >
              {[
                "Price",
                "Candles",
                "Moving averages",
                "Bollinger bands",
                "RSI",
                "MACD",
                "Volume",
              ].map((t) => (
                <option key={t}>{t}</option>
              ))}
            </select>
            <Export id={m.id} />
          </div>
        }
      >
        <div className="between pricebar">
          <div>
            <strong>{num(x.price, x.price < 1 ? 5 : 2)}</strong>{" "}
            <span className={"badge " + sign(x.daily)}>
              {pct(x.daily, true)} vs prior close
            </span>
          </div>
          <div className="seg">
            {[
              [21, "1M"],
              [63, "3M"],
              [126, "6M"],
              [0, "All"],
            ].map(([k, l]) => (
              <button
                key={k}
                disabled={Number(k) > m.rows.length}
                className={n === k ? "on" : ""}
                onClick={() => windowSize(Number(k))}
              >
                {l}
              </button>
            ))}
          </div>
        </div>
        {style === "Candles" ? (
          <Candles rows={rows} />
        ) : (
          <LinePlot
            rows={rows}
            area={["Price", "Bollinger bands", "Moving averages"].includes(
              style,
            )}
            keys={
              style === "Moving averages"
                ? ["close", "sma", "ema"]
                : style === "Bollinger bands"
                  ? ["close", "upper", "lower"]
                  : style === "RSI"
                    ? ["rsi"]
                    : style === "MACD"
                      ? ["macd", "signal"]
                      : style === "Volume"
                        ? ["volume"]
                        : ["close"]
            }
          />
        )}
        <div className="between foot">
          <small>Last session · {m.end}</small>
          <small>{rows.length} sessions shown</small>
        </div>
      </Card>
      {full && (
        <>
          <KPIs
            values={[
              ["RSI (14)", num(latest.rsi)],
              ["MACD", num(latest.macd, 3)],
              ["SMA (20)", num(latest.sma)],
              ["EMA (20)", num(latest.ema)],
            ]}
          />
          <Card title="Daily bars">
            <Table
              headers={[
                "Session",
                "Open",
                "High",
                "Low",
                "Close",
                "Volume",
                "Change",
              ]}
              rows={[...rows]
                .reverse()
                .map((r) => [
                  r.date,
                  num(r.open),
                  num(r.high),
                  num(r.low),
                  num(r.close),
                  num(r.volume, 0),
                  <span className={sign(r.change)}>{pct(r.change, true)}</span>,
                ])}
            />
          </Card>
        </>
      )}
    </>
  );
}
export function Evidence({ items }: { items: R[] }) {
  return (
    <div>
      {items.map((q, i) => (
        <div key={i} className="quote">
          {q.text}
          <small>
            {q.link ? (
              <a href={q.link} target="_blank" rel="noreferrer">
                {q.ref} <ArrowUpRight size={13} />
              </a>
            ) : (
              q.ref
            )}
          </small>
        </div>
      ))}
    </div>
  );
}
