"""
文档处理服务 — 文件加载 → 文本分割 → 向量化 → Milvus 入库

支持格式：TXT、PDF、DOCX
分割策略：RecursiveCharacterTextSplitter (chunk_size=500, overlap=100)
"""

import os
import logging
import json
from typing import Optional, Any
from datetime import datetime

from langchain_community.document_loaders import (
    TextLoader,
    PyPDFLoader,
    Docx2txtLoader,
)
from sqlalchemy import text as sa_text
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

from core.llm.llm_client import LLMClient
from core.vector_store.milvus_store import milvus_manager
from service.linker import EntityLinker

logger = logging.getLogger(__name__)


class DocumentService:
    """
    文档处理服务

    流程：加载文件 → 文本分割 → 实体链接 → 向量化 → Milvus 入库 → MySQL 记录

    用法：
        service = DocumentService(llm_client, entity_linker, mysql_repo=None)
        result = service.process_file("textbook.pdf")
    """

    # 支持的文件格式
    SUPPORTED_FORMATS = {".txt", ".pdf", ".docx"}

    def __init__(
        self,
        llm_client: LLMClient,
        entity_linker: EntityLinker,
        mysql_repo=None,  # 可选，用于写入 MySQL documents / document_chunks
    ):
        self.llm = llm_client
        self.entity_linker = entity_linker
        self.mysql = mysql_repo

        # 文本分割器
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=100,
            separators=["\n\n", "\n", "。", ".", "，", ",", "；", ";", " ", ""],
            length_function=len,
            is_separator_regex=False,
        )

    # 文件加载

    def load_file(self, file_path: str) -> list[Document]:
        """
        根据文件类型加载文档。

        Args:
            file_path: 文件路径

        Returns:
            list[Document]: LangChain Document 列表

        Raises:
            ValueError: 不支持的文件格式
        """
        ext = os.path.splitext(file_path)[1].lower()

        if ext == ".txt":
            loader = TextLoader(file_path, encoding="utf-8")
        elif ext == ".pdf":
            loader = PyPDFLoader(file_path)
        elif ext == ".docx":
            loader = Docx2txtLoader(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {ext}，支持: {self.SUPPORTED_FORMATS}")

        try:
            documents = loader.load()
            logger.info(f"文件加载成功: {file_path} ({len(documents)} 页/段)")
            return documents
        except Exception as e:
            logger.error(f"文件加载失败: {file_path}, {e}")
            raise

    # 文本分割

    def split_documents(self, documents: list[Document]) -> list[dict]:
        """
        使用递归字符分割器进行文本分块。

        Args:
            documents: LangChain Document 列表

        Returns:
            list[dict]: [
                {
                    "chunk_text": "文本内容...",
                    "chunk_index": 0,
                    "page": "P1-P2",
                    "source": "文件名",
                }, ...
            ]
        """
        chunks = self.text_splitter.split_documents(documents)
        logger.info(f"文本分割完成: {len(documents)} 页 → {len(chunks)} 个片段")

        result = []
        for i, chunk in enumerate(chunks):
            metadata = chunk.metadata
            # 页码范围
            page_start = metadata.get("page", i)
            page_end = metadata.get("end_page", page_start)
            page_str = f"P{page_start}" if page_start == page_end else f"P{page_start}-P{page_end}"

            result.append({
                "chunk_text": chunk.page_content.strip(),
                "chunk_index": i,
                "page": page_str,
                "source": metadata.get("source", os.path.basename(metadata.get("source", ""))),
            })

        return result

    # 完整处理流程

    def process_file(
        self,
        file_path: str,
        doc_type: str = "textbook",
        doc_id: Optional[int] = None,
        batch_size: int = 10,
    ) -> dict:
        """
        处理单个文件（加载 → 分割 → 实体链接 → 向量化 → 入库）。

        Args:
            file_path: 文件路径
            doc_type: 文档类型标签（textbook/pharmacopoeia/paper/...）
            doc_id: 已有的 MySQL documents.id（如已预建记录）
            batch_size: Embedding 批次大小

        Returns:
            {
                "file_name": str,
                "doc_type": str,
                "total_chunks": int,
                "entity_links_count": int,
                "milvus_ids": list[int],
                "status": "completed" | "error",
                "errors": list[str],
            }
        """
        file_name = os.path.basename(file_path)
        result = {
            "file_name": file_name,
            "doc_type": doc_type,
            "total_chunks": 0,
            "entity_links_count": 0,
            "milvus_ids": [],
            "status": "processing",
            "errors": [],
        }

        try:
            # Step 1: 加载
            documents = self.load_file(file_path)

            # Step 2: 分割
            chunks = self.split_documents(documents)
            result["total_chunks"] = len(chunks)

            if not chunks:
                result["status"] = "completed"
                result["errors"].append("文件内容为空，无可用文本")
                return result

            # Step 3: 实体链接（批量）
            chunk_texts = [c["chunk_text"] for c in chunks]
            entity_links = self.entity_linker.link_batch(chunk_texts)
            result["entity_links_count"] = sum(
                1 for e in entity_links if e.get("entity_ids")
            )

            # Step 4: 向量化 + 写入 Milvus
            milvus_ids = []
            for i in range(0, len(chunks), batch_size):
                batch = chunks[i:i + batch_size]
                batch_links = entity_links[i:i + batch_size]
                batch_texts = [c["chunk_text"] for c in batch]

                # Embedding（失败时用零向量占位，关键词匹配仍可工作）
                try:
                    embeddings = self.llm.embed_batch(batch_texts)
                except Exception as e:
                    logger.warning(f"Embedding 批次失败 [{i}-{i+batch_size}]: {e}，用零向量替代")
                    embeddings = [[0.0] * 1024 for _ in batch_texts]

                # 组装元数据
                metadata_list = []
                for j, chunk in enumerate(batch):
                    link = batch_links[j] if j < len(batch_links) else {}
                    metadata_list.append({
                        "doc_id": doc_id or 0,
                        "chunk_index": chunk["chunk_index"],
                        "chunk_text": chunk["chunk_text"],
                        "entity_ids": link.get("entity_ids", []),
                        "source": chunk["source"],
                        "page": chunk.get("page", ""),
                        "doc_type": doc_type,
                    })

                # 写入 Milvus
                try:
                    ids = milvus_manager.insert(embeddings, metadata_list)
                    milvus_ids.extend(ids)
                except Exception as e:
                    logger.error(f"Milvus 写入批次失败 [{i}-{i+batch_size}]: {e}")
                    result["errors"].append(f"Milvus 写入失败: {e}")

            result["milvus_ids"] = milvus_ids
            result["status"] = "completed"

            # Step 5: MySQL 元数据记录（如果有 mysql_repo）
            if self.mysql and doc_id:
                self._save_chunks_to_mysql(doc_id, chunks, entity_links, milvus_ids)

            logger.info(
                f"文档处理完成: {file_name} "
                f"({result['total_chunks']} chunks, "
                f"{len(milvus_ids)} embeddings, "
                f"{result['entity_links_count']} entity links)"
            )

        except Exception as e:
            logger.error(f"文档处理失败: {file_name}, {e}")
            result["status"] = "error"
            result["errors"].append(str(e))

        return result

    def process_directory(
        self,
        dir_path: str,
        doc_type: str = "textbook",
        recursive: bool = True,
    ) -> list[dict]:
        """
        批量处理目录下的所有支持文件。

        Returns:
            list[dict]: 每个文件的处理结果
        """
        results = []
        files = []

        if recursive:
            for root, _, filenames in os.walk(dir_path):
                for fn in filenames:
                    if os.path.splitext(fn)[1].lower() in self.SUPPORTED_FORMATS:
                        files.append(os.path.join(root, fn))
        else:
            for fn in os.listdir(dir_path):
                fp = os.path.join(dir_path, fn)
                if os.path.isfile(fp) and os.path.splitext(fn)[1].lower() in self.SUPPORTED_FORMATS:
                    files.append(fp)

        logger.info(f"发现 {len(files)} 个支持的文件")

        for fp in files:
            result = self.process_file(fp, doc_type=doc_type)
            results.append(result)

        return results

    # 辅助方法

    def _save_chunks_to_mysql(
        self,
        doc_id: int,
        chunks: list[dict],
        entity_links: list[dict],
        milvus_ids: list[int],
    ) -> None:
        """保存文档切片元数据到 MySQL document_chunks 表"""

        try:
            with self.mysql.get_session() as sess:
                for i, chunk in enumerate(chunks):
                    link = entity_links[i] if i < len(entity_links) else {}
                    milvus_id = milvus_ids[i] if i < len(milvus_ids) else None

                    sess.execute(sa_text("""
                        INSERT INTO document_chunks
                            (document_id, chunk_index, chunk_text, char_count,
                             entity_ids, milvus_id, embedding_model, page_start, chapter)
                        VALUES
                            (:did, :cidx, :ctext, :ccnt,
                             :eids, :mid, :emodel, :page, :chapter)
                    """), {
                        "did": doc_id,
                        "cidx": chunk["chunk_index"],
                        "ctext": chunk["chunk_text"],
                        "ccnt": len(chunk["chunk_text"]),
                        "eids": json.dumps(link.get("entity_ids", [])) if link.get("entity_ids") else None,
                        "mid": milvus_id,
                        "emodel": self.llm.embed_model,
                        "page": chunk.get("page"),
                        "chapter": None,
                    })

            logger.info(f"MySQL 切片记录写入成功: doc_id={doc_id}, {len(chunks)} 条")
        except Exception as e:
            logger.warning(f"MySQL 切片记录写入失败（非致命）: {e}")

