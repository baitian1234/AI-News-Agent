from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any, Optional
import logging

class BaseScraper(ABC):
    """数据抓取基类"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)

    @abstractmethod
    async def fetch_news(self, hours_back: int = 24) -> List[Dict[str, Any]]:
        """
        抓取新闻

        Args:
            hours_back: 抓取多少小时内的新闻

        Returns:
            新闻列表，每个元素包含:
            - title: 标题
            - summary: 摘要
            - url: 链接
            - source: 来源
            - timestamp: 时间戳
            - extra: 额外信息
        """
        pass

    def _is_within_timeframe(self, timestamp: datetime, hours_back: int = 24) -> bool:
        """检查时间戳是否在指定时间范围内"""
        now = datetime.now().astimezone()

        # 如果timestamp没有时区信息，假设为UTC
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=now.tzinfo)

        cutoff_time = now - timedelta(hours=hours_back)
        return timestamp >= cutoff_time

    def _normalize_news_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """标准化新闻项格式"""
        return {
            'title': item.get('title', '').strip(),
            'summary': item.get('summary', '').strip(),
            'url': item.get('url', ''),
            'source': item.get('source', ''),
            'timestamp': item.get('timestamp', datetime.now()),
            'extra': item.get('extra', {})
        }

    def _filter_by_keywords(self, text: str, keywords: List[str]) -> bool:
        """根据关键词过滤内容"""
        text_lower = text.lower()
        return any(keyword.lower() in text_lower for keyword in keywords)

    def get_site_timezone(self, site_name: str, url: str = '') -> str:
        """根据网站来源确定时区策略"""
        # 中文网站列表（使用北京时间）
        chinese_sites = ['虎嗅', '极客公园', '36氪', '钛媒体', '虎嗅网', 'geekpark', 'huxiu', '36kr', 'tmtpost']

        # 国外网站列表（使用UTC）
        western_sites = ['reddit', 'hackernews', 'openai', 'anthropic', 'deepmind',
                        'ycombinator', 'medium', 'news.ycombinator']

        site_name_lower = site_name.lower()
        url_lower = url.lower()

        # 优先检查明确的中文网站
        if any(ch_name in site_name_lower or ch_name in url_lower for ch_name in chinese_sites):
            return 'beijing'  # 直接使用北京时间

        # 检查国外科技网站
        if any(w_name in site_name_lower or w_name in url_lower for w_name in western_sites):
            return 'utc'  # RSS时间是UTC，需要转换

        # 默认策略：对于未知网站，假设为UTC（国外网站占多数）
        return 'utc'

    def normalize_timestamp(self, raw_time: datetime, timezone_strategy: str) -> datetime:
        """将时间统一转换为北京时间用于过滤"""
        beijing_tz = datetime.now().astimezone().tzinfo

        if timezone_strategy == 'beijing':
            # 已经是北京时间，直接添加时区信息
            return raw_time.replace(tzinfo=beijing_tz)
        elif timezone_strategy == 'utc':
            # RSS时间是UTC，转换为北京时间
            utc_time = raw_time.replace(tzinfo=timezone.utc)
            return utc_time.astimezone(beijing_tz)
        else:
            # 默认按UTC处理
            utc_time = raw_time.replace(tzinfo=timezone.utc)
            return utc_time.astimezone(beijing_tz)

