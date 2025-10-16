import asyncio
import aiohttp
import async_timeout
from datetime import datetime, timedelta
from typing import List, Dict, Any
import re
from .base_scraper import BaseScraper

# 导入代理配置函数
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.proxy_config import get_proxy_config

class HackerNewsScraper(BaseScraper):
    """Hacker News 数据抓取器"""

    BASE_URL = "https://hacker-news.firebaseio.com/v0"
    USER_AGENT = "AI-News-Agent/1.0"

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.limit = config.get('limit', 50)
        self.min_score = config.get('min_score', 10)  # 最低分数阈值

    async def fetch_news(self, hours_back: int = 24) -> List[Dict[str, Any]]:
        """从Hacker News抓取AI相关新闻"""
        headers = {'User-Agent': self.USER_AGENT}

        # 获取代理配置
        proxy_config = get_proxy_config()
        session_kwargs = {'headers': headers}
        if proxy_config.get('enabled', False):
            proxy_url = proxy_config.get('https_proxy') or proxy_config.get('http_proxy')
            if proxy_url:
                session_kwargs['proxy'] = proxy_url
                self.logger.info(f"HackerNews抓取器使用代理: {proxy_url}")

        async with aiohttp.ClientSession(**session_kwargs) as session:
            try:
                # 获取最新故事ID列表
                async with async_timeout.timeout(30):
                    async with session.get(f"{self.BASE_URL}/newstories.json") as response:
                        if response.status == 200:
                            story_ids = await response.json()
                        else:
                            self.logger.error(f"无法获取Hacker News故事列表，状态码: {response.status}")
                            return []

                # 限制处理的数量
                story_ids = story_ids[:self.limit * 2]  # 获取更多以确保有足够的相关内容

                # 并发获取故事详情
                tasks = []
                for story_id in story_ids:
                    task = self._fetch_story_details(session, story_id, hours_back)
                    tasks.append(task)

                results = await asyncio.gather(*tasks, return_exceptions=True)

                news_items = []
                for result in results:
                    if isinstance(result, dict):
                        news_items.append(result)
                    elif isinstance(result, Exception):
                        self.logger.debug(f"获取故事详情时出错: {result}")

                # 按分数和时间排序 - 处理时区问题
                def get_sort_key(item):
                    timestamp = item.get('timestamp')
                    if timestamp is None:
                        timestamp = datetime.min

                    # 如果timestamp没有时区信息，添加时区
                    if isinstance(timestamp, datetime) and timestamp.tzinfo is None:
                        timestamp = timestamp.replace(tzinfo=datetime.now().astimezone().tzinfo)

                    return (item['extra'].get('score', 0), timestamp)

                news_items.sort(key=get_sort_key, reverse=True)
                return news_items[:self.limit]

            except Exception as e:
                self.logger.error(f"抓取Hacker News时出错: {e}")
                return []

    async def _fetch_story_details(self, session: aiohttp.ClientSession,
                                 story_id: int, hours_back: int) -> Dict[str, Any]:
        """获取单个故事的详情"""
        try:
            async with async_timeout.timeout(10):
                async with session.get(f"{self.BASE_URL}/item/{story_id}.json") as response:
                    if response.status == 200:
                        story = await response.json()

                        # 跳过非故事类型
                        if story.get('type') != 'story':
                            return None

                        # 检查分数阈值
                        score = story.get('score', 0)
                        if score < self.min_score:
                            return None

                        # 检查时间范围 - HackerNews时间戳是UTC
                        timestamp = datetime.fromtimestamp(story.get('time', 0)).replace(tzinfo=datetime.now().astimezone().tzinfo)
                        if not self._is_within_timeframe(timestamp, hours_back):
                            return None

                        # 检查是否包含AI相关关键词
                        title = story.get('title', '')
                        text = story.get('text', '')
                        url = story.get('url', '')

                        combined_text = f"{title} {text} {url}"

                        keywords = [
                            'artificial intelligence', 'machine learning', 'deep learning',
                            'neural network', 'AI', 'ML', 'LLM', 'GPT', 'transformer',
                            'computer vision', 'NLP', 'AGI', 'robotics', 'automation',
                            'openai', 'anthropic', 'claude', 'chatgpt', 'gemini', 'bard'
                        ]

                        if not self._filter_by_keywords(combined_text, keywords):
                            return None

                        # 构造新闻项
                        news_item = self._normalize_news_item({
                            'title': title,
                            'summary': self._extract_summary(text, title, url),
                            'url': url if url else f"https://news.ycombinator.com/item?id={story_id}",
                            'source': "Hacker News",
                            'timestamp': timestamp,
                            'extra': {
                                'score': score,
                                'num_comments': story.get('descendants', 0),
                                'author': story.get('by', ''),
                                'story_id': story_id,
                                'has_url': bool(url)
                            }
                        })

                        return news_item

        except Exception as e:
            self.logger.debug(f"获取故事 {story_id} 详情时出错: {e}")
            return None

    def _extract_summary(self, text: str, title: str, url: str) -> str:
        """提取摘要"""
        if text and len(text.strip()) > 50:
            # 清理HTML标签
            text = re.sub(r'<[^>]+>', '', text)

            # 移除多余空白
            text = re.sub(r'\s+', ' ', text).strip()

            # 截取合适长度
            if len(text) > 300:
                text = text[:300].rstrip() + '...'

            return text
        else:
            # 尝试从URL中提取域名信息
            domain = self._extract_domain(url) if url else ''
            summary = title[:200] + ('...' if len(title) > 200 else '')

            if domain:
                summary += f"\n来源: {domain}"

            return summary

    def _extract_domain(self, url: str) -> str:
        """从URL提取域名"""
        import re
        match = re.search(r'https?://([^/]+)', url)
        if match:
            return match.group(1)
        return ''