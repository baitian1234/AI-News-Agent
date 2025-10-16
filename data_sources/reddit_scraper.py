import asyncio
import aiohttp
import async_timeout
from datetime import datetime, timedelta
from typing import List, Dict, Any
import re
from urllib.parse import urljoin
from .base_scraper import BaseScraper

# 导入代理配置函数
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.proxy_config import get_proxy_config

class RedditScraper(BaseScraper):
    """Reddit 数据抓取器"""

    BASE_URL = "https://www.reddit.com"
    USER_AGENT = "AI-News-Agent/1.0"

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.subreddits = config.get('subreddits', [])
        self.limit_per_subreddit = config.get('limit_per_subreddit', 20)

    async def fetch_news(self, hours_back: int = 24) -> List[Dict[str, Any]]:
        """从Reddit抓取AI相关新闻"""
        all_news = []

        headers = {
            'User-Agent': self.USER_AGENT,
            'Accept': 'application/json',
        }

        # 获取代理配置
        proxy_config = get_proxy_config()

        # 设置代理参数
        session_kwargs = {'headers': headers}
        if proxy_config.get('enabled', False):
            proxy_url = proxy_config.get('https_proxy') or proxy_config.get('http_proxy')
            if proxy_url:
                session_kwargs['proxy'] = proxy_url
                self.logger.info(f"Reddit抓取器使用代理: {proxy_url}")

        async with aiohttp.ClientSession(**session_kwargs) as session:
            tasks = []
            for subreddit in self.subreddits:
                task = self._fetch_subreddit_news(session, subreddit, hours_back)
                tasks.append(task)

            results = await asyncio.gather(*tasks, return_exceptions=True)

            for result in results:
                if isinstance(result, list):
                    all_news.extend(result)
                elif isinstance(result, Exception):
                    self.logger.error(f"抓取Reddit时出错: {result}")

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
        return all_news[:self.limit_per_subreddit * len(self.subreddits)]

    async def _fetch_subreddit_news(self, session: aiohttp.ClientSession,
                                subreddit: str, hours_back: int) -> List[Dict[str, Any]]:
        """抓取单个subreddit的新闻"""
        url = f"{self.BASE_URL}/r/{subreddit}/hot.json"
        news_items = []

        try:
            async with async_timeout.timeout(30):
                async with session.get(url, params={'limit': self.limit_per_subreddit}) as response:
                    if response.status == 200:
                        data = await response.json()
                        posts = data.get('data', {}).get('children', [])

                        for post_data in posts:
                            post = post_data.get('data', {})

                            # 跳过置顶帖和非相关内容
                            if post.get('stickied') or post.get('over_18'):
                                continue

                            # 检查时间范围 - Reddit时间戳是UTC
                            created_time = datetime.fromtimestamp(post.get('created_utc', 0)).replace(tzinfo=datetime.now().astimezone().tzinfo)
                            if not self._is_within_timeframe(created_time, hours_back):
                                continue

                            # 检查是否包含AI相关关键词
                            title = post.get('title', '')
                            selftext = post.get('selftext', '')
                            combined_text = f"{title} {selftext}"

                            keywords = [
                                'artificial intelligence', 'machine learning', 'deep learning',
                                'neural network', 'AI', 'ML', 'LLM', 'GPT', 'transformer',
                                'computer vision', 'NLP', 'AGI', 'robotics', 'automation'
                            ]

                            if not self._filter_by_keywords(combined_text, keywords):
                                continue

                            # 构造新闻项
                            news_item = self._normalize_news_item({
                                'title': title,
                                'summary': self._extract_summary(selftext, title),
                                'url': urljoin(self.BASE_URL, post.get('permalink', '')),
                                'source': f"Reddit - r/{subreddit}",
                                'timestamp': created_time,
                                'extra': {
                                    'score': post.get('score', 0),
                                    'num_comments': post.get('num_comments', 0),
                                    'author': post.get('author', ''),
                                    'subreddit': subreddit,
                                    'post_id': post.get('id', '')
                                }
                            })

                            news_items.append(news_item)

                    else:
                        self.logger.warning(f"无法获取 {subreddit} 的数据，状态码: {response.status}")

        except Exception as e:
            self.logger.error(f"抓取 {subreddit} 时出错: {e}")

        return news_items

    def _extract_summary(self, selftext: str, title: str) -> str:
        """提取摘要"""
        # 如果有正文文本，使用前200字符
        if selftext and len(selftext.strip()) > 50:
            # 移除markdown格式
            text = re.sub(r'\*\*(.*?)\*\*', r'\1', selftext)
            text = re.sub(r'\*(.*?)\*', r'\1', text)
            text = re.sub(r'`(.*?)`', r'\1', text)
            text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)

            # 清理空白字符
            text = re.sub(r'\n+', ' ', text).strip()

            if len(text) > 300:
                text = text[:300].rstrip() + '...'

            return text
        else:
            # 使用标题作为摘要
            return title[:200] + ('...' if len(title) > 200 else '')