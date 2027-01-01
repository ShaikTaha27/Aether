"use client";

import { useState } from "react";
import styles from "./page.module.css";
import { api } from "@/lib/api";

type KnowledgeResult = {
  content?: string;
  text?: string;
};

export default function KnowledgePage() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<KnowledgeResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);
  const [searchError, setSearchError] = useState("");

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadMessage, setUploadMessage] = useState("");
  const [uploadError, setUploadError] = useState("");

  async function handleSearch(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!query.trim()) return;

    try {
      setLoading(true);
      setSearchError("");
      setResults([]);
      setSearched(false);

      const response = await api.searchKnowledge(query.trim(), 10);

      const data = response as {
        results?: KnowledgeResult[];
      };

      setResults(data.results ?? []);
      setSearched(true);
    } catch (err) {
      setSearchError(
        err instanceof Error ? err.message : "Search failed."
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleUpload(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!selectedFile) return;

    const form = event.currentTarget;

    try {
      setUploading(true);
      setUploadMessage("");
      setUploadError("");

      const response = await api.ingestDocument(selectedFile) as {
        document_name?: string;
        chunks_created?: number;
        message?: string;
      };

      setUploadMessage(
        response.message ??
        `${response.document_name ?? selectedFile.name} uploaded successfully.`
      );

      setSelectedFile(null);
      form.reset();
    } catch (err) {
      setUploadError(
        err instanceof Error ? err.message : "Document upload failed."
      );
    } finally {
      setUploading(false);
    }
  }

  return (
    <main className={styles.container}>

      <header className={styles.heading}>
        <h1>
          Knowledge <span>Intelligence.</span>
        </h1>
      </header>

      <section className={styles.panel}>

        <div className={styles.panelHeader}>
          <h2>Document Upload</h2>
        </div>

        <form className={styles.uploadArea} onSubmit={handleUpload}>

          <input
            className={styles.fileInput}
            type="file"
            accept=".pdf,.docx,.txt,.md"
            onChange={(event) =>
              setSelectedFile(event.target.files?.[0] ?? null)
            }
            aria-label="Select document"
          />

          <button
            type="submit"
            className={styles.button}
            disabled={uploading || !selectedFile}
          >
            {uploading ? "Uploading..." : "Upload Document"}
          </button>

          {uploadMessage && (
            <p className={styles.success}>{uploadMessage}</p>
          )}

          {uploadError && (
            <p className={styles.error}>{uploadError}</p>
          )}

        </form>

      </section>

      <section className={styles.panel}>

        <div className={styles.panelHeader}>
          <h2>Search Knowledge</h2>
        </div>

        <form className={styles.searchForm} onSubmit={handleSearch}>

          <input
            className={styles.searchInput}
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search your knowledge..."
            aria-label="Search knowledge"
          />

          <button
            type="submit"
            className={styles.button}
            disabled={loading || !query.trim()}
          >
            {loading ? "Searching..." : "Search"}
          </button>

        </form>

      </section>

      {(loading || searched || searchError) && (
        <section className={styles.panel}>

          <div className={styles.panelHeader}>
            <h2>Search Results</h2>
          </div>

          <div className={styles.resultsContent}>

            {loading ? (
              <p className={styles.emptyState}>Searching...</p>
            ) : searchError ? (
              <p className={styles.error}>{searchError}</p>
            ) : results.length === 0 ? (
              <p className={styles.emptyState}>
                No matching knowledge found.
              </p>
            ) : (
              <div className={styles.resultsList}>
                {results.map((result, index) => (
                  <article className={styles.result} key={index}>
                    <p>
                      {result.content ??
                        result.text ??
                        "No content available."}
                    </p>
                  </article>
                ))}
              </div>
            )}

          </div>

        </section>
      )}

    </main>
  );
}