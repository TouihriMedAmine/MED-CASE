from pydantic import BaseModel, ConfigDict, Field, field_validator


class TutorResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    level: int = Field(ge=0, le=4)
    message: str
    revealed_answer: bool = False
    topic: str = ""
    insufficient_context: bool = False

    @field_validator("message", "topic", mode="before")
    @classmethod
    def text(cls, value):
        if isinstance(value, list):
            return " ".join(str(item) for item in value if str(item).strip())
        return value or ""
