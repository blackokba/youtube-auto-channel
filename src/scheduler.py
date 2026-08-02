"""
scheduler.py - VideoScheduler: كيشغّل دالة التوليد/الرفع بشكل دوري محليًا
(مستعمل غير مع `python main.py --schedule`؛ GitHub Actions كيستعمل cron بلا هادشي).
"""
import time

import schedule as schedule_lib

from src.config import Config
from src.logger import Logger


class VideoScheduler:
    def __init__(self, job_func):
        self.job_func = job_func

    def start(self):
        interval = Config.SCHEDULE_INTERVAL_HOURS
        Logger.info(f"Scheduler started: running every {interval}h")

        schedule_lib.every(interval).hours.do(self.job_func)

        Logger.info("Running first job immediately...")
        self.job_func()

        while True:
            schedule_lib.run_pending()
            time.sleep(30)
