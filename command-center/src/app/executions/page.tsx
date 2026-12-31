"use client";

import { useCallback, useEffect, useState } from "react";
import styles from "./page.module.css";
import { api } from "@/lib/api";

type Agent = {
  id: string;
  name: string;
  role: string;
};

type Execution = {
  id: string;
  status: string;
  objective?: string;
  agent_id?: string;
  execution_mode?: string;
  created_at?: string;
  updated_at?: string;
  result?: unknown;
  error?: string;
  [key: string]: unknown;
};

function formatTime(value?: string) {
  if (!value) return "—";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return "—";

  return date.toLocaleString();
}

function getDuration(execution: Execution) {
  if (!execution.created_at || !execution.updated_at) return "—";

  const start = new Date(execution.created_at).getTime();
  const end = new Date(execution.updated_at).getTime();

  if (!Number.isFinite(start) || !Number.isFinite(end)) return "—";

  return `${Math.max(0, (end - start) / 1000).toFixed(2)}s`;
}

export default function ExecutionsPage() {
  const [executions, setExecutions] = useState<Execution[]>([]);
  const [agents, setAgents] = useState<Agent[]>([]);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [retrying, setRetrying] = useState<string | null>(null);

  const [selected, setSelected] = useState<Execution | null>(null);

  const [objective, setObjective] = useState("");
  const [agentId, setAgentId] = useState("");
  const [executionMode, setExecutionMode] = useState("single");

  const [error, setError] = useState("");
  const [submitError, setSubmitError] = useState("");

  const loadExecutions = useCallback(async (manual = false) => {
    try {
      if (manual) setRefreshing(true);
      else setLoading(true);

      setError("");

      const response = await api.executions(100);

      const data = Array.isArray(response)
        ? response
        : (response as { executions?: Execution[] }).executions ?? [];

      setExecutions(data as Execution[]);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to retrieve executions."
      );
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  const loadAgents = useCallback(async () => {
    try {
      const data = await api.agents();

      setAgents(data);

      if (data.length > 0) {
        setAgentId((current) => current || data[0].id);
      }
    } catch (err) {
      setSubmitError(
        err instanceof Error
          ? err.message
          : "Unable to retrieve agents."
      );
    }
  }, []);

  useEffect(() => {
    loadExecutions();
    loadAgents();
  }, [loadExecutions, loadAgents]);

  async function handleExecute(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!objective.trim()) {
      setSubmitError("Please enter an execution objective.");
      return;
    }

    if (executionMode === "single" && !agentId) {
      setSubmitError("Please select an agent.");
      return;
    }

    try {
      setSubmitting(true);
      setSubmitError("");
      setSelected(null);

      const response = await api.executeAgent({
        objective: objective.trim(),
        agent_id: executionMode === "single" ? agentId : undefined,
        execution_mode: executionMode,
      }) as {
        execution_id: string;
        status: string;
        result: Record<string, unknown>;
      };

      setObjective("");

      setSelected({
        id: response.execution_id,
        objective: objective.trim(),
        status: response.status,
        agent_id: agentId,
        execution_mode: executionMode,
        result: response.result,
      });

      await loadExecutions(true);
    } catch (err) {
      setSubmitError(
        err instanceof Error
          ? err.message
          : "Execution could not be started."
      );
    } finally {
      setSubmitting(false);
    }
  }

  async function handleRetry(executionId: string) {
    try {
      setRetrying(executionId);
      setError("");

      await api.retryExecution(executionId);
      await loadExecutions(true);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to retry execution."
      );
    } finally {
      setRetrying(null);
    }
  }

  const completed = executions.filter(
    (item) => item.status?.toLowerCase() === "completed"
  ).length;

  const running = executions.filter(
    (item) => item.status?.toLowerCase() === "running"
  ).length;

  const failed = executions.filter(
    (item) => item.status?.toLowerCase() === "failed"
  ).length;

  const averageDuration = executions
    .filter((item) =>
      ["completed", "failed"].includes(item.status?.toLowerCase())
    )
    .map((item) => {
      if (!item.created_at || !item.updated_at) return null;

      const duration =
        (new Date(item.updated_at).getTime() -
          new Date(item.created_at).getTime()) /
        1000;

      return Number.isFinite(duration) && duration >= 0
        ? duration
        : null;
    })
    .filter((value): value is number => value !== null);

  const average =
    averageDuration.length > 0
      ? (
          averageDuration.reduce((sum, value) => sum + value, 0) /
          averageDuration.length
        ).toFixed(2)
      : "—";

  return (
    <div className={styles.container}>
      <section className={styles.heading}>
        <div>
          <span className={styles.eyebrow}>RUNTIME OBSERVABILITY</span>
          <h1>
            Execution <span>Monitor.</span>
          </h1>
          <p>
            Submit objectives, initiate autonomous operations,
            inspect execution history and monitor runtime activity.
          </p>
        </div>

        <button
          className={styles.refreshButton}
          onClick={() => loadExecutions(true)}
          disabled={refreshing}
        >
          <span>↻</span>
          {refreshing ? "REFRESHING..." : "REFRESH DATA"}
        </button>
      </section>

      {/* NEW EXECUTION */}

      <section className={styles.historyPanel}>
        <div className={styles.historyHeader}>
          <div>
            <span className={styles.eyebrow}>AGENT OPERATIONS</span>
            <h2>New Execution</h2>
          </div>

          <span className={styles.recordCount}>
            {submitting ? "EXECUTING" : "READY"}
          </span>
        </div>

        <form className={styles.executionForm} onSubmit={handleExecute}>
          <label className={styles.formLabel}>
            EXECUTION OBJECTIVE
          </label>

          <textarea
            className={styles.objectiveInput}
            value={objective}
            onChange={(event) => setObjective(event.target.value)}
            placeholder="Describe the objective you want AETHER to accomplish..."
            rows={5}
            disabled={submitting}
          />

          <div className={styles.formControls}>
            <div className={styles.formField}>
              <label className={styles.formLabel}>
                EXECUTION MODE
              </label>

              <select
                className={styles.formSelect}
                value={executionMode}
                onChange={(event) => setExecutionMode(event.target.value)}
                disabled={submitting}
              >
                <option value="single">Single Agent</option>
                <option value="collaborative">Collaborative</option>
              </select>
            </div>

            {executionMode === "single" && (
              <div className={styles.formField}>
                <label className={styles.formLabel}>
                  SELECT AGENT
                </label>

                <select
                  className={styles.formSelect}
                  value={agentId}
                  onChange={(event) => setAgentId(event.target.value)}
                  disabled={submitting || agents.length === 0}
                >
                  {agents.length === 0 ? (
                    <option value="">No agents available</option>
                  ) : (
                    agents.map((agent) => (
                      <option key={agent.id} value={agent.id}>
                        {agent.name}
                      </option>
                    ))
                  )}
                </select>
              </div>
            )}
          </div>

          {submitError && (
            <p className={styles.formError}>{submitError}</p>
          )}

          <div className={styles.formFooter}>
            <span>
              AETHER CORE · AUTONOMOUS EXECUTION
            </span>

            <button
              type="submit"
              className={styles.executeButton}
              disabled={submitting || !objective.trim()}
            >
              {submitting ? "EXECUTING..." : "INITIATE EXECUTION →"}
            </button>
          </div>
        </form>
      </section>

      {/* EXECUTION STATISTICS */}

      <section className={styles.statsGrid}>
        <article className={styles.statCard}>
          <span>TOTAL EXECUTIONS</span>
          <strong>{executions.length}</strong>
          <small>Retrieved execution records</small>
        </article>

        <article className={styles.statCard}>
          <span>COMPLETED</span>
          <strong>{completed}</strong>
          <small>Successfully finished</small>
        </article>

        <article className={styles.statCard}>
          <span>RUNNING</span>
          <strong>{running}</strong>
          <small>Currently processing</small>
        </article>

        <article className={styles.statCard}>
          <span>FAILED</span>
          <strong>{failed}</strong>
          <small>Requires investigation</small>
        </article>
      </section>

      {/* PERFORMANCE */}

      <section className={styles.performancePanel}>
        <div>
          <span className={styles.eyebrow}>RUNTIME PERFORMANCE</span>
          <h2>Execution Overview</h2>
          <p>Average recorded execution duration</p>
        </div>

        <div className={styles.performanceValue}>
          <strong>
            {average}<span>{average === "—" ? "" : "s"}</span>
          </strong>
          <small>AVERAGE DURATION</small>
        </div>

        <div className={styles.performanceDivider} />

        <div className={styles.performanceMetric}>
          <span>COMPLETION RATE</span>
          <strong>
            {executions.length
              ? `${((completed / executions.length) * 100).toFixed(1)}%`
              : "—"}
          </strong>
        </div>

        <div className={styles.performanceMetric}>
          <span>ACTIVE EXECUTIONS</span>
          <strong>{running}</strong>
        </div>
      </section>

      {/* EXECUTION HISTORY */}

      <section className={styles.historyPanel}>
        <div className={styles.historyHeader}>
          <div>
            <span className={styles.eyebrow}>OPERATIONAL RECORDS</span>
            <h2>Execution History</h2>
          </div>

          <span className={styles.recordCount}>
            {executions.length} RECORDS
          </span>
        </div>

        {loading ? (
          <p>Loading execution records...</p>
        ) : error ? (
          <p>{error}</p>
        ) : executions.length === 0 ? (
          <p>No execution records available.</p>
        ) : (
          <div className={styles.tableWrapper}>
            <table className={styles.table}>
              <thead>
                <tr>
                  <th>EXECUTION</th>
                  <th>AGENT</th>
                  <th>TYPE</th>
                  <th>STATUS</th>
                  <th>DURATION</th>
                  <th>STARTED</th>
                  <th>ACTION</th>
                </tr>
              </thead>

              <tbody>
                {executions.map((execution) => {
                  const status = execution.status?.toLowerCase() ?? "";

                  return (
                    <tr key={execution.id}>
                      <td>
                        <strong className={styles.executionName}>
                          {execution.objective || "Agent Execution"}
                        </strong>
                        <span className={styles.executionId}>
                          {execution.id}
                        </span>
                      </td>

                      <td className={styles.agentName}>
                        {execution.agent_id || "Orchestrator"}
                      </td>

                      <td>
                        <span className={styles.typeBadge}>
                          {(execution.execution_mode || "SINGLE").toUpperCase()}
                        </span>
                      </td>

                      <td>
                        <span className={styles.statusBadge}>
                          <span
                            className={
                              status === "completed"
                                ? styles.completedDot
                                : status === "running"
                                  ? styles.runningDot
                                  : status === "failed"
                                    ? styles.failedDot
                                    : styles.pendingDot
                            }
                          />
                          {execution.status}
                        </span>
                      </td>

                      <td className={styles.duration}>
                        {getDuration(execution)}
                      </td>

                      <td className={styles.time}>
                        {formatTime(execution.created_at)}
                      </td>

                      <td>
                        <button
                          className={styles.refreshButton}
                          onClick={() => setSelected(execution)}
                        >
                          DETAILS
                        </button>

                        {status === "failed" && (
                          <button
                            className={styles.refreshButton}
                            disabled={retrying === execution.id}
                            onClick={() => handleRetry(execution.id)}
                          >
                            {retrying === execution.id
                              ? "RETRYING..."
                              : "RETRY"}
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        <div className={styles.historyFooter}>
          <span>DISPLAYING {executions.length} EXECUTIONS</span>
          <span>EXECUTION ENGINE · AETHER CORE</span>
        </div>
      </section>

      {/* EXECUTION INSPECTOR */}

      {selected && (
        <section className={styles.historyPanel}>
          <div className={styles.historyHeader}>
            <div>
              <span className={styles.eyebrow}>EXECUTION INSPECTOR</span>
              <h2>{selected.id}</h2>
            </div>

            <button
              className={styles.refreshButton}
              onClick={() => setSelected(null)}
            >
              CLOSE
            </button>
          </div>

          <pre
            style={{
              whiteSpace: "pre-wrap",
              overflowWrap: "anywhere",
              padding: "20px",
              background: "#171717",
              color: "#eee8dc",
              borderRadius: "8px",
            }}
          >
            {JSON.stringify(selected, null, 2)}
          </pre>
        </section>
      )}

      <footer className={styles.footer}>
        <span>AETHER EXECUTION MONITOR</span>
        <span>RUNTIME OBSERVABILITY · CORE SYSTEM</span>
      </footer>
    </div>
  );
}