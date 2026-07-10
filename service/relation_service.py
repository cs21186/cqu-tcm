"""关系查询服务"""

import logging

from db.repositories.mysql_repo import MySQLRepository
from db.repositories.neo4j_repo import Neo4jRepository

logger = logging.getLogger(__name__)


class RelationService:
    """关系查询服务"""

    def __init__(self, mysql_repo: MySQLRepository, neo4j_repo: Neo4jRepository):
        self.mysql = mysql_repo
        self.neo4j = neo4j_repo

    def get_entity_neighbors(self, entity_id: int, relation_types: list[str] = None,
                             direction: str = "both", limit: int = 50) -> list[dict]:
        """获取实体的直接邻居（含 MySQL 完整属性）"""
        neighbors = self.neo4j.get_neighbors_detailed(
            entity_id=entity_id, max_depth=1, relation_types=relation_types,
            direction=direction, limit=limit)
        if not neighbors:
            return []
        all_ids = list(set(nb["target_id"] for nb in neighbors) | set(nb["source_id"] for nb in neighbors))
        entities_map = {e["id"]: e for e in self.mysql.get_by_ids(all_ids)} if all_ids else {}
        results = []
        for nb in neighbors:
            src, tgt = entities_map.get(nb["source_id"], {}), entities_map.get(nb["target_id"], {})
            results.append({
                "relation_type": nb["relation_type"], "relation_label": nb["relation_label"],
                "relation_properties": nb["relation_props"],
                "source": {"entity_id": nb["source_id"], "name": nb["source_name"],
                           "entity_type": nb["source_type"], "properties": src.get("properties")},
                "target": {"entity_id": nb["target_id"], "name": nb["target_name"],
                           "entity_type": nb["target_type"], "properties": tgt.get("properties")},
            })
        return results
