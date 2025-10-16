import numpy as np
from sentence_transformers import SentenceTransformer
import faiss
from typing import List, Dict, Any, Tuple
import logging
from datetime import datetime
import pickle
import os

class EmbeddingDeduplicator:
    """基于向量相似度的去重器"""

    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.logger = logging.getLogger(__name__)

        # 相似度阈值
        self.similarity_threshold = self.config.get('similarity_threshold', 0.88)

        # 模型名称
        self.model_name = self.config.get('embedding_model',
            'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')

        # 初始化模型
        self._init_model()

        # 缓存目录
        self.cache_dir = self.config.get('cache_dir', 'cache')
        os.makedirs(self.cache_dir, exist_ok=True)

    def _init_model(self):
        """初始化句子嵌入模型"""
        try:
            self.model = SentenceTransformer(self.model_name)
            self.logger.info(f"已加载嵌入模型: {self.model_name}")
        except Exception as e:
            self.logger.error(f"加载嵌入模型失败: {e}")
            # 尝试使用更简单的模型
            try:
                self.model_name = 'all-MiniLM-L6-v2'
                self.model = SentenceTransformer(self.model_name)
                self.logger.info(f"已使用备用模型: {self.model_name}")
            except Exception as e2:
                self.logger.error(f"加载备用模型也失败: {e2}")
                raise

    def deduplicate_news(self, news_items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """对新闻列表进行去重"""
        if not news_items:
            return []

        self.logger.info(f"开始去重，原始新闻数量: {len(news_items)}")

        # 生成文本嵌入
        texts = self._prepare_texts(news_items)
        embeddings = self._generate_embeddings(texts)

        # 使用FAISS进行相似度搜索
        duplicates = self._find_duplicates(embeddings, self.similarity_threshold)

        # 移除重复项
        deduplicated_items = self._remove_duplicates(news_items, duplicates)

        self.logger.info(f"去重完成，剩余新闻数量: {len(deduplicated_items)}")
        return deduplicated_items

    def _prepare_texts(self, news_items: List[Dict[str, Any]]) -> List[str]:
        """准备用于嵌入的文本"""
        texts = []
        for item in news_items:
            # 组合标题和摘要作为嵌入文本
            title = item.get('title', '')
            summary = item.get('summary', '')

            # 优先使用标题，标题较短但信息密度高
            if title:
                text = title
                # 如果标题太短，添加部分摘要
                if len(title) < 50 and summary:
                    text += " " + summary[:200]
            else:
                text = summary[:300] if summary else ""

            texts.append(text.strip())

        return texts

    def _generate_embeddings(self, texts: List[str]) -> np.ndarray:
        """生成文本嵌入向量"""
        try:
            embeddings = self.model.encode(
                texts,
                batch_size=32,
                show_progress_bar=False,
                normalize_embeddings=True  # 归一化便于余弦相似度计算
            )
            return embeddings.astype('float32')
        except Exception as e:
            self.logger.error(f"生成嵌入向量时出错: {e}")
            raise

    def _find_duplicates(self, embeddings: np.ndarray, threshold: float) -> List[bool]:
        """使用FAISS查找重复项"""
        n = len(embeddings)
        if n == 0:
            return []

        try:
            # 创建FAISS索引
            dimension = embeddings.shape[1]
            index = faiss.IndexFlatIP(dimension)  # 内积索引（因为向量已归一化）
            index.add(embeddings)

            # 搜索相似的向量
            k = min(10, n)  # 每个向量搜索最多10个相似项
            similarities, indices = index.search(embeddings, k)

            # 标记重复项
            is_duplicate = [False] * n

            for i in range(n):
                if is_duplicate[i]:
                    continue

                # 查找与当前项相似的其他项
                for j in range(1, k):  # 跳过自己（索引0）
                    similar_idx = indices[i][j]
                    similarity = similarities[i][j]

                    if similarity >= threshold:
                        # 标记为重复
                        if not is_duplicate[similar_idx]:
                            is_duplicate[similar_idx] = True
                            self.logger.debug(f"发现重复: 项目 {similar_idx} 与项目 {i} 相似度 {similarity:.3f}")

            return is_duplicate

        except Exception as e:
            self.logger.error(f"使用FAISS查找重复项时出错: {e}")
            # 如果FAISS失败，使用简单的逐个比较
            return self._find_duplicates_fallback(embeddings, threshold)

    def _find_duplicates_fallback(self, embeddings: np.ndarray, threshold: float) -> List[bool]:
        """简单的逐个比较去重（备用方案）"""
        n = len(embeddings)
        is_duplicate = [False] * n

        for i in range(n):
            if is_duplicate[i]:
                continue

            for j in range(i + 1, n):
                if is_duplicate[j]:
                    continue

                # 计算余弦相似度
                similarity = np.dot(embeddings[i], embeddings[j])
                if similarity >= threshold:
                    is_duplicate[j] = True
                    self.logger.debug(f"发现重复: 项目 {j} 与项目 {i} 相似度 {similarity:.3f}")

        return is_duplicate

    def _remove_duplicates(self, news_items: List[Dict[str, Any]],
                          duplicates: List[bool]) -> List[Dict[str, Any]]:
        """移除重复的新闻项"""
        deduplicated = []

        for i, (item, is_duplicate) in enumerate(zip(news_items, duplicates)):
            if not is_duplicate:
                deduplicated.append(item)
            else:
                self.logger.debug(f"移除重复项: {item.get('title', '')[:50]}...")

        return deduplicated

    def find_similar_groups(self, news_items: List[Dict[str, Any]],
                           threshold: float = None) -> List[List[Dict[str, Any]]]:
        """查找相似新闻组（用于聚类分析）"""
        if threshold is None:
            threshold = self.similarity_threshold

        if len(news_items) < 2:
            return [[item] for item in news_items]

        texts = self._prepare_texts(news_items)
        embeddings = self._generate_embeddings(texts)

        # 使用层次聚类或简单的相似度分组
        groups = self._cluster_by_similarity(news_items, embeddings, threshold)

        return groups

    def _cluster_by_similarity(self, news_items: List[Dict[str, Any]],
                              embeddings: np.ndarray, threshold: float) -> List[List[Dict[str, Any]]]:
        """基于相似度进行聚类"""
        n = len(embeddings)
        if n == 0:
            return []

        visited = [False] * n
        groups = []

        for i in range(n):
            if visited[i]:
                continue

            # 开始新的组
            current_group = [news_items[i]]
            visited[i] = True

            # 查找所有相似的项
            for j in range(i + 1, n):
                if visited[j]:
                    continue

                similarity = np.dot(embeddings[i], embeddings[j])
                if similarity >= threshold:
                    current_group.append(news_items[j])
                    visited[j] = True

            groups.append(current_group)

        return groups

    def save_embeddings_cache(self, embeddings: np.ndarray, texts: List[str],
                             cache_key: str = None):
        """保存嵌入向量缓存"""
        if cache_key is None:
            cache_key = datetime.now().strftime('%Y%m%d_%H%M%S')

        cache_file = os.path.join(self.cache_dir, f"embeddings_{cache_key}.pkl")

        try:
            with open(cache_file, 'wb') as f:
                pickle.dump({
                    'embeddings': embeddings,
                    'texts': texts,
                    'model_name': self.model_name,
                    'timestamp': datetime.now()
                }, f)
            self.logger.info(f"已保存嵌入向量缓存: {cache_file}")
        except Exception as e:
            self.logger.error(f"保存嵌入向量缓存失败: {e}")

    def load_embeddings_cache(self, cache_key: str) -> Tuple[np.ndarray, List[str]]:
        """加载嵌入向量缓存"""
        cache_file = os.path.join(self.cache_dir, f"embeddings_{cache_key}.pkl")

        if not os.path.exists(cache_file):
            return None, None

        try:
            with open(cache_file, 'rb') as f:
                data = pickle.load(f)

            self.logger.info(f"已加载嵌入向量缓存: {cache_file}")
            return data['embeddings'], data['texts']
        except Exception as e:
            self.logger.error(f"加载嵌入向量缓存失败: {e}")
            return None, None