import { useState } from "react";
import type { Assessment } from "../types/assessment";
import { reEstimate } from "../api/client";

interface CostEstimateProps {
  assessment: Assessment;
  onUpdated: (updated: Assessment) => void;
}

function formatCurrency(amount: number, currency: string): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: currency || "USD",
  }).format(amount);
}

export default function CostEstimateView({
  assessment,
  onUpdated,
}: CostEstimateProps) {
  const [loading, setLoading] = useState(false);
  const estimate = assessment.cost_estimate;

  const handleReEstimate = async () => {
    setLoading(true);
    try {
      const updated = await reEstimate(assessment.id);
      onUpdated(updated);
    } catch {
      // silently fail — could add error state
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="cost-estimate-panel">
      <h2>Assessment Details</h2>

      <div className="detail-section">
        <h3>{assessment.title}</h3>
        <p className="detail-description">{assessment.description}</p>

        <div className="detail-meta">
          <span>
            <strong>Category:</strong> {assessment.category}
          </span>
          <span>
            <strong>Status:</strong> {assessment.status}
          </span>
          <span>
            <strong>Requested by:</strong> {assessment.requested_by}
          </span>
        </div>

        {assessment.tags.length > 0 && (
          <div className="detail-tags">
            {assessment.tags.map((tag) => (
              <span key={tag} className="tag">
                {tag}
              </span>
            ))}
          </div>
        )}
      </div>

      {estimate ? (
        <div className="estimate-section">
          <h3>Cost Estimate</h3>

          <div className="estimate-summary">
            <div className="estimate-cost">
              <span className="cost-label">Estimated Cost</span>
              <span className="cost-value">
                {formatCurrency(estimate.estimated_cost, estimate.currency)}
              </span>
            </div>
            <div className="estimate-confidence">
              <span className="cost-label">Confidence</span>
              <span className="confidence-value">
                {Math.round(estimate.confidence * 100)}%
              </span>
            </div>
          </div>

          {Object.keys(estimate.breakdown).length > 0 && (
            <div className="breakdown-section">
              <h4>Cost Breakdown</h4>
              <table className="breakdown-table">
                <thead>
                  <tr>
                    <th>Item</th>
                    <th>Cost</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(estimate.breakdown).map(([item, cost]) => (
                    <tr key={item}>
                      <td>{item}</td>
                      <td>
                        {formatCurrency(cost, estimate.currency)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {estimate.similar_projects.length > 0 && (
            <div className="similar-section">
              <h4>Similar Projects</h4>
              <ul>
                {estimate.similar_projects.map((project) => (
                  <li key={project}>{project}</li>
                ))}
              </ul>
            </div>
          )}

          {estimate.notes && (
            <div className="notes-section">
              <h4>Notes</h4>
              <p>{estimate.notes}</p>
            </div>
          )}
        </div>
      ) : (
        <div className="no-estimate">
          <p>No cost estimate available yet.</p>
        </div>
      )}

      <button
        className="btn-secondary"
        onClick={handleReEstimate}
        disabled={loading}
      >
        {loading ? "Re-estimating..." : "Re-estimate"}
      </button>
    </div>
  );
}
