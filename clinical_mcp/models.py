from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, allow_inf_nan=False)
class RenalArgs(Strict):
    case_id: str = Field(pattern=r'^[A-Za-z0-9-]{1,60}$')
    as_of: str = Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    run_id: str = Field(pattern=r'^[a-f0-9]{32}$')
class RulesArgs(Strict):
    drug_ids: list[str] = Field(max_length=30)
    ids: list[str] = Field(default_factory=list, max_length=50)
    renal_result_id: str | None = None
    run_id: str = Field(pattern=r'^[a-f0-9]{32}$')
class RenalInput(Strict):
    age: int = Field(ge=18, le=120)
    sex: Literal['female', 'male']
    creatinine: float = Field(gt=0)
    unit: Literal['mg/dL', 'umol/L']
