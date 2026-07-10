"""
Neo4j 图数据模型定义

定义节点、关系的 Python dataclass，以及在内存中操作图结构的基础类型。
"""

from dataclasses import dataclass, field
from typing import Optional, Any


# Neo4j 节点模型

@dataclass
class GraphNode:
    """Neo4j 图节点（精简版，仅存储 ID + 名称）"""
    entity_id: int
    name: str
    entity_type: str
    pinyin: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "entity_id": self.entity_id,
            "name": self.name,
            "entity_type": self.entity_type,
            "pinyin": self.pinyin,
        }

    def to_neo4j_props(self) -> dict:
        """转为 Neo4j 节点属性字典"""
        props = {
            "entity_id": self.entity_id,
            "name": self.name,
            "entity_type": self.entity_type,
        }
        if self.pinyin:
            props["pinyin"] = self.pinyin
        return props

    @classmethod
    def from_neo4j_record(cls, node: dict) -> "GraphNode":
        """从 Neo4j 返回的节点字典构建"""
        return cls(
            entity_id=node.get("entity_id"),
            name=node.get("name", ""),
            entity_type=node.get("entity_type", ""),
            pinyin=node.get("pinyin"),
        )


# Neo4j 关系模型

@dataclass
class GraphRelation:
    """Neo4j 图关系"""
    source_id: int
    target_id: int
    relation_type: str
    relation_label: str = ""          # 中文标签
    properties: dict = field(default_factory=dict)  # 关系属性（用量/权重等）

    def to_dict(self) -> dict:
        return {
            "source_id": self.source_id,
            "target_id": self.target_id,
            "relation_type": self.relation_type,
            "relation_label": self.relation_label or self.relation_type,
            "properties": self.properties,
        }


# 查询结果封装

@dataclass
class NeighborResult:
    """邻居查询结果"""
    source: GraphNode
    relation_type: str
    relation_label: str
    relation_props: dict
    target: GraphNode
    direction: str  # "out" | "in"


@dataclass
class PathResult:
    """路径查询结果"""
    nodes: list[GraphNode]
    relations: list[GraphRelation]
    path_length: int

    def to_dict(self) -> dict:
        return {
            "nodes": [n.to_dict() for n in self.nodes],
            "relations": [r.to_dict() for r in self.relations],
            "path_length": self.path_length,
        }


@dataclass
class SubGraphResult:
    """子图查询结果"""
    nodes: list[GraphNode]
    edges: list[dict]  # [{source_id, target_id, relation_type, relation_props}, ...]

    def to_dict(self) -> dict:
        return {
            "nodes": [n.to_dict() for n in self.nodes],
            "edges": self.edges,
            "node_count": len(self.nodes),
            "edge_count": len(self.edges),
        }


# 完整实体视图（融合 MySQL 属性 + Neo4j 关系拓扑）

@dataclass
class EntityFullView:
    """实体完整视图（MySQL 属性 + Neo4j 邻居摘要）"""
    # MySQL 属性
    id: int
    entity_type: str
    name: str
    pinyin: Optional[str]
    description: Optional[str]
    properties: Optional[dict]
    status: str

    # Neo4j 邻居摘要
    neighbor_count: int = 0
    neighbor_summary: list[dict] = field(default_factory=list)
    # [{relation_type, relation_label, count}, ...]

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "entity_type": self.entity_type,
            "name": self.name,
            "pinyin": self.pinyin,
            "description": self.description,
            "properties": self.properties,
            "status": self.status,
            "neighbor_count": self.neighbor_count,
            "neighbor_summary": self.neighbor_summary,
        }
