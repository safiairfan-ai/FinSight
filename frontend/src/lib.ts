export type RecordData = Record<string, any>;
export type Entry = {
  id: number;
  name: string;
  created: string;
  kind: string;
  parent: number | null;
};
export function num(val: number | null | undefined, n = 2) {
  return val == null || !Number.isFinite(val)
    ? "—"
    : val.toLocaleString("en-US", {
        minimumFractionDigits: n,
        maximumFractionDigits: n,
      });
}
export const pct = (v: number | null, signed = false) =>
  v == null ? "—" : (signed && v > 0 ? "+" : "") + num(v * 100) + "%";
export const sign = (v: number) => (v > 0 ? "up" : v < 0 ? "down" : "");
export const stamp = (d: string) =>
  new Date(d).toLocaleString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
export function dailyNews(rows: RecordData[]) {
  const days: Record<string, RecordData> = {};
  for (const r of rows) {
    days[r.date] ??= { date: r.date, positive: 0, neutral: 0, negative: 0 };
    days[r.date][r.label]++;
  }
  return Object.values(days).sort((a, b) => a.date.localeCompare(b.date));
}
export async function api(path: string, payload?: unknown, method?: string) {
  const raw = payload instanceof File;
  const res = await fetch("/api/" + path, {
    method: method || (payload === undefined ? "GET" : "POST"),
    headers: raw ? {} : { "Content-Type": "application/json" },
    body: raw ? payload : JSON.stringify(payload),
  });
  const json = await res.json().catch(() => null);
  if (!res.ok || !json)
    throw new Error(
      json?.detail || "Server unavailable. Check the terminal, then retry.",
    );
  return json;
}
