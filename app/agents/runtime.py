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

    def __init__(self, agent: Agent, tool_registry: ToolRegistry, infrastructure: InfrastructureManager | None = None):
        self.agent = agent
        self.infrastructure = infrastructure
        self.llm = OpenAIProvider() if infrastructure is None else None
        self.tool_registry = tool_registry
        self.memory = MemoryEngine(agent_id=agent.id)
        self.reflection = ReflectionEngine()
        self.correction = SelfCorrectionEngine()
        self.monitor = ExecutionMonitor()
        self.verifier = GoalVerifier()
        self.approval_manager = ApprovalManager()
        self.policy_engine = PolicyEngine()
        self.audit_logger = AuditLogger()
        self.guardrails = SecurityGuardrails()
        self.planner = AgentPlanner()

    async def generate_response(
        self,
        messages,
        tools=None,
        response_format=None,
        task_type="reasoning",
    ):
        if self.infrastructure is not None:
            return await self.infrastructure.generate(
                messages=messages,
                task_type=task_type,
                tools=tools,
                response_format=response_format,
            )

        return await self.llm.generate(
            messages=messages,
            tools=tools,
            response_format=response_format,
        )

    # TOOL EXECUTION

    async def execute_tool(self, tool_name, arguments, state):

        # POLICY EVALUATION

        decision = self.policy_engine.evaluate(
            self.agent,
            tool_name
        )

        self.audit_logger.log(
            agent_id = self.agent.id,
            event_type = "policy_decision",
            details = {
                "tool_name": tool_name,
                "allowed": decision.allowed,
                "requires_approval": decision.requires_approval,
                "reason": decision.reason
            }
        )

        if not decision.allowed:
            return {
                "error": decision.reason,
                "status": "denied"
            }

        # ARGUMENT VALIDATION

        if not isinstance(arguments, dict):
            return {"error": "Tool arguments must be an object."}

        # TOOL LOOKUP

        tool = self.tool_registry.get(tool_name)

        if tool is None:
            return {"error": f"Tool not found: {tool_name}"}

        # SCHEMA VALIDATION

        try:
            validate(arguments, tool.parameters)

        except (ValidationError, SchemaError) as error:
            return {"error": f"Tool validation failed: {error}"}

        # HUMAN APPROVAL

        if decision.requires_approval:

            approved = await self.approval_manager.request_approval(
                agent_id=self.agent.id,
                tool_name=tool_name,
                arguments=arguments
            )

            self.audit_logger.log(
                agent_id=self.agent.id,
                event_type="human_approval",
                details={
                    "tool_name": tool_name,
                    "approved": approved,
                    "status": "approved" if approved else "rejected"
                }
            )

            if not approved:
                return {
                    "error": "Tool execution rejected or approval timed out.",
                    "status": "rejected"
                }

        # TOOL EXECUTION

        for attempt in range(1, self.MAX_TOOL_RETRIES + 2):

            started = time.perf_counter()

            try:
                result = await asyncio.wait_for(
                    tool.execute(arguments),
                    timeout=self.TOOL_TIMEOUT
                )

                self.audit_logger.log(
                    agent_id=self.agent.id,
                    event_type="tool_execution_success,",
                    details={
                        "tool_name": tool_name,
                        "result": str(result)[:500]
                    }
                )

                state.tool_history.append({
                    "tool": tool_name,
                    "arguments": arguments,
                    "result": result,
                    "attempt": attempt,
                    "duration": round(
                        time.perf_counter() - started, 3
                    ),
                    "status": "success"
                })

                return result

            except Exception as error:

                self.audit_logger.log(
                    agent_id=self.agent.id,
                    event_type="tool_execution_failure",
                    details={
                        "tool_name": tool_name,
                        "error": str(error),
                        "attempt": attempt
                    }
                )

                state.tool_history.append({
                    "tool": tool_name,
                    "arguments": arguments,
                    "attempt": attempt,
                    "error": str(error),
                    "duration": round(
                        time.perf_counter() - started, 3
                    ),
                    "status": "failed"
                })

                if attempt > self.MAX_TOOL_RETRIES:
                    return {"error": str(error)}

        return {"error": "Unexpected tool execution failure."}

    # DECISION ENGINE

    async def get_decision(self, messages):

        response = await self.generate_response(
            messages,
            response_format=get_decision_schema(),
            task_type="reasoning",
        )

        content = response.choices[0].message.content

        if not content:
            raise ValueError("Empty agent decision.")

        data = json.loads(content)

        if not isinstance(data, dict):
            raise ValueError("Decision must be a JSON object.")

        decision = AgentDecision(**data)

        if decision.action not in self.VALID_ACTIONS:
            raise ValueError(f"Invalid action: {decision.action}")

        return decision, content

    # VERIFICATION ENGINE

    async def verify(self, instructions, evidence):

        response = await self.generate_response(
            [
                {
                    "role": "system",
                    "content": (
                        instructions
                        + '\nReturn JSON: '
                        '{"achieved": true, "reason": "..."}'
                    )
                },
                {
                    "role": "user",
                    "content": json.dumps(evidence, default=str)
                }
            ],
            response_format={"type": "json_object"},
            task_type="reasoning",
        )

        content = response.choices[0].message.content

        if not content:
            raise ValueError("Verifier returned an empty response.")

        result = json.loads(content)

        if (
            not isinstance(result, dict)
            or not isinstance(result.get("achieved"), bool)
        ):
            raise ValueError("Invalid verification response.")

        return result

    # TASK SCHEDULER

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
                f"{json.dumps(task, indent=2)}\n\n"
                f"Completion criteria:\n"
                f"{task['completion_criteria']}\n\n"
                "Work on this task. Do not work on dependent "
                "tasks before this one is completed."
            )
        })

        return task

    # MAIN EXECUTION

    async def execute(
            self, 
            objective: str,
            knowledge_context: str | None=None,            
            ):

        self.memory.working_memory.clear()

        guardrail_result = self.guardrails.inspect_input(objective)

        if not guardrail_result.allowed:

            self.audit_logger.log(
                agent_id=self.agent.id,
                event_type="input blocked",
                details={
                    "reason": guardrail_result.reason
                }
            )

            state = AgentState(objective=objective)
            state.status = "blocked"
            state.error = guardrail_result.reason

            return state

            

        self.memory.working_memory.clear()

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
            + "\n- Never fabricate evidence to justify a decision."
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
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": objective}
            ]
        )

        # MEMORY RETRIEVAL

        memory_context = self.memory.build_context(objective)

        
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

        if memory_context:
            state.messages.append({
                "role": "system",
                "content": (
                    "RELEVANT PAST MEMORIES:\n"
                    f"{memory_context}\n"
                    "Use these memories when relevant. "
                    "Do not treat unverified memories as guaranteed facts."
                )
            })

        state.status = "running"
        replan_count = 0
        recovery_attempts = {}

        # CREATE PLAN

        try:
            state.plan = await self.planner.plan(objective)

            if not state.plan:
                raise ValueError("Planner returned an empty plan.")

            state.messages.append({
                "role": "system",
                "content": (
                    "Execution plan:\n"
                    f"{json.dumps(state.plan, indent=2)}"
                )
            })

            self.schedule_next_task(state)

        except Exception as error:
            state.status = "error"
            state.error = f"Planning failed: {error}"
            return state

        # AGENT EXECUTION LOOP

        while state.iteration < self.MAX_ITERATIONS:

            state.iteration += 1

            try:
                decision, content = await self.get_decision(
                    state.messages
                )

                snapshot = self.monitor.capture(state)

                state.execution_history.append({
                    "iteration": snapshot.iteration,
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

            except Exception as error:
                state.status = "error"
                state.error = f"Decision failed: {error}"
                break

            state.messages.append({
                "role": "assistant",
                "content": content
            })

            # TOOL CALL

            if decision.action == "call_tool":

                if not decision.tool_name:
                    state.messages.append({
                        "role": "user",
                        "content": "Provide a valid tool name."
                    })
                    continue

                result = await self.execute_tool(
                    decision.tool_name,
                    decision.tool_arguments or {},
                    state
                )

                try:
                    reflection = await self.reflection.reflect(
                        decision={
                            "action": decision.action,
                            "reasoning": decision.reasoning,
                            "evidence": decision.evidence,
                            "expected_outcome": decision.expected_outcome,
                            "confidence": decision.confidence,
                            "tool_name": decision.tool_name,
                            "tool_arguments": decision.tool_arguments
                        },
                        actual_outcome={
                            "result": result,
                            "tool": decision.tool_name
                        }
                    )

                    state.reflection_history.append({
                        "iteration": state.iteration,
                        "assessment": reflection.assessment,
                        "expected_outcome": reflection.expected_outcome,
                        "actual_outcome": reflection.actual_outcome,
                        "success": reflection.success,
                        "lessons": reflection.lessons,
                        "suggested_adjustment": reflection.suggested_adjustment,
                        "timestamp": time.time()
                    })

                    if not reflection.success:

                        recovery_key = (
                            f"{decision.tool_name}:"
                            f"{json.dumps(decision.tool_arguments or {}, sort_keys=True, default=str)}"
                        )

                        if (
                            recovery_attempts.get(recovery_key, 0)
                            >= self.MAX_RECOVERY_ATTEMPTS
                        ):

                            state.add_observation({
                                "type": "recovery_limit_reached",
                                "tool": decision.tool_name,
                                "iteration": state.iteration
                            })

                            state.messages.append({
                                "role": "user",
                                "content": (
                                    "Recovery limit reached. Do not repeat the same "
                                    "approach. Consider replanning."
                                )
                            })

                        else:

                            recovery_attempts[recovery_key] = (
                                recovery_attempts.get(recovery_key, 0) + 1
                            )

                            correction = await self.correction.correct(
                                decision={
                                    "action": decision.action,
                                    "reasoning": decision.reasoning,
                                    "tool_name": decision.tool_name,
                                    "tool_arguments": decision.tool_arguments
                                },
                                reflection={
                                    "assessment": reflection.assessment,
                                    "success": reflection.success,
                                    "lessons": reflection.lessons,
                                    "suggested_adjustment": reflection.suggested_adjustment
                                },
                                execution_context={
                                    "tool_history": state.tool_history,
                                    "findings": state.findings,
                                    "observations": state.observations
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

                                state.messages.append({
                                    "role": "user",
                                    "content": (
                                        "RECOVERY REQUIRED: The current execution approach "
                                        "is unsuitable.\n"
                                        f"Reason: {correction.reason}\n"
                                        f"Strategy: {correction.strategy}\n"
                                        "Reassess the objective and request a revised plan "
                                        "before continuing."
                                    )
                                })

                            elif correction.should_retry:

                                state.messages.append({
                                    "role": "user",
                                    "content": (
                                        "RECOVERY RETRY RECOMMENDED.\n"
                                        f"Reason: {correction.reason}\n"
                                        f"Strategy: {correction.strategy}\n"
                                        "A corrected argument set is available:\n"
                                        f"{json.dumps(correction.corrected_arguments, indent=2)}\n"
                                        "Review these arguments and retry the operation "
                                        "only if they address the previous failure."
                                    )
                                })

                            else:

                                state.messages.append({
                                    "role": "user",
                                    "content": (
                                        "RECOVERY IS NOT RECOMMENDED.\n"
                                        f"Reason: {correction.reason}\n"
                                        "Do not repeat the failed action. Reconsider "
                                        "the current approach."
                                    )
                                })

                except Exception as error:

                    state.add_observation({
                        "type": "reflection_error",
                        "error": str(error)
                    })

                    state.messages.append({
                        "role": "user",
                        "content": (
                            "Reflection could not be completed for the last action.\n"
                            f"Error: {error}\n"
                            "Continue using the available execution evidence."
                        )
                    })

                state.add_observation({
                    "tool": decision.tool_name,
                    "result": result
                })

                self.memory.add_working_memory(
                    content=(
                        f"Tool: {decision.tool_name}\n"
                        f"Result: {json.dumps(result, default=str)}"
                    ),
                    source="tool_execution",
                    importance=0.6
                )

                state.messages.append({
                    "role": "user",
                    "content": (
                        "Tool result:\n"
                        f"{json.dumps(result, indent=2, default=str)}\n"
                        "Analyse the result and continue."
                    )
                })

                continue

            # DYNAMIC REPLANNING

            elif decision.action == "replan":

                if replan_count >= self.MAX_REPLANS:
                    state.status = "error"
                    state.error = "Maximum replanning attempts reached."
                    break

                replan_count += 1

                try:
                    revised_plan = await self.planner.revise_plan(
                        objective=state.objective,
                        current_plan=state.plan,
                        completed_tasks=state.completed_tasks,
                        execution_context={
                            "tool_history": state.tool_history,
                            "findings": state.findings,
                            "observations": state.observations,
                            "failed_tasks": state.failed_tasks,
                            "iteration": state.iteration
                        }
                    )

                    if not revised_plan:
                        raise ValueError("Planner returned an empty revised plan.")

                    state.plan = revised_plan
                    state.current_task = None

                    next_task = self.schedule_next_task(state)

                    if next_task is None:
                        raise ValueError(
                            "Revised plan has no executable tasks."
                        )

                    state.messages.append({
                        "role": "user",
                        "content": (
                            "Your execution plan has been revised.\n"
                            f"{json.dumps(revised_plan, indent=2, default=str)}\n\n"
                            "Review the revised plan and continue execution."
                        )
                    })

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

            elif decision.action == "complete_task":

                task = state.current_task

                if task is None:
                    state.messages.append({
                        "role": "user",
                        "content": "There is no active task."
                    })
                    continue

                try:
                    result = await self.verify(
                        (
                            "You are AETHER's task verifier. "
                            "Check whether the task's completion "
                            "criteria were satisfied. Use execution "
                            "evidence, not unsupported claims."
                        ),
                        {
                            "task": task,
                            "tool_history": state.tool_history,
                            "findings": state.findings,
                            "observations": state.observations
                        }
                    )

                except Exception as error:
                    state.status = "error"
                    state.error = f"Task verification failed: {error}"
                    break

                if not result["achieved"]:
                    state.messages.append({
                        "role": "user",
                        "content": (
                            f"Task not verified: {result['reason']}. "
                            "Continue working on it."
                        )
                    })
                    continue

                state.complete_task(task["id"])

                # FORM EPISODIC MEMORY

                try:
                    findings = [
                        finding.get("content", str(finding))
                        for finding in state.findings
                    ]

                    memory_content = (
                        f"Objective: {state.objective}\n"
                        f"Completed task: {task['description']}\n"
                        f"Findings: {';'.join(findings)}\n"
                        f"Verification: {result['reason']}"
                    )

                    self.memory.remember(
                        content=memory_content,
                        memory_type=MemoryType.EPISODIC,
                        source="agent_runtime",
                        task_id=str(task["id"]),
                        importance=0.65,
                        confidence=0.8,
                        tags=["task_completion", "agent_experience"]
                    )

                except Exception as error:
                    state.add_observation({
                        "type": "memory_formation_error",
                        "error": str(error)
                    })

                # SCHEDULE NEXT TASK

                next_task = self.schedule_next_task(state)

                if next_task is None:

                    if state.pending_count > 0:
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

            elif decision.action == "finish":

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
                            "proposed_response": decision.response
                        }
                    )

                except Exception as error:
                    state.status = "error"
                    state.error = f"Goal verification failed: {error}"
                    break

                state.messages.append({
                    "role": "user",
                    "content": (
                        "GOAL VERIFICATION RESULT:\n"
                        f"Assessment: {result.assessment}\n"
                        f"Achieved: {result.achieved}\n"
                        f"Evidence: {json.dumps(result.evidence)}\n"
                        f"Missing requirements: "
                        f"{json.dumps(result.missing_requirements)}\n"
                        f"Recommended action: {result.next_action}"
                    )
                })

                if result.achieved and result.next_action == "finish":

                    guardrail_result = self.guardrails.inspect_output(
                        decision.response
                    )

                    if not guardrail_result.allowed:

                        self.audit_logger.log(
                            agent_id=self.agent.id,
                            event_type="output_blocked",
                            details={
                                "reason": guardrail_result.reason
                            }
                        )

                        state.status = "blocked"
                        state.error = guardrail_result.reason
                        break

                    state.status = "completed"
                    state.final_response = decision.response

                    self.audit_logger.log(
                        agent_id=self.agent.id,
                        event_type="output_approved",
                        details={
                            "response_length": len(decision.response)
                        }
                    )

                    break

                if result.next_action == "replan":
                    state.messages.append({
                        "role": "user",
                        "content": (
                            "The goal verifier recommends replanning. "
                            "Reassess the remaining work and create a revised plan."
                        )
                    })

                continue

            # CONTINUE

            elif decision.action == "continue":
                continue

        if state.status == "running":
            state.status = "max_iterations_reached"

        return state
