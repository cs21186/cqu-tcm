"""图谱查询服务 — Neo4j 拓扑 + MySQL 属性"""

import logging

from db.repositories.mysql_repo import MySQLRepository
from db.repositories.neo4j_repo import Neo4jRepository

logger = logging.getLogger(__name__)


class GraphService:
    """图谱查询服务"""

    def __init__(self, mysql_repo: MySQLRepository, neo4j_repo: Neo4jRepository):
        self.mysql = mysql_repo
        self.neo4j = neo4j_repo

    def get_neighbors(self, entity_id: int, max_depth: int = 1,
                      relation_types: list[str] = None, direction: str = "both",
                      limit: int = 50, with_properties: bool = True) -> dict:
        """查询实体邻居（Neo4j 拓扑 + MySQL 属性）"""
        center = self.mysql.get_by_id(entity_id)
        if not center:
            raise ValueError(f"实体不存在: id={entity_id}")
        neighbors_raw = self.neo4j.get_neighbors_detailed(
            entity_id=entity_id, max_depth=max_depth,
            relation_types=relation_types, direction=direction, limit=limit)
        all_ids = {entity_id}
        for nb in neighbors_raw:
            all_ids.add(nb["source_id"])
            all_ids.add(nb["target_id"])
        entities_map = {}
        if with_properties and all_ids:
            entities = self.mysql.get_by_ids(list(all_ids))
            entities_map = {e["id"]: self._format_brief(e) for e in entities}
        nodes_set, edges = {}, []
        ckey = f"{center['entity_type']}:{center['id']}"
        nodes_set[ckey] = {"id": center["id"], "name": center["name"],
                           "type": center["entity_type"], "is_center": True,
                           **entities_map.get(center["id"], {})}
        for nb in neighbors_raw:
            for side, sid, sname, stype in [("s", nb["source_id"], nb["source_name"], nb["source_type"]),
                                             ("t", nb["target_id"], nb["target_name"], nb["target_type"])]:
                skey = f"{stype}:{sid}"
                if skey not in nodes_set:
                    nodes_set[skey] = {"id": sid, "name": sname, "type": stype,
                                       "is_center": sid == entity_id,
                                       **entities_map.get(sid, {})}
            edges.append({"source": nb["source_id"], "target": nb["target_id"],
                          "relation_type": nb["relation_type"],
                          "relation_label": nb["relation_label"],
                          "properties": nb["relation_props"]})
        return {"center": {"id": center["id"], "name": center["name"],
                           "entity_type": center["entity_type"],
                           "properties": center.get("properties")},
                "nodes": list(nodes_set.values()), "edges": edges,
                "total_neighbors": len(neighbors_raw)}

    def get_prescription_herbs(self, prescription_id: int) -> list[dict]:
        """查询方剂包含的药材（带用量/配伍角色/炮制）"""
        try:
            cypher = """
            MATCH (p:Prescription {entity_id: $pid})-[r:CONTAINS]->(h:Herb)
            RETURN h.entity_id AS herb_id, h.name AS herb_name, h.entity_type AS herb_type,
                   r.dosage AS dosage, r.dosage_unit AS dosage_unit, r.role AS role,
                   r.preparation AS preparation, r.is_optional AS is_optional, r.sort_order AS sort_order
            ORDER BY COALESCE(r.sort_order, 99), h.name
            """
            results = self.neo4j.graph.run(cypher, pid=prescription_id).data()
            if not results:
                return []
            herb_ids = [r["herb_id"] for r in results]
            entities = self.mysql.get_by_ids(herb_ids)
            entity_map = {e["id"]: e for e in entities}
            return [{"herb_id": r["herb_id"], "herb_name": r["herb_name"],
                     "herb_type": "herb", "dosage": r.get("dosage", 0),
                     "dosage_unit": r.get("dosage_unit", "g"), "role": r.get("role", "佐"),
                     "preparation": r.get("preparation"), "is_optional": r.get("is_optional", False),
                     "sort_order": r.get("sort_order", 0),
                     "properties": entity_map.get(r["herb_id"], {}).get("properties")}
                    for r in results]
        except Exception as e:
            logger.warning(f"Neo4j 方剂组成查询失败: {e}")
            return []

    def get_graph_overview(self, limit: int = 500) -> dict:
        """全量图谱概览（前端 ECharts 初始化）"""
        overview = self.neo4j.get_full_graph_overview(limit)
        type_to_cat = {"Herb": 0, "Prescription": 1, "Symptom": 2, "Syndrome": 3,
                       "Effect": 4, "Contraindication": 5, "Literature": 6}
        node_map = {}
        for node in overview["nodes"]:
            nid = node["id"]
            if nid not in node_map:
                node_map[nid] = {"id": nid, "name": node["name"], "type": node["type"],
                                 "category": type_to_cat.get(node["type"], 0)}
        edges = [{"source": e["source"], "target": e["target"], "relation": e["relation_type"],
                  "label": e["label"], "properties": e.get("properties", {})} for e in overview["edges"]]
        return {"nodes": list(node_map.values()), "edges": edges,
                "categories": [{"name": k, "label": v} for k, v in
                               {"Herb": "药材", "Prescription": "方剂", "Symptom": "症状",
                                "Syndrome": "证候", "Effect": "功效", "Contraindication": "禁忌",
                                "Literature": "文献"}.items()],
                "statistics": {"node_count": len(node_map), "edge_count": len(edges)}}

    def search_nodes(self, keyword: str, entity_type: str = None, limit: int = 20) -> list[dict]:
        """模糊搜索节点"""
        return self.neo4j.search_nodes(keyword, entity_type, limit)

    @staticmethod
    def _format_brief(entity: dict) -> dict:
        return {"description": entity.get("description", ""),
                "properties": entity.get("properties"),
                "source": entity.get("source", ""),
                "status": entity.get("status", "")}
