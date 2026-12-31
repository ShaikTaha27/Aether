"use client";

import { useCallback, useEffect, useState } from "react";
import styles from "./page.module.css";
import { api } from "@/lib/api";

type Data = Record<string, unknown>;

type Provider = {
  name: string;
  metrics: Data;
};

const components = [
  {
    name: "Model Router",
    description: "Routes tasks to registered models based on task requirements.",
    icon: "⌁",
    detail: "Task-based model selection",
  },
  {
    name: "Provider Manager",
    description: "Manages model providers and fallback execution.",
    icon: "◈",
    detail: "Provider management",
  },
  {
    name: "Rate Limiter",
    description: "Controls request frequency and concurrent executions.",
    icon: "◷",
    detail: "Request throttling",
  },
  {
    name: "Cost Tracker",
    description: "Calculates estimated model costs from token usage.",
    icon: "◇",
    detail: "Token-based accounting",
  },
  {
    name: "Infrastructure Monitor",
    description: "Collects provider performance and request metrics.",
    icon: "◎",
    detail: "Runtime monitoring",
  },
];

function asObject(value: unknown): Data {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? value as Data
    : {};
}

function getNumber(data: Data, keys: string[]): number | null {
  for (const key of keys) {
    const value = data[key];

    if (typeof value === "number" && Number.isFinite(value)) {
      return value;
    }
  }

  return null;
}

function formatNumber(value: number | null, decimals = 0) {
  return value === null ? "—" : value.toLocaleString(undefined, {
    maximumFractionDigits: decimals,
    minimumFractionDigits: decimals,
  });
}

function formatCost(value: number | null) {
  return value === null
    ? "—"
    : `$${value.toFixed(4)}`;
}

function getProviders(value: unknown): Provider[] {
  if (Array.isArray(value)) {
    return value.map((item, index) => {
      const metrics = asObject(item);

      return {
        name: String(metrics.provider ?? metrics.name ?? `Provider ${index + 1}`),
        metrics,
      };
    });
  }

  const data = asObject(value);

  return Object.entries(data).map(([name, metrics]) => ({
    name,
    metrics: asObject(metrics),
  }));
}

export default function InfrastructurePage() {
  const [summary, setSummary] = useState<Data>({});
  const [providers, setProviders] = useState<Provider[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  const loadInfrastructure = useCallback(async (manual = false) => {
    try {
      if (manual) setRefreshing(true);
      else setLoading(true);

      setError("");

      const response = asObject(await api.infrastructure());

      setSummary(asObject(response.summary));
      setProviders(getProviders(response.providers));
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to retrieve infrastructure metrics."
      );
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadInfrastructure();
  }, [loadInfrastructure]);

  const totalRequests = getNumber(summary, [
    "total_requests",
    "requests",
    "request_count",
  ]);

  const totalTokens = getNumber(summary, [
    "total_tokens",
    "tokens",
    "token_usage",
  ]);

  const totalCost = getNumber(summary, [
    "total_cost",
    "estimated_cost",
    "cost",
  ]);

  const averageLatency = getNumber(summary, [
    "average_latency",
    "avg_latency",
    "average_duration",
  ]);

  return (
    <div className={styles.container}>
      <div className={styles.heading}>
        <div>
          <div className={styles.eyebrow}>
            SYSTEM CORE / AI INFRASTRUCTURE
          </div>

          <h1>Infrastructure</h1>

          <p>
            Monitor model providers, intelligent routing, resource consumption,
            and the operational health of AETHER's AI infrastructure.
          </p>
        </div>

        <button
          className={styles.refreshButton}
          onClick={() => loadInfrastructure(true)}
          disabled={refreshing}
        >
          {refreshing ? "REFRESHING..." : "↻ REFRESH DATA"}
        </button>
      </div>

      {error && <p>{error}</p>}

      <section className={styles.statsGrid}>
        <div className={styles.statCard}>
          <div className={styles.statTop}>
            <span>MODEL REQUESTS</span>
            <span className={styles.statIcon}>⌁</span>
          </div>

          <div className={styles.statValue}>
            {loading ? "..." : formatNumber(totalRequests)}
          </div>

          <div className={styles.statFooter}>
            Recorded model requests
          </div>
        </div>

        <div className={styles.statCard}>
          <div className={styles.statTop}>
            <span>TOKEN CONSUMPTION</span>
            <span className={styles.statIcon}>◈</span>
          </div>

          <div className={styles.statValue}>
            {loading ? "..." : formatNumber(totalTokens)}
          </div>

          <div className={styles.statFooter}>
            Recorded token usage
          </div>
        </div>

        <div className={styles.statCard}>
          <div className={styles.statTop}>
            <span>ESTIMATED COST</span>
            <span className={styles.statIcon}>◇</span>
          </div>

          <div className={styles.statValue}>
            {loading ? "..." : formatCost(totalCost)}
          </div>

          <div className={styles.statFooter}>
            Estimated model expenditure
          </div>
        </div>

        <div className={styles.statCard}>
          <div className={styles.statTop}>
            <span>AVERAGE LATENCY</span>
            <span className={styles.statIcon}>◷</span>
          </div>

          <div className={styles.statValue}>
            {loading
              ? "..."
              : averageLatency === null
                ? "—"
                : `${averageLatency.toFixed(2)}s`}
          </div>

          <div className={styles.statFooter}>
            Average recorded response time
          </div>
        </div>
      </section>

      <section className={styles.providersSection}>
        <div className={styles.sectionHeading}>
          <div>
            <h2>Model Providers</h2>
            <p>
              Providers with recorded runtime activity.
            </p>
          </div>

          <span className={styles.countBadge}>
            {providers.length.toString().padStart(2, "0")} PROVIDERS
          </span>
        </div>

        <div className={styles.providerGrid}>
          {loading ? (
            <p>Loading provider metrics...</p>
          ) : providers.length === 0 ? (
            <p>No provider metrics recorded yet.</p>
          ) : (
            providers.map((provider) => {
              const requests = getNumber(provider.metrics, [
                "total_requests",
                "requests",
                "request_count",
              ]);

              const latency = getNumber(provider.metrics, [
                "average_latency",
                "avg_latency",
                "average_duration",
              ]);

              return (
                <article
                  className={styles.providerCard}
                  key={provider.name}
                >
                  <div className={styles.providerTop}>
                    <div className={styles.providerIcon}>◈</div>

                    <span className={styles.availableBadge}>
                      <span />
                      RECORDED
                    </span>
                  </div>

                  <span className={styles.providerType}>
                    REGISTERED PROVIDER
                  </span>

                  <h3>{provider.name}</h3>

                  <p className={styles.modelName}>
                    Runtime provider metrics
                  </p>

                  <div className={styles.providerMetrics}>
                    <div>
                      <span>REQUESTS</span>
                      <strong>{formatNumber(requests)}</strong>
                    </div>

                    <div>
                      <span>AVG. LATENCY</span>
                      <strong>
                        {latency === null
                          ? "—"
                          : `${latency.toFixed(2)}s`}
                      </strong>
                    </div>
                  </div>
                </article>
              );
            })
          )}
        </div>
      </section>

      <section className={styles.usageSection}>
        <div className={styles.sectionHeading}>
          <div>
            <h2>Provider Metrics</h2>
            <p>
              Detailed metrics returned by the infrastructure monitor.
            </p>
          </div>

          <span className={styles.countBadge}>
            LIVE METRICS
          </span>
        </div>

        <div className={styles.usagePanel}>
          {providers.length === 0 ? (
            <p>No provider metrics available.</p>
          ) : (
            providers.map((provider) => (
              <div className={styles.usageRow} key={provider.name}>
                <div className={styles.usageIdentity}>
                  <strong>{provider.name}</strong>
                  <span>Provider</span>
                </div>

                <div className={styles.usageBarContainer}>
                  <div className={styles.usageTrack}>
                    <div
                      className={styles.usageBar}
                      style={{
                        width: `${
                          totalRequests && totalRequests > 0
                            ? Math.min(
                                100,
                                ((getNumber(provider.metrics, [
                                  "total_requests",
                                  "requests",
                                  "request_count",
                                ]) ?? 0) / totalRequests) * 100
                              )
                            : 0
                        }%`,
                      }}
                    />
                  </div>

                  <span>
                    {formatNumber(
                      getNumber(provider.metrics, [
                        "total_requests",
                        "requests",
                        "request_count",
                      ])
                    )}{" "}
                    requests
                  </span>
                </div>

                <strong className={styles.usageCost}>
                  {formatCost(
                    getNumber(provider.metrics, [
                      "total_cost",
                      "estimated_cost",
                      "cost",
                    ])
                  )}
                </strong>
              </div>
            ))
          )}
        </div>
      </section>

      <section className={styles.componentsSection}>
        <div className={styles.sectionHeading}>
          <div>
            <h2>Infrastructure Components</h2>
            <p>
              Core services responsible for AI execution and resource management.
            </p>
          </div>

          <span className={styles.countBadge}>
            {components.length.toString().padStart(2, "0")} COMPONENTS
          </span>
        </div>

        <div className={styles.componentGrid}>
          {components.map((component) => (
            <article
              className={styles.componentCard}
              key={component.name}
            >
              <div className={styles.componentTop}>
                <div className={styles.componentIcon}>
                  {component.icon}
                </div>

                <span className={styles.componentStatus}>
                  <span />
                  CONFIGURED
                </span>
              </div>

              <h3>{component.name}</h3>
              <p>{component.description}</p>

              <div className={styles.componentFooter}>
                <span>{component.detail}</span>
                <span>CORE SERVICE</span>
              </div>
            </article>
          ))}
        </div>
      </section>

      <div className={styles.disclaimer}>
        <span>◈</span>
        Metrics reflect data currently recorded by AETHER's infrastructure
        monitor. Unavailable metrics are displayed as — rather than estimated.
      </div>
    </div>
  );
}
