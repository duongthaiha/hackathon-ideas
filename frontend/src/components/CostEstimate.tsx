import { useState } from "react";
import type { Assessment } from "../types/assessment";
import { reEstimate } from "../api/client";

interface CostEstimateProps {
  assessment: Assessment;
  onUpdated: (updated: Assessment) => void;
}

function formatCurrency(amount: number): string {
  return new Intl.NumberFormat("en-GB", {
    style: "currency",
    currency: "GBP",
  }).format(amount);
}

export default function CostEstimateView({
  assessment,
  onUpdated,
}: CostEstimateProps) {
  const [loading, setLoading] = useState(false);
  const estimate = assessment.estimate;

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
        <h3>{assessment.request.title}</h3>
        <p className="detail-description">{assessment.request.description}</p>

        <div className="detail-meta">
          <span>
            <strong>Category:</strong> {assessment.request.category}
          </span>
          <span>
            <strong>Status:</strong> {assessment.status}
          </span>
          <span>
            <strong>Requested by:</strong> {assessment.request.requested_by}
          </span>
        </div>

        {assessment.request.tags && assessment.request.tags.length > 0 && (
          <div className="detail-tags">
            {assessment.request.tags.map((tag) => (
              <span key={tag} className="tag">
                {tag}
              </span>
            ))}
          </div>
        )}
      </div>

      {estimate ? (
        <div className="estimate-section">
          <h3>Cost Estimate (HMRC TIIN)</h3>

          <div className="estimate-summary">
            <div className="estimate-cost">
              <span className="cost-label">Total Implementation Cost</span>
              <span className="cost-value">
                {formatCurrency(estimate.estimated_cost_gbp)}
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
              <h4>TIIN Cost Breakdown</h4>
              <table className="breakdown-table">
                <thead>
                  <tr>
                    <th>Category</th>
                    <th>Amount (GBP)</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(estimate.breakdown).map(([item, cost]) => (
                    <tr key={item}>
                      <td>{item.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())}</td>
                      <td>
                        {formatCurrency(cost)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {estimate.similar_policies.length > 0 && (
            <div className="similar-section">
              <h4>Similar HMRC Policies</h4>
              <ul>
                {estimate.similar_policies.map((policy) => (
                  <li key={policy}>{policy}</li>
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

          {assessment.request.known_costs && (
            <div className="known-costs-section">
              <h4>Known Costs (Actual/Expected)</h4>
              <table className="breakdown-table">
                <thead>
                  <tr>
                    <th>Category</th>
                    <th>Amount (GBP)</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(assessment.request.known_costs).map(([item, cost]) => (
                    <tr key={item}>
                      <td>{item.replace(/_gbp/, "").replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())}</td>
                      <td>{formatCurrency(cost as number)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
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
