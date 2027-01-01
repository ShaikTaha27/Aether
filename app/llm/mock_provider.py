import json
import re
from types import SimpleNamespace


class MockLLMProvider:

    def __init__(self):
        self.model = "aether-mock"

    @staticmethod
    def _response(data):
        return json.dumps(data)

    @staticmethod
    def _message_text(messages):
        return "\n".join(
            str(message.get("content", ""))
            for message in messages
            if isinstance(message, dict)
        )

    @staticmethod
    def _latest_task(messages):
        for message in reversed(messages):
            content = message.get("content", "")

            if (
                message.get("role") == "user"
                and "Your next executable task:" in content
            ):
                return content.split(
                    "Your next executable task:", 1
                )[1].strip()

        return ""

    @staticmethod
    def _objective(messages):
        for message in messages:
            if message.get("role") != "user":
                continue

            content = message.get("content", "")

            if (
                content
                and "Your next executable task:" not in content
                and "Analyse the result and continue." not in content
            ):
                return content.strip()

        return "Complete the requested objective."

    @staticmethod
    def _decision_count(messages):
        task_prompt_index = -1

        for index, message in enumerate(messages):
            content = message.get("content", "")

            if (
                message.get("role") == "user"
                and "Your next executable task:" in content
            ):
                task_prompt_index = index

        count = 0

        for message in messages[task_prompt_index + 1:]:
            if message.get("role") != "assistant":
                continue

            try:
                data = json.loads(message.get("content", ""))

                if isinstance(data, dict) and "action" in data:
                    count += 1

            except (ValueError, TypeError):
                continue

        return count

    @staticmethod
    def _available_tool_names(tools):
        names = []

        if not tools:
            return names

        for tool in tools:
            if isinstance(tool, dict):
                function = tool.get("function", {})
                name = function.get("name") or tool.get("name")
            else:
                name = getattr(tool, "name", None)

            if name:
                names.append(name)

        return names

    @staticmethod
    def _search_query(text):
        stop_words = {
            "the", "and", "for", "with", "from", "that",
            "this", "have", "what", "when", "where", "which",
            "your", "into", "about", "should", "would", "could",
            "make", "create", "build", "develop", "implement",
            "analyse", "analyze", "identify", "complete",
            "review", "check", "find", "search", "project",
            "files", "required", "work", "task", "objective",
            "need", "using", "based", "ensure", "please"
        }

        words = re.findall(r"[a-zA-Z_][a-zA-Z0-9_]{2,}", text)

        selected = []

        for word in words:
            if word.lower() in stop_words:
                continue

            if word.lower() not in {
                item.lower() for item in selected
            }:
                selected.append(word)

            if len(selected) >= 4:
                break

        return " ".join(selected) if selected else "main"

    @staticmethod
    def _has_tool_evidence(messages):
        text = MockLLMProvider._message_text(messages).lower()

        evidence_markers = (
            '"total_matches"',
            '"files_scanned"',
            '"matches"',
            '"tool_result"',
            '"tool_output"',
            "tool execution result",
            "tool returned",
        )

        return any(marker in text for marker in evidence_markers)

    @staticmethod
    def _has_successful_tool_evidence(messages):
        text = MockLLMProvider._message_text(messages).lower()

        failure_markers = (
            '"success": false',
            '"status": "failed"',
            '"error":',
            "tool execution failed",
            "tool timed out",
        )

        if any(marker in text for marker in failure_markers):
            return False

        return MockLLMProvider._has_tool_evidence(messages)

    @staticmethod
    def _json_user_payload(messages):
        for message in reversed(messages):
            if message.get("role") != "user":
                continue

            try:
                payload = json.loads(message.get("content", ""))

                if isinstance(payload, dict):
                    return payload

            except (ValueError, TypeError):
                continue

        return {}

    async def generate(
        self,
        messages,
        tools=None,
        response_format=None,
        model=None,
        task_type="general"
    ):

        system_prompt = ""

        if messages and isinstance(messages[0], dict):
            system_prompt = str(
                messages[0].get("content", "")
            ).lower()

        objective = self._objective(messages)
        active_task = self._latest_task(messages)

        # TASK DELEGATION

        if "task delegation engine" in system_prompt:

            payload = self._json_user_payload(messages)
            agents = payload.get("available_agents", [])

            assignments = []

            for agent in agents:
                skills = agent.get("skills") or []

                if not skills:
                    continue

                assignments.append({
                    "agent_id": agent["id"],
                    "required_skill": skills[0],
                    "objective": (
                        f"Contribute to the following objective: "
                        f"{payload.get('objective', '')}. "
                        f"Focus on your assigned expertise: {skills[0]}."
                    )
                })

            response_text = self._response({
                "assignments": assignments
            })

        # CONFLICT RESOLUTION

        elif "conflict resolution engine" in system_prompt:

            response_text = self._response({
                "conflicts": [],
                "resolved_claims": [],
                "unresolved_claims": [],
                "reasoning": (
                    "The mock resolver found no independently "
                    "verifiable contradictions requiring resolution."
                )
            })

        # RESULT AGGREGATION

        elif "result aggregation engine" in system_prompt:

            payload = self._json_user_payload(messages)
            results = payload.get("agent_results", [])

            successful = [
                result for result in results
                if result.get("status") == "completed"
            ]

            failed = [
                result for result in results
                if result.get("status") != "completed"
            ]

            response_text = self._response({
                "final_response": (
                    f"Collaboration processed {len(results)} agent "
                    f"results, with {len(successful)} completed "
                    f"and {len(failed)} unsuccessful."
                ),
                "key_findings": [
                    {
                        "agent_id": result.get("agent_id"),
                        "findings": result.get("findings", [])
                    }
                    for result in successful
                ],
                "limitations": [
                    result.get("error", "Agent did not complete.")
                    for result in failed
                ],
                "unresolved_conflicts": (
                    payload.get("conflict_resolution", {})
                    .get("unresolved_claims", [])
                ),
                "completion_status": (
                    "completed" if not failed else "partial"
                )
            })

        # DECISION EVALUATOR

        elif "decision evaluator" in system_prompt:

            response_text = self._response({
                "action_appropriateness": 0.9,
                "confidence_calibration": 0.85,
                "evidence_sufficiency": 0.8,
                "outcome_alignment": 0.9,
                "feedback": "Mock evaluation completed."
            })

        # REASONING EVALUATOR

        elif "reasoning evaluator" in system_prompt:

            response_text = self._response({
                "logical_consistency": 0.9,
                "evidence_grounding": 0.85,
                "goal_alignment": 0.9,
                "reasoning_clarity": 0.85,
                "feedback": "Mock reasoning evaluation completed."
            })

        # GOAL VERIFICATION

        elif "goal verification engine" in system_prompt:

            evidence_found = self._has_successful_tool_evidence(messages)

            response_text = self._response({
                "achieved": evidence_found,
                "assessment": "Tool execution evidence checked.",
                "evidence": (
                    ["Successful tool execution evidence detected."]
                    if evidence_found else []
                ),
                "missing_requirements": (
                    [] if evidence_found
                    else ["Successful tool execution evidence."]
                ),
                "next_action": "finish" if evidence_found else "continue"
            })

        # TASK VERIFICATION

        elif "task verification" in system_prompt:

            evidence_found = self._has_successful_tool_evidence(messages)

            response_text = self._response({
                "achieved": evidence_found,
                "reason": "Tool execution evidence checked."
            })

        # REFLECTION

        elif "execution reflection engine" in system_prompt:

            evidence_found = self._has_successful_tool_evidence(messages)

            response_text = self._response({
                "assessment": "Execution evidence checked.",
                "expected_outcome": "Execute the requested tool.",
                "actual_outcome": "Execution evidence checked.",
                "success": evidence_found,
                "lessons": ["Execution evidence was reviewed."],
                "suggested_adjustment": ""
            })

        # SELF CORRECTION

        elif (
            "self-correction" in system_prompt
            or "correction engine" in system_prompt
        ):

            response_text = self._response({
                "should_retry": False,
                "strategy": "no_retry",
                "reason": "No correction requested.",
                "corrected_arguments": None,
                "replan_required": False,
                "lessons_applied": []
            })

        # PLANNING

        elif "planning engine" in system_prompt:

            response_text = self._response({
                "tasks": [
                    {
                        "id": 1,
                        "description": "Inspect the project.",
                        "status": "pending",
                        "depends_on": [],
                        "completion_criteria": "Project information gathered."
                    },
                    {
                        "id": 2,
                        "description": "Analyse collected information.",
                        "status": "pending",
                        "depends_on": [1],
                        "completion_criteria": "Analysis completed."
                    },
                    {
                        "id": 3,
                        "description": "Prepare the final result.",
                        "status": "pending",
                        "depends_on": [2],
                        "completion_criteria": "Final result prepared."
                    }
                ]
            })

        # MAIN AGENT DECISION
        # Supports the primary agent and all specialist agents.

        elif (
            "autonomous intelligence agent" in system_prompt
            or "return one json decision per response" in system_prompt
        ):

            decision_count = self._decision_count(messages)

            available_tool_names = self._available_tool_names(tools)

            if decision_count == 0:

                if "search_project_files" in available_tool_names:

                    response_text = self._response({
                        "action": "call_tool",
                        "reasoning": (
                            "Inspecting project evidence using "
                            "the available project search tool."
                        ),
                        "evidence": [],
                        "expected_outcome": (
                            "Retrieve relevant project information."
                        ),
                        "confidence": 0.85,
                        "response": None,
                        "tool_name": "search_project_files",
                        "tool_arguments": {
                            "query": self._search_query(
                                active_task or objective
                            )
                        }
                    })

                else:

                    response_text = self._response({
                        "action": "complete_task",
                        "reasoning": (
                            "No tools are available to this agent. "
                            "Requesting task verification."
                        ),
                        "evidence": [],
                        "expected_outcome": (
                            "Verify the available execution evidence."
                        ),
                        "confidence": 0.5,
                        "response": None,
                        "tool_name": None,
                        "tool_arguments": None
                    })

            elif decision_count <= 1:

                response_text = self._response({
                    "action": "complete_task",
                    "reasoning": "Requesting task verification.",
                    "evidence": [],
                    "expected_outcome": "Verify task execution.",
                    "confidence": 0.8,
                    "response": None,
                    "tool_name": None,
                    "tool_arguments": None
                })

            else:

                response_text = self._response({
                    "action": "finish",
                    "reasoning": "Execution steps processed.",
                    "evidence": [],
                    "expected_outcome": "Complete the objective.",
                    "confidence": 0.85,
                    "response": (
                        "Mock execution finished. "
                        "Objective achievement is not independently established."
                    ),
                    "tool_name": None,
                    "tool_arguments": None
                })

        else:

            response_text = (
                "AETHER mock response: "
                "No specialised mock handler matched this request."
            )

        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        role="assistant",
                        content=response_text,
                        tool_calls=None
                    ),
                    finish_reason="stop"
                )
            ],
            usage=SimpleNamespace(
                prompt_tokens=100,
                completion_tokens=20,
                total_tokens=120
            ),
            model=model or self.model
        )