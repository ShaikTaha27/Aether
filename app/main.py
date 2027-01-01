from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# API ROUTES
from app.api.routes.health import router as health_router
from app.api.routes.agents import router as agents_router
from app.api.routes.executions import router as executions_router
from app.api.routes.infrastructure import router as infrastructure_router
from app.api.routes.knowledge import router as knowledge_router
from app.api.routes.memory import router as memory_router
from app.api.routes.tools import router as tools_router
from app.api.routes.approvals import router as approvals_router
from app.api.routes.evaluation import router as evaluation_router
from app.api.routes.collaboration import router as collaboration_router
from app.api.routes.websocket import router as websocket_router

# LLM
from app.llm.mock_provider import MockLLMProvider
from app.llm.openai_provider import OpenAIProvider

# AGENTS
from app.agents.agent import Agent
from app.agents.registry import AgentRegistry
from app.agents.runtime import AgentRuntime
from app.agents.orchestrator import MultiAgentOrchestrator
from app.agents.specialists import create_specialists
from app.agents.approval import ApprovalManager

# CORE
from app.core.config import settings
from app.core.orchestrator import Orchestrator
from app.core.execution_store import ExecutionStore

# TOOLS
from app.tools.registry import ToolRegistry
from app.tools.file_search import FileSearchTool

# MEMORY
from app.memory.engine import MemoryEngine
from app.memory.embeddings import OpenAIEmbeddingProvider

# KNOWLEDGE
from app.Knowledge.storage import KnowledgeStore
from app.Knowledge.vector_store import KnowledgeVectorStore
from app.Knowledge.embedding_service import KnowledgeEmbeddingService
from app.Knowledge.retrieval_pipeline import HybridRetriever
from app.Knowledge.ingestion import DocumentIngestion
from app.Knowledge.parser import DocumentParser
from app.Knowledge.chunking import DocumentChunker
from app.Knowledge.ingestion_orchestrator import KnowledgeIngestionOrchestrator

# EVALUATION
from app.evaluation.pipeline import EvaluationPipeline

# INFRASTRUCTURE
from app.infrastructure.models import ModelRegistry, ModelConfig
from app.infrastructure.router import ModelRouter
from app.infrastructure.providers import ProviderManager
from app.infrastructure.monitor import InfrastructureMonitor
from app.infrastructure.rate_limiter import RateLimiter
from app.infrastructure.cost_tracker import CostTracker
from app.infrastructure.manager import InfrastructureManager


# ==================================================
# APPLICATION
# ==================================================

app = FastAPI(
    title="AETHER",
    description="Autonomous Intelligence and Operations System",
    version="0.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================================================
# GOVERNANCE
# ==================================================

approval_manager = ApprovalManager()


# ==================================================
# TOOL REGISTRY
# ==================================================

tool_registry = ToolRegistry()

workspace_root = Path.cwd()

tool_registry.register(
    FileSearchTool(workspace_root=str(workspace_root))
)


# ==================================================
# AGENT REGISTRY
# ==================================================

agent_registry = AgentRegistry()

default_agent = Agent(
    id="aether-agent-001",
    name="AETHER Intelligence Agent",
    role="Autonomous Intelligence Agent",
    objective="Execute tasks through autonomous reasoning and tool usage.",
    instructions="You are an autonomous intelligence agent operating inside AETHER.",
    skills=[
        "Python",
        "Backend Development",
        "System Architecture",
        "Code Analysis",
        "Project Research"
    ],
    tools=["search_project_files"],
    permissions=["tool.execute"],
    model=settings.OPENAI_MODEL
)

agent_registry.register(default_agent)

for specialist in create_specialists():
    agent_registry.register(specialist)


# ==================================================
# MODEL REGISTRY
# ==================================================

model_registry = ModelRegistry()

model_registry.register(
    ModelConfig(
        name="default",
        provider="openai",
        model_id=settings.OPENAI_MODEL,
        context_window=128000,
        input_cost_per_1k=0.0,
        output_cost_per_1k=0.0
    )
)


# ==================================================
# PROVIDER
# ==================================================

openai_provider = OpenAIProvider()
mock_provider = MockLLMProvider()

provider_manager = ProviderManager(
    primary_provider=mock_provider
)


# ==================================================
# INFRASTRUCTURE
# ==================================================

infrastructure = InfrastructureManager(
    router=ModelRouter(model_registry),
    provider_manager=provider_manager,
    monitor=InfrastructureMonitor(),
    rate_limiter=RateLimiter(),
    cost_tracker=CostTracker()
)


# ==================================================
# EMBEDDING PROVIDER
# ==================================================

embedding_provider = OpenAIEmbeddingProvider()

knowledge_embedding_service = KnowledgeEmbeddingService(
    provider=embedding_provider
)


# ==================================================
# MEMORY
# ==================================================

memory_manager = MemoryEngine(
    agent_id=default_agent.id,
    embedding_provider=embedding_provider
)


# ==================================================
# KNOWLEDGE
# ==================================================

knowledge_store = KnowledgeStore()
knowledge_vector_store = KnowledgeVectorStore()

knowledge_manager = HybridRetriever(
    store=knowledge_store,
    vector_store=knowledge_vector_store,
    embedding_service=knowledge_embedding_service
)

knowledge_ingestion = KnowledgeIngestionOrchestrator(
    ingestion=DocumentIngestion(store=knowledge_store),
    parser=DocumentParser(),
    chunker=DocumentChunker(),
    store=knowledge_store,
    embedding_service=knowledge_embedding_service,
    vector_store=knowledge_vector_store
)


# ==================================================
# AGENT RUNTIME
# ==================================================

agent_runtime = AgentRuntime(
    agent=default_agent,
    tool_registry=tool_registry,
    infrastructure=infrastructure,
    approval_manager=approval_manager
)


# ==================================================
# MULTI-AGENT COLLABORATION
# ==================================================

collaboration_manager = MultiAgentOrchestrator(
    agent_registry=agent_registry,
    tool_registry=tool_registry,
    infrastructure=infrastructure,
    approval_manager=approval_manager
)


# ==================================================
# EVALUATION
# ==================================================

evaluator = EvaluationPipeline(infrastructure)


# ==================================================
# CENTRAL ORCHESTRATOR
# ==================================================

orchestrator = Orchestrator(
    agent_runtime=agent_runtime,
    memory_manager=memory_manager,
    knowledge_manager=knowledge_manager,
    tool_registry=tool_registry,
    collaboration_manager=collaboration_manager,
    evaluator=evaluator,
    infrastructure=infrastructure
)


# ==================================================
# EXECUTION STORE
# ==================================================

execution_store = ExecutionStore()


# ==================================================
# APPLICATION STATE
# ==================================================

app.state.tool_registry = tool_registry
app.state.agent_registry = agent_registry
app.state.model_registry = model_registry
app.state.infrastructure = infrastructure

app.state.memory_manager = memory_manager
app.state.knowledge_manager = knowledge_manager
app.state.knowledge_ingestion = knowledge_ingestion

app.state.collaboration_manager = collaboration_manager
app.state.evaluator = evaluator
app.state.agent_runtime = agent_runtime

app.state.orchestrator = orchestrator
app.state.execution_store = execution_store
app.state.approval_manager = approval_manager


# ==================================================
# API ROUTES
# ==================================================

app.include_router(health_router)
app.include_router(agents_router)
app.include_router(executions_router)
app.include_router(infrastructure_router)
app.include_router(knowledge_router)
app.include_router(memory_router)
app.include_router(tools_router)
app.include_router(approvals_router)
app.include_router(evaluation_router)
app.include_router(collaboration_router)
app.include_router(websocket_router)


# ==================================================
# ROOT
# ==================================================

@app.get("/")
async def root():
    return {
        "message": "AETHER is online",
        "version": "0.1.0",
        "status": "operational"
    }