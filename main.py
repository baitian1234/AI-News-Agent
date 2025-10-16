#!/usr/bin/env python3
"""
AI News Agent - 人工智能自动情报分析系统
主程序入口
"""

import asyncio
import logging
import sys
import os
import argparse
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, Optional
import yaml
from dotenv import load_dotenv

# 修复Windows上AsyncIO的ProactorEventLoop问题
if sys.platform == 'win32':
    try:
        # 设置事件循环策略以避免关闭时的错误
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    except AttributeError:
        # 如果WindowsProactorEventLoopPolicy不可用，使用默认策略
        pass

# 抑制Windows上AsyncIO关闭时的无害警告
import warnings
warnings.filterwarnings("ignore", category=RuntimeWarning, message="Event loop is closed")

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 导入项目模块
from config.proxy_config import load_proxy_config
from data_sources import DataSourceManager
from processors import ProcessorManager
from llm_analysis import LLMAnalysisManager
from llm_analysis.report_generator import ReportGenerator
from scheduler import CronManager

class AINewsAgent:
    """AI新闻智能体主类"""

    def __init__(self, config_path: str = "config/apis.yaml"):
        """初始化AI新闻智能体"""
        self.config_path = config_path
        self.config = self._load_config()
        self.logger = self._setup_logging()

        # 初始化各个组件
        self.data_source_manager = DataSourceManager(self.config)
        self.processor_manager = ProcessorManager(self.config)
        self.llm_analysis_manager = LLMAnalysisManager(self.config)
        self.report_generator = ReportGenerator(self.config)
        self.scheduler = CronManager(self.config)

        # 设置调度器回调
        self.scheduler.set_news_fetch_callback(self.fetch_and_analyze_news)
        self.scheduler.set_report_generation_callback(self.generate_weekly_report)

        self.logger.info("AI News Agent 初始化完成")

    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            return config
        except Exception as e:
            print(f"加载配置文件失败: {e}")
            sys.exit(1)

    def _setup_logging(self) -> logging.Logger:
        """设置日志"""
        # 创建日志目录
        log_dir = project_root / "logs"
        log_dir.mkdir(exist_ok=True)

        # 配置日志格式
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_dir / "ai_news.log", encoding='utf-8'),
                logging.StreamHandler(sys.stdout)
            ]
        )

        return logging.getLogger(__name__)

    async def fetch_and_analyze_news(self, hours_back: int = 24) -> Optional[Dict[str, Any]]:
        """抓取并分析新闻的完整流程"""
        try:
            self.logger.info(f"开始执行新闻抓取和分析流程 (过去{hours_back}小时)")

            # 步骤1: 数据抓取
            self.logger.info("步骤1: 从各数据源抓取新闻...")
            raw_news = await self.data_source_manager.fetch_all_news(hours_back)

            if not raw_news:
                self.logger.warning("未抓取到任何新闻")
                return None

            self.logger.info(f"抓取到 {len(raw_news)} 条原始新闻")

            # 步骤2: 数据清洗和去重
            self.logger.info("步骤2: 清洗和去重新闻...")
            processed_news = self.processor_manager.process_news_batch(raw_news)

            if not processed_news:
                self.logger.warning("处理后无有效新闻")
                return None

            self.logger.info(f"处理后剩余 {len(processed_news)} 条高质量新闻")

            # 步骤3: LLM分析
            self.logger.info("步骤3: 使用LLM进行智能分析...")
            analysis_results = await self.llm_analysis_manager.analyze_news(processed_news)

            # 步骤4: 生成报告
            self.logger.info("步骤4: 生成AI新闻报告...")
            report_content = await self.report_generator.generate_daily_report(analysis_results)

            # 步骤5: 保存结果
            await self._save_results(analysis_results, report_content)

            self.logger.info("新闻抓取和分析流程完成")
            return analysis_results

        except Exception as e:
            self.logger.error(f"新闻抓取和分析流程失败: {e}")
            return None

    async def _save_results(self, analysis_results: Dict[str, Any], report_content: str):
        """保存分析结果和报告"""
        try:
            # 创建输出目录
            output_dir = project_root / "output"
            output_dir.mkdir(exist_ok=True)

            # 生成文件名
            date_str = datetime.now().strftime('%Y-%m-%d')
            timestamp = datetime.now().strftime('%H%M%S')

            # 保存分析结果
            results_file = output_dir / f"analysis_results_{date_str}.json"
            self.llm_analysis_manager.save_analysis_results(analysis_results, str(results_file))

            # 保存Markdown报告
            reports_dir = output_dir / "reports"
            reports_dir.mkdir(exist_ok=True)
            report_file = reports_dir / f"ai_news_report_{date_str}.md"
            self.report_generator.save_report(report_content, str(report_file))

            self.logger.info(f"结果已保存:")
            self.logger.info(f"  - 分析结果: {results_file}")
            self.logger.info(f"  - 新闻报告: {report_file}")

        except Exception as e:
            self.logger.error(f"保存结果失败: {e}")

    async def generate_weekly_report(self):
        """生成周报"""
        try:
            self.logger.info("开始生成周报")

            # 加载过去7天的分析结果
            weekly_results = []
            for i in range(7):
                date = datetime.now() - timedelta(days=i)
                date_str = date.strftime('%Y-%m-%d')
                results_file = project_root / "output" / f"analysis_results_{date_str}.json"

                if results_file.exists():
                    results = self.llm_analysis_manager.load_analysis_results(str(results_file))
                    if results:
                        weekly_results.append(results)

            if not weekly_results:
                self.logger.warning("未找到过去7天的分析结果")
                return

            # 生成周报
            weekly_report = self.report_generator.generate_summary_report(weekly_results)

            # 保存周报
            reports_dir = project_root / "output" / "reports"
            reports_dir.mkdir(exist_ok=True)
            week_start = (datetime.now() - timedelta(days=6)).strftime('%Y-%m-%d')
            week_end = datetime.now().strftime('%Y-%m-%d')
            report_file = reports_dir / f"weekly_report_{week_start}_to_{week_end}.md"

            self.report_generator.save_report(weekly_report, str(report_file))
            self.logger.info(f"周报已保存: {report_file}")

        except Exception as e:
            self.logger.error(f"生成周报失败: {e}")

    async def run_once(self, hours_back: int = 24):
        """运行一次完整的流程"""
        self.logger.info("运行单次新闻分析流程")
        try:
            results = await self.fetch_and_analyze_news(hours_back)
            return results
        finally:
            # 确保清理异步资源
            await self._cleanup_async_resources()

    async def _cleanup_async_resources(self):
        """清理异步资源"""
        try:
            # 关闭任何可能存在的aiohttp会话
            # 这里可以添加其他需要清理的异步资源
            import gc
            gc.collect()  # 强制垃圾回收
        except Exception as e:
            self.logger.debug(f"清理异步资源时出错: {e}")

    async def run_scheduler(self):
        """运行定时任务调度器"""
        self.logger.info("启动定时任务调度器")

        # 启动调度器
        self.scheduler.start()

        try:
            # 保持程序运行
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            self.logger.info("收到中断信号，正在停止调度器...")
            self.scheduler.stop()

    async def show_status(self):
        """显示系统状态"""
        print("\n" + "="*50)
        print("🤖 AI News Agent 系统状态")
        print("="*50)

        # 调度器状态
        status = self.scheduler.get_job_status()
        print(f"📅 调度器状态: {'运行中' if status['scheduler_running'] else '已停止'}")
        print(f"🌍 时区: {status['timezone']}")
        print(f"📋 已注册任务: {status['total_jobs']} 个")

        if status['jobs']:
            print("\n📋 任务列表:")
            for job in status['jobs']:
                next_run = job['next_run_time']
                if next_run:
                    next_run_dt = datetime.fromisoformat(next_run)
                    next_run_str = next_run_dt.strftime('%Y-%m-%d %H:%M:%S')
                else:
                    next_run_str = '未安排'

                print(f"  - {job['id']}: {job['description']}")
                print(f"    下次运行: {next_run_str}")

        # 检查最近的输出
        print("\n📁 最近输出:")
        output_dir = project_root / "output" / "reports"
        if output_dir.exists():
            reports = sorted(output_dir.glob("*.md"), key=lambda x: x.stat().st_mtime, reverse=True)
            for report in reports[:3]:
                mtime = datetime.fromtimestamp(report.stat().st_mtime)
                print(f"  - {report.name} ({mtime.strftime('%Y-%m-%d %H:%M')})")
        else:
            print("  - 暂无报告文件")

        print("\n📊 系统配置:")
        enabled_sources = self.data_source_manager.get_enabled_sources()
        print(f"  - 启用的数据源: {', '.join(enabled_sources) if enabled_sources else '无'}")
        print(f"  - 配置文件: {self.config_path}")
        print(f"  - 项目目录: {project_root}")

        print("="*50)

    def run_interactive_mode(self):
        """运行交互模式"""
        print("\n🤖 欢迎使用 AI News Agent 交互模式!")
        print("输入 'help' 查看可用命令，输入 'quit' 退出")

        while True:
            try:
                command = input("\n> ").strip().lower()

                if command == 'quit' or command == 'exit':
                    print("👋 再见!")
                    break
                elif command == 'help':
                    self._show_help()
                elif command == 'status':
                    asyncio.run(self.show_status())
                elif command == 'run':
                    print("🚀 运行单次新闻分析...")
                    asyncio.run(self.run_once())
                elif command == 'scheduler':
                    print("📅 启动定时任务调度器 (按 Ctrl+C 停止)...")
                    asyncio.run(self.run_scheduler())
                elif command.startswith('run '):
                    try:
                        hours = int(command.split()[1])
                        print(f"🚀 运行过去 {hours} 小时的新闻分析...")
                        asyncio.run(self.run_once(hours))
                    except (ValueError, IndexError):
                        print("❌ 用法: run <小时数>")
                else:
                    print("❌ 未知命令。输入 'help' 查看帮助")

            except KeyboardInterrupt:
                print("\n👋 再见!")
                break
            except Exception as e:
                print(f"❌ 执行命令时出错: {e}")

    def _show_help(self):
        """显示帮助信息"""
        help_text = """
🤖 AI News Agent 命令帮助:

基础命令:
  help     - 显示此帮助信息
  status   - 显示系统状态
  quit     - 退出程序

运行命令:
  run      - 运行一次新闻分析 (过去24小时)
  run N    - 运行过去N小时的新闻分析
  scheduler - 启动定时任务调度器

示例:
  run 12   - 分析过去12小时内的新闻
  run 48   - 分析过去48小时内的新闻
        """
        print(help_text)

def _setup_proxy():
    """设置代理配置"""
    try:
        # 使用新的代理配置模块
        proxy_config = load_proxy_config()

        if proxy_config.get('enabled', False):
            http_proxy = proxy_config.get('http_proxy', '')
            https_proxy = proxy_config.get('https_proxy', '')

            if http_proxy:
                os.environ['HTTP_PROXY'] = http_proxy
                os.environ['http_proxy'] = http_proxy
                print(f"✅ 已设置HTTP代理: {http_proxy}")

            if https_proxy:
                os.environ['HTTPS_PROXY'] = https_proxy
                os.environ['https_proxy'] = https_proxy
                print(f"✅ 已设置HTTPS代理: {https_proxy}")

            if http_proxy or https_proxy:
                print("🌐 代理配置已启用，程序将通过代理访问国外网站")

    except Exception as e:
        print(f"⚠️ 代理配置设置失败: {e}")
        print("程序将尝试直接连接（可能影响国外网站访问）")

def handle_asyncio_cleanup():
    """处理AsyncIO清理，避免Windows上的错误"""
    try:
        # 尝试获取当前事件循环并清理
        loop = asyncio.get_event_loop()
        if loop and not loop.is_closed():
            # 取消所有待处理的任务
            pending = asyncio.all_tasks(loop)
            for task in pending:
                task.cancel()

            # 等待任务清理完成
            if pending:
                loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
    except:
        # 忽略清理过程中的任何错误
        pass

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='AI News Agent - 人工智能自动情报分析系统')
    parser.add_argument('--config', '-c', default='config/apis.yaml',
                       help='配置文件路径 (默认: config/apis.yaml)')
    parser.add_argument('--mode', '-m', choices=['run', 'scheduler', 'interactive', 'status'],
                       default='interactive', help='运行模式')
    parser.add_argument('--hours', '-H', type=int, default=24,
                       help='抓取过去多少小时内的新闻 (默认: 24)')
    parser.add_argument('--debug', '-d', action='store_true',
                       help='启用调试模式')

    args = parser.parse_args()

    # 加载环境变量
    load_dotenv()

    # 设置代理
    _setup_proxy()

    # 设置调试模式
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)

    # 创建并运行AI新闻智能体
    try:
        agent = AINewsAgent(args.config)

        if args.mode == 'run':
            # 运行一次
            print(f"🚀 运行单次新闻分析 (过去 {args.hours} 小时)...")
            try:
                asyncio.run(agent.run_once(args.hours))
            except KeyboardInterrupt:
                print("\n👋 程序已中断")
        elif args.mode == 'scheduler':
            # 运行调度器
            print("📅 启动定时任务调度器...")
            agent.run_scheduler()
        elif args.mode == 'status':
            # 显示状态
            try:
                asyncio.run(agent.show_status())
            except KeyboardInterrupt:
                print("\n👋 程序已中断")
        else:
            # 交互模式
            agent.run_interactive_mode()

    except KeyboardInterrupt:
        print("\n👋 程序已中断")
    except Exception as e:
        print(f"❌ 程序运行失败: {e}")
        if args.debug:
            import traceback
            traceback.print_exc()
        sys.exit(1)
    finally:
        # 确保清理资源
        try:
            # 处理AsyncIO清理
            handle_asyncio_cleanup()
            # 给一些时间让异步任务清理完成
            import time
            time.sleep(0.1)
        except:
            pass

if __name__ == "__main__":
    main()