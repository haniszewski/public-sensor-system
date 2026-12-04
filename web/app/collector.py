import os
from datetime import datetime
from zoneinfo import ZoneInfo

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from dotenv import load_dotenv

load_dotenv()
CRON = os.environ.get("COLLECT_CRON", "* * * * *")
TZ = ZoneInfo("Europe/Warsaw")


def collect():
    print(f"[{datetime.now(TZ):%Y-%m-%d %H:%M:%S}] collector run", flush=True)


scheduler = BlockingScheduler(timezone=TZ)
scheduler.add_job(collect, CronTrigger.from_crontab(CRON, timezone=TZ), next_run_time=datetime.now(TZ))

print(f"Collector started, cron: {CRON}", flush=True)
scheduler.start()
