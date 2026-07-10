"""
Neo4j 数据访问层

基于 py2neo，提供节点和关系的 CRUD 操作，以及图谱查询。
"""

import logging
from datetime import datetime
from typing import Optional
from py2neo import Graph, Node, Relationship, NodeMatcher, RelationshipMatcher

from core.graph.neo4j import (
    neo4j_manager, get_label, get_entity_type,
    RelationType, RELATION_LABEL_MAP, validate_relation,
)

logger = logging.getLogger(__name__)


class Neo4jRepository:
    """
    Neo4j Repository

    用法：
        repo = Neo4jRepository()
        repo.create_node(entity_id=42, name="麻黄", entity_type="herb")
    """

    def __init__(self):
        self.graph: Graph = neo4j_manager.graph
        self.node_matcher = NodeMatcher(self.graph)
        self.rel_matcher = RelationshipMatcher(self.graph)

    def find_node_by_entity_id(self, entity_id: int, entity_type: Optional[str] = None) -> Optional[Node]:
        """根据 entity_id 查找节点"""
        if entity_type:
            return self.node_matcher.match(get_label(entity_type), entity_id=entity_id).first()
        for label in ["Herb", "Prescription", "Symptom", "Syndrome", "Effect", "Contraindication", "Literature"]:
            node = self.node_matcher.match(label, entity_id=entity_id).first()
            if node:
                return node
        return None

    def count_nodes_by_label(self) -> dict[str, int]:
        """统计各标签节点数量"""
        counts = {}
        for label in ["Herb", "Prescription", "Symptom", "Syndrome", "Effect", "Contraindication", "Literature"]:
            result = self.graph.run(f"MATCH (n:{label}) RETURN COUNT(n) AS cnt").data()
            counts[label] = result[0]["cnt"] if result else 0
        return counts

    # 关系操作

    def create_relation(
        self,
        source_entity_id: int,
        target_entity_id: int,
        relation_type: str,
        source_type: str,
        target_type: str,
        properties: Optional[dict] = None,
    ) -> Relationship:
        """
        创建关系。

        Args:
            source_entity_id: 源实体 ID
            target_entity_id: 目标实体 ID
            relation_type: 关系类型（TREATS/CONTAINS/...）
            source_type: 源实体类型 (MySQL entity_type)
            target_type: 目标实体类型 (MySQL entity_type)
            properties: 关系属性

        Returns:
            Relationship

        Raises:
            ValueError: 关系不合法或节点不存在
            RuntimeError: 创建失败
        """
        # 1. 合法性校验
        if not validate_relation(source_type, relation_type, target_type):
            raise ValueError(
                f"关系不合法: {source_type} -[{relation_type}]-> {target_type}"
            )

        # 2. 查找节点
        source_node = self.find_node_by_entity_id(source_entity_id, source_type)
        if not source_node:
            raise ValueError(f"源节点不存在: entity_id={source_entity_id} ({source_type})")

        target_node = self.find_node_by_entity_id(target_entity_id, target_type)
        if not target_node:
            raise ValueError(f"目标节点不存在: entity_id={target_entity_id} ({target_type})")

        # 3. 检查重复
        existing = self.rel_matcher.match(
            (source_node, target_node), r_type=relation_type
        ).first()
        if existing:
            raise ValueError(
                f"关系已存在: {source_type}({source_entity_id}) "
                f"-[{relation_type}]-> {target_type}({target_entity_id})"
            )

        # 4. 创建关系
        rel_props = properties or {}
        # 添加默认属性
        if "weight" not in rel_props:
            rel_props["weight"] = 1.0
        if "created_at" not in rel_props:
            rel_props["created_at"] = datetime.now().isoformat()

        rel = Relationship(source_node, relation_type, target_node, **rel_props)
        self.graph.create(rel)
        logger.info(
            f"Neo4j 关系已创建: {source_type}({source_entity_id}) "
            f"-[{relation_type}]-> {target_type}({target_entity_id})"
        )
        return rel

    def delete_relation(
        self,
        source_entity_id: int,
        target_entity_id: int,
        relation_type: str,
        source_type: Optional[str] = None,
        target_type: Optional[str] = None,
    ) -> bool:
        """删除关系"""
        source_label = get_label(source_type) if source_type else ""
        target_label = get_label(target_type) if target_type else ""

        if source_label and target_label:
            cypher = f"""
            MATCH (a:{source_label} {{entity_id: $sid}})
                  -[r:{relation_type}]->
                  (b:{target_label} {{entity_id: $tid}})
            DELETE r
            """
        else:
            cypher = """
            MATCH (a {entity_id: $sid})-[r:$rel_type]->(b {entity_id: $tid})
            DELETE r
            """

        try:
            result = self.graph.run(
                cypher,
                sid=source_entity_id,
                tid=target_entity_id,
                rel_type=relation_type,
            ).stats()
            deleted = result.get("relationships_deleted", 0) > 0 if result else False
            if deleted:
                logger.info(f"Neo4j 关系已删除: {source_entity_id} -[{relation_type}]-> {target_entity_id}")
            return deleted
        except Exception as e:
            logger.error(f"删除关系失败: {e}")
            return False

    def update_relation_properties(
        self,
        source_entity_id: int,
        target_entity_id: int,
        relation_type: str,
        properties: dict,
    ) -> bool:
        """更新关系属性"""
        cypher = f"""
        MATCH (a {{entity_id: $sid}})-[r:{relation_type}]->(b {{entity_id: $tid}})
        SET r += $props
        RETURN r
        """
        try:
            result = self.graph.run(
                cypher,
                sid=source_entity_id,
                tid=target_entity_id,
                props=properties,
            ).data()
            return len(result) > 0
        except Exception as e:
            logger.error(f"更新关系属性失败: {e}")
            return False

    def get_relation(
        self,
        source_entity_id: int,
        target_entity_id: int,
        relation_type: Optional[str] = None,
    ) -> Optional[dict]:
        """获取指定关系"""
        rel_filter = f":{relation_type}" if relation_type else ""
        cypher = f"""
        MATCH (a {{entity_id: $sid}})-[r{rel_filter}]->(b {{entity_id: $tid}})
        RETURN a, r, b, labels(a) AS al, labels(b) AS bl
        """
        result = self.graph.run(cypher, sid=source_entity_id, tid=target_entity_id).data()
        if not result:
            return None

        r = result[0]
        return self._format_relation_record(r["a"], r["r"], r["b"], r["al"], r["bl"])

    # 图谱查询

    def get_neighbors(
        self,
        entity_id: int,
        max_depth: int = 1,
        relation_types: Optional[list[str]] = None,
        limit: int = 50,
    ) -> list[dict]:
        """
        查询实体邻居。

        Args:
            entity_id: 中心实体 ID
            max_depth: 最大深度
            relation_types: 关系类型过滤
            limit: 返回数量限制

        Returns:
            list[dict]: 邻居列表
        """
        rel_filter = ""
        if relation_types:
            types = "|".join(relation_types)
            rel_filter = f":{types}"

        cypher = f"""
        MATCH (n {{entity_id: $eid}})-[r{rel_filter}*1..{max_depth}]-(m)
        WITH DISTINCT n, r, m
        RETURN n.entity_id AS source_eid,
               n.name AS source_name,
               labels(n) AS source_labels,
               [rel IN r | type(rel)] AS rel_types,
               m.entity_id AS target_eid,
               m.name AS target_name,
               labels(m) AS target_labels
        LIMIT $limit
        """

        results = self.graph.run(cypher, eid=entity_id, limit=limit).data()
        neighbors = []
        for row in results:
            neighbors.append({
                "source_id": row["source_eid"],
                "source_name": row["source_name"],
                "source_type": get_entity_type(row["source_labels"][0]) if row["source_labels"] else "",
                "relation_types": row["rel_types"],
                "target_id": row["target_eid"],
                "target_name": row["target_name"],
                "target_type": get_entity_type(row["target_labels"][0]) if row["target_labels"] else "",
            })
        return neighbors

    def get_neighbors_detailed(
        self,
        entity_id: int,
        max_depth: int = 1,
        relation_types: Optional[list[str]] = None,
        limit: int = 50,
        direction: str = "both",
    ) -> list[dict]:
        """
        查询实体邻居（含关系属性详情）。

        Args:
            direction: "out" | "in" | "both"
        """
        rel_filter = f":{'|'.join(relation_types)}" if relation_types else ""
        dir_pattern = {
            "out":  f"-[r{rel_filter}]->",
            "in":  f"<-[r{rel_filter}]-",
            "both": f"-[r{rel_filter}]-",
        }
        pattern = dir_pattern.get(direction, dir_pattern["both"])

        cypher = f"""
        MATCH (n {{entity_id: $eid}}){pattern}(m)
        RETURN n.entity_id AS sid, n.name AS sname, labels(n) AS slabels,
               type(r) AS rel_type, properties(r) AS rel_props,
               m.entity_id AS tid, m.name AS tname, labels(m) AS tlabels
        LIMIT $limit
        """

        results = self.graph.run(cypher, eid=entity_id, limit=limit).data()
        neighbors = []
        for row in results:
            rel_type = row["rel_type"]
            neighbors.append({
                "source_id": row["sid"],
                "source_name": row["sname"],
                "source_type": get_entity_type(row["slabels"][0]) if row["slabels"] else "",
                "relation_type": rel_type,
                "relation_label": RELATION_LABEL_MAP.get(rel_type, rel_type),
                "relation_props": dict(row["rel_props"]) if row["rel_props"] else {},
                "target_id": row["tid"],
                "target_name": row["tname"],
                "target_type": get_entity_type(row["tlabels"][0]) if row["tlabels"] else "",
            })
        return neighbors

    def find_shortest_path(
        self,
        source_id: int,
        target_id: int,
        max_depth: int = 4,
    ) -> Optional[dict]:
        """查找两实体间的最短路径"""
        cypher = f"""
        MATCH path = shortestPath(
            (a {{entity_id: $sid}})-[*..{max_depth}]-(b {{entity_id: $tid}})
        )
        RETURN path, length(path) AS path_length
        """

        results = self.graph.run(cypher, sid=source_id, tid=target_id).data()
        if not results:
            return None

        row = results[0]
        path = row["path"]

        nodes = []
        for node in path.nodes:
            labels = list(node.labels)
            nodes.append({
                "entity_id": node.get("entity_id"),
                "name": node.get("name"),
                "entity_type": get_entity_type(labels[0]) if labels else "",
            })

        relations = []
        for rel in path.relationships:
            relations.append({
                "type": type(rel).__name__,
                "label": RELATION_LABEL_MAP.get(type(rel).__name__, type(rel).__name__),
                "properties": dict(rel),
            })

        return {
            "nodes": nodes,
            "relations": relations,
            "path_length": row["path_length"],
        }

    def get_subgraph(self, entity_ids: list[int], expand_depth: int = 1) -> dict:
        """
        获取子图（多起点扩展）。

        Args:
            entity_ids: 起始实体 ID 列表
            expand_depth: 从每个起点扩展的深度

        Returns:
            {"nodes": [...], "edges": [...]}
        """
        cypher = f"""
        MATCH (n)
        WHERE n.entity_id IN $ids
        WITH collect(n) AS seeds
        UNWIND seeds AS seed
        MATCH (seed)-[r*1..{expand_depth}]-(m)
        WITH DISTINCT seed, r, m
        RETURN collect(DISTINCT seed) + collect(DISTINCT m) AS nodes,
               collect(DISTINCT r) AS relations
        """

        results = self.graph.run(cypher, ids=entity_ids).data()
        if not results or not results[0]["nodes"]:
            return {"nodes": [], "edges": []}

        row = results[0]

        # 去重节点
        nodes_dict = {}
        for node_list in row["nodes"]:
            for node in (node_list if isinstance(node_list, list) else [node_list]):
                eid = node.get("entity_id")
                if eid and eid not in nodes_dict:
                    labels = list(node.labels)
                    nodes_dict[eid] = {
                        "entity_id": eid,
                        "name": node.get("name"),
                        "entity_type": get_entity_type(labels[0]) if labels else "",
                    }

        # 去重边
        edges = []
        seen_edges = set()
        for rel_list in row["relations"]:
            for rel in (rel_list if isinstance(rel_list, list) else [rel_list]):
                if hasattr(rel, 'nodes'):
                    sid = rel.nodes[0].get("entity_id")
                    tid = rel.nodes[1].get("entity_id")
                else:
                    sid = rel.start_node.get("entity_id")
                    tid = rel.end_node.get("entity_id")
                rtype = type(rel).__name__
                key = (sid, tid, rtype)
                if key not in seen_edges:
                    seen_edges.add(key)
                    edges.append({
                        "source_id": sid,
                        "target_id": tid,
                        "relation_type": rtype,
                        "relation_label": RELATION_LABEL_MAP.get(rtype, rtype),
                        "properties": dict(rel) if hasattr(rel, 'items') else {},
                    })

        return {"nodes": list(nodes_dict.values()), "edges": edges}

    def get_full_graph_overview(self, limit: int = 500) -> dict:
        """获取全量图谱概览数据（前端力导向图初始化）"""
        cypher = """
        MATCH (a)-[r]->(b)
        RETURN a.entity_id AS source_id,
               a.name AS source_name,
               labels(a)[0] AS source_type,
               type(r) AS relation,
               b.entity_id AS target_id,
               b.name AS target_name,
               labels(b)[0] AS target_type,
               properties(r) AS rel_props
        LIMIT $limit
        """
        results = self.graph.run(cypher, limit=limit).data()

        nodes_set = {}
        edges = []
        for row in results:
            sid, tid = row["source_id"], row["target_id"]
            nodes_set[sid] = {"id": sid, "name": row["source_name"], "type": row["source_type"]}
            nodes_set[tid] = {"id": tid, "name": row["target_name"], "type": row["target_type"]}
            rel_type = row["relation"]
            edges.append({
                "source": sid,
                "target": tid,
                "relation_type": rel_type,
                "label": RELATION_LABEL_MAP.get(rel_type, rel_type),
                "properties": dict(row["rel_props"]) if row["rel_props"] else {},
            })

        return {"nodes": list(nodes_set.values()), "edges": edges}

    def search_nodes(self, keyword: str, entity_type: Optional[str] = None, limit: int = 20) -> list[dict]:
        """模糊搜索节点"""
        if entity_type:
            label = get_label(entity_type)
            cypher = f"""
            MATCH (n:{label})
            WHERE n.name CONTAINS $kw OR n.pinyin CONTAINS $kw
            RETURN n.entity_id AS eid, n.name AS name, n.entity_type AS etype
            LIMIT $limit
            """
        else:
            cypher = """
            CALL db.index.fulltext.queryNodes('ft_entity_name', $kw)
            YIELD node
            RETURN node.entity_id AS eid, node.name AS name, node.entity_type AS etype
            LIMIT $limit
            """

        results = self.graph.run(cypher, kw=keyword, limit=limit).data()
        return [
            {"entity_id": r["eid"], "name": r["name"], "entity_type": r["etype"]}
            for r in results
        ]

    # 私有辅助方法

    def _format_relation_record(self, a: Node, r: Relationship, b: Node,
                                 a_labels: list, b_labels: list) -> dict:
        """格式化关系查询记录"""
        rel_type = type(r).__name__
        return {
            "source": {
                "entity_id": a.get("entity_id"),
                "name": a.get("name"),
                "entity_type": get_entity_type(a_labels[0]) if a_labels else "",
            },
            "relation": {
                "type": rel_type,
                "label": RELATION_LABEL_MAP.get(rel_type, rel_type),
                "properties": dict(r),
            },
            "target": {
                "entity_id": b.get("entity_id"),
                "name": b.get("name"),
                "entity_type": get_entity_type(b_labels[0]) if b_labels else "",
            },
        }
