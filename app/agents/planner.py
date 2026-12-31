import json

from app.llm.openai_provider import OpenAIProvider


class AgentPlanner:

    MAX_ATTEMPTS = 2

    def __init__(self):
        self.llm = OpenAIProvider()

    async def plan(self, objective: str) -> list[dict]:

        messages = [
            {
                "role": "system",
                "content": (
                    "Your are AETHER's planning engine.\n\n"

                    "Decompose the objective into actionable tasks.\n"
                    "Think about prerequisites and dependencies.\n"
                    "Keep tasks specific, independently verifiable,"
                    "and logically ordered.\n\n"

                    "Every task must contain:\n"
                    "- id: unique positive integer\n"
                    "- description: actionable instruction\n"
                    "- status: 'pending\n"
                    "- depends_on: list of prerequisite task IDs\n"
                    "- completion_criteria: measurable condition"
                    "for considering the task complete\n\n"

                    "Rules:\n"
                    "- Do not create redundant tasks.\n"
                    "- Do not create unnecessary task.\n"
                    "- Every dependency must reference another task.\n"
                    "- Tasks without prerequisites use an empty list.\n"
                    "- Dependencies must not form cycles.\n"
                    "- produce enoug detail to execute the objective.\n\n"

                    "Return JSON with a single 'tasks' array."



                )

                
            },
            {
                "role": "user",
                "content": objective
            }
        ]

        return await self.plan_from_messages(messages)


    # PLAN VALIDATION

    @staticmethod
    def validate_plan(tasks):

        if not isinstance(tasks, list) or not tasks:
            raise ValueError("Tasks must be a non-empty list.")

        task_ids = set()

        for task in tasks:

            if not isinstance(task, dict):
                raise ValueError("Every task must be an object.")

            required = {
                "id",
                "description",
                "status",
                "depends_on",
                "completion_criteria"
            }

            missing = required - task.keys()

            if missing:
                raise ValueError(
                    f"Task is missing fields: {missing}"
                )

            task_id = task["id"]

            if (
                not isinstance(task_id, int)
                or isinstance(task_id, bool)
                or task_id <= 0
            ):
                raise ValueError("Task IDs must be positive integers.")

            if task_id in task_ids:
                raise ValueError(f"Duplicate task ID: {task_id}")

            task_ids.add(task_id)

            if not isinstance(task["description"], str) or not task["description"].strip():
                raise ValueError(f"Task {task_id} has no description.")

            if not isinstance(task["completion_criteria"], str) or not task["completion_criteria"].strip():
                raise ValueError(
                    f"Task {task_id} has no completion criteria."
                )

            if task["status"] != "pending":
                raise ValueError(
                    f"Task {task_id} must initially be pending."
                )

            if not isinstance(task["depends_on"], list):
                raise ValueError(
                    f"Task {task_id} dependencies must be a list."
                )

            if len(task["depends_on"]) != len(set(task["depends_on"])):
                raise ValueError(
                    f"Task {task_id} contains duplicate dependencies."
                )

        for task in tasks:

            for dependency in task["depends_on"]:

                if dependency not in task_ids:
                    raise ValueError(
                        f"Task {task['id']} references "
                        f"unknown dependency {dependency}."
                    )

                if dependency == task["id"]:
                    raise ValueError(
                        f"Task {task['id']} depends on itself."
                    )

    # DEPENDENCY RESOLUTION

    @staticmethod
    def order_tasks(tasks):

        task_map = {
            task["id"]: task
            for task in tasks
        }

        ordered = []
        completed = set()

        while len(ordered) < len(tasks):

            ready_tasks = [
                task for task in tasks
                if task["id"] not in completed
                and all(
                    dependency in completed
                    for dependency in task["depends_on"]
                )
            ]

            if not ready_tasks:
                raise ValueError(
                    "Circular dependency detected in execution plan."
                )

            for task in ready_tasks:
                ordered.append(task)
                completed.add(task["id"])

        return ordered


    async def revise_plan(
            self,
            objective: str,
            current_plan: list[dict],
            completed_tasks: list[dict],
            execution_context: dict

    ) -> list[dict]:

        messages = [
            {
                "role": "system",
                "content": (
                    "Your are AETHER's adaptive planning engine.\n\n"
                    "Revise the execution plan using the latest execution"
                    "context.\n\n"
                    "Rules:\n"
                    "- Preserve all completed tasks exactly.\n"
                    "- Do not repeat completed work.\n"
                    "- Adapt unfinished tasks when necessary.\n"
                    "- Introduce new tasks when requried.\n"
                    "- Maintain valid task dependencies.\n"
                    "- Use unique positive integer task IDs.\n"
                    "- All returned tasks must initially have"
                    "status 'pending'.\n"
                    "- Include completed tasks in teh returned plan"
                    "with their original IDs and description.\n"
                    "- Ensure the revised plan achieves the orignal"
                    "objective.\n\n"
                    "Use the same task structure as the original planner.\n"
                    "Return JSON with a single 'tasks' array."

                )
            },
            {
                "role": "user",
                "content": json.dumps({
                    "objective": objective,
                    "current_plan": current_plan,
                    "completed_tasks": completed_tasks,
                    "execution_context": execution_context

                }, default = str)
            }
        ]

        revised_tasks = await self.plan_from_messages(messages)

        completed_map = {
            task["id"]: task
            for task in completed_tasks
        }

        for task in revised_tasks:
            if task["id"] in completed_map:
                task.update(completed_map[task["id"]])

        return revised_tasks

    async def plan_from_messages(self, messages: list[dict]) -> list[dict]:

        for attempt in range(self.MAX_ATTEMPTS):

            response = await self.llm.generate(
                messages,
                response_format={"type": "json_object"}
            )

            content = response.choices[0].messages.content

            if not content:
                raise ValueError("Planner returned an empty response.")

            try:
                result = json.loads(content)

                if not isinstance(result,dict):
                    raise ValueError("Plan must be a JSON object.")

                tasks = result.get("tasks")

                self.validate_plan(tasks)

                return self.order_tasks(tasks)

            except (json.JSONDecodeError, ValueError, TypeError) as error:

                if attempt == self.MAX_ATTEMPTS -1:
                    raise ValueError(
                        f"Planning failed validation: {error}"
                    ) from error

                messages.append({
                    "role": "assistant",
                    "content": content
                })

                messages.append({
                    "role": "user",
                    "content": (
                        f"The generated plan is invalid: {error}\n"
                        "Correct the plan and return valid JSON."
                    )
                })

            raise RuntimeError("Planner exhausted its attempts.")