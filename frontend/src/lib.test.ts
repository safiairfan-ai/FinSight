import { describe, expect, it, vi, afterEach } from "vitest";
import { num, pct, sign, dailyNews, api } from "./lib";
describe("Research presentation", () => {
  it("does not present null as zero", () => expect(num(null)).toBe("—"));
  it("signals undefined ratios", () => expect(pct(null)).toBe("—"));
  it("keeps exact decimal precision", () =>
    expect(num(1200.002, 3)).toBe("1,200.002"));
  it("converts fractions to signed percentages", () =>
    expect(pct(0.0125, true)).toBe("+1.25%"));
  it("preserves negative signs", () => expect(pct(-0.02, true)).toBe("-2.00%"));
  it("colors by sign", () =>
    expect([1, 0, -1].map(sign)).toEqual(["up", "", "down"]));
  it("sorts headlines and counts each label", () => {
    expect(
      dailyNews([
        { label: "negative", date: "2025-11-02" },
        { label: "positive", date: "2025-11-01" },
        { label: "neutral", date: "2025-11-01" },
      ]),
    ).toEqual([
      { date: "2025-11-01", positive: 1, negative: 0, neutral: 1 },
      { date: "2025-11-02", positive: 0, negative: 1, neutral: 0 },
    ]);
  });
  it("leaves missing headlines empty", () => expect(dailyNews([])).toEqual([]));
});
describe("API contract", () => {
  afterEach(() => vi.unstubAllGlobals());
  it("passes server validation messages to the UI", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(
        async () =>
          new Response(JSON.stringify({ detail: "No matches" }), {
            status: 422,
          }),
      ),
    );
    await expect(api("ask", {})).rejects.toThrow("No matches");
  });
  it("reads successful server responses", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(JSON.stringify({ id: 3 }))),
    );
    expect(await api("items/3")).toEqual({ id: 3 });
  });
});
