"""
LLM 客户端 — 兼容 OpenAI 接口规范

支持：
- Chat Completion
- Embedding（文本向量化）
- 自动重试与错误处理
"""

import logging
import os
import time
from typing import Optional
from openai import OpenAI
import httpx

logger = logging.getLogger(__name__)


class LLMClient:
    """
    LLM 客户端（兼容 OpenAI 接口）

    用法：
        client = LLMClient(api_base="https://api.deepseek.com/v1", api_key="sk-xxx")
        answer = client.chat([{"role": "user", "content": "什么是麻黄汤？"}])
        embedding = client.embed("中药麻黄")
    """

    DEFAULT_CHAT_MODEL = "deepseek-chat"
    DEFAULT_EMBED_MODEL = "text-embedding-v4"
    MAX_RETRIES = 3
    RETRY_DELAY = 1.0

    def __init__(
        self,
        api_base: str = "https://api.deepseek.com/v1",
        api_key: str = "",
        chat_model: Optional[str] = None,
        embed_model: Optional[str] = None,
        embed_api_base: Optional[str] = None,
        embed_api_key: Optional[str] = None,
        timeout: int = 60,
    ):
        """
        初始化 LLM 客户端。

        Args:
            api_base: Chat API 地址（兼容 OpenAI 协议）
            api_key: Chat API 密钥
            chat_model: Chat 模型名称
            embed_model: Embedding 模型名称
            embed_api_base: Embedding API 地址（独立端点，默认同 api_base）
            embed_api_key: Embedding API 密钥（默认同 api_key）
            timeout: 请求超时（秒）
        """
        self.api_base = api_base.rstrip("/")
        self.api_key = api_key
        self.chat_model = chat_model or self.DEFAULT_CHAT_MODEL
        self.embed_model = embed_model or self.DEFAULT_EMBED_MODEL

        # Embedding 独立端点
        self.embed_api_base = (embed_api_base or api_base).rstrip("/")
        self.embed_api_key = embed_api_key or api_key

        # 本地 Embedding 模型
        # - "hash:N"  → sklearn HashingVectorizer（N维，低质量，零依赖）
        # - "local:name" → sentence-transformers 本地模型（高质量，需 GPU/CPU）
        self._local_embed_model = None
        self._local_embed_dim = 768

        if self.embed_model.startswith("hash:"):
            dim = int(self.embed_model.split(":")[1]) if ":" in self.embed_model[5:] else 768
            from sklearn.feature_extraction.text import HashingVectorizer
            import jieba
            self._local_embed_model = HashingVectorizer(
                n_features=dim, analyzer='char_wb', ngram_range=(1, 3), alternate_sign=False)
            self._local_tokenizer = lambda text: ' '.join(jieba.cut(text))
            self._local_embed_dim = dim
            logger.info(f"本地 Hash Embedding 已就绪 (dim={dim})，基于 jieba 分词 + 字符 ngram")

        elif self.embed_model.startswith("local:"):
            model_name = self.embed_model.split(":", 1)[1]
            model_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
                os.path.abspath(__file__)))), "..", "model", model_name)
            model_path = os.path.normpath(model_path)
            if not os.path.isdir(model_path):
                # 尝试在 backend/model/ 下查找
                model_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
                    os.path.abspath(__file__)))), "model", model_name)
                model_path = os.path.normpath(model_path)
            logger.info(f"加载本地 Embedding 模型: {model_path}")
            from sentence_transformers import SentenceTransformer
            self._local_embed_model = SentenceTransformer(model_path)
            self._local_embed_dim = self._local_embed_model.get_sentence_embedding_dimension()
            self._local_tokenizer = None  # sentence-transformers 自带 tokenizer
            logger.info(f"本地 BGE Embedding 模型已就绪 (dim={self._local_embed_dim}, path={model_path})")

        # Chat 客户端
        http_client = httpx.Client(timeout=timeout)
        self.client = OpenAI(
            base_url=self.api_base,
            api_key=self.api_key,
            http_client=http_client,
        )

        # Embedding 客户端（远程端点，仅无本地模型时使用）
        if not self._local_embed_model:
            if self.embed_api_base != self.api_base or self.embed_api_key != self.api_key:
                embed_http = httpx.Client(timeout=timeout)
                self.embed_client = OpenAI(
                    base_url=self.embed_api_base,
                    api_key=self.embed_api_key,
                    http_client=embed_http,
            )
        else:
            self.embed_client = self.client

        logger.info(f"LLM Client: chat={self.chat_model}@{self.api_base}, embed={self.embed_model}@{self.embed_api_base}")

    # Chat Completion

    def chat(
        self,
        messages: list[dict],
        model: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 2048,
        **kwargs,
    ) -> str:
        """
        普通对话（非流式）。

        Args:
            messages: 消息列表 [{"role": "system/user/assistant", "content": "..."}]
            model: 模型名称
            temperature: 温度（越低越确定）
            max_tokens: 最大输出 token 数

        Returns:
            str: 模型回复文本
        """
        for attempt in range(self.MAX_RETRIES):
            try:
                response = self.client.chat.completions.create(
                    model=model or self.chat_model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    **kwargs,
                )
                return response.choices[0].message.content

            except Exception as e:
                logger.warning(f"LLM Chat 失败 (attempt {attempt + 1}/{self.MAX_RETRIES}): {e}")
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(self.RETRY_DELAY * (2 ** attempt))
                else:
                    raise RuntimeError(f"LLM Chat 调用失败: {e}") from e

        return ""  # unreachable

    # Embedding

    def embed(self, text: str, model: Optional[str] = None) -> list[float]:
        """文本向量化。本地模型优先，否则走远程 API。"""
        if self._local_embed_model:
            if self._local_tokenizer:  # hash model
                tokenized = self._local_tokenizer(text)
                v = self._local_embed_model.transform([tokenized]).toarray()[0]
            else:  # sentence-transformers model
                v = self._local_embed_model.encode(text, normalize_embeddings=True)
            return v.tolist()

        try:
            response = self.embed_client.embeddings.create(
                model=model or self.embed_model,
                input=text,
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"Embedding 失败: {e}")
            raise

    def embed_batch(
        self,
        texts: list[str],
        model: Optional[str] = None,
        batch_size: int = 20,
    ) -> list[list[float]]:
        """
        文本批量向量化。

        Args:
            texts: 文本列表
            model: Embedding 模型
            batch_size: 每批数量（避免 API 限流）

        Returns:
            list[list[float]]: 向量列表
        """
        # 本地模型
        if self._local_embed_model:
            if self._local_tokenizer:  # hash model
                tokenized = [self._local_tokenizer(t) for t in texts]
                v = self._local_embed_model.transform(tokenized).toarray()
            else:  # sentence-transformers model
                v = self._local_embed_model.encode(
                    texts, normalize_embeddings=True,
                    batch_size=batch_size, show_progress_bar=True
                )
            return v.tolist()

        # 远程 API
        all_embeddings = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            try:
                response = self.embed_client.embeddings.create(
                    model=model or self.embed_model,
                    input=batch,
                )
                embeddings = [d.embedding for d in response.data]
                all_embeddings.extend(embeddings)

                if i + batch_size < len(texts):
                    time.sleep(0.5)

            except Exception as e:
                logger.error(f"批量 Embedding 失败 (batch {i // batch_size}): {e}")
                raise

        logger.info(f"批量 Embedding 完成: {len(all_embeddings)} 条向量")
        return all_embeddings

