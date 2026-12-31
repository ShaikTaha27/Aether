from dataclasses import dataclass, field


@dataclass
class ImprovementReport:

    recommendations: list[str] = field(default_factory=list)
    strengths: list[str] = field(default_factory=list)
    overall_assessment: str = ""


class ImprovementEngine:

    def generate(
        self,
        performance,
        reasoning,
        decision,
        reliability,
        failures
    ) -> ImprovementReport:

        recommendations = []
        strengths = []

        # PERFORMANCE

        if performance.completion_rate < 0.7:
            recommendations.append(
                "Improve task completion through better planning."
            )
        else:
            strengths.append("Strong task completion performance.")

        # REASONING

        if reasoning.overall_score < 0.7:
            recommendations.append(
                "Improve reasoning quality and evidence grounding."
            )
        else:
            strengths.append("Good reasoning quality.")

        # DECISION QUALITY

        if decision.overall_score < 0.7:
            recommendations.append(
                "Improve decision-making and confidence calibration."
            )
        else:
            strengths.append("Good decision-making quality.")

        # RELIABILITY

        if reliability.reliability_score < 0.7:
            recommendations.append(
                "Improve execution reliability and reduce failures."
            )
        
        else:
            strengths.append("Reliable execution performance.")

        # FAILURE ANALYSIS

        if failures.recurring_failures:
            recommendations.append(
                "Investigate recurring failures: "
                + ", ".join(failures.recurring_failures)
            )

        if not recommendations:
            recommendations.append(
                "Maintain current execution strategies and monitor performance."
            )

        overall_assessment = (
            "Improvement required."
            if len(recommendations) > 1
            else "Performance is satisfactory."
        )

        return ImprovementReport(
            recommendations=recommendations,
            strengths=strengths,
            overall_assessment=overall_assessment
        )