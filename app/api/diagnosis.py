from fastapi import APIRouter, HTTPException, Query
from langchain_core.messages import ToolMessage

from app.agent.graph import run_agent
from app.schemas.diagnosis import (
    DiagnosisRequest,
    DiagnosisResponse,
    DiagnosisHistoryItem
)
from app.database.repository import (
    save_diagnosis,
    list_diagnosis_records,
    get_diagnosis_record
)


router = APIRouter(tags=["Diagnosis"])


@router.post("/diagnose", response_model=DiagnosisResponse)
def diagnose(request: DiagnosisRequest):
    result = run_agent(request.question)

    messages = result["messages"]
    tools_called = []

    for message in messages:
        if isinstance(message, ToolMessage) and message.name:
            tools_called.append(message.name)

    knowledge_sources = list(dict.fromkeys(
        item["source"] for item in result["knowledge"]
    ))

    response = DiagnosisResponse(
        question=request.question,
        answer=str(messages[-1].text),
        tools_called=tools_called,
        service_name=result["service_name"],
        knowledge_sources=knowledge_sources,
        evidence=result["evidence"],
        report=result["report"]
    )

    # 仅保存已执行完整诊断的记录
    if response.report is not None and response.service_name:
        record_id, created_at = save_diagnosis(response)

        response.id = record_id
        response.created_at = created_at

    return response


@router.get("/diagnoses", response_model=list[DiagnosisHistoryItem])
def list_diagnoses(
    limit: int = Query(default=20, ge=1, le=100)
):
    return list_diagnosis_records(limit)


@router.get("/diagnoses/{record_id}", response_model=DiagnosisResponse)
def get_diagnosis(record_id: int):
    response = get_diagnosis_record(record_id)

    if response is None:
        raise HTTPException(
            status_code=404,
            detail="诊断记录不存在"
        )

    return response