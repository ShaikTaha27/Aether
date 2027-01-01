const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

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

type AgentPayload = {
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

async function request<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
    cache: "no-store",
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({}));

    throw new Error(
      error.detail || `API request failed: ${response.status}`
    );
  }

  return response.json();
}

export const api = {
  // HEALTH
  health: () => request("/health"),

  // OVERVIEW
  overview: () => request("/overview/"),

  // AGENTS
  agents: async (): Promise<Agent[]> => {
    const response = await request<
      { agents?: Agent[] } | Agent[]
    >("/agents/");

    return Array.isArray(response)
      ? response
      : response.agents ?? [];
  },

  agent: (agentId: string) =>
    request(`/agents/${encodeURIComponent(agentId)}`),

  createAgent: (payload: AgentPayload) =>
    request("/agents/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateAgent: (
    agentId: string,
    payload: AgentPayload
  ) =>
    request(`/agents/${encodeURIComponent(agentId)}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  executeAgent: (payload: {
    objective: string;
    agent_id?: string;
    execution_mode?: string;
    metadata?: Record<string, unknown>;
  }) =>
    request("/agents/execute", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // EXECUTIONS
  executions: (limit = 100) =>
    request(`/executions/?limit=${limit}`),

  execution: (executionId: string) =>
    request(`/executions/${encodeURIComponent(executionId)}`),

  retryExecution: (executionId: string) =>
    request(`/executions/${encodeURIComponent(executionId)}/retry`, {
      method: "POST",
    }),

  // COLLABORATION
collaborationAgents: async (): Promise<{
  total: number;
  agents: Agent[];
}> =>
  request("/collaboration/agents"),

  executeCollaboration: (payload: {
  objective: string;
  collaboration_id?: string;
  selected_agent_ids?: string[];
}) =>
  request("/collaboration/execute", {
    method: "POST",
    body: JSON.stringify(payload),
  }),

  collaborationFindings: (collaborationId: string) =>
    request(`/collaboration/findings/${encodeURIComponent(collaborationId)}`),

  // MEMORY
  memories: (limit = 100) =>
    request(`/memory/?limit=${limit}`),

  // KNOWLEDGE
  searchKnowledge: (query: string, limit = 5) =>
    request(
      `/knowledge/search?query=${encodeURIComponent(query)}&limit=${limit}`
    ),

  ingestDocument: async (file: File) => {
    const formData = new FormData();
    formData.append("file", file);

    const response = await fetch(`${API_BASE_URL}/knowledge/ingest`, {
      method: "POST",
      body: formData,
      cache: "no-store",
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.detail || "Document ingestion failed.");
    }

    return response.json();
  },

  // TOOLS
  tools: () => request("/tools/"),

  tool: (toolName: string) =>
    request(`/tools/${encodeURIComponent(toolName)}`),

  // APPROVALS
  approvals: () => request("/approvals/"),

  approve: (requestId: string) =>
    request(`/approvals/${encodeURIComponent(requestId)}/approve`, {
      method: "POST",
    }),

  reject: (requestId: string) =>
    request(`/approvals/${encodeURIComponent(requestId)}/reject`, {
      method: "POST",
    }),

  // EVALUATION
  evaluations: () => request("/evaluation/"),

  evaluation: (executionId: string) =>
    request(`/evaluation/${encodeURIComponent(executionId)}`),

  // INFRASTRUCTURE
  infrastructure: () => request("/infrastructure/"),
};

// WEBSOCKET
export function connectExecutionSocket(
  onMessage: (data: unknown) => void,
  onError?: (event: Event) => void
): WebSocket {
  const wsBase = API_BASE_URL.replace(/^http/, "ws");

  const socket = new WebSocket(`${wsBase}/ws/executions`);

  socket.onmessage = (event) => {
    try {
      onMessage(JSON.parse(event.data));
    } catch (error) {
      console.error("WebSocket message parsing failed:", error);
    }
  };

  socket.onerror = (event) => {
    onError?.(event);
  };

  return socket;
}