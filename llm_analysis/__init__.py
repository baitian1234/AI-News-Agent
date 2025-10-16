"""
LLM分析模块
提供新闻摘要、趋势分析等功能
"""

from .summarizer import MoonshotSummarizer
from .trend_analyzer import TrendAnalyzer

from typing import List, Dict, Any
import logging
import json
from datetime import datetime

class LLMAnalysisManager:
    """LLM分析管理器"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(__name__)

        # 初始化组件
        self.summarizer = MoonshotSummarizer(config)
        self.trend_analyzer = TrendAnalyzer(config)

    async def analyze_news(self, news_items: List[Dict[str, Any]],
                          historical_data: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """完整的新闻分析流程"""
        if not news_items:
            return {
                'analyzed_news': [],
                'daily_summary': {},
                'trend_analysis': {},
                'metadata': {
                    'total_input': 0,
                    'analysis_time': datetime.now(),
                    'success_rate': 0
                }
            }

        self.logger.info(f"开始分析 {len(news_items)} 条新闻")

        try:
            # 步骤1: 新闻摘要和分析
            self.logger.info("步骤1: 新闻摘要和分析...")
            analyzed_news = await self.summarizer.analyze_news_batch(news_items)

            # 步骤2: 生成每日总结
            self.logger.info("步骤2: 生成每日总结...")
            daily_summary = await self.summarizer.generate_daily_summary(analyzed_news)

            # 步骤3: 趋势分析
            self.logger.info("步骤3: 趋势分析...")
            trend_analysis = await self.trend_analyzer.analyze_trends(analyzed_news, historical_data)

            # 获取热门话题
            trending_topics = self.trend_analyzer.get_trending_topics(analyzed_news)

            # 计算成功率
            successful_analyses = len([item for item in analyzed_news if 'analysis_error' not in item])
            success_rate = (successful_analyses / len(news_items)) * 100 if news_items else 0

            result = {
                'analyzed_news': analyzed_news,
                'daily_summary': daily_summary,
                'trend_analysis': trend_analysis,
                'trending_topics': trending_topics,
                'metadata': {
                    'total_input': len(news_items),
                    'successful_analyses': successful_analyses,
                    'success_rate': round(success_rate, 2),
                    'analysis_time': datetime.now(),
                    'categories_found': len(set(item.get('analysis', {}).get('category', '') for item in analyzed_news))
                }
            }

            self.logger.info(f"分析完成: 成功 {successful_analyses}/{len(news_items)} 条，成功率 {success_rate:.1f}%")
            return result

        except Exception as e:
            self.logger.error(f"新闻分析过程中出错: {e}")
            # 返回基础分析结果
            return {
                'analyzed_news': [],
                'daily_summary': {
                    'summary': f'分析过程中遇到错误: {str(e)}',
                    'key_trends': [],
                    'total_news': len(news_items)
                },
                'trend_analysis': {},
                'trending_topics': [],
                'metadata': {
                    'total_input': len(news_items),
                    'successful_analyses': 0,
                    'success_rate': 0,
                    'analysis_time': datetime.now(),
                    'error': str(e)
                }
            }

    def save_analysis_results(self, results: Dict[str, Any], file_path: str):
        """保存分析结果"""
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2, default=str)
            self.logger.info(f"分析结果已保存到: {file_path}")
        except Exception as e:
            self.logger.error(f"保存分析结果时出错: {e}")

    def load_analysis_results(self, file_path: str) -> Dict[str, Any]:
        """加载历史分析结果"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                results = json.load(f)
            self.logger.info(f"已加载历史分析结果: {file_path}")
            return results
        except Exception as e:
            self.logger.error(f"加载分析结果时出错: {e}")
            return {}

    def get_analysis_statistics(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """获取分析统计信息"""
        metadata = results.get('metadata', {})
        analyzed_news = results.get('analyzed_news', [])
        daily_summary = results.get('daily_summary', {})
        trend_analysis = results.get('trend_analysis', {})

        # 统计类别分布
        categories = {}
        for item in analyzed_news:
            category = item.get('analysis', {}).get('category', '其他')
            categories[category] = categories.get(category, 0) + 1

        # 统计影响程度分布
        impact_levels = {}
        for item in analyzed_news:
            impact = item.get('analysis', {}).get('impact_level', 'medium')
            impact_levels[impact] = impact_levels.get(impact, 0) + 1

        return {
            'basic_stats': {
                'total_news': metadata.get('total_input', 0),
                'successful_analyses': metadata.get('successful_analyses', 0),
                'success_rate': metadata.get('success_rate', 0),
                'categories_found': len(categories),
                'analysis_time': metadata.get('analysis_time')
            },
            'category_distribution': categories,
            'impact_distribution': impact_levels,
            'daily_summary_stats': {
                'trends_count': len(daily_summary.get('key_trends', [])),
                'categories_count': len(daily_summary.get('top_categories', [])),
                'total_news_summary': daily_summary.get('total_news', 0)
            },
            'trend_stats': {
                'categories_analyzed': len(trend_analysis.get('category_trends', [])),
                'keywords_analyzed': len(trend_analysis.get('keyword_trends', [])),
                'insights_generated': len(trend_analysis.get('ai_insights', [])),
                'predictions_made': len(trend_analysis.get('predictions', []))
            }
        }

__all__ = [
    'MoonshotSummarizer',
    'TrendAnalyzer',
    'LLMAnalysisManager'
]