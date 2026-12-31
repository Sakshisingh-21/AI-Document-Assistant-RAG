from pydantic import BaseModel, Field, ConfigDict


class Ask(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    question: str = Field(min_length=1, max_length=1500)
    chat_id: int | None = Field(None, gt=0)
    summary: bool = False


class Citation(BaseModel):
    document_id: int
    filename: str
    page: int
    chunk_id: int
    text: str
