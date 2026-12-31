"use client";

import { useEffect, useState } from "react";
import styles from "./page.module.css";
import { api } from "@/lib/api";

type Agent = {
  id: string;
  name: string;
  role: string;
  objective: string;
  instructions: string;
  skills: string[];
  tools: string[];
  permissions: string[];
  approval_required_tools: string[];
  model: string;
};

type AgentPayload = Omit<Agent, "id">;

const emptyForm: AgentPayload = {
  name: "",
  role: "",
  objective: "",
  instructions: "",
  skills: [],
  tools: [],
  permissions: [],
  approval_required_tools: [],
  model: "gpt-4o-mini",
};

function parseList(value: string): string[] {
  return value
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
}

export default function AgentsPage() {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [editingAgent, setEditingAgent] = useState<Agent | null>(null);
  const [form, setForm] = useState<AgentPayload>(emptyForm);

  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState("");
  const [success, setSuccess] = useState("");

  async function loadAgents() {
    try {
      setLoading(true);
      setError("");

      const data = await api.agents();
      setAgents(data);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load agents."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadAgents();
  }, []);

  function openCreateModal() {
    setEditingAgent(null);
    setForm({ ...emptyForm });
    setFormError("");
    setModalOpen(true);
  }

  function openEditModal(agent: Agent) {
    setEditingAgent(agent);

    setForm({
      name: agent.name,
      role: agent.role,
      objective: agent.objective,
      instructions: agent.instructions,
      skills: agent.skills ?? [],
      tools: agent.tools ?? [],
      permissions: agent.permissions ?? [],
      approval_required_tools: agent.approval_required_tools ?? [],
      model: agent.model || "gpt-4o-mini",
    });

    setFormError("");
    setModalOpen(true);
  }

  function updateField(
    field: keyof AgentPayload,
    value: string
  ) {
    setForm((previous) => ({
      ...previous,
      [field]: value,
    }));
  }

  async function saveAgent(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    setFormError("");
    setSuccess("");

    if (
      !form.name.trim() ||
      !form.role.trim() ||
      !form.objective.trim() ||
      !form.instructions.trim()
    ) {
      setFormError("Please complete all required fields.");
      return;
    }

    const payload: AgentPayload = {
      ...form,
      name: form.name.trim(),
      role: form.role.trim(),
      objective: form.objective.trim(),
      instructions: form.instructions.trim(),
    };

    try {
      setSaving(true);

      if (editingAgent) {
        await api.updateAgent(editingAgent.id, payload);
        setSuccess("Agent configuration updated successfully.");
      } else {
        await api.createAgent(payload);
        setSuccess("Agent registered successfully.");
      }

      setModalOpen(false);
      setEditingAgent(null);
      setForm({ ...emptyForm });

      await loadAgents();
    } catch (err) {
      setFormError(
        err instanceof Error ? err.message : "Unable to save agent."
      );
    } finally {
      setSaving(false);
    }
  }

  const totalAgents = agents.length;

  const totalSkills = agents.reduce(
    (total, agent) => total + (agent.skills?.length ?? 0),
    0
  );

  const totalTools = agents.reduce(
    (total, agent) => total + (agent.tools?.length ?? 0),
    0
  );

  const approvalTools = agents.reduce(
    (total, agent) =>
      total + (agent.approval_required_tools?.length ?? 0),
    0
  );

  return (
    <div className={styles.container}>
      <section className={styles.heading}>
        <div>
          <span className={styles.eyebrow}>INTELLIGENCE ECOSYSTEM</span>

          <h1>
            Agent <span>Registry.</span>
          </h1>

          <p>
            Manage autonomous agents, inspect their capabilities
            and oversee their operational configuration.
          </p>
        </div>

        <button
          className={styles.createButton}
          onClick={openCreateModal}
          type="button"
        >
          <span>＋</span> CREATE AGENT
        </button>
      </section>

      {success && (
        <div className={styles.successBanner}>
          {success}
          <button onClick={() => setSuccess("")}>×</button>
        </div>
      )}

      <section className={styles.statsGrid}>
        <article className={styles.statCard}>
          <span>REGISTERED AGENTS</span>
          <strong>{String(totalAgents).padStart(2, "0")}</strong>
          <small>Agents in registry</small>
        </article>

        <article className={styles.statCard}>
          <span>AVAILABLE SKILLS</span>
          <strong>{String(totalSkills).padStart(2, "0")}</strong>
          <small>Registered agent skills</small>
        </article>

        <article className={styles.statCard}>
          <span>CONNECTED TOOLS</span>
          <strong>{String(totalTools).padStart(2, "0")}</strong>
          <small>Agent tool assignments</small>
        </article>

        <article className={styles.statCard}>
          <span>APPROVAL CONTROLS</span>
          <strong>{String(approvalTools).padStart(2, "0")}</strong>
          <small>Tools requiring approval</small>
        </article>
      </section>

      <section className={styles.registry}>
        <div className={styles.registryHeader}>
          <div>
            <span className={styles.eyebrow}>AGENT DIRECTORY</span>
            <h2>Registered Agents</h2>
          </div>

          <span className={styles.agentCount}>
            {String(totalAgents).padStart(2, "0")} AGENTS
          </span>
        </div>

        {loading ? (
          <div className={styles.agentGrid}>
            <p>Connecting to agent registry...</p>
          </div>
        ) : error ? (
          <div className={styles.agentGrid}>
            <p>Unable to retrieve agents: {error}</p>
            <button onClick={loadAgents} className={styles.secondaryButton}>
              RETRY
            </button>
          </div>
        ) : agents.length === 0 ? (
          <div className={styles.emptyState}>
            <span>◈</span>
            <h3>No registered agents</h3>
            <p>Create your first autonomous agent to populate the registry.</p>
            <button
              className={styles.createButton}
              onClick={openCreateModal}
              type="button"
            >
              ＋ CREATE AGENT
            </button>
          </div>
        ) : (
          <div className={styles.agentGrid}>
            {agents.map((agent, index) => (
              <article className={styles.agentCard} key={agent.id}>
                <div className={styles.cardTop}>
                  <div className={styles.agentIcon}>
                    {["⌕", "⌘", "⌁", "◈"][index % 4]}
                  </div>

                  <span className={styles.agentId}>{agent.id}</span>
                </div>

                <div className={styles.agentInfo}>
                  <span className={styles.agentType}>
                    {agent.role?.toUpperCase() || "AUTONOMOUS AGENT"}
                  </span>

                  <h3>{agent.name}</h3>

                  <span className={styles.agentRole}>{agent.model}</span>

                  <p>{agent.objective}</p>
                </div>

                <div className={styles.capabilities}>
                  {(agent.skills ?? []).map((skill) => (
                    <span key={skill}>{skill}</span>
                  ))}
                </div>

                <div className={styles.cardFooter}>
                  <div className={styles.status}>
                    <span className={styles.activeStatus} />
                    REGISTERED
                  </div>

                  <span className={styles.taskCount}>
                    {(agent.tools ?? []).length} TOOLS
                  </span>

                  <button
                    type="button"
                    className={styles.editButton}
                    onClick={() => openEditModal(agent)}
                  >
                    EDIT ↗
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      {modalOpen && (
        <div
          className={styles.modalOverlay}
          onMouseDown={(event) => {
            if (event.target === event.currentTarget && !saving) {
              setModalOpen(false);
            }
          }}
        >
          <section className={styles.modal}>
            <div className={styles.modalHeader}>
              <div>
                <span className={styles.eyebrow}>
                  AGENT CONFIGURATION
                </span>

                <h2>
                  {editingAgent ? "Edit Agent." : "Create Agent."}
                </h2>

                <p>
                  Define the agent's identity, capabilities and permissions.
                </p>
              </div>

              <button
                type="button"
                className={styles.closeButton}
                onClick={() => setModalOpen(false)}
                disabled={saving}
              >
                ×
              </button>
            </div>

            <form onSubmit={saveAgent}>
              <div className={styles.formGrid}>
                <label>
                  AGENT NAME *
                  <input
                    value={form.name}
                    onChange={(event) =>
                      updateField("name", event.target.value)
                    }
                    placeholder="Research Specialist"
                    required
                  />
                </label>

                <label>
                  ROLE *
                  <input
                    value={form.role}
                    onChange={(event) =>
                      updateField("role", event.target.value)
                    }
                    placeholder="Research Analyst"
                    required
                  />
                </label>

                <label className={styles.fullWidth}>
                  OBJECTIVE *
                  <textarea
                    value={form.objective}
                    onChange={(event) =>
                      updateField("objective", event.target.value)
                    }
                    placeholder="What is this agent responsible for?"
                    rows={3}
                    required
                  />
                </label>

                <label className={styles.fullWidth}>
                  INSTRUCTIONS *
                  <textarea
                    value={form.instructions}
                    onChange={(event) =>
                      updateField("instructions", event.target.value)
                    }
                    placeholder="Describe how the agent should operate..."
                    rows={5}
                    required
                  />
                </label>

                <label>
                  SKILLS
                  <input
                    value={form.skills.join(", ")}
                    onChange={(event) =>
                      updateField("skills", event.target.value)
                    }
                    placeholder="Research, Analysis, Writing"
                  />
                  <small>Separate multiple values with commas.</small>
                </label>

                <label>
                  ASSIGNED TOOLS
                  <input
                    value={form.tools.join(", ")}
                    onChange={(event) =>
                      updateField("tools", event.target.value)
                    }
                    placeholder="web_search, file_reader"
                  />
                  <small>Use registered tool names.</small>
                </label>

                <label>
                  PERMISSIONS
                  <input
                    value={form.permissions.join(", ")}
                    onChange={(event) =>
                      updateField("permissions", event.target.value)
                    }
                    placeholder="read, write, execute"
                  />
                </label>

                <label>
                  APPROVAL-REQUIRED TOOLS
                  <input
                    value={form.approval_required_tools.join(", ")}
                    onChange={(event) =>
                      updateField(
                        "approval_required_tools",
                        event.target.value
                      )
                    }
                    placeholder="file_delete, external_send"
                  />
                </label>

                <label className={styles.fullWidth}>
                  LANGUAGE MODEL
                  <select
                    value={form.model}
                    onChange={(event) =>
                      updateField("model", event.target.value)
                    }
                  >
                    <option value="gpt-4o-mini">GPT-4o Mini</option>
                    <option value="gpt-4o">GPT-4o</option>
                    <option value="gpt-4.1">GPT-4.1</option>
                    <option value="gpt-4.1-mini">GPT-4.1 Mini</option>
                  </select>
                  <small>
                    The selected model must be supported by your configured
                    LLM provider.
                  </small>
                </label>
              </div>

              {formError && (
                <div className={styles.formError}>{formError}</div>
              )}

              <div className={styles.modalActions}>
                <button
                  type="button"
                  className={styles.cancelButton}
                  onClick={() => setModalOpen(false)}
                  disabled={saving}
                >
                  CANCEL
                </button>

                <button
                  type="submit"
                  className={styles.saveButton}
                  disabled={saving}
                >
                  {saving
                    ? "SAVING..."
                    : editingAgent
                      ? "SAVE CHANGES"
                      : "REGISTER AGENT"}
                </button>
              </div>
            </form>
          </section>
        </div>
      )}

      <footer className={styles.footer}>
        <span>AETHER AGENT MANAGEMENT</span>
        <span>AGENT REGISTRY · CORE SYSTEM</span>
      </footer>
    </div>
  );
}