import { useEffect, useRef, useState, type FormEvent } from "react";
import { Empty, ErrorMessage, Loading } from "../components/Feedback";
import { knowledgeApi, ApiError } from "../services/api";
import type { KnowledgeSource } from "../types/api";
import { formatDate, pretty } from "../utils/format";

type SourceAction = "activate" | "deactivate" | "reindex";
const PAGE_SIZE = 20;

export function KnowledgeManagementPage() {
  const [sources, setSources] = useState<KnowledgeSource[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [busySource, setBusySource] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const fileInput = useRef<HTMLInputElement>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    knowledgeApi
      .list(page, PAGE_SIZE)
      .then((result) => {
        if (!active) return;
        setSources(result.items);
        setTotal(result.total);
      })
      .catch((cause) => {
        if (active) {
          setSources([]);
          setTotal(0);
          setError(
            cause instanceof ApiError ? cause.message : "Knowledge sources could not be loaded.",
          );
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [page]);

  async function upload(event: FormEvent) {
    event.preventDefault();
    if (!file) return;

    setUploading(true);
    setError("");
    setNotice("");
    try {
      const source = await knowledgeApi.upload(file);
      setTotal((current) => current + 1);
      if (page === 1) {
        setSources((current) =>
          [source, ...current.filter((item) => item.id !== source.id)].slice(0, PAGE_SIZE),
        );
      } else {
        setPage(1);
      }
      setNotice(`${source.title} uploaded and indexed.`);
      setFile(null);
      if (fileInput.current) fileInput.current.value = "";
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "The document could not be uploaded.");
    } finally {
      setUploading(false);
    }
  }

  async function updateSource(sourceId: string, action: SourceAction) {
    setBusySource(sourceId);
    setError("");
    setNotice("");
    try {
      const source = await knowledgeApi[action](sourceId);
      setSources((current) => current.map((item) => (item.id === source.id ? source : item)));
      setNotice(`${source.title} is now ${pretty(source.status)} (version ${source.version}).`);
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "The source could not be updated.");
    } finally {
      setBusySource(null);
    }
  }

  return (
    <>
      <div className="page-heading">
        <div>
          <div className="eyebrow">ADMINISTRATION</div>
          <h1>Knowledge sources</h1>
          <p>Upload, index, and approve documents used by grounded RAG answers.</p>
        </div>
      </div>
      <section className="panel knowledge-upload-panel">
        <div className="panel-heading">
          <div>
            <h2>Upload a source</h2>
            <p>Supported formats: PDF, TXT, Markdown.</p>
          </div>
        </div>
        <form className="create-form" onSubmit={upload}>
          <label htmlFor="knowledge-file">
            Document
            <input
              ref={fileInput}
              id="knowledge-file"
              type="file"
              accept=".pdf,.txt,.md,.markdown,application/pdf,text/plain,text/markdown"
              onChange={(event) => setFile(event.target.files?.[0] ?? null)}
              required
            />
          </label>
          <div className="form-actions">
            <button className="button primary" disabled={uploading || !file}>
              {uploading ? "Uploading…" : "Upload and index"}
            </button>
          </div>
        </form>
        {uploading && <Loading label="Extracting and indexing document" />}
      </section>

      {error && <ErrorMessage>{error}</ErrorMessage>}
      {notice && (
        <div className="success-banner" role="status">
          {notice}
        </div>
      )}

      <section className="panel knowledge-sources-panel">
        <div className="panel-heading">
          <div>
            <h2>Knowledge sources</h2>
            <p>
              {total} source{total === 1 ? "" : "s"} available.
            </p>
          </div>
        </div>
        {loading ? (
          <Loading label="Loading knowledge sources" />
        ) : error ? null : sources.length === 0 ? (
          <Empty
            title="No knowledge sources"
            detail="Upload a document to create the first managed source."
          />
        ) : (
          <div className="knowledge-source-list">
            {sources.map((source) => {
              const busy = busySource === source.id;
              const canActivate = source.status === "indexed" || source.status === "inactive";
              return (
                <article className="knowledge-source" key={source.id}>
                  <div className="knowledge-source-title">
                    <div>
                      <strong>{source.title}</strong>
                      <small>
                        {source.format.toUpperCase()} · Version {source.version} · Updated{" "}
                        {formatDate(source.updated_at)}
                      </small>
                    </div>
                    <span className={`badge source-status-${source.status}`}>
                      {pretty(source.status)}
                    </span>
                  </div>
                  {source.failure_reason && <p className="error">{source.failure_reason}</p>}
                  <small className="source-id">Source ID: {source.id}</small>
                  <div className="source-actions">
                    {source.status === "active" ? (
                      <button
                        className="button secondary small"
                        disabled={busy}
                        onClick={() => void updateSource(source.id, "deactivate")}
                      >
                        {busy ? "Working…" : "Deactivate"}
                      </button>
                    ) : (
                      <button
                        className="button secondary small"
                        disabled={busy || !canActivate}
                        onClick={() => void updateSource(source.id, "activate")}
                      >
                        {busy ? "Working…" : "Activate"}
                      </button>
                    )}
                    <button
                      className="button secondary small"
                      disabled={busy}
                      onClick={() => void updateSource(source.id, "reindex")}
                    >
                      {busy ? "Working…" : "Reindex"}
                    </button>
                  </div>
                </article>
              );
            })}
          </div>
        )}
        {total > PAGE_SIZE && (
          <div className="form-actions">
            <button
              className="button secondary small"
              disabled={loading || page === 1}
              onClick={() => setPage((current) => current - 1)}
            >
              Previous
            </button>
            <span className="form-note">
              Page {page} of {Math.ceil(total / PAGE_SIZE)}
            </span>
            <button
              className="button secondary small"
              disabled={loading || page >= Math.ceil(total / PAGE_SIZE)}
              onClick={() => setPage((current) => current + 1)}
            >
              Next
            </button>
          </div>
        )}
      </section>
    </>
  );
}
