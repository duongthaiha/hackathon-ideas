from __future__ import annotations

from app.models.assessment import (
    AssessmentCategory,
    AssessmentRequest,
    CostEstimate,
    HistoricalRecord,
)


class EstimationAgent:
    HISTORICAL_DATA: list[HistoricalRecord] = [
        HistoricalRecord(
            category=AssessmentCategory.INFRASTRUCTURE,
            title="Cloud migration for payment service",
            actual_cost=125000,
            duration_days=90,
            complexity=4,
            completed_date="2024-01-15",
        ),
        HistoricalRecord(
            category=AssessmentCategory.INFRASTRUCTURE,
            title="Kubernetes cluster upgrade",
            actual_cost=45000,
            duration_days=30,
            complexity=3,
            completed_date="2024-03-20",
        ),
        HistoricalRecord(
            category=AssessmentCategory.APPLICATION,
            title="Customer portal redesign",
            actual_cost=200000,
            duration_days=120,
            complexity=5,
            completed_date="2023-11-01",
        ),
        HistoricalRecord(
            category=AssessmentCategory.APPLICATION,
            title="Internal dashboard MVP",
            actual_cost=35000,
            duration_days=21,
            complexity=2,
            completed_date="2024-02-10",
        ),
        HistoricalRecord(
            category=AssessmentCategory.SECURITY,
            title="SOC 2 compliance automation",
            actual_cost=80000,
            duration_days=60,
            complexity=4,
            completed_date="2024-04-05",
        ),
        HistoricalRecord(
            category=AssessmentCategory.COMPLIANCE,
            title="GDPR data audit and remediation",
            actual_cost=95000,
            duration_days=75,
            complexity=4,
            completed_date="2023-12-20",
        ),
        HistoricalRecord(
            category=AssessmentCategory.DATA,
            title="Data warehouse migration to Snowflake",
            actual_cost=150000,
            duration_days=100,
            complexity=5,
            completed_date="2024-02-28",
        ),
        HistoricalRecord(
            category=AssessmentCategory.DATA,
            title="ETL pipeline optimization",
            actual_cost=40000,
            duration_days=28,
            complexity=3,
            completed_date="2024-05-10",
        ),
    ]

    def estimate(self, request: AssessmentRequest) -> CostEstimate:
        similar = [r for r in self.HISTORICAL_DATA if r.category == request.category]

        if not similar:
            # Fallback to overall average when no category match
            similar = self.HISTORICAL_DATA

        avg_cost = sum(r.actual_cost for r in similar) / len(similar)
        complexity = self._calculate_complexity(request.description)

        complexity_multiplier = 0.6 + (complexity * 0.2)  # 0.8 to 1.6
        base_cost = avg_cost
        complexity_adjustment = base_cost * (complexity_multiplier - 1.0)
        risk_buffer = (base_cost + complexity_adjustment) * 0.15

        estimated_cost = base_cost + complexity_adjustment + risk_buffer

        # Confidence decreases with fewer data points
        confidence = min(1.0, len(similar) / 5.0)

        return CostEstimate(
            estimated_cost=round(estimated_cost, 2),
            confidence=round(confidence, 2),
            breakdown={
                "base_cost": round(base_cost, 2),
                "complexity_adjustment": round(complexity_adjustment, 2),
                "risk_buffer": round(risk_buffer, 2),
            },
            similar_projects=[r.title for r in similar],
            estimation_method="historical_average_with_complexity",
        )

    @staticmethod
    def _calculate_complexity(description: str) -> int:
        length = len(description)
        if length < 50:
            return 1
        if length < 100:
            return 2
        if length < 200:
            return 3
        if length < 400:
            return 4
        return 5
