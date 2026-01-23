from pydantic import BaseModel, Field
from typing import Dict, Any, Literal

class ETLMessage(BaseModel):
    table: str = Field(min_length=1)
    op: Literal["insert"] = "insert"
    data: Dict[str, Any]
