from app.tools.tool import BaseTool


class ToolRegistry:

    def __init__(self):
        self.tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool):
        if tool.name in self.tools:
            raise ValueError(f"Tool already registered: {tool.name}")

        self.tools[tool.name] = tool

    def get(self, name: str) -> BaseTool | None:
        return self.tools.get(name)

    def list_tools(self) -> list[BaseTool]:
        return list(self.tools.values())

    def get_llm_tools(self, allowed_tools: list[str]) -> list[dict]:
        definitions = []

        for name in allowed_tools:
            tool = self.get(name)

            if tool is None:
                continue

            definitions.append({
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.parameters
                }
            })

        return definitions