"""Daily bars are sorted oldest first. Returns and risk use fractions, never percent units."""

import json
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestRegressor
from statsmodels.tools.sm_exceptions import ConvergenceWarning
from statsmodels.tsa.arima.model import ARIMA
from xgboost import XGBRegressor


def records(frame):
    return json.loads(frame.to_json(orient="records", double_precision=12))


def indicators(df):
    df = df.copy()
    p = df.close
    df["change"] = p.pct_change()
    df["sma"] = p.rolling(20).mean()
    df["ema"] = p.ewm(span=20, adjust=False, min_periods=20).mean()
    dev = p.rolling(20).std(ddof=0)
    df["upper"], df["lower"] = df.sma + 2 * dev, df.sma - 2 * dev
    up = p.diff().clip(lower=0).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    down = (
        -p.diff().clip(upper=0).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    )
    df["rsi"] = (100 * up / (up + down)).mask((up + down) == 0, 50)
    df["macd"] = (
        p.ewm(span=12, adjust=False).mean() - p.ewm(span=26, adjust=False).mean()
    )
    df["signal"] = df.macd.ewm(span=9, adjust=False).mean()
    return df


def drawdown(values):
    return float((values / np.maximum.accumulate(values) - 1).min())


def market_metrics(df, annual):
    close = df.close
    return dict(
        price=float(close.iloc[-1]),
        daily=float(close.iloc[-1] / close.iloc[-2] - 1),
        net=float(close.iloc[-1] / close.iloc[0] - 1),
        volatility=float(close.pct_change().std() * np.sqrt(annual)),
        drawdown=drawdown(close.to_numpy()),
        high=float(df.high.max()),
        low=float(df.low.min()),
    )


def one_step(prices):
    """Train only on returns ending at or before the forecast origin."""
    ret = np.diff(prices) / prices[:-1]
    windows = np.lib.stride_tricks.sliding_window_view(ret, 11)
    x, y = windows[:, :10], windows[:, 10]
    pred = {"Last close": float(prices[-1])}
    for name, model in [
        (
            "Random Forest",
            RandomForestRegressor(
                n_estimators=45,
                max_depth=5,
                min_samples_leaf=3,
                random_state=17,
                n_jobs=1,
            ),
        ),
        (
            "XGBoost",
            XGBRegressor(
                n_estimators=40,
                max_depth=3,
                learning_rate=0.08,
                reg_lambda=1,
                random_state=17,
                n_jobs=1,
            ),
        ),
    ]:
        model.fit(x, y)
        pred[name] = float(prices[-1] * (1 + model.predict(ret[None, -10:])[0]))
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        try:
            fit = ARIMA(prices, order=(1, 1, 0), trend="n").fit()
            value = float(fit.forecast(1)[0])
        except (ConvergenceWarning, np.linalg.LinAlgError, ValueError):
            value = None
    pred["ARIMA"] = value
    return pred


def forecast(df, steps):
    if len(df) < steps + 60:
        raise ValueError(
            f"Use at least {steps + 60} sessions for this evaluation window."
        )
    p = df.close.to_numpy(dtype=float)
    if np.std(p[:-steps]) < 1e-10:
        raise ValueError("Prices must vary in the training window.")
    rows = [
        dict(date=df.date.iloc[i], actual=float(p[i]), **one_step(p[:i]))
        for i in range(len(p) - steps, len(p))
    ]
    future = one_step(p)
    results = []
    skipped = []
    actual = p[-steps:]
    previous = p[-steps - 1 : -1]
    for model, value in future.items():
        estimates = np.array([r[model] for r in rows], dtype=float)
        if value is None or not np.isfinite(value) or not np.isfinite(estimates).all():
            skipped.append(model)
            for r in rows:
                r.pop(model)
            continue
        err = estimates - actual
        results.append(
            dict(
                model=model,
                mae=float(abs(err).mean()),
                rmse=float(np.sqrt(np.mean(err**2))),
                mape=float(np.mean(abs(err) / actual)),
                direction=float(
                    np.mean(np.sign(estimates - previous) == np.sign(actual - previous))
                ),
                next=value,
            )
        )
    return dict(
        scores=sorted(results, key=lambda m: m["rmse"]),
        rows=rows,
        skipped=skipped,
        training=len(p) - steps,
    )


def backtest(df, fast, slow, cost):
    if not fast < slow < len(df) - 2:
        raise ValueError(
            "Choose a fast window below the slow window and leave at least three more sessions."
        )
    p = df.close
    cross = (p.rolling(fast).mean() > p.rolling(slow).mean()).astype(float)
    # Signal at t-1 is traded at close t. The position earns returns starting t+1.
    held = cross.shift(1, fill_value=0)
    held.iloc[-1] = 0
    turns = held.diff().abs().fillna(0)
    fee = cost / 10000
    wealth = (
        (1 + held.shift(1, fill_value=0) * p.pct_change().fillna(0)) * (1 - fee * turns)
    ).cumprod()
    hold = p.iloc[slow:] / p.iloc[slow] * (1 - fee)
    hold.iloc[-1] *= 1 - fee
    out = (
        pd.DataFrame(
            dict(
                date=df.date, strategy=wealth * 100, benchmark=hold * 100, position=held
            )
        )
        .iloc[slow - 1 :]
        .copy()
    )
    out.iloc[0, out.columns.get_loc("benchmark")] = 100
    return dict(
        rows=records(out),
        net=float(wealth.iloc[-1] - 1),
        buyHold=float(hold.iloc[-1] - 1),
        drawdown=drawdown(wealth.to_numpy()),
        trades=int(turns.sum()),
        cost=cost,
        fast=fast,
        slow=slow,
    )


def anomalies(df, threshold):
    if len(df) < 40:
        raise ValueError("Anomaly detection requires 40 or more sessions.")
    daily = df.close.pct_change()
    volume = np.log1p(df.volume)
    spread = (df.high - df.low) / df.close
    features = pd.DataFrame(dict(change=daily, log_volume=volume, spread=spread)).iloc[
        1:
    ]
    scores = (
        IsolationForest(
            n_estimators=120, contamination="auto", random_state=17, n_jobs=1
        )
        .fit(features)
        .decision_function(features)
    )
    history = features.shift(1).rolling(20)
    deviations = features - history.mean()
    z = deviations / history.std().replace(0, np.nan)
    rows = df[["date", "close", "volume"]].iloc[1:].copy()
    rows["change"] = daily
    rows["flag"] = np.nan
    events = []
    for j, score in enumerate(scores):
        reasons = []
        if score < 0:
            reasons.append("Isolation Forest")
        vals = z.iloc[j]
        for field, label in zip(features, ["Return", "Log volume", "Intraday range"]):
            v = vals[field]
            if abs(v) >= threshold:
                reasons.append(f"{label} {v:+.2f}σ")
        if reasons:
            rows.loc[rows.index[j], "flag"] = float(rows.iloc[j].close)
            events.append(
                dict(
                    date=rows.date.iloc[j],
                    reason=" · ".join(reasons),
                    score=float(score),
                    change=float(daily.iloc[j + 1]),
                    severity="High" if len(reasons) > 1 or score < -0.12 else "Review",
                )
            )
    return dict(rows=records(rows), events=events[::-1], threshold=threshold)


def portfolio(markets, weights, benchmark, annual, rate):
    """Constant-weight, daily rebalanced common-date analysis. No FX conversion."""

    def series(m):
        return pd.Series({r["date"]: r["close"] for r in m["rows"]})

    data = pd.concat(
        [series(m) for m in [*markets, benchmark]], axis=1, join="inner"
    ).sort_index()
    if len(data) < 31:
        raise ValueError("Select series with at least 31 overlapping dates.")
    returns = data.pct_change().iloc[1:]
    r = returns.iloc[:, :-1]
    b = returns.iloc[:, -1]
    port = r.dot(np.asarray(weights))
    wealth = np.r_[1, (1 + port).cumprod()]
    base = np.r_[1, (1 + b).cumprod()]
    vol = port.std()
    var = float((-port).quantile(0.95, interpolation="higher"))
    cvar = float((-port)[-port >= var].mean())
    rolling = pd.Series(wealth, index=data.index).pct_change(20)
    worst = rolling.idxmin()
    corr = r.corr()
    symbols = [m["symbol"] for m in markets]
    corr.columns = symbols
    return dict(
        symbols=symbols,
        weights=weights,
        benchmark=benchmark["symbol"],
        annual=annual,
        rate=rate,
        net=float(wealth[-1] - 1),
        volatility=float(vol * np.sqrt(annual)),
        sharpe=float((port.mean() * annual - rate) / (vol * np.sqrt(annual)))
        if vol > 1e-12
        else None,
        beta=float(port.cov(b) / b.var()) if b.var() > 1e-18 else None,
        var=var,
        cvar=cvar,
        drawdown=drawdown(wealth),
        effective=float(1 / np.sum(np.square(weights))),
        stress=dict(
            start=data.index[data.index.get_loc(worst) - 20],
            end=worst,
            net=float(rolling.min()),
        ),
        correlation=records(corr),
        rows=records(
            pd.DataFrame(
                dict(date=data.index, portfolio=wealth * 100, benchmark=base * 100)
            )
        ),
    )
