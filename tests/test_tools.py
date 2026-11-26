import pytest

from app.tools.metrics import get_metrics
from app.tools.logs import search_logs
from app.tools.service import get_service_status

@pytest.mark.parametrize(
    "service_name",
    ["order-service", "payment-service", "postgresql"]
)
def test_get_metrics(service_name):
    result = get_metrics(service_name)

    assert result["service"] == service_name
    assert len(result["metrics"]) == 3


def test_order_cpu_metrics():
    result = get_metrics("order-service")

    cpu_values = [
        item["cpu_percent"]
        for item in result["metrics"]
    ]

    assert cpu_values == [91, 94, 96]


def test_search_error_logs():
    result = search_logs("payment-service", "ERROR")

    assert result["count"] == 1
    assert result["logs"][0]["level"] == "ERROR"


def test_search_all_logs():
    result = search_logs("order-service")

    assert result["count"] == 2


def test_search_no_matching_logs():
    result = search_logs("order-service", "INFO")

    assert result["count"] == 0
    assert result["logs"] == []


def test_invalid_log_level():
    result = search_logs("order-service", "INVALID")

    assert result["error"] == "Invalid log level"


def test_get_service_status():
    result = get_service_status("payment-service")

    assert result["details"]["status"] == "degraded"
    assert result["details"]["replicas"] == 3
    assert result["details"]["ready_replicas"] == 2


@pytest.mark.parametrize(
    "tool_function",
    [get_metrics, search_logs, get_service_status]
)
def test_unknown_service(tool_function):
    result = tool_function("unknown-service")

    assert result["error"] == "Service not found"
    assert "order-service" in result["available_services"]


def test_input_normalization():
    result = search_logs(" PAYMENT-SERVICE ", "error")

    assert result["service"] == "payment-service"
    assert result["count"] == 1