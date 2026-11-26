from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

class DiagnosisRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    question: str = Field(min_length=1, max_length=1000)


class EvidenceItem(BaseModel):
    id: str
    tool: str
    data: dict


class EvidenceClaim(BaseModel):
    statement: str
    evidence_ids: list[str] = Field(min_length=1)


class PossibleCause(BaseModel):
    description: str
    evidence_ids: list[str]
    verification_needed: str


class DiagnosisReport(BaseModel):
    confirmed_facts: list[EvidenceClaim]
    possible_causes: list[PossibleCause]
    root_cause: EvidenceClaim | None = None
    missing_evidence: list[str]
    recommendations: list[str]


class DiagnosisResponse(BaseModel):
    question: str
    answer: str
    tools_called: list[str]

    service_name: str | None = None
    knowledge_sources: list[str] = Field(default_factory=list)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    report: DiagnosisReport | None = None
    id: int | None = None
    created_at: datetime | None = None
    
class DiagnosisHistoryItem(BaseModel):
    id: int
    question: str
    service_name: str
    created_at: datetime