export const AssessmentCategory = {
  EXCHEQUER: "EXCHEQUER",
  ECONOMIC: "ECONOMIC",
  BUSINESS: "BUSINESS",
  INDIVIDUALS: "INDIVIDUALS",
  EQUALITIES: "EQUALITIES",
  OPERATIONAL: "OPERATIONAL",
  OTHER: "OTHER",
} as const;

export type AssessmentCategoryValue =
  (typeof AssessmentCategory)[keyof typeof AssessmentCategory];

export interface AssessmentRequest {
  title: string;
  description: string;
  category: AssessmentCategoryValue;
  requested_by: string;
  affected_population?: string;
  tags?: string[];
}

export interface CostEstimate {
  estimated_cost_gbp: number;
  confidence: number;
  breakdown: Record<string, number>;
  similar_policies: string[];
  estimation_method: string;
  affected_population_estimate: number;
  notes?: string;
}

export interface Assessment {
  id: string;
  request: AssessmentRequest;
  estimate: CostEstimate | null;
  status: string;
  created_at: string;
  updated_at: string;
}
