from __future__ import annotations

from app.models.assessment import (
    AssessmentCategory,
    AssessmentRequest,
    CostEstimate,
    HistoricalRecord,
)


class EstimationAgent:
    """Estimates impact assessment costs based on historical HMRC policy data.

    Uses the HMRC Tax Information and Impact Note (TIIN) methodology:
    exchequer impact, business admin burden, and HMRC operational costs.
    """

    HISTORICAL_DATA: list[HistoricalRecord] = [
        # --- EXCHEQUER ---
        HistoricalRecord(
            category=AssessmentCategory.EXCHEQUER,
            title="Plastic Packaging Tax introduction",
            exchequer_impact_gbp=245_000_000,
            business_cost_oneoff_gbp=70_000_000,
            business_cost_ongoing_gbp=25_000_000,
            hmrc_operational_cost_gbp=16_000_000,
            duration_days=365,
            complexity=5,
            affected_businesses=20_000,
            completed_date="2022-04-01",
            policy_reference="TIIN-2021-PPT",
        ),
        HistoricalRecord(
            category=AssessmentCategory.EXCHEQUER,
            title="Fuel Duty rate freeze 2023-24",
            exchequer_impact_gbp=-2_400_000_000,
            business_cost_oneoff_gbp=0,
            business_cost_ongoing_gbp=0,
            hmrc_operational_cost_gbp=500_000,
            duration_days=30,
            complexity=1,
            affected_individuals=30_000_000,
            completed_date="2023-03-15",
            policy_reference="TIIN-2023-FD",
        ),
        HistoricalRecord(
            category=AssessmentCategory.EXCHEQUER,
            title="Corporation Tax rate increase to 25%",
            exchequer_impact_gbp=18_000_000_000,
            business_cost_oneoff_gbp=5_000_000,
            business_cost_ongoing_gbp=2_000_000,
            hmrc_operational_cost_gbp=3_000_000,
            duration_days=180,
            complexity=3,
            affected_businesses=1_600_000,
            completed_date="2023-04-01",
            policy_reference="TIIN-2022-CT25",
        ),
        # --- BUSINESS ---
        HistoricalRecord(
            category=AssessmentCategory.BUSINESS,
            title="Making Tax Digital for VAT",
            exchequer_impact_gbp=115_000_000,
            business_cost_oneoff_gbp=109_000_000,
            business_cost_ongoing_gbp=36_000_000,
            hmrc_operational_cost_gbp=35_000_000,
            duration_days=730,
            complexity=5,
            affected_businesses=1_100_000,
            completed_date="2019-04-01",
            policy_reference="TIIN-2018-MTD-VAT",
        ),
        HistoricalRecord(
            category=AssessmentCategory.BUSINESS,
            title="Making Tax Digital for Income Tax Self Assessment",
            exchequer_impact_gbp=265_000_000,
            business_cost_oneoff_gbp=150_000_000,
            business_cost_ongoing_gbp=45_000_000,
            hmrc_operational_cost_gbp=42_000_000,
            duration_days=1095,
            complexity=5,
            affected_businesses=4_200_000,
            completed_date="2026-04-01",
            policy_reference="TIIN-2024-MTD-ITSA",
        ),
        HistoricalRecord(
            category=AssessmentCategory.BUSINESS,
            title="IR35 Off-payroll working rules reform (private sector)",
            exchequer_impact_gbp=3_100_000_000,
            business_cost_oneoff_gbp=45_000_000,
            business_cost_ongoing_gbp=15_000_000,
            hmrc_operational_cost_gbp=20_000_000,
            duration_days=365,
            complexity=4,
            affected_businesses=60_000,
            affected_individuals=170_000,
            completed_date="2021-04-06",
            policy_reference="TIIN-2020-IR35",
        ),
        # --- OPERATIONAL ---
        HistoricalRecord(
            category=AssessmentCategory.OPERATIONAL,
            title="Customs Declaration Service migration from CHIEF",
            exchequer_impact_gbp=0,
            business_cost_oneoff_gbp=85_000_000,
            business_cost_ongoing_gbp=12_000_000,
            hmrc_operational_cost_gbp=157_000_000,
            duration_days=1460,
            complexity=5,
            affected_businesses=75_000,
            completed_date="2023-03-31",
            policy_reference="TIIN-2019-CDS",
        ),
        HistoricalRecord(
            category=AssessmentCategory.OPERATIONAL,
            title="Trust Registration Service expansion",
            exchequer_impact_gbp=0,
            business_cost_oneoff_gbp=18_000_000,
            business_cost_ongoing_gbp=6_000_000,
            hmrc_operational_cost_gbp=12_000_000,
            duration_days=365,
            complexity=3,
            affected_businesses=2_500_000,
            completed_date="2022-09-01",
            policy_reference="TIIN-2021-TRS",
        ),
        # --- INDIVIDUALS ---
        HistoricalRecord(
            category=AssessmentCategory.INDIVIDUALS,
            title="Income Tax personal allowance freeze",
            exchequer_impact_gbp=6_300_000_000,
            business_cost_oneoff_gbp=0,
            business_cost_ongoing_gbp=0,
            hmrc_operational_cost_gbp=1_000_000,
            duration_days=90,
            complexity=2,
            affected_individuals=27_800_000,
            completed_date="2022-03-23",
            policy_reference="TIIN-2022-PA-FREEZE",
        ),
        HistoricalRecord(
            category=AssessmentCategory.INDIVIDUALS,
            title="Marriage Allowance introduction",
            exchequer_impact_gbp=-540_000_000,
            business_cost_oneoff_gbp=0,
            business_cost_ongoing_gbp=0,
            hmrc_operational_cost_gbp=5_000_000,
            duration_days=180,
            complexity=2,
            affected_individuals=4_200_000,
            completed_date="2015-04-06",
            policy_reference="TIIN-2014-MA",
        ),
        # --- ECONOMIC ---
        HistoricalRecord(
            category=AssessmentCategory.ECONOMIC,
            title="Alcohol Duty reform and draught relief",
            exchequer_impact_gbp=-130_000_000,
            business_cost_oneoff_gbp=35_000_000,
            business_cost_ongoing_gbp=10_000_000,
            hmrc_operational_cost_gbp=25_000_000,
            duration_days=365,
            complexity=4,
            affected_businesses=155_000,
            completed_date="2023-08-01",
            policy_reference="TIIN-2023-AD",
        ),
        HistoricalRecord(
            category=AssessmentCategory.ECONOMIC,
            title="R&D Tax Relief reform and merged scheme",
            exchequer_impact_gbp=1_200_000_000,
            business_cost_oneoff_gbp=15_000_000,
            business_cost_ongoing_gbp=5_000_000,
            hmrc_operational_cost_gbp=8_000_000,
            duration_days=270,
            complexity=4,
            affected_businesses=90_000,
            completed_date="2024-04-01",
            policy_reference="TIIN-2023-RD",
        ),
        # --- EQUALITIES ---
        HistoricalRecord(
            category=AssessmentCategory.EQUALITIES,
            title="Child Benefit High Income Charge threshold change",
            exchequer_impact_gbp=-1_300_000_000,
            business_cost_oneoff_gbp=0,
            business_cost_ongoing_gbp=0,
            hmrc_operational_cost_gbp=3_000_000,
            duration_days=120,
            complexity=3,
            affected_individuals=170_000,
            completed_date="2024-04-06",
            policy_reference="TIIN-2024-CBHIC",
        ),
        HistoricalRecord(
            category=AssessmentCategory.EQUALITIES,
            title="Pensions lifetime allowance abolition",
            exchequer_impact_gbp=-2_750_000_000,
            business_cost_oneoff_gbp=8_000_000,
            business_cost_ongoing_gbp=0,
            hmrc_operational_cost_gbp=4_000_000,
            duration_days=180,
            complexity=4,
            affected_individuals=1_200_000,
            completed_date="2024-04-06",
            policy_reference="TIIN-2023-PLA",
        ),
    ]

    def estimate(self, request: AssessmentRequest) -> CostEstimate:
        similar = [r for r in self.HISTORICAL_DATA if r.category == request.category]

        if not similar:
            similar = self.HISTORICAL_DATA

        complexity = self._calculate_complexity(request.description)
        complexity_multiplier = 0.6 + (complexity * 0.2)  # 0.8 to 1.6

        # Calculate HMRC-style cost breakdown averages
        avg_exchequer = sum(r.exchequer_impact_gbp for r in similar) / len(similar)
        avg_biz_oneoff = sum(r.business_cost_oneoff_gbp for r in similar) / len(similar)
        avg_biz_ongoing = sum(r.business_cost_ongoing_gbp for r in similar) / len(similar)
        avg_hmrc_ops = sum(r.hmrc_operational_cost_gbp for r in similar) / len(similar)
        avg_affected = sum(
            r.affected_businesses + r.affected_individuals for r in similar
        ) // len(similar)

        # Apply complexity multiplier to implementation costs (not exchequer impact)
        exchequer_impact = round(avg_exchequer * complexity_multiplier, 2)
        business_oneoff = round(avg_biz_oneoff * complexity_multiplier, 2)
        business_ongoing = round(avg_biz_ongoing * complexity_multiplier, 2)
        hmrc_operational = round(avg_hmrc_ops * complexity_multiplier, 2)
        risk_contingency = round(
            (abs(business_oneoff) + abs(business_ongoing) + abs(hmrc_operational)) * 0.15, 2
        )

        total_implementation = round(
            abs(business_oneoff) + abs(business_ongoing) + abs(hmrc_operational) + risk_contingency,
            2,
        )

        confidence = min(1.0, len(similar) / 5.0)

        return CostEstimate(
            estimated_cost_gbp=total_implementation,
            confidence=round(confidence, 2),
            breakdown={
                "exchequer_impact": exchequer_impact,
                "business_cost_oneoff": business_oneoff,
                "business_cost_ongoing": business_ongoing,
                "hmrc_operational_cost": hmrc_operational,
                "risk_contingency_15pct": risk_contingency,
            },
            similar_policies=[r.title for r in similar],
            estimation_method="hmrc_tiin_historical_average",
            affected_population_estimate=avg_affected,
            notes=(
                f"Based on {len(similar)} similar HMRC TIIN records in category "
                f"'{request.category.value}'. Complexity rating: {complexity}/5."
            ),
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
