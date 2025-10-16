import json
import asyncio
from typing import List, Dict, Any, Tuple
import logging
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from openai import AsyncOpenAI

class TrendAnalyzer:
    """趋势分析器"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(__name__)

        # 初始化Moonshot客户端
        moonshot_config = config.get('moonshot', {})
        api_key = moonshot_config.get('api_key', '')
        base_url = moonshot_config.get('base_url', 'https://api.moonshot.cn/v1')
        model = moonshot_config.get('model', 'kimi-k2-0905-preview')

        if not api_key:
            raise ValueError("Moonshot API key is required")

        self.client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url
        )
        self.model = model

        # 5大主题关键词库
        self.topic_keywords = {
            "算力 & 基础设施": {
                'keywords': [
                    'gpu', 'cuda', 'tensor', 'chip', 'nvidia', 'amd', 'intel',
                    'infrastructure', 'compute', 'cluster', 'datacenter', 'cloud',
                    'gb300', 'blackwell', 'h100', 'h200', 'a100', 'mi300',
                    'supercomputer', 'quantum', 'neuromorphic', 'edge computing',
                    'bandwidth', 'memory', 'storage', 'network', 'latency',
                    'scaling', 'efficiency', 'performance', 'throughput'
                ],
                'weight': 1.2  # 基础设施权重较高
            },
            "模型 & 架构": {
                'keywords': [
                    'model', 'architecture', 'transformer', 'attention', 'neural',
                    'sparse attention', 'continual learning', 'neuro-symbolic',
                    'small model', 'llm', 'gpt', 'claude', 'gemini', 'llama',
                    'fine-tuning', 'training', 'inference', 'parameters',
                    'scaling laws', 'emergent abilities', 'reasoning', 'alignment',
                    'multimodal', 'vision', 'language', 'speech'
                ],
                'weight': 1.1
            },
            "产品 & 商业化": {
                'keywords': [
                    'product', 'launch', 'release', 'enterprise', 'business',
                    'commercial', 'revenue', 'pricing', 'subscription', 'api',
                    'gemini enterprise', 'meta ads', 'amazon quick', 'sora',
                    'chatgpt', 'copilot', 'midjourney', 'runway', 'stability',
                    'startup', 'funding', 'investment', 'acquisition', 'ipo',
                    'market', 'competition', 'monetization', 'adoption'
                ],
                'weight': 1.0
            },
            "社区 & 教育痛点": {
                'keywords': [
                    'community', 'education', 'learning', 'tutorial', 'course',
                    'tensorflow', 'pytorch', 'keras', 'scikit-learn', 'arxiv',
                    'research', 'paper', 'publication', 'citation', 'peer review',
                    'developer', 'tool', 'library', 'framework', 'documentation',
                    'tutorial', 'course', 'bootcamp', 'workshop', 'conference',
                    'open source', 'contribution', 'collaboration'
                ],
                'weight': 0.9
            },
            "社会 & 伦理议题": {
                'keywords': [
                    'ethics', 'safety', 'bias', 'fairness', 'privacy', 'security',
                    'regulation', 'policy', 'law', 'governance', 'humanitarian',
                    'ubi', 'universal basic income', 'job displacement', 'employment',
                    'ai safety', 'alignment', 'control', 'autonomy', 'agency',
                    'narrative', 'media', 'misinformation', 'disinformation',
                    'human values', 'human rights', 'social impact', 'societal'
                ],
                'weight': 0.8
            }
        }

    async def analyze_trends(self, analyzed_news: List[Dict[str, Any]],
                        historical_data: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """分析趋势"""
        if not analyzed_news:
            return {'trends': [], 'insights': [], 'predictions': []}

        # 趋势分析
        category_trends = self._analyze_category_trends(analyzed_news)
        keyword_trends = self._extract_keyword_trends(analyzed_news)
        impact_analysis = self._analyze_impact_levels(analyzed_news)

        # 使用AI生成深度洞察
        ai_insights = await self._generate_ai_insights(analyzed_news, historical_data)

        # 生成预测
        predictions = await self._generate_predictions(analyzed_news, historical_data)

        return {
            'category_trends': category_trends,
            'keyword_trends': keyword_trends,
            'impact_analysis': impact_analysis,
            'ai_insights': ai_insights,
            'predictions': predictions,
            'analysis_date': datetime.now(),
            'total_analyzed': len(analyzed_news)
        }

    def _analyze_category_trends(self, news_items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """分析类别趋势"""
        categories = []
        time_groups = defaultdict(list)

        for item in news_items:
            analysis = item.get('analysis', {})
            category = analysis.get('category', '其他')
            timestamp = item.get('timestamp', datetime.now())

            categories.append(category)

            # 按时间分组（按天）
            date_key = timestamp.strftime('%Y-%m-%d')
            time_groups[date_key].append(category)

        # 统计各类别数量
        category_counter = Counter(categories)
        total_items = len(categories)

        # 计算趋势变化
        trend_analysis = []
        for category, count in category_counter.most_common():
            percentage = (count / total_items) * 100 if total_items > 0 else 0

            # 时间序列分析
            time_series = {}
            for date, cats in time_groups.items():
                time_series[date] = cats.count(category)

            trend_analysis.append({
                'category': category,
                'count': count,
                'percentage': round(percentage, 2),
                'time_series': time_series,
                'dominance_level': self._calculate_dominance_level(percentage)
            })

        return sorted(trend_analysis, key=lambda x: x['percentage'], reverse=True)

    def _extract_keyword_trends(self, news_items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """提取关键词趋势"""
        all_keywords = []

        # 从标题和摘要中提取关键词
        for item in news_items:
            title = item.get('title', '').lower()
            summary = item.get('summary', '').lower()
            text = f"{title} {summary}"

            # AI相关关键词
            ai_keywords = [
                'gpt', 'openai', 'claude', 'anthropic', 'google', 'microsoft',
                'nvidia', 'meta', 'apple', 'amazon', 'tesla',
                'chatgpt', 'llm', 'transformer', 'neural', 'deep learning',
                'machine learning', 'ai', 'artificial intelligence',
                'robotics', 'computer vision', 'nlp', 'automation',
                'model', 'training', 'inference', 'gpu', 'chip',
                'startup', 'funding', 'investment', 'acquisition',
                'research', 'paper', 'breakthrough', 'innovation'
            ]

            for keyword in ai_keywords:
                if keyword in text:
                    all_keywords.append(keyword)

        # 统计关键词频率
        keyword_counter = Counter(all_keywords)
        total_keywords = len(all_keywords)

        # 生成趋势
        trends = []
        for keyword, count in keyword_counter.most_common(20):  # 前20个关键词
            percentage = (count / total_keywords) * 100 if total_keywords > 0 else 0

            trends.append({
                'keyword': keyword,
                'count': count,
                'percentage': round(percentage, 2),
                'trend_strength': self._calculate_trend_strength(count, total_keywords)
            })

        return trends

    def _analyze_impact_levels(self, news_items: List[Dict[str, Any]]) -> Dict[str, Any]:
        """分析影响程度分布"""
        impact_levels = []

        for item in news_items:
            analysis = item.get('analysis', {})
            impact = analysis.get('impact_level', 'medium')
            impact_levels.append(impact)

        impact_counter = Counter(impact_levels)
        total_items = len(impact_levels)

        distribution = {}
        for level in ['high', 'medium', 'low']:
            count = impact_counter.get(level, 0)
            percentage = (count / total_items) * 100 if total_items > 0 else 0
            distribution[level] = {
                'count': count,
                'percentage': round(percentage, 2)
            }

        return {
            'distribution': distribution,
            'high_impact_count': impact_counter.get('high', 0),
            'overall_impact_score': self._calculate_overall_impact(impact_counter)
        }

    async def _generate_ai_insights(self, analyzed_news: List[Dict[str, Any]],
                                  historical_data: List[Dict[str, Any]] = None) -> List[str]:
        """使用AI生成深度洞察"""
        # 准备详细数据
        insights_data = []
        for item in analyzed_news[:15]:  # 限制输入数量以确保质量
            title = item.get('title', '')
            summary = item.get('summary', '')
            source = item.get('source', '')
            analysis = item.get('analysis', {})
            category = analysis.get('category', '')
            insight = analysis.get('insight', '')
            business_impact = analysis.get('business_impact', '')
            technical_details = analysis.get('technical_details', '')
            related_companies = analysis.get('related_companies', [])
            future_outlook = analysis.get('future_outlook', '')

            # 清理可能包含格式化字符的文本
            safe_title = title.replace('{', '').replace('}', '')
            safe_summary = summary.replace('{', '').replace('}', '')
            safe_insight = insight.replace('{', '').replace('}', '')
            safe_business_impact = business_impact.replace('{', '').replace('}', '')
            safe_technical_details = technical_details.replace('{', '').replace('}', '')
            safe_future_outlook = future_outlook.replace('{', '').replace('}', '')

            companies_str = ', '.join(related_companies) if related_companies else '暂无'

            insights_data.append(f"【{safe_title}】({source}/{category})\n摘要: {safe_summary}\n技术细节: {safe_technical_details}\n商业影响: {safe_business_impact}\n相关公司: {companies_str}\n未来展望: {safe_future_outlook}")

        # 历史背景和行业脉络
        historical_context = """
**历史发展脉络参考**：
- 2022年底：ChatGPT发布，开启大模型时代
- 2023年：GPT-4、Claude、Llama等模型相继发布，性能竞赛开始
- 2024年：模型规模竞赛白热化，企业应用成为焦点；中国新兴AI公司崛起
- 2025年：从通用智能向垂直场景转型，具身智能成为下一个风口

**中国新兴AI技术公司**：
- 阿里巴巴：通义千问、魔搭ModelScope生态、云计算整合优势
- 华为：盘古大模型、昇腾AI芯片、全栈AI能力布局
- 字节跳动：豆包大模型、AI内容创作工具、全球化战略
- 智谱AI：GLM系列、开源与商业化并重、清华学术背景
- 月之暗面：Kimi系列、长文本处理、技术差异化突破

**具身智能发展重点**：
- 技术突破：多模态融合、实时决策、物理环境交互
- 应用场景：工业机器人、服务机器人、自动驾驶、智能家居
- 竞争格局：中美技术路线差异、产业链布局、标准制定
- 投资机会：核心零部件、系统集成、应用场景落地
"""

        input_text = f"""作为顶级的AI战略分析师，请基于以下详细的AI新闻分析结果，生成3条深度战略洞察（每条300字左右）：

{chr(10).join(insights_data)}

{historical_context}

**分析要求**：
1. **技术趋势与产业变革**：深入分析当前技术突破对产业格局的深远影响，结合具体公司产品和技术路径
2. **投资机会与风险识别**：识别具体的投资赛道和机会点，同时分析潜在风险和市场泡沫
3. **中美竞争与地缘政治**：分析中美AI技术竞争格局，关注政策影响和产业链安全

**输出要求**：
- 每条洞察必须结合具体的公司、产品或技术路径
- 分析要有前瞻性，预判未来6-12个月的发展趋势
- 要有数据支撑和逻辑推理，避免泛泛而谈
- 关注中国AI企业的技术突破和市场机会
- 重点分析从大模型竞赛向具身智能的转型趋势

请以JSON数组格式返回洞察列表：
["洞察1", "洞察2", "洞察3"]

要求：
- 每条洞察300字左右，深度分析
- 必须包含具体公司名称和产品信息
- 要有明确的观点和判断
- 基于当前数据的合理推断"""

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "你是顶级的AI战略分析师，具备10年以上行业咨询经验，专注于AI产业趋势分析和技术路径研判。你擅长从复杂信息中发现别人忽视的战略机会，能够预判行业发展方向。"},
                    {"role": "user", "content": input_text}
                ],
                temperature=0.7,  # 提高创造性
                max_tokens=1500,  # 增加输出长度
                response_format={"type": "json_object"}
            )

            content = response.choices[0].message.content
            insights = json.loads(content)

            # 确保返回的是列表
            if isinstance(insights, dict) and 'insights' in insights:
                insights = insights['insights']
            elif not isinstance(insights, list):
                insights = [str(insights)]

            return insights[:3]  # 返回3条深度洞察

        except Exception as e:
            self.logger.error(f"生成AI洞察时出错: {e}")
            # 改进的备用洞察
            return [
                """全球AI产业格局：中美双强的结构性分化与融合趋势

当前，全球人工智能正经历从"通用大模型"向"垂直行业应用"的关键转型阶段。中美两国作为AI领域的双核心力量，正分别凭借不同的发展路径和优势塑造全球技术格局。

一、模型生态：美国侧重"算法创新"，中国强调"全栈协同"

美国的AI生态以算法和模型创新为核心驱动力。OpenAI、Anthropic、Google DeepMind等公司在Transformer架构优化、推理效率、智能体系统等方向保持全球领先。其优势在于：开放的科研氛围、风险资本的高容忍度，以及硅谷式的快速迭代机制。

美国AI企业更倾向于打造通用基础模型（如GPT、Claude、Gemini），并通过API生态、插件机制或Agent平台实现产业化扩散，形成以"技术中心—生态外延"为主导的创新模式。

相比之下，中国的AI发展路径更偏向于"产业融合与技术自研并行"。阿里巴巴通义千问、华为盘古、百度文心、智谱GLM等大模型体系在算法、推理和国产算力平台上同步布局。中国企业强调云计算+芯片+模型+应用的全栈式体系构建，以弥补在底层算法原创方面与美国的差距。

在产业层面，中国厂商凭借对政企、教育、医疗、制造等场景的深入理解，更注重模型的"落地价值"与"行业适配度"。


二、算力与基础设施：中国追赶，美国稳居高地

美国在算力体系上仍然领先全球。NVIDIA的GPU生态、AWS和Google Cloud的AI计算平台为美国AI创新提供了坚实底座。再加上微软与OpenAI的深度绑定，美国形成了从芯片—云—模型—应用的完整技术闭环。

中国则在这一环节加速国产替代与自主研发。华为昇腾、寒武纪、天数智芯等芯片厂商正推动国产AI算力体系建设。同时，阿里云、华为云、百度智能云等企业通过弹性算力、模型即服务（MaaS）模式快速降低中小企业进入门槛，形成差异化的"算力普惠"优势。


三、商业化与投资逻辑：美国重创新溢价，中国重落地效益

美国的AI资本市场正在从"技术驱动"向"生态驱动"演进。投资者看重企业在创新生态、开发者社区及长期用户锁定方面的潜力。例如OpenAI的ChatGPT Plus与API生态、Anthropic的Claude企业订阅模式，都体现了"高价值内容+平台整合"的盈利逻辑。

中国的AI投资更注重可持续落地。经过早期概念热潮后，资本开始回归理性，倾向支持具有产业场景支撑的AI项目。政企、金融、制造业、医疗等领域成为重点投资方向。AI厂商往往通过与政府、龙头企业合作的方式，推动大模型本地化部署与产业升级。


四、具身智能：美国引领基础研究，中国占据产业落地优势

具身智能正被认为是AI发展的下一阶段，美国与中国的竞争尤为突出。

美国在智能体算法、仿真系统、决策学习方面积累深厚。DeepMind的Gato、Tesla的Optimus、Figure AI的人形机器人项目均代表了前沿水平。美国企业的优势在于通用智能架构和复杂环境下的自适应学习能力。

中国则依托强大的制造业和供应链基础，加快具身智能的产业化。优必选、小米、华为在服务机器人与智能家居方向上推进快速应用落地；比亚迪、小鹏、华为在自动驾驶领域通过端到端训练和国产传感器实现规模化生产。

这意味着中美在具身智能领域可能形成"美主算法、中国主应用"的互补格局。"""
            ]

    async def _generate_predictions(self, analyzed_news: List[Dict[str, Any]],
                                historical_data: List[Dict[str, Any]] = None) -> List[str]:
        """生成趋势预测"""
        # 分析当前热点
        hot_categories = [item.get('analysis', {}).get('category', '') for item in analyzed_news[:10]]
        category_counter = Counter(hot_categories)

        # 准备预测数据
        prediction_data = {
            'hot_categories': dict(category_counter.most_common(5)),
            'total_news': len(analyzed_news),
            'high_impact_count': len([item for item in analyzed_news
                                if item.get('analysis', {}).get('impact_level') == 'high'])
        }

        input_text = f"""基于当前AI新闻数据分析，请生成3-4条短期趋势预测：

当前数据：
- 总新闻数：{prediction_data['total_news']}
- 高影响力新闻：{prediction_data['high_impact_count']}
- 热门类别：{prediction_data['hot_categories']}

请预测未来1-2周的AI行业趋势，以JSON数组格式返回：
["预测1", "预测2", "预测3", "预测4"]

要求：
- 基于当前数据的合理推断
- 关注技术和产业发展方向
- 预测要有具体依据
- 避免过于宽泛的预测"""

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "你是AI行业趋势预测专家，擅长基于现有数据预测短期发展趋势。"},
                    {"role": "user", "content": input_text}
                ],
                temperature=0.4,
                max_tokens=500,
                response_format={"type": "json_object"}
            )

            content = response.choices[0].message.content
            predictions = json.loads(content)

            # 确保返回的是列表
            if isinstance(predictions, dict) and 'predictions' in predictions:
                predictions = predictions['predictions']
            elif not isinstance(predictions, list):
                predictions = [str(predictions)]

            return predictions[:4]  # 最多返回4条预测

        except Exception as e:
            self.logger.error(f"生成趋势预测时出错: {e}")
            return [
                "大型模型竞赛将继续加剧，更多公司发布新模型",
                "AI应用场景将加速落地，特别是在企业服务领域",
                "监管政策将更加明确，行业合规要求提升",
                "开源生态系统将持续繁荣，促进技术普及"
            ]

    def _calculate_dominance_level(self, percentage: float) -> str:
        """计算主导程度"""
        if percentage >= 30:
            return 'dominant'
        elif percentage >= 15:
            return 'significant'
        elif percentage >= 5:
            return 'moderate'
        else:
            return 'minor'

    def _calculate_trend_strength(self, count: int, total: int) -> str:
        """计算趋势强度"""
        percentage = (count / total) * 100 if total > 0 else 0
        if percentage >= 10:
            return 'strong'
        elif percentage >= 5:
            return 'moderate'
        else:
            return 'weak'

    def _calculate_overall_impact(self, impact_counter: Counter) -> float:
        """计算整体影响分数"""
        weights = {'high': 3, 'medium': 2, 'low': 1}
        total_score = 0
        total_items = sum(impact_counter.values())

        for level, count in impact_counter.items():
            total_score += weights.get(level, 1) * count

        return round(total_score / total_items, 2) if total_items > 0 else 0

    def get_trending_topics(self, analyzed_news: List[Dict[str, Any]], limit: int = 10) -> List[Dict[str, Any]]:
        """获取热门话题"""
        # 基于分析结果提取热门话题
        topics = []

        for item in analyzed_news:
            analysis = item.get('analysis', {})
            title = item.get('title', '')
            category = analysis.get('category', '')
            impact = analysis.get('impact_level', 'medium')
            key_points = analysis.get('key_points', [])

            # 计算话题热度分数
            score = 0
            if impact == 'high':
                score += 3
            elif impact == 'medium':
                score += 2

            score += len(key_points)  # 关键要点数量

            topics.append({
                'title': title,
                'category': category,
                'score': score,
                'key_points': key_points,
                'url': item.get('url', ''),
                'source': item.get('source', ''),
                'timestamp': item.get('timestamp', datetime.now())
            })

        # 按热度排序
        return sorted(topics, key=lambda x: x['score'], reverse=True)[:limit]

    def classify_news_by_topic(self, news_item: Dict[str, Any]) -> str:
        """将新闻分类到5大主题"""
        title = news_item.get('title', '').lower()
        summary = news_item.get('summary', '').lower()
        analysis = news_item.get('analysis', {})
        analysis_summary = analysis.get('summary', '').lower()

        # 合并所有文本进行分析
        text = f"{title} {summary} {analysis_summary}"

        best_topic = "其他"
        best_score = 0

        for topic_name, topic_config in self.topic_keywords.items():
            score = 0
            keywords = topic_config['keywords']
            weight = topic_config['weight']

            # 计算关键词匹配分数
            for keyword in keywords:
                if keyword in text:
                    # 完整匹配得分更高
                    if f" {keyword} " in f" {text} ":
                        score += 2 * weight
                    else:
                        score += 1 * weight

            # 特殊短语加分
            if topic_name == "算力 & 基础设施":
                if any(phrase in text for phrase in ['cost reduction', 'performance improvement', 'efficiency', 'scaling']):
                    score += 3 * weight
            elif topic_name == "模型 & 架构":
                if any(phrase in text for phrase in ['breakthrough', 'innovation', 'new method', 'improvement']):
                    score += 3 * weight
            elif topic_name == "产品 & 商业化":
                if any(phrase in text for phrase in ['launch', 'release', 'revenue', 'investment', 'acquisition']):
                    score += 3 * weight
            elif topic_name == "社区 & 教育痛点":
                if any(phrase in text for phrase in ['learning', 'education', 'community', 'developer']):
                    score += 3 * weight
            elif topic_name == "社会 & 伦理议题":
                if any(phrase in text for phrase in ['ethics', 'safety', 'policy', 'regulation', 'social impact']):
                    score += 3 * weight

            if score > best_score:
                best_score = score
                best_topic = topic_name

        return best_topic if best_score > 0 else "其他"

    def calculate_news_value_score(self, news_item: Dict[str, Any]) -> Dict[str, Any]:
        """计算新闻价值评分和特征"""
        title = news_item.get('title', '')
        summary = news_item.get('summary', '')
        analysis = news_item.get('analysis', {})

        score = 0
        features = {
            'has_specific_data': False,
            'is_trend_turning_point': False,
            'has_counter_intuitive_insight': False,
            'is_high_impact': False,
            'involves_top_companies': False
        }

        # 1. 检查是否包含具体数据
        text = f"{title} {summary}"
        import re

        # 百分比、数字、金额等具体数据
        if re.search(r'\d+[%$€£¥]|^\d+\.\d+|cost.*\d+|revenue.*\d+|accuracy.*\d+', text):
            score += 5
            features['has_specific_data'] = True

        # 2. 检查是否是趋势拐点
        turning_point_keywords = [
            'first time', 'exceeds', 'surpasses', 'milestone', 'breakthrough',
            'paradigm shift', 'game changer', 'revolutionary', 'unprecedented',
            '首次', '突破', '超越', '里程碑', '转折点'
        ]

        if any(keyword in text.lower() for keyword in turning_point_keywords):
            score += 8
            features['is_trend_turning_point'] = True

        # 3. 检查是否具有反常识洞察
        counter_intuitive_patterns = [
            r'small.*model.*outperform.*large',
            r'less.*more.*effective',
            r'inference.*exceeds.*training',
            r'simpler.*better.*complex',
            r'counter.*intuitive',
            r'unexpected.*result'
        ]

        for pattern in counter_intuitive_patterns:
            if re.search(pattern, text.lower()):
                score += 10
                features['has_counter_intuitive_insight'] = True
                break

        # 4. 检查影响力等级
        impact_level = analysis.get('impact_level', 'medium')
        if impact_level == 'high':
            score += 4
            features['is_high_impact'] = True
        elif impact_level == 'medium':
            score += 2

        # 5. 检查是否涉及头部公司
        top_companies = ['openai', 'google', 'microsoft', 'anthropic', 'meta', 'nvidia', 'amazon', 'apple']
        related_companies = analysis.get('related_companies', [])

        for company in top_companies:
            if company in text.lower() or any(company.lower() in related_company.lower() for related_company in related_companies):
                score += 3
                features['involves_top_companies'] = True
                break

        return {
            'score': score,
            'features': features,
            'topic': self.classify_news_by_topic(news_item)
        }

    def select_top_news_by_topic(self, analyzed_news: List[Dict[str, Any]],
                                max_per_topic: int = 2, total_limit: int = 15) -> Dict[str, List[Dict[str, Any]]]:
        """按主题选择高质量新闻"""
        # 计算每条新闻的价值评分
        scored_news = []
        for news_item in analyzed_news:
            value_info = self.calculate_news_value_score(news_item)
            scored_news.append({
                'news': news_item,
                'score': value_info['score'],
                'features': value_info['features'],
                'topic': value_info['topic']
            })

        # 按主题分组
        topic_groups = {}
        for item in scored_news:
            topic = item['topic']
            if topic not in topic_groups:
                topic_groups[topic] = []
            topic_groups[topic].append(item)

        # 在每个主题内按评分排序
        for topic in topic_groups:
            topic_groups[topic].sort(key=lambda x: x['score'], reverse=True)

        # 选择新闻：每主题最多max_per_topic条，总计不超过total_limit
        selected_news = {}
        remaining_slots = total_limit

        # 首先给每个主题分配1条（如果有足够的高质量新闻）
        for topic in self.topic_keywords.keys():
            if topic in topic_groups and topic_groups[topic] and remaining_slots > 0:
                top_items = [item for item in topic_groups[topic] if item['score'] >= 5]  # 只选择质量较高的
                if top_items:
                    selected_news[topic] = [top_items[0]['news']]
                    remaining_slots -= 1

        # 分配剩余位置给评分最高的新闻
        all_remaining_items = []
        for topic, items in topic_groups.items():
            if topic in selected_news:
                # 跳过已选择的第一个
                remaining_items = items[1:max_per_topic] if len(items) > 1 else []
            else:
                remaining_items = items[:max_per_topic]
            all_remaining_items.extend(remaining_items)

        # 按评分排序
        all_remaining_items.sort(key=lambda x: x['score'], reverse=True)

        # 填充剩余位置
        for item in all_remaining_items:
            if remaining_slots <= 0:
                break

            topic = item['topic']
            if topic not in selected_news:
                selected_news[topic] = []

            if len(selected_news[topic]) < max_per_topic:
                selected_news[topic].append(item['news'])
                remaining_slots -= 1

        # 找出未被选中的新闻用于速览
        selected_titles = set()
        for items in selected_news.values():
            for news in items:
                selected_titles.add(news.get('title', ''))

        quick_news_items = []
        for item in scored_news:
            if item['news'].get('title', '') not in selected_titles and item['score'] >= 2:
                quick_news_items.append(item['news'])

        return {
            'selected_news': selected_news,
            'quick_news': quick_news_items[:5]  # 最多5条速览
        }

    def identify_daily_focal_points(self, analyzed_news: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """识别今日3大焦点"""
        scored_news = []
        for news_item in analyzed_news:
            value_info = self.calculate_news_value_score(news_item)
            scored_news.append({
                'news': news_item,
                'score': value_info['score'],
                'features': value_info['features'],
                'topic': value_info['topic']
            })

        # 按评分排序，选择前3个作为焦点
        scored_news.sort(key=lambda x: x['score'], reverse=True)

        focal_points = []
        for i, item in enumerate(scored_news[:3]):
            news = item['news']
            analysis = news.get('analysis', {})

            # 生成一句话影响描述
            impact = self._generate_one_sentence_impact(news, item['features'])

            focal_points.append({
                'title': news.get('title', ''),
                'impact': impact,
                'topic': item['topic'],
                'score': item['score'],
                'features': item['features']
            })

        return focal_points

    def _generate_one_sentence_impact(self, news_item: Dict[str, Any], features: Dict[str, bool]) -> str:
        """生成一句话影响描述"""
        title = news_item.get('title', '')
        analysis = news_item.get('analysis', {})
        business_impact = analysis.get('business_impact', '')

        # 基于特征生成影响描述
        if features['has_counter_intuitive_insight']:
            return "挑战传统认知，可能改变行业发展方向"
        elif features['is_trend_turning_point']:
            return "标志着行业发展的重要转折点"
        elif features['has_specific_data']:
            return "提供关键数据支撑，具有重要参考价值"
        elif features['is_high_impact']:
            return "对行业格局产生重大影响"
        elif features['involves_top_companies']:
            return "头部公司动作，引领市场趋势"
        else:
            # 从商业影响中提取关键信息
            if business_impact and len(business_impact) > 10:
                return business_impact[:50] + "..." if len(business_impact) > 50 else business_impact
            else:
                return "值得关注的行业发展动态"