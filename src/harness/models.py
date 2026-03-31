from typing import Literal

from pydantic import BaseModel, Field


class HarnessConfig(BaseModel):
    """Persisted to workspace/config.json so agents can reference it."""

    user_prompt: str
    max_iterations: int
    pass_threshold: int
    generator_model: str
    evaluator_model: str


class HarnessProgress(BaseModel):
    """Persisted to workspace/progress.json to track harness state."""

    status: Literal[
        "generating", "evaluating", "passed", "failed", "max_iterations_reached"
    ]
    current_iteration: int
    max_iterations: int
    completed_iterations: int


class DimensionScore(BaseModel):
    score: int = Field(ge=1, le=10, description="Score from 1-10")
    reasoning: str = Field(description="Why this score was given")
    suggestions: list[str] = Field(description="Specific actionable improvements")


class EvaluationResult(BaseModel):
    design_quality: DimensionScore = Field(
        description="Coherent visual whole, layout consistency, visual hierarchy"
    )
    originality: DimensionScore = Field(
        description="Custom design decisions vs generic templates"
    )
    craft: DimensionScore = Field(
        description="Typography, spacing, color harmony, contrast ratios"
    )
    functionality: DimensionScore = Field(
        description="Purpose fulfillment, usability, working interactions"
    )
    overall_feedback: str = Field(
        description="Summary feedback for the generator to act on in the next iteration"
    )

    def passes_threshold(self, threshold: int = 7) -> bool:
        return all(
            dim.score >= threshold
            for dim in [
                self.design_quality,
                self.originality,
                self.craft,
                self.functionality,
            ]
        )

    def summary(self) -> str:
        lines = [
            f"  Design Quality:  {self.design_quality.score}/10",
            f"  Originality:     {self.originality.score}/10",
            f"  Craft:           {self.craft.score}/10",
            f"  Functionality:   {self.functionality.score}/10",
        ]
        return "\n".join(lines)

    def feedback_for_generator(self) -> str:
        sections = []
        for name, dim in [
            ("Design Quality", self.design_quality),
            ("Originality", self.originality),
            ("Craft", self.craft),
            ("Functionality", self.functionality),
        ]:
            section = f"### {name} ({dim.score}/10)\n{dim.reasoning}"
            if dim.suggestions:
                section += "\nSuggestions:\n" + "\n".join(
                    f"- {s}" for s in dim.suggestions
                )
            sections.append(section)
        sections.append(f"### Overall\n{self.overall_feedback}")
        return "\n\n".join(sections)
