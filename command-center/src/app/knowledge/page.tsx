"use client";

import { useState } from "react";
import styles from "./page.module.css";
import { api } from "@/lib/api";

type KnowledgeResult = {
  content?: string;
  text?: string;
  metadata?: Record<string, unknown>;
  score?: number;
  [key: string]: unknown;
};

export default function KnowledgePage() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<KnowledgeResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);
  const [error, setError] = useState("");

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadMessage, setUploadMessage] = useState("");

  async function handleSearch(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!query.trim()) return;

    try {
      setLoading(true);
      setError("");
      setSearched(false);
      setResults([]);

      const response = await api.searchKnowledge(query.trim(), 10);

      const data = response as {
        results?: KnowledgeResult[];
        documents?: KnowledgeResult[];
      } | KnowledgeResult[];

      const retrieved = Array.isArray(data)
        ? data
        : data.results ?? data.documents ?? [];

      setResults(retrieved);
      setSearched(true);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Knowledge retrieval failed."
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleUpload(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!selectedFile) return;

    try {
      setUploading(true);
      setUploadMessage("");
      setError("");

      const response = await api.ingestDocument(selectedFile) as {
        status?: string;
        document_name?: string;
        chunks_created?: number;
        vectors_stored?: number;
        message?: string;
      };

      setUploadMessage(
        response.message ??
        `${response.document_name ?? selectedFile.name} ingested successfully. ${response.chunks_created ?? 0} chunks created.`
      );

      setSelectedFile(null);
      event.currentTarget.reset();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Document ingestion failed."
      );
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className={styles.container}>
      <section className={styles.heading}>
        <div>
          <span className={styles.eyebrow}>
            RETRIEVAL AUGMENTED GENERATION
          </span>

          <h1>
            Knowledge <span>Intelligence.</span>
          </h1>

          <p>
            Explore AETHER's knowledge engine through document ingestion,
            semantic search and source inspection.
          </p>
        </div>
      </section>

      <section className={styles.statsGrid}>
        <article className={styles.statCard}>
          <span>RETRIEVAL ENGINE</span>
          <strong>HYBRID</strong>
          <small>Semantic and keyword retrieval</small>
        </article>

        <article className={styles.statCard}>
          <span>EMBEDDING SERVICE</span>
          <strong>ACTIVE</strong>
          <small>Knowledge embedding integration</small>
        </article>

        <article className={styles.statCard}>
          <span>RESULT LIMIT</span>
          <strong>10</strong>
          <small>Maximum results per search</small>
        </article>

        <article className={styles.statCard}>
          <span>LAST SEARCH RESULTS</span>
          <strong>{searched ? results.length : "—"}</strong>
          <small>Results from latest retrieval</small>
        </article>
      </section>

      <section className={styles.storagePanel}>
        <div className={styles.panelHeader}>
          <div>
            <span className={styles.eyebrow}>
              KNOWLEDGE INGESTION
            </span>
            <h2>Document Upload</h2>
          </div>

          <span className={styles.panelBadge}>
            INGESTION CONSOLE
          </span>
        </div>

        <form
          onSubmit={handleUpload}
          style={{
            display: "flex",
            gap: "12px",
            flexWrap: "wrap",
            alignItems: "center",
          }}
        >
          <input
            type="file"
            accept=".pdf,.docx,.txt,.md"
            onChange={(event) =>
              setSelectedFile(event.target.files?.[0] ?? null)
            }
            aria-label="Select knowledge document"
            style={{
              flex: 1,
              minWidth: "220px",
              padding: "13px",
              background: "#171717",
              border: "1px solid #49402e",
              borderRadius: "6px",
              color: "#eee8dc",
            }}
          />

          <button
            type="submit"
            className={styles.ingestButton}
            disabled={uploading || !selectedFile}
          >
            {uploading ? "INGESTING..." : "↑ INGEST DOCUMENT"}
          </button>
        </form>

        <p style={{ marginTop: "14px" }}>
          Supported formats: PDF, DOCX, TXT and Markdown.
        </p>

        {uploadMessage && (
          <p style={{ marginTop: "12px" }}>
            {uploadMessage}
          </p>
        )}
      </section>

      <section className={styles.storagePanel}>
        <div className={styles.panelHeader}>
          <div>
            <span className={styles.eyebrow}>
              KNOWLEDGE RETRIEVAL ENGINE
            </span>
            <h2>Semantic Search</h2>
          </div>

          <span className={styles.panelBadge}>
            RETRIEVAL CONSOLE
          </span>
        </div>

        <form
          onSubmit={handleSearch}
          style={{
            display: "flex",
            gap: "12px",
            flexWrap: "wrap",
          }}
        >
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search your knowledge base..."
            aria-label="Knowledge search query"
            style={{
              flex: "1",
              minWidth: "220px",
              padding: "15px",
              background: "#171717",
              border: "1px solid #49402e",
              borderRadius: "6px",
              color: "#eee8dc",
              outline: "none",
            }}
          />

          <button
            type="submit"
            className={styles.ingestButton}
            disabled={loading || !query.trim()}
          >
            {loading ? "SEARCHING..." : "⌕ SEARCH KNOWLEDGE"}
          </button>
        </form>

        <p style={{ marginTop: "14px" }}>
          Queries are processed through AETHER's backend knowledge
          retrieval pipeline.
        </p>
      </section>

      <section className={styles.documentsPanel}>
        <div className={styles.panelHeader}>
          <div>
            <span className={styles.eyebrow}>
              RETRIEVAL OUTPUT
            </span>
            <h2>Knowledge Results</h2>
          </div>

          <span className={styles.panelBadge}>
            {results.length} RESULTS
          </span>
        </div>

        {loading ? (
          <p>Searching the knowledge base...</p>
        ) : error ? (
          <p>{error}</p>
        ) : !searched ? (
          <p>
            Enter a query above to retrieve relevant knowledge.
          </p>
        ) : results.length === 0 ? (
          <p>No relevant knowledge was retrieved for this query.</p>
        ) : (
          <div className={styles.retrievalList}>
            {results.map((result, index) => {
              const metadata = result.metadata ?? {};

              return (
                <article
                  className={styles.retrievalRow}
                  key={index}
                  style={{ alignItems: "flex-start" }}
                >
                  <div className={styles.retrievalIcon}>
                    ⌕
                  </div>

                  <div
                    className={styles.retrievalInfo}
                    style={{ minWidth: 0, flex: 1 }}
                  >
                    <strong>
                      {String(
                        metadata.title ??
                        metadata.source ??
                        `Knowledge Result ${index + 1}`
                      )}
                    </strong>

                    <p
                      style={{
                        whiteSpace: "pre-wrap",
                        overflowWrap: "anywhere",
                        marginTop: "10px",
                      }}
                    >
                      {result.content ?? result.text ?? "No content available."}
                    </p>

                    {Object.keys(metadata).length > 0 && (
                      <details style={{ marginTop: "12px" }}>
                        <summary>Source metadata</summary>

                        <pre
                          style={{
                            whiteSpace: "pre-wrap",
                            overflowWrap: "anywhere",
                            padding: "12px",
                            background: "#171717",
                            color: "#eee8dc",
                            borderRadius: "6px",
                            marginTop: "8px",
                          }}
                        >
                          {JSON.stringify(metadata, null, 2)}
                        </pre>
                      </details>
                    )}
                  </div>

                  {typeof result.score === "number" && (
                    <div className={styles.retrievalResults}>
                      <strong>{result.score.toFixed(3)}</strong>
                      <span>SCORE</span>
                    </div>
                  )}
                </article>
              );
            })}
          </div>
        )}

        <div className={styles.tableFooter}>
          <span>KNOWLEDGE RETRIEVAL PIPELINE</span>
          <span>AETHER VECTOR KNOWLEDGE ENGINE</span>
        </div>
      </section>

      <footer className={styles.footer}>
        <span>AETHER KNOWLEDGE INTELLIGENCE</span>
        <span>SEMANTIC RETRIEVAL · VECTOR KNOWLEDGE ENGINE</span>
      </footer>
    </div>
  );
}