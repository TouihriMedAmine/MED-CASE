from pydantic import BaseModel, ConfigDict, Field


class Recommendation(BaseModel):
    model_config = ConfigDict(extra="ignore")

    case_slug: str = ""
    title: str = ""
    difficulty: str = ""
    focus: str = ""
    explanation: str
    competency: str = ""
    score: float = Field(default=0, ge=0, le=100)
