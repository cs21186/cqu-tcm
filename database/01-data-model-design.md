# MySQL 数据模型设计说明

> 项目：基于知识图谱的中医药诊疗智能体
> 数据库：MySQL 8.0（业务属性库）
> 配套：Neo4j（图谱关系库）+ Milvus Lite（向量检索库）

---

## 一、三库分工体系

```
┌─────────────────────────────────────────────────────────────────┐
│                        MySQL（业务属性库）                        │
│                                                                  │
│  职责：结构化属性存储、用户管理、日志记录、方剂组成明细              │
│                                                                  │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────────┐   │
│  │ entities │ │ users    │ │ chat_    │ │ prescription_    │   │
│  │ 实体主表  │ │ 用户表   │ │ sessions │ │ compositions     │   │
│  │ (7类合一)│ │          │ │ 对话记录  │ │ 方剂-药材明细    │   │
│  └──────────┘ └──────────┘ └──────────┘ └──────────────────┘   │
│                                                                  │
│  特点：JSON 扩展列、外键约束、事务保证、JOIN 查询                  │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                        Neo4j（图谱关系库）                         │
│                                                                  │
│  职责：实体间语义关系网络存储、多跳推理、路径发现                   │
│                                                                  │
│  存储内容：                                                       │
│  - 7 种节点标签（Herb, Prescription, Symptom, Syndrome,          │
│    Effect, Contraindication, Literature）                         │
│  - 12+ 种关系类型（TREATS, CONTAINS, BELONGS_TO,                 │
│    HAS_EFFECT, PAIRS_WITH, CONFLICTS_WITH …）                     │
│                                                                  │
│  特点：高性能图遍历、Cypher 查询、与 MySQL entity_id 关联          │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                      Milvus Lite（向量检索库）                     │
│                                                                  │
│  职责：文本段落语义向量存储、相似度检索、RAG 知识注入              │
│                                                                  │
│  存储内容：                                                       │
│  - Collection: tcm_knowledge                                     │
│  - Fields: id, doc_id, entity_ids[], chunk_text, embedding,      │
│            metadata (JSON)                                        │
│  - Index: IVF_FLAT / HNSW, Metric: COSINE                        │
│                                                                  │
│  特点：语义模糊匹配、本地文件模式、零 Docker 依赖                   │
└─────────────────────────────────────────────────────────────────┘
```

### 三库协同流程

```
数据写入：
  Excel/JSON 导入
       │
       ├──→ MySQL: entities 表 (属性) + prescription_compositions (方剂组成)
       ├──→ Neo4j: 创建节点 + 关系 (TREATS / CONTAINS / BELONGS_TO ...)
       └──→ Milvus: 教材文本切片 → Embedding → 写入 Collection

数据查询：
  用户问题 "风寒感冒用什么方剂？"
       │
       ├──→ Neo4j: MATCH (s:Symptom)-[TREATS]-(p:Prescription) → 方剂列表
       ├──→ MySQL: SELECT * FROM entities WHERE id IN (...) → 方剂详细属性
       ├──→ MySQL: SELECT * FROM prescription_compositions → 方剂组成
       └──→ Milvus: search("风寒感冒 方剂 治疗") → 教材相关段落
```

---

## 二、ER 实体关系总览

```
users ──1:N──→ chat_sessions ──1:N──→ chat_messages
users ──1:N──→ medical_cases
users ──1:N──→ operation_logs

entities ──1:N──→ entity_aliases
entities ──1:N──→ entity_relations (as source)
entities ──1:N──→ entity_relations (as target)
entities(Prescription) ──1:N──→ prescription_compositions
entities(Herb) ──1:N──→ prescription_compositions

documents ──1:N──→ document_chunks
entities ──1:N──→ entity_document_links
documents ──1:N──→ entity_document_links

import_logs (独立日志表)
```

---

## 三、表设计原则

| 原则 | 说明 |
|------|------|
| **统一实体表** | 7 类基础资源（药材/方剂/症状/证候/功效/禁忌/文献）共用 `entities` 表，通过 `entity_type` 区分，类型特有属性存 JSON `properties` 列 |
| **软删除** | 所有业务表使用 `is_deleted` 标记逻辑删除，不物理删除数据 |
| **审计字段** | 所有表包含 `created_at`、`updated_at`，关键操作表增加 `created_by` |
| **JSON 扩展** | `properties` 列使用 MySQL JSON 类型，支持虚拟列索引 |
| **字符集** | 全部使用 `utf8mb4`，支持生僻汉字、Emoji |
| **命名规范** | 表名/字段名全小写下划线，索引 `idx_表名_字段`，唯一键 `uk_表名_字段` |

---

## 四、表清单

| 序号 | 表名 | 说明 | 分类 |
|------|------|------|------|
| 1 | `entities` | 统一实体主表（7 类基础资源） | 基础资源 |
| 2 | `entity_aliases` | 实体别名/同义词表 | 基础资源 |
| 3 | `entity_relations` | 实体关系快照表（MySQL 侧冗余，Neo4j 为主） | 基础资源 |
| 4 | `prescription_compositions` | 方剂-药材组成明细（结构化配比） | 关联数据 |
| 5 | `documents` | 文献资料/教材元数据 | 文献管理 |
| 6 | `document_chunks` | 文档切片记录（关联 Milvus） | 文献管理 |
| 7 | `entity_document_links` | 实体-文档引用关联 | 文献管理 |
| 8 | `users` | 系统用户账号 | 业务管理 |
| 9 | `medical_cases` | 教学病例记录 | 业务管理 |
| 10 | `chat_sessions` | 问答对话会话 | 业务管理 |
| 11 | `chat_messages` | 对话消息明细 | 业务管理 |
| 12 | `operation_logs` | 系统操作审计日志 | 业务管理 |
| 13 | `import_logs` | 数据批量导入日志 | 业务管理 |

---

## 五、索引设计策略

### 高频查询场景

```sql
-- 场景1：按名称搜索实体（前缀匹配 + 全匹配）
-- 索引：idx_entities_name, idx_entities_pinyin

-- 场景2：按类型筛选实体列表（后台管理表格）
-- 索引：idx_entities_type_status (entity_type, status)

-- 场景3：查询某方剂的组成药材
-- 索引：idx_pc_prescription (prescription_id)

-- 场景4：反向查某药材被哪些方剂使用
-- 索引：idx_pc_herb (herb_id)

-- 场景5：按时间范围查询对话记录
-- 索引：idx_cs_user_time (user_id, created_at)

-- 场景6：文档全文搜索辅助
-- 索引：FULLTEXT idx_ft_documents_title ON documents(title)
```

### 索引清单总览

| 表 | 索引名 | 字段 | 类型 |
|----|--------|------|------|
| entities | `uk_entities_name_type` | (name, entity_type) | UNIQUE |
| entities | `idx_entities_type_status` | (entity_type, status) | BTREE |
| entities | `idx_entities_pinyin` | pinyin | BTREE |
| entities | `idx_entities_is_deleted` | is_deleted | BTREE |
| entity_aliases | `idx_ea_entity` | entity_id | BTREE |
| entity_aliases | `idx_ea_alias` | alias | BTREE |
| entity_relations | `idx_er_source` | source_entity_id | BTREE |
| entity_relations | `idx_er_target` | target_entity_id | BTREE |
| entity_relations | `idx_er_type` | relation_type | BTREE |
| prescription_compositions | `idx_pc_prescription` | prescription_id | BTREE |
| prescription_compositions | `idx_pc_herb` | herb_id | BTREE |
| documents | `idx_doc_type` | doc_type | BTREE |
| document_chunks | `idx_dc_document` | document_id | BTREE |
| users | `uk_users_username` | username | UNIQUE |
| users | `uk_users_email` | email | UNIQUE |
| chat_sessions | `idx_cs_user_time` | (user_id, created_at) | BTREE |
| chat_messages | `idx_cm_session` | session_id | BTREE |
| operation_logs | `idx_ol_time` | created_at | BTREE |
| operation_logs | `idx_ol_user` | user_id | BTREE |
| import_logs | `idx_il_time` | created_at | BTREE |
