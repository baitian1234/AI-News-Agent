import re
import html
from typing import List, Dict, Any
import trafilatura
from html2text import html2text
import logging

class TextCleaner:
    """文本清洗器"""

    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.logger = logging.getLogger(__name__)

        # 清洗配置
        self.min_content_length = self.config.get('min_content_length', 100)
        self.max_content_length = self.config.get('max_content_length', 10000)

    def clean_news_batch(self, news_items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """批量清洗新闻"""
        cleaned_items = []

        for item in news_items:
            try:
                cleaned_item = self.clean_news_item(item)
                if cleaned_item:
                    cleaned_items.append(cleaned_item)
            except Exception as e:
                self.logger.warning(f"清洗新闻项时出错: {e}")
                continue

        self.logger.info(f"清洗前: {len(news_items)} 条，清洗后: {len(cleaned_items)} 条")
        return cleaned_items

    def clean_news_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """清洗单个新闻项"""
        cleaned_item = item.copy()

        # 清洗标题
        cleaned_item['title'] = self._clean_title(item.get('title', ''))

        # 清洗摘要
        cleaned_item['summary'] = self._clean_summary(item.get('summary', ''))

        # 验证内容长度
        title = cleaned_item['title']
        summary = cleaned_item['summary']

        if not title or len(title) < 10:
            self.logger.debug(f"标题太短或为空，跳过: {title[:50] if title else 'Empty'}")
            return None

        if not summary or len(summary) < self.min_content_length:
            self.logger.debug(f"摘要太短或为空，跳过: {summary[:50] if summary else 'Empty'}")
            return None

        if len(summary) > self.max_content_length:
            cleaned_item['summary'] = summary[:self.max_content_length] + '...'
            self.logger.debug(f"摘要过长，已截断")

        # 移除URL中的跟踪参数
        cleaned_item['url'] = self._clean_url(item.get('url', ''))

        return cleaned_item

    def _clean_title(self, title: str) -> str:
        """清洗标题"""
        if not title:
            return ""

        # 解码HTML实体
        title = html.unescape(title)

        # 移除HTML标签
        title = re.sub(r'<[^>]+>', '', title)

        # 移除多余的空白字符
        title = re.sub(r'\s+', ' ', title).strip()

        # 移除常见的标题前缀
        prefixes_to_remove = [
            r'^\[.*?\]\s*',
            r'^\d+\.\s*',
            r'^【.*?】\s*',
            r'^News:\s*',
            r'^Breaking:\s*',
        ]

        for prefix in prefixes_to_remove:
            title = re.sub(prefix, '', title, flags=re.IGNORECASE)

        # 移除特殊字符（保留中文、英文、数字、基本标点）
        title = re.sub(r'[^\w\s\u4e00-\u9fff.,!?;:()[\]{}"\'—–\-]', '', title)

        # 移除多余的空格
        title = re.sub(r'\s+', ' ', title).strip()

        return title

    def _clean_summary(self, summary: str) -> str:
        """清洗摘要"""
        if not summary:
            return ""

        # 如果是HTML内容，使用trafilatura提取正文
        if '<' in summary and '>' in summary:
            try:
                extracted = trafilatura.extract(
                    summary,
                    include_comments=False,
                    include_tables=False,
                    include_formatting=False,
                    include_links=False
                )
                if extracted:
                    summary = extracted
            except Exception as e:
                self.logger.debug(f"使用trafilatura提取正文失败: {e}")

        # 使用html2text处理剩余的HTML
        if '<' in summary and '>' in summary:
            try:
                summary = html2text(summary)
            except Exception as e:
                self.logger.debug(f"使用html2text转换失败: {e}")

        # 解码HTML实体
        summary = html.unescape(summary)

        # 移除HTML标签
        summary = re.sub(r'<[^>]+>', '', summary)

        # 移除markdown格式
        summary = re.sub(r'\*\*(.*?)\*\*', r'\1', summary)  # 粗体
        summary = re.sub(r'\*(.*?)\*', r'\1', summary)      # 斜体
        summary = re.sub(r'`(.*?)`', r'\1', summary)        # 行内代码
        summary = re.sub(r'#{1,6}\s*', '', summary)        # 标题标记
        summary = re.sub(r'[-*+]\s*', '', summary)         # 列表标记
        summary = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', summary)  # 链接

        # 移除多余空行
        summary = re.sub(r'\n\s*\n', '\n\n', summary)

        # 移除常见的垃圾文本
        junk_patterns = [
            r'click here for more information',
            r'read more at',
            r'source:.*?\.com',
            r'via\s+\w+',
            r'follow\s+us\s+on',
            r'share\s+this\s+article',
            r'click\s+here',
            r'learn\s+more',
            r'please\s+visit',
        ]

        for pattern in junk_patterns:
            summary = re.sub(pattern, '', summary, flags=re.IGNORECASE)

        # 清理空白字符
        summary = re.sub(r'\s+', ' ', summary).strip()

        # 移除重复的句子（简单的去重）
        sentences = re.split(r'[.!?]+', summary)
        unique_sentences = []
        seen = set()

        for sentence in sentences:
            sentence = sentence.strip()
            if sentence and sentence not in seen:
                unique_sentences.append(sentence)
                seen.add(sentence)

        summary = '. '.join(unique_sentences)

        # 移除特殊字符（保留中文、英文、数字、基本标点）
        summary = re.sub(r'[^\w\s\u4e00-\u9fff.,!?;:()[\]{}"''—–\-]', '', summary)

        # 最终清理
        summary = re.sub(r'\s+', ' ', summary).strip()

        return summary

    def _clean_url(self, url: str) -> str:
        """清洗URL，移除跟踪参数"""
        if not url:
            return ""

        # 移除常见的跟踪参数
        tracking_params = [
            r'[?&]utm_source=[^&]*',
            r'[?&]utm_medium=[^&]*',
            r'[?&]utm_campaign=[^&]*',
            r'[?&]utm_term=[^&]*',
            r'[?&]utm_content=[^&]*',
            r'[?&]fbclid=[^&]*',
            r'[?&]ref=[^&]*',
            r'[?&]source=[^&]*',
            r'[?&]si=[^&]*',
            r'[?&]_ga=[^&]*',
            r'[?&]_gid=[^&]*',
        ]

        for param in tracking_params:
            url = re.sub(param, '', url)

        # 移除多余的参数分隔符
        url = re.sub(r'[?&]+$', '', url)
        url = re.sub(r'[?&]{2,}', lambda m: '&' if '&' in m.group() else '?', url)

        return url

    def _is_valid_content(self, title: str, summary: str) -> bool:
        """验证内容是否有效"""
        # 检查长度
        if len(title) < 10 or len(summary) < self.min_content_length:
            return False

        # 检查是否包含足够的实质内容（非广告、非导航文本）
        content = f"{title} {summary}".lower()

        # 跳过广告或导航相关内容
        ad_keywords = [
            'advertisement', 'sponsored', 'promoted', 'ad',
            'buy now', 'shop now', 'discount', 'sale',
            'click here', 'subscribe', 'sign up'
        ]

        if any(keyword in content for keyword in ad_keywords):
            return False

        # 检查是否包含实质内容（至少有一些实质性词汇）
        substantive_words = [
            'ai', 'artificial', 'intelligence', 'machine', 'learning',
            'deep', 'neural', 'network', 'model', 'algorithm',
            'data', 'research', 'development', 'technology',
            'company', 'startup', 'investment', 'funding'
        ]

        return any(word in content for word in substantive_words)