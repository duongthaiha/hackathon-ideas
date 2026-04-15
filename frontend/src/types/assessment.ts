export const AssessmentCategory = {
  INFRASTRUCTURE: "infrastructure",
  APPLICATION: "application",
  SECURITY: "security",
  COMPLIANCE: "compliance",
  MIGRATION: "migration",
  OTHER: "other",
} as const;

export type AssessmentCategoryValue =
  (typeof AssessmentCategory)[keyof typeof AssessmentCategory];

export interface AssessmentRequest {
  title: string;
  description: string;
  category: AssessmentCategoryValue;
  requested_by: string;
  tags?: string[];
}

export interface CostEstimate {
  estimated_cost: number;
  currency: string;
  confidence: number;
  breakdown: Record<string, number>;
  similar_projects: string[];
  notes?: string;
}

export interface Assessment {
  id: string;
  title: string;
  description: string;
  category: AssessmentCategoryValue;
  requested_by: string;
  tags: string[];
  status: string;
  cost_estimate?: CostEstimate;
  created_at: string;
  updated_at: string;
}
