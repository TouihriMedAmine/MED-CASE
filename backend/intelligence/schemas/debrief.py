from pydantic import BaseModel, ConfigDict, field_validator


def _as_list(value):
    if value is None or value == "":
        return []
    if isinstance(value, str):
        return [value]
    return value


def _as_text(value):
    if isinstance(value, list):
        return " · ".join(str(item) for item in value if str(item).strip())
    return value or ""


class StudentDebrief(BaseModel):
    model_config = ConfigDict(extra="ignore")

    did_well: list[str] = []
    missed: list[str] = []
    reasoning_errors: list[str] = []
    pattern: str = ""
    competencies_affected: list[str] = []
    recommended_revision: str = ""
    recommended_next_focus: str = ""
    why_wrong: str = ""

    @field_validator("did_well", "missed", "reasoning_errors", "competencies_affected", mode="before")
    @classmethod
    def lists(cls, value):
        return _as_list(value)

    @field_validator("pattern", "recommended_revision", "recommended_next_focus", "why_wrong", mode="before")
    @classmethod
    def text(cls, value):
        return _as_text(value)
