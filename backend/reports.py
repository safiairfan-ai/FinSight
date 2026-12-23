"""Build a source-linked brief from saved results and render portable exports."""

import csv
import io
import re
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


def describe(kind, d):
    if kind == "market":
        x = d["metrics"]
        return [
            f"{d['symbol']} closing price was {x['price']:,.4f} {d['currency']} on {d['end']}. Daily return {x['daily']:+.2%}. Volume {d['rows'][-1]['volume']:,.0f}.",
            f"Period return {x['net']:+.2%} from {d['start']} to {d['end']}. Range {x['low']:,.4f} to {x['high']:,.4f}.",
            f"Risk over this period included annualized volatility of {x['volatility']:.2%} ({d['annual']} sessions) and maximum drawdown of {x['drawdown']:.2%}.",
        ] + [
            f"Latest {label} was {d['rows'][-1][field]:.3f}."
            for field, label in [
                ("rsi", "RSI (14)"),
                ("macd", "MACD (12/26)"),
                ("sma", "SMA (20)"),
                ("ema", "EMA (20)"),
            ]
            if d["rows"][-1][field] is not None
        ]
    if kind == "sentiment":
        c = d["counts"]
        return [
            f"News sentiment for {d['symbol']} using {d['engine']} across {len(d['rows'])} headlines fetched {d['asof']}. {c['positive']} positive, {c['neutral']} neutral and {c['negative']} negative. The sample may cover different dates than the price window."
        ]
    if kind == "forecast":
        best = d["scores"][0]
        return (
            [
                f"Lowest walk-forward RMSE across {len(d['rows'])} one-step forecasts came from {best['model']}."
            ]
            + [
                f"{s['model']} forecast for next session {s['next']:.4f}, RMSE {s['rmse']:.4f}, MAE {s['mae']:.4f}, MAPE {s['mape']:.2%}."
                for s in d["scores"]
            ]
            + [f"{n} excluded due to a failed fit." for n in d["skipped"]]
        )
    if kind == "backtest":
        return [
            f"Moving-average crossover ({d['fast']}/{d['slow']}) returned {d['net']:+.2%} versus {d['buyHold']:+.2%} for buy and hold. {d['trades']} one-way trades at {d['cost']} bps per side. Signals executed at the following close."
        ]
    if kind == "anomaly":
        return [
            f"Isolation Forest and rolling 20-session Z-scores (threshold {d['threshold']}) flagged {len(d['events'])} observations for review."
        ] + [
            f"{a['date']} moved {a['change']:+.2%}. {a['reason']}."
            for a in d["events"][:3]
        ]
    if kind == "portfolio":
        return [
            f"{d['name']} portfolio ({', '.join(f'{s} {w:.1%}' for s, w in zip(d['symbols'], d['weights']))}) returned {d['net']:+.2%} between {d['rows'][0]['date']} and {d['rows'][-1]['date']}.",
            f"Daily rebalancing, no costs. Annualized volatility {d['volatility']:.2%}, maximum drawdown {d['drawdown']:.2%}, one-day historical 95% VaR {d['var']:.2%}, tail mean loss {d['cvar']:.2%}.",
        ]
    return []


def evidence(entries):
    passages = []
    for e in entries:
        ref = f"{e.name} · {e.created} · #{e.id}"
        if e.kind == "market":
            ref += f" · {e.data['source']} · {e.data['asof']}"
        passages.extend(
            dict(text=t, ref=ref) for t in describe(e.kind, {**e.data, "name": e.name})
        )
        if e.kind == "sentiment":
            passages.extend(
                dict(
                    text=r["title"],
                    ref=f"{r['publisher']} · {r['date']}",
                    link=r["link"],
                )
                for r in e.data["rows"]
            )
    return passages


def highlights(entries, provider):
    """Rank derived sentences by graph centrality and select distinct findings."""
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer

    from .research import generate

    candidates = []
    for e in entries:
        for line in describe(e.kind, {**e.data, "name": e.name}):
            if not line.startswith("Latest "):
                candidates.append({"text": line, "ref": f"Run #{e.id}"})
    x = TfidfVectorizer(stop_words="english").fit_transform(
        [c["text"] for c in candidates]
    )
    graph = (x @ x.T).toarray()
    np.fill_diagonal(graph, 0)
    n = len(candidates)
    graph[graph.sum(axis=1) == 0] = 1 / n
    graph /= graph.sum(axis=1, keepdims=True)
    ranks = np.full(n, 1 / n)
    for _ in range(35):
        ranks = 0.15 / n + 0.85 * (graph.T @ ranks)
    ranked = [candidates[i] for i in np.argsort(-ranks, kind="stable")]
    if provider != "local":
        chosen, _ = generate(
            "Select the most important findings about market performance, model evaluation and risk.",
            ranked,
            provider,
        )
        if not chosen:
            raise ValueError("No highlights selected. Retry with local TextRank.")
    else:
        chosen = []
        for row in ranked:
            if row["ref"] not in {c["ref"] for c in chosen}:
                chosen.append(row)
        chosen = (chosen + [row for row in ranked if row not in chosen])[:3]
    return dict(
        heading="Key findings · " + ("TextRank" if provider == "local" else provider),
        lines=[f"{c['text']} [{c['ref']}]" for c in chosen],
    )


def report(entries, doc=None, provider="local"):
    sections = [highlights(entries, provider)]
    for e in entries:
        body = describe(e.kind, {**e.data, "name": e.name})
        if e.kind == "market":
            body.append(f"Source {e.data['source']} · retrieved {e.data['asof']}.")
        if e.kind == "sentiment":
            body.extend(
                f"{r['date']} · {r['publisher']} · {r['title']} {r['link'] or ''}"
                for r in e.data["rows"]
            )
        if e.kind == "portfolio":
            body.extend(e.data["sources"])
        sections.append(
            dict(heading=e.name, lines=body + [f"Run #{e.id} · {e.created}"])
        )
    if doc:
        sections.append(
            dict(
                heading="Document excerpts",
                lines=[f"{x['text']} ({x['ref']})" for x in doc.data["summary"]],
            )
        )
    sections.append(
        dict(
            heading="Method and limitations",
            lines=[
                "Daily close-to-close returns. Forecasts use an expanding training window. Anomalies are retrospective flags, not evidence of fraud. Headlines are a small provider sample.",
                "Only listed runs are included. Data may be delayed or incomplete. Historical results do not guarantee future returns. Educational research only.",
            ],
        )
    )
    return sections


def pdf(item):
    out = io.BytesIO()
    styles = getSampleStyleSheet()
    styles["Heading2"].textColor = HexColor("#087360")
    styles["Heading2"].keepWithNext = True
    styles["BodyText"].leading = 15

    def text(s):
        return escape(
            s.replace("₹", "INR ")
            .replace("σ", " SD")
            .encode("cp1252", "replace")
            .decode("cp1252")
        )

    flow = [
        Paragraph("FinSight AI   /   RESEARCH", styles["Heading2"]),
        Paragraph(text(item.name), styles["Title"]),
        Paragraph(item.created, styles["Normal"]),
    ]
    for group in item.data["sections"]:
        flow.append(Paragraph(text(group["heading"]), styles["Heading2"]))
        flow.extend(
            Paragraph(text(line), styles["BodyText"]) for line in group["lines"]
        )
        flow.append(Spacer(1, 10))
    SimpleDocTemplate(out, pagesize=A4, title=item.name).build(flow)
    return out.getvalue()


def export(item):
    rows = item.data.get("rows") or [
        dict(section=s["heading"], detail=t)
        for s in item.data["sections"]
        for t in s["lines"]
    ]

    def clean(x):
        return "'" + x if isinstance(x, str) and re.match(r"^\s*[+=@-]", x) else x

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow([clean(k) for k in rows[0]])
    for row in rows:
        writer.writerow([clean(row.get(k)) for k in rows[0]])
    return "\ufeff" + out.getvalue()
