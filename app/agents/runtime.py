import asyncio
import json
import time

from jsonschema import validate, ValidationError, SchemaError

from app.agents.agent import Agent
from app.agents.state import AgentState
from app.agents.decision import AgentDecision, get_decision_schema
from app.agents.planner import AgentPlanner
from app.llm.openai_provider import OpenAIProvider
from app.infrastructure.manager import InfrastructureManager
from app.tools.registry import ToolRegistry
from app.memory.engine import MemoryEngine
from app.memory.models import MemoryType
from app.agents.reflection import ReflectionEngine
from app.agents.correction import SelfCorrectionEngine
from app.agents.monitor import ExecutionMonitor
from app.agents.verification import GoalVerifier
from app.agents.approval import ApprovalManager
from app.agents.policy import PolicyEngine
from app.agents.audit import AuditLogger
from app.agents.guardrails import SecurityGuardrails


class OpenAIInfrastructureAdapter:

    def __init__(self):
        self.provider = OpenAIProvider()

    async def generate(
        self,
        messages,
        task_type="general",
        tools=None,
        response_format=None
    ):
        return await self.provider.generate(
            messages=messages,
            tools=tools,
            response_format=response_format
        )


class AgentRuntime:

    MAX_ITERATIONS = 20
    MAX_REPLANS = 3
    MAX_TOOL_RETRIES = 2
    MAX_RECOVERY_ATTEMPTS = 1

    TOOL_TIMEOUT = 30

    VALID_ACTIONS = {
        "continue",
        "finish",
        "call_tool",
        "complete_task",
        "replan"
    }

    def __init__(
        self,
        agent: Agent,
        tool_registry: ToolRegistry,
        infrastructure: InfrastructureManager | None = None,
        approval_manager: ApprovalManager | None = None
    ):

        self.agent = agent
        self.tool_registry = tool_registry

        self.infrastructure = (
            infrastructure
            if infrastructure is not None
            else OpenAIInfrastructureAdapter()
        )

        self.memory = MemoryEngine(agent_id=agent.id)

        self.reflection = ReflectionEngine(self.infrastructure)
        self.correction = SelfCorrectionEngine(self.infrastructure)

        self.monitor = ExecutionMonitor()
        self.verifier = GoalVerifier(self.infrastructure)
        self.planner = AgentPlanner(self.infrastructure)

        self.approval_manager = (
            approval_manager
            if approval_manager is not None
            else ApprovalManager()
        )

        self.policy_engine = PolicyEngine()

        self.audit_logger = AuditLogger()
        self.guardrails = SecurityGuardrails()

    # --------------------------------------------------
    # LLM GENERATION
    # --------------------------------------------------

    async def generate_response(
        self,
        messages,
        tools=None,
        response_format=None,
        task_type="reasoning"
    ):

        return await self.infrastructure.generate(
            messages=messages,
            task_type=task_type,
            tools=tools,
            response_format=response_format
        )

    # --------------------------------------------------
    # AUDIT
    # --------------------------------------------------

    def audit(self, event_type, details):

        return self.audit_logger.log(
            agent_id=self.agent.id,
            event_type=event_type,
            details=details
        )

    # --------------------------------------------------
    # STATE HELPERS
    # --------------------------------------------------

    @staticmethod
    def observations(state):
        return state.observation

    @staticmethod
    def pending_task_count(state):

        return sum(
            1
            for task in state.plan
            if task.get("status") == "pending"
        )

    @staticmethod
    def complete_state_task(state, task_id):

        task = state.get_task(task_id)

        if task is None:
            raise ValueError(f"Task not found: {task_id}")

        state.complete_task(task_id)

        return task

    @staticmethod
    def current_task_id(state):

        if state.current_task is None:
            return None

        return state.current_task.get("id")

    # --------------------------------------------------
    # DECISION ENGINE
    # --------------------------------------------------

    async def get_decision(self, messages):

        response = await self.generate_response(
            messages=messages,
            response_format=get_decision_schema(),
            task_type="reasoning"
        )

        try:
            content = response.choices[0].message.content
        except (AttributeError, IndexError, TypeError) as error:
            raise ValueError(
                f"Invalid LLM decision response: {error}"
            ) from error

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Empty agent decision.")

        try:
            data = json.loads(content)
        except json.JSONDecodeError as error:
            raise ValueError(
                f"Decision JSON parsing failed: {error}"
            ) from error

        if not isinstance(data, dict):
            raise ValueError("Decision must be a JSON object.")

        required_fields = {
            "action",
            "reasoning",
            "evidence",
            "expected_outcome",
            "confidence",
            "response",
            "tool_name",
            "tool_arguments"
        }

        if set(data) != required_fields:
            raise ValueError(
                "Decision contains missing or unexpected fields."
            )

        if data["action"] not in self.VALID_ACTIONS:
            raise ValueError(
                f"Invalid decision action: {data['action']}"
            )

        if not isinstance(data["reasoning"], str):
            raise ValueError("Reasoning must be a string.")

        if not isinstance(data["evidence"], list):
            raise ValueError("Evidence must be a list.")

        if not all(
            isinstance(item, str)
            for item in data["evidence"]
        ):
            raise ValueError("Evidence must contain strings.")

        if not isinstance(data["expected_outcome"], str):
            raise ValueError("Expected outcome must be a string.")

        confidence = data["confidence"]

        if (
            not isinstance(confidence, (int, float))
            or isinstance(confidence, bool)
            or not 0 <= confidence <= 1
        ):
            raise ValueError("Confidence must be between 0 and 1.")

        if (
            data["response"] is not None
            and not isinstance(data["response"], str)
        ):
            raise ValueError("Response must be a string or null.")

        if (
            data["tool_name"] is not None
            and not isinstance(data["tool_name"], str)
        ):
            raise ValueError("Tool name must be a string or null.")

        if (
            data["tool_arguments"] is not None
            and not isinstance(data["tool_arguments"], dict)
        ):
            raise ValueError("Tool arguments must be an object or null.")

        if data["action"] == "call_tool":

            if not data["tool_name"]:
                raise ValueError("Tool name is required.")

            if data["tool_arguments"] is None:
                data["tool_arguments"] = {}

        if data["action"] == "finish":

            if (
                not isinstance(data["response"], str)
                or not data["response"].strip()
            ):
                raise ValueError(
                    "Finish action requires a non-empty response."
                )

        return AgentDecision(**data), content

    # --------------------------------------------------
    # TOOL EXECUTION
    # --------------------------------------------------

    async def execute_tool(
        self,
        tool_name,
        arguments,
        state
    ):

        if not isinstance(tool_name, str) or not tool_name:
            return {"error": "Invalid tool name."}

        if not isinstance(arguments, dict):
            return {"error": "Tool arguments must be an object."}

        tool = self.tool_registry.get(tool_name)

        if tool is None:
            return {
                "error": f"Tool not found: {tool_name}",
                "status": "not_found"
            }

        policy = self.policy_engine.evaluate(
            self.agent,
            tool_name
        )

        self.audit(
            "policy_decision",
            {
                "tool_name": tool_name,
                "allowed": policy.allowed,
                "requires_approval": policy.requires_approval,
                "reason": policy.reason
            }
        )

        if not policy.allowed:
            return {
                "error": policy.reason,
                "status": "denied"
            }

        try:

            validate(
                instance=arguments,
                schema=tool.parameters
            )

        except (ValidationError, SchemaError) as error:

            return {
                "error": f"Tool validation failed: {error}",
                "status": "invalid_arguments"
            }

        if policy.requires_approval:

            approved = await self.approval_manager.request_approval(
                agent_id=self.agent.id,
                tool_name=tool_name,
                arguments=arguments
            )

            self.audit(
                "human_approval",
                {
                    "tool_name": tool_name,
                    "approved": approved
                }
            )

            if not approved:
                return {
                    "error": "Tool execution rejected or approval timed out.",
                    "status": "rejected"
                }

        task_id = self.current_task_id(state)

        for attempt in range(1, self.MAX_TOOL_RETRIES + 2):

            started = time.perf_counter()

            try:

                result = await asyncio.wait_for(
                    tool.execute(arguments),
                    timeout=self.TOOL_TIMEOUT
                )

                duration = round(
                    time.perf_counter() - started,
                    3
                )

                state.tool_history.append({
                    "task_id": task_id,
                    "tool": tool_name,
                    "arguments": arguments,
                    "result": result,
                    "attempt": attempt,
                    "duration": duration,
                    "status": "success"
                })

                self.audit(
                    "tool_execution_success",
                    {
                        "tool_name": tool_name,
                        "attempt": attempt,
                        "duration": duration,
                        "result": str(result)[:500]
                    }
                )

                return result

            except Exception as error:

                duration = round(
                    time.perf_counter() - started,
                    3
                )

                state.tool_history.append({
                    "task_id": task_id,
                    "tool": tool_name,
                    "arguments": arguments,
                    "attempt": attempt,
                    "error": str(error),
                    "duration": duration,
                    "status": "failed"
                })

                self.audit(
                    "tool_execution_failure",
                    {
                        "tool_name": tool_name,
                        "attempt": attempt,
                        "error": str(error)
                    }
                )

                if attempt > self.MAX_TOOL_RETRIES:

                    return {
                        "error": str(error),
                        "status": "failed"
                    }

        return {
            "error": "Unexpected tool execution failure.",
            "status": "failed"
        }

    # --------------------------------------------------
    # TASK VERIFICATION
    # --------------------------------------------------

    async def verify_task(self, task, state):

        task_id = task["id"]

        task_tool_history = [
            record
            for record in state.tool_history
            if record.get("task_id") == task_id
        ]

        evidence = {
            "task": task,
            "tool_history": task_tool_history,
            "findings": state.findings,
            "observations": self.observations(state)
        }

        response = await self.generate_response(
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are AETHER's task verification engine.\n"
                        "Determine whether the task completion criteria "
                        "have genuinely been satisfied.\n"
                        "Use execution evidence, not unsupported claims.\n"
                        "Never fabricate evidence.\n"
                        "Return JSON containing achieved (boolean) "
                        "and reason (string)."
                    )
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        evidence,
                        default=str
                    )
                }
            ],
            response_format={"type": "json_object"},
            task_type="reasoning"
        )

        try:
            content = response.choices[0].message.content
        except (AttributeError, IndexError, TypeError) as error:
            raise ValueError(
                f"Invalid task verification response: {error}"
            ) from error

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Task verification response is empty.")

        try:
            result = json.loads(content)
        except json.JSONDecodeError as error:
            raise ValueError(
                "Task verification returned invalid JSON."
            ) from error

        if not isinstance(result, dict):
            raise ValueError(
                "Task verification must return a JSON object."
            )

        if set(result) != {"achieved", "reason"}:
            raise ValueError(
                "Task verification returned unexpected fields."
            )

        if not isinstance(result["achieved"], bool):
            raise ValueError(
                "Task verification achieved must be boolean."
            )

        if not isinstance(result["reason"], str):
            raise ValueError(
                "Task verification reason must be a string."
            )

        return result

    # --------------------------------------------------
    # TASK SCHEDULER
    # --------------------------------------------------

    def schedule_next_task(self, state):

        ready_tasks = state.get_ready_tasks()

        if not ready_tasks:
            return None

        task = ready_tasks[0]

        state.start_task(task["id"])

        state.messages.append({
            "role": "user",
            "content": (
                "Your next executable task:\n"
                f"{json.dumps(task, indent=2, default=str)}\n\n"
                "Completion criteria:\n"
                f"{task['completion_criteria']}\n\n"
                "Work on this task. Do not work on dependent "
                "tasks before this one is completed."
            )
        })

        return task

    # --------------------------------------------------
    # MEMORY
    # --------------------------------------------------

    def remember_completed_task(
        self,
        state,
        task,
        verification
    ):

        try:

            findings = [
                finding.get("content", str(finding))
                if isinstance(finding, dict)
                else str(finding)
                for finding in state.findings
            ]

            content = (
                f"Objective: {state.objective}\n"
                f"Completed task: {task['description']}\n"
                f"Findings: {'; '.join(findings)}\n"
                f"Verification: {verification['reason']}"
            )

            self.memory.remember(
                content=content,
                memory_type=MemoryType.EPISODIC,
                source="agent_runtime",
                task_id=str(task["id"]),
                importance=0.65,
                confidence=0.8,
                tags=[
                    "task_completion",
                    "agent_experience"
                ]
            )

        except Exception as error:

            state.add_observation({
                "type": "memory_formation_error",
                "error": str(error)
            })

    # --------------------------------------------------
    # EXECUTION HISTORY
    # --------------------------------------------------

    def record_execution(self, state):

        snapshot = self.monitor.capture(state)

        state.execution_history.append({
            "iteration": state.iteration,
            "status": snapshot.status,
            "total_tasks": snapshot.total_tasks,
            "completed_tasks": snapshot.completed_tasks,
            "failed_tasks": snapshot.failed_tasks,
            "pending_tasks": snapshot.pending_tasks,
            "total_tool_calls": snapshot.total_tool_calls,
            "findings_count": snapshot.findings_count,
            "observations_count": snapshot.observations_count,
            "timestamp": time.time()
        })

    def record_decision(self, state, decision):

        state.decision_history.append({
            "iteration": state.iteration,
            "action": decision.action,
            "reasoning": decision.reasoning,
            "response": decision.response,
            "tool_name": decision.tool_name,
            "tool_arguments": decision.tool_arguments,
            "timestamp": time.time(),
            "evidence": decision.evidence,
            "expected_outcome": decision.expected_outcome,
            "confidence": decision.confidence
        })

    # --------------------------------------------------
    # REFLECTION AND RECOVERY
    # --------------------------------------------------

    async def reflect_on_tool(
        self,
        decision,
        result,
        state,
        recovery_attempts
    ):

        decision_data = {
            "action": decision.action,
            "reasoning": decision.reasoning,
            "evidence": decision.evidence,
            "expected_outcome": decision.expected_outcome,
            "confidence": decision.confidence,
            "tool_name": decision.tool_name,
            "tool_arguments": decision.tool_arguments
        }

        outcome = {
            "result": result,
            "tool": decision.tool_name
        }

        try:

            reflection = await self.reflection.reflect(
                decision=decision_data,
                actual_outcome=outcome
            )

            state.reflection_history.append({
                "iteration": state.iteration,
                "task_id": self.current_task_id(state),
                "assessment": reflection.assessment,
                "expected_outcome": reflection.expected_outcome,
                "actual_outcome": reflection.actual_outcome,
                "success": reflection.success,
                "lessons": reflection.lessons,
                "suggested_adjustment": reflection.suggested_adjustment,
                "timestamp": time.time()
            })

            if reflection.success:
                return

            recovery_key = (
                f"{decision.tool_name}:"
                f"{json.dumps(decision.tool_arguments or {}, sort_keys=True, default=str)}"
            )

            attempts = recovery_attempts.get(recovery_key, 0)

            if attempts >= self.MAX_RECOVERY_ATTEMPTS:

                state.add_observation({
                    "type": "recovery_limit_reached",
                    "tool": decision.tool_name,
                    "iteration": state.iteration
                })

                state.messages.append({
                    "role": "user",
                    "content": (
                        "Recovery limit reached. Do not repeat "
                        "the same approach. Consider replanning."
                    )
                })

                return

            recovery_attempts[recovery_key] = attempts + 1

            correction = await self.correction.correct(
                decision=decision_data,
                reflection={
                    "assessment": reflection.assessment,
                    "success": reflection.success,
                    "lessons": reflection.lessons,
                    "suggested_adjustment": reflection.suggested_adjustment
                },
                execution_context={
                    "tool_history": state.tool_history,
                    "findings": state.findings,
                    "observations": self.observations(state)
                }
            )

            state.recovery_history.append({
                "iteration": state.iteration,
                "should_retry": correction.should_retry,
                "strategy": correction.strategy,
                "reason": correction.reason,
                "corrected_arguments": correction.corrected_arguments,
                "replan_required": correction.replan_required,
                "lessons_applied": correction.lessons_applied,
                "timestamp": time.time()
            })

            if correction.replan_required:

                message = (
                    "RECOVERY REQUIRED.\n"
                    f"Reason: {correction.reason}\n"
                    f"Strategy: {correction.strategy}\n"
                    "Request a revised execution plan."
                )

            elif correction.should_retry:

                corrected_arguments = (
                    correction.corrected_arguments
                    if correction.corrected_arguments is not None
                    else decision.tool_arguments
                )

                message = (
                    "RECOVERY RETRY RECOMMENDED.\n"
                    f"Reason: {correction.reason}\n"
                    f"Strategy: {correction.strategy}\n"
                    "Suggested arguments:\n"
                    f"{json.dumps(corrected_arguments, indent=2, default=str)}\n"
                    "Only retry if these arguments address the failure."
                )

            else:

                message = (
                    "RECOVERY IS NOT RECOMMENDED.\n"
                    f"Reason: {correction.reason}\n"
                    "Do not repeat the failed action. "
                    "Reconsider the current approach."
                )

            state.messages.append({
                "role": "user",
                "content": message
            })

        except Exception as error:

            state.add_observation({
                "type": "reflection_error",
                "error": str(error)
            })

            state.messages.append({
                "role": "user",
                "content": (
                    "Reflection or recovery could not be completed.\n"
                    f"Error: {error}\n"
                    "Continue using available execution evidence."
                )
            })

    # --------------------------------------------------
    # REPLANNING
    # --------------------------------------------------

    async def replan(self, state, replan_count):

        if replan_count >= self.MAX_REPLANS:
            raise RuntimeError(
                "Maximum replanning attempts reached."
            )

        revised_plan = await self.planner.revise_plan(
            objective=state.objective,
            current_plan=state.plan,
            completed_tasks=state.completed_tasks,
            execution_context={
                "tool_history": state.tool_history,
                "findings": state.findings,
                "observations": self.observations(state),
                "failed_tasks": state.failed_tasks,
                "iteration": state.iteration
            }
        )

        if not revised_plan:
            raise ValueError(
                "Planner returned an empty revised plan."
            )

        completed_map = {
            task["id"]: task
            for task in state.completed_tasks
        }

        revised_map = {
            task["id"]: task
            for task in revised_plan
        }

        for task_id, completed_task in completed_map.items():

            if task_id not in revised_map:
                revised_plan.append(completed_task)
            else:
                revised_map[task_id].update(completed_task)

        state.plan = revised_plan
        state.current_task = None

        next_task = self.schedule_next_task(state)

        if next_task is None:

            if self.pending_task_count(state) > 0:
                raise ValueError(
                    "Revised plan contains tasks with blocked dependencies."
                )

            if any(
                task.get("status") == "failed"
                for task in state.plan
            ):
                raise ValueError(
                    "Revised plan contains failed tasks but no executable work."
                )

        state.messages.append({
            "role": "user",
            "content": (
                "Your execution plan has been revised.\n"
                f"{json.dumps(revised_plan, indent=2, default=str)}\n\n"
                "Review the revised plan and continue execution."
            )
        })

        return replan_count + 1

    # --------------------------------------------------
    # FINAL RESPONSE
    # --------------------------------------------------

    def validate_final_response(self, response):

        if not isinstance(response, str):
            raise ValueError(
                "Final response must be a string."
            )

        response = response.strip()

        if not response:
            raise ValueError(
                "Final response cannot be empty."
            )

        guardrail_result = self.guardrails.inspect_output(
            response
        )

        if not guardrail_result.allowed:
            raise PermissionError(
                guardrail_result.reason
            )

        return response

    # --------------------------------------------------
    # MAIN EXECUTION
    # --------------------------------------------------

    async def execute(
        self,
        objective: str,
        knowledge_context: str | None = None
    ):

        if not isinstance(objective, str) or not objective.strip():

            state = AgentState(
                objective=str(objective)
            )

            state.status = "error"
            state.error = "Objective must be a non-empty string."

            return state

        objective = objective.strip()

        self.memory.working_memory.clear()

        # INPUT GUARDRAILS

        guardrail_result = self.guardrails.inspect_input(
            objective
        )

        if not guardrail_result.allowed:

            self.audit(
                "input_blocked",
                {"reason": guardrail_result.reason}
            )

            state = AgentState(objective=objective)

            state.status = "blocked"
            state.error = guardrail_result.reason

            return state

        # AVAILABLE TOOLS

        available_tools = self.tool_registry.get_llm_tools(
            self.agent.tools
        )

        system_prompt = (
            self.agent.instructions
            + "\n\nYou are operating inside AETHER."
            + "\n\nAVAILABLE TOOLS:\n"
            + json.dumps(available_tools, indent=2)
            + "\n\nEXECUTION RULES:"
            + "\n- Use only authorized tools."
            + "\n- Follow the execution plan."
            + "\n- Respect task dependencies."
            + "\n- Analyse tool results."
            + "\n- Never invent execution results."
            + "\n- Support decisions with relevant evidence."
            + "\n- Distinguish observed facts from assumptions."
            + "\n- State the expected outcome of every action."
            + "\n- Assign confidence between 0.0 and 1.0."
            + "\n- Lower confidence when evidence is incomplete."
            + "\n- Never fabricate evidence."
            + "\n- Use complete_task when the active task is finished."
            + "\n- Use replan when the current plan is insufficient."
            + "\n- Use finish when the original objective is achieved."
            + "\n\nAvailable actions: continue, call_tool, "
            "complete_task, replan, finish."
            + "\nReturn one JSON decision per response."
        )

        state = AgentState(
            objective=objective,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": objective
                }
            ]
        )

        state.status = "running"

        replan_count = 0
        recovery_attempts = {}

        # MEMORY RETRIEVAL

        try:

            memory_context = self.memory.build_context(
                objective
            )

            if memory_context:

                state.messages.append({
                    "role": "system",
                    "content": (
                        "RELEVANT PAST MEMORIES:\n"
                        f"{memory_context}\n"
                        "Use memories when relevant. "
                        "Do not treat unverified memories as guaranteed facts."
                    )
                })

        except Exception as error:

            state.add_observation({
                "type": "memory_retrieval_error",
                "error": str(error)
            })

        # KNOWLEDGE CONTEXT

        if knowledge_context:

            state.messages.append({
                "role": "system",
                "content": (
                    "RELEVANT KNOWLEDGE BASE CONTEXT:\n"
                    f"{knowledge_context}\n\n"
                    "Use this information when relevant. "
                    "Distinguish retrieved information from "
                    "your own conclusions. Do not invent sources."
                )
            })

        # INITIAL PLANNING

        try:

            state.plan = await self.planner.plan(objective)

            if not state.plan:
                raise ValueError("Planner returned an empty plan.")

            state.messages.append({
                "role": "system",
                "content": (
                    "Execution plan:\n"
                    f"{json.dumps(state.plan, indent=2, default=str)}"
                )
            })

            next_task = self.schedule_next_task(state)

            if next_task is None:
                raise ValueError(
                    "No executable task was found in the initial plan."
                )

        except Exception as error:

            state.status = "error"
            state.error = f"Planning failed: {error}"

            self.audit(
                "planning_failed",
                {"error": str(error)}
            )

            return state

        # EXECUTION LOOP

        while state.iteration < self.MAX_ITERATIONS:

            state.iteration += 1

            try:

                decision, content = await self.get_decision(
                    state.messages
                )

                self.record_execution(state)
                self.record_decision(state, decision)

            except Exception as error:

                state.status = "error"
                state.error = f"Decision failed: {error}"

                self.audit(
                    "decision_failed",
                    {
                        "iteration": state.iteration,
                        "error": str(error)
                    }
                )

                break

            state.messages.append({
                "role": "assistant",
                "content": content
            })

            # CALL TOOL

            if decision.action == "call_tool":

                result = await self.execute_tool(
                    tool_name=decision.tool_name,
                    arguments=decision.tool_arguments or {},
                    state=state
                )

                await self.reflect_on_tool(
                    decision=decision,
                    result=result,
                    state=state,
                    recovery_attempts=recovery_attempts
                )

                state.add_observation({
                    "tool": decision.tool_name,
                    "result": result
                })

                try:

                    self.memory.add_working_memory(
                        content=(
                            f"Tool: {decision.tool_name}\n"
                            f"Result: {json.dumps(result, default=str)}"
                        ),
                        source="tool_execution",
                        importance=0.6
                    )

                except Exception as error:

                    state.add_observation({
                        "type": "working_memory_error",
                        "error": str(error)
                    })

                state.messages.append({
                    "role": "user",
                    "content": (
                        "Tool result:\n"
                        f"{json.dumps(result, indent=2, default=str)}\n"
                        "Analyse the result and continue."
                    )
                })

                continue

            # REPLAN

            if decision.action == "replan":

                try:

                    replan_count = await self.replan(
                        state,
                        replan_count
                    )

                except Exception as error:

                    state.add_observation({
                        "type": "replanning_error",
                        "error": str(error)
                    })

                    state.messages.append({
                        "role": "user",
                        "content": (
                            f"Plan revision failed: {error}\n"
                            "Reassess the current approach."
                        )
                    })

                continue

            # COMPLETE TASK

            if decision.action == "complete_task":

                task = state.current_task

                if task is None:

                    state.messages.append({
                        "role": "user",
                        "content": (
                            "There is no active task. "
                            "Review the execution plan."
                        )
                    })

                    continue

                try:

                    verification = await self.verify_task(
                        task,
                        state
                    )

                except Exception as error:

                    state.status = "error"
                    state.error = (
                        f"Task verification failed: {error}"
                    )

                    break

                if not verification["achieved"]:

                    state.messages.append({
                        "role": "user",
                        "content": (
                            "Task completion was not verified.\n"
                            f"Reason: {verification['reason']}\n"
                            "Continue working on the active task."
                        )
                    })

                    continue

                try:

                    self.complete_state_task(
                        state,
                        task["id"]
                    )

                except Exception as error:

                    state.status = "error"
                    state.error = (
                        f"Task completion failed: {error}"
                    )

                    break

                self.remember_completed_task(
                    state,
                    task,
                    verification
                )

                next_task = self.schedule_next_task(state)

                if next_task is None:

                    pending = self.pending_task_count(state)

                    if pending > 0:

                        state.status = "error"

                        state.error = (
                            "No executable tasks remain, but "
                            "some tasks are still pending. "
                            "Check for blocked dependencies."
                        )

                        break

                    state.messages.append({
                        "role": "user",
                        "content": (
                            "All planned tasks are complete. "
                            "Evaluate the original objective."
                        )
                    })

                continue

            # FINISH OBJECTIVE

            if decision.action == "finish":

                try:

                    output = self.validate_final_response(
                        decision.response
                    )

                except Exception as error:

                    state.messages.append({
                        "role": "user",
                        "content": (
                            "Your proposed final response was rejected.\n"
                            f"Reason: {error}\n"
                            "Produce a valid response before finishing."
                        )
                    })

                    continue

                try:

                    result = await self.verifier.verify(
                        objective=state.objective,
                        execution_context={
                            "completed_tasks": state.completed_tasks,
                            "current_plan": state.plan,
                            "findings": state.findings,
                            "tool_history": state.tool_history,
                            "failed_tasks": state.failed_tasks,
                            "recovery_history": state.recovery_history,
                            "proposed_response": output
                        }
                    )

                except Exception as error:

                    state.status = "error"
                    state.error = (
                        f"Goal verification failed: {error}"
                    )

                    break

                state.messages.append({
                    "role": "user",
                    "content": (
                        "GOAL VERIFICATION RESULT:\n"
                        f"Assessment: {result.assessment}\n"
                        f"Achieved: {result.achieved}\n"
                        f"Evidence: {json.dumps(result.evidence)}\n"
                        "Missing requirements: "
                        f"{json.dumps(result.missing_requirements)}\n"
                        f"Recommended action: {result.next_action}"
                    )
                })

                if result.achieved and result.next_action == "finish":

                    state.status = "completed"
                    state.final_response = output

                    self.audit(
                        "output_approved",
                        {"response_length": len(output)}
                    )

                    break

                if result.next_action == "replan":

                    try:

                        replan_count = await self.replan(
                            state,
                            replan_count
                        )

                    except Exception as error:

                        state.add_observation({
                            "type": "replanning_error",
                            "error": str(error)
                        })

                        state.messages.append({
                            "role": "user",
                            "content": (
                                f"Replanning failed: {error}\n"
                                "Reassess the remaining work."
                            )
                        })

                continue

            # CONTINUE

            if decision.action == "continue":

                state.messages.append({
                    "role": "user",
                    "content": (
                        "Continue working toward the active task. "
                        "Use available evidence and tools where needed."
                    )
                })

                continue

        # FINAL STATE

        if state.status == "running":

            state.status = "max_iterations_reached"

            state.error = (
                "Maximum execution iterations reached "
                "before the objective was verified."
            )

        self.audit(
            "execution_finished",
            {
                "status": state.status,
                "iterations": state.iteration,
                "completed_tasks": len(state.completed_tasks),
                "failed_tasks": len(state.failed_tasks)
            }
        )

        return state