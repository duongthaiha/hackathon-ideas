import { useEffect, useState, useCallback } from "react";
import type { Assessment } from "./types/assessment";
import { listAssessments, getAssessment } from "./api/client";
import AssessmentForm from "./components/AssessmentForm";
import AssessmentList from "./components/AssessmentList";
import CostEstimateView from "./components/CostEstimate";
import ChatPanel from "./components/ChatPanel";
import "./App.css";

export default function App() {
  const [assessments, setAssessments] = useState<Assessment[]>([]);
  const [selected, setSelected] = useState<Assessment | null>(null);
  const [showChat, setShowChat] = useState(false);

  const fetchAssessments = useCallback(async () => {
    try {
      const data = await listAssessments();
      setAssessments(data);
    } catch {
      // API may not be available yet
    }
  }, []);

  useEffect(() => {
    fetchAssessments();
  }, [fetchAssessments]);

  const handleSelect = async (assessment: Assessment) => {
    try {
      const full = await getAssessment(assessment.id);
      setSelected(full);
    } catch {
      setSelected(assessment);
    }
    setShowChat(false);
  };

  const handleUpdated = (updated: Assessment) => {
    setSelected(updated);
    setAssessments((prev) =>
      prev.map((a) => (a.id === updated.id ? updated : a))
    );
  };

  return (
    <div className="app">
      <header className="app-header">
        <h1>Impact Assessment Agent</h1>
      </header>

      <div className="app-layout">
        <aside className="sidebar">
          <AssessmentForm onCreated={fetchAssessments} />
        </aside>

        <main className="main-content">
          <AssessmentList
            assessments={assessments}
            selectedId={selected?.id}
            onSelect={handleSelect}
          />

          {selected && (
            <>
              <CostEstimateView
                assessment={selected}
                onUpdated={handleUpdated}
              />

              <div className="chat-toggle">
                <button
                  className="btn-primary"
                  onClick={() => setShowChat(!showChat)}
                >
                  {showChat ? "Hide Agent Chat" : "🤖 Open Multi-Agent Chat"}
                </button>
              </div>

              {showChat && <ChatPanel assessment={selected} />}
            </>
          )}
        </main>
      </div>
    </div>
  );
}
