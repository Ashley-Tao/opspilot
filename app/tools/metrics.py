from app.tools.data_loader import load_json

def get_metrics(service_name:str)->dict:
    """根据服务名称查询监控指标"""
    service_name=service_name.strip().lower()
    data=load_json("mock_metrics.json")
    
    if service_name not in data:
        return {
            "error":"Service not found",
            "available_services":list(data.keys())
        }
    
    return {
        "service":service_name,
        "metrics":data[service_name]
    }