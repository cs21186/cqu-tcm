"""Milvus 向量数据库连接管理器"""

import time
import logging
from typing import Optional
from pymilvus import MilvusClient, DataType

logger = logging.getLogger(__name__)

COLLECTION_NAME = "tcm_knowledge"
EMBEDDING_DIM = 1024
MAX_CHUNK_LENGTH = 8192


class MilvusManager:
    """Milvus 管理器（单例）"""

    _instance = None
    _client: MilvusClient = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, uri: str = "http://localhost:19530"):
        if self._client is not None:
            return
        self.uri = uri

    def init(self, uri: Optional[str] = None) -> MilvusClient:
        """连接 Milvus 并确保 Collection 存在"""
        if uri:
            self.uri = uri
        self._client = MilvusClient(uri=self.uri)
        self._ensure_collection()
        self._client.query(collection_name=COLLECTION_NAME, filter="id > 0", limit=1)
        logger.info(f"Milvus 已连接: {self.uri}")
        return self._client

    @property
    def client(self) -> MilvusClient:
        if self._client is None:
            raise RuntimeError("Milvus 未初始化")
        return self._client

    @property
    def collection_name(self) -> str:
        return COLLECTION_NAME

    @property
    def embedding_dim(self) -> int:
        return EMBEDDING_DIM

    def _ensure_collection(self) -> None:
        """自动创建 Collection 和索引"""
        if self._client.has_collection(COLLECTION_NAME):
            return
        schema = self._client.create_schema(
            auto_id=False, enable_dynamic_field=False,
            description="中医药知识库")
        schema.add_field(field_name="id", datatype=DataType.INT64, is_primary=True)
        schema.add_field(field_name="embedding", datatype=DataType.FLOAT_VECTOR, dim=EMBEDDING_DIM)
        schema.add_field(field_name="chunk_text", datatype=DataType.VARCHAR, max_length=MAX_CHUNK_LENGTH)
        schema.add_field(field_name="source", datatype=DataType.VARCHAR, max_length=256)
        schema.add_field(field_name="doc_type", datatype=DataType.VARCHAR, max_length=32)
        self._client.create_collection(collection_name=COLLECTION_NAME, schema=schema, metric_type="COSINE")
        idx = self._client.prepare_index_params()
        idx.add_index(field_name="embedding", index_type="FLAT", metric_type="COSINE")
        self._client.create_index(COLLECTION_NAME, idx)
        self._client.load_collection(COLLECTION_NAME)
        logger.info(f"Collection '{COLLECTION_NAME}' 创建完成 (dim={EMBEDDING_DIM})")

    def insert(self, vectors: list[list[float]], metadata_list: list[dict]) -> list[int]:
        """批量插入向量和元数据"""
        if len(vectors) != len(metadata_list):
            raise ValueError(f"向量数量 ({len(vectors)}) 与元数据 ({len(metadata_list)}) 不一致")
        data = []
        ts = int(time.time())
        for i, (vec, meta) in enumerate(zip(vectors, metadata_list)):
            data.append({
                "doc_id": meta.get("doc_id", 0), "chunk_index": meta.get("chunk_index", i),
                "chunk_text": meta.get("chunk_text", ""), "entity_ids": meta.get("entity_ids", []),
                "embedding": vec, "source": meta.get("source", ""),
                "page": meta.get("page", ""), "doc_type": meta.get("doc_type", ""),
                "created_at": ts,
            })
        result = self._client.insert(collection_name=COLLECTION_NAME, data=data)
        ids = result.get("ids", [])
        logger.info(f"插入 {len(ids)} 条向量")
        return ids

    def search(self, query_vector: list[float], top_k: int = 5,
               filter_expr: Optional[str] = None, output_fields: Optional[list[str]] = None) -> list[dict]:
        """向量相似度检索"""
        if output_fields is None:
            output_fields = ["id", "chunk_text", "source", "doc_type"]
        try:
            results = self._client.search(
                collection_name=COLLECTION_NAME, data=[query_vector], limit=top_k,
                filter=filter_expr, output_fields=output_fields, anns_field="embedding",
                search_params={"metric_type": "COSINE", "params": {"nprobe": 10}},
            )
        except Exception:
            results = self._client.search(
                collection_name=COLLECTION_NAME, data=[query_vector], limit=top_k,
                filter=filter_expr, output_fields=output_fields, anns_field="embedding",
            )
        if not results or not results[0]:
            return []
        formatted = []
        for hit in results[0]:
            entity = hit.get("entity", {})
            formatted.append({
                "id": hit.get("id"), "distance": hit.get("distance"),
                "similarity": 1.0 - hit.get("distance", 0),
                "doc_id": entity.get("doc_id"), "chunk_index": entity.get("chunk_index"),
                "chunk_text": entity.get("chunk_text", ""), "entity_ids": entity.get("entity_ids", []),
                "source": entity.get("source", ""), "page": entity.get("page", ""),
                "doc_type": entity.get("doc_type", ""),
            })
        return formatted

    def close(self):
        if self._client:
            self._client.close()
        self._client = None
        self._instance = None


milvus_manager = MilvusManager()
