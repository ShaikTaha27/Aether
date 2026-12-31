from dataclasses import dataclass, field


@dataclass
class Agent:

    id: str
    name: str
    role: str
    objective: str
    instructions: str

    skills: list[str] = field(default_factory=list)
    tools: list[str] = field(default_factory=list)
    permissions: list[str] = field(default_factory=list)
    approval_required_tools: list[str] = field(default_factory=list)

    model: str = "gpt-4o-mini"