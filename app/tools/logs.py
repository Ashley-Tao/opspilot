from app.tools.data_loader import load_json


def search_logs(
    service_name: str,
    level: str | None = None
) -> dict:
    """根据服务名称和可选日志级别查询日志。"""

    service_name = service_name.strip().lower()
    services = load_json("mock_service_status.json")

    if service_name not in services:
        return {
            "error": "Service not found",
            "available_services": list(services.keys())
        }

    if level is not None:
        level = level.strip().upper()

        if level not in ["DEBUG", "INFO", "WARN", "ERROR"]:
            return {"error": "Invalid log level"}

    logs = load_json("mock_logs.json")
    matched_logs = []

    for log in logs:
        if log["service"] != service_name:
            continue

        if level is not None and log["level"] != level:
            continue

        matched_logs.append(log)

    return {
        "service": service_name,
        "count": len(matched_logs),
        "logs": matched_logs
    }