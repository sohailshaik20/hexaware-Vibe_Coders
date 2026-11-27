import { render, screen } from "@testing-library/react";
import ScoreBreakdown from "../components/ScoreBreakdown";
import TokenMeter from "../components/TokenMeter";
import { StatusBadge, UsageBadge } from "../components/ui";
import { fmtDuration } from "../utils/format";

const tokens = (used, level) => ({ tokens_used: used, token_budget: 1000, percent_used: used / 10, warning_level: level });

describe("TokenMeter", () => {
  it("shows usage and the warning label", () => {
    render(<TokenMeter tokens={tokens(750, "warning")} />);
    expect(screen.getByText("75%")).toBeInTheDocument();
    expect(screen.getByText(/Warning - over 70%/)).toBeInTheDocument();
    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "75");
  });
  it("shows exhausted state", () => {
    render(<TokenMeter tokens={tokens(1000, "exhausted")} />);
    expect(screen.getByText("Budget exhausted")).toBeInTheDocument();
  });
});

describe("ScoreBreakdown", () => {
  const score = {
    total: 87.5, formula: "32.5 + 10 + 30 + 15 = 87.5",
    prompt_quality: { points: 32.5, explanation: "best prompt", criteria: { edge_cases: { label: "Edge case coverage", points: 7.5, max: 10, explanation: "3/4", missing: ["negative numbers"] } } },
    prompt_improvement: { points: 10, effective_refinement: { points: 5, max: 5, explanation: "improved" }, efficient_refinement: { points: 5, max: 5, explanation: "no duplicates" } },
    test_cases: { points: 30, explanation: "30 x 9/9" },
    debugging: { points: 15, identification: { location: { points: 5, max: 5, explanation: "line changed" }, explanation: { points: 0, max: 5, explanation: "missing" } }, fix: { points: 10, max: 10, explanation: "6/6" } },
  };
  it("renders the total, formula and explanations", () => {
    render(<ScoreBreakdown score={score} />);
    expect(screen.getByText("Final score: 87.5 / 100")).toBeInTheDocument();
    expect(screen.getByText(score.formula)).toBeInTheDocument();
    expect(screen.getByText(/missing: negative numbers/)).toBeInTheDocument();
    expect(screen.getByText("Bug location identified")).toBeInTheDocument();
  });
  it("handles a missing score", () => {
    render(<ScoreBreakdown score={null} />);
    expect(screen.getByText(/No score calculated/)).toBeInTheDocument();
  });
});

describe("badges and formatting", () => {
  it("labels statuses and token count types", () => {
    render(<><StatusBadge status="debugging" /><UsageBadge source="azure_actual" /><UsageBadge source="mock_estimated" estimated /></>);
    expect(screen.getByText("Debugging")).toBeInTheDocument();
    expect(screen.getByText("actual (Azure)")).toBeInTheDocument();
    expect(screen.getByText("estimated (mock)")).toBeInTheDocument();
  });
  it("formats durations", () => {
    expect(fmtDuration(65)).toBe("01:05");
    expect(fmtDuration(3725)).toBe("1:02:05");
  });
});
