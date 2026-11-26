from langgraph.graph import MessagesState

from app.schemas.diagnosis import (
    DiagnosisReport,
    EvidenceItem
)


class DiagnosisState(MessagesState):
    question: str
    service_name: str | None
    knowledge: list[dict]
    evidence: list[EvidenceItem]
    report: DiagnosisReport | None