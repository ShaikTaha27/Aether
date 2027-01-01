from dataclasses import dataclass

from app.evaluation.decision import DecisionEvaluator
from app.evaluation.failure import FailureAnalyzer
from app.evaluation.improvement import ImprovementEngine
from app.evaluation.performance import PerformanceEvaluator
from app.evaluation.reasoning import ReasoningEvaluator
from app.evaluation.reliability import ReliabilityEvaluator


@dataclass
class EvaluationReport:

    decision: object
    failure: object
    improvement: object
    performance: object
    reasoning: object
    reliability: object


class EvaluationPipeline:

    def __init__(self, infrastructure):

        self.decision = DecisionEvaluator(infrastructure)
        self.failure = FailureAnalyzer()
        self.improvement = ImprovementEngine()
        self.performance = PerformanceEvaluator()
        self.reasoning = ReasoningEvaluator(infrastructure)
        self.reliability = ReliabilityEvaluator()
        

    async def evaluate(self, objective, state):

        # 1. PERFORMANCE
        performance_report = self.performance.evaluate(state)

        # 2. RELIABILITY
        reliability_report = self.reliability.evaluate(state)

        # 3. FAILURE ANALYSIS
        failure_report = self.failure.analyze(state)

        # 4. DECISION QUALITY
        decision_report = await self.decision.evaluate(
            objective,
            state.decision_history,
            state.execution_history
        )

        # 5. REASONING QUALITY
        reasoning_report = await self.reasoning.evaluate(
            objective,
            state.decision_history
        )

        # 6. IMPROVEMENT RECOMMENDATIONS
        improvement_report = self.improvement.generate(
            performance_report,
            reasoning_report,
            decision_report,
            reliability_report,
            failure_report
        )

        return EvaluationReport(
            decision=decision_report,
            failure=failure_report,
            improvement=improvement_report,
            performance=performance_report,
            reasoning=reasoning_report,
            reliability=reliability_report
        )