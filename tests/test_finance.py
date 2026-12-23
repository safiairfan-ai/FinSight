import numpy as np
import pandas as pd
import pytest

from backend import analytics as a
from backend import data as d


@pytest.fixture
def frame():
    return pd.DataFrame(d.sample("ALFA")["rows"])


def test_drawdown():
    assert a.drawdown(np.array([100, 120, 90, 110])) == pytest.approx(-0.25)


def test_monotone():
    y = a.indicators(pd.DataFrame({"close": range(1, 31)}))
    assert y.sma[19] == 10.5 and y.rsi[29] == 100 and pd.isna(y.ema[10])


def test_flat_prices():
    y = a.indicators(pd.DataFrame({"close": [7.0] * 80}))
    assert y.rsi.iloc[-1] == 50 and y.macd.iloc[-1] == 0
    with pytest.raises(ValueError):
        a.forecast(y, 5)


def test_forecast_models(frame):
    result = a.forecast(frame, 5)
    assert {s["model"] for s in result["scores"]} == {
        "XGBoost",
        "ARIMA",
        "Random Forest",
        "Last close",
    }
    assert result["rows"][0]["Last close"] == pytest.approx(frame.close.iloc[-6])
    scores = result["scores"]
    assert scores[0]["rmse"] <= scores[-1]["rmse"]
    base = next(s for s in scores if s["model"] == "Last close")
    assert base["mae"] == pytest.approx(frame.close.diff().abs().tail(5).mean())


def test_no_lookahead(frame, monkeypatch):
    calls = []

    def spy(arr):
        calls.append(arr.copy())
        return {"Last close": float(arr[-1])}

    monkeypatch.setattr(a, "one_step", spy)
    a.forecast(frame, 7)
    assert len(calls) == 8
    for cut, arr in enumerate(calls, start=len(frame) - 7):
        np.testing.assert_array_equal(arr, frame.close.iloc[:cut])


def test_first_prediction_unchanged_by_future(frame):
    before = a.forecast(frame, 5)
    frame.loc[frame.index[-5:], "close"] *= 1.12
    after = a.forecast(frame, 5)
    for model in ["ARIMA", "Random Forest", "Last close", "XGBoost"]:
        assert before["rows"][0][model] == pytest.approx(after["rows"][0][model])


def test_not_enough_data(frame):
    with pytest.raises(ValueError):
        a.forecast(frame.iloc[:60], 10)


def test_fee_and_execution():
    df = pd.DataFrame({"date": range(10), "close": np.arange(1.0, 11.0)})
    result = a.backtest(df, 2, 3, 100)
    assert result["trades"] == 2
    assert result["net"] == pytest.approx((10 / 4) * 0.99**2 - 1)
    assert result["net"] == pytest.approx(result["buyHold"])
    assert result["rows"][0]["position"] == 0 and result["rows"][1]["position"] == 1


def test_window_error(frame):
    with pytest.raises(ValueError):
        a.backtest(frame, 10, 5, 1)


def test_anomaly(frame):
    result = a.anomalies(frame, 3)
    event = next(e for e in result["events"] if e["date"] == frame.date[189])
    assert "Return" in event["reason"] and event["score"] < 0


def test_known_portfolio():
    m = d.sample("ALFA")
    r = a.portfolio([m], [1], m, 252, 0)
    assert r["beta"] == pytest.approx(1.0)
    assert r["net"] == pytest.approx(m["metrics"]["net"])
    assert r["cvar"] >= r["var"]
    assert r["drawdown"] == pytest.approx(m["metrics"]["drawdown"])
    assert r["volatility"] == pytest.approx(m["metrics"]["volatility"])


def test_fixed_portfolio():
    m = d.sample("ALFA")
    for r in m["rows"]:
        r["close"] = 3
    r = a.portfolio([m], [1], m, 252, 0)
    assert r["beta"] is None and r["sharpe"] is None
    assert r["var"] == r["cvar"] == 0


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Profit rises", "positive"),
        ("Shares fall", "negative"),
        ("New meeting date", "neutral"),
        ("not strong", "negative"),
    ],
)
def test_sentiment(text, expected):
    result = d.classify(text)
    assert result["label"] == expected and result["confidence"] is None


@pytest.mark.parametrize(
    "field,value",
    [("high", -1), ("volume", -4), ("close", np.inf), ("date", "bad date")],
)
def test_dirty_bars(frame, field, value):
    frame.loc[0, field] = value
    with pytest.raises(ValueError):
        d.normalize(frame)


def test_retry_failure(monkeypatch):
    monkeypatch.setattr(d, "sleep", lambda n: None)
    calls = []

    def fail():
        calls.append(1)
        raise OSError()

    with pytest.raises(ValueError, match="offline"):
        d.retry(fail, "offline")
    assert len(calls) == 2
