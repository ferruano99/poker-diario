from pydantic import BaseModel, ConfigDict, Field


class MotivationalPhraseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    frase: str


class MotivationalPhraseIn(BaseModel):
    frase: str = Field(min_length=1, max_length=500)
