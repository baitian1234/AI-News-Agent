#!/usr/bin/env python3
"""
Twitter/X 数据抓取模块
使用Bearer Token进行认证，抓取AI相关推文
"""

import asyncio
import aiohttp
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from .base_scraper import BaseScraper

# 导入代理配置函数
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.proxy_config import get_proxy_config

class TwitterScraper(BaseScraper):
    """Twitter数据抓取器"""

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.config = config
        self.logger = logging.getLogger(__name__)

        # 直接使用传入的twitter配置
        self.api_key = config.get('api_key', '')
        self.api_secret = config.get('api_secret', '')
        self.access_token = config.get('access_token', '')
        self.access_token_secret = config.get('access_token_secret', '')

        # 处理Bearer Token
        raw_bearer_token = config.get('bearer_token', '')
        if raw_bearer_token:
            # 不需要URL解码，直接使用原始token
            self.bearer_token = raw_bearer_token.strip()  # 移除首尾空白
            self.logger.info(f"Bearer Token已配置，长度: {len(self.bearer_token)}")

            # 验证Bearer Token格式
            if not self.bearer_token.startswith('AAAAAAAAAAAAAAAAAAAA'):
                self.logger.warning("警告：Bearer Token 格式可能不正确，通常以 'AAAAAAAAAAAAAAAAAAAA' 开头")
            elif len(self.bearer_token) < 50:
                self.logger.warning("警告：Bearer Token 长度似乎太短")
        else:
            self.bearer_token = ''

        self.enabled = config.get('enabled', False)
        self.accounts = config.get('accounts', [])
        self.search_keywords = config.get('search_keywords', [])
        self.limit = config.get('limit', 50)

        # API基础URL
        self.base_url = "https://api.twitter.com/2"

        if self.enabled and not self.bearer_token:
            self.logger.warning("Twitter已启用但未配置Bearer Token")

        # 在调试模式下显示 Bearer Token 信息
        if self.enabled and self.bearer_token:
            self.logger.info(f"Twitter Bearer Token 已配置，长度: {len(self.bearer_token)}")
            # 验证 Bearer Token 格式（应该是Base64编码）
            if not self.bearer_token.startswith('AAAAAAAAAAAAAAAAAAAA'):
                self.logger.warning("Bearer Token 格式可能不正确，Twitter Bearer Token 通常以 'AAAAAAAAAAAAAAAAAAAA' 开头")

    async def test_bearer_token(self) -> bool:
        """测试 Bearer Token 是否有效"""
        max_retries = 3
        base_delay = 60  # 基础延迟60秒

        for attempt in range(max_retries):
            try:
                headers = {"Authorization": f"Bearer {self.bearer_token}"}

                # 获取代理配置
                proxy_config = get_proxy_config()
                session_kwargs = {'headers': headers}
                if proxy_config.get('enabled', False):
                    proxy_url = proxy_config.get('https_proxy') or proxy_config.get('http_proxy')
                    if proxy_url:
                        session_kwargs['proxy'] = proxy_url

                async with aiohttp.ClientSession(**session_kwargs) as session:
                    # 使用简单的API调用来测试Token
                    url = "https://api.twitter.com/2/users/by/username/Twitter"
                    async with session.get(url) as response:
                        if response.status == 200:
                            self.logger.info("✅ Bearer Token 验证成功！")
                            return True
                        elif response.status == 429:
                            if attempt < max_retries - 1:
                                delay = base_delay * (2 ** attempt)  # 指数退避
                                self.logger.warning(f"⚠️  API 请求限制 (429)，等待 {delay} 秒后重试... (尝试 {attempt + 1}/{max_retries})")
                                await asyncio.sleep(delay)
                                continue
                            else:
                                self.logger.warning("⚠️  API 请求限制 (429)，但 Token 有效")
                                return True  # 多次重试后仍然429，说明Token有效
                        else:
                            error_text = await response.text()
                            self.logger.error(f"❌ Bearer Token 验证失败: {response.status} - {error_text}")
                            return False
            except Exception as e:
                self.logger.error(f"❌ Bearer Token 测试时出错: {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(10)
                    continue
                return False

        return False

    async def fetch_news(self, hours_back: int = 24) -> List[Dict[str, Any]]:
        """抓取Twitter AI相关动态"""
        if not self.enabled:
            self.logger.info("Twitter数据源未启用")
            return []

        if not self.bearer_token:
            self.logger.error("Twitter Bearer Token未配置")
            return []

        try:
            self.logger.info("开始抓取Twitter数据...")

            # 首先测试 Bearer Token
            self.logger.info("验证 Bearer Token...")
            # 添加初始延迟以避免过于频繁的请求
            await asyncio.sleep(5)
            if not await self.test_bearer_token():
                self.logger.error("Bearer Token 无效，跳过 Twitter 数据抓取")
                return []

            # 串行抓取以避免速率限制 - 不再并发执行
            all_tweets = []

            # 抓取指定账号的推文
            if self.accounts:
                self.logger.info("开始抓取账号推文...")
                account_tweets = await self._fetch_account_tweets(hours_back)
                all_tweets.extend(account_tweets)

            # 添加账号和搜索之间的延迟
            if self.accounts and self.search_keywords:
                self.logger.info("账号抓取完成，等待30秒后开始关键词搜索...")
                await asyncio.sleep(30)

            # 抓取关键词搜索结果
            if self.search_keywords:
                self.logger.info("开始抓取关键词搜索结果...")
                search_tweets = await self._fetch_search_tweets(hours_back)
                all_tweets.extend(search_tweets)

            if not all_tweets:
                self.logger.warning("未获取到任何推文")
                return []

            # 按时间排序 - 确保timestamp是datetime对象
            all_tweets.sort(key=lambda x: x.get('timestamp', datetime.min), reverse=True)

            # 限制数量
            final_tweets = all_tweets[:self.limit]

            self.logger.info(f"Twitter抓取完成，获得 {len(final_tweets)} 条推文")
            return final_tweets

        except Exception as e:
            self.logger.error(f"Twitter数据抓取失败: {e}")
            return []

    async def _fetch_account_tweets(self, hours_back: int) -> List[Dict[str, Any]]:
        """抓取指定账号的最新推文"""
        tweets = []
        headers = {"Authorization": f"Bearer {self.bearer_token}"}

        # 获取代理配置
        proxy_config = get_proxy_config()
        session_kwargs = {'headers': headers}
        if proxy_config.get('enabled', False):
            proxy_url = proxy_config.get('https_proxy') or proxy_config.get('http_proxy')
            if proxy_url:
                session_kwargs['proxy'] = proxy_url
                self.logger.info(f"Twitter抓取器使用代理: {proxy_url}")

        try:
            async with aiohttp.ClientSession(**session_kwargs) as session:
                for i, account in enumerate(self.accounts):
                    try:
                        # 账号间添加更长的延迟
                        if i > 0:
                            await asyncio.sleep(10)

                        # 获取用户ID
                        user_id = await self._get_user_id(session, account)
                        if not user_id:
                            continue

                        # 获取用户推文
                        account_tweets = await self._get_user_tweets(session, user_id, hours_back)
                        tweets.extend(account_tweets)

                    except Exception as e:
                        self.logger.error(f"抓取账号 {account} 的推文失败: {e}")
                        continue

        except Exception as e:
            self.logger.error(f"抓取账号推文时出错: {e}")

        return tweets

    async def _fetch_search_tweets(self, hours_back: int) -> List[Dict[str, Any]]:
        """抓取关键词搜索结果"""
        tweets = []
        headers = {"Authorization": f"Bearer {self.bearer_token}"}

        # 获取代理配置
        proxy_config = get_proxy_config()
        session_kwargs = {'headers': headers}
        if proxy_config.get('enabled', False):
            proxy_url = proxy_config.get('https_proxy') or proxy_config.get('http_proxy')
            if proxy_url:
                session_kwargs['proxy'] = proxy_url

        try:
            async with aiohttp.ClientSession(**session_kwargs) as session:
                for i, keyword in enumerate(self.search_keywords):
                    try:
                        # 关键词间添加更长的延迟
                        if i > 0:
                            await asyncio.sleep(10)

                        search_tweets = await self._search_tweets_by_keyword(session, keyword, hours_back)
                        tweets.extend(search_tweets)

                    except Exception as e:
                        self.logger.error(f"搜索关键词 {keyword} 失败: {e}")
                        continue

        except Exception as e:
            self.logger.error(f"关键词搜索时出错: {e}")

        return tweets

    async def _get_user_id(self, session: aiohttp.ClientSession, username: str) -> Optional[str]:
        """获取用户ID"""
        try:
            url = f"{self.base_url}/users/by/username/{username}"
            params = {
                "user.fields": "id,username,name,description,public_metrics"
            }

            # 添加更长的延迟以避免 429 错误
            await asyncio.sleep(5)

            # 调试信息：打印请求详情
            self.logger.debug(f"请求URL: {url}")
            self.logger.debug(f"请求参数: {params}")
            self.logger.debug(f"Authorization Header: Bearer {self.bearer_token[:20]}...")  # 只显示前20个字符

            async with session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get("data", {}).get("id")
                else:
                    self.logger.error(f"获取用户 {username} ID失败: {response.status}")
                    return None

        except Exception as e:
            self.logger.error(f"获取用户ID时出错: {e}")
            return None

    async def _get_user_tweets(self, session: aiohttp.ClientSession, user_id: str, hours_back: int) -> List[Dict[str, Any]]:
        """获取用户推文"""
        tweets = []

        try:
            # 构建搜索查询
            query = f"from:{user_id}"

            url = f"{self.base_url}/tweets/search/recent"
            # 确保 max_results 在 10-100 范围内
            per_user_limit = max(10, min(100, self.limit // len(self.accounts) if self.accounts else 10))
            params = {
                "query": query,
                "tweet.fields": "created_at,author_id,public_metrics,context_annotations",
                "max_results": per_user_limit
            }

            # 添加更长的延迟以避免 429 错误
            await asyncio.sleep(5)

            async with session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()

                    for tweet_data in data.get("data", []):
                        tweet = self._parse_tweet_data(tweet_data, "account")
                        if tweet:
                            tweets.append(tweet)
                else:
                    error_text = await response.text()
                    self.logger.error(f"获取用户推文失败: {response.status} - {error_text}")

        except Exception as e:
            self.logger.error(f"获取用户推文时出错: {e}")

        return tweets

    async def _search_tweets_by_keyword(self, session: aiohttp.ClientSession, keyword: str, hours_back: int) -> List[Dict[str, Any]]:
        """根据关键词搜索推文"""
        tweets = []

        try:
            # 构建搜索查询
            query = f"{keyword} -is:retweet lang:en OR lang:zh"

            url = f"{self.base_url}/tweets/search/recent"
            # 确保 max_results 在 10-100 范围内
            per_keyword_limit = max(10, min(100, self.limit // len(self.search_keywords) if self.search_keywords else 10))
            params = {
                "query": query,
                "tweet.fields": "created_at,author_id,public_metrics,context_annotations",
                "max_results": per_keyword_limit
            }

            # 添加更长的延迟以避免 429 错误
            await asyncio.sleep(5)

            async with session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()

                    for tweet_data in data.get("data", []):
                        tweet = self._parse_tweet_data(tweet_data, "search", keyword)
                        if tweet:
                            tweets.append(tweet)
                else:
                    error_text = await response.text()
                    self.logger.error(f"关键词搜索失败: {response.status} - {error_text}")

        except Exception as e:
            self.logger.error(f"关键词搜索时出错: {e}")

        return tweets

    def _parse_tweet_data(self, tweet_data: Dict[str, Any], source_type: str, keyword: str = None) -> Optional[Dict[str, Any]]:
        """解析推文数据"""
        try:
            tweet_id = tweet_data.get("id", "")
            text = tweet_data.get("text", "")
            author_id = tweet_data.get("author_id", "")
            created_at = tweet_data.get("created_at", "")
            public_metrics = tweet_data.get("public_metrics", {})

            if not text or not created_at:
                return None

            # 解析时间 - 处理时区问题
            if created_at.endswith('Z'):
                # UTC时间，转换为datetime对象
                timestamp = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
            else:
                # 尝试直接解析
                timestamp = datetime.fromisoformat(created_at)

            # 确保比较时使用UTC时间
            now_utc = datetime.now().astimezone()

            # 检查时间范围
            hours_diff = (now_utc - timestamp).total_seconds() / 3600
            if hours_diff > 24:  # Twitter API最多只支持最近7天的搜索
                return None

            # 清理推文文本
            cleaned_text = self._clean_tweet_text(text)

            # 构建URL
            tweet_url = f"https://twitter.com/i/web/status/{tweet_id}"

            return {
                "title": cleaned_text[:100] + "..." if len(cleaned_text) > 100 else cleaned_text,
                "summary": cleaned_text,
                "url": tweet_url,
                "source": f"Twitter ({source_type})",
                "source_type": "twitter",
                "timestamp": timestamp,
                "author": author_id,
                "engagement": {
                    "retweet_count": public_metrics.get("retweet_count", 0),
                    "like_count": public_metrics.get("like_count", 0),
                    "reply_count": public_metrics.get("reply_count", 0)
                },
                "metadata": {
                    "tweet_id": tweet_id,
                    "keyword": keyword if source_type == "search" else None,
                    "source_type": source_type
                }
            }

        except Exception as e:
            self.logger.error(f"解析推文数据时出错: {e}")
            return None

    def _clean_tweet_text(self, text: str) -> str:
        """清理推文文本"""
        import re

        # 移除URL
        text = re.sub(r'https?://\S+', '', text)

        # 移除@提及
        text = re.sub(r'@\w+', '', text)

        # 移除多余的空白字符
        text = re.sub(r'\s+', ' ', text).strip()

        return text

    def get_source_info(self) -> Dict[str, Any]:
        """获取数据源信息"""
        return {
            "name": "Twitter/X",
            "enabled": self.enabled,
            "accounts_count": len(self.accounts) if self.accounts else 0,
            "keywords_count": len(self.search_keywords) if self.search_keywords else 0,
            "limit": self.limit,
            "configured_accounts": self.accounts[:5] if self.accounts else [],  # 只显示前5个
            "configured_keywords": self.search_keywords[:5] if self.search_keywords else []  # 只显示前5个
        }