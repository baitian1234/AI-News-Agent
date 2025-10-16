#!/usr/bin/env python3
"""
专门调试核心洞察生成的脚本
"""

import json
import asyncio
import os
from datetime import datetime
from llm_analysis.report_generator import ReportGenerator

async def debug_insights_generation():
    """专门调试核心洞察生成过程"""

    print("🔍 开始调试核心洞察生成...")

    # 配置文件路径
    config_path = "config/apis.yaml"
    analysis_results_path = "output/analysis_results_2025-10-11.json"

    # 检查文件是否存在
    if not os.path.exists(analysis_results_path):
        print(f"❌ 分析结果文件不存在: {analysis_results_path}")
        return

    print(f"✅ 找到分析结果文件: {analysis_results_path}")

    # 加载配置
    try:
        import yaml
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        print("✅ 配置文件加载成功")
    except Exception as e:
        print(f"❌ 配置文件加载失败: {e}")
        return

    # 加载分析结果
    try:
        with open(analysis_results_path, 'r', encoding='utf-8') as f:
            analysis_results = json.load(f)
        analyzed_news = analysis_results.get('analyzed_news', [])
        print(f"✅ 分析结果加载成功，包含 {len(analyzed_news)} 条新闻")
    except Exception as e:
        print(f"❌ 分析结果加载失败: {e}")
        return

    # 初始化报告生成器
    try:
        report_generator = ReportGenerator(config)
        print("✅ 报告生成器初始化成功")
    except Exception as e:
        print(f"❌ 报告生成器初始化失败: {e}")
        return

    print("\n" + "="*60)
    print("📊 详细分析输入数据...")
    print("="*60)

    # 统计高质量新闻特征
    high_value_features = {
        'has_specific_data': 0,
        'is_trend_turning_point': 0,
        'has_counter_intuitive_insight': 0,
        'involves_top_companies': 0
    }

    important_topics = []
    detailed_news_summary = []

    for i, news_item in enumerate(analyzed_news):
        title = news_item.get('title', '')
        source = news_item.get('source', '')
        analysis = news_item.get('analysis', {})
        value_indicators = analysis.get('value_indicators', {})

        # 统计特征
        for feature in high_value_features:
            if value_indicators.get(feature, False):
                high_value_features[feature] += 1

        # 收集重要话题
        if analysis.get('impact_level') == 'high':
            important_topics.append({
                'title': title.replace('{', '').replace('}', ''),
                'summary': analysis.get('summary', '').replace('{', '').replace('}', ''),
                'business_impact': analysis.get('business_impact', '').replace('{', '').replace('}', ''),
                'category': analysis.get('category', ''),
                'related_companies': ', '.join(analysis.get('related_companies', [])),
                'technical_details': analysis.get('technical_details', '').replace('{', '').replace('}', '')
            })

        # 构建详细新闻摘要 (只取前10条)
        if i < 10:
            business_impact = analysis.get('business_impact', '').replace('{', '').replace('}', '')
            technical_details = analysis.get('technical_details', '').replace('{', '').replace('}', '')
            market_implications = analysis.get('market_implications', '').replace('{', '').replace('}', '')
            future_outlook = analysis.get('future_outlook', '').replace('{', '').replace('}', '')
            related_companies = analysis.get('related_companies', [])
            companies_str = ', '.join(related_companies) if related_companies else '暂无'

            safe_title = title.replace('{', '').replace('}', '')
            safe_summary = news_item.get('summary', '').replace('{', '').replace('}', '')
            safe_source = source.replace('{', '').replace('}', '')

            detailed_news_summary.append(
                f"【{safe_title}】({safe_source})\n"
                f"摘要: {safe_summary}\n"
                f"技术细节: {technical_details}\n"
                f"商业影响: {business_impact}\n"
                f"市场影响: {market_implications}\n"
                f"相关公司: {companies_str}\n"
                f"未来展望: {future_outlook}"
            )

    print(f"📈 高价值特征统计:")
    for feature, count in high_value_features.items():
        percentage = (count / len(analyzed_news)) * 100 if analyzed_news else 0
        print(f"  - {feature}: {count}条 ({percentage:.1f}%)")

    print(f"\n🎯 重要话题数量: {len(important_topics)}")
    print(f"📝 详细新闻摘要数量: {len(detailed_news_summary)}")

    # 显示一些示例数据
    if important_topics:
        print(f"\n📋 重要话题示例:")
        for i, topic in enumerate(important_topics[:3]):
            print(f"  {i+1}. {topic['title']}")
            print(f"     类别: {topic['category']}")
            print(f"     相关公司: {topic['related_companies']}")
            print(f"     商业影响: {topic['business_impact'][:100]}...")

    if detailed_news_summary:
        print(f"\n📄 详细新闻摘要示例:")
        print(f"  {detailed_news_summary[0][:200]}...")

    print("\n" + "="*60)
    print("🧪 开始生成核心洞察...")
    print("="*60)

    # 准备上下文数据 (模拟report_generator的逻辑)
    context_data = {
        'total_news': len(analyzed_news),
        'high_value_features': high_value_features,
        'focal_points': [],  # 简化，不测试焦点
        'important_topics': important_topics[:5],
        'detailed_news_summary': detailed_news_summary
    }

    try:
        # 调用核心洞察生成
        from llm_analysis.summarizer import MoonshotSummarizer
        ai_summarizer = MoonshotSummarizer(config)

        print("🤖 开始调用AI生成核心洞察...")
        insights = await ai_summarizer._generate_ai_core_insights(context_data)

        print("✅ AI核心洞察生成成功!")

        # 分析洞察质量
        print(f"\n📊 洞察生成结果:")
        for category, insight_list in insights.items():
            print(f"  - {category}: {len(insight_list)}条")
            for i, insight in enumerate(insight_list):
                print(f"    {i+1}. 长度: {len(insight)} 字符")
                print(f"       预览: {insight[:200]}...")

                # 质量检查
                quality_issues = []
                if len(insight) < 100:
                    quality_issues.append("过短")
                if len(insight) > 500:
                    quality_issues.append("过长")
                if not any(company in insight for company in ['OpenAI', 'Google', '华为', '阿里', '字节跳动', '智谱AI']):
                    quality_issues.append("缺少具体公司")
                if not any(term in insight for term in ['模型', '算力', '技术', '市场', '竞争']):
                    quality_issues.append("缺少关键术语")

                if quality_issues:
                    print(f"       ⚠️  质量问题: {', '.join(quality_issues)}")
                else:
                    print(f"       ✅ 质量良好")

        # 保存洞察到调试文件
        debug_insights_path = "debug_output/core_insights_debug.json"
        os.makedirs("debug_output", exist_ok=True)

        debug_data = {
            'timestamp': datetime.now().isoformat(),
            'input_data_stats': {
                'total_news': len(analyzed_news),
                'high_value_features': high_value_features,
                'important_topics_count': len(important_topics),
                'detailed_summary_count': len(detailed_news_summary)
            },
            'generated_insights': insights,
            'sample_input_data': {
                'important_topics': important_topics[:3],
                'detailed_summary_sample': detailed_news_summary[:2]
            }
        }

        with open(debug_insights_path, 'w', encoding='utf-8') as f:
            json.dump(debug_data, f, ensure_ascii=False, indent=2)

        print(f"\n💾 调试信息已保存到: {debug_insights_path}")

    except Exception as e:
        print(f"❌ 核心洞察生成失败: {e}")
        import traceback
        traceback.print_exc()

        # 尝试使用备用洞察
        print("\n🔄 尝试使用备用洞察...")
        try:
            from llm_analysis.summarizer import MoonshotSummarizer
            ai_summarizer = MoonshotSummarizer(config)
            backup_insights = {
                'trends': [ai_summarizer._get_default_insight('trends')],
                'risks': [ai_summarizer._get_default_insight('risks')],
                'signals': [ai_summarizer._get_default_insight('signals')]
            }

            print("✅ 备用洞察生成成功:")
            for category, insight_list in backup_insights.items():
                print(f"  - {category}: {len(insight_list)}条")
                for insight in insight_list:
                    print(f"    长度: {len(insight)} 字符")
                    print(f"    预览: {insight[:200]}...")

        except Exception as backup_e:
            print(f"❌ 备用洞察也失败: {backup_e}")

if __name__ == "__main__":
    asyncio.run(debug_insights_generation())