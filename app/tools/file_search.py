from pathlib import Path
from typing import Any

from app.tools.tool import BaseTool


class FileSearchTool(BaseTool):

    def __init__(self, workspace_root: str):
        self.workspace_root = Path(workspace_root).resolve()

    @property
    def name(self) -> str:
        return "search_project_files"

    @property
    def description(self) -> str:
        return (
            "Search project files for a text query. "
            "Returns matching file paths, line numbers, and matching lines."
        )

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Text to search for."
                }
            },
            "required": ["query"],
            "additionalProperties": False
        }

    async def execute(self, arguments: dict[str, Any]) -> dict:
        query = arguments.get("query", "").strip()

        if not query:
            raise ValueError("Search query cannot be empty.")

        ignored_directories = {
            ".git", ".venv", "venv",
            "node_modules", "__pycache__", ".next"
        }

        results = []
        files_scanned = 0

        for file_path in self.workspace_root.rglob("*"):

            if not file_path.is_file():
                continue

            relative_path = file_path.relative_to(self.workspace_root)

            if any(part in ignored_directories for part in relative_path.parts):
                continue

            if file_path.suffix.lower() not in {
                ".py", ".ts", ".tsx", ".js", ".jsx",
                ".json", ".md", ".txt", ".yaml", ".yml"
            }:
                continue

            files_scanned += 1

            if files_scanned > 500:
                break

            try:
                if file_path.stat().st_size > 1_000_000:
                    continue

                with file_path.open("r", encoding="utf-8") as file:
                    for line_number, line in enumerate(file, start=1):

                        if query.lower() in line.lower():
                            results.append({
                                "file": str(relative_path),
                                "line": line_number,
                                "content": line.strip()
                            })

                        if len(results) >= 50:
                            break

            except (UnicodeDecodeError, PermissionError, OSError):
                continue

            if len(results) >= 50:
                break

        return {
            "query": query,
            "matches": results,
            "total_matches": len(results),
            "files_scanned": files_scanned
        }