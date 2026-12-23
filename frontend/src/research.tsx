import { useState } from "react";
import {
  Trash2,
  RefreshCw,
  MessageSquareText,
  Send,
  FileDown,
} from "lucide-react";
import { useWork } from "./context";
import { type RecordData as R, stamp } from "./lib";
import { Card, Evidence, Export } from "./visuals";

export function Saved({ filter }: { filter?: string }) {
  const { entries, open, remove, item } = useWork();
  const [query, set] = useState("");
  const [kind, select] = useState("");
  const list = entries.filter(
    (e) =>
      (!(filter || kind) || e.kind === (filter || kind)) &&
      e.name.toLowerCase().includes(query.toLowerCase()),
  );
  return (
    <Card
      title={
        filter
          ? "Saved " +
            (
              {
                chat: "questions",
                report: "reports",
                document: "documents",
              } as R
            )[filter]
          : "Workspace history"
      }
      action={
        !filter && (
          <div className="fields">
            <input
              type="search"
              placeholder="Filter by name"
              value={query}
              onChange={(e) => set(e.target.value)}
            />
            <select
              aria-label="Filter history"
              onChange={(e) => select(e.target.value)}
            >
              <option value="">All types</option>
              {[...new Set(entries.map((x) => x.kind))].map((k) => (
                <option key={k}>{k}</option>
              ))}
            </select>
          </div>
        )
      }
    >
      <div className="saved">
        {list.map((e) => (
          <div className="archive" key={e.id}>
            <button
              className={"plain " + (e.id === item?.id ? "active" : "")}
              onClick={() => open(e.id)}
            >
              <span>{e.name}</span>
              <small>
                #{e.id} · {e.kind} · {stamp(e.created)}
              </small>
            </button>
            <button
              title="Delete"
              aria-label={"Delete " + e.name}
              onClick={() => remove(e.id)}
            >
              <Trash2 size={15} />
            </button>
          </div>
        ))}
      </div>
      {!list.length && <p>No matching entries yet.</p>}
    </Card>
  );
}
export function Documents() {
  const { item: r, generate, busy, go } = useWork();
  return (
    <>
      <Card title="Index a financial document">
        <p>
          Text PDF, DOCX or UTF-8 TXT · Up to 8 MB. Extracted text stays in the
          local database. Try Briefing.txt in the samples folder.
        </p>
        <input
          aria-label="Upload document"
          type="file"
          accept=".pdf,.docx,.txt"
          disabled={!!busy}
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f)
              generate(
                "documents?name=" + encodeURIComponent(f.name),
                f,
                "Indexing document…",
              );
            e.target.value = "";
          }}
        />
      </Card>
      {r && (
        <Card
          title={r.name}
          action={
            <div className="fields">
              <button
                disabled={!!busy}
                onClick={() => generate("reindex/" + r.id, {})}
              >
                <RefreshCw size={14} />
                Re-index
              </button>
              <button className="primary" onClick={() => go("chat")}>
                <MessageSquareText size={15} />
                Ask document
              </button>
            </div>
          }
        >
          <p>{r.count} indexed passages · Extractive summary</p>
          <Evidence items={r.summary} />
          <h3>Financial figures in context</h3>
          {r.metrics.length ? (
            <Evidence items={r.metrics} />
          ) : (
            <p>No financial figures matched the extraction rules.</p>
          )}
        </Card>
      )}
      <Saved filter="document" />
    </>
  );
}
export function Assistant({ doc }: { doc?: number }) {
  const { entries, m, busy, generate, item: r } = useWork();
  const docs = entries.filter((e) => e.kind === "document");
  const [document, setDoc] = useState(doc || (!m ? docs[0]?.id : 0) || 0);
  const [compare, setCompare] = useState(0);
  const [semantic, setSemantic] = useState(false);
  const [provider, setProvider] = useState("local");
  const [q, set] = useState("");
  const markets = entries.filter((e) => e.kind === "market" && e.id !== m?.id);
  return (
    <>
      <Card title="Ask a question">
        <form
          className="vertical"
          onSubmit={(e) => {
            e.preventDefault();
            generate(
              "ask",
              {
                market: m?.id,
                compare: (!document && compare) || null,
                document: document || null,
                question: q,
                semantic,
                provider,
              },
              "Retrieving supporting evidence…",
            );
          }}
        >
          <div className="fields">
            <label>
              Source
              <select
                value={document}
                onChange={(e) => setDoc(+e.target.value)}
              >
                <option value={0}>
                  {m ? m.symbol + " and saved analyses" : "Select a source"}
                </option>
                {docs.map((e) => (
                  <option value={e.id} key={e.id}>
                    {e.name}
                  </option>
                ))}
              </select>
            </label>
            {!document && m && (
              <label>
                Compare with
                <select
                  value={compare}
                  onChange={(e) => setCompare(+e.target.value)}
                >
                  <option value={0}>None</option>
                  {markets.map((e) => (
                    <option value={e.id} key={e.id}>
                      {e.name}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label>
              Search
              <select
                value={Number(semantic)}
                onChange={(e) => setSemantic(!!+e.target.value)}
              >
                <option value={0}>TF-IDF</option>
                <option value={1}>MiniLM + FAISS</option>
              </select>
            </label>
            <label>
              Answer method
              <select
                value={provider}
                onChange={(e) => setProvider(e.target.value)}
              >
                <option value="local">Local extracts</option>
                <option value="ollama">Ollama</option>
                <option value="openai">OpenAI</option>
              </select>
            </label>
          </div>
          <small>
            {provider === "openai"
              ? "Your question and retrieved passages will be sent to OpenAI. Only submit material you can share. API usage may incur fees."
              : "Answers quote matching source passages. Optional models select the most relevant evidence."}
          </small>
          <textarea
            required
            minLength={2}
            maxLength={500}
            value={q}
            onChange={(e) => set(e.target.value)}
            placeholder={
              document
                ? "What drove revenue growth?"
                : "What were the return and maximum drawdown?"
            }
          />
          <button className="primary" disabled={!!busy || (!m && !document)}>
            <Send size={15} />
            Ask assistant
          </button>
        </form>
      </Card>
      {r && (
        <Card title={r.question}>
          <p>
            {r.scope} · {r.message}
          </p>
          <Evidence items={r.answers} />
        </Card>
      )}
      <Saved filter="chat" />
    </>
  );
}
export function Reports() {
  const { entries, item: r, busy, m, generate } = useWork();
  const [method, useMethod] = useState("local");
  const [portfolio, choose] = useState(0);
  const [doc, select] = useState(0);
  const included = Array.from(
    new Set(
      entries
        .filter(
          (e) =>
            e.parent === m?.id &&
            ["sentiment", "forecast", "backtest", "anomaly"].includes(e.kind),
        )
        .map((e) => e.kind),
    ),
  );
  return (
    <>
      {m && (
        <Card title="Build a research brief">
          <p>
            Includes {m.symbol} market data
            {included.length
              ? " and the latest saved runs for " + included.join(", ")
              : ""}
            . Run any additional analyses on this exact series first. The brief
            summarizes computed metrics, model results and selected excerpts.
          </p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              generate("report", {
                market: m.id,
                portfolio: portfolio || null,
                provider: method,
                document: doc || null,
              });
            }}
          >
            <label>
              Portfolio
              <select
                aria-label="Portfolio"
                value={portfolio}
                onChange={(e) => choose(+e.target.value)}
              >
                <option value={0}>None</option>
                {entries
                  .filter((e) => e.kind === "portfolio")
                  .map((e) => (
                    <option key={e.id} value={e.id}>
                      #{e.id} {e.name}
                    </option>
                  ))}
              </select>
            </label>
            <label>
              Document
              <select
                aria-label="Document"
                value={doc}
                onChange={(e) => select(+e.target.value)}
              >
                <option value={0}>None</option>
                {entries
                  .filter((e) => e.kind === "document")
                  .map((e) => (
                    <option key={e.id} value={e.id}>
                      {e.name}
                    </option>
                  ))}
              </select>
            </label>
            <label>
              Highlight selection
              <select
                value={method}
                onChange={(e) => useMethod(e.target.value)}
              >
                <option value="local">Local TextRank</option>
                <option value="ollama">Ollama</option>
                <option value="openai">OpenAI</option>
              </select>
            </label>
            {method === "openai" && (
              <small>
                Computed findings will be sent to OpenAI. API charges may apply.
              </small>
            )}
            <button className="primary" disabled={!!busy}>
              <FileDown size={15} />
              Generate report
            </button>
          </form>
        </Card>
      )}
      {r && (
        <Card
          title={r.name}
          action={
            <div className="fields">
              <Export id={r.id} pdf />
              <Export id={r.id} />
            </div>
          }
        >
          {r.sections.map((g: R, i: number) => (
            <article key={i}>
              <h3>{g.heading}</h3>
              {g.lines.map((line: string, j: number) => (
                <p key={j}>{line}</p>
              ))}
            </article>
          ))}
        </Card>
      )}
      <Saved filter="report" />
    </>
  );
}
