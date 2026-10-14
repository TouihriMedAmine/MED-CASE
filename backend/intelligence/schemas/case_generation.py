from pydantic import BaseModel, ConfigDict, Field, field_validator


def _as_list(value):
    if value is None or value == "":
        return []
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    if isinstance(value, list):
        return value
    return [str(value)]


def _as_text(value):
    if isinstance(value, list):
        return " ".join(str(item).strip() for item in value if str(item).strip())
    return "" if value is None else str(value)


class CaseGenerationResult(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str
    patient_profile: str = ""
    chief_complaint: str = ""
    history: str = ""
    symptoms: list[str] = []
    vitals: list[str] = []
    laboratory: list[str] = []
    differential: list[str] = []
    expected_diagnosis: str
    reasoning: str = ""
    treatment: str = ""
    learning_objectives: list[str] = []
    competencies: list[str] = []
    hints: list[str] = []
    misconceptions: list[str] = []
    educational_only: bool = True

    @field_validator(
        "symptoms", "vitals", "laboratory", "differential", "learning_objectives",
        "competencies", "hints", "misconceptions", mode="before",
    )
    @classmethod
    def lists_from_text(cls, value):
        return _as_list(value)

    @field_validator(
        "title", "patient_profile", "chief_complaint", "history",
        "expected_diagnosis", "reasoning", "treatment", mode="before",
    )
    @classmethod
    def text_from_list(cls, value):
        return _as_text(value)

    @field_validator("educational_only", mode="before")
    @classmethod
    def flag_from_text(cls, value):
        if isinstance(value, str):
            return value.strip().lower() not in ("false", "0", "non", "no")
        if value is None:
            return True
        return bool(value)


class ConceptMapEvaluation(BaseModel):
    model_config = ConfigDict(extra="ignore")

    score: float = Field(ge=0, le=100)
    missing_concepts: list[str] = []
    incorrect_relationships: list[str] = []
    strengths: list[str] = []
    feedback: list[str] = []

    @field_validator("score", mode="before")
    @classmethod
    def score_from_text(cls, value):
        if isinstance(value, str):
            return value.strip().rstrip("%")
        return value

    @field_validator("missing_concepts", "incorrect_relationships", "strengths", "feedback", mode="before")
    @classmethod
    def concept_lists(cls, value):
        return _as_list(value)
