"""
MySQL 数据访问层

基于 SQLAlchemy 2.0，提供实体的 CRUD 操作。
依赖项：需要项目配置好 SQLAlchemy Engine 和 Session。
"""

import logging
from typing import Optional
from contextlib import contextmanager
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError
import json

logger = logging.getLogger(__name__)


class MySQLRepository:
    """
    MySQL 实体 Repository

    用法：
        repo = MySQLRepository(engine)
        entity = repo.insert({"name": "麻黄", "entity_type": "herb", ...})
    """

    def __init__(self, engine=None, database_url: str = None):
        """
        初始化 MySQL 仓库。

        Args:
            engine: SQLAlchemy Engine（优先使用）
            database_url: 数据库连接串（无 engine 时自动创建）
        """
        if engine:
            self.engine = engine
        elif database_url:
            self.engine = create_engine(
                database_url,
                pool_size=20,
                max_overflow=10,
                pool_pre_ping=True,
                pool_recycle=3600,
            )
        else:
            raise ValueError("必须提供 engine 或 database_url")

        self.SessionLocal = sessionmaker(bind=self.engine)

    @contextmanager
    def get_session(self):
        """获取数据库会话（上下文管理器）"""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    # 实体 CRUD

    def insert(self, data: dict, session=None) -> dict:
        """
        插入实体到 MySQL。

        Args:
            data: 实体数据字典
            session: 外部事务会话（可选）

        Returns:
            dict: 插入后的完整实体记录（含 id）
        """
        def _do_insert(sess):
            # 准备插入数据
            insert_data = {
                "entity_type": data["entity_type"],
                "name": data["name"],
                "pinyin": data.get("pinyin"),
                "latin_name": data.get("latin_name"),
                "alias_list": data.get("alias_list"),
                "description": data.get("description"),
                "detail_text": data.get("detail_text"),
                "properties": data.get("properties"),
                "source": data.get("source"),
                "status": data.get("status", "draft"),
                "sort_order": data.get("sort_order", 0),
            }

            # JSON 类型需要序列化
            if isinstance(insert_data.get("alias_list"), list):
                insert_data["alias_list"] = json.dumps(insert_data["alias_list"], ensure_ascii=False)
            if isinstance(insert_data.get("properties"), dict):
                insert_data["properties"] = json.dumps(insert_data["properties"], ensure_ascii=False)

            # 去除 None 值
            insert_data = {k: v for k, v in insert_data.items() if v is not None}

            columns = ", ".join(f"`{k}`" for k in insert_data.keys())
            placeholders = ", ".join(f":{k}" for k in insert_data.keys())

            sql = text(f"INSERT INTO entities ({columns}) VALUES ({placeholders})")
            result = sess.execute(sql, insert_data)
            entity_id = result.lastrowid

            # 查询完整记录
            full_record = sess.execute(
                text("SELECT * FROM entities WHERE id = :id"),
                {"id": entity_id}
            ).mappings().first()

            return dict(full_record) if full_record else {"id": entity_id, **data}

        if session:
            return _do_insert(session)
        with self.get_session() as sess:
            return _do_insert(sess)

    def insert_batch(self, records: list[dict], session=None) -> list[dict]:
        """
        批量插入实体。

        Args:
            records: 实体数据列表
            session: 外部事务会话

        Returns:
            list[dict]: 插入后的实体列表（含 id）
        """
        results = []

        def _do_batch(sess):
            for record in records:
                try:
                    result = self.insert(record, session=sess)
                    results.append(result)
                except IntegrityError as e:
                    logger.warning(f"跳过重复记录: {record.get('name')} - {e}")
                    results.append({"error": str(e), "record": record})
            return results

        if session:
            return _do_batch(session)
        with self.get_session() as sess:
            return _do_batch(sess)

    def get_by_id(self, entity_id: int, session=None) -> Optional[dict]:
        """根据 ID 查询实体"""
        def _query(sess):
            result = sess.execute(
                text("SELECT * FROM entities WHERE id = :id AND is_deleted = 0"),
                {"id": entity_id}
            ).mappings().first()
            return dict(result) if result else None

        if session:
            return _query(session)
        with self.get_session() as sess:
            return _query(sess)

    def get_by_ids(self, entity_ids: list[int], session=None) -> list[dict]:
        """批量根据 ID 查询实体"""
        if not entity_ids:
            return []

        def _query(sess):
            placeholders = ", ".join(f":id{i}" for i in range(len(entity_ids)))
            params = {f"id{i}": eid for i, eid in enumerate(entity_ids)}
            results = sess.execute(
                text(f"SELECT * FROM entities WHERE id IN ({placeholders}) AND is_deleted = 0"),
                params
            ).mappings().all()
            return [dict(r) for r in results]

        if session:
            return _query(session)
        with self.get_session() as sess:
            return _query(sess)

    def list_entities(
        self,
        entity_type: Optional[str] = None,
        keyword: Optional[str] = None,
        status: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
        session=None,
    ) -> tuple[list[dict], int]:
        """
        分页查询实体列表。

        Returns:
            (实体列表, 总数量)
        """
        def _query(sess):
            conditions = ["is_deleted = 0"]
            params = {}

            if entity_type:
                conditions.append("entity_type = :entity_type")
                params["entity_type"] = entity_type
            if status:
                conditions.append("status = :status")
                params["status"] = status
            if keyword:
                conditions.append("(name LIKE :kw OR pinyin LIKE :kw)")
                params["kw"] = f"%{keyword}%"

            where_clause = " AND ".join(conditions)

            # 总数
            count_result = sess.execute(
                text(f"SELECT COUNT(*) AS cnt FROM entities WHERE {where_clause}"),
                params
            ).scalar()

            # 分页数据
            offset = (page - 1) * page_size
            params["limit"] = page_size
            params["offset"] = offset
            items = sess.execute(
                text(
                    f"SELECT * FROM entities WHERE {where_clause} "
                    f"ORDER BY entity_type, sort_order, id "
                    f"LIMIT :limit OFFSET :offset"
                ),
                params
            ).mappings().all()

            return [dict(item) for item in items], count_result

        if session:
            return _query(session)
        with self.get_session() as sess:
            return _query(sess)

    def update(self, entity_id: int, data: dict, session=None) -> Optional[dict]:
        """更新实体"""
        def _do_update(sess):
            # 检查存在
            existing = self.get_by_id(entity_id, session=sess)
            if not existing:
                return None

            # 仅更新提供的字段
            updatable = {"name", "pinyin", "latin_name", "alias_list", "description",
                         "detail_text", "properties", "source", "status", "sort_order"}
            update_data = {k: data[k] for k in data if k in updatable and k in data}

            if not update_data:
                return existing

            # JSON 序列化
            if "alias_list" in update_data and isinstance(update_data["alias_list"], list):
                update_data["alias_list"] = json.dumps(update_data["alias_list"], ensure_ascii=False)
            if "properties" in update_data and isinstance(update_data["properties"], dict):
                update_data["properties"] = json.dumps(update_data["properties"], ensure_ascii=False)

            set_clause = ", ".join(f"`{k}` = :{k}" for k in update_data)
            update_data["id"] = entity_id

            sess.execute(
                text(f"UPDATE entities SET {set_clause} WHERE id = :id"),
                update_data
            )

            return self.get_by_id(entity_id, session=sess)

        if session:
            return _do_update(session)
        with self.get_session() as sess:
            return _do_update(sess)

    def soft_delete(self, entity_id: int, session=None) -> bool:
        """软删除实体"""
        def _do_delete(sess):
            result = sess.execute(
                text("UPDATE entities SET is_deleted = 1 WHERE id = :id AND is_deleted = 0"),
                {"id": entity_id}
            )
            return result.rowcount > 0

        if session:
            return _do_delete(session)
        with self.get_session() as sess:
            return _do_delete(sess)

    def check_exists(self, name: str, entity_type: str, exclude_id: Optional[int] = None,
                     session=None) -> bool:
        """检查实体名称是否已存在"""
        def _check(sess):
            params = {"name": name, "entity_type": entity_type}
            sql = "SELECT COUNT(*) FROM entities WHERE name = :name AND entity_type = :entity_type AND is_deleted = 0"
            if exclude_id:
                sql += " AND id != :exclude_id"
                params["exclude_id"] = exclude_id
            return sess.execute(text(sql), params).scalar() > 0

        if session:
            return _check(session)
        with self.get_session() as sess:
            return _check(sess)

    def count_by_type(self, session=None) -> dict[str, int]:
        """统计各类型实体数量"""
        def _count(sess):
            results = sess.execute(text(
                "SELECT entity_type, COUNT(*) AS cnt FROM entities "
                "WHERE is_deleted = 0 GROUP BY entity_type"
            )).mappings().all()
            return {r["entity_type"]: r["cnt"] for r in results}

        if session:
            return _count(session)
        with self.get_session() as sess:
            return _count(sess)

