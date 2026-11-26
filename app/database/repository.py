from psycopg.types.json import Jsonb

from app.database.connection import get_connection
from app.schemas.diagnosis import (
    DiagnosisResponse,
    DiagnosisHistoryItem
)


def save_diagnosis(response: DiagnosisResponse):
    """保存诊断记录。"""

    response_data = response.model_dump(
        mode="json",
        exclude={"id", "created_at"}
    )

    sql = """
    INSERT INTO diagnosis_records (
        question,
        service_name,
        response_data
    )
    VALUES (%s, %s, %s)
    RETURNING id, created_at
    """

    with get_connection() as conn:
        row = conn.execute(
            sql,
            (
                response.question,
                response.service_name,
                Jsonb(response_data)
            )
        ).fetchone()

    return row[0], row[1]


def list_diagnosis_records(limit: int = 20):
    """查询最近的诊断记录。"""

    sql = """
    SELECT id, question, service_name, created_at
    FROM diagnosis_records
    ORDER BY id DESC
    LIMIT %s
    """

    with get_connection() as conn:
        rows = conn.execute(sql, (limit,)).fetchall()

    return [
        DiagnosisHistoryItem(
            id=row[0],
            question=row[1],
            service_name=row[2],
            created_at=row[3]
        )
        for row in rows
    ]


def get_diagnosis_record(record_id: int):
    """查询指定诊断记录的完整数据。"""

    sql = """
    SELECT id, created_at, response_data
    FROM diagnosis_records
    WHERE id = %s
    """

    with get_connection() as conn:
        row = conn.execute(sql, (record_id,)).fetchone()

    if row is None:
        return None

    response_data = row[2]
    response_data["id"] = row[0]
    response_data["created_at"] = row[1]

    return DiagnosisResponse.model_validate(response_data)