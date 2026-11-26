from app.tools.data_loader import load_json


def get_service_status(service_name: str) -> dict:
    """根据服务名称查询运行状态。"""

    service_name = service_name.strip().lower()
    data = load_json("mock_service_status.json")

    if service_name not in data:
        return {
            "error": "Service not found",
            "available_services": list(data.keys())
        }

    return {
        "service": service_name,
        "details": data[service_name]
    }