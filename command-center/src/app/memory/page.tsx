"use client";

import { useCallback, useEffect, useState } from "react";
import styles from "./page.module.css";
import { api } from "@/lib/api";

type Memory = {
  id?: string;
  agent_id?: string;
  memory_type?: string;
  type?: string;
  content?: string;
  metadata?: Record<string, unknown>;
  importance?: string | number;
  created_at?: string;
  updated_at?: string;
  [key: string]: unknown;
};

function formatTime(value?: string) {
  if (!value) return "—";

  const date = new Date(value);

  return Number.isNaN(date.getTime())
    ? "—"
    : date.toLocaleString();
}

function getCategory(memory: Memory) {
  return String(memory.memory_type ?? memory.type ?? "Uncategorized")
    .replace(/_/g, " ")
    .toLowerCase();
}

function getTitle(memory: Memory) {
  const metadata = memory.metadata ?? {};

  const title = metadata.title ?? metadata.name;

  if (typeof title === "string" && title.trim()) {
    return title;
  }

  if (memory.content) {
    return memory.content.length > 90
      ? `${memory.content.slice(0, 90)}...`
      : memory.content;
  }

  return "Memory Record";
}

export default function MemoryPage() {
  const [memories, setMemories] = useState<Memory[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  const loadMemories = useCallback(async (manual = false) => {
    try {
      if (manual) setRefreshing(true);
      else setLoading(true);

      setError("");

      const response = await api.memories(100);

      const data = Array.isArray(response)
        ? response
        : (response as { memories?: Memory[] }).memories ?? [];

      setMemories(data as Memory[]);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to retrieve memory records."
      );
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadMemories();
  }, [loadMemories]);

  const categories = memories.reduce<Record<string, number>>(
    (counts, memory) => {
      const category = getCategory(memory);
      counts[category] = (counts[category] ?? 0) + 1;
      return counts;
    },
    {}
  );

  const categoryEntries = Object.entries(categories).sort(
    (a, b) => b[1] - a[1]
  );

  const total = memories.length;

  const distributionColors = [
    "#b99a61",
    "#8d7955",
    "#625d53",
    "#aaa49a",
  ];

  const distributionBackground = categoryEntries.length
    ? `conic-gradient(${categoryEntries
        .map(([category], index) => {
          const start = categoryEntries
            .slice(0, index)
            .reduce((sum, item) => sum + item[1], 0);

          const end = start + categoryEntries[index][1];

          const startPercent = (start / total) * 100;
          const endPercent = (end / total) * 100;

          return `${distributionColors[index % distributionColors.length]} ${startPercent}% ${endPercent}%`;
        })
        .join(", ")})`
    : "#292929";

  return (
    <div className={styles.container}>
      <section className={styles.heading}>
        <div>
          <span className={styles.eyebrow}>
            COGNITIVE MEMORY SYSTEM
          </span>

          <h1>
            Memory <span>Management.</span>
          </h1>

          <p>
            Explore persistent agent memory, inspect stored experiences,
            and monitor memory distribution across AETHER.
          </p>
        </div>

        <button
          className={styles.memoryStatus}
          onClick={() => loadMemories(true)}
          disabled={refreshing}
        >
          <span />
          {refreshing ? "REFRESHING..." : "REFRESH MEMORY"}
        </button>
      </section>

      <section className={styles.statsGrid}>
        <article className={styles.statCard}>
          <span>TOTAL MEMORIES</span>
          <strong>{loading ? "..." : total}</strong>
          <small>Retrieved memory records</small>
        </article>

        <article className={styles.statCard}>
          <span>MEMORY CATEGORIES</span>
          <strong>{loading ? "..." : categoryEntries.length}</strong>
          <small>Distinct memory types</small>
        </article>

        <article className={styles.statCard}>
          <span>AGENTS REPRESENTED</span>
          <strong>
            {loading
              ? "..."
              : new Set(
                  memories
                    .map((memory) => memory.agent_id)
                    .filter(Boolean)
                ).size}
          </strong>
          <small>Distinct agent identifiers</small>
        </article>

        <article className={styles.statCard}>
          <span>RECORD LIMIT</span>
          <strong>100</strong>
          <small>Maximum records retrieved</small>
        </article>
      </section>

      <section className={styles.overviewPanel}>
        <div className={styles.panelHeader}>
          <div>
            <span className={styles.eyebrow}>
              MEMORY DISTRIBUTION
            </span>
            <h2>Storage Overview</h2>
          </div>

          <span className={styles.panelBadge}>
            {total} RECORDS
          </span>
        </div>

        <div className={styles.distributionContent}>
          <div className={styles.memoryVisual}>
            <div
              className={styles.memoryRing}
              style={{
                background: distributionBackground,
              }}
            >
              <div className={styles.ringCenter}>
                <strong>{total}</strong>
                <span>RECORDS</span>
              </div>
            </div>
          </div>

          <div className={styles.distributionList}>
            {loading ? (
              <p>Loading memory distribution...</p>
            ) : categoryEntries.length === 0 ? (
              <p>No memory records available.</p>
            ) : (
              categoryEntries.map(([category, count], index) => (
                <div
                  className={styles.distributionItem}
                  key={category}
                >
                  <div className={styles.categoryInfo}>
                    <span
                      className={
                        index === 0
                          ? styles.episodicDot
                          : index === 1
                            ? styles.semanticDot
                            : styles.proceduralDot
                      }
                      style={{
                        background:
                          distributionColors[
                            index % distributionColors.length
                          ],
                      }}
                    />

                    <div>
                      <strong>
                        {category.replace(/\b\w/g, (char) =>
                          char.toUpperCase()
                        )}
                      </strong>

                      <small>Stored memory records</small>
                    </div>
                  </div>

                  <strong>
                    {count}
                    <span>
                      {total > 0
                        ? ` ${((count / total) * 100).toFixed(1)}%`
                        : ""}
                    </span>
                  </strong>
                </div>
              ))
            )}
          </div>
        </div>
      </section>

      <section className={styles.contentGrid}>
        <div className={styles.recordsPanel}>
          <div className={styles.panelHeader}>
            <div>
              <span className={styles.eyebrow}>
                PERSISTENT STORAGE
              </span>

              <h2>Recent Memory Records</h2>
            </div>

            <span className={styles.panelBadge}>
              {memories.length} RECORDS
            </span>
          </div>

          {loading ? (
            <p>Loading memory records...</p>
          ) : error ? (
            <p>{error}</p>
          ) : memories.length === 0 ? (
            <p>No memory records found.</p>
          ) : (
            <div className={styles.memoryTableWrapper}>
              <table className={styles.memoryTable}>
                <thead>
                  <tr>
                    <th>MEMORY</th>
                    <th>CATEGORY</th>
                    <th>AGENT</th>
                    <th>IMPORTANCE</th>
                    <th>CREATED</th>
                  </tr>
                </thead>

                <tbody>
                  {memories.map((memory, index) => (
                    <tr key={memory.id ?? index}>
                      <td>
                        <strong>{getTitle(memory)}</strong>
                        <small>{memory.id ?? "—"}</small>
                      </td>

                      <td>
                        <span className={styles.categoryBadge}>
                          {getCategory(memory)}
                        </span>
                      </td>

                      <td className={styles.agentName}>
                        {memory.agent_id ?? "—"}
                      </td>

                      <td>
                        <span className={styles.importance}>
                          {memory.importance === undefined
                            ? "—"
                            : String(memory.importance)}
                        </span>
                      </td>

                      <td className={styles.time}>
                        {formatTime(memory.created_at)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <div className={styles.tableFooter}>
            <span>
              DISPLAYING {memories.length} OF RETRIEVED RECORDS
            </span>

            <span>MEMORY STORAGE ENGINE</span>
          </div>
        </div>

        <div className={styles.activityPanel}>
          <div className={styles.panelHeader}>
            <div>
              <span className={styles.eyebrow}>
                MEMORY OPERATIONS
              </span>

              <h2>Memory Categories</h2>
            </div>
          </div>

          <div className={styles.activityList}>
            {categoryEntries.length === 0 ? (
              <p>No category information available.</p>
            ) : (
              categoryEntries.map(([category, count], index) => (
                <div className={styles.activityRow} key={category}>
                  <div className={styles.activityIcon}>
                    {index + 1}
                  </div>

                  <div className={styles.activityInfo}>
                    <strong>
                      {category.replace(/\b\w/g, (char) =>
                        char.toUpperCase()
                      )}
                    </strong>

                    <p>{count} stored records</p>

                    <small>
                      {total > 0
                        ? `${((count / total) * 100).toFixed(1)}% of retrieved memories`
                        : "No records"}
                    </small>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </section>

      <footer className={styles.footer}>
        <span>AETHER MEMORY MANAGEMENT</span>
        <span>PERSISTENT COGNITION · CORE SYSTEM</span>
      </footer>
    </div>
  );
}
