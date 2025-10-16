#!/usr/bin/env python3
"""
测试压缩报告格式
使用已有的分析结果生成新的压缩报告
"""

import json
import asyncio
import logging
import yaml
from datetime import datetime
from llm_analysis.report_generator import ReportGenerator

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_compressed_report():
    """测试压缩报告生成"""

    # 1. 加载配置
    try:
        with open('config/apis.yaml', 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        logger.info("✅ 配置加载成功")
    except Exception as e:
        logger.error(f"❌ 配置加载失败: {e}")
        return

    # 2. 加载现有的分析结果
    try:
        with open('output/analysis_results_2025-10-11.json', 'r', encoding='utf-8') as f:
            analysis_results = json.load(f)
        analyzed_news_count = len(analysis_results.get('analyzed_news', []))
        logger.info(f"✅ 成功加载分析结果，包含 {analyzed_news_count} 条新闻")
    except Exception as e:
        logger.error(f"❌ 分析结果加载失败: {e}")
        return

    # 3. 初始化报告生成器
    try:
        report_generator = ReportGenerator(config)
        logger.info("✅ 报告生成器初始化成功")
    except Exception as e:
        logger.error(f"❌ 报告生成器初始化失败: {e}")
        return

    # 4. 显示分析结果的基本信息
    print("\n" + "="*60)
    print("📊 分析结果基本信息:")
    print("="*60)
    print(f"总新闻数: {analyzed_news_count}")

    if 'metadata' in analysis_results:
        metadata = analysis_results['metadata']
        print(f"成功分析: {metadata.get('successful_analyses', 'N/A')} 条")
        print(f"成功率: {metadata.get('success_rate', 'N/A')}%")

    # 统计新闻类别
    categories = {}
    for news in analysis_results.get('analyzed_news', []):
        category = news.get('analysis', {}).get('category', '其他')
        categories[category] = categories.get(category, 0) + 1

    print("新闻类别分布:")
    for category, count in sorted(categories.items(), key=lambda x: x[1], reverse=True):
        print(f"  - {category}: {count} 条")

    print("="*60)

    # 5. 生成压缩报告
    try:
        logger.info("🚀 开始生成压缩报告...")
        compressed_report = await report_generator.generate_daily_report(analysis_results)
        logger.info("✅ 压缩报告生成成功")
    except Exception as e:
        logger.error(f"❌ 压缩报告生成失败: {e}")
        import traceback
        traceback.print_exc()
        return

    # 6. 保存报告
    try:
        output_file = f"output/reports/compressed_ai_news_report_{datetime.now().strftime('%Y-%m-%d_%H%M')}.md"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(compressed_report)
        logger.info(f"✅ 压缩报告已保存到: {output_file}")

        # 显示报告预览
        print("\n" + "="*60)
        print("📋 压缩报告预览 (前1500字符):")
        print("="*60)
        preview = compressed_report[:1500] + "..." if len(compressed_report) > 1500 else compressed_report
        print(preview)
        print("="*60)

        # 显示报告统计
        print(f"报告总长度: {len(compressed_report)} 字符")
        print(f"预计阅读时间: 约 {len(compressed_report) // 200} 分钟")

    except Exception as e:
        logger.error(f"❌ 报告保存失败: {e}")
        return

    logger.info("🎉 压缩报告测试完成!")

if __name__ == "__main__":
    asyncio.run(test_compressed_report())