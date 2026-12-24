"""Pydantic models for the job-post analysis: the structured output Claude returns."""

from enum import StrEnum

from pydantic import BaseModel, Field


class CaseInsensitiveStrEnum(StrEnum):
    """A StrEnum that also accepts its values in any capitalization."""

    @classmethod
    def _missing_(cls, value: object) -> CaseInsensitiveStrEnum | None:
        if isinstance(value, str):
            for member in cls:
                if member.value == value.lower():
                    return member
        return None


class Seniority(CaseInsensitiveStrEnum):
    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"
    TEAM_LEAD = "team_lead"
    STAFF_OR_PRINCIPAL = "staff_or_principal"
    UNKNOWN = "unknown"


class WorkModel(CaseInsensitiveStrEnum):
    ON_SITE = "on-site"
    HYBRID = "hybrid"
    REMOTE = "remote"
    UNKNOWN = "unknown"


class AiInvolvementLevel(CaseInsensitiveStrEnum):
    BUILDS_AI_FEATURES = "builds_ai_features"
    TRAINS_MODELS = "trains_models"
    USES_AI_TOOLS = "uses_ai_tools"
    NONE_MENTIONED = "none_mentioned"


class Severity(CaseInsensitiveStrEnum):
    MEDIUM = "medium"
    HIGH = "high"


class Requirement(BaseModel):
    description: str = Field(
        description="The requirement in a few words, e.g. 'React with TypeScript'"
    )
    min_years: int | None = Field(
        description="Minimum years asked for, e.g. 5 for '5+ years'. "
        "Null if the post gives no number."
    )


class AiInvolvement(BaseModel):
    evidence: list[str] = Field(
        description="Short quotes from the post about AI in this role. Empty if none."
    )
    level: AiInvolvementLevel = Field(
        description="The main way the role involves AI. builds_ai_features: builds "
        "product features on LLMs or agents. trains_models: trains or fine-tunes "
        "models, ML research or data science. uses_ai_tools: uses AI tools such as "
        "coding assistants. none_mentioned: no AI in the post."
    )


class FlaggedInstruction(BaseModel):
    text: str = Field(description="The exact text from the post that addresses an AI.")
    reason: str = Field(description="One sentence on why it was flagged.")
    severity: Severity = Field(
        description="medium: tries to steer the analysis. high: tries to make the "
        "model ignore its rules or take an action."
    )


class AnalysisResult(BaseModel):
    role_title: str
    seniority: Seniority
    location: str | None
    work_model: WorkModel
    office_days_min: int | None = Field(
        description="Fewest office days a week, e.g. 2 for '2-3 days'. If one number "
        "is given, use it here and in office_days_max. Null if not stated."
    )
    office_days_max: int | None = Field(
        description="Most office days a week, e.g. 3 for '2-3 days'. "
        "Null if not stated."
    )
    responsibilities: list[str] = Field(
        description="What the person will do, as short bullet points."
    )
    must_haves: list[Requirement]
    nice_to_haves: list[Requirement]
    tech_stack: list[str] = Field(
        description="Every technology named anywhere in the post, by its common name."
    )
    ai_involvement: AiInvolvement
    red_flags: list[str]
    questions_for_recruiter: list[str]
    ai_instructions_found: list[FlaggedInstruction]
