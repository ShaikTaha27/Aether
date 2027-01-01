"use client";

import { useCallback, useEffect, useState } from "react";
import styles from "./page.module.css";
import { api } from "@/lib/api";

type Agent = {
  id: string;
  name: string;
  role: string;
};

type CollaborationResult = {
  collaboration_id?: string;
  [key: string]: unknown;
};

export default function CollaborationPage() {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [selectedAgentIds, setSelectedAgentIds] = useState<string[]>([]);
  const [objective, setObjective] = useState("");
  const [collaborationId, setCollaborationId] = useState("");
  const [result, setResult] = useState<unknown>(null);
  const [findings, setFindings] = useState<unknown>(null);

  const [loading, setLoading] = useState(true);
  const [executing, setExecuting] = useState(false);
  const [error, setError] = useState("");

  const loadAgents = useCallback(async () => {
    try {
      setError("");

      const response = await api.collaborationAgents();

      const data = Array.isArray(response)
        ? response
        : response.agents ?? [];

      setAgents(data);
      setSelectedAgentIds((previous) => {
        const validIds = previous.filter((id) =>
          data.some((agent) => agent.id === id)
        );

        return validIds.length > 0
          ? validIds
          : data.map((agent) => agent.id);
      });
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load collaboration agents."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAgents();
  }, [loadAgents]);

  function toggleAgent(agentId: string) {
    setSelectedAgentIds((previous) =>
      previous.includes(agentId)
        ? previous.filter((id) => id !== agentId)
        : [...previous, agentId]
    );
  }

  function selectAllAgents() {
    setSelectedAgentIds(agents.map((agent) => agent.id));
  }

  function clearAgentSelection() {
    setSelectedAgentIds([]);
  }

  async function handleExecution(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!objective.trim() || selectedAgentIds.length === 0) return;

    try {
      setExecuting(true);
      setError("");
      setResult(null);
      setFindings(null);

      const id = crypto.randomUUID();

      const response = await api.executeCollaboration({
        objective: objective.trim(),
        collaboration_id: id,
        selected_agent_ids: selectedAgentIds,
      });

      const executionResult = response as CollaborationResult;
      const actualId = executionResult.collaboration_id ?? id;

      setCollaborationId(actualId);
      setResult(response);

      const findingsResponse = await api.collaborationFindings(actualId);
      setFindings(findingsResponse);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Collaborative execution failed."
      );
    } finally {
      setExecuting(false);
    }
  }

  return (
    <div className={styles.container}>
      <section className={styles.heading}>
        <div>
          <span className={styles.eyebrow}>
            MULTI-AGENT ORCHESTRATION
          </span>

          <h1>
            Agent <span>Collaboration.</span>
          </h1>

          <p>
            Observe agent coordination, task delegation,
            inter-agent communication and collaborative execution.
          </p>
        </div>

        <div className={styles.networkStatus}>
          <span className={styles.networkDot} />
          COLLABORATION NETWORK
        </div>
      </section>

      <section className={styles.statsGrid}>
        <article className={styles.statCard}>
          <span>REGISTERED AGENTS</span>
          <strong>{String(agents.length).padStart(2, "0")}</strong>
          <small>Available participants</small>
        </article>

        <article className={styles.statCard}>
          <span>COLLABORATION STATUS</span>
          <strong>{executing ? "01" : "00"}</strong>
          <small>Currently executing</small>
        </article>

        <article className={styles.statCard}>
          <span>EXECUTION RESULTS</span>
          <strong>{result ? "01" : "00"}</strong>
          <small>Results in this session</small>
        </article>

        <article className={styles.statCard}>
          <span>SHARED FINDINGS</span>
          <strong>{findings ? "01" : "00"}</strong>
          <small>Retrieved finding sets</small>
        </article>
      </section>

      <section className={styles.workspace}>
        <div className={styles.networkPanel}>
          <div className={styles.panelHeader}>
            <div>
              <span className={styles.eyebrow}>AGENT TOPOLOGY</span>
              <h2>Collaboration Network</h2>
            </div>

            <span className={styles.panelBadge}>
              {agents.length} NODES
            </span>
          </div>

          <div className={styles.networkCanvas}>
            <div className={`${styles.connection} ${styles.connectionOne}`} />
            <div className={`${styles.connection} ${styles.connectionTwo}`} />
            <div className={`${styles.connection} ${styles.connectionThree}`} />
            <div className={`${styles.connection} ${styles.connectionFour}`} />

            <div className={styles.centralNode}>
              <span>A</span>
              <small>AETHER</small>
              <strong>ORCHESTRATOR</strong>
            </div>

            {agents.slice(0, 4).map((agent, index) => (
              <div
                key={agent.id}
                className={`${styles.agentNode} ${styles[`node${index + 1}`]}`}
              >
                <div className={styles.nodeIcon}>
                  {["⌕", "⌘", "⌁", "◈"][index]}
                </div>

                <strong>{agent.name}</strong>
                <span>{agent.id}</span>
              </div>
            ))}
          </div>

          <div className={styles.networkLegend}>
            <span>
              <i className={styles.activeLegend} />
              Registered Agent
            </span>

            <span>
              <i className={styles.connectionLegend} />
              Collaboration Link
            </span>
          </div>
        </div>

        <div className={styles.agentPanel}>
          <div className={styles.panelHeader}>
            <div>
              <span className={styles.eyebrow}>
                NETWORK PARTICIPANTS
              </span>
              <h2>Connected Agents</h2>
            </div>
          </div>

          <div className={styles.agentList}>
            {loading ? (
              <p>Loading agents...</p>
            ) : agents.length === 0 ? (
              <p>No registered collaboration agents.</p>
            ) : (
              agents.map((agent, index) => (
                <div className={styles.agentRow} key={agent.id}>
                  <div className={styles.agentIcon}>
                    {["⌕", "⌘", "⌁", "◈"][index % 4]}
                  </div>

                  <div className={styles.agentInfo}>
                    <strong>{agent.name}</strong>
                    <span>{agent.role}</span>
                  </div>

                  <div className={styles.agentState}>
                    <i className={styles.activeDot} />
                    <span>REGISTERED</span>
                  </div>
                </div>
              ))
            )}
          </div>

          <div className={styles.agentPanelFooter}>
            <span>REGISTERED PARTICIPANTS</span>
            <strong>{String(agents.length).padStart(2, "0")}</strong>
          </div>
        </div>
      </section>

      <section className={styles.communicationPanel}>
        <div className={styles.panelHeader}>
          <div>
            <span className={styles.eyebrow}>
              COLLABORATIVE EXECUTION
            </span>
            <h2>Launch Collaboration</h2>
          </div>

          <span className={styles.panelBadge}>
            {executing ? "EXECUTING" : "READY"}
          </span>
        </div>

        <form
          onSubmit={handleExecution}
          className={styles.collaborationForm}
        >
          <textarea
            className={styles.objectiveInput}
            value={objective}
            onChange={(event) => setObjective(event.target.value)}
            placeholder="Describe the objective for your agents..."
            rows={4}
            disabled={executing}
          />

          <div className={styles.selectionHeader}>
            <div>
              <span className={styles.eyebrow}>
                PARTICIPANT CONFIGURATION
              </span>
              <h3>Select Collaboration Agents</h3>
              <p>
                Choose which registered agents can participate.
              </p>
            </div>

            <span className={styles.panelBadge}>
              {selectedAgentIds.length} / {agents.length} SELECTED
            </span>
          </div>

          <div className={styles.selectionActions}>
            <button
              type="button"
              onClick={selectAllAgents}
              disabled={executing || loading || agents.length === 0}
            >
              SELECT ALL
            </button>

            <button
              type="button"
              onClick={clearAgentSelection}
              disabled={executing || selectedAgentIds.length === 0}
            >
              CLEAR ALL
            </button>
          </div>

          <div className={styles.selectionGrid}>
            {agents.map((agent) => {
              const selected = selectedAgentIds.includes(agent.id);

              return (
                <label
                  key={agent.id}
                  className={`${styles.selectionCard} ${
                    selected ? styles.selectedAgent : ""
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={selected}
                    onChange={() => toggleAgent(agent.id)}
                    disabled={executing}
                  />

                  <div>
                    <strong>{agent.name}</strong>
                    <span>{agent.role}</span>
                    <small>{agent.id}</small>
                  </div>

                  <span className={styles.selectionIndicator}>
                    {selected ? "SELECTED" : "AVAILABLE"}
                  </span>
                </label>
              );
            })}
          </div>

          <button
            type="submit"
            className={styles.launchButton}
            disabled={
              executing ||
              !objective.trim() ||
              selectedAgentIds.length === 0 ||
              loading
            }
          >
            {executing
              ? "EXECUTING..."
              : "INITIATE COLLABORATION →"}
          </button>
        </form>

        {error && (
          <p className={styles.executionError}>
            {error}
          </p>
        )}

        {result !== null && (
          <div className={styles.executionOutput}>
            <h3>Execution Result</h3>

            <pre>
              {JSON.stringify(result, null, 2)}
            </pre>

            <p>
              Collaboration ID: {collaborationId}
            </p>
          </div>
        )}

        {findings !== null && (
          <div className={styles.executionOutput}>
            <h3>Shared Findings</h3>

            <pre>
              {JSON.stringify(findings, null, 2)}
            </pre>
          </div>
        )}
      </section>

      <footer className={styles.footer}>
        <span>AETHER COLLABORATION CENTER</span>
        <span>DISTRIBUTED INTELLIGENCE · CORE SYSTEM</span>
      </footer>
    </div>
  );
}