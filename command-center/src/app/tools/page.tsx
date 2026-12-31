"use client";

import { useCallback, useEffect, useState } from "react";
import styles from "./page.module.css";
import { api } from "@/lib/api";

type Tool = {
  name: string;
  description?: string;
  parameters?: Record<string, unknown>;
  [key: string]: unknown;
};

function getToolIcon(index: number) {
  const icons = ["⌕", "⌘", "⌁", "▤", "◫", "◇"];
  return icons[index % icons.length];
}

export default function ToolsPage() {
  const [tools, setTools] = useState<Tool[]>([]);
  const [selectedTool, setSelectedTool] = useState<Tool | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  const loadTools = useCallback(async (manual = false) => {
    try {
      if (manual) setRefreshing(true);
      else setLoading(true);

      setError("");

      const response = await api.tools();

      const data = Array.isArray(response)
        ? response
        : (response as { tools?: Tool[] }).tools ?? [];

      setTools(data as Tool[]);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to retrieve registered tools."
      );
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadTools();
  }, [loadTools]);

  return (
    <div className={styles.container}>
      <div className={styles.heading}>
        <div>
          <div className={styles.eyebrow}>
            SYSTEM COMPONENTS / TOOLS
          </div>

          <h1>Tool Management</h1>

          <p>
            Explore registered capabilities and inspect the tools
            available to AETHER's autonomous agents.
          </p>
        </div>

        <button
          className={styles.primaryButton}
          onClick={() => loadTools(true)}
          disabled={refreshing}
        >
          <span>↻</span>
          {refreshing ? "Refreshing..." : "Refresh Registry"}
        </button>
      </div>

      <section className={styles.statsGrid}>
        <div className={styles.statCard}>
          <div className={styles.statTop}>
            <span>REGISTERED TOOLS</span>
            <span className={styles.statIcon}>⚒</span>
          </div>

          <div className={styles.statValue}>
            {loading ? "..." : tools.length}
          </div>

          <div className={styles.statFooter}>
            Tools registered in the registry
          </div>
        </div>

        <div className={styles.statCard}>
          <div className={styles.statTop}>
            <span>AVAILABLE TOOLS</span>
            <span className={styles.statIcon}>◎</span>
          </div>

          <div className={styles.statValue}>
            {loading ? "..." : tools.length}
          </div>

          <div className={styles.statFooter}>
            Registered capabilities
          </div>
        </div>

        <div className={styles.statCard}>
          <div className={styles.statTop}>
            <span>TOOL CATEGORIES</span>
            <span className={styles.statIcon}>◈</span>
          </div>

          <div className={styles.statValue}>—</div>

          <div className={styles.statFooter}>
            Category metadata unavailable
          </div>
        </div>

        <div className={styles.statCard}>
          <div className={styles.statTop}>
            <span>TOTAL INVOCATIONS</span>
            <span className={styles.statIcon}>⌁</span>
          </div>

          <div className={styles.statValue}>—</div>

          <div className={styles.statFooter}>
            Invocation tracking not exposed
          </div>
        </div>
      </section>

      <section className={styles.registrySection}>
        <div className={styles.sectionHeading}>
          <div>
            <h2>Tool Registry</h2>
            <p>
              Registered capabilities within the agent environment.
            </p>
          </div>

          <span className={styles.sectionCount}>
            {tools.length.toString().padStart(2, "0")} REGISTERED
          </span>
        </div>

        {loading ? (
          <p>Loading registered tools...</p>
        ) : error ? (
          <p>{error}</p>
        ) : tools.length === 0 ? (
          <p>No tools are currently registered.</p>
        ) : (
          <div className={styles.toolGrid}>
            {tools.map((tool, index) => (
              <article
                className={styles.toolCard}
                key={tool.name}
              >
                <div className={styles.toolTop}>
                  <div className={styles.toolIcon}>
                    {getToolIcon(index)}
                  </div>

                  <span className={styles.availableBadge}>
                    <span />
                    REGISTERED
                  </span>
                </div>

                <div className={styles.toolIdentity}>
                  <span className={styles.toolId}>
                    TOOL-{String(index + 1).padStart(3, "0")}
                  </span>

                  <h3>{tool.name}</h3>

                  <p>
                    {tool.description || "No description provided."}
                  </p>
                </div>

                <div className={styles.toolMetrics}>
                  <div>
                    <span>PARAMETERS</span>
                    <strong>
                      {tool.parameters
                        ? Object.keys(
                            tool.parameters.properties &&
                            typeof tool.parameters.properties === "object"
                              ? tool.parameters.properties
                              : tool.parameters
                          ).length
                        : "—"}
                    </strong>
                  </div>

                  <div>
                    <span>SCHEMA</span>
                    <strong>
                      {tool.parameters ? "DEFINED" : "—"}
                    </strong>
                  </div>
                </div>

                <div className={styles.toolBottom}>
                  <span className={styles.category}>
                    REGISTERED
                  </span>

                  <button
                    className={styles.detailsButton}
                    onClick={() => setSelectedTool(tool)}
                  >
                    View Details ↗
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      {selectedTool && (
        <section className={styles.invocationsSection}>
          <div className={styles.sectionHeading}>
            <div>
              <h2>{selectedTool.name}</h2>
              <p>Tool configuration and parameter schema.</p>
            </div>

            <button
              className={styles.viewAllButton}
              onClick={() => setSelectedTool(null)}
            >
              Close ×
            </button>
          </div>

          <div className={styles.tableWrapper}>
            <pre
              style={{
                padding: "20px",
                background: "#171717",
                color: "#eee8dc",
                borderRadius: "8px",
                whiteSpace: "pre-wrap",
                overflowWrap: "anywhere",
                fontSize: "13px",
                lineHeight: 1.7,
              }}
            >
              {JSON.stringify(
                {
                  name: selectedTool.name,
                  description: selectedTool.description,
                  parameters: selectedTool.parameters,
                },
                null,
                2
              )}
            </pre>
          </div>
        </section>
      )}

      <section className={styles.invocationsSection}>
        <div className={styles.sectionHeading}>
          <div>
            <h2>Registered Capabilities</h2>
            <p>
              Available tool names and their registered descriptions.
            </p>
          </div>

          <span className={styles.sectionCount}>
            {tools.length} TOOLS
          </span>
        </div>

        <div className={styles.tableWrapper}>
          <table className={styles.invocationTable}>
            <thead>
              <tr>
                <th>TOOL</th>
                <th>DESCRIPTION</th>
                <th>PARAMETERS</th>
                <th>REGISTRY STATUS</th>
              </tr>
            </thead>

            <tbody>
              {tools.map((tool) => (
                <tr key={tool.name}>
                  <td className={styles.toolName}>
                    {tool.name}
                  </td>

                  <td>
                    {tool.description || "—"}
                  </td>

                  <td>
                    {tool.parameters
                      ? Object.keys(
                          tool.parameters.properties &&
                          typeof tool.parameters.properties === "object"
                            ? tool.parameters.properties
                            : tool.parameters
                        ).length
                      : "—"}
                  </td>

                  <td>
                    <span
                      className={`${styles.resultBadge} ${styles.success}`}
                    >
                      Registered
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <div className={styles.disclaimer}>
        <span>◈</span>
        Registry information is retrieved from AETHER's ToolRegistry.
        Historical invocation metrics are not currently exposed by the backend.
      </div>
    </div>
  );
}
