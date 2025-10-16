import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, Callable, List
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
import json
import os

class CronManager:
    """定时任务管理器"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(__name__)

        # 调度器配置
        scheduler_config = config.get('scheduler', {})
        self.timezone = scheduler_config.get('timezone', 'Asia/Shanghai')
        self.default_schedule = scheduler_config.get('default_schedule', '0 8 * * *')  # 每天8点
        self.enabled = scheduler_config.get('enabled', True)

        # 初始化异步调度器
        self.scheduler = AsyncIOScheduler(timezone=self.timezone)
        self.is_running = False

        # 任务注册表
        self.registered_jobs = {}

        # 回调函数
        self.news_fetch_callback = None
        self.report_generation_callback = None

    def start(self):
        """启动调度器"""
        if not self.enabled:
            self.logger.info("调度器已禁用，跳过启动")
            return

        try:
            if not self.is_running:
                self.scheduler.start()
                self.is_running = True
                self.logger.info(f"调度器已启动，时区: {self.timezone}")

                # 添加默认任务
                self._setup_default_jobs()

        except Exception as e:
            self.logger.error(f"启动调度器失败: {e}")

    def stop(self):
        """停止调度器"""
        if self.is_running:
            try:
                self.scheduler.shutdown(wait=True)
                self.is_running = False
                self.logger.info("调度器已停止")
            except Exception as e:
                self.logger.error(f"停止调度器失败: {e}")

    def add_job(self, func: Callable, job_id: str, cron_expression: str = None,
                interval_seconds: int = None, **kwargs):
        """添加定时任务"""
        if not self.enabled:
            self.logger.warning("调度器已禁用，无法添加任务")
            return

        try:
            # 创建触发器
            if cron_expression:
                trigger = CronTrigger.from_crontab(cron_expression)
                trigger_desc = f"cron: {cron_expression}"
            elif interval_seconds:
                trigger = IntervalTrigger(seconds=interval_seconds)
                trigger_desc = f"interval: {interval_seconds}s"
            else:
                # 使用默认的cron表达式
                trigger = CronTrigger.from_crontab(self.default_schedule)
                trigger_desc = f"default cron: {self.default_schedule}"

            # 添加任务
            job = self.scheduler.add_job(
                func,
                trigger=trigger,
                id=job_id,
                **kwargs
            )

            self.registered_jobs[job_id] = {
                'job': job,
                'trigger_description': trigger_desc,
                'added_at': datetime.now()
            }

            self.logger.info(f"已添加定时任务: {job_id} ({trigger_desc})")

        except Exception as e:
            self.logger.error(f"添加定时任务失败: {e}")

    def remove_job(self, job_id: str):
        """移除定时任务"""
        try:
            if job_id in self.registered_jobs:
                self.scheduler.remove_job(job_id)
                del self.registered_jobs[job_id]
                self.logger.info(f"已移除定时任务: {job_id}")
            else:
                self.logger.warning(f"任务不存在: {job_id}")
        except Exception as e:
            self.logger.error(f"移除定时任务失败: {e}")

    def pause_job(self, job_id: str):
        """暂停任务"""
        try:
            self.scheduler.pause_job(job_id)
            self.logger.info(f"已暂停任务: {job_id}")
        except Exception as e:
            self.logger.error(f"暂停任务失败: {e}")

    def resume_job(self, job_id: str):
        """恢复任务"""
        try:
            self.scheduler.resume_job(job_id)
            self.logger.info(f"已恢复任务: {job_id}")
        except Exception as e:
            self.logger.error(f"恢复任务失败: {e}")

    def run_job_now(self, job_id: str):
        """立即运行指定任务"""
        try:
            job_info = self.registered_jobs.get(job_id)
            if job_info:
                job = job_info['job']
                job.modify(next_run_time=datetime.now())
                self.logger.info(f"已安排任务立即运行: {job_id}")
            else:
                self.logger.error(f"任务不存在: {job_id}")
        except Exception as e:
            self.logger.error(f"立即运行任务失败: {e}")

    def get_job_status(self) -> Dict[str, Any]:
        """获取任务状态"""
        jobs = []
        for job_id, job_info in self.registered_jobs.items():
            job = job_info['job']
            jobs.append({
                'id': job_id,
                'trigger': str(job.trigger),
                'next_run_time': job.next_run_time.isoformat() if job.next_run_time else None,
                'description': job_info['trigger_description'],
                'added_at': job_info['added_at'].isoformat()
            })

        return {
            'scheduler_running': self.is_running,
            'total_jobs': len(jobs),
            'jobs': jobs,
            'timezone': str(self.timezone)
        }

    def _setup_default_jobs(self):
        """设置默认任务"""
        # 每日新闻抓取任务
        self.add_job(
            self._daily_news_fetch,
            'daily_news_fetch',
            cron_expression='0 8 * * *'  # 每天早上8点
        )

        # 备用任务 - 每6小时检查一次
        self.add_job(
            self._backup_news_check,
            'backup_news_check',
            interval_seconds=6 * 3600
        )

        # 每周汇总报告
        self.add_job(
            self._weekly_summary,
            'weekly_summary',
            cron_expression='0 9 * * 1'  # 每周一早上9点
        )

    async def _daily_news_fetch(self):
        """每日新闻抓取任务"""
        try:
            self.logger.info("开始执行每日新闻抓取任务")
            if self.news_fetch_callback:
                await self.news_fetch_callback()
            else:
                self.logger.warning("新闻抓取回调函数未设置")
        except Exception as e:
            self.logger.error(f"执行每日新闻抓取任务失败: {e}")

    async def _backup_news_check(self):
        """备用新闻检查任务"""
        try:
            self.logger.info("执行备用新闻检查")
            if self.news_fetch_callback:
                await self.news_fetch_callback()
        except Exception as e:
            self.logger.error(f"执行备用新闻检查失败: {e}")

    async def _weekly_summary(self):
        """每周汇总任务"""
        try:
            self.logger.info("开始生成每周汇总报告")
            if self.report_generation_callback:
                await self.report_generation_callback()
            else:
                self.logger.warning("报告生成回调函数未设置")
        except Exception as e:
            self.logger.error(f"生成每周汇总报告失败: {e}")

    def set_news_fetch_callback(self, callback: Callable):
        """设置新闻抓取回调函数"""
        self.news_fetch_callback = callback

    def set_report_generation_callback(self, callback: Callable):
        """设置报告生成回调函数"""
        self.report_generation_callback = callback

    async def schedule_custom_job(self, job_id: str, cron_expression: str,
                           callback: Callable, **kwargs):
        """安排自定义任务"""
        async def wrapper():
            try:
                await callback(**kwargs)
            except Exception as e:
                self.logger.error(f"执行自定义任务 {job_id} 失败: {e}")

        await self.add_job(wrapper, job_id, cron_expression=cron_expression)

    def get_next_run_time(self, job_id: str) -> Optional[datetime]:
        """获取指定任务的下一次运行时间"""
        try:
            job = self.scheduler.get_job(job_id)
            return job.next_run_time if job else None
        except Exception as e:
            self.logger.error(f"获取任务下次运行时间失败: {e}")
            return None

    def save_schedule(self, file_path: str):
        """保存调度配置"""
        try:
            schedule_data = {
                'jobs': self.get_job_status(),
                'config': {
                    'timezone': self.timezone,
                    'default_schedule': self.default_schedule,
                    'enabled': self.enabled
                },
                'saved_at': datetime.now().isoformat()
            }

            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(schedule_data, f, ensure_ascii=False, indent=2)

            self.logger.info(f"调度配置已保存到: {file_path}")

        except Exception as e:
            self.logger.error(f"保存调度配置失败: {e}")

    def load_schedule(self, file_path: str) -> bool:
        """加载调度配置"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                schedule_data = json.load(f)

            # 这里可以根据保存的配置重新创建任务
            # 注意：函数回调无法序列化，需要重新设置

            self.logger.info(f"调度配置已从 {file_path} 加载")
            return True

        except Exception as e:
            self.logger.error(f"加载调度配置失败: {e}")
            return False

    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.stop()

    def run_manually(self, task_type: str = 'news_fetch'):
        """手动运行任务"""
        if task_type == 'news_fetch':
            asyncio.create_task(self._daily_news_fetch())
        elif task_type == 'weekly_summary':
            asyncio.create_task(self._weekly_summary())
        elif task_type == 'backup_check':
            asyncio.create_task(self._backup_news_check())
        else:
            self.logger.error(f"未知的任务类型: {task_type}")

    def get_upcoming_jobs(self, hours: int = 24) -> List[Dict[str, Any]]:
        """获取未来指定小时内即将运行的任务"""
        upcoming = []
        now = datetime.now()
        end_time = now + timedelta(hours=hours)

        for job_id, job_info in self.registered_jobs.items():
            job = job_info['job']
            if job.next_run_time and now <= job.next_run_time <= end_time:
                upcoming.append({
                    'job_id': job_id,
                    'next_run_time': job.next_run_time.isoformat(),
                    'description': job_info['trigger_description'],
                    'hours_until_run': (job.next_run_time - now).total_seconds() / 3600
                })

        return sorted(upcoming, key=lambda x: x['next_run_time'])