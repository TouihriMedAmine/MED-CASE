from pydantic import BaseModel, ConfigDict, Field, field_validator


class ErrorClassification(BaseModel):
    model_config = ConfigDict(extra="ignore")

    type: str
    severity: str = "medium"
    explanation: str = ""
    confidence: float = Field(default=0.5, ge=0, le=1)

    @field_validator("confidence", mode="before")
    @classmethod
    def confidence_scale(cls, value):
        """95 et « 95 % » sont la même confiance que 0,95."""
        if value is None or value == "":
            return 0.5
        if isinstance(value, str):
            value = value.strip().rstrip("%").replace(",", ".")
        try:
            number = float(value)
        except (TypeError, ValueError):
            return 0.5
        if number > 1:
            number = number / 100
        return min(max(number, 0), 1)

    @field_validator("type", mode="before")
    @classmethod
    def named(cls, value):
        return str(value or "").strip().upper()

    @field_validator("explanation", mode="before")
    @classmethod
    def explained(cls, value):
        if isinstance(value, list):
            return " ".join(str(item) for item in value)
        return value or ""


class ReasoningEvaluation(BaseModel):
    model_config = ConfigDict(extra="ignore")

    diagnosis_score: float = Field(ge=0, le=100)
    reasoning_score: float = Field(ge=0, le=100)
    evidence_score: float = Field(ge=0, le=100)
    treatment_score: float = Field(ge=0, le=100)
    overall_reasoning_score: float = Field(ge=0, le=100)
    strengths: list[str] = []
    weaknesses: list[str] = []
    errors: list[ErrorClassification] = []
    recommendations: list[str] = []

    @field_validator("strengths", "weaknesses", "recommendations", mode="before")
    @classmethod
    def lists(cls, value):
        if value is None or value == "":
            return []
        if isinstance(value, str):
            return [value]
        return value

    @field_validator("errors", mode="before")
    @classmethod
    def error_list(cls, value):
        if value is None or value == "":
            return []
        if isinstance(value, dict):
            return [value]
        if isinstance(value, str):
            return []
        return value
