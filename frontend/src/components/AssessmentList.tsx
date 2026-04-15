import type { Assessment } from "../types/assessment";

interface AssessmentListProps {
  assessments: Assessment[];
  selectedId?: string;
  onSelect: (assessment: Assessment) => void;
}

export default function AssessmentList({
  assessments,
  selectedId,
  onSelect,
}: AssessmentListProps) {
  if (assessments.length === 0) {
    return (
      <div className="assessment-list-empty">
        <p>No assessments yet. Create one to get started.</p>
      </div>
    );
  }

  return (
    <div className="assessment-list">
      <h2>Assessments</h2>
      <div className="card-grid">
        {assessments.map((assessment) => (
          <div
            key={assessment.id}
            className={`assessment-card ${
              selectedId === assessment.id ? "selected" : ""
            }`}
            onClick={() => onSelect(assessment)}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") onSelect(assessment);
            }}
          >
            <div className="card-header">
              <h3>{assessment.request.title}</h3>
              <span className={`status-badge status-${assessment.status}`}>
                {assessment.status}
              </span>
            </div>
            <div className="card-meta">
              <span className="category-tag">{assessment.request.category}</span>
              <span className="card-date">
                {new Date(assessment.created_at).toLocaleDateString()}
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
