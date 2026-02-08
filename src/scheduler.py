from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime

class NewsScheduler:
    def __init__(self, config: dict):
        self.scheduler = AsyncIOScheduler()
        self.config = config
        self.timezone = config.get("timezone", "Asia/Shanghai")

    def add_push_jobs(self, morning_job, evening_job):
        morning_time = self.config.get("morning", "08:00")
        evening_time = self.config.get("evening", "20:00")

        morning_hour, morning_minute = map(int, morning_time.split(":"))
        evening_hour, evening_minute = map(int, evening_time.split(":"))

        self.scheduler.add_job(
            morning_job,
            CronTrigger(hour=morning_hour, minute=morning_minute, timezone=self.timezone),
            id="morning_push",
            name="Morning AI News Push"
        )

        self.scheduler.add_job(
            evening_job,
            CronTrigger(hour=evening_hour, minute=evening_minute, timezone=self.timezone),
            id="evening_push",
            name="Evening AI News Push"
        )

    def add_fetch_job(self, fetch_job, interval_hours: int = 2):
        self.scheduler.add_job(
            fetch_job,
            'interval',
            hours=interval_hours,
            id="fetch_news",
            name="Fetch AI News"
        )

    def start(self):
        self.scheduler.start()

    def shutdown(self):
        self.scheduler.shutdown()
