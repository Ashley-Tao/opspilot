# OpsPilot 智能运维故障诊断 Agent

OpsPilot 是一个面向运维故障排查的智能诊断系统。
用户提交故障描述后，系统通过监控指标查询、日志查询、
运维知识检索和诊断结论验证，生成具有可追溯证据的结构化报告。

## 核心功能

- 智能故障服务识别
- LangGraph Agent 工作流编排
- 监控指标、日志和服务状态查询
- RAG 运维知识库检索
- 诊断结论验证和证据引用
- PostgreSQL 诊断记录持久化
- FastAPI REST API 和 Swagger 文档
- 异常处理、请求追踪和日志记录
- Docker Compose 容器化部署

## 技术架构

```mermaid
flowchart TD
    U[用户 / Swagger] --> API[FastAPI]
    API --> S[服务识别]
    S -->|未知服务| C[澄清问题]
    S -->|已知服务| R[RAG 检索]
    R --> L[DeepSeek LLM]
    L --> T[只读运维 Tools]
    T --> L
    L --> V[Verifier 结论验证]
    V --> REPORT[结构化报告]
    REPORT --> DB[(PostgreSQL)]
    REPORT --> API
    R --> CHROMA[(Chroma)]
```

## 技术栈

| 模块 | 技术 |
|---|---|
| 后端 | Python 3.12、FastAPI |
| Agent | LangChain、LangGraph |
| 大语言模型 | DeepSeek Flash |
| Embedding | BGE-small-zh-v1.5 |
| 向量数据库 | Chroma |
| 关系数据库 | PostgreSQL |
| 数据校验 | Pydantic |
| 测试 | Pytest |
| 部署 | Docker Compose |

## 支持的故障场景

- order-service：CPU 使用率过高
- payment-service：HTTP 500 错误
- postgresql：数据库连接数耗尽

## 本地开发

创建 Python 环境并安装依赖：

```bash
conda create -n opspilot python=3.12 pip -y
conda activate opspilot
python -m pip install -r requirements-dev.txt
```

首次配置时，将 `.env.example` 复制为 `.env`，
填写可用的 DeepSeek API Key 和数据库密码。

启动数据库：

```bash
docker compose up -d postgres
```

构建知识库并初始化数据库：

```bash
python -m app.rag.ingestion
python -m app.database.init_db
```

启动后端：

```bash
python -m uvicorn app.main:app --reload
```

访问 API 文档：

http://127.0.0.1:8000/docs

## Docker 部署

在 Python 环境中准备本地 Embedding 模型：

```bash
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('BAAI/bge-small-zh-v1.5', device='cpu').save_pretrained('models/bge-small-zh-v1.5')"
```

配置 `.env` 后，构建并启动完整系统：

```bash
docker compose up -d --build
```

查看容器状态：

```bash
docker compose ps
```

查看应用日志：

```bash
docker compose logs app --tail 30
```

## API 接口

| Method | Path | 说明 |
|---|---|---|
| GET | /health | 健康检查 |
| POST | /api/diagnose | 故障诊断 |
| GET | /api/diagnoses | 历史记录列表 |
| GET | /api/diagnoses/{record_id} | 诊断详情 |

## 测试

```bash
python -m pytest tests -q
```

当前自动化测试结果：45 passed。

## 评测结果

### RAG 检索评测

| 指标 | 结果 |
|---|---|
| 测试数量 | 15 |
| Hit@1 | 80.00% |
| Hit@3 | 93.33% |
| 平均检索耗时 | 23.3 ms |

### Agent 回归评测

| 指标 | 优化前 | 优化后 |
|---|---|---|
| 测试数量 | 12 | 12 |
| 服务识别准确率 | 91.67% | 100% |
| 整体通过率 | 91.67% | 100% |

优化后正常诊断样本平均执行耗时约 14.10 秒。

评测命令：

```bash
python -m evaluation.eval_rag
python -m evaluation.eval_agent
```

评测数据集和实际运行结果保存在 evaluation/ 目录。

## 项目结构

```text
opspilot/
├── app/
│   ├── agent/
│   ├── api/
│   ├── core/
│   ├── database/
│   ├── rag/
│   ├── schemas/
│   ├── tools/
│   └── main.py
├── data/
│   ├── knowledge/
│   └── mock_*.json
├── evaluation/
├── tests/
├── compose.yaml
├── Dockerfile
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## 项目说明

当前版本使用模拟运维数据，主要用于展示智能运维 Agent
的完整开发流程和工程能力。

Verifier 支持证据引用校验和模型辅助验证。
目前的评测集规模较小，结果仅代表所覆盖的测试场景。