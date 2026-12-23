# Architecture and analytical methods

## Data flow

React renders a single-page dashboard. The production build and the REST endpoints share the same FastAPI server. The development server uses a Vite proxy. SQLAlchemy maintains a local SQLite collection of numbered snapshots, including the original data window, analysis results and report content. Saved results can be reopened after a restart. Deleting a source leaves any saved derivative report or answer in place.

| Module | Responsibility |
| --- | --- |
| backend/main.py | Validation, local API, uploads, persistence, run relationships and exports |
| backend/data.py | Yahoo Finance, CSV normalization, timestamps, caching, FinBERT and rule-based sentiment |
| backend/analytics.py | Indicators, forecasts, backtesting, portfolio statistics and outliers |
| backend/research.py | Text parsing, retrieval, document metadata, citation references and model selection |
| backend/reports.py | Source-backed descriptions, TextRank highlights and PDF or CSV rendering |
| frontend/src | React screens, API client, visualizations, responsive styling and browser state |
| samples/generate.py | Deterministic generation of the three synthetic price series |

Synchronous analytics run in the server's worker thread pool. Document parsing is also offloaded. Requests wait for their results and the dashboard shows progress. There is no external job queue. The optional NLP models load once per process, with a lock limiting concurrent access. Saved text chunks persist in SQLite. Dense indexes are rebuilt on demand and cached in memory.

## Price and news sources

Yahoo Finance via yfinance supplies daily adjusted OHLC prices and volume. Custom date ranges include both endpoints if sessions are available. Incomplete bars are excluded. A custom range is limited to about ten years. Price and news caches use five- and ten-minute time buckets respectively. Provider failures are retried once and then shown to the user. Provider timestamps and market sessions may differ. The last daily bar can still be in progress. CSV imports require one positive price bar per date, no duplicates, and nonnegative volume.

The sentiment classifier operates on up to ten recent headlines. The date chart groups only the retrieved sample. Keyword rules use a small word list and simple negation. They do not produce confidence scores. Optional ProsusAI/finbert scores are classifier outputs, not estimates of future returns. Inspect the linked articles to validate ticker relevance and context.

## Calculations

- Simple returns equal the ratio of successive closes minus one. Volatility uses sample standard deviation times the square root of 252 or 365. Drawdown measures decline from the highest previous value, including the initial value.
- Indicators use 20-session moving averages, population standard deviation bands at two standard deviations, 14-session exponentially smoothed RSI and MACD spans of 12, 26 and 9. Initial values depend on the start of the window.
- Each forecast origin refits ARIMA(1,1,0) on price levels and two tree models on 10 lagged simple returns. Trees estimate the next return, converted to a price. The last-close baseline predicts no change. Model comparisons use 5–40 expanding-window observations. Direction scores require the exact sign, including zero. MAE and RMSE are in price units. MAPE is shown as a percentage. A failed ARIMA fit is excluded and labeled. The final estimate is one session ahead. Selecting a winner on these same test dates can overstate its future performance.
- The backtest holds the asset when the fast SMA exceeds the slow SMA, otherwise cash earns zero. A signal from the preceding session is executed at the next close. The new position first earns the following close-to-close return. Proportional fees are deducted on each switch and on final liquidation. Buy-and-hold is charged entry and exit fees over the same tradable window. Taxes, market impact and slippage beyond the specified fee are omitted.
- The portfolio aligns on the intersection of all dates, including the benchmark, then rebalances daily to positive weights totaling 100%. No FX conversion or trading costs are applied. The Sharpe ratio divides annualized arithmetic excess return by annualized volatility. Beta divides sample covariance with benchmark returns by benchmark variance. Undefined ratios are blank. The risk-free rate is user specified.
- One-day historical VaR takes the higher observed 95th percentile of losses. Expected shortfall averages losses at or above this threshold. Effective holdings equal one divided by the sum of squared weights. Stress returns use the worst rolling 20-session performance. These estimates can be unstable on short samples.
- Isolation Forest analyzes the full loaded sample of daily changes, log volume and normalized intraday range. Negative decision scores are flagged. Absolute Z-scores use only the preceding 20 observations and skip zero standard deviation. Multiple flags or a forest score below −0.12 receive high review priority. These retrospective flags do not establish fraud.

## Document evidence and reports

For searchable PDF, DOCX and TXT files the app stores text, passages, references and rule-selected financial lines. PDF citations use physical page numbers. DOCX and TXT use passage numbers. Text extraction can lose layout and context. There is no OCR or audited financial-statement parser.

The default search ranks word and bigram TF-IDF vectors by cosine similarity. Optional all-MiniLM-L6-v2 embeddings are normalized and searched with FAISS inner products. A query retrieves up to six passages and shows up to three. Thresholds are heuristics. Relevance does not guarantee that a passage answers the question. Read the cited text.

The assistant uses extractive retrieval-augmented answers. With an optional language model, the model returns evidence IDs. The server validates the IDs and renders the original text. No tool execution is exposed to model output. Saved questions are independent and do not automatically include the full chat history.

Research briefs combine computed statements and linked run IDs. TextRank iterates a sentence-similarity graph and prioritizes distinct analysis types for the highlights. Optional Ollama or OpenAI can select highlights. Document excerpts are explicitly chosen separately. Only analyses that have already been run for the selected snapshot are included.

## Implementation references

- [yfinance history parameters](https://ranaroussi.github.io/yfinance/reference/yfinance.price_history.html)
- [Time-ordered validation](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html)
- [FinBERT model card](https://huggingface.co/ProsusAI/finbert)
- [MiniLM model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)
