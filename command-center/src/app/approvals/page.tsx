"use client";

import { useCallback, useEffect, useState } from "react";
import styles from "./page.module.css";
import { api } from "@/lib/api";

type Approval = {
  id: string;
  agent_id: string;
  tool_name: string;
  arguments: Record<string, unknown>;
  status: string;
  created_at: string;
};

export default function ApprovalsPage() {
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [processing, setProcessing] = useState<string | null>(null);

  const loadApprovals = useCallback(async () => {
    try {
      setError("");
      const response = await api.approvals();
      setApprovals(Array.isArray(response) ? response as Approval[] : []);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load approvals."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadApprovals();
  }, [loadApprovals]);

  async function handleDecision(
    requestId: string,
    decision: "approve" | "reject"
  ) {
    try {
      setProcessing(requestId);
      setError("");

      if (decision === "approve") {
        await api.approve(requestId);
      } else {
        await api.reject(requestId);
      }

      await loadApprovals();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to process decision."
      );
    } finally {
      setProcessing(null);
    }
  }

  const pendingCount = approvals.filter(
    (item) => item.status === "pending"
  ).length;

  return (
    <div className={styles.container}>
      <div className={styles.heading}>
        <div>
          <div className={styles.eyebrow}>
            GOVERNANCE / HUMAN OVERSIGHT
          </div>
          <h1>Approval Center</h1>
          <p>
            Review agent requests, authorize sensitive operations, and maintain
            control over autonomous execution.
          </p>
        </div>

        <div className={styles.securityBadge}>
          <span>◈</span>
          GOVERNANCE ACTIVE
        </div>
      </div>

      <section className={styles.statsGrid}>
        <div className={styles.statCard}>
          <div className={styles.statTop}>
            <span>PENDING REQUESTS</span>
            <span className={styles.statIcon}>◷</span>
          </div>
          <div className={styles.statValue}>
            {String(pendingCount).padStart(2, "0")}
          </div>
          <div className={styles.statFooter}>Awaiting human review</div>
        </div>

        <div className={styles.statCard}>
          <div className={styles.statTop}>
            <span>TOTAL REQUESTS</span>
            <span className={styles.statIcon}>◈</span>
          </div>
          <div className={styles.statValue}>
            {String(approvals.length).padStart(2, "0")}
          </div>
          <div className={styles.statFooter}>Currently tracked requests</div>
        </div>

        <div className={styles.statCard}>
          <div className={styles.statTop}>
            <span>REGISTERED TOOLS</span>
            <span className={styles.statIcon}>⌘</span>
          </div>
          <div className={styles.statValue}>
            {new Set(approvals.map((item) => item.tool_name)).size
              .toString()
              .padStart(2, "0")}
          </div>
          <div className={styles.statFooter}>Tools with approval requests</div>
        </div>

        <div className={styles.statCard}>
          <div className={styles.statTop}>
            <span>AGENTS INVOLVED</span>
            <span className={styles.statIcon}>⌁</span>
          </div>
          <div className={styles.statValue}>
            {new Set(approvals.map((item) => item.agent_id)).size
              .toString()
              .padStart(2, "0")}
          </div>
          <div className={styles.statFooter}>Agents requesting authorization</div>
        </div>
      </section>

      <section className={styles.requestsSection}>
        <div className={styles.sectionHeading}>
          <div>
            <h2>Approval Requests</h2>
            <p>
              Review and manage operations requiring human authorization.
            </p>
          </div>

          <div className={styles.filterBadge}>PENDING REQUESTS</div>
        </div>

        {loading ? (
          <div className={styles.requestList}>
            <p>Loading approval requests...</p>
          </div>
        ) : error ? (
          <div className={styles.requestList}>
            <p>{error}</p>
            <button onClick={loadApprovals}>Retry</button>
          </div>
        ) : approvals.length === 0 ? (
          <div className={styles.requestList}>
            <p>No approval requests currently require attention.</p>
          </div>
        ) : (
          <div className={styles.requestList}>
            {approvals.map((approval) => (
              <article className={styles.requestCard} key={approval.id}>
                <div className={styles.requestMain}>
                  <div className={styles.requestIcon}>◈</div>

                  <div className={styles.requestInfo}>
                    <div className={styles.requestMeta}>
                      <span className={styles.requestId}>
                        {approval.id}
                      </span>
                      <span className={styles.category}>
                        {approval.tool_name}
                      </span>
                    </div>

                    <h3>{approval.tool_name}</h3>

                    <p>
                      Agent {approval.agent_id} requests authorization
                      to execute this tool.
                    </p>

                    <div className={styles.requestDetails}>
                      <span>
                        AGENT: <strong>{approval.agent_id}</strong>
                      </span>
                      <span>
                        TOOL: <strong>{approval.tool_name}</strong>
                      </span>
                      <span>
                        {new Date(approval.created_at).toLocaleString()}
                      </span>
                    </div>

                    <pre>
                      {JSON.stringify(approval.arguments, null, 2)}
                    </pre>
                  </div>
                </div>

                <div className={styles.requestActions}>
                  <span className={`${styles.statusBadge} ${styles.pending}`}>
                    {approval.status.toUpperCase()}
                  </span>

                  {approval.status === "pending" && (
                    <div className={styles.actionButtons}>
                      <button
                        className={styles.rejectButton}
                        disabled={processing === approval.id}
                        onClick={() => handleDecision(approval.id, "reject")}
                      >
                        {processing === approval.id ? "Processing..." : "Reject"}
                      </button>

                      <button
                        className={styles.approveButton}
                        disabled={processing === approval.id}
                        onClick={() => handleDecision(approval.id, "approve")}
                      >
                        {processing === approval.id ? "Processing..." : "Approve"}
                      </button>
                    </div>
                  )}
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      <div className={styles.disclaimer}>
        <span>◈</span>
        Live approval requests from AETHER Governance.
      </div>
    </div>
  );
}
