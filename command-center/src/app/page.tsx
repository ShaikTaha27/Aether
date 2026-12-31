"use client";

import { useEffect, useState } from "react";
import styles from "./page.module.css";
import { api } from "@/lib/api";

interface Agent {
  id: string;
  name: string;
  role: string;
}

interface Execution {
  id: string;
  status: string;
  objective?: string;
  agent_id?: string;
  created_at?: string;
  updated_at?: string;
}

export default function Home() {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [executions, setExecutions] = useState<Execution[]>([]);
  const [connected, setConnected] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadDashboard() {
      try {
        const [agentData, executionData] = await Promise.all([
          api.agents(),
          api.executions(100),
        ]);

        const agentList = Array.isArray(agentData)
          ? agentData
          : (agentData as { agents?: Agent[] }).agents ?? [];

        const executionList = Array.isArray(executionData)
          ? executionData
          : (executionData as { executions?: Execution[] }).executions ?? [];

        setAgents(agentList as Agent[]);
        setExecutions(executionList as Execution[]);
        setConnected(true);
      } catch (error) {
        console.error("Dashboard loading failed:", error);
        setConnected(false);
      } finally {
        setLoading(false);
      }
    }

    loadDashboard();
  }, []);

  const completed = executions.filter(
    (execution) => execution.status?.toLowerCase().includes("completed")
  ).length;

  const failed = executions.filter(
    (execution) => execution.status?.toLowerCase().includes("failed")
  ).length;

  const completionRate =
    executions.length > 0
      ? ((completed / executions.length) * 100).toFixed(1)
      : "—";

  const recentExecutions = [...executions]
    .sort(
      (a, b) =>
        new Date(b.created_at ?? 0).getTime() -
        new Date(a.created_at ?? 0).getTime()
    )
    .slice(0, 4);

  function formatTime(value?: string) {
    if (!value) return "TIME UNAVAILABLE";

    return new Date(value).toLocaleString();
  }

  return (
    <div className={styles.dashboard}>
      <section className={styles.welcome}>
        <div>
          <span className={styles.eyebrow}>
            AUTONOMOUS INTELLIGENCE PLATFORM
          </span>

          <h2>
            System <span>Overview.</span>
          </h2>

          <p>
            Monitor intelligence, coordinate agents and oversee
            system operations from one place.
          </p>
        </div>

        <div className={styles.dateCard}>
          <span>PLATFORM</span>
          <strong>AETHER COMMAND CENTER</strong>

          <span className={styles.dateStatus}>
            <span className={styles.liveDot} />
            {loading
              ? "CONNECTING"
              : connected
                ? "CONNECTED"
                : "API UNAVAILABLE"}
          </span>
        </div>
      </section>

      <section className={styles.metricsGrid}>
        {[
          {
            label: "REGISTERED AGENTS",
            value: loading ? "—" : String(agents.length).padStart(2, "0"),
            detail: "Agents in the registry",
            symbol: "◈",
          },
          {
            label: "TOTAL EXECUTIONS",
            value: loading ? "—" : String(executions.length),
            detail: "Recorded executions",
            symbol: "⌘",
          },
          {
            label: "COMPLETED EXECUTIONS",
            value: loading ? "—" : String(completed),
            detail: "Successfully completed",
            symbol: "✓",
          },
          {
            label: "COMPLETION RATE",
            value: loading ? "—" : `${completionRate}${completionRate !== "—" ? "%" : ""}`,
            detail: `${failed} failed executions`,
            symbol: "◉",
          },
        ].map((metric, index) => (
          <article className={styles.metricCard} key={metric.label}>
            <div className={styles.metricTop}>
              <span>{metric.label}</span>
              <span className={styles.metricSymbol}>
                {metric.symbol}
              </span>
            </div>

            <div className={styles.metricValue}>{metric.value}</div>

            <div className={styles.metricDetail}>
              <span className={styles.goldText}>—</span>
              {metric.detail}
            </div>
          </article>
        ))}
      </section>

      <section className={styles.operationsGrid}>
        <article className={styles.panel}>
          <div className={styles.panelHeader}>
            <div>
              <span className={styles.eyebrow}>AGENT ECOSYSTEM</span>
              <h3>Agent Operations</h3>
            </div>

            <a href="/agents" className={styles.viewLink}>
              VIEW ALL <span>↗</span>
            </a>
          </div>

          <div className={styles.agentList}>
            {loading ? (
              <p>Loading agents...</p>
            ) : agents.length === 0 ? (
              <p>No registered agents found.</p>
            ) : (
              agents.slice(0, 4).map((agent) => (
                <div className={styles.agentRow} key={agent.id}>
                  <div className={styles.agentIdentity}>
                    <div className={styles.agentAvatar}>◈</div>

                    <div>
                      <strong>{agent.name}</strong>
                      <span>{agent.role}</span>
                    </div>
                  </div>

                  <div className={styles.agentStatus}>
                    <span className={styles.statusActive} />
                    REGISTERED
                  </div>
                </div>
              ))
            )}
          </div>
        </article>

        <article className={styles.panel}>
          <div className={styles.panelHeader}>
            <div>
              <span className={styles.eyebrow}>SYSTEM TELEMETRY</span>
              <h3>Recent Activity</h3>
            </div>

            <span className={styles.activityCount}>
              LATEST EXECUTIONS
            </span>
          </div>

          <div className={styles.activityList}>
            {loading ? (
              <p>Loading activity...</p>
            ) : recentExecutions.length === 0 ? (
              <p>No execution activity recorded.</p>
            ) : (
              recentExecutions.map((execution, index) => (
                <div className={styles.activityRow} key={execution.id}>
                  <div className={styles.activityTimeline}>
                    <span className={styles.activityDot} />

                    {index !== recentExecutions.length - 1 && (
                      <span className={styles.timelineLine} />
                    )}
                  </div>

                  <div className={styles.activityContent}>
                    <strong>
                      {execution.objective || "Agent execution"}
                    </strong>

                    <div>
                      <span>
                        {execution.status?.toUpperCase() ?? "UNKNOWN"}
                      </span>

                      <span className={styles.activityTime}>
                        {formatTime(execution.created_at)}
                      </span>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </article>
      </section>

      <footer className={styles.dashboardFooter}>
        <span>AETHER INTELLIGENCE SYSTEM</span>
        <span>BUILT FOR AUTONOMOUS OPERATIONS</span>
      </footer>
    </div>
  );
}