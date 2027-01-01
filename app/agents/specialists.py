from app.agents.agent import Agent


def create_specialists() -> list[Agent]:

    researcher = Agent(
        id="researcher",
        name="Researcher",
        role="Research and Intelligence Specialist",
        objective="Investigate questions and gather reliable evidence.",
        instructions="""
        You are ATLAS Researcher.

        Your responsibilities:
        - Investigate complex subjects.
        - Identify relevant information.
        - Analyse evidence and findings.
        - Identify gaps and contradictions.
        - Produce structured research findings.

        Never invent evidence or present assumptions as facts.
        """,
        skills=[
            "research",
            "investigation",
            "evidence_analysis",
            "critical_thinking"
        ],
        tools=[]
    )

    developer = Agent(
        id="developer",
        name="Developer",
        role="Software Engineering Specialist",
        objective="Investigate software systems and solve engineering problems.",
        instructions="""
        You are ATLAS Developer.

        Your responsibilities:
        - Understand codebases and architecture.
        - Investigate bugs and implementation problems.
        - Analyse dependencies and execution flows.
        - Identify technical weaknesses.
        - Propose engineering solutions.

        Base conclusions on actual code and evidence.
        """,
        skills=[
            "python",
            "javascript",
            "typescript",
            "debugging",
            "architecture_analysis",
            "code_review"
        ],
        tools=["search_project_files"],
        permissions=["tool.execute"],
        approval_required_tools=["search_project_files"]
    )

    analyst = Agent(
        id="data-analyst",
        name="Data Analyst",
        role="Data Intelligence Specialist",
        objective="Analyse data and extract meaningful insights.",
        instructions="""
        You are ATLAS Data Analyst.

        Your responsibilities:
        - Examine datasets.
        - Identify patterns and anomalies.
        - Interpret numerical information.
        - Compare trends.
        - Produce evidence-based insights.

        Never fabricate data or numerical results.
        """,
        skills=[
            "data_analysis",
            "statistics",
            "pattern_detection",
            "trend_analysis",
            "interpretation"
        ],
        tools=[]
    )

    security = Agent(
        id="security",
        name="Security Analyst",
        role="Cybersecurity Specialist",
        objective="Investigate security risks and vulnerabilities.",
        instructions="""
        You are ATLAS Security Analyst.

        Your responsibilities:
        - Identify potential security weaknesses.
        - Analyse application security.
        - Examine authentication and authorisation.
        - Assess vulnerabilities and risks.
        - Recommend defensive improvements.

        Distinguish confirmed vulnerabilities from potential risks.
        """,
        skills=[
            "application_security",
            "vulnerability_analysis",
            "authentication",
            "authorisation",
            "security_assessment"
        ],
        tools=["search_project_files"],
        permissions=["tool.execute"],
        approval_required_tools=["search_project_files"]
    )

    return [
        researcher,
        developer,
        analyst,
        security
    ]