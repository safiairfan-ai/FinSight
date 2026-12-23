"""Reproduce the fictional market series used by the offline walkthrough."""

import csv
import datetime
import random
from pathlib import Path

rng = random.Random(71)
dates = [datetime.date(2025, 1, 1) + datetime.timedelta(days=x) for x in range(365)]
dates = [x for x in dates if x.weekday() < 5]
common = [rng.gauss(0, 0.009) for _ in dates]
for symbol, price in [("ALFA", 110), ("BETA", 70), ("FUND", 200)]:
    with (Path(__file__).parent / (symbol + ".csv")).open("w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(("date", "open", "high", "low", "close", "volume"))
        for i, d in enumerate(dates):
            o = price * (1 + rng.gauss(0, 0.003))
            shock = i == 189 and symbol == "ALFA"
            price = o * (1 + common[i] + rng.gauss(0.0006, 0.011) + 0.113 * shock)
            writer.writerow(
                (
                    d,
                    *[
                        round(x, 4)
                        for x in (
                            o,
                            max(o, price) * 1.006,
                            min(o, price) * 0.994,
                            price,
                        )
                    ],
                    rng.randint(120000, 350000) * (6 if shock else 1),
                )
            )
