-- ============================================================================
-- 项目：基于知识图谱的中医药诊疗智能体
-- 数据库：MySQL 8.0+
-- 说明：完整建表 SQL，包含所有业务表、索引、外键约束
-- 执行方式：mysql -u root -p < 02-create-tables.sql
-- ============================================================================

-- 创建数据库
CREATE DATABASE IF NOT EXISTS tcm_knowledge
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci
  COMMENT '中医药诊疗智能体 - 业务属性库';

USE tcm_knowledge;

-- ============================================================================
-- 1. 基础资源模块
-- ============================================================================

-- 1.1 统一实体主表（7 类基础资源）
CREATE TABLE entities (
    id              BIGINT          NOT NULL AUTO_INCREMENT  COMMENT '主键ID',
    entity_type     VARCHAR(32)     NOT NULL                 COMMENT '实体类型：herb/prescription/symptom/syndrome/effect/contraindication/literature',
    name            VARCHAR(128)    NOT NULL                 COMMENT '实体名称（中文正名）',
    pinyin          VARCHAR(256)    DEFAULT NULL             COMMENT '汉语拼音',
    latin_name      VARCHAR(256)    DEFAULT NULL             COMMENT '拉丁学名（药材专用）',
    alias_list      JSON            DEFAULT NULL             COMMENT '别名列表 JSON: ["别名1","别名2"]',
    description     TEXT            DEFAULT NULL             COMMENT '简要描述/概述',
    detail_text     MEDIUMTEXT      DEFAULT NULL             COMMENT '详细说明（长文本）',
    properties      JSON            DEFAULT NULL             COMMENT '类型特有属性 JSON，结构见下方注释',
    source          VARCHAR(256)    DEFAULT NULL             COMMENT '数据来源标注',
    status          VARCHAR(16)     NOT NULL DEFAULT 'draft' COMMENT '状态：draft/published/deprecated',
    sort_order      INT             NOT NULL DEFAULT 0       COMMENT '排序序号',
    is_deleted      TINYINT(1)      NOT NULL DEFAULT 0       COMMENT '逻辑删除标记：0-正常 1-已删除',
    created_by      BIGINT          DEFAULT NULL             COMMENT '创建人用户ID',
    created_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (id),
    UNIQUE KEY uk_entities_name_type (name, entity_type),
    INDEX idx_entities_type_status (entity_type, status),
    INDEX idx_entities_pinyin (pinyin),
    INDEX idx_entities_is_deleted (is_deleted),
    INDEX idx_entities_sort (entity_type, sort_order)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='统一实体主表（药材/方剂/症状/证候/功效/禁忌/文献）';

/*
 * properties JSON 结构说明（按 entity_type 区分）：
 *
 * 【herb - 药材】
 * {
 *   "nature": "温",                    // 四气：寒/热/温/凉/平
 *   "taste": ["辛","苦"],              // 五味：酸/苦/甘/辛/咸/淡/涩
 *   "meridian_tropism": ["肺","膀胱"], // 归经
 *   "toxicity": "有小毒",              // 毒性：无毒/有小毒/有毒/有大毒
 *   "dosage_min": 3.0,                 // 最小用量(克)
 *   "dosage_max": 9.0,                 // 最大用量(克)
 *   "dosage_unit": "g",               // 用量单位
 *   "processing_method": "蜜炙",       // 炮制方法
 *   "origin": "四川",                  // 产地
 *   "plant_part": "根茎"               // 药用部位
 * }
 *
 * 【prescription - 方剂】
 * {
 *   "source_text": "伤寒论",           // 出处典籍
 *   "author": "张仲景",                // 创立者
 *   "dosage_form": "汤剂",             // 剂型：汤剂/丸剂/散剂/膏剂/丹剂/酒剂
 *   "usage_method": "水煎服，日一剂",   // 用法
 *   "precautions": "表虚自汗者慎用",   // 注意事项
 *   "category": "解表剂",              // 方剂分类
 *   "sub_category": "辛温解表"         // 方剂亚类
 * }
 *
 * 【symptom - 症状】
 * {
 *   "location": "头部",                // 症状部位
 *   "nature": "疼痛",                  // 症状性质
 *   "severity": "中",                  // 程度：轻/中/重
 *   "onset": "急性",                   // 起病：急性/慢性
 *   "aggravating_factors": ["受凉加重"],
 *   "relieving_factors": ["休息缓解"]
 * }
 *
 * 【syndrome - 证候】
 * {
 *   "code": "B02.001",                 // 证候编码
 *   "pathogenesis": "风寒束表，肺气失宣", // 病机
 *   "disease_location": "肺卫",        // 病位
 *   "disease_nature": "风寒",          // 病性
 *   "tongue": "舌淡红，苔薄白",        // 舌象
 *   "pulse": "脉浮紧"                  // 脉象
 * }
 *
 * 【effect - 功效】
 * {
 *   "category": "清热药",              // 功效分类
 *   "sub_category": "清热泻火",        // 功效亚类
 *   "mechanism": "清泻肺经实热"         // 作用机理
 * }
 *
 * 【contraindication - 禁忌】
 * {
 *   "category": "配伍禁忌",            // 禁忌分类：配伍禁忌/妊娠禁忌/饮食禁忌/证候禁忌
 *   "target_population": "孕妇",       // 禁忌人群
 *   "severity": "禁用",                // 严格程度：禁用/慎用/忌用
 *   "reason": "药性峻猛，易伤胎气"     // 禁忌原因
 * }
 *
 * 【literature - 文献】
 * {
 *   "title": "伤寒杂病论",             // 文献标题
 *   "author": "张仲景",                // 作者
 *   "publish_year": 200,               // 成书年份
 *   "dynasty": "东汉",                 // 朝代
 *   "isbn": null,                      // ISBN号
 *   "publisher": null,                 // 出版社
 *   "doi": null,                       // DOI
 *   "url": null,                       // 在线链接
 *   "literature_type": "经典医籍"      // 文献类型：经典医籍/现代教材/学术论文/药典/医案
 * }
 */


-- 1.2 实体别名表（同义词映射）
CREATE TABLE entity_aliases (
    id              BIGINT          NOT NULL AUTO_INCREMENT  COMMENT '主键ID',
    entity_id       BIGINT          NOT NULL                 COMMENT '关联实体ID',
    alias           VARCHAR(128)    NOT NULL                 COMMENT '别名/同义词',
    alias_type      VARCHAR(32)     NOT NULL DEFAULT 'common' COMMENT '别名类型：common-俗称/latin-拉丁名/english-英文/abbreviation-缩写/archaic-古称',
    is_primary      TINYINT(1)      NOT NULL DEFAULT 0       COMMENT '是否首选别名',
    is_deleted      TINYINT(1)      NOT NULL DEFAULT 0       COMMENT '逻辑删除标记',
    created_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (id),
    INDEX idx_ea_entity (entity_id),
    INDEX idx_ea_alias (alias),
    INDEX idx_ea_type (alias_type),
    CONSTRAINT fk_ea_entity FOREIGN KEY (entity_id) REFERENCES entities(id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='实体别名/同义词表';


-- 1.3 实体关系快照表（MySQL 侧冗余，供非图查询场景使用；Neo4j 为关系主存储）
CREATE TABLE entity_relations (
    id                  BIGINT          NOT NULL AUTO_INCREMENT  COMMENT '主键ID',
    source_entity_id    BIGINT          NOT NULL                 COMMENT '源实体ID',
    target_entity_id    BIGINT          NOT NULL                 COMMENT '目标实体ID',
    relation_type       VARCHAR(64)     NOT NULL                 COMMENT '关系类型：TREATS/CONTAINS/BELONGS_TO/HAS_EFFECT/CONTRAINDICATED_FOR/PAIRS_WITH/CONFLICTS_WITH/INDICATES/ACCOMPANIES/REFERENCES/COMPOSED_OF',
    relation_label      VARCHAR(128)    DEFAULT NULL             COMMENT '关系中文标签',
    weight              DECIMAL(5,2)    NOT NULL DEFAULT 1.00    COMMENT '关系权重（0-10）',
    evidence_level      VARCHAR(32)     DEFAULT NULL             COMMENT '证据等级：classic-经典记载/clinical-临床验证/empirical-经验总结/modern-现代研究',
    source_literature_id BIGINT         DEFAULT NULL             COMMENT '出处文献ID（关联entities中type=literature的记录）',
    relation_attrs      JSON            DEFAULT NULL             COMMENT '关系附加属性 JSON',
    is_deleted          TINYINT(1)      NOT NULL DEFAULT 0       COMMENT '逻辑删除标记',
    created_by          BIGINT          DEFAULT NULL             COMMENT '创建人用户ID',
    created_at          DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at          DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (id),
    INDEX idx_er_source (source_entity_id),
    INDEX idx_er_target (target_entity_id),
    INDEX idx_er_type (relation_type),
    INDEX idx_er_source_type (source_entity_id, relation_type),
    INDEX idx_er_target_type (target_entity_id, relation_type),
    UNIQUE KEY uk_er_triple (source_entity_id, target_entity_id, relation_type),
    CONSTRAINT fk_er_source FOREIGN KEY (source_entity_id) REFERENCES entities(id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_er_target FOREIGN KEY (target_entity_id) REFERENCES entities(id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='实体关系快照表（MySQL冗余，Neo4j为主存储）';


-- ============================================================================
-- 2. 方剂组成明细模块
-- ============================================================================

-- 2.1 方剂-药材组成表（结构化存储配比）
CREATE TABLE prescription_compositions (
    id                  BIGINT          NOT NULL AUTO_INCREMENT  COMMENT '主键ID',
    prescription_id     BIGINT          NOT NULL                 COMMENT '方剂实体ID（entity_type=prescription）',
    herb_id             BIGINT          NOT NULL                 COMMENT '药材实体ID（entity_type=herb）',
    dosage              DECIMAL(8,2)    NOT NULL                 COMMENT '用量数值',
    dosage_unit         VARCHAR(16)     NOT NULL DEFAULT 'g'     COMMENT '用量单位：g-克/liang-两/qian-钱/ge-个/mei-枚/pian-片',
    role                VARCHAR(16)     NOT NULL DEFAULT '佐'    COMMENT '配伍角色：君/臣/佐/使/辅',
    preparation          VARCHAR(128)    DEFAULT NULL             COMMENT '特殊炮制要求：先煎/后下/包煎/烊化/冲服',
    is_optional         TINYINT(1)      NOT NULL DEFAULT 0       COMMENT '是否可加减味（随证加减）',
    alternative_herbs   JSON            DEFAULT NULL             COMMENT '替代药材选项 JSON: [{"herb_id":1,"dosage":9.0}]',
    sort_order          INT             NOT NULL DEFAULT 0       COMMENT '在方剂中的排列顺序',
    notes               VARCHAR(512)    DEFAULT NULL             COMMENT '备注说明',
    is_deleted          TINYINT(1)      NOT NULL DEFAULT 0       COMMENT '逻辑删除标记',
    created_at          DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at          DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (id),
    INDEX idx_pc_prescription (prescription_id),
    INDEX idx_pc_herb (herb_id),
    INDEX idx_pc_role (prescription_id, role),
    UNIQUE KEY uk_pc_herb_in_prescription (prescription_id, herb_id),
    CONSTRAINT fk_pc_prescription FOREIGN KEY (prescription_id) REFERENCES entities(id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_pc_herb FOREIGN KEY (herb_id) REFERENCES entities(id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='方剂-药材组成明细表';


-- ============================================================================
-- 3. 文献/文档管理模块
-- ============================================================================

-- 3.1 文档元数据表
CREATE TABLE documents (
    id              BIGINT          NOT NULL AUTO_INCREMENT  COMMENT '主键ID',
    title           VARCHAR(256)    NOT NULL                 COMMENT '文档标题',
    doc_type        VARCHAR(32)     NOT NULL                 COMMENT '文档类型：textbook-教材/pharmacopoeia-药典/paper-论文/medical_case-医案/classic-古籍/guideline-指南',
    author          VARCHAR(128)    DEFAULT NULL             COMMENT '作者/主编',
    publisher       VARCHAR(128)    DEFAULT NULL             COMMENT '出版社/来源',
    publish_year    INT             DEFAULT NULL             COMMENT '出版年份',
    isbn            VARCHAR(32)     DEFAULT NULL             COMMENT 'ISBN号',
    file_path       VARCHAR(512)    DEFAULT NULL             COMMENT '源文件存储路径',
    file_type       VARCHAR(16)     DEFAULT NULL             COMMENT '文件格式：pdf/txt/docx/markdown',
    file_size       BIGINT          DEFAULT NULL             COMMENT '文件大小（字节）',
    total_chunks    INT             NOT NULL DEFAULT 0       COMMENT '总切片数',
    cover_url       VARCHAR(512)    DEFAULT NULL             COMMENT '封面图片URL',
    tags            JSON            DEFAULT NULL             COMMENT '标签 JSON: ["伤寒","经方","解表"]',
    status          VARCHAR(16)     NOT NULL DEFAULT 'draft' COMMENT '状态：draft/processing/completed/error',
    is_deleted      TINYINT(1)      NOT NULL DEFAULT 0       COMMENT '逻辑删除标记',
    created_by      BIGINT          DEFAULT NULL             COMMENT '上传人用户ID',
    created_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (id),
    INDEX idx_doc_type (doc_type),
    INDEX idx_doc_status (status),
    INDEX idx_doc_title (title),
    FULLTEXT INDEX ft_doc_title_desc (title)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='文档/文献元数据表';


-- 3.2 文档切片表（每个切片对应 Milvus 中的一条向量记录）
CREATE TABLE document_chunks (
    id              BIGINT          NOT NULL AUTO_INCREMENT  COMMENT '主键ID',
    document_id     BIGINT          NOT NULL                 COMMENT '关联文档ID',
    chunk_index     INT             NOT NULL                 COMMENT '切片序号（从0开始）',
    chunk_text      MEDIUMTEXT      NOT NULL                 COMMENT '切片文本内容',
    char_count      INT             NOT NULL DEFAULT 0       COMMENT '字符数',
    entity_ids      JSON            DEFAULT NULL             COMMENT '关联的实体ID列表 JSON: [1,5,23]',
    milvus_id       BIGINT          DEFAULT NULL             COMMENT 'Milvus 中对应的向量记录ID',
    embedding_model VARCHAR(64)     DEFAULT NULL             COMMENT 'Embedding 模型名称',
    page_start      INT             DEFAULT NULL             COMMENT '原文起始页码',
    page_end        INT             DEFAULT NULL             COMMENT '原文结束页码',
    chapter         VARCHAR(256)    DEFAULT NULL             COMMENT '所属章节',
    is_deleted      TINYINT(1)      NOT NULL DEFAULT 0       COMMENT '逻辑删除标记',
    created_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (id),
    INDEX idx_dc_document (document_id),
    INDEX idx_dc_milvus (milvus_id),
    INDEX idx_dc_doc_chunk (document_id, chunk_index),
    FULLTEXT INDEX ft_dc_text (chunk_text),
    CONSTRAINT fk_dc_document FOREIGN KEY (document_id) REFERENCES documents(id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='文档切片表（关联Milvus向量记录）';


-- 3.3 实体-文档关联表（多对多：某实体在哪些文献中被引用）
CREATE TABLE entity_document_links (
    id              BIGINT          NOT NULL AUTO_INCREMENT  COMMENT '主键ID',
    entity_id       BIGINT          NOT NULL                 COMMENT '实体ID',
    document_id     BIGINT          NOT NULL                 COMMENT '文档ID',
    chunk_id        BIGINT          DEFAULT NULL             COMMENT '具体切片ID（精确到段落）',
    relevance_score DECIMAL(5,4)    DEFAULT NULL             COMMENT '关联度评分（0-1）',
    citation_context TEXT           DEFAULT NULL             COMMENT '引用上下文原文',
    is_deleted      TINYINT(1)      NOT NULL DEFAULT 0       COMMENT '逻辑删除标记',
    created_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (id),
    INDEX idx_edl_entity (entity_id),
    INDEX idx_edl_document (document_id),
    UNIQUE KEY uk_edl_entity_doc_chunk (entity_id, document_id, chunk_id),
    CONSTRAINT fk_edl_entity FOREIGN KEY (entity_id) REFERENCES entities(id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_edl_document FOREIGN KEY (document_id) REFERENCES documents(id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='实体-文档引用关联表';


-- ============================================================================
-- 4. 用户与权限模块
-- ============================================================================

-- 4.1 用户账号表
CREATE TABLE users (
    id              BIGINT          NOT NULL AUTO_INCREMENT  COMMENT '主键ID',
    username        VARCHAR(64)     NOT NULL                 COMMENT '用户名（登录用）',
    password_hash   VARCHAR(256)    NOT NULL                 COMMENT '密码哈希（bcrypt）',
    email           VARCHAR(128)    DEFAULT NULL             COMMENT '电子邮箱',
    phone           VARCHAR(20)     DEFAULT NULL             COMMENT '手机号',
    real_name       VARCHAR(64)     DEFAULT NULL             COMMENT '真实姓名',
    avatar_url      VARCHAR(512)    DEFAULT NULL             COMMENT '头像URL',
    role            VARCHAR(32)     NOT NULL DEFAULT 'student' COMMENT '角色：admin/teacher/student/editor',
    department      VARCHAR(128)    DEFAULT NULL             COMMENT '院系/科室',
    status          VARCHAR(16)     NOT NULL DEFAULT 'active' COMMENT '状态：active/disabled/banned',
    last_login_at   DATETIME        DEFAULT NULL             COMMENT '最后登录时间',
    last_login_ip   VARCHAR(64)     DEFAULT NULL             COMMENT '最后登录IP',
    is_deleted      TINYINT(1)      NOT NULL DEFAULT 0       COMMENT '逻辑删除标记',
    created_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (id),
    UNIQUE KEY uk_users_username (username),
    UNIQUE KEY uk_users_email (email),
    INDEX idx_users_role (role),
    INDEX idx_users_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='系统用户表';


-- ============================================================================
-- 5. 教学与问答模块
-- ============================================================================

-- 5.1 教学病例表
CREATE TABLE medical_cases (
    id                  BIGINT          NOT NULL AUTO_INCREMENT  COMMENT '主键ID',
    title               VARCHAR(256)    NOT NULL                 COMMENT '病例标题',
    chief_complaint     TEXT            DEFAULT NULL             COMMENT '主诉',
    present_illness     TEXT            DEFAULT NULL             COMMENT '现病史',
    past_history        TEXT            DEFAULT NULL             COMMENT '既往史',
    physical_exam       TEXT            DEFAULT NULL             COMMENT '体格检查',
    tongue_pulse        VARCHAR(512)    DEFAULT NULL             COMMENT '舌脉象',
    auxiliary_exam      TEXT            DEFAULT NULL             COMMENT '辅助检查结果',
    syndrome_diagnosis  VARCHAR(256)    DEFAULT NULL             COMMENT '证候诊断',
    disease_diagnosis   VARCHAR(256)    DEFAULT NULL             COMMENT '疾病诊断',
    treatment_principle VARCHAR(512)    DEFAULT NULL             COMMENT '治则治法',
    prescription_id     BIGINT          DEFAULT NULL             COMMENT '选用方剂ID',
    prescription_custom TEXT            DEFAULT NULL             COMMENT '自拟方剂内容',
    herbs_detail        JSON            DEFAULT NULL             COMMENT '具体用药明细 JSON',
    follow_up           TEXT            DEFAULT NULL             COMMENT '复诊记录',
    case_discussion     TEXT            DEFAULT NULL             COMMENT '按语/讨论',
    tags                JSON            DEFAULT NULL             COMMENT '标签 JSON: ["伤寒","太阳病","麻黄汤证"]',
    difficulty          VARCHAR(16)     DEFAULT 'medium'         COMMENT '难度：beginner/intermediate/advanced',
    is_published        TINYINT(1)      NOT NULL DEFAULT 0       COMMENT '是否公开发布',
    view_count          INT             NOT NULL DEFAULT 0       COMMENT '浏览次数',
    is_deleted          TINYINT(1)      NOT NULL DEFAULT 0       COMMENT '逻辑删除标记',
    created_by          BIGINT          DEFAULT NULL             COMMENT '创建人用户ID',
    created_at          DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at          DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (id),
    INDEX idx_mc_prescription (prescription_id),
    INDEX idx_mc_published (is_published),
    INDEX idx_mc_difficulty (difficulty),
    INDEX idx_mc_creator (created_by),
    INDEX idx_mc_created (created_at),
    FULLTEXT INDEX ft_mc_content (title, chief_complaint, present_illness, case_discussion),
    CONSTRAINT fk_mc_prescription FOREIGN KEY (prescription_id) REFERENCES entities(id)
        ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_mc_creator FOREIGN KEY (created_by) REFERENCES users(id)
        ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='教学病例表';


-- 5.2 对话会话表
CREATE TABLE chat_sessions (
    id              BIGINT          NOT NULL AUTO_INCREMENT  COMMENT '主键ID',
    user_id         BIGINT          DEFAULT NULL             COMMENT '用户ID（匿名用户为NULL）',
    session_title   VARCHAR(256)    DEFAULT NULL             COMMENT '会话标题（自动生成或用户编辑）',
    session_type    VARCHAR(32)     NOT NULL DEFAULT 'qa'    COMMENT '会话类型：qa-问答/diagnosis-辨证/case_study-病例分析/study-学习模式',
    message_count   INT             NOT NULL DEFAULT 0       COMMENT '消息总数',
    total_tokens    BIGINT          NOT NULL DEFAULT 0       COMMENT '消耗 Token 总数',
    model_name      VARCHAR(64)     DEFAULT NULL             COMMENT '使用的 LLM 模型名称',
    status          VARCHAR(16)     NOT NULL DEFAULT 'active' COMMENT '状态：active/archived/error',
    context_snapshot JSON           DEFAULT NULL             COMMENT '会话上下文快照（用于恢复）',
    is_deleted      TINYINT(1)      NOT NULL DEFAULT 0       COMMENT '逻辑删除标记',
    created_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (id),
    INDEX idx_cs_user_time (user_id, created_at),
    INDEX idx_cs_type (session_type),
    INDEX idx_cs_status (status),
    INDEX idx_cs_created (created_at),
    CONSTRAINT fk_cs_user FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='对话会话表';


-- 5.3 对话消息明细表
CREATE TABLE chat_messages (
    id              BIGINT          NOT NULL AUTO_INCREMENT  COMMENT '主键ID',
    session_id      BIGINT          NOT NULL                 COMMENT '所属会话ID',
    role            VARCHAR(16)     NOT NULL                 COMMENT '消息角色：user/assistant/system/tool',
    content         MEDIUMTEXT      NOT NULL                 COMMENT '消息内容（用户输入或AI回复）',
    content_type    VARCHAR(16)     NOT NULL DEFAULT 'text'  COMMENT '内容类型：text/markdown/tool_call/tool_result',
    tool_calls      JSON            DEFAULT NULL             COMMENT '工具调用记录 JSON',
    citations       JSON            DEFAULT NULL             COMMENT '引用来源 JSON: [{"doc_id":1,"chunk_id":3,"text":"..."}]',
    followup_hints  JSON            DEFAULT NULL             COMMENT '追问建议 JSON: ["还想了解配伍？","查看禁忌？"]',
    tokens_used     INT             DEFAULT NULL             COMMENT '本条消息消耗 Token 数',
    latency_ms      INT             DEFAULT NULL             COMMENT '响应延迟（毫秒）',
    feedback        VARCHAR(16)     DEFAULT NULL             COMMENT '用户反馈：like/dislike/null',
    is_deleted      TINYINT(1)      NOT NULL DEFAULT 0       COMMENT '逻辑删除标记',
    created_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    PRIMARY KEY (id),
    INDEX idx_cm_session (session_id),
    INDEX idx_cm_role (role),
    INDEX idx_cm_created (created_at),
    CONSTRAINT fk_cm_session FOREIGN KEY (session_id) REFERENCES chat_sessions(id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='对话消息明细表';


-- ============================================================================
-- 6. 系统日志模块
-- ============================================================================

-- 6.1 系统操作日志表
CREATE TABLE operation_logs (
    id              BIGINT          NOT NULL AUTO_INCREMENT  COMMENT '主键ID',
    user_id         BIGINT          DEFAULT NULL             COMMENT '操作用户ID',
    username        VARCHAR(64)     DEFAULT NULL             COMMENT '用户名快照',
    operation       VARCHAR(64)     NOT NULL                 COMMENT '操作类型：create/update/delete/import/export/login/logout/query',
    target_type     VARCHAR(64)     DEFAULT NULL             COMMENT '操作目标类型：entity/relation/document/user/chat',
    target_id       BIGINT          DEFAULT NULL             COMMENT '操作目标ID',
    target_name     VARCHAR(256)    DEFAULT NULL             COMMENT '操作目标名称快照',
    detail          JSON            DEFAULT NULL             COMMENT '操作详情 JSON',
    ip_address      VARCHAR(64)     DEFAULT NULL             COMMENT '操作IP地址',
    user_agent      VARCHAR(512)    DEFAULT NULL             COMMENT '浏览器User-Agent',
    duration_ms     INT             DEFAULT NULL             COMMENT '操作耗时（毫秒）',
    status          VARCHAR(16)     NOT NULL DEFAULT 'success' COMMENT '操作结果：success/failure/error',
    error_message   TEXT            DEFAULT NULL             COMMENT '错误信息',
    created_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    PRIMARY KEY (id),
    INDEX idx_ol_time (created_at),
    INDEX idx_ol_user (user_id),
    INDEX idx_ol_operation (operation),
    INDEX idx_ol_target (target_type, target_id),
    INDEX idx_ol_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='系统操作审计日志表'
/*!50500 PARTITION BY RANGE (TO_DAYS(created_at))
(
    PARTITION p2025q1 VALUES LESS THAN (TO_DAYS('2025-04-01')),
    PARTITION p2025q2 VALUES LESS THAN (TO_DAYS('2025-07-01')),
    PARTITION p2025q3 VALUES LESS THAN (TO_DAYS('2025-10-01')),
    PARTITION p2025q4 VALUES LESS THAN (TO_DAYS('2026-01-01')),
    PARTITION p2026q1 VALUES LESS THAN (TO_DAYS('2026-04-01')),
    PARTITION p2026q2 VALUES LESS THAN (TO_DAYS('2026-07-01')),
    PARTITION p_future VALUES LESS THAN MAXVALUE
) */;


-- 6.2 数据导入日志表
CREATE TABLE import_logs (
    id                  BIGINT          NOT NULL AUTO_INCREMENT  COMMENT '主键ID',
    import_type         VARCHAR(32)     NOT NULL                 COMMENT '导入类型：entity_batch/relation_batch/document_batch',
    file_name           VARCHAR(256)    NOT NULL                 COMMENT '导入文件名',
    file_size           BIGINT          DEFAULT NULL             COMMENT '文件大小（字节）',
    total_rows          INT             NOT NULL DEFAULT 0       COMMENT '总行数/记录数',
    success_count       INT             NOT NULL DEFAULT 0       COMMENT '成功导入数量',
    fail_count          INT             NOT NULL DEFAULT 0       COMMENT '失败数量',
    skip_count          INT             NOT NULL DEFAULT 0       COMMENT '跳过数量（重复数据）',
    error_details       JSON            DEFAULT NULL             COMMENT '错误详情 JSON: [{"row":5,"error":"名称重复"}]',
    status              VARCHAR(16)     NOT NULL DEFAULT 'processing' COMMENT '状态：processing/completed/partial/failed',
    started_at          DATETIME        DEFAULT NULL             COMMENT '开始时间',
    finished_at         DATETIME        DEFAULT NULL             COMMENT '完成时间',
    is_deleted          TINYINT(1)      NOT NULL DEFAULT 0       COMMENT '逻辑删除标记',
    created_by          BIGINT          DEFAULT NULL             COMMENT '导入人用户ID',
    created_at          DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at          DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (id),
    INDEX idx_il_time (created_at),
    INDEX idx_il_type (import_type),
    INDEX idx_il_status (status),
    INDEX idx_il_creator (created_by),
    CONSTRAINT fk_il_creator FOREIGN KEY (created_by) REFERENCES users(id)
        ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='数据批量导入日志表';


-- ============================================================================
-- 7. 触发器（自动维护计数）
-- ============================================================================

DELIMITER //

-- 更新 chat_sessions 的 message_count
CREATE TRIGGER trg_chat_messages_insert
    AFTER INSERT ON chat_messages
    FOR EACH ROW
BEGIN
    UPDATE chat_sessions
    SET message_count = message_count + 1,
        total_tokens = total_tokens + COALESCE(NEW.tokens_used, 0)
    WHERE id = NEW.session_id;
END//

-- 更新 documents 的 total_chunks
CREATE TRIGGER trg_document_chunks_insert
    AFTER INSERT ON document_chunks
    FOR EACH ROW
BEGIN
    UPDATE documents
    SET total_chunks = total_chunks + 1
    WHERE id = NEW.document_id;
END//

CREATE TRIGGER trg_document_chunks_delete
    AFTER UPDATE ON document_chunks
    FOR EACH ROW
BEGIN
    IF NEW.is_deleted = 1 AND OLD.is_deleted = 0 THEN
        UPDATE documents
        SET total_chunks = total_chunks - 1
        WHERE id = NEW.document_id;
    END IF;
END//

DELIMITER ;


-- ============================================================================
-- 8. 视图（常用查询视图）
-- ============================================================================

-- 实体完整信息视图（含别名列表）
CREATE VIEW v_entities_full AS
SELECT
    e.id,
    e.entity_type,
    e.name,
    e.pinyin,
    e.latin_name,
    e.description,
    e.properties,
    e.source,
    e.status,
    e.sort_order,
    e.created_at,
    e.updated_at,
    GROUP_CONCAT(DISTINCT ea.alias ORDER BY ea.is_primary DESC SEPARATOR '；') AS aliases_str,
    COUNT(DISTINCT er_src.id) AS relation_count_out,
    COUNT(DISTINCT er_tgt.id) AS relation_count_in
FROM entities e
LEFT JOIN entity_aliases ea ON e.id = ea.entity_id AND ea.is_deleted = 0
LEFT JOIN entity_relations er_src ON e.id = er_src.source_entity_id AND er_src.is_deleted = 0
LEFT JOIN entity_relations er_tgt ON e.id = er_tgt.target_entity_id AND er_tgt.is_deleted = 0
WHERE e.is_deleted = 0
GROUP BY e.id;

-- 方剂完整组成视图
CREATE VIEW v_prescription_full AS
SELECT
    pc.id AS composition_id,
    p.id AS prescription_id,
    p.name AS prescription_name,
    h.id AS herb_id,
    h.name AS herb_name,
    pc.dosage,
    pc.dosage_unit,
    pc.role,
    pc.preparation,
    pc.is_optional,
    pc.sort_order,
    JSON_EXTRACT(h.properties, '$.nature') AS herb_nature,
    JSON_EXTRACT(h.properties, '$.taste') AS herb_taste,
    JSON_EXTRACT(h.properties, '$.meridian_tropism') AS herb_meridian
FROM prescription_compositions pc
JOIN entities p ON pc.prescription_id = p.id AND p.entity_type = 'prescription' AND p.is_deleted = 0
JOIN entities h ON pc.herb_id = h.id AND h.entity_type = 'herb' AND h.is_deleted = 0
WHERE pc.is_deleted = 0
ORDER BY pc.prescription_id, pc.sort_order;
