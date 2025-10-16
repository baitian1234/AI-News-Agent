#!/usr/bin/env python3
"""
报告生成调试脚本
用于测试和调试AI新闻报告生成过程
"""

import json
import asyncio
import os
from datetime import datetime
from llm_analysis.report_generator import ReportGenerator
from llm_analysis.trend_analyzer import TrendAnalyzer

async def debug_report_generation():
    """调试报告生成过程"""

    print("🔍 开始调试报告生成过程...")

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
        print(f"✅ 分析结果加载成功，包含 {len(analysis_results.get('analyzed_news', []))} 条新闻")
    except Exception as e:
        print(f"❌ 分析结果加载失败: {e}")
        return

    # 初始化组件
    try:
        trend_analyzer = TrendAnalyzer(config)
        report_generator = ReportGenerator(config)
        print("✅ 分析器组件初始化成功")
    except Exception as e:
        print(f"❌ 组件初始化失败: {e}")
        return

    analyzed_news = analysis_results.get('analyzed_news', [])

    if not analyzed_news:
        print("❌ 没有找到分析后的新闻数据")
        return

    print(f"📊 数据概览:")
    print(f"  - 总新闻数: {len(analyzed_news)}")

    # 统计新闻类别
    categories = {}
    for item in analyzed_news:
        analysis = item.get('analysis', {})
        category = analysis.get('category', '其他')
        categories[category] = categories.get(category, 0) + 1

    print(f"  - 新闻类别分布:")
    for category, count in sorted(categories.items(), key=lambda x: x[1], reverse=True):
        print(f"    * {category}: {count}条")

    print("\n" + "="*60)
    print("🧪 开始逐步测试报告生成过程...")
    print("="*60)

    # 步骤1: 测试趋势分析器
    print("\n🔹 步骤1: 测试趋势分析器...")
    try:
        focal_points = trend_analyzer.identify_daily_focal_points(analyzed_news)
        print(f"✅ 识别到 {len(focal_points)} 个焦点:")
        for i, point in enumerate(focal_points[:3]):
            print(f"  {i+1}. {point.get('title', 'Unknown')} (评分: {point.get('score', 0)})")
    except Exception as e:
        print(f"❌ 趋势分析失败: {e}")
        return

    # 步骤2: 测试新闻选择
    print("\n🔹 步骤2: 测试高质量新闻选择...")
    try:
        selection_result = trend_analyzer.select_top_news_by_topic(analyzed_news)
        selected_news = selection_result['selected_news']
        quick_news = selection_result['quick_news']
        print(f"✅ 选择了 {len(selected_news)} 个主题的精选新闻")
        print(f"✅ 选择了 {len(quick_news)} 条速览新闻")

        for topic, items in selected_news.items():
            print(f"  - {topic}: {len(items)}条")
    except Exception as e:
        print(f"❌ 新闻选择失败: {e}")
        return

    # 步骤3: 测试核心洞察生成
    print("\n🔹 步骤3: 测试核心洞察生成...")
    try:
        core_insights = await report_generator._generate_core_insights(analyzed_news, focal_points)
        print(f"✅ 核心洞察生成成功:")

        for category, insights in core_insights.items():
            print(f"  - {category}: {len(insights)}条")
            if insights:
                print(f"    示例: {insights[0][:100]}...")

    except Exception as e:
        print(f"❌ 核心洞察生成失败: {e}")
        import traceback
        traceback.print_exc()
        return

    # 步骤4: 测试完整报告生成
    print("\n🔹 步骤4: 测试完整报告生成...")
    try:
        report_data = await report_generator._prepare_compressed_report_data(analysis_results)
        print(f"✅ 报告数据准备成功:")
        print(f"  - 报告日期: {report_data.get('report_date')}")
        print(f"  - 焦点数量: {len(report_data.get('focal_points', []))}")
        print(f"  - 精选新闻主题数: {len(report_data.get('selected_news', {}))}")
        print(f"  - 速览新闻数: {report_data.get('quick_count', 0)}")

        # 检查核心洞察内容
        core_insights = report_data.get('core_insights', {})
        print(f"  - 核心洞察:")
        for category, insights in core_insights.items():
            print(f"    * {category}: {len(insights)}条")
            if insights and len(insights) > 0:
                insight = insights[0]
                print(f"      长度: {len(insight)} 字符")
                print(f"      预览: {insight[:150]}...")

    except Exception as e:
        print(f"❌ 完整报告生成失败: {e}")
        import traceback
        traceback.print_exc()
        return

    # 步骤5: 生成调试报告
    print("\n🔹 步骤5: 生成调试报告...")
    try:
        template = report_generator._get_compressed_report_template()
        report_content = template.render(**report_data)

        # 保存调试报告
        debug_report_path = "output/debug_report.md"
        os.makedirs(os.path.dirname(debug_report_path), exist_ok=True)

        with open(debug_report_path, 'w', encoding='utf-8') as f:
            f.write(report_content)

        print(f"✅ 调试报告已保存到: {debug_report_path}")
        print(f"  - 报告长度: {len(report_content)} 字符")

        # 显示报告开头
        print("\n📄 报告预览 (前500字符):")
        print("-" * 50)
        print(report_content[:500])
        print("-" * 50)

    except Exception as e:
        print(f"❌ 调试报告生成失败: {e}")
        import traceback
        traceback.print_exc()
        return

    print("\n" + "="*60)
    print("🎉 报告生成调试完成!")
    print("="*60)

    # 分析核心洞察质量
    print("\n📋 核心洞察质量分析:")
    core_insights = report_data.get('core_insights', {})

    quality_score = 0
    total_insights = 0

    for category, insights in core_insights.items():
        for insight in insights:
            total_insights += 1
            score = 0

            # 检查长度 (好的洞察应该有足够长度)
            if len(insight) > 200:
                score += 1
            elif len(insight) > 100:
                score += 0.5

            # 检查是否包含具体公司名称
            companies = ['OpenAI', 'Google', 'Microsoft', '华为', '阿里', '字节跳动', '智谱AI', '月之暗面', 'Anthropic', 'Meta', 'NVIDIA']
            if any(company in insight for company in companies):
                score += 1

            # 检查是否包含技术术语
            tech_terms = ['模型', '算法', '算力', '芯片', '架构', '推理', '训练', 'AI', '大模型']
            if any(term in insight for term in tech_terms):
                score += 0.5

            # 检查是否包含商业相关词汇
            business_terms = ['商业', '投资', '市场', '竞争', '盈利', '估值', '融资']
            if any(term in insight for term in business_terms):
                score += 0.5

            quality_score += score

            if score < 1.5:
                print(f"  ⚠️  {category}: 洞察质量较低 (评分: {score}/3)")
                print(f"    内容: {insight[:100]}...")

    if total_insights > 0:
        avg_quality = quality_score / total_insights
        print(f"\n📊 洞察质量平均评分: {avg_quality:.2f}/3.0")

        if avg_quality >= 2.0:
            print("✅ 洞察质量良好")
        elif avg_quality >= 1.5:
            print("⚠️  洞察质量中等，建议进一步优化")
        else:
            print("❌ 洞察质量较低，需要重点优化")

    print(f"\n📁 调试文件位置:")
    print(f"  - 分析结果: {analysis_results_path}")
    print(f"  - 调试报告: output/debug_report.md")
    print(f"  - AI调试信息: debug_output/ 目录")

if __name__ == "__main__":
    asyncio.run(debug_report_generation())