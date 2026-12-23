# Release verification

The same tests were run on multiple Python versions. The count below only counts distinct test cases once.

| Check | Result |
| --- | --- |
| Python 3.11 and 3.12 on Linux | 51 pytest tests passed on each |
| Frontend | 10 Vitest tests passed, TypeScript and Vite production build passed |
| Fresh dependency setup | Python bootstrap and pip check passed. npm ci and the bundled dashboard build passed |
| Chromium | Offline workflow and live MSFT price and news workflow passed. Tested the desktop dashboard, 390-pixel layout, chart changes, theme toggle, history reload, reports and both downloads |
| Providers | Yahoo prices returned for MSFT, AAPL, RELIANCE.NS, ^NSEI and BTC-USD. News returned for MSFT and AAPL during testing |
| CPU models | FinBERT returned headline classifications. MiniLM and FAISS retrieved the expected revenue passage from the bundled briefing |
| Input and storage | Tested invalid symbols and weights, upload rejection, PDF page citation, DOCX and TXT parsing, saved results and deletion |
| Windows | Dependency resolution and binary package dry runs succeeded for x64 CPython 3.11 and 3.12. Native Windows execution remains unverified |

The suite includes future-data isolation checks, a fee-timing example, constant-price edge cases, extraction and persistence checks. It does not establish predictive accuracy or profitability. Yahoo Finance and model downloads depend on external services. The optional OpenAI and Ollama integrations were not run against live services. The Docker build and GitHub-hosted CI were not executed here.
