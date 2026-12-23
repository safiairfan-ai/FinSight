from io import BytesIO
from types import SimpleNamespace

import pytest
from docx import Document
from fastapi.testclient import TestClient
from pypdf import PdfReader
from reportlab.pdfgen.canvas import Canvas
from sqlalchemy import create_engine

from backend import data, main, reports, research


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine(
        "sqlite:///" + (tmp_path / "test.db").as_posix(),
        connect_args={"check_same_thread": False},
    )
    monkeypatch.setattr(main, "engine", engine)
    with TestClient(main.app) as c:
        yield c
    engine.dispose()


@pytest.fixture
def markets(client):
    return client.post("/api/samples").json()[::-1]


def post(c, path, **params):
    response = c.post("/api/" + path, json=params)
    assert response.status_code == 200, response.text[:300]
    return response.json()


def test_status(client):
    assert client.get("/api/status").json()["name"] == "FinSight AI"
    assert client.get("/api/items").json() == []


def test_origin(client):
    assert (
        client.post(
            "/api/samples", headers={"origin": "https://untrusted.example"}
        ).status_code
        == 403
    )


def test_market(client, monkeypatch):
    monkeypatch.setattr(data, "market", lambda q: data.sample("ALFA"))
    m = post(client, "market", symbol="ALFA")
    assert len(m["rows"]) > 200
    assert client.get("/api/items/" + str(m["id"])).json() == m


def test_custom_dates(client):
    assert (
        client.post(
            "/api/market",
            json={
                "symbol": "MSFT",
                "period": "custom",
                "start": "2026-01-05",
                "end": "2025-01-01",
            },
        ).status_code
        == 422
    )


@pytest.mark.parametrize("symbol", ["bad ticker", "../../bad", "", "A" * 23])
def test_invalid(client, symbol):
    assert client.post("/api/market", json={"symbol": symbol}).status_code == 422


def test_csv(client):
    csv = (data.ROOT / "samples/ALFA.csv").read_bytes()
    r = client.post("/api/csv?symbol=TEST&currency=USD&annual=252", content=csv)
    assert r.json()["mode"] == "csv"
    assert (
        client.post("/api/csv?symbol=TEST&currency=USD", content=b"bad").status_code
        == 422
    )


def test_size(client):
    assert (
        client.post(
            "/api/csv?symbol=TEST&currency=USD", content=b"x" * 2000001
        ).status_code
        == 413
    )


def test_all_analyses(client, markets):
    m = markets[0]["id"]
    for k in ("forecast", "sentiment", "anomaly", "backtest"):
        item = post(client, "analyze", kind=k, market=m, steps=5)
        assert item["rows"] and item["parent"] == m
        assert client.get(f"/api/export/{item['id']}/csv").is_success
    report = post(client, "report", market=m)
    assert len(report["sections"]) == 7
    assert "TextRank" in report["sections"][0]["heading"]
    pdf = client.get(f"/api/export/{report['id']}/pdf")
    pages = PdfReader(BytesIO(pdf.content)).pages
    text = " ".join(p.extract_text() for p in pages)
    assert "ALFA" in text and "XGBoost" in text
    assert client.get(f"/api/export/{report['id']}/csv").text.find("Key findings") > 0
    assert client.get(f"/api/export/{m}/pdf").status_code == 400


def test_portfolio(client, markets):
    a, b, c = (m["id"] for m in markets)
    port = post(
        client, "portfolio", ids=[a, b], weights=[60, 40], benchmark=c, name="Test"
    )
    assert port["effective"] == pytest.approx(1 / 0.52)
    assert "Test" in str(
        post(client, "report", market=a, portfolio=port["id"])["sections"]
    )
    assert (
        client.post(
            "/api/report", json={"market": c, "portfolio": port["id"]}
        ).status_code
        == 422
    )


@pytest.mark.parametrize("weights", [[50, 30], [0, 100], [-1, 101], [100]])
def test_weights(client, markets, weights):
    assert (
        client.post(
            "/api/portfolio",
            json={"ids": [1, 2], "weights": weights, "benchmark": 3, "name": "X"},
        ).status_code
        == 422
    )


def test_duplicates(client, markets):
    assert (
        client.post(
            "/api/portfolio",
            json={"ids": [1, 1], "weights": [50, 50], "benchmark": 3, "name": "X"},
        ).status_code
        == 422
    )


def test_compare(client, markets):
    r = post(client, "ask", market=3, compare=2, question="Compare returns")
    assert "ALFA vs BETA" in r["answers"][0]["text"]


def test_document_lifecycle(client):
    d = client.post(
        "/api/documents?name=sample.txt",
        content=(data.ROOT / "samples/Briefing.txt").read_bytes(),
    ).json()
    assert d["count"] and d["metrics"]
    assert post(client, "reindex/" + str(d["id"]))["count"] == d["count"]
    q = post(client, "ask", document=d["id"], question="What was revenue?")
    assert "48 million" in q["answers"][0]["text"]
    assert (
        post(client, "ask", document=d["id"], question="astronauts on Pluto")["answers"]
        == []
    )
    url = f"/api/items/{d['id']}"
    assert client.delete(url).is_success
    assert client.get(url).status_code == 404


def test_docx(client):
    buf = BytesIO()
    doc = Document()
    doc.add_paragraph("Gross profit increased to 12 million.")
    doc.save(buf)
    result = client.post(
        "/api/documents?name=income.docx", content=buf.getvalue()
    ).json()
    assert result["metrics"][0]["text"].startswith("Gross profit")


def test_pdf(client):
    buf = BytesIO()
    pdf = Canvas(buf)
    pdf.drawString(60, 740, "Overview")
    pdf.showPage()
    pdf.drawString(60, 740, "Revenue reached 42 million.")
    pdf.save()
    doc = client.post("/api/documents?name=test.pdf", content=buf.getvalue()).json()
    answer = post(client, "ask", document=doc["id"], question="Revenue?")
    assert "p. 2" in answer["answers"][0]["ref"]


@pytest.mark.parametrize("name", ["bad.exe", "bad.pdf", "bad.docx", "../test.txt"])
def test_reject_file(client, name):
    assert (
        client.post(
            "/api/documents?name=" + name, content=b"not a valid document"
        ).status_code
        == 422
    )


def test_unsupported_answers():
    assert research.generate("unknown", [], "local")[0] == []


def test_invalid_model(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ValueError):
        research.generate("question", [dict(text="evidence")], "openai")


def test_ranking_is_constrained(monkeypatch):
    class Reply:
        def raise_for_status(self):
            return self

        def json(self):
            return {"message": {"content": '{"ids":[0,0,8,-1]}'}}

    monkeypatch.setattr(research.httpx, "post", lambda *a, **kw: Reply())
    evidence = [dict(text="Revenue was 8")]
    assert research.generate("Revenue?", evidence, "ollama")[0] == evidence


def test_csv_formula_guard():
    item = SimpleNamespace(data={"rows": [{"title": "=1+1", "n": -1}]})
    assert "'=1+1,-1" in reports.export(item)


def test_persistence(client, markets):
    with TestClient(main.app) as second:
        assert second.get("/api/items/3").json()["symbol"] == "ALFA"
