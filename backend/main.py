"""Single-user REST service. Run on loopback or behind a private authenticated gateway."""

import os
import re
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

import pandas as pd
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import JSON, Integer, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, defer, mapped_column
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import analytics, data, reports, research

ROOT = data.ROOT
load_dotenv(ROOT / ".env")
directory = Path(os.getenv("FINSIGHT_AI_HOME") or Path.home() / ".finsight-ai")
directory.mkdir(exist_ok=True, parents=True)
engine = create_engine(
    "sqlite:///" + (directory / "workspace.db").as_posix(),
    connect_args={"check_same_thread": False, "timeout": 15},
)


class Base(DeclarativeBase):
    pass


class Item(Base):
    __tablename__ = "items"
    __table_args__ = {"sqlite_autoincrement": True}
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(String, index=True)
    name: Mapped[str]
    created: Mapped[str]
    parent: Mapped[int | None] = mapped_column(index=True)
    data: Mapped[dict] = mapped_column(JSON)

    def brief(self):
        return dict(
            id=self.id,
            kind=self.kind,
            name=self.name,
            created=self.created,
            parent=self.parent,
        )

    def full(self):
        return {
            **self.brief(),
            **{k: v for k, v in self.data.items() if k not in ("chunks", "pages")},
        }


@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(
    title="FinSight AI Financial Intelligence",
    version="1.0",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
)
hosts = ["127.0.0.1", "localhost", "testserver"]
app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)


@app.middleware("http")
async def local_only(request, call_next):
    origin = request.headers.get("origin")
    if (
        request.method not in ("GET", "HEAD")
        and origin
        and (
            urlparse(origin).hostname not in hosts
            or urlparse(origin).netloc != request.headers.get("host")
        )
    ):
        return JSONResponse({"detail": "Use the app from its original address."}, 403)
    result = await call_next(request)
    result.headers["X-Content-Type-Options"] = "nosniff"
    result.headers["X-Frame-Options"] = "DENY"
    result.headers["Referrer-Policy"] = "no-referrer"
    result.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; object-src 'none'"
    )
    if request.url.path.startswith("/api/"):
        result.headers["Cache-Control"] = "no-store"
    return result


@app.exception_handler(ValueError)
async def invalid(_, e):
    return JSONResponse({"detail": str(e)[:350]}, 422)


@app.exception_handler(RequestValidationError)
async def bad_request(_, e):
    problem = e.errors()[0]
    return JSONResponse({"detail": f"{problem['loc'][-1]} — {problem['msg']}"}, 422)


def session():
    with Session(engine, expire_on_commit=False) as db:
        yield db


def get(db, id, kind=None):
    row = db.get(Item, id)
    if not row or kind and row.kind != kind:
        raise HTTPException(404, "That saved item is unavailable.")
    return row


def save(db, kind, name, content, parent=None):
    row = Item(kind=kind, name=name, data=content, created=data.now(), parent=parent)
    db.add(row)
    db.commit()
    return row.full()


def add_market(db, d):
    label = f"{d['symbol']} · {d['start']} – {d['end']} · {d['source']}"
    return save(db, "market", label, d)


@app.get("/api/status")
def status():
    return {
        "name": "FinSight AI",
        "openai": bool(os.getenv("OPENAI_API_KEY")),
        "ollama": os.getenv("OLLAMA_MODEL") or "llama3.2:3b",
    }


@app.get("/api/items")
def items(db: Session = Depends(session)):
    return [
        r.brief()
        for r in db.scalars(
            select(Item).options(defer(Item.data)).order_by(Item.id.desc())
        )
    ]


@app.get("/api/items/{id}")
def read(id: int, db: Session = Depends(session)):
    return get(db, id).full()


@app.delete("/api/items/{id}")
def remove(id: int, db: Session = Depends(session)):
    row = get(db, id)
    if row.kind == "document":
        research.semantic_index.cache_clear()
    db.delete(row)
    db.commit()
    return {"deleted": id}


@app.post("/api/market")
def load_market(q: data.RequestMarket, db: Session = Depends(session)):
    return add_market(db, data.market(q))


@app.post("/api/samples")
def samples(db: Session = Depends(session)):
    return [add_market(db, data.sample(s)) for s in reversed(data.SAMPLES)]


def filename(name):
    if not 1 <= len(name) <= 110 or re.search(r"[\\/\x00-\x1f]", name):
        raise ValueError("Use a plain filename of at most 110 characters.")
    return name


async def upload(request, limit):
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > limit:
            raise HTTPException(413, f"File exceeds {limit // 1000000} MB.")
        raw.extend(chunk)
    if not raw:
        raise ValueError("File is empty.")
    return bytes(raw)


@app.post("/api/csv")
async def csv(
    request: Request,
    symbol: str,
    currency: str,
    annual: Literal["252", "365"] = "252",
    db: Session = Depends(session),
):
    if not re.fullmatch(data.SYMBOL, symbol) or not re.fullmatch("[A-Z]{3}", currency):
        raise ValueError("Check ticker and three-letter currency.")
    raw = await upload(request, 2_000_000)
    return add_market(
        db, await run_in_threadpool(data.from_csv, symbol, raw, currency, int(annual))
    )


class Analysis(BaseModel):
    market: int
    kind: Literal["anomaly", "forecast", "backtest", "sentiment"]
    steps: int = Field(default=10, ge=5, le=40)
    fast: int = Field(default=10, ge=2, le=150)
    slow: int = Field(default=30, ge=3, le=300)
    cost: float = Field(default=10, ge=0, le=500)
    threshold: float = Field(default=3, ge=1, le=8)
    engine: Literal["Lexicon", "FinBERT"] = "Lexicon"


@app.post("/api/analyze")
def analyze(q: Analysis, db: Session = Depends(session)):
    m = get(db, q.market, "market").data
    df = pd.DataFrame(m["rows"])
    if q.kind == "forecast":
        result = analytics.forecast(df, q.steps)
    elif q.kind == "backtest":
        result = analytics.backtest(df, q.fast, q.slow, q.cost)
    elif q.kind == "anomaly":
        result = analytics.anomalies(df, q.threshold)
    else:
        result = data.sentiment(m, q.engine)
    result.update(
        symbol=m["symbol"],
        source=m["source"],
        end=m["end"],
        currency=m["currency"],
        mode=m["mode"],
    )
    return save(
        db,
        q.kind,
        f"{m['symbol']} · {q.kind.title()} · {m['source']}",
        result,
        q.market,
    )


class Basket(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    ids: list[int] = Field(min_length=1, max_length=10)
    weights: list[float]
    benchmark: int
    rate: float = Field(default=0, ge=0, le=50)


@app.post("/api/portfolio")
def portfolio(q: Basket, db: Session = Depends(session)):
    if (
        not q.name.strip()
        or len(q.weights) != len(q.ids)
        or not all(0 < x <= 100 for x in q.weights)
        or abs(sum(q.weights) - 100) > 1e-6
    ):
        raise ValueError("Provide a name and positive weights totaling 100%.")
    ms = [get(db, id, "market").data for id in [*q.ids, q.benchmark]]
    if len(set(m["symbol"] for m in ms[:-1])) < len(q.ids):
        raise ValueError("Use each asset only once.")
    if (
        len({(m["currency"], m["annual"], m["mode"] == "sample") for m in ms}) != 1
        or ms[0]["currency"] == "N/A"
    ):
        raise ValueError(
            "Choose the same currency and annualization for every asset. Keep test data separate."
        )
    result = analytics.portfolio(
        ms[:-1], [w / 100 for w in q.weights], ms[-1], ms[0]["annual"], q.rate / 100
    )
    result.update(
        ids=q.ids,
        benchmarkId=q.benchmark,
        mode=ms[0]["mode"],
        sources=[f"{m['symbol']} · {m['source']} · {m['asof']}" for m in ms],
    )
    return save(db, "portfolio", q.name.strip(), result)


@app.post("/api/documents")
async def add_document(name: str, request: Request, db: Session = Depends(session)):
    filename(name)
    raw = await upload(request, 8_000_000)
    pages = await run_in_threadpool(research.extract, name, raw)
    return save(
        db, "document", name, await run_in_threadpool(research.document, name, pages)
    )


@app.post("/api/reindex/{id}")
def reindex(id: int, db: Session = Depends(session)):
    doc = get(db, id, "document")
    doc.data = research.document(doc.name, doc.data["pages"])
    research.semantic_index.cache_clear()
    doc.created = data.now()
    db.commit()
    return doc.full()


def related(db, id):
    entries = [get(db, id, "market")]
    for kind in ("sentiment", "forecast", "backtest", "anomaly"):
        latest = db.scalar(
            select(Item)
            .where(Item.parent == id, Item.kind == kind)
            .order_by(Item.id.desc())
            .limit(1)
        )
        if latest:
            entries.append(latest)
    return entries


class Question(BaseModel):
    question: str = Field(min_length=2, max_length=500)
    market: int | None = None
    compare: int | None = None
    document: int | None = None
    semantic: bool = False
    provider: Literal["local", "openai", "ollama"] = "local"


@app.post("/api/ask")
def ask(q: Question, db: Session = Depends(session)):
    if not q.question.strip():
        raise ValueError("Enter a research question.")
    if q.document:
        doc = get(db, q.document, "document")
        evidence = doc.data["chunks"]
        label = doc.name
    elif q.market:
        entries = related(db, q.market)
        evidence = reports.evidence(entries)
        label = entries[0].name
        if q.compare:
            other = get(db, q.compare, "market")
            a, b = entries[0].data, other.data
            if (a["mode"] == "sample") != (b["mode"] == "sample"):
                raise ValueError("Keep test data separate.")
            joined = pd.concat(
                [pd.Series({r["date"]: r["close"] for r in m["rows"]}) for m in (a, b)],
                axis=1,
                join="inner",
            ).sort_index()
            if len(joined) < 2:
                raise ValueError("Choose two overlapping date ranges.")
            change = joined.iloc[-1] / joined.iloc[0] - 1
            label = f"{a['symbol']} vs {b['symbol']}"
            evidence = (
                [
                    dict(
                        text=f"Compare {label} from {joined.index[0]} to {joined.index[-1]}. Local currency returns were {change.iloc[0]:+.2%} and {change.iloc[1]:+.2%}, respectively.",
                        ref=f"{entries[0].name} · {a['asof']} / {other.name} · {b['asof']}",
                    )
                ]
                + evidence
                + reports.evidence([other])
            )
    else:
        raise ValueError("Select a document or price series.")
    matches = research.retrieve(q.question, evidence, q.semantic)
    if q.compare and not q.document:
        matches = [evidence[0]] + [x for x in matches if x != evidence[0]]
    if (
        q.document
        and re.search(r"\b(summary|summarize|overview)\b", q.question, re.I)
        and not matches
    ):
        matches = doc.data["summary"]
    answers, message = research.generate(q.question, matches, q.provider)
    return save(
        db,
        "chat",
        q.question,
        dict(
            question=q.question,
            scope=label,
            message=message,
            answers=answers,
            document=q.document,
        ),
        q.document or q.market,
    )


class Brief(BaseModel):
    provider: Literal["local", "ollama", "openai"] = "local"
    market: int
    portfolio: int | None = None
    document: int | None = None


@app.post("/api/report")
def brief(q: Brief, db: Session = Depends(session)):
    entries = related(db, q.market)
    m = entries[0].data
    if q.portfolio:
        port = get(db, q.portfolio, "portfolio")
        if q.market not in port.data["ids"]:
            raise ValueError("Choose a portfolio containing this exact series.")
        entries.append(port)
    doc = get(db, q.document, "document") if q.document else None
    return save(
        db,
        "report",
        f"{m['symbol']} research brief · {m['end']} · {m['source']}",
        dict(sections=reports.report(entries, doc, q.provider), mode=m["mode"]),
        q.market,
    )


@app.get("/api/export/{id}/{fmt}")
def export(id: int, fmt: Literal["pdf", "csv"], db: Session = Depends(session)):
    row = get(db, id)
    if fmt == "pdf" and row.kind == "report":
        body, mime = reports.pdf(row), "application/pdf"
    elif fmt == "csv" and ("rows" in row.data or row.kind == "report"):
        body, mime = reports.export(row), "text/csv"
    else:
        raise HTTPException(400, "That format is unavailable for this item.")
    return Response(
        body,
        media_type=mime,
        headers={
            "Content-Disposition": f'attachment; filename="finsight-ai-{row.kind}-{id}.{fmt}"'
        },
    )


dist = ROOT / "frontend" / "dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True))
