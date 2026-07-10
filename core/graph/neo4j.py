"""
Neo4j 连接管理器

使用 py2neo 连接 Neo4j 社区版，提供单例 Graph 对象和连接池管理。
"""

from py2neo import Graph, ConnectionProfile
from py2neo.client import Connector
import logging

logger = logging.getLogger(__name__)


class Neo4jManager:
    """
    Neo4j 连接管理器（单例模式）

    用法：
        from core.graph.neo4j import neo4j_manager
        graph = neo4j_manager.graph
    """

    _instance = None
    _graph: Graph = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def init(self, uri: str, username: str, password: str, database: str = "neo4j"):
        """
        初始化 Neo4j 连接。

        Args:
            uri: Neo4j Bolt URI，如 "bolt://localhost:7687"
            username: 用户名
            password: 密码
            database: 数据库名称，默认为 "neo4j"
        """
        if self._graph is not None:
            return

        try:
            self._graph = Graph(
                uri=uri,
                auth=(username, password),
                name=database
            )
            # 测试连接
            self._graph.run("RETURN 1 AS test").data()
            logger.info(f" Neo4j 连接成功: {uri}/{database}")
        except Exception as e:
            logger.error(f" Neo4j 连接失败: {e}")
            raise

    @property
    def graph(self) -> Graph:
        """获取 Graph 对象，未初始化时抛出异常"""
        if self._graph is None:
            raise RuntimeError(
                "Neo4j 未初始化。请在应用启动时调用 neo4j_manager.init(uri, user, password)"
            )
        return self._graph

    def check_connection(self) -> bool:
        """检查连接是否正常"""
        try:
            self._graph.run("RETURN 1").data()
            return True
        except Exception:
            return False

    def close(self):
        """关闭连接（py2neo 会自动管理连接池，一般无需手动关闭）"""
        self._graph = None
        self._instance = None
        logger.info("Neo4j 连接已关闭")


# 全局单例
neo4j_manager = Neo4jManager()


# 节点标签 → MySQL entity_type 映射

LABEL_ENTITY_TYPE_MAP = {
    "Herb":              "herb",
    "Prescription":      "prescription",
    "Symptom":           "symptom",
    "Syndrome":          "syndrome",
    "Effect":            "effect",
    "Contraindication":  "contraindication",
    "Literature":        "literature",
}

# 反向映射
ENTITY_TYPE_LABEL_MAP = {v: k for k, v in LABEL_ENTITY_TYPE_MAP.items()}


# 关系类型常量

class RelationType:
    """关系类型枚举"""
    TREATS               = "TREATS"                # 治疗（方剂→症状/证候，药材→症状）
    CONTAINS             = "CONTAINS"              # 包含（方剂→药材）
    BELONGS_TO           = "BELONGS_TO"            # 归属（药材/方剂/症状→证候）
    HAS_EFFECT           = "HAS_EFFECT"            # 具有功效（药材→功效）
    CONTRAINDICATED_FOR  = "CONTRAINDICATED_FOR"   # 禁忌（药材→禁忌）
    PAIRS_WITH           = "PAIRS_WITH"            # 配伍（药材→药材）
    CONFLICTS_WITH       = "CONFLICTS_WITH"        # 相反（药材→药材）
    INDICATES            = "INDICATES"             # 指示（症状→证候）
    ACCOMPANIES          = "ACCOMPANIES"           # 伴随（症状→症状）
    REFERENCES           = "REFERENCES"            # 引用（文献→任意）


# 关系类型中文名映射
RELATION_LABEL_MAP = {
    RelationType.TREATS:               "主治",
    RelationType.CONTAINS:             "包含",
    RelationType.BELONGS_TO:           "归属",
    RelationType.HAS_EFFECT:           "具有功效",
    RelationType.CONTRAINDICATED_FOR:  "禁忌",
    RelationType.PAIRS_WITH:           "配伍",
    RelationType.CONFLICTS_WITH:       "相反",
    RelationType.INDICATES:            "指示",
    RelationType.ACCOMPANIES:          "伴随",
    RelationType.REFERENCES:           "引用",
}


# 关系合法性规则（源节点类型 → 关系类型 → 目标节点类型）

RELATION_RULES = {
    "prescription": {
        RelationType.TREATS:    ["symptom", "syndrome"],
        RelationType.CONTAINS:  ["herb"],
        RelationType.BELONGS_TO: ["syndrome"],
    },
    "herb": {
        RelationType.TREATS:               ["symptom"],
        RelationType.BELONGS_TO:           ["syndrome"],
        RelationType.HAS_EFFECT:           ["effect"],
        RelationType.CONTRAINDICATED_FOR:  ["contraindication"],
        RelationType.PAIRS_WITH:           ["herb"],
        RelationType.CONFLICTS_WITH:       ["herb"],
    },
    "symptom": {
        RelationType.INDICATES:   ["syndrome"],
        RelationType.ACCOMPANIES: ["symptom"],
    },
    "literature": {
        RelationType.REFERENCES: ["herb", "prescription", "symptom", "syndrome", "effect", "contraindication", "literature"],
    },
}


def get_label(entity_type: str) -> str:
    """将 MySQL entity_type 转为 Neo4j 节点标签"""
    label = ENTITY_TYPE_LABEL_MAP.get(entity_type)
    if label is None:
        raise ValueError(f"未知的实体类型: {entity_type}，有效值: {list(ENTITY_TYPE_LABEL_MAP.keys())}")
    return label


def get_entity_type(label: str) -> str:
    """将 Neo4j 节点标签转为 MySQL entity_type"""
    return LABEL_ENTITY_TYPE_MAP.get(label, label.lower())


def validate_relation(source_type: str, rel_type: str, target_type: str) -> bool:
    """
    验证关系是否合法。

    Args:
        source_type: 源实体类型 (MySQL entity_type)
        rel_type: 关系类型
        target_type: 目标实体类型

    Returns:
        bool: 关系是否合法
    """
    rules = RELATION_RULES.get(source_type, {})
    allowed_targets = rules.get(rel_type, [])
    return target_type in allowed_targets
