"""
数据处理模块
提供文本清洗、去重等功能
"""

from .text_cleaner import TextCleaner
from .embedding_deduplicator import EmbeddingDeduplicator

from typing import List, Dict, Any
import logging

class ProcessorManager:
    """处理器管理器"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(__name__)

        # 初始化文本清洗器
        self.text_cleaner = TextCleaner(config.get('content_filtering', {}))

        # 初始化去重器
        self.embedding_deduplicator = EmbeddingDeduplicator(config.get('deduplication', {}))

    def process_news_batch(self, news_items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """批量处理新闻数据"""
        self.logger.info(f"开始处理 {len(news_items)} 条新闻")

        # 步骤1: 文本清洗
        self.logger.info("步骤1: 文本清洗...")
        cleaned_items = self.text_cleaner.clean_news_batch(news_items)

        # 步骤2: 向量化去重
        self.logger.info("步骤2: 向量化去重...")
        deduplicated_items = self.embedding_deduplicator.deduplicate_news(cleaned_items)

        self.logger.info(f"处理完成，最终得到 {len(deduplicated_items)} 条高质量新闻")
        return deduplicated_items

    def get_similar_groups(self, news_items: List[Dict[str, Any]]) -> List[List[Dict[str, Any]]]:
        """获取相似新闻组"""
        return self.embedding_deduplicator.find_similar_groups(news_items)

__all__ = [
    'TextCleaner',
    'EmbeddingDeduplicator',
    'ProcessorManager'
]