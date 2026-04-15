import React, { useState } from "react";
import { AssessmentCategory } from "../types/assessment";
import type { AssessmentCategoryValue } from "../types/assessment";
import { createAssessment } from "../api/client";

interface AssessmentFormProps {
  onCreated: () => void;
}

export default function AssessmentForm({ onCreated }: AssessmentFormProps) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [category, setCategory] = useState<AssessmentCategoryValue>(
    AssessmentCategory.INFRASTRUCTURE
  );
  const [requestedBy, setRequestedBy] = useState("");
  const [tagsInput, setTagsInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!title.trim()) {
      setError("Title is required");
      return;
    }
    if (!description.trim()) {
      setError("Description is required");
      return;
    }
    if (!requestedBy.trim()) {
      setError("Requested by is required");
      return;
    }

    const tags = tagsInput
      .split(",")
      .map((t) => t.trim())
      .filter(Boolean);

    setLoading(true);
    try {
      await createAssessment({
        title: title.trim(),
        description: description.trim(),
        category,
        requested_by: requestedBy.trim(),
        tags: tags.length > 0 ? tags : undefined,
      });
      setTitle("");
      setDescription("");
      setCategory(AssessmentCategory.INFRASTRUCTURE);
      setRequestedBy("");
      setTagsInput("");
      onCreated();
    } catch {
      setError("Failed to create assessment. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <form className="assessment-form" onSubmit={handleSubmit}>
      <h2>New Assessment</h2>

      {error && <div className="form-error">{error}</div>}

      <div className="form-group">
        <label htmlFor="title">Title</label>
        <input
          id="title"
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Assessment title"
          disabled={loading}
        />
      </div>

      <div className="form-group">
        <label htmlFor="description">Description</label>
        <textarea
          id="description"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="Describe the change or project..."
          rows={4}
          disabled={loading}
        />
      </div>

      <div className="form-group">
        <label htmlFor="category">Category</label>
        <select
          id="category"
          value={category}
          onChange={(e) =>
            setCategory(e.target.value as AssessmentCategoryValue)
          }
          disabled={loading}
        >
          {Object.entries(AssessmentCategory).map(([key, value]) => (
            <option key={value} value={value}>
              {key.charAt(0) + key.slice(1).toLowerCase()}
            </option>
          ))}
        </select>
      </div>

      <div className="form-group">
        <label htmlFor="requested_by">Requested By</label>
        <input
          id="requested_by"
          type="text"
          value={requestedBy}
          onChange={(e) => setRequestedBy(e.target.value)}
          placeholder="Your name or email"
          disabled={loading}
        />
      </div>

      <div className="form-group">
        <label htmlFor="tags">Tags (comma-separated)</label>
        <input
          id="tags"
          type="text"
          value={tagsInput}
          onChange={(e) => setTagsInput(e.target.value)}
          placeholder="e.g. cloud, migration, cost"
          disabled={loading}
        />
      </div>

      <button type="submit" className="btn-primary" disabled={loading}>
        {loading ? "Submitting..." : "Submit Assessment"}
      </button>
    </form>
  );
}
