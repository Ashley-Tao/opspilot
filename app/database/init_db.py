from app.database.connection import get_connection


CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS diagnosis_records (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    question TEXT NOT NULL,
    service_name TEXT NOT NULL,
    response_data JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def init_db():
    """初始化数据库表。"""

    with get_connection() as conn:
        conn.execute(CREATE_TABLE_SQL)

    print("数据库初始化成功")


if __name__ == "__main__":
    init_db()