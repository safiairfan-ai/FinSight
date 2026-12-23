"""Normalize Yahoo Finance responses and explicitly selected local datasets."""

import io
import re
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from threading import Lock
from time import monotonic, sleep
from typing import Literal
from urllib.parse import urlparse

import numpy as np
import pandas as pd
import yfinance as yf
from pydantic import BaseModel, Field, model_validator

from .analytics import indicators, market_metrics, records

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ("ALFA", "BETA", "FUND")
SYMBOL = r"^[A-Z0-9^][A-Z0-9.\-=^]{0,19}$"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class RequestMarket(BaseModel):
    symbol: str = Field(pattern=SYMBOL)
    period: Literal["1mo", "3mo", "6mo", "1y", "2y", "5y", "custom"] = "1y"
    start: date | None = None
    end: date | None = None

    @model_validator(mode="after")
    def dates(self):
        if self.period == "custom" and (
            not self.start
            or not self.end
            or self.start >= self.end
            or (self.end - self.start).days > 3660
            or self.end > date.today() + timedelta(days=1)
        ):
            raise ValueError("Use a valid range of up to ten years ending by today.")
        return self


def normalize(frame):
    df = frame.copy()
    df.columns = [str(x).strip().lower() for x in df.columns]
    fields = ["open", "high", "low", "close", "volume"]
    if not set(fields + ["date"]).issubset(df) or len(df) > 6000:
        raise ValueError(
            "Use up to 6,000 rows with date, open, high, low, close and volume."
        )
    df = df[["date"] + fields].copy()
    df["date"] = pd.to_datetime(
        df.date, errors="coerce", format="%Y-%m-%d"
    ).dt.strftime("%Y-%m-%d")
    for k in fields:
        df[k] = pd.to_numeric(df[k], errors="coerce")
    if (
        df.isna().any().any()
        or df.date.duplicated().any()
        or not np.isfinite(df[fields]).all().all()
    ):
        raise ValueError(
            "Check missing values, duplicate dates, numeric fields and YYYY-MM-DD dates."
        )
    if (
        len(df) < 3
        or (df.volume < 0).any()
        or (df.low <= 0).any()
        or (df.high < df[["open", "close"]].max(axis=1) - 1e-5).any()
        or (df.low > df[["open", "close"]].min(axis=1) + 1e-5).any()
    ):
        raise ValueError(
            "Provide at least 3 valid bars. Prices must be positive, with open and close inside the high-low range."
        )
    return df.sort_values("date").reset_index(drop=True)


def snapshot(symbol, frame, source, currency, mode, annual=252, dropped=0):
    df = normalize(frame)
    return dict(
        symbol=symbol,
        source=source,
        mode=mode,
        currency=currency,
        annual=annual,
        dropped=dropped,
        asof=now(),
        start=df.date.iloc[0],
        end=df.date.iloc[-1],
        metrics=market_metrics(df, annual),
        rows=records(indicators(df)),
    )


def from_csv(symbol, raw, currency, annual, test=False):
    try:
        frame = pd.read_csv(io.BytesIO(raw), encoding="utf-8-sig", nrows=6001)
    except Exception as e:
        raise ValueError(
            "Cannot parse CSV. Use UTF-8 and comma-separated values."
        ) from e
    return snapshot(
        symbol,
        frame,
        "Synthetic · offline test" if test else "User CSV",
        currency,
        "sample" if test else "csv",
        annual,
    )


def sample(symbol):
    if symbol not in SAMPLES:
        raise ValueError("Unknown test symbol.")
    return from_csv(
        symbol, (ROOT / "samples" / f"{symbol}.csv").read_bytes(), "USD", 252, True
    )


def retry(fn, message):
    for attempt in range(2):
        try:
            return fn()
        except Exception as e:
            if attempt:
                raise ValueError(message) from e
            sleep(0.45)


@lru_cache(maxsize=30)
def _market(symbol, period, start, end, bucket):
    def fetch():
        t = yf.Ticker(symbol)
        params = (
            dict(start=start.isoformat(), end=(end + timedelta(days=1)).isoformat())
            if period == "custom"
            else dict(period=period)
        )
        bars = t.history(
            **params, interval="1d", auto_adjust=True, actions=False, timeout=9
        )
        if bars.empty:
            raise ValueError("No price data")
        clean = bars.dropna(subset=["Open", "High", "Low", "Close", "Volume"]).copy()
        clean["date"] = clean.index.strftime("%Y-%m-%d")
        meta = t.history_metadata or {}
        return snapshot(
            symbol,
            clean,
            "Yahoo Finance · adjusted daily",
            meta.get("currency") or "N/A",
            "yahoo",
            365 if meta.get("instrumentType") == "CRYPTOCURRENCY" else 252,
            len(bars) - len(clean),
        )

    return retry(
        fetch,
        "No usable Yahoo Finance prices. Check the ticker and dates, retry later, import CSV or load the offline test.",
    )


def market(q):
    return _market(q.symbol, q.period, q.start, q.end, int(monotonic() / 300))


@lru_cache(maxsize=30)
def _headlines(symbol, bucket):
    def fetch():
        articles = []
        for item in yf.Ticker(symbol).get_news(count=10):
            c = item.get("content", item)
            link = (c.get("canonicalUrl") or {}).get("url") or c.get("link", "")
            title = c.get("title")
            if not title or not link or urlparse(link).scheme not in ("http", "https"):
                continue
            articles.append(
                dict(
                    title=title,
                    link=link,
                    date=(c.get("pubDate") or "")[:10] or "Undated",
                    publisher=(c.get("provider") or {}).get("displayName")
                    or "Yahoo Finance",
                )
            )
        if not articles:
            raise ValueError("No headlines")
        return articles, now()

    return retry(
        fetch, "News unavailable for this ticker. Try another symbol or retry later."
    )


positive = set(
    "gain gains surge surges rises rise rising beats beat upgrades upgrade profit profits record strong growth jumps jump rally rallies higher grows grew increase increased improves improved outperform raises expands rebound".split()
)
negative = set(
    "loss losses decline declines falls fall fell cuts weak downgrade downgrades misses miss lower slump slumps drops drop dropped risks lawsuit warning layoffs slows decreased plunges plunge fraud recession".split()
)


def classify(title):
    words = re.findall("[a-z]+", title.lower())
    score = sum(
        (int(w in positive) - int(w in negative))
        * (-1 if i and words[i - 1] in ("no", "not", "never") else 1)
        for i, w in enumerate(words)
    )
    return dict(
        label="positive" if score > 0 else "negative" if score < 0 else "neutral",
        confidence=None,
    )


model_lock = Lock()


@lru_cache(maxsize=1)
def finbert():
    from transformers import pipeline

    return pipeline("text-classification", model="ProsusAI/finbert", device=-1)


def sentiment(m, engine):
    if m["mode"] == "sample":
        articles = [
            dict(
                title=m["symbol"] + " " + title,
                date=f"2025-12-{29 - i}",
                publisher="Fictional test",
                link=None,
            )
            for i, title in enumerate(
                [
                    "reports strong growth in renewals",
                    "announces annual meeting date",
                    "cuts outlook as costs rise",
                    "misses target amid weak sales",
                    "beats earnings expectations",
                ]
            )
        ]
        timestamp = now()
    else:
        articles, timestamp = _headlines(m["symbol"], int(monotonic() / 600))
    if engine == "FinBERT":
        try:
            with model_lock:
                results = finbert()(
                    [a["title"] for a in articles], truncation=True, max_length=256
                )
            labels = [
                dict(label=a["label"].lower(), confidence=float(a["score"]))
                for a in results
            ]
        except Exception as e:
            raise ValueError(
                "FinBERT unavailable. Install the optional AI packages and connect for the first download or select Lexicon."
            ) from e
    else:
        labels = [classify(a["title"]) for a in articles]
    rows = [{**a, **v} for a, v in zip(articles, labels)]
    counts = Counter(a["label"] for a in rows)
    return dict(
        rows=rows,
        engine=engine,
        asof=timestamp,
        counts={k: counts[k] for k in ("positive", "neutral", "negative")},
    )
