"""
实体链接服务 — 文本片段 → 知识图谱实体识别

方案：
1. 词典匹配（高效，精确匹配实体名称）
2. AC 自动机 / Trie 树（多模式匹配，优化版）
3. 可选 LLM 辅助（高精度但慢，用于疑难匹配）

核心数据结构：
- entity_dict: {"实体名称": (entity_id, entity_type)}  精确匹配
- alias_dict:  {"别名": entity_id}                     同义词匹配
"""

import re
import logging
import json
from typing import Any
from collections import defaultdict

logger = logging.getLogger(__name__)


class EntityLinker:
    """
    实体链接器（词典匹配 + 模糊增强）

    设计思路：
    - 启动时从 MySQL entities 表加载所有实体名称和别名
    - 构建 Trie 树实现 O(n) 多模式匹配
    - 支持最长匹配优先（避免"麻黄"匹配到"麻黄根"）

    """

    def __init__(self, mysql_repo=None):
        """
        初始化实体链接器。

        """
        self.mysql = mysql_repo

        # 核心数据结构
        self.entity_dict: dict[str, dict] = {}     # name → {"id": int, "type": str, "name": str}
        self.alias_dict: dict[str, int] = {}       # alias → entity_id
        self.type_index: dict[str, list[dict]] = defaultdict(list)  # entity_type → [entities]

        # Trie 树根节点
        self.trie: dict = {}

        # 最长实体名长度（用于窗口滑动）
        self.max_name_len: int = 0

        # 状态
        self._loaded = False

    # 词典构建

    def build_index(self) -> int:
        """
        从 MySQL 加载所有实体名称和别名，构建匹配索引。

        """
        if not self.mysql:
            raise RuntimeError("未配置 MySQL repository，无法构建索引")

        # 加载所有实体
        all_entities, total = self.mysql.list_entities(page=1, page_size=100000)

        self.entity_dict.clear()
        self.alias_dict.clear()
        self.type_index.clear()
        self.trie = {}
        self.max_name_len = 0

        for entity in all_entities:
            eid = entity["id"]
            ename = entity["name"]
            etype = entity["entity_type"]

            # 实体主名
            self.entity_dict[ename] = {"id": eid, "type": etype, "name": ename}
            self.type_index[etype].append({"id": eid, "type": etype, "name": ename})

            # 添加到 Trie
            self._add_to_trie(ename, eid)

            # 更新最长名称
            self.max_name_len = max(self.max_name_len, len(ename))

            # 别名（从 JSON alias_list 解析）
            aliases = entity.get("alias_list")
            if aliases:
                if isinstance(aliases, str):
                    try:
                        aliases = json.loads(aliases)
                    except json.JSONDecodeError:
                        aliases = None
                if isinstance(aliases, list):
                    for alias in aliases:
                        alias = alias.strip()
                        if alias and alias != ename:
                            self.alias_dict[alias] = eid
                            self._add_to_trie(alias, eid)
                            self.max_name_len = max(self.max_name_len, len(alias))

        self._loaded = True
        logger.info(
            f"实体链接索引构建完成: {len(self.entity_dict)} 实体, "
            f"{len(self.alias_dict)} 别名, "
            f"最大名称长度={self.max_name_len}"
        )
        return len(self.entity_dict)

    def build_index_from_data(self, entities: list[dict]) -> int:
        """
        从外部数据构建索引（不依赖 MySQL）。

        """
        self.entity_dict.clear()
        self.alias_dict.clear()
        self.type_index.clear()
        self.trie = {}
        self.max_name_len = 0

        for entity in entities:
            eid = entity["id"]
            ename = entity["name"]
            etype = entity.get("entity_type", "")

            self.entity_dict[ename] = {"id": eid, "type": etype, "name": ename}
            self.type_index[etype].append({"id": eid, "type": etype, "name": ename})
            self._add_to_trie(ename, eid)
            self.max_name_len = max(self.max_name_len, len(ename))

            for alias in entity.get("aliases", []):
                alias = alias.strip()
                if alias and alias != ename:
                    self.alias_dict[alias] = eid
                    self._add_to_trie(alias, eid)
                    self.max_name_len = max(self.max_name_len, len(alias))

        self._loaded = True
        logger.info(f"实体链接索引构建完成（外部数据）: {len(self.entity_dict)} 实体")
        return len(self.entity_dict)

    # Trie 树操作

    def _add_to_trie(self, word: str, entity_id: int) -> None:
        """添加词到 Trie 树"""
        node = self.trie
        for char in word:
            node = node.setdefault(char, {})
        node["_end"] = entity_id  # 标记词尾，值为 entity_id

    def _search_trie(self, text: str, start: int) -> tuple:
        """
        从指定位置开始，在 Trie 中搜索最长匹配。

        """
        node = self.trie
        matched = None
        matched_id = None

        for i in range(start, min(start + self.max_name_len, len(text))):
            char = text[i]
            if char not in node:
                break
            node = node[char]
            if "_end" in node:
                matched = text[start:i + 1]
                matched_id = node["_end"]

        return matched, matched_id

    # 实体链接

    def link(self, text: str, max_results: int = 20) -> dict:
        """
        对单段文本进行实体链接。

        """
        if not self._loaded:
            logger.warning("实体链接索引未加载，尝试构建...")
            if self.mysql:
                self.build_index()
            else:
                return {"entity_ids": [], "entities": [], "positions": []}

        found_entities = {}  # entity_id → entity info (去重)
        positions = []       # 位置记录

        text_len = len(text)
        i = 0

        while i < text_len:
            matched, eid = self._search_trie(text, i)
            if matched and eid:
                entity_info = self.entity_dict.get(matched) or {
                    "id": eid, "type": "", "name": matched
                }

                if eid not in found_entities:
                    found_entities[eid] = entity_info

                positions.append({
                    "entity_id": eid,
                    "name": entity_info["name"],
                    "start": i,
                    "end": i + len(matched),
                })

                # 跳过已匹配的部分
                i += len(matched)
            else:
                i += 1

            # 提前终止
            if len(found_entities) >= max_results:
                break

        return {
            "entity_ids": list(found_entities.keys()),
            "entities": list(found_entities.values()),
            "positions": positions,
        }

    def link_batch(self, texts: list[str]) -> list[dict]:
        """
        批量实体链接。

        """
        return [self.link(text) for text in texts]

    # 状态

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    @property
    def entity_count(self) -> int:
        return len(self.entity_dict)

    @property
    def alias_count(self) -> int:
        return len(self.alias_dict)
