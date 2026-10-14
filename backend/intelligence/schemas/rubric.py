from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class RubricAxis(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str
    weight: int = Field(ge=0, le=100)

    @field_validator("name", mode="before")
    @classmethod
    def name_from_list(cls, value):
        if isinstance(value, list):
            return " ".join(str(item) for item in value)
        return "" if value is None else str(value)

    @field_validator("weight", mode="before")
    @classmethod
    def weight_from_text(cls, value):
        if isinstance(value, str):
            return value.strip().rstrip("%")
        return value


class RubricSuggestion(BaseModel):
    model_config = ConfigDict(extra="ignore")

    axes: list[RubricAxis]
    rationale: str = ""

    @model_validator(mode="after")
    def weights_sum_to_100(self):
        total = sum(axis.weight for axis in self.axes)
        if total != 100:
            raise ValueError(f"La somme des poids doit être 100, pas {total}.")
        return self
