# REST API

Use the loopback origin printed by the launcher. The machine-readable schema is available at /openapi.json. The client uses JSON for all POST bodies except file uploads, which send the raw bytes. Unknown items return 404. Invalid inputs generally return 422 with a detail message. Oversized uploads return 413.

| Method | Path | Input or action |
| --- | --- | --- |
| GET | /api/status | Connection and optional provider configuration status |
| GET | /api/items | Newest-first names, kinds, IDs, parents and UTC timestamps |
| GET, DELETE | /api/items/{id} | Open or remove one saved item |
| POST | /api/market | symbol and period. Use 1mo, 3mo, 6mo, 1y, 2y, 5y or custom with YYYY-MM-DD start and end |
| POST | /api/samples | Empty object returns three explicitly synthetic snapshots |
| POST | /api/csv?symbol=XYZ&currency=USD&annual=252 | Raw CSV bytes, 2 MB and 6,000 rows maximum |
| POST | /api/analyze | market ID and kind from forecast, backtest, sentiment or anomaly. Optional steps, fast, slow, cost in bps, engine or threshold |
| POST | /api/portfolio | name, asset ids, weights in percent, benchmark ID and annual rate in percent |
| POST | /api/documents?name=report.pdf | Raw PDF, TXT or DOCX bytes, up to 8 MB |
| POST | /api/reindex/{id} | Regenerate passages using stored text |
| POST | /api/ask | question and document or market ID. Optional compare ID, semantic boolean and provider |
| POST | /api/report | market ID plus optional portfolio, document and provider |
| GET | /api/export/{id}/csv | Data rows or report sections |
| GET | /api/export/{id}/pdf | Rendered report |

Provider choices are local, openai or ollama. Sentiment engines are Lexicon and FinBERT. Market snapshots are immutable. Use the returned id in subsequent requests. Percentages on output are generally decimal fractions. Sentiment counts and raw model prices use their natural units.

## PowerShell example

```powershell
$base = Read-Host "Paste the printed address without the final slash"
$rows = Invoke-RestMethod -Method Post -Uri "$base/api/samples" -ContentType "application/json" -Body '{}'
$market = $rows[-1].id
$body = @{ market = $market; kind = 'forecast'; steps = 5 } | ConvertTo-Json
$result = Invoke-RestMethod -Method Post -Uri "$base/api/analyze" -ContentType "application/json" -Body $body
$result.scores | Format-Table
```
