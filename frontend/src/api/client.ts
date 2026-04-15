import axios from "axios";
import type { Assessment, AssessmentRequest } from "../types/assessment";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "",
});

export async function createAssessment(
  request: AssessmentRequest
): Promise<Assessment> {
  const response = await api.post<Assessment>("/api/assessments", request);
  return response.data;
}

export async function listAssessments(): Promise<Assessment[]> {
  const response = await api.get<Assessment[]>("/api/assessments");
  return response.data;
}

export async function getAssessment(id: string): Promise<Assessment> {
  const response = await api.get<Assessment>(`/api/assessments/${id}`);
  return response.data;
}

export async function reEstimate(id: string): Promise<Assessment> {
  const response = await api.post<Assessment>(
    `/api/assessments/${id}/re-estimate`
  );
  return response.data;
}
