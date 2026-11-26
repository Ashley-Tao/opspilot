import json
from pathlib import Path

DATA_DIR=Path(__file__).resolve().parents[2] / "data"

def load_json(filename: str):
    """读取data目录下的json文件"""
    file_path=DATA_DIR/filename
    
    with file_path.open('r',encoding="utf-8") as file:
        return json.load(file)