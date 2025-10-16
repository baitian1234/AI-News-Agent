"""
数据源模块
提供从各种来源抓取AI新闻的功能
"""

from .base_scraper import BaseScraper
from .reddit_scraper import RedditScraper
from .hackernews_scraper import HackerNewsScraper
from .twitter_scraper import TwitterScraper
from .official_sites_scraper import OfficialSitesScraper

from typing import List, Dict, Any
import logging
from datetime import datetime

class DataSourceManager:
    """数据源管理器"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.scrapers = {}

        # 初始化各种抓取器
        self._init_scrapers()

    def _init_scrapers(self):
        """初始化所有抓取器"""
        data_sources_config = self.config.get('data_sources', {})

        # 初始化Reddit抓取器
        if data_sources_config.get('reddit', {}).get('enabled', False):
            self.scrapers['reddit'] = RedditScraper(data_sources_config['reddit'])
            self.logger.info("Reddit抓取器已初始化")

        # 初始化Hacker News抓取器
        if data_sources_config.get('hackernews', {}).get('enabled', False):
            self.scrapers['hackernews'] = HackerNewsScraper(data_sources_config['hackernews'])
            self.logger.info("Hacker News抓取器已初始化")

        # 初始化Twitter抓取器
        if data_sources_config.get('twitter', {}).get('enabled', False):
            self.scrapers['twitter'] = TwitterScraper(data_sources_config['twitter'])
            self.logger.info("Twitter抓取器已初始化")

        # 初始化官网抓取器
        if data_sources_config.get('official_sites', {}).get('enabled', False):
            self.scrapers['official_sites'] = OfficialSitesScraper(data_sources_config['official_sites'])
            self.logger.info("官网抓取器已初始化")

    async def fetch_all_news(self, hours_back: int = 24) -> List[Dict[str, Any]]:
        """从所有启用的数据源抓取新闻"""
        all_news = []

        for source_name, scraper in self.scrapers.items():
            try:
                self.logger.info(f"开始从 {source_name} 抓取新闻...")
                news_items = await scraper.fetch_news(hours_back)
                all_news.extend(news_items)
                self.logger.info(f"从 {source_name} 抓取到 {len(news_items)} 条新闻")
            except Exception as e:
                self.logger.error(f"从 {source_name} 抓取新闻时出错: {e}")

        # 按时间排序 - 处理时区问题
        def get_timestamp(item):
            timestamp = item.get('timestamp')
            if timestamp is None:
                return datetime.min

            # 如果timestamp没有时区信息，添加时区
            if isinstance(timestamp, datetime) and timestamp.tzinfo is None:
                return timestamp.replace(tzinfo=datetime.now().astimezone().tzinfo)
            return timestamp

        all_news.sort(key=get_timestamp, reverse=True)
        self.logger.info(f"总共抓取到 {len(all_news)} 条新闻")

        return all_news

    def get_enabled_sources(self) -> List[str]:
        """获取已启用的数据源列表"""
        return list(self.scrapers.keys())

__all__ = [
    'BaseScraper',
    'RedditScraper',
    'HackerNewsScraper',
    'TwitterScraper',
    'OfficialSitesScraper',
    'DataSourceManager'
]