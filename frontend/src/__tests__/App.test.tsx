import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import App from "../App";

// Mock the API client so no real requests are made
vi.mock("../api/client", () => ({
  listAssessments: vi.fn().mockResolvedValue([]),
  getAssessment: vi.fn(),
  createAssessment: vi.fn(),
  reEstimate: vi.fn(),
}));

describe("App", () => {
  it("renders the header", () => {
    render(<App />);
    expect(screen.getByText("Impact Assessment Agent")).toBeInTheDocument();
  });

  it("renders the new assessment form", () => {
    render(<App />);
    expect(screen.getByLabelText("Title")).toBeInTheDocument();
    expect(screen.getByLabelText("Description")).toBeInTheDocument();
    expect(screen.getByLabelText("Category")).toBeInTheDocument();
    expect(screen.getByLabelText("Requested By")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /submit assessment/i })
    ).toBeInTheDocument();
  });
});
