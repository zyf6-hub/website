"""后台调度：每秒检查到点提醒，定期自动刷新新闻与公文。"""
import time
import traceback

from . import config as config_mod
from . import pipeline, reminders, store


def _due(meta, key_refresh, key_attempt, items, minutes, now):
    last = store.parse_iso(meta.get(key_refresh))
    if items and last and (now - last).total_seconds() < minutes * 60:
        return False
    attempt = store.parse_iso(meta.get(key_attempt))
    if attempt:
        # 刚尝试过（尤其是失败时）不重复触发，避免刷屏
        if not items and (now - attempt).total_seconds() < 120:
            return False
        if items and (now - attempt).total_seconds() < 300:
            return False
    return True


def _maybe_auto_refresh():
    cfg = config_mod.get_config()
    if not (cfg.get("push") or {}).get("auto_refresh", True):
        return
    if pipeline.PIPELINE_LOCK.locked():
        return
    meta = store.read("meta", {})
    now = store.now()
    news_items = store.read("news", []) or []
    notice_items = store.read("notices", []) or []
    news_min = float((cfg.get("news") or {}).get("refresh_minutes", 30))
    notices_min = float((cfg.get("notices") or {}).get("refresh_minutes", 60))
    news_due = _due(meta, "last_news_refresh", "last_news_attempt", news_items, news_min, now)
    notices_due = _due(meta, "last_notices_refresh", "last_notices_attempt", notice_items, notices_min, now)
    if not news_due and not notices_due:
        return
    if news_due and notices_due:
        pipeline.start_job("all", "自动更新：新闻与公文", lambda job: pipeline.pipeline_all(job, cfg, trigger="auto"))
    elif news_due:
        pipeline.start_job("news", "自动更新：新闻情报", lambda job: pipeline.pipeline_news(job, cfg, trigger="auto"))
    else:
        pipeline.start_job("notices", "自动更新：校园公文", lambda job: pipeline.pipeline_notices(job, cfg, trigger="auto"))


def loop():
    last_check = 0.0
    while True:
        try:
            reminders.fire_due()
        except Exception:
            traceback.print_exc()
        now = time.time()
        if now - last_check >= 15:
            last_check = now
            try:
                _maybe_auto_refresh()
            except Exception:
                traceback.print_exc()
        time.sleep(1)


def start():
    import threading
    t = threading.Thread(target=loop, name="bizradar-scheduler", daemon=True)
    t.start()
    return t
