# 中医药诊疗智能体

基于 FastAPI + LangGraph + Neo4j + Milvus 的中医药诊疗教学智能平台。

## 架构概览

```
用户请求 → FastAPI 路由 → Service 层 → Agent（LangGraph ReAct）/ RAG（LangChain LCEL）
                                              ↓                    ↓
                                    MySQL + Neo4j + Milvus    LLM（DeepSeek）
```

- **三层数据存储**：MySQL（实体/用户/会话） + Neo4j（知识图谱） + Milvus（向量检索）
- **双通道检索**：RAG 流式问答 + Agent 工具调用
- **LangGraph ReAct Agent**：自动记忆、工具调用、SSE 流式输出
- **本地 BGE Embedding**：无需外部 API 即可向量化

## 快速启动

### 1. 环境准备

```bash
cd agent_project
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
cp .env.prod .env
# 编辑 .env 填入实际的 API Key、数据库密码等
```

### 3. 启动服务

```bash
python main.py
# 或
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 4. 访问接口文档

- Swagger UI: http://localhost:8000/docs
- 健康检查: http://localhost:8000/api/health

## 技术栈

| 组件 | 技术 |
|------|------|
| Web 框架 | FastAPI + Uvicorn |
| Agent 编排 | LangGraph (create_react_agent + MemorySaver) |
| RAG 管线 | LangChain LCEL (HybridRetriever + AnswerGenerator) |
| LLM | DeepSeek Chat (兼容 OpenAI API) |
| Embedding | 本地 BGE-large-zh-v1.5 |
| 向量库 | Milvus Standalone |
| 图数据库 | Neo4j (py2neo) |
| 关系数据库 | MySQL 8.0 (SQLAlchemy) |
| 认证 | JWT (python-jose) |

## 项目结构

```
agent_project/
├── main.py                # 应用入口，lifespan 启动管理
├── config/                # 全局配置
│   ├── settings.py         # 环境变量配置类
│   ├── security.py         # JWT 鉴权
│   └── prompt_config.py    # RAG 提示词模板
├── common/                # 共享工具
│   ├── state.py            # 全局 AppState 单例
│   └── exceptions.py       # 全局异常处理
├── core/                  # 基础设施
│   ├── llm/                # LLM 客户端
│   │   └── llm_client.py   # Chat + Embedding（本地BGE/远程API）
│   ├── graph/              # 图数据库
│   │   └── neo4j.py        # Neo4j 连接管理
│   └── vector_store/       # 向量库
│       └── milvus_store.py # Milvus 向量存储
├── agents/                # 智能体
│   └── tcm_agent/          # 中医药诊疗 Agent
│       ├── engine.py        # LangGraph ReAct 引擎
│       ├── prompts.py       # 系统提示词
│       ├── schemas.py       # 请求/响应模型
│       └── tools/           # 8 个 LangChain 工具
│           ├── registry.py   # 工具注册中心
│           ├── entity.py     # 实体查询
│           ├── sql.py        # NL→SQL 统计
│           ├── case.py       # 教学病例搜索
│           ├── literature.py # 文献检索
│           ├── knowledge.py  # 追问/方剂解释/知识
│           └── knowledge_search.py  # 向量知识库搜索
├── service/               # 业务服务层
│   ├── base.py             # 通用 CRUD 基类
│   ├── rag_service.py      # RAG 编排（检索+生成）
│   ├── document_service.py # 文档解析入库
│   ├── retriever.py        # 混合检索器（向量+图谱）
│   ├── generator.py        # 答案生成器（流式）
│   ├── linker.py           # 实体链接器（Trie 匹配）
│   ├── entity_service.py   # 实体业务逻辑
│   ├── graph_service.py    # 图谱查询服务
│   ├── relation_service.py # 关系查询服务
│   ├── prescription_service.py  # 方剂组成管理
│   ├── chat_log_service.py # 会话/消息日志
│   └── chat_logger.py      # 底层日志写入
├── api/                   # FastAPI 路由
│   ├── response.py         # 统一返回体工具
│   └── router/
│       ├── __init__.py      # 路由汇总注册
│       ├── auth_router.py   # 注册/登录
│       ├── herb_router.py   # 药材 CRUD
│       ├── prescription_router.py  # 方剂 CRUD
│       ├── entity_router.py # 症状/证候/功效等
│       ├── graph_router.py  # 图谱查询
│       ├── relation_router.py  # 关系查询
│       ├── medical_case_router.py  # 教学病例
│       ├── chat_log_router.py  # 日志管理
│       ├── rag_router.py    # RAG 问答/文档入库
│       └── agent_router.py  # Agent 流式对话
├── db/                    # 数据层
│   ├── base.py             # ORM 基类
│   ├── session.py          # MySQL 连接管理
│   ├── repositories/       # 数据访问层
│   │   ├── mysql_repo.py    # MySQL 仓储
│   │   └── neo4j_repo.py   # Neo4j 仓储
│   └── models/             # ORM 模型
│       ├── user_model.py
│       ├── entity_model.py
│       ├── medical_case_model.py
│       ├── prescription_model.py
│       ├── graph_model.py
│       ├── document_model.py
│       └── chat_log_model.py
├── schemas/               # Pydantic 数据模型
│   ├── common.py
│   ├── entity.py
│   ├── prescription.py
│   ├── chat_log.py
│   └── rag.py
├── scripts/               # 运维脚本
├── tests/                 # 测试
├── deploy/                # 部署配置
├── storage/               # 本地存储
└── frontend/              # 管理前端
```
