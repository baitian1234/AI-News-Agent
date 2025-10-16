import asyncio
import aiohttp
import feedparser
import async_timeout
from datetime import datetime, timedelta
from typing import List, Dict, Any
import re
import random
import time
from bs4 import BeautifulSoup
from .base_scraper import BaseScraper

# 导入代理配置函数
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.proxy_config import get_proxy_config

class OfficialSitesScraper(BaseScraper):
    """官方网站RSS抓取器"""

    # 使用真实的浏览器User-Agent
    USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.sites = config.get('sites', [])

    async def fetch_news(self, hours_back: int = 24) -> List[Dict[str, Any]]:
        """从官方网站RSS源抓取新闻"""
        all_news = []

        headers = {
            'User-Agent': self.USER_AGENT,
            'Accept': 'application/rss+xml, application/xml, text/xml',
        }

        # 获取代理配置
        proxy_config = get_proxy_config()
        session_kwargs = {'headers': headers}
        if proxy_config.get('enabled', False):
            proxy_url = proxy_config.get('https_proxy') or proxy_config.get('http_proxy')
            if proxy_url:
                session_kwargs['proxy'] = proxy_url

        async with aiohttp.ClientSession(**session_kwargs) as session:
            tasks = []
            for site in self.sites:
                if site.get('enabled', True):
                    task = self._fetch_site_news(session, site, hours_back)
                    tasks.append(task)

            results = await asyncio.gather(*tasks, return_exceptions=True)

            for result in results:
                if isinstance(result, list):
                    all_news.extend(result)
                elif isinstance(result, Exception):
                    self.logger.error(f"抓取官网时出错: {result}")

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
        return all_news

    async def _fetch_site_news(self, session: aiohttp.ClientSession,
                            site: Dict[str, Any], hours_back: int) -> List[Dict[str, Any]]:
        """抓取单个网站的新闻"""
        site_name = site.get('name', 'Unknown')
        url = site.get('url', '')
        site_type = site.get('type', 'rss')

        if not url:
            self.logger.warning(f"网站 {site_name} 没有配置URL")
            return []

        # 添加重试机制
        max_retries = 3
        for attempt in range(max_retries):
            try:
                if site_type == 'rss':
                    return await self._fetch_rss_feed(session, site, hours_back)
                elif site_type == 'web':
                    return await self._fetch_web_content(session, site, hours_back, attempt)
                else:
                    self.logger.warning(f"不支持的网站类型: {site_type}")
                    return []

            except Exception as e:
                if attempt < max_retries - 1:
                    # 指数退避 + 随机延迟
                    delay = (2 ** attempt) + random.uniform(1, 3)
                    self.logger.warning(f"抓取网站 {site_name} 失败 (尝试 {attempt + 1}/{max_retries}): {e}, {delay:.1f}秒后重试")
                    await asyncio.sleep(delay)
                else:
                    self.logger.error(f"抓取网站 {site_name} 最终失败: {e}")
                    return []

    async def _fetch_rss_feed(self, session: aiohttp.ClientSession,
                            site: Dict[str, Any], hours_back: int) -> List[Dict[str, Any]]:
        """抓取RSS订阅源"""
        site_name = site.get('name', 'Unknown')
        url = site.get('url', '')

        try:
            async with async_timeout.timeout(30):
                async with session.get(url) as response:
                    if response.status == 200:
                        rss_content = await response.text()
                        feed = feedparser.parse(rss_content)

                        news_items = []
                        processed_count = 0
                        filtered_count = 0
                        for entry in feed.entries:
                            processed_count += 1
                            try:
                                # 解析发布时间
                                published_time = self._parse_published_time(entry, site_name, url)

                              # 检查是否包含AI相关关键词
                                title = entry.get('title', '')
                                summary = entry.get('summary', '')
                                description = entry.get('description', '')

                                combined_text = f"{title} {summary} {description}"

                                # 检查时间范围
                                if not self._is_within_timeframe(published_time, hours_back):
                                    self.logger.debug(f"条目被时间过滤: {entry.get('title', 'Unknown')}")
                                    continue

                                if not self._filter_by_keywords(combined_text, self._get_ai_keywords()):
                                    filtered_count += 1
                                    self.logger.debug(f"条目被关键词过滤: {title}")
                                    continue

                                # 构造新闻项
                                news_item = self._normalize_news_item({
                                    'title': title,
                                    'summary': self._extract_summary(summary, description, title),
                                    'url': entry.get('link', ''),
                                    'source': site_name,
                                    'timestamp': published_time,
                                    'extra': {
                                        'author': entry.get('author', ''),
                                        'tags': [tag.term for tag in entry.get('tags', [])],
                                        'site_name': site_name
                                    }
                                })

                                news_items.append(news_item)

                            except Exception as e:
                                self.logger.debug(f"处理RSS条目时出错: {e}")
                                continue

                        # 简化的日志输出
                        if len(news_items) > 0:
                            self.logger.info(f"✅ {site_name}: 找到 {len(news_items)} 篇文章")
                        else:
                            self.logger.info(f"⏭️  {site_name}: 无符合条件的文章")

                        return news_items

                    else:
                        self.logger.warning(f"❌ {site_name}: RSS获取失败 (状态码: {response.status})")
                        return []

        except Exception as e:
            self.logger.error(f"❌ {site_name}: RSS抓取失败")
            return []

    async def _fetch_web_content(self, session: aiohttp.ClientSession,
                               site: Dict[str, Any], hours_back: int, attempt: int = 0) -> List[Dict[str, Any]]:
        """抓取网页内容"""
        site_name = site.get('name', 'Unknown')
        url = site.get('url', '')

        try:
            async with async_timeout.timeout(30):
                # 更新headers以模拟真实浏览器访问
                headers = {
                    'User-Agent': self.USER_AGENT,
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                    'Accept-Language': 'en-US,en;q=0.9',
                    'Accept-Encoding': 'gzip, deflate, br',
                    'Connection': 'keep-alive',
                    'Upgrade-Insecure-Requests': '1',
                    'Sec-Fetch-Dest': 'document',
                    'Sec-Fetch-Mode': 'navigate',
                    'Sec-Fetch-Site': 'none',
                    'Cache-Control': 'max-age=0',
                    'Referer': site.get('referer', f"https://www.{site_name.lower().replace(' ', '')}.com/")
                }

                async with session.get(url, headers=headers) as response:
                    if response.status == 200:
                        html_content = await response.text()
                        soup = BeautifulSoup(html_content, 'html.parser')

                        news_items = []

                        # 根据不同网站使用不同的选择器
                        if 'openai.com' in url:
                            article_links = self._scrape_openai_articles(soup, url)
                        elif 'anthropic.com' in url:
                            article_links = self._scrape_anthropic_articles(soup, url)
                        elif 'deepmind.google' in url:
                            article_links = self._scrape_deepmind_articles(soup, url)
                        else:
                            # 通用选择器
                            article_links = self._scrape_generic_articles(soup, url)

                        for article_data in article_links[:10]:  # 限制数量
                            try:
                                article_title = article_data.get('title', '')
                                article_url = article_data.get('url', '')

                                if not article_url or not article_title:
                                    continue

                                # 检查关键词
                                if not self._filter_by_keywords(article_title, self._get_ai_keywords()):
                                    continue

                                # 尝试解析发布时间
                                published_time = self._parse_article_publish_time(article_data, site_name, url)

                                # 检查时间范围
                                if not self._is_within_timeframe(published_time, hours_back):
                                    self.logger.debug(f"文章被时间过滤: {article_title} (发布时间: {published_time})")
                                    continue

                                # 构造新闻项
                                now = datetime.now().astimezone()
                                news_item = self._normalize_news_item({
                                    'title': article_title,
                                    'summary': article_data.get('summary', f"来自 {site_name} 的最新文章"),
                                    'url': article_url,
                                    'source': site_name,
                                    'timestamp': published_time,
                                    'extra': {
                                        'site_name': site_name,
                                        'scraped_at': now,
                                        'author': article_data.get('author', ''),
                                        'publish_date': article_data.get('publish_date', ''),
                                        'original_publish_time': published_time.isoformat() if published_time else None
                                    }
                                })

                                news_items.append(news_item)

                            except Exception as e:
                                self.logger.debug(f"处理文章链接时出错: {e}")
                                continue

                        # 简化的日志输出
                        if len(news_items) > 0:
                            self.logger.info(f"✅ {site_name}: 找到 {len(news_items)} 篇文章")
                        else:
                            self.logger.info(f"⏭️  {site_name}: 无符合条件的文章")

                        return news_items

                    else:
                        self.logger.warning(f"❌ {site_name}: 网页获取失败 (状态码: {response.status})")
                        return []

        except Exception as e:
            self.logger.error(f"❌ {site_name}: 网页抓取失败")
            return []

    def _scrape_openai_articles(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, Any]]:
        """抓取OpenAI网站的文章"""
        articles = []

        # OpenAI网站的选择器 - 基于实际HTML结构
        article_selectors = [
            'a[href*="/blog/"]',
            'a[href*="/research/"]',
            'a[href*="/post/"]',
            'article a',
            '[data-testid="blog-post-card"] a',
            '.blog-post-card a',
            '.post-card a'
        ]

        all_links = []
        for selector in article_selectors:
            try:
                links = soup.select(selector)
                all_links.extend(links)
            except Exception:
                continue

        # 如果没找到，尝试更通用的方法
        if not all_links:
            # 查找包含blog、research等关键词的链接
            import re
            all_links = soup.find_all('a', href=re.compile(r'/(blog|research|post)/', re.I))

        for link in all_links:
            try:
                title = link.get_text(strip=True)
                url = link.get('href', '')

                if title and url and len(title) > 5:
                    # 确保URL是完整的
                    if url.startswith('/'):
                        url = f"https://openai.com{url}"
                    elif not url.startswith('http'):
                        url = f"{base_url.rstrip('/')}/{url.lstrip('/')}"

                    # 只保留openai.com的链接
                    if 'openai.com' in url:
                        articles.append({
                            'title': title,
                            'url': url,
                            'summary': title[:100] + '...' if len(title) > 100 else title
                        })
            except Exception:
                continue

        # 去重
        seen_urls = set()
        unique_articles = []
        for article in articles:
            if article['url'] not in seen_urls:
                seen_urls.add(article['url'])
                unique_articles.append(article)

        return unique_articles[:10]  # 限制数量

    def _scrape_anthropic_articles(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, Any]]:
        """抓取Anthropic网站的文章"""
        articles = []

        # Anthropic网站的文章选择器 - 更精确地选择文章元素
        article_selectors = [
            'a[href*="/news/"]',
            'article a',
            '[class*="card"] a[href*="/news/"]',
            '[class*="post"] a',
            '[class*="article"] a',
            'a[href*="/research/"]',
            'a[href*="/blog/"]'
        ]

        article_elements = []
        for selector in article_selectors:
            try:
                elements = soup.select(selector)
                article_elements.extend(elements)
            except Exception:
                continue

        # 如果没找到，尝试更通用的方法
        if not article_elements:
            article_elements = soup.find_all('a', href=re.compile(r'/news/|/research/|/blog/'))

        seen_urls = set()
        for element in article_elements:
            try:
                title = element.get_text(strip=True)
                url = element.get('href', '')

                if not title or not url or len(title) < 10:
                    continue

                # 确保URL是完整的
                if url.startswith('/'):
                    url = f"https://www.anthropic.com{url}"
                elif not url.startswith('http'):
                    url = f"{base_url.rstrip('/')}/{url.lstrip('/')}"

                # 避免重复
                if url in seen_urls:
                    continue
                seen_urls.add(url)

                # 只保留anthropic.com的链接
                if 'anthropic.com' not in url:
                    continue

                # 尝试从父元素或附近元素提取发布时间
                publish_date = self._extract_publish_date_from_element(element)

                articles.append({
                    'title': title,
                    'url': url,
                    'summary': title[:100] + '...' if len(title) > 100 else title,
                    'publish_date': publish_date
                })

            except Exception as e:
                self.logger.debug(f"处理Anthropic文章元素时出错: {e}")
                continue

        return articles[:10]  # 限制数量

    def _extract_publish_date_from_element(self, element) -> str:
        """从HTML元素或其父元素中提取发布时间"""
        try:
            # 常见的时间相关选择器
            time_selectors = [
                'time',
                '[datetime]',
                '[class*="date"]',
                '[class*="time"]',
                '[class*="published"]',
                '.date',
                '.time',
                '.published'
            ]

            # 首先检查元素本身
            element_text = element.get_text(strip=True)
            if element_text:
                # 检查元素文本中是否包含时间信息
                date_match = re.search(r'\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4}|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec', element_text)
                if date_match:
                    return element_text

            # 检查父元素和兄弟元素
            for parent in [element.parent, element.find_parent(['div', 'article', 'section'])]:
                if not parent:
                    continue

                # 查找时间元素
                for selector in time_selectors:
                    time_element = parent.select_one(selector)
                    if time_element:
                        # 尝试从datetime属性获取
                        datetime_attr = time_element.get('datetime', '')
                        if datetime_attr:
                            return datetime_attr

                        # 否则从文本获取
                        time_text = time_element.get_text(strip=True)
                        if time_text and any(word in time_text.lower() for word in ['2024', '2025', 'jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']):
                            return time_text

            # 如果都没找到，返回空字符串
            return ''

        except Exception:
            return ''

    def _scrape_deepmind_articles(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, Any]]:
        """抓取DeepMind网站的文章"""
        articles = []

        # DeepMind网站的文章选择器
        article_elements = soup.find_all('a', href=re.compile(r'/discover/blog/|/article/')) + \
                        soup.find_all(['h2', 'h3'], class_=re.compile(r'.*title.*'))

        for element in article_elements:
            if element.name == 'a':
                title = element.get_text(strip=True)
                url = element.get('href', '')
            else:
                # 如果是标题元素，查找附近的链接
                link = element.find('a') or element.find_parent('a')
                if link:
                    title = element.get_text(strip=True)
                    url = link.get('href', '')
                else:
                    continue

            if title and url:
                # 确保URL是完整的
                if url.startswith('/'):
                    url = f"https://deepmind.google{url}"
                elif not url.startswith('http'):
                    url = f"{base_url.rstrip('/')}/{url.lstrip('/')}"

                articles.append({
                    'title': title,
                    'url': url,
                    'summary': title[:100] + '...' if len(title) > 100 else title
                })

        return articles

    def _scrape_generic_articles(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, Any]]:
        """通用文章抓取方法"""
        articles = []

        # 通用选择器
        article_selectors = [
            'a[href*="blog"]',
            'a[href*="article"]',
            'a[href*="news"]',
            'article a',
            '.post-title a',
            '.entry-title a',
            'h2 a', 'h3 a'
        ]

        all_links = []
        for selector in article_selectors:
            links = soup.select(selector)
            all_links.extend(links)

        for link in all_links:
            title = link.get_text(strip=True)
            url = link.get('href', '')

            if title and url and len(title) > 10:  # 过滤掉太短的标题
                # 确保URL是完整的
                if url.startswith('/'):
                    url = f"{base_url.rstrip('/')}/{url.lstrip('/')}"
                elif not url.startswith('http'):
                    url = f"{base_url.rstrip('/')}/{url.lstrip('/')}"

                articles.append({
                    'title': title,
                    'url': url,
                    'summary': title[:100] + '...' if len(title) > 100 else title
                })

        return articles

    def _parse_article_publish_time(self, article_data: Dict[str, Any], site_name: str, site_url: str = '') -> datetime:
        """解析网页文章的发布时间"""
        now = datetime.now().astimezone()

        # 确定该网站的时区策略
        timezone_strategy = self.get_site_timezone(site_name, site_url)

        # 首先尝试从article_data中获取发布时间
        publish_date = article_data.get('publish_date', '')
        if publish_date:
            parsed_time = self._parse_date_string(publish_date)
            if parsed_time:
                # 应用时区转换
                normalized_time = self.normalize_timestamp(parsed_time, timezone_strategy)
                self.logger.debug(f"网页时间解析: {site_name} | 原始: {parsed_time} | 策略: {timezone_strategy} | 转换后: {normalized_time}")
                return normalized_time

        # 根据不同网站使用不同的时间估算策略
        if 'anthropic' in site_name.lower():
            # Anthropic文章通常有相对时间或具体日期
            estimated_time = now - timedelta(days=7)
        elif 'openai' in site_name.lower():
            # OpenAI文章通常在最近几周内
            estimated_time = now - timedelta(days=14)
        elif 'deepmind' in site_name.lower():
            # DeepMind文章更新频率较低
            estimated_time = now - timedelta(days=30)
        else:
            # 通用策略：假设文章在最近一周内发布
            estimated_time = now - timedelta(days=7)

        self.logger.debug(f"网页时间估算: {site_name} | 策略: {timezone_strategy} | 估算时间: {estimated_time}")
        return estimated_time

    def _parse_date_string(self, date_str: str) -> datetime:
        """尝试解析日期字符串"""
        if not date_str:
            return None

        now = datetime.now().astimezone()

        # 常见的日期格式
        date_formats = [
            '%Y-%m-%d',
            '%Y/%m/%d',
            '%d/%m/%Y',
            '%m/%d/%Y',
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%dT%H:%M:%S',
            '%Y-%m-%dT%H:%M:%SZ',
            '%d %b %Y',
            '%b %d, %Y',
            '%d %B %Y',
            '%B %d, %Y',
        ]

        for fmt in date_formats:
            try:
                dt = datetime.strptime(date_str.strip(), fmt)
                return dt.replace(tzinfo=now.tzinfo)
            except ValueError:
                continue

        # 尝试解析相对时间（如 "2 days ago", "1 week ago"）
        relative_patterns = [
            (r'(\d+)\s*day[s]?\s+ago', lambda m: now - timedelta(days=int(m.group(1)))),
            (r'(\d+)\s*week[s]?\s+ago', lambda m: now - timedelta(weeks=int(m.group(1)))),
            (r'(\d+)\s*month[s]?\s+ago', lambda m: now - timedelta(days=int(m.group(1)) * 30)),
            (r'yesterday', lambda m: now - timedelta(days=1)),
            (r'today', lambda m: now),
        ]

        for pattern, handler in relative_patterns:
            match = re.search(pattern, date_str.lower())
            if match:
                return handler(match)

        return None

    def _parse_published_time(self, entry, site_name: str = '', site_url: str = '') -> datetime:
        """解析RSS条目的发布时间"""
        now = datetime.now().astimezone()

        # 确定该网站的时区策略
        timezone_strategy = self.get_site_timezone(site_name, site_url)

        # 尝试不同的时间字段
        time_fields = ['published_parsed', 'updated_parsed']

        for field in time_fields:
            if hasattr(entry, field) and getattr(entry, field):
                try:
                    time_struct = getattr(entry, field)
                    # 解析基础时间（不含时区）
                    dt = datetime(*time_struct[:6])

                    # 根据网站时区策略进行转换
                    normalized_time = self.normalize_timestamp(dt, timezone_strategy)
                    self.logger.debug(f"RSS时间解析: {site_name} | 原始: {dt} | 策略: {timezone_strategy} | 转换后: {normalized_time}")

                    return normalized_time
                except (ValueError, TypeError) as e:
                    self.logger.debug(f"RSS时间解析失败: {site_name} | 字段: {field} | 错误: {e}")
                    continue

        # 如果无法解析，使用当前时间
        self.logger.debug(f"RSS时间解析回退到当前时间: {site_name}")
        return now

    def _extract_summary(self, summary: str, description: str, title: str) -> str:
        """提取摘要"""
        content = summary or description or ''

        if content:
            # 清理HTML标签
            content = re.sub(r'<[^>]+>', '', content)
            content = re.sub(r'&[^;]+;', '', content)  # 移除HTML实体

            # 清理空白字符
            content = re.sub(r'\s+', ' ', content).strip()

            # 截取合适长度
            if len(content) > 300:
                content = content[:300].rstrip() + '...'

            return content
        else:
            return title[:200] + ('...' if len(title) > 200 else '')

    def _get_ai_keywords(self) -> List[str]:
        """获取AI相关关键词列表"""
        return [
            'artificial intelligence', 'machine learning', 'deep learning',
            'neural network', 'AI', 'ML', 'LLM', 'GPT', 'transformer',
            'computer vision', 'NLP', 'AGI', 'robotics', 'automation',
            'openai', 'anthropic', 'claude', 'chatgpt', 'gemini', 'bard',
            '模型', '人工智能', '机器学习', '深度学习', '神经网络',
            # 新增更多关键词
            'agent', 'computer use', 'code security', 'robotics',
            'deepmind', 'google', 'alphabet', 'waymo', 'tensorflow',
            'pytorch', 'hugging face', 'transformers', 'bert', 'gpt-3', 'gpt-4',
            'dall-e', 'midjourney', 'stable diffusion', 'generative',
            'reinforcement learning', 'supervised learning', 'unsupervised',
            'natural language processing', 'computer vision', 'autonomous',
            'algorithm', 'neural network', 'deep mind', 'gemini 2.5',

            # 中文科技和创业关键词
            '科技创新', '数字化转型', '智能硬件', '自动驾驶', '大模型',
            'AIGC', '生成式AI', '算力', '芯片', '半导体', '算法',
            '数据', '云计算', '物联网', '区块链', '元宇宙', '虚拟现实',
            '增强现实', 'VR', 'AR', '混合现实', '具身智能', '机器人',

            # 中国科技公司
            '字节跳动', '阿里巴巴', '华为', 
            '小米', 'OPPO', 'vivo', '大疆', '商汤', '旷视', '依图',
            '云从',  '蔚来', '小鹏', '理想', '比亚迪',
            '智谱AI', '月之暗面', '零一万物', '深度求索', 'Minimax',
        ]