import os
from datetime import datetime
from typing import List, Dict, Any
import logging
from jinja2 import Template

class ReportGenerator:
    """AI新闻报告生成器"""

    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.logger = logging.getLogger(__name__)

        # 报告配置
        self.report_config = self.config.get('report', {})
        self.template_style = self.report_config.get('template_style', 'daily')
        self.include_sources = self.report_config.get('include_sources', True)
        self.include_timestamps = self.report_config.get('include_timestamps', True)
        self.language = self.report_config.get('language', 'zh')

    async def generate_daily_report(self, analysis_results: Dict[str, Any]) -> str:
        """生成每日AI新闻报告"""
        try:
            # 准备压缩后的报告数据
            report_data = await self._prepare_compressed_report_data(analysis_results)

            # 选择新的压缩模板
            template = self._get_compressed_report_template()

            # 渲染报告
            report = template.render(**report_data)

            self.logger.info("每日AI新闻压缩报告生成完成")
            return report

        except Exception as e:
            self.logger.error(f"生成每日报告时出错: {e}")
            return self._get_error_report(str(e))

    async def _prepare_compressed_report_data(self, analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        """准备压缩报告数据"""
        from .trend_analyzer import TrendAnalyzer

        analyzed_news = analysis_results.get('analyzed_news', [])
        daily_summary = analysis_results.get('daily_summary', {})
        metadata = analysis_results.get('metadata', {})

        # 初始化趋势分析器
        trend_analyzer = TrendAnalyzer(self.config)

        # 1. 识别今日3大焦点
        focal_points = trend_analyzer.identify_daily_focal_points(analyzed_news)

        # 2. 选择高质量新闻（按主题聚类）
        selection_result = trend_analyzer.select_top_news_by_topic(analyzed_news)
        selected_news = selection_result['selected_news']
        quick_news = selection_result['quick_news']

        # 3. 生成核心洞察（基于AI的洞察 + 趋势分析）
        core_insights = await self._generate_core_insights(analyzed_news, focal_points)

        # 当前时间
        now = datetime.now()
        report_date = now.strftime('%Y-%m-%d')
        report_time = now.strftime('%H:%M:%S')

        return {
            'report_date': report_date,
            'report_time': report_time,
            'focal_points': focal_points,
            'core_insights': core_insights,
            'selected_news': selected_news,
            'quick_news': quick_news,
            'total_news_count': len(analyzed_news),
            'selected_count': sum(len(items) for items in selected_news.values()),
            'quick_count': len(quick_news),
            'include_sources': self.include_sources,
            'metadata': metadata
        }

    async def _generate_core_insights(self, analyzed_news: List[Dict[str, Any]],
                              focal_points: List[Dict[str, Any]]) -> Dict[str, List[str]]:
        """生成核心洞察（使用AI增强）"""
        if not analyzed_news:
            return {
                'trends': ['今日新闻数据不足，无法生成深度洞察'],
                'risks': ['信息获取受限，建议关注明日动态'],
                'signals': ['行业发展仍在持续，保持关注']
            }

        # 统计高价值新闻的特征
        high_value_features = {
            'has_specific_data': 0,
            'is_trend_turning_point': 0,
            'has_counter_intuitive_insight': 0,
            'involves_top_companies': 0
        }

        total_news = len(analyzed_news)
        important_topics = []
        detailed_news_summary = []

        for news_item in analyzed_news:
            title = news_item.get('title', '')
            summary = news_item.get('summary', '')
            source = news_item.get('source', '')
            url = news_item.get('url', '')
            analysis = news_item.get('analysis', {})
            value_indicators = analysis.get('value_indicators', {})

            for feature in high_value_features:
                if value_indicators.get(feature, False):
                    high_value_features[feature] += 1

            # 清理可能包含格式化字符的文本
            safe_title = title.replace('{', '').replace('}', '')
            safe_summary = summary.replace('{', '').replace('}', '')
            safe_source = source.replace('{', '').replace('}', '')
            safe_url = url.replace('{', '').replace('}', '')

            # 收集详细新闻信息用于AI分析
            business_impact = analysis.get('business_impact', '').replace('{', '').replace('}', '')
            technical_details = analysis.get('technical_details', '').replace('{', '').replace('}', '')
            market_implications = analysis.get('market_implications', '').replace('{', '').replace('}', '')
            future_outlook = analysis.get('future_outlook', '').replace('{', '').replace('}', '')
            related_companies = analysis.get('related_companies', [])
            companies_str = ', '.join(related_companies) if related_companies else '暂无'

            # 构建详细新闻摘要
            detailed_news_summary.append(
                f"【{safe_title}】({safe_source})\n"
                f"摘要: {safe_summary}\n"
                f"技术细节: {technical_details}\n"
                f"商业影响: {business_impact}\n"
                f"市场影响: {market_implications}\n"
                f"相关公司: {companies_str}\n"
                f"未来展望: {future_outlook}"
            )

            # 收集重要话题信息
            if analysis.get('impact_level') == 'high':
                important_topics.append({
                    'title': safe_title,
                    'summary': safe_summary,
                    'business_impact': business_impact,
                    'category': analysis.get('category', ''),
                    'related_companies': companies_str,
                    'technical_details': technical_details
                })

        # 准备AI生成洞察的输入数据
        context_data = {
            'total_news': total_news,
            'high_value_features': high_value_features,
            'focal_points': focal_points[:3],
            'important_topics': important_topics[:5],
            'detailed_news_summary': detailed_news_summary[:10]  # 增加详细新闻摘要
        }

        # 使用AI生成丰富的核心洞察
        try:
            from .summarizer import MoonshotSummarizer
            ai_summarizer = MoonshotSummarizer(self.config)

            insights = await ai_summarizer._generate_ai_core_insights(context_data)
            return insights

        except Exception as e:
            self.logger.error(f"AI生成核心洞察失败: {e}")
            # 回退到基础洞察生成
            return self._generate_basic_insights(high_value_features, focal_points, total_news)

    def _generate_basic_insights(self, high_value_features: Dict[str, int],
                                focal_points: List[Dict[str, Any]], total_news: int) -> Dict[str, List[str]]:
        """生成基础洞察（备用方案）"""
        insights = {
            'trends': [],
            'risks': [],
            'signals': []
        }

        # ✅ 趋势洞察
        if high_value_features['is_trend_turning_point'] > 0:
            insights['trends'].append(f"检测到 {high_value_features['is_trend_turning_point']} 个趋势拐点，行业可能进入新发展阶段。这通常意味着技术路径或市场格局的重大转变，需要密切关注后续发展动向。")

        if high_value_features['has_counter_intuitive_insight'] > 0:
            insights['trends'].append("发现反常识洞察，传统认知正被挑战。这种'意料之外'的发现往往预示着行业范式的转移，可能带来颠覆性的创新机会。")

        if focal_points:
            insights['trends'].append(f"今日焦点：{focal_points[0]['topic']}领域最受关注。该领域的活跃度提升反映了市场需求或技术突破，值得投入更多资源进行深入研究和布局。")

        # ⚠️ 风险洞察
        if high_value_features['involves_top_companies'] > total_news * 0.7:
            insights['risks'].append("头部公司主导趋势加剧，行业集中度提升。虽然大公司投入加速了技术发展，但也可能导致创新多样性减少，中小企业面临更大的竞争压力。需要警惕垄断风险和对创新生态的潜在负面影响。")

        if high_value_features['has_specific_data'] < total_news * 0.3:
            insights['risks'].append("数据支撑不足，需警惕信息泡沫。缺乏量化指标可能导致对技术进展的过度乐观或悲观评估，建议在决策时寻求更多实证数据支撑，避免基于炒作做出错误判断。")

        # 🔮 未来信号
        if high_value_features['has_specific_data'] > total_news * 0.5:
            insights['signals'].append("量化指标增多，行业成熟度提升。随着更多具体数据的出现，AI行业正在从概念阶段走向规模化应用，这为理性投资和战略规划提供了更好的基础。")

        insights['signals'].append("技术创新持续加速，商业化程度加深。技术突破与应用落地的结合日益紧密，预示着AI正在从实验室走向现实场景，为各行业的数字化转型提供强劲动力。")

        # 确保每类洞察至少有一条
        for category in insights:
            if not insights[category]:
                if category == 'trends':
                    insights[category] = ["技术发展保持稳定态势，各项创新持续推进。虽然缺乏突破性进展，但持续的技术积累为未来发展奠定了坚实基础。"]
                elif category == 'risks':
                    insights[category] = ["需关注潜在的过度炒作风险，理性评估技术发展阶段。建议投资者和企业保持清醒认识，避免盲目跟风，注重长期价值创造。"]
                elif category == 'signals':
                    insights[category] = ["新的应用场景正在涌现，市场机会不断拓展。随着技术成熟度提升，AI在更多垂直领域的应用潜力逐步释放，值得持续关注。"]

        return insights

    def _prepare_report_data(self, analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        """准备报告数据"""
        analyzed_news = analysis_results.get('analyzed_news', [])
        daily_summary = analysis_results.get('daily_summary', {})
        trend_analysis = analysis_results.get('trend_analysis', {})
        trending_topics = analysis_results.get('trending_topics', [])
        metadata = analysis_results.get('metadata', {})

        # 当前时间
        now = datetime.now()
        report_date = now.strftime('%Y-%m-%d')
        report_time = now.strftime('%H:%M:%S')

        # 提取关键词
        keywords = self._extract_keywords(analyzed_news)

        # 按类别组织新闻
        categorized_news = self._organize_news_by_category(analyzed_news)

        # 格式化趋势分析
        formatted_trends = self._format_trend_analysis(trend_analysis)

        # 格式化热门话题
        formatted_topics = self._format_trending_topics(trending_topics)

        return {
            'report_date': report_date,
            'report_time': report_time,
            'keywords': keywords,
            'total_news': len(analyzed_news),
            'successful_analyses': metadata.get('successful_analyses', 0),
            'success_rate': metadata.get('success_rate', 0),
            'daily_summary': daily_summary,
            'categorized_news': categorized_news,
            'trend_analysis': formatted_trends,
            'trending_topics': formatted_topics,
            'include_sources': self.include_sources,
            'include_timestamps': self.include_timestamps,
            'metadata': metadata
        }

    def _extract_keywords(self, analyzed_news: List[Dict[str, Any]]) -> List[str]:
        """提取关键词"""
        all_keywords = set()

        for item in analyzed_news:
            title = item.get('title', '').lower()
            summary = item.get('summary', '').lower()
            text = f"{title} {summary}"

            # AI相关关键词
            ai_keywords = [
                'gpt', 'openai', 'claude', 'anthropic', 'google', 'microsoft',
                'nvidia', 'meta', 'apple', 'amazon', 'tesla',
                'chatgpt', 'llm', 'transformer', 'neural', 'deep learning',
                'machine learning', 'ai', 'artificial intelligence',
                'robotics', 'computer vision', 'nlp', 'automation'
            ]

            for keyword in ai_keywords:
                if keyword in text:
                    all_keywords.add(keyword)

        # 选择前10个关键词
        return sorted(list(all_keywords))[:10]

    def _organize_news_by_category(self, analyzed_news: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """按类别组织新闻"""
        categories = {}

        for item in analyzed_news:
            analysis = item.get('analysis', {})
            category = analysis.get('category', '其他')

            if category not in categories:
                categories[category] = []

            categories[category].append(item)

        # 按时间排序每个类别中的新闻 - 处理时区问题
        def get_timestamp(item):
            timestamp = item.get('timestamp')
            if timestamp is None:
                return datetime.now().astimezone()

            # 如果timestamp没有时区信息，添加时区
            if isinstance(timestamp, datetime) and timestamp.tzinfo is None:
                return timestamp.replace(tzinfo=datetime.now().astimezone().tzinfo)
            return timestamp

        for category in categories:
            categories[category].sort(key=get_timestamp, reverse=True)

        return categories

    def _format_trend_analysis(self, trend_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """格式化趋势分析"""
        formatted = {
            'category_trends': trend_analysis.get('category_trends', [])[:5],
            'keyword_trends': trend_analysis.get('keyword_trends', [])[:10],
            'ai_insights': trend_analysis.get('ai_insights', []),
            'predictions': trend_analysis.get('predictions', []),
            'impact_analysis': trend_analysis.get('impact_analysis', {})
        }

        return formatted

    def _format_trending_topics(self, trending_topics: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """格式化热门话题"""
        return trending_topics[:8]  # 最多显示8个热门话题

    def _get_daily_report_template(self) -> Template:
        """获取每日报告模板"""
        template_str = """
# 🧠 AI 情报日报 · {{ report_date }}

---

## 🔍 今日关键词
> {{ keywords|join(' · ') }}

---

## 📊 今日概览

- **收集新闻**: {{ total_news }} 条
- **成功分析**: {{ successful_analyses }} 条
- **分析成功率**: {{ success_rate|round(1) }}%

{% if daily_summary.summary %}

## 💡 今日核心洞察

{{ daily_summary.summary }}

{% if daily_summary.highlight %}
### 🎯 今日焦点
> {{ daily_summary.highlight }}
{% endif %}

{% if daily_summary.key_trends %}
### 🔥 主要趋势
{% for trend in daily_summary.key_trends %}
- {{ trend }}
{% endfor %}
{% endif %}

{% if daily_summary.outlook %}
### 🚀 展望
{{ daily_summary.outlook }}
{% endif %}

{% endif %}

{% for category, news_items in categorized_news.items() %}
{% if news_items %}
## 📰 {{ category }}

{% for item in news_items[:5] %}
- **{{ item.title }}**
  {% if item.analysis.summary %}> {{ item.analysis.summary }}{% endif %}

  {% if item.analysis.key_points %}
  **关键要点**: {{ item.analysis.key_points|join('； ') }}
  {% endif %}

  {% if item.analysis.business_impact and item.analysis.business_impact != '暂无商业影响评估' %}
  **💼 商业影响**: {{ item.analysis.business_impact }}
  {% endif %}

  {% if item.analysis.related_companies and item.analysis.related_companies %}
  **🏢 相关公司**: {{ item.analysis.related_companies|join(', ') }}
  {% endif %}

  {% if include_sources %}_来源: {{ item.source }}{% if item.url %} - [查看原文]({{ item.url }}){% endif %}_{% endif %}

{% endfor %}

{% if news_items|length > 5 %}
*还有 {{ news_items|length - 5 }} 条相关新闻...*
{% endif %}

{% endif %}
{% endfor %}

{% if trending_topics %}

## 🌟 热门话题

{% for topic in trending_topics[:5] %}
### {{ loop.index }}. {{ topic.title }}
- **类别**: {{ topic.category }}
- **热度分数**: {{ topic.score }}
{% if topic.key_points %}
- **关键要点**: {{ topic.key_points|join('； ') }}
{% endif %}
{% if include_sources %}- **来源**: {{ topic.source }}{% if topic.url %} - [查看原文]({{ topic.url }}){% endif %}{% endif %}

{% endfor %}

{% endif %}

{% if trend_analysis.ai_insights %}

## 🎯 深度洞察

{% for insight in trend_analysis.ai_insights %}
{{ loop.index }}. {{ insight }}
{% endfor %}

{% endif %}

{% if trend_analysis.predictions %}

## 🔮 趋势预测

{% for prediction in trend_analysis.predictions %}
{{ loop.index }}. {{ prediction }}
{% endfor %}

{% endif %}

---

## 📈 影响力分析

{% if trend_analysis.impact_analysis.distribution %}
- **高影响力**: {{ trend_analysis.impact_analysis.distribution.high.count }} 条 ({{ trend_analysis.impact_analysis.distribution.high.percentage|round(1) }}%)
- **中影响力**: {{ trend_analysis.impact_analysis.distribution.medium.count }} 条 ({{ trend_analysis.impact_analysis.distribution.medium.percentage|round(1) }}%)
- **低影响力**: {{ trend_analysis.impact_analysis.distribution.low.count }} 条 ({{ trend_analysis.impact_analysis.distribution.low.percentage|round(1) }}%)
{% endif %}

{% if trend_analysis.category_trends %}

### 📊 类别分布
{% for trend in trend_analysis.category_trends[:5] %}
- **{{ trend.category }}**: {{ trend.count }} 条 ({{ trend.percentage|round(1) }}%)
{% endfor %}
{% endif %}

---

{% if include_sources %}

## 📡 数据来源

Reddit · Hacker News · AI公司官网 · 技术博客

{% endif %}

**报告生成时间**: {{ report_date }} {{ report_time }}

_🤖 本报告由 AI News Agent 自动生成 | 数据来源: 全球AI领域资讯_

---

{% if metadata %}
## 📋 技术信息

- **分析模型**: Kimi-K2-0905-Preview
- **处理时间**: {{ metadata.analysis_time }}
- **数据时效**: 过去24小时
- **自动分类**: 智能识别
- **趋势预测**: AI驱动分析
{% endif %}
        """

        return Template(template_str)

    def _get_compressed_report_template(self) -> Template:
        """获取压缩报告模板"""
        template_str = """
# 🧠 AI 情报日报 · {{ report_date }}

---

## 🎯 今日三大焦点
{% for point in focal_points[:3] %}
- **{{ point.title }}** → {{ point.impact }}
{% endfor %}

## 💡 核心洞察
{% if core_insights.trends %}
### ✅ 趋势/机会
{% for insight in core_insights.trends[:1] %}
{{ insight }}
{% endfor %}
{% endif %}

{% if core_insights.risks %}
### ⚠️ 风险/瓶颈
{% for insight in core_insights.risks[:1] %}
{{ insight }}
{% endfor %}
{% endif %}

{% if core_insights.signals %}
### 🔮 未来信号
{% for insight in core_insights.signals[:1] %}
{{ insight }}
{% endfor %}
{% endif %}

## 📰 精选动态

{% for topic_name, news_items in selected_news.items() %}
{% if news_items %}
### {{ topic_name }}
{% for item in news_items[:2] %}
- **{{ item.title }}**
  {% if item.analysis.summary %}> {{ item.analysis.summary }}{% endif %}

  {% if item.analysis.business_impact and item.analysis.business_impact != '暂无商业影响评估' %}
  **💼 商业影响**: {{ item.analysis.business_impact }}
  {% endif %}

  {% if item.analysis.related_companies and item.analysis.related_companies %}
  **🏢 相关公司**: {{ item.analysis.related_companies[:3]|join(', ') }}
  {% endif %}

  {% if include_sources %}_来源: {{ item.source }}{% if item.url %} - [查看原文]({{ item.url }}){% endif %}_{% endif %}

{% endfor %}
{% endif %}
{% endfor %}

{% if quick_news %}

### 🚀 今日速览
{% for item in quick_news %}
- • {{ item.title }}
  {% if include_sources %}({{ item.source }}){% endif %}
{% endfor %}
{% endif %}

---

## 📊 数据概览
- **原始新闻**: {{ total_news_count }} 条
- **精选条目**: {{ selected_count }} 条
- **速览条目**: {{ quick_count }} 条
- **压缩率**: {{ ((total_news_count - selected_count - quick_count) / total_news_count * 100)|round(1) }}%

{% if include_sources %}

## 📡 数据来源

Reddit · Hacker News · AI公司官网 · 技术博客
{% endif %}

**报告生成时间**: {{ report_date }} {{ report_time }}

_🤖 本报告由 AI News Agent 智能压缩生成 | 阅读时间约5分钟_

---
        """

        return Template(template_str)

    def _get_error_report(self, error_msg: str) -> str:
        """生成错误报告"""
        return f"""# 🧠 AI 情报日报 · {datetime.now().strftime('%Y-%m-%d')}

---

## ⚠️ 报告生成失败

抱歉，今日的AI新闻报告生成过程中遇到了错误。

**错误信息**: {error_msg}

请检查系统配置或联系管理员。

---

_报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}_"""

    def save_report(self, report_content: str, file_path: str) -> bool:
        """保存报告到文件"""
        try:
            # 确保目录存在
            os.makedirs(os.path.dirname(file_path), exist_ok=True)

            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(report_content)

            self.logger.info(f"报告已保存到: {file_path}")
            return True

        except Exception as e:
            self.logger.error(f"保存报告时出错: {e}")
            return False

    def generate_summary_report(self, analysis_results: List[Dict[str, Any]]) -> str:
        """生成汇总报告（用于多日汇总）"""
        try:
            # 准备汇总数据
            total_news = sum(len(result.get('analyzed_news', [])) for result in analysis_results)
            total_analyses = sum(result.get('metadata', {}).get('successful_analyses', 0) for result in analysis_results)

            # 提取所有趋势
            all_insights = []
            all_predictions = []
            all_categories = {}

            for result in analysis_results:
                trend_analysis = result.get('trend_analysis', {})
                all_insights.extend(trend_analysis.get('ai_insights', []))
                all_predictions.extend(trend_analysis.get('predictions', []))

                # 统计类别
                for item in result.get('analyzed_news', []):
                    category = item.get('analysis', {}).get('category', '其他')
                    all_categories[category] = all_categories.get(category, 0) + 1

            # 生成汇总报告
            template_str = """
# 🧠 AI 情报汇总报告

---

## 📊 汇总统计

- **总新闻数**: {{ total_news }} 条
- **成功分析**: {{ total_analyses }} 条
- **分析天数**: {{ days_count }} 天

## 🏆 热门类别

{% for category, count in top_categories %}
- **{{ category }}**: {{ count }} 条
{% endfor %}

## 💡 关键洞察

{% for insight in top_insights %}
{{ loop.index }}. {{ insight }}
{% endfor %}

## 🔮 趋势预测

{% for prediction in top_predictions %}
{{ loop.index }}. {{ prediction }}
{% endfor %}

---

_汇总报告生成时间: {{ generation_time }}_
            """

            template = Template(template_str)
            report = template.render(
                total_news=total_news,
                total_analyses=total_analyses,
                days_count=len(analysis_results),
                top_categories=sorted(all_categories.items(), key=lambda x: x[1], reverse=True)[:10],
                top_insights=all_insights[:15],
                top_predictions=all_predictions[:10],
                generation_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            )

            return report

        except Exception as e:
            self.logger.error(f"生成汇总报告时出错: {e}")
            return f"汇总报告生成失败: {str(e)}"

    def get_report_filename(self, date_str: str = None, prefix: str = "ai_news_report") -> str:
        """生成报告文件名"""
        if date_str is None:
            date_str = datetime.now().strftime('%Y-%m-%d')

        return f"{prefix}_{date_str}.md"