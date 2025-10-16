import json
import asyncio
from typing import List, Dict, Any, Optional
import logging
from openai import AsyncOpenAI
from datetime import datetime
import os

class MoonshotSummarizer:
    """使用Moonshot API进行新闻摘要的类"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(__name__)

        # 创建调试目录
        self.debug_dir = "debug_output"
        os.makedirs(self.debug_dir, exist_ok=True)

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

        # 系统提示词
        self.system_prompt = """你是一位资深的AI行业分析师，具备深厚的商业洞察力和行业分析能力。请对每条AI新闻进行深度、全面的分析。

你的分析需要涵盖以下维度：

1. **详细摘要** (150-300字)：不仅是表面信息，更要包含背景信息、关键内容和深层含义
2. **商业影响**：评估对行业、公司、用户、竞争格局的商业价值和影响
3. **市场前景**：分析市场机会、威胁、发展趋势和潜在应用场景
4. **相关方影响**：识别涉及的公司、技术、用户群体和生态系统
5. **深度洞察**：提供前瞻性的观点和战略思考

**特别关注以下高价值特征**：
- 是否包含具体数据（成本、性能、准确率、用户数等）
- 是否属于趋势拐点（首次突破、里程碑事件、方向性变化）
- 是否具有反常识洞察（小模型超越大模型、简单方法优于复杂方法等）
- 是否涉及头部公司的重要动向

请以JSON格式返回分析结果：
{
    "category": "新闻类型",
    "summary": "详细摘要(150-300字)",
    "key_points": ["关键要点1", "关键要点2", "关键要点3", "关键要点4", "关键要点5"],
    "business_impact": "商业影响评估",
    "market_implications": "市场影响与前景",
    "future_outlook": "未来展望",
    "related_companies": ["相关公司1", "相关公司2"],
    "insight": "深度洞察(50-100字)",
    "impact_level": "high/medium/low",
    "confidence": "high/medium/low",
    "value_indicators": {
        "has_specific_data": true/false,
        "is_trend_turning_point": true/false,
        "has_counter_intuitive_insight": true/false,
        "involves_top_companies": true/false
    }
}

分析要求：
- 重点关注内容本身的价值和意义
- 深入挖掘商业价值和市场影响
- 提供具体的背景信息和行业上下文
- 分析要具有前瞻性和战略高度
- 确保信息准确，逻辑清晰
- 避免技术细节讨论，聚焦于商业和价值层面
- 特别关注能改变产业判断的高价值信息"""

    async def analyze_news_batch(self, news_items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """批量分析新闻"""
        analyzed_items = []

        # 为了避免API限制，批量处理但控制并发数
        batch_size = 5  # 每批处理5条新闻
        semaphore = asyncio.Semaphore(3)  # 最大并发数

        for i in range(0, len(news_items), batch_size):
            batch = news_items[i:i + batch_size]
            tasks = []

            for item in batch:
                task = self._analyze_single_news(semaphore, item)
                tasks.append(task)

            try:
                batch_results = await asyncio.gather(*tasks, return_exceptions=True)

                for result in batch_results:
                    if isinstance(result, dict):
                        analyzed_items.append(result)
                    elif isinstance(result, Exception):
                        self.logger.error(f"分析新闻时出错: {result}")

            except Exception as e:
                self.logger.error(f"批量分析新闻时出错: {e}")

            # 添加延迟以避免API限制
            if i + batch_size < len(news_items):
                await asyncio.sleep(1)

        self.logger.info(f"成功分析 {len(analyzed_items)} 条新闻")
        return analyzed_items

    async def _analyze_single_news(self, semaphore: asyncio.Semaphore, news_item: Dict[str, Any]) -> Dict[str, Any]:
        """分析单条新闻"""
        async with semaphore:
            try:
                # 准备输入文本
                title = news_item.get('title', '')
                summary = news_item.get('summary', '')
                source = news_item.get('source', '')
                url = news_item.get('url', '')

                self.logger.info(f"开始分析新闻: {title[:50]}...")

                # 清理可能包含格式化字符的文本
                safe_title = title.replace('{', '').replace('}', '')
                safe_summary = summary.replace('{', '').replace('}', '')
                safe_source = source.replace('{', '').replace('}', '')
                safe_url = url.replace('{', '').replace('}', '')

                input_text = f"""标题：{safe_title}
摘要：{safe_summary}
来源：{safe_source}
链接：{safe_url}

请分析这条新闻并提供结构化的分析结果。"""

                # 调用Moonshot API
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": input_text}
                    ],
                    temperature=0.5,  # 提升温度以获得更有洞察力的分析
                    max_tokens=2000,  # 增加token限制以支持更详细的分析
                    response_format={"type": "json_object"}  # 强制JSON输出
                )

                # 解析响应
                content = response.choices[0].message.content
                self.logger.info(f"AI分析完成，响应长度: {len(content)} 字符")

                # 保存原始AI响应到调试文件
                debug_info = {
                    'original_title': title,
                    'original_summary': summary,
                    'input_text': input_text,
                    'ai_response_content': content,
                    'timestamp': datetime.now().isoformat()
                }

                debug_filename = f"{self.debug_dir}/analysis_{datetime.now().strftime('%H%M%S')}_{hash(title[:50])}.json"
                with open(debug_filename, 'w', encoding='utf-8') as f:
                    json.dump(debug_info, f, ensure_ascii=False, indent=2)

                self.logger.info(f"调试信息保存到: {debug_filename}")

                analysis_result = json.loads(content)

                # 验证必要字段 (移除technical_details)
                required_fields = [
                    'category', 'summary', 'insight', 'key_points', 'impact_level',
                    'business_impact', 'market_implications', 'future_outlook',
                    'related_companies', 'confidence'
                ]
                for field in required_fields:
                    if field not in analysis_result:
                        analysis_result[field] = self._get_default_value(field)

                # 处理value_indicators字段
                if 'value_indicators' not in analysis_result:
                    analysis_result['value_indicators'] = {
                        'has_specific_data': False,
                        'is_trend_turning_point': False,
                        'has_counter_intuitive_insight': False,
                        'involves_top_companies': False
                    }
                else:
                    # 确保所有必需的指标都存在
                    indicators = analysis_result['value_indicators']
                    for indicator in ['has_specific_data', 'is_trend_turning_point',
                                    'has_counter_intuitive_insight', 'involves_top_companies']:
                        if indicator not in indicators:
                            indicators[indicator] = False

                # technical_details设为可选字段
                if 'technical_details' not in analysis_result:
                    analysis_result['technical_details'] = ''

                # 构造结果
                analyzed_item = news_item.copy()
                analyzed_item['analysis'] = analysis_result
                analyzed_item['analyzed_at'] = datetime.now()

                self.logger.info(f"新闻分析完成: {analysis_result.get('category', '未知类别')}")
                return analyzed_item

            except json.JSONDecodeError as e:
                self.logger.error(f"JSON解析失败: {e}, 原始内容: {response.choices[0].message.content}")
                # 保存错误信息
                error_debug = {
                    'error_type': 'JSON解析失败',
                    'error_message': str(e),
                    'raw_response': response.choices[0].message.content,
                    'news_title': title,
                    'timestamp': datetime.now().isoformat()
                }
                error_filename = f"{self.debug_dir}/error_json_{datetime.now().strftime('%H%M%S')}.json"
                with open(error_filename, 'w', encoding='utf-8') as f:
                    json.dump(error_debug, f, ensure_ascii=False, indent=2)
                return self._get_fallback_analysis(news_item, "JSON解析失败")

            except Exception as e:
                self.logger.error(f"分析新闻时出错: {e}")
                # 保存错误信息
                error_debug = {
                    'error_type': '分析异常',
                    'error_message': str(e),
                    'news_title': title,
                    'input_text': input_text if 'input_text' in locals() else 'N/A',
                    'timestamp': datetime.now().isoformat()
                }
                error_filename = f"{self.debug_dir}/error_general_{datetime.now().strftime('%H%M%S')}.json"
                with open(error_filename, 'w', encoding='utf-8') as f:
                    json.dump(error_debug, f, ensure_ascii=False, indent=2)
                return self._get_fallback_analysis(news_item, str(e))

    def _get_default_value(self, field: str) -> Any:
        """获取字段的默认值"""
        defaults = {
            'category': '其他',
            'summary': '暂无详细摘要',
            'insight': '暂无深度洞察',
            'key_points': [],
            'impact_level': 'medium',
            'business_impact': '暂无商业影响评估',
            'market_implications': '暂无市场影响分析',
            'future_outlook': '暂无未来展望',
            'related_companies': [],
            'confidence': 'medium'
        }
        return defaults.get(field, '')

    def _get_fallback_analysis(self, news_item: Dict[str, Any], error_msg: str) -> Dict[str, Any]:
        """获取备用分析结果"""
        title = news_item.get('title', '')

        # 简单的关键词分类
        category = '其他'
        if any(keyword in title.lower() for keyword in ['model', 'gpt', 'llm', 'ai']):
            category = '模型更新'
        elif any(keyword in title.lower() for keyword in ['funding', 'investment', 'raise', 'round']):
            category = '融资动态'
        elif any(keyword in title.lower() for keyword in ['release', 'launch', 'launches', 'product']):
            category = '产品发布'
        elif any(keyword in title.lower() for keyword in ['research', 'study', 'paper']):
            category = '研究突破'

        fallback_item = news_item.copy()
        fallback_item['analysis'] = {
            'category': category,
            'summary': news_item.get('summary', title[:100])[:200],
            'insight': f'自动分类结果，分析过程中遇到错误: {error_msg}',
            'key_points': [title[:50]],
            'impact_level': 'medium'
        }
        fallback_item['analyzed_at'] = datetime.now()
        fallback_item['analysis_error'] = error_msg

        return fallback_item

    async def generate_daily_summary(self, analyzed_news: List[Dict[str, Any]]) -> Dict[str, Any]:
        """生成每日总结"""
        self.logger.info("开始生成每日总结...")

        if not analyzed_news:
            return {
                'summary': '今日无AI相关新闻',
                'key_trends': [],
                'top_categories': [],
                'total_news': 0
            }

        # 按类别分组
        categories = {}
        for item in analyzed_news:
            analysis = item.get('analysis', {})
            category = analysis.get('category', '其他')

            if category not in categories:
                categories[category] = []
            categories[category].append(item)

        # 生成总结
        total_news = len(analyzed_news)
        top_categories = sorted(categories.items(), key=lambda x: len(x[1]), reverse=True)[:5]

        # 准备输入文本
        news_summary = []
        for category, items in top_categories:
            news_summary.append(f"{category}: {len(items)}条")
            for item in items[:3]:  # 每类最多3条
                title = item.get('title', '')
                insight = item.get('analysis', {}).get('insight', '')
                # 清理可能包含格式化字符的文本
                safe_insight = insight.replace('{', '').replace('}', '')[:30]
                news_summary.append(f"- {title[:50]}... ({safe_insight}...)")

        input_text = f"""今日AI新闻数据：
总新闻数：{total_news}
分类统计：{'; '.join(news_summary[:10])}

请基于以上信息生成一份简洁的每日总结，包括：
1. 今日整体趋势概述
2. 最重要的3个趋势
3. 值得关注的关键发展

请以JSON格式返回：
{{
    "summary": "整体趋势概述",
    "key_trends": ["趋势1", "趋势2", "趋势3"],
    "highlight": "今日最值得关注的事件",
    "outlook": "未来展望"
}}"""

        # 保存每日总结的输入文本
        debug_summary_input = {
            'input_type': 'daily_summary',
            'total_news': total_news,
            'categories': list(categories.keys()),
            'news_summary': news_summary,
            'input_text': input_text,
            'timestamp': datetime.now().isoformat()
        }

        summary_input_filename = f"{self.debug_dir}/daily_summary_input_{datetime.now().strftime('%H%M%S')}.json"
        with open(summary_input_filename, 'w', encoding='utf-8') as f:
            json.dump(debug_summary_input, f, ensure_ascii=False, indent=2)

        self.logger.info(f"每日总结输入数据保存到: {summary_input_filename}")

        try:
            self.logger.info("开始调用AI生成每日总结...")
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "你是专业的AI趋势分析师，擅长从大量信息中提炼关键趋势。"},
                    {"role": "user", "content": input_text}
                ],
                temperature=0.4,
                max_tokens=800,
                response_format={"type": "json_object"}
            )

            content = response.choices[0].message.content
            self.logger.info(f"AI每日总结响应完成，长度: {len(content)} 字符")

            # 保存每日总结的AI响应
            debug_summary_response = {
                'input_type': 'daily_summary_response',
                'ai_response_content': content,
                'timestamp': datetime.now().isoformat()
            }

            summary_response_filename = f"{self.debug_dir}/daily_summary_response_{datetime.now().strftime('%H%M%S')}.json"
            with open(summary_response_filename, 'w', encoding='utf-8') as f:
                json.dump(debug_summary_response, f, ensure_ascii=False, indent=2)

            self.logger.info(f"每日总结AI响应保存到: {summary_response_filename}")

            daily_summary = json.loads(content)

            result = {
                'summary': daily_summary.get('summary', '今日AI领域动态更新'),
                'key_trends': daily_summary.get('key_trends', []),
                'highlight': daily_summary.get('highlight', ''),
                'outlook': daily_summary.get('outlook', ''),
                'top_categories': [cat for cat, _ in top_categories],
                'total_news': total_news,
                'categories_detail': {cat: len(items) for cat, items in categories.items()}
            }

            self.logger.info("每日总结生成完成")
            return result

        except Exception as e:
            self.logger.error(f"生成每日总结时出错: {e}")

            # 保存错误信息
            error_debug = {
                'error_type': '每日总结生成失败',
                'error_message': str(e),
                'input_text': input_text,
                'ai_response': content if 'content' in locals() else 'N/A',
                'timestamp': datetime.now().isoformat()
            }

            error_filename = f"{self.debug_dir}/error_daily_summary_{datetime.now().strftime('%H%M%S')}.json"
            with open(error_filename, 'w', encoding='utf-8') as f:
                json.dump(error_debug, f, ensure_ascii=False, indent=2)

            self.logger.info(f"每日总结错误信息保存到: {error_filename}")

            return {
                'summary': f'今日共收集{total_news}条AI新闻，涵盖多个重要领域',
                'key_trends': [f"{cat}领域有{len(items)}条重要更新" for cat, items in top_categories[:3]],
                'highlight': '',
                'outlook': 'AI技术持续快速发展',
                'top_categories': [cat for cat, _ in top_categories],
                'total_news': total_news,
                'categories_detail': {cat: len(items) for cat, items in categories.items()}
            }

    async def _generate_ai_core_insights(self, context_data: Dict[str, Any]) -> Dict[str, List[str]]:
        """使用AI生成丰富的核心洞察"""
        total_news = context_data.get('total_news', 0)
        features = context_data.get('high_value_features', {})
        focal_points = context_data.get('focal_points', [])
        important_topics = context_data.get('important_topics', [])
        detailed_news_summary = context_data.get('detailed_news_summary', [])

        # 准备详细新闻摘要（新增）
        detailed_summary_text = ""
        if detailed_news_summary:
            detailed_summary_text = f"\n\n**详细新闻分析**：\n" + "\n\n".join(detailed_news_summary)

        # 准备重要话题摘要
        topics_summary = []
        for topic in important_topics:
            topics_summary.append(f"- {topic['title']} ({topic['category']})")

        # 增加历史脉络和竞争格局上下文
        historical_context = """
**历史发展脉络参考**：
- 2022年底：ChatGPT发布，开启大模型时代
- 2023年：GPT-4、Claude、Llama等模型相继发布，性能竞赛开始
- 2024年：模型规模竞赛白热化，企业应用成为焦点；中国新兴AI公司崛起
- 2025年：从通用智能向垂直场景转型，具身智能成为下一个风口

**当前竞争格局**：
**美国领先企业**：
- OpenAI：技术领先，商业化加速，企业市场布局
- Google：Gemini系列追赶，搜索和云服务整合优势
- Anthropic：Claude系列，安全和负责任AI定位
- Meta：开源策略，Llama生态系统建设
- Microsoft：Copilot整合，企业级AI服务领先
- NVIDIA：AI芯片需求激增，算力基础设施关键地位

**中国新兴AI技术公司**：
- 阿里巴巴：通义千问、魔搭ModelScope生态、云计算整合优势
- 华为：盘古大模型、昇腾AI芯片、全栈AI能力布局
- 字节跳动：豆包大模型、AI内容创作工具、全球化战略
- 智谱AI：GLM系列、开源与商业化并重、清华学术背景
- 月之暗面：Kimi系列、长文本处理、技术差异化突破

**具身智能发展现状**：
**技术趋势**：
- 从语言模型到具身模型的演进路径
- 多模态融合与实时决策能力突破
- 硬件软件协同优化趋势
- 运动控制算法关键瓶颈突破

**应用场景**：
- 工业制造：智能工厂、柔性装配、质量检测
- 家庭服务：老年护理、家务助手、儿童教育
- 医疗健康：手术机器人、康复训练、远程诊疗
- 商业服务：餐饮服务、零售导购、安全巡逻

**中美具身智能竞争**：
- 美国优势：Tesla Bot、Figure AI技术领先，风险投资活跃
- 中国优势：硬件制造基础、市场巨大、政策支持、应用场景丰富
- 竞争焦点：从大模型向具身智能转移，从纯软件向软硬结合发展

**技术发展趋势**：
- 模型架构：从规模扩张转向效率优化
- 应用场景：从通用对话向垂直专业场景渗透
- 商业模式：从API调用向企业级解决方案演进
- 监管环境：全球AI治理框架逐步形成
        """

        # 清理可能包含格式化字符的文本
        safe_detailed_summary_text = detailed_summary_text.replace('{', '').replace('}', '')
        safe_historical_context = historical_context.replace('{', '').replace('}', '')
        safe_topics_summary = [topic.replace('{', '').replace('}', '') for topic in topics_summary]

        # 确保数据类型正确
        has_specific_data = features.get('has_specific_data', 0)
        is_trend_turning_point = features.get('is_trend_turning_point', 0)
        has_counter_intuitive_insight = features.get('has_counter_intuitive_insight', 0)
        involves_top_companies = features.get('involves_top_companies', 0)

        # 调试：打印数据类型
        self.logger.debug(f"数据类型检查 - has_specific_data: {type(has_specific_data)}, value: {has_specific_data}")
        self.logger.debug(f"数据类型检查 - is_trend_turning_point: {type(is_trend_turning_point)}, value: {is_trend_turning_point}")

        # 预先处理join操作，避免在f-string中调用函数
        topics_joined = "\n".join(safe_topics_summary[:5])

        # 使用字符串拼接而不是f-string来避免格式化问题
        input_parts = []
        input_parts.append("基于今日AI新闻分析数据，结合行业发展脉络和竞争格局，请生成三类深度核心洞察，每条洞察300字左右，要求具备战略分析深度：")
        input_parts.append("")
        input_parts.append("**今日数据概况**：")
        input_parts.append(f"- 总新闻数：{total_news}条")
        input_parts.append(f"- 包含具体数据的新闻：{int(has_specific_data)}条")
        input_parts.append(f"- 趋势拐点新闻：{int(is_trend_turning_point)}条")
        input_parts.append(f"- 反常识洞察新闻：{int(has_counter_intuitive_insight)}条")
        input_parts.append(f"- 头部公司相关新闻：{int(involves_top_companies)}条")
        input_parts.append("")
        input_parts.append("**今日焦点话题**：")
        input_parts.append(topics_joined)
        input_parts.append(safe_detailed_summary_text)
        input_parts.append("")
        input_parts.append(safe_historical_context)

        input_text = "\n".join(input_parts)

        # 添加剩余的提示内容
        remaining_text = """

**请生成以下三类深度核心洞察**：

1. **✅ 趋势/机会洞察**：深度分析关键发展趋势和商业机会
   - 结合具体公司、产品、技术突破进行分析
   - 分析事件背后的驱动因素和商业逻辑
   - 预测对行业格局的中长期影响
   - 识别具体的投资机会和商业价值点

2. **⚠️ 风险/瓶颈洞察**：深度分析潜在风险和发展瓶颈
   - 分析技术发展、商业化、监管等方面的风险
   - 识别行业发展的结构性问题和挑战
   - 评估对不同参与者的潜在影响
   - 提供风险规避和应对策略建议

3. **🔮 未来信号洞察**：捕捉早期信号和长期趋势
   - 基于当前事件推演未来1-2年的发展趋势
   - 分析可能出现的商业模式创新和市场机会
   - 预测竞争格局的演变路径
   - 识别可能改变游戏规则的新兴力量

深度分析要求：
- 每条洞察300字左右，内容深入且具体
- 必须结合具体的公司、产品、技术或数据进行分析
- 关注中国新兴AI公司（阿里、华为、字节跳动、智谱AI、月之暗面）的技术突破和商业化进展
- 重点分析具身智能作为下一个风口的技术基础和市场机会
- 分析中美AI竞争从大模型向具身智能转移的新趋势
- 分析事件背后的多重因果关系和战略考量
- 结合历史发展脉络，分析当前事件在行业演进中的位置
- 提供前瞻性的战略思考和具体的判断依据
- 严格避免泛泛而谈，确保每句话都有实质内容

请以JSON格式返回：
{
    "trends": ["深度趋势洞察1", "深度趋势洞察2"],
    "risks": ["深度风险洞察1", "深度风险洞察2"],
    "signals": ["深度未来信号洞察1", "深度未来信号洞察2"]
}"""

        input_text += remaining_text

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "你是顶级的AI战略分析师，具备10年以上行业咨询经验。你不仅分析表面现象，更要深度挖掘事件背后的商业逻辑、竞争格局变化和战略意义。你的分析需要结合历史发展脉络、行业知识库和对未来的前瞻性判断。"},
                    {"role": "user", "content": input_text}
                ],
                temperature=0.7,
                max_tokens=2500,
                response_format={"type": "json_object"}
            )

            content = response.choices[0].message.content
            insights = json.loads(content)

            # 确保每类都有洞察
            for category in ['trends', 'risks', 'signals']:
                if category not in insights or not insights[category]:
                    insights[category] = [self._get_default_insight(category)]

            return insights

        except Exception as e:
            self.logger.error(f"AI生成核心洞察失败: {e}")
            # 回退到默认洞察
            return {
                'trends': [self._get_default_insight('trends')],
                'risks': [self._get_default_insight('risks')],
                'signals': [self._get_default_insight('signals')]
            }

    def _get_default_insight(self, category: str) -> str:
        """获取默认洞察内容"""
        defaults = {
            'trends': "AI技术发展呈现多元化态势，各细分领域持续创新。大型模型、边缘计算、行业应用等方向都有重要进展，技术生态日益丰富。建议关注具体应用场景的价值创造，而非仅仅追随技术热点。",
            'risks': "AI行业发展需要平衡技术创新与社会责任。数据隐私、算法公平、就业影响等问题日益凸显，需要建立健全的治理框架。投资者和企业应未雨绸缪，在追求技术突破的同时重视风险防控。",
            'signals': "AI与实体经济深度融合的趋势明显。从技术研发到产业应用的链条正在形成，新的商业模式不断涌现。建议关注传统行业的AI化改造机会，以及AI基础设施相关的长期投资价值。"
        }
        return defaults.get(category, "AI行业持续发展，值得保持关注。")