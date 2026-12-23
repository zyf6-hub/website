"""Agent 编排：任务 Job、多源新闻流水线、公文流水线、对话路由与状态汇总。"""
import hashlib
import re
import threading
import time
import traceback
from datetime import timedelta

from . import config as config_mod
from . import llm, news, notifier, notices, reminders, rules, store

JOBS = {}
JOBS_LOCK = threading.RLock()
PIPELINE_LOCK = threading.Lock()


# ---------------------------------------------------------------- Job / 步骤

class StepHandle:
    def __init__(self, step):
        self.step = step

    def done(self, detail=""):
        self.step["detail"] = detail
        self.step["status"] = "done"
        self.step["ms"] = int((time.time() - self.step["_t0"]) * 1000)

    def fail(self, detail=""):
        self.step["detail"] = detail
        self.step["status"] = "error"
        self.step["ms"] = int((time.time() - self.step["_t0"]) * 1000)


class Job:
    def __init__(self, kind, title):
        self.id = store.new_id("job_")
        self.kind = kind
        self.title = title
        self.status = "running"
        self.started_at = store.now_iso()
        self.finished_at = None
        self.duration_ms = 0
        self.steps = []
        self.result = {}
        self.error = None
        self._t0 = time.time()

    def step(self, name, tool):
        st = {"name": name, "tool": tool, "status": "running", "detail": "",
              "started_at": store.now_iso(), "ms": 0, "_t0": time.time()}
        self.steps.append(st)
        return StepHandle(st)

    def finish(self):
        self.finished_at = store.now_iso()
        self.duration_ms = int((time.time() - self._t0) * 1000)

    def to_dict(self):
        return {
            "id": self.id, "kind": self.kind, "title": self.title, "status": self.status,
            "started_at": self.started_at, "finished_at": self.finished_at,
            "duration_ms": self.duration_ms, "error": self.error, "result": self.result,
            "steps": [{k: v for k, v in st.items() if not k.startswith("_")} for st in self.steps],
        }


def _save_trace(job):
    trace = job.to_dict()
    trace["created_at"] = trace.get("started_at") or store.now_iso()
    trace["summary"] = _trace_summary(job)

    def handler(data):
        if not isinstance(data, list):
            data = []
        data.append(trace)
        del data[:-30]

    store.update("traces", [], handler)


def _trace_summary(job):
    if job.status != "done":
        return job.error or "任务未完成"
    r = job.result or {}
    parts = []
    if "news_total" in r:
        parts.append("新闻 %d 条（新增 %d，推送 %d）" % (r.get("news_total", 0), r.get("added", 0), r.get("pushed", 0)))
    if "notices_total" in r:
        parts.append("公文 %d 条（新增 %d，高重要 %d）" % (r.get("notices_total", 0), r.get("notices_added", 0), r.get("notices_high", 0)))
    return "；".join(parts) or "完成"


def start_job(kind, title, target):
    job = Job(kind, title)
    with JOBS_LOCK:
        JOBS[job.id] = job
        finished = [j for j in JOBS.values() if j.status != "running"]
        if len(finished) > 12:
            for j in sorted(finished, key=lambda x: x.started_at)[:-12]:
                JOBS.pop(j.id, None)

    def runner():
        if not PIPELINE_LOCK.acquire(blocking=False):
            job.error = "已有情报任务正在运行，请稍候再试"
            job.status = "error"
            job.finish()
            _save_trace(job)
            return
        try:
            job.result = target(job) or {}
            job.status = "done"
        except Exception as e:
            job.error = str(e)[:200]
            job.status = "error"
            traceback.print_exc()
        finally:
            job.finish()
            _save_trace(job)
            PIPELINE_LOCK.release()

    threading.Thread(target=runner, daemon=True).start()
    return job


def get_job(job_id):
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        return job.to_dict() if job else None


# ---------------------------------------------------------------- 新闻情报流水线

def pipeline_news(job, cfg=None, trigger="manual"):
    cfg = cfg or config_mod.get_config()
    ncfg = cfg.get("news") or {}
    meta = store.read("meta", {})

    # 1 采集
    s1 = job.step("采集多源新闻", "fetch_news_sources")
    fetched, counts, errors = [], {}, []
    try:
        fetched, counts, errors = news.fetch_items(cfg)
    except Exception as e:
        errors.append(str(e)[:100])
    store.write("meta", dict(meta, last_news_attempt=store.now_iso()))
    cached = store.read("news", []) or []
    if not fetched:
        if not cached:
            s1.fail("实时新闻源暂不可用：%s" % ("；".join(errors)[:100] or "未知错误"))
            raise RuntimeError("新闻采集失败，且本地没有缓存")
        s1.done("实时新闻源暂不可用（%s），沿用本地缓存 %d 条" % ("；".join(errors)[:60] or "网络异常", len(cached)))
    else:
        desc = "、".join("%s %d 条" % (k, v) for k, v in counts.items())
        extra = ("；" + "；".join(errors)) if errors else ""
        s1.done("抓取 %d 条（%s）%s" % (len(fetched), desc, extra))

    # 2 清洗 / 去重 / 分类
    s2 = job.step("清洗、去重与分类", "clean_and_classify")
    existing = cached
    first_run = len(existing) == 0
    merged, added = news.merge_items(existing, fetched, int(ncfg.get("max_items", 80)))
    store.write("news", merged)
    cats = {}
    for it in merged:
        c = it.get("category") or "综合"
        cats[c] = cats.get(c, 0) + 1
    top_cats = sorted(cats.items(), key=lambda kv: -kv[1])[:3]
    s2.done("去重后共 %d 条（新增 %d 条）；主要领域：%s" % (
        len(merged), len(added), "、".join("%s %d" % (c, n) for c, n in top_cats)))

    # 3 筛选深度解析对象
    llm_on = config_mod.llm_ready(cfg)
    s3 = job.step("筛选待深度解析资讯", "select_for_analysis")
    targets = news.choose_for_analysis(merged, cfg, include_rule=llm_on)
    if llm_on:
        if targets:
            s3.done("按关注领域与时效选出 %d 条未由大模型解析的资讯，准备深度解析" % len(targets))
        else:
            s3.done("全部资讯均已有大模型解析结果，直接复用")
    else:
        s3.done("规则引擎模式：共 %d 条资讯，全部使用内置规则解析" % len(merged))

    # 4 解析影响
    s4 = job.step("解析新闻影响", "analyze_news")
    llm_n, rule_n, llm_err = 0, 0, ""
    if llm_on and targets:
        results, _, llm_errors = news.llm_analyze_news(cfg, targets)
        for it in merged:
            if it["id"] in results:
                it["analysis"] = news.attach_companies(results[it["id"]], it, cfg)
                llm_n += 1
        if llm_errors:
            llm_err = llm_errors[0]
    for it in merged:
        an = it.get("analysis") or {}
        if an.get("engine") == "llm":
            # 保留大模型结论，仅补齐公司、资讯类型、关注标记等结构化字段
            if any(k not in an for k in ("companies", "is_followed", "news_type")):
                it["analysis"] = news.attach_companies(an, it, cfg)
        else:
            # 规则引擎条目每次更新都按最新词表重算，保证类型/标签与规则配置一致
            it["analysis"] = news.rule_analyze(it, cfg)
            rule_n += 1
    store.write("news", merged)
    if llm_on:
        detail = "大模型解析 %d 条" % llm_n
        if rule_n:
            detail += "，规则引擎解析 %d 条" % rule_n
        if llm_err:
            detail += "；大模型调用失败（%s），已自动降级为规则引擎" % llm_err
        s4.done(detail)
    else:
        s4.done("未配置大模型，使用内置规则引擎解析 %d 条（可在大模型设置中启用深度解析）" % rule_n if rule_n else "沿用已有规则解析结果")

    # 5 评估与排序（关注公司的资讯置顶，并在推送时优先）
    s5 = job.step("重要度评估与排序", "rank_and_score")
    merged = news.sort_items(merged)
    store.write("news", merged)
    threshold = int((rules.get_rules().get("news") or {}).get("push_threshold", 4))
    imp_of = lambda it: int((it.get("analysis") or {}).get("importance") or 0)
    follow_of = lambda it: bool((it.get("analysis") or {}).get("is_followed"))
    followed_count = sum(1 for it in merged if follow_of(it))
    if first_run:
        foll_cands = [it for it in merged if follow_of(it) and imp_of(it) >= 2][:2]
        hot_cands = [it for it in merged if not follow_of(it) and imp_of(it) >= 3]
        candidates = (foll_cands + hot_cands)[: max(3, len(foll_cands))]
        reason = "首次订阅，优先推送关注公司资讯与最重要资讯（共 %d 条）" % len(candidates)
    else:
        added_ids = {it["id"] for it in added}
        new_items = [it for it in merged if it["id"] in added_ids]
        foll_new = [it for it in new_items if follow_of(it) and imp_of(it) >= 2]
        hot_new = [it for it in new_items if not follow_of(it) and imp_of(it) >= threshold]
        candidates = (foll_new[:4] + hot_new)[:5]
        reason = "关注公司新增 %d 条（优先推送），其他新增重要资讯（≥%d）%d 条" % (
            len(foll_new), threshold, len(hot_new))
    if followed_count:
        reason += "；当前关注公司命中 %d 条" % followed_count
    s5.done("已按「关注公司 > 重要度 > 时效」排序 %d 条；%s" % (len(merged), reason))

    # 6 推送
    s6 = job.step("推送到消息中心", "push_to_user")
    pushed_titles = []
    toast_items = bool((cfg.get("push") or {}).get("system_toast_items"))
    for it in candidates:
        a = it.get("analysis") or {}
        label = news.importance_label(a.get("importance"))
        ntype = a.get("news_type") or "商业财经"
        tag = ("%s·%s" % (ntype, label)) if ntype != "商业财经" else label
        prefix = ("【关注·%s】" % tag) if a.get("is_followed") else ("【%s】" % tag)
        body = a.get("summary") or ""
        if a.get("is_followed"):
            names = "、".join(a.get("followed_companies") or [])
            body = "关注公司「%s」：%s" % (names, body)
        notif, created = notifier.push(
            "news", prefix + it["title"], body, ref_id=it["id"],
            important=bool(a.get("is_followed")) or int(a.get("importance") or 0) >= 4, toast=toast_items)
        if created:
            pushed_titles.append(it["title"][:18])
    if pushed_titles:
        s6.done("已推送 %d 条：%s" % (len(pushed_titles), "；".join(pushed_titles)))
    else:
        s6.done("本轮没有新的重点资讯需要推送")

    meta = store.read("meta", {})
    meta["last_news_refresh"] = store.now_iso()
    store.write("meta", meta)

    return {
        "news_total": len(merged), "added": len(added), "pushed": len(pushed_titles),
        "llm_analyzed": llm_n, "rule_analyzed": rule_n, "llm_error": llm_err,
        "first_run": first_run, "followed": followed_count,
    }


# ---------------------------------------------------------------- 公文流水线

def _content_hash(notice):
    raw = (notice.get("title") or "") + "\n" + (notice.get("content") or "")
    return hashlib.md5(raw.encode("utf-8")).hexdigest()[:12]


def pipeline_notices(job, cfg=None, trigger="manual"):
    cfg = cfg or config_mod.get_config()
    ncfg = cfg.get("notices") or {}
    meta = store.read("meta", {})

    # 1 抓取
    s1 = job.step("抓取校园公文通与通知", "fetch_school_notices")
    existing = store.read("notices", []) or []
    known = {n["url"]: n for n in existing if n.get("url") and not n.get("manual")}
    first_run = len(existing) == 0
    new_items, stats, errors = notices.fetch_notices(cfg, known)
    store.write("meta", dict(meta, last_notices_attempt=store.now_iso()))

    by_url = {n["url"]: n for n in existing if n.get("url") and not n.get("manual")}
    manual = [n for n in existing if n.get("manual") or not n.get("url")]
    for it in new_items:
        old = by_url.get(it["url"])
        if old:
            changed = (it.get("content") or "") != (old.get("content") or "")
            old["title"] = it["title"] or old.get("title")
            old["published_at"] = it.get("published_at") or old.get("published_at")
            old["fetched_at"] = it["fetched_at"]
            old["parse_error"] = it.get("parse_error", False)
            if changed:
                old["content"] = it["content"]
                old["analysis"] = None
        else:
            it["is_new"] = True
            by_url[it["url"]] = it
    merged = manual + list(by_url.values())
    merged.sort(key=lambda n: n.get("published_at") or "", reverse=True)
    # 同一通知可能被多个来源转发，按标题去重（保留最新发布的一条）
    dedup, seen_titles = [], set()
    for n in merged:
        key = news.normalize_key(n.get("title") or "")
        if key and key in seen_titles and not n.get("manual"):
            continue
        seen_titles.add(key)
        dedup.append(n)
    merged = dedup[: int(ncfg.get("max_items", 80))]
    added = sum(1 for n in merged if n.get("url") and n["url"] not in known and not n.get("manual"))

    if not new_items and not merged:
        s1.fail("未抓取到公文：%s" % ("；".join(errors)[:100] or "未知错误"))
        raise RuntimeError("公文抓取失败，且本地没有缓存")
    if not new_items and errors:
        s1.done("实时抓取失败（%s），沿用本地缓存 %d 条" % ("；".join(errors)[:60], len(merged)))
    else:
        src_desc = "；".join("%s：列表 %d 条 / 新增 %d 条 / 正文成功 %d" % (
            st["name"], st["listed"], st["new"], st["fetched"]) for st in stats)
        failed = sum(st.get("failed", 0) for st in stats)
        s1.done(src_desc + ("；正文抓取失败 %d 条" % failed if failed else ""))

    # 2 正文与截止时间
    s2 = job.step("抽取正文与截止时间", "extract_deadline")
    dl_total, upcoming = 0, 0
    nearest = None
    for n in merged:
        dl, _ev = notices.extract_deadlines(n.get("content") or "", n.get("published_at"))
        if dl:
            dl_total += 1
            dt = store.parse_iso(dl["date"])
            if dt and dt >= store.now():
                upcoming += 1
                if nearest is None or dt < nearest:
                    nearest = dt
    s2.done("解析正文 %d 篇，识别到截止时间 %d 个（未到期 %d 个）%s" % (
        len(merged), dl_total, upcoming,
        "，最近截止：" + store.human_dt(nearest.isoformat()) if nearest else ""))

    # 3 身份匹配
    s3 = job.step("匹配身份与关注点", "match_profile")
    profile = cfg.get("profile") or {}
    college, grade = profile.get("college") or "", profile.get("grade") or ""
    college_hits = sum(1 for n in merged if college and college in ((n.get("title") or "") + (n.get("content") or "")))
    grade_hits = sum(1 for n in merged if grade and grade in ((n.get("title") or "") + (n.get("content") or "")))
    s3.done("面向%s的通知 %d 条，提及 %s 的 %d 条；将结合关注方向（%s）排序" % (
        college or "全校", college_hits, grade or "年级", grade_hits,
        "、".join((profile.get("notice_focus") or [])[:4])))

    # 4 重要度评估（规则 + 可选大模型）
    s4 = job.step("评估重要程度", "score_importance")
    rules, llm_n, llm_err = {}, 0, ""
    llm_on = config_mod.llm_ready(cfg)
    for n in merged:
        rule = notices.rule_analyze_notice(n, cfg)
        rules[n["id"]] = rule
        prev = n.get("analysis") or {}
        if prev.get("engine") == "llm" and prev.get("content_hash") == _content_hash(n):
            continue
        n["analysis"] = rule

    if llm_on:
        cands = [n for n in merged if (n.get("analysis") or {}).get("engine") != "llm" and not n.get("manual")]
        cands.sort(key=lambda n: -rules[n["id"]]["score"])
        llm_top_n = int(ncfg.get("llm_top_n", 6))
        for n in cands[:llm_top_n]:
            try:
                raw = notices.llm_analyze_notice(n, cfg, rules[n["id"]])
                merged_an = notices.merge_llm_notice(rules[n["id"]], raw, n)
                merged_an["content_hash"] = _content_hash(n)
                n["analysis"] = merged_an
                llm_n += 1
            except Exception as e:
                llm_err = str(e)[:100]
                break

    merged = notices.sort_notices(merged)
    store.write("notices", merged)
    levels = {"高": 0, "中": 0, "低": 0}
    for n in merged:
        lv = (n.get("analysis") or {}).get("level")
        if lv in levels:
            levels[lv] += 1
    actual_llm = sum(1 for n in merged if (n.get("analysis") or {}).get("engine") == "llm")
    actual_rule = len(merged) - actual_llm
    if llm_on:
        detail = "大模型解读 %d 条，规则引擎评估 %d 条" % (actual_llm, actual_rule)
        if llm_err:
            detail += "；大模型调用失败（%s），已自动降级为规则引擎" % llm_err
    else:
        detail = "规则引擎评估 %d 条（未配置大模型，可在大模型设置中启用深度解读）" % len(merged)
    detail += "；结果：高 %d / 中 %d / 低 %d" % (levels["高"], levels["中"], levels["低"])
    s4.done(detail)

    # 5 行动建议与推送
    s5 = job.step("生成行动建议并推送", "push_to_user")
    if first_run:
        candidates = [n for n in merged if (n.get("analysis") or {}).get("level") in ("高", "中")][:2]
        why = "首次订阅，推送最重要的 %d 条" % len(candidates)
    else:
        candidates = []
        for n in merged:
            if n.get("is_new") and (n.get("analysis") or {}).get("level") == "高":
                candidates.append(n)
        candidates = candidates[:3]
        why = "新增公文中的重要级别共 %d 条" % len(candidates)
    pushed_titles = []
    toast_items = bool((cfg.get("push") or {}).get("system_toast_items"))
    for n in candidates:
        a = n.get("analysis") or {}
        notif, created = notifier.push(
            "notice", "【%s重要】%s" % (a.get("level", "中"), n["title"]),
            a.get("summary") or "", ref_id=n["id"], important=a.get("level") == "高", toast=toast_items)
        if created:
            pushed_titles.append(n["title"][:18])
    if pushed_titles:
        s5.done("%s；已推送：%s" % (why, "；".join(pushed_titles)))
    else:
        s5.done("本轮没有新的重点公文需要推送")

    meta = store.read("meta", {})
    meta["last_notices_refresh"] = store.now_iso()
    store.write("meta", meta)

    return {
        "notices_total": len(merged), "notices_added": added, "notices_high": levels["高"],
        "notices_mid": levels["中"], "notices_low": levels["低"],
        "pushed": len(pushed_titles), "llm_analyzed": llm_n, "llm_error": llm_err,
        "first_run": first_run,
    }


def pipeline_all(job, cfg=None, trigger="manual"):
    cfg = cfg or config_mod.get_config()
    r1 = pipeline_news(job, cfg, trigger)
    r2 = pipeline_notices(job, cfg, trigger)
    out = dict(r1)
    out.update(r2)
    return out


# ---------------------------------------------------------------- 手动粘贴公文

def create_manual_notice(title, text, url=""):
    text = (text or "").strip()
    if len(text) < 8:
        return {"ok": False, "error": "请粘贴公文正文（至少 8 个字）。"}
    title = (title or "").strip()
    if not title:
        first_line = text.split("\n", 1)[0].strip()
        title = first_line if len(first_line) <= 56 else first_line[:54] + "…"
    content = text
    nid = "m_" + hashlib.md5((title + content + store.now_iso()).encode("utf-8")).hexdigest()[:10]
    notice = {
        "id": nid, "url": (url or "").strip(), "title": title[:120], "content": content,
        "published_at": store.now_iso(), "source_id": "manual", "source_name": "公文通·手动粘贴",
        "fetched_at": store.now_iso(), "is_new": True, "manual": True, "parse_error": False,
    }
    cfg = config_mod.get_config()
    rule = notices.rule_analyze_notice(notice, cfg)
    analysis = rule
    engine_note = "规则引擎"
    if config_mod.llm_ready(cfg):
        try:
            raw = notices.llm_analyze_notice(notice, cfg, rule)
            analysis = notices.merge_llm_notice(rule, raw, notice)
            analysis["content_hash"] = _content_hash(notice)
            engine_note = "大模型 + 规则引擎"
        except Exception as e:
            analysis["llm_error"] = str(e)[:100]
            engine_note = "规则引擎（大模型调用失败，已降级）"
    notice["analysis"] = analysis

    def handler(data):
        if not isinstance(data, list):
            data = []
        data.insert(0, notice)
        del data[:-90]

    store.update("notices", [], handler)
    label = analysis.get("level") or "中"
    notifier.push("notice", "【粘贴解析·%s重要】%s" % (label, notice["title"][:40]),
                  analysis.get("summary") or "", ref_id=nid, important=label == "高")
    return {"ok": True, "notice": notice, "engine_note": engine_note}


# ---------------------------------------------------------------- 对话式 Agent

def _is_fresh(key, minutes):
    meta = store.read("meta", {})
    last = store.parse_iso(meta.get(key))
    return bool(last and (store.now() - last).total_seconds() < float(minutes) * 60)


def _brief_items(items, limit=5):
    out = []
    for it in items[:limit]:
        a = it.get("analysis") or {}
        out.append({
            "id": it["id"], "title": it["title"],
            "importance": a.get("importance"), "label": news.importance_label(a.get("importance")),
            "level": a.get("level"), "score": a.get("score"),
            "summary": a.get("summary") or "",
        })
    return out


def _record_chat_trace(text, steps, started, reply, status="done", error=None):
    try:
        duration = int((store.now() - store.parse_iso(started)).total_seconds() * 1000)
    except Exception:
        duration = 0
    trace = {
        "id": store.new_id("chat_"), "kind": "chat", "title": "对话：" + (text[:22] + ("…" if len(text) > 22 else "")),
        "status": status, "started_at": started, "finished_at": store.now_iso(),
        "duration_ms": duration, "created_at": started,
        "steps": steps, "result": {}, "error": error, "summary": (reply or "")[:120].replace("\n", " "),
        "user_input": text,
    }

    def handler(data):
        if not isinstance(data, list):
            data = []
        data.append(trace)
        del data[:-30]

    store.update("traces", [], handler)


def _chat_step(steps, name, tool, detail):
    steps.append({"name": name, "tool": tool, "status": "done", "detail": detail, "ms": 0})


CHAT_CTX = {"pending": None, "ts": 0.0}


def _create_reminder_from_parse(title, due, steps, raw_text, assumptions=None, extra_note=""):
    _chat_step(steps, "校验并补全提醒信息", "compose_reminder", "事项：%s；时间：%s" % (title, store.human_dt(due)))
    res = reminders.add_reminder(title, due, source="chat", raw_text=raw_text)
    if not res.get("ok"):
        _chat_step(steps, "写入提醒清单", "schedule_reminder", "写入失败：" + res.get("error", ""))
        return {"ok": False, "intent": "reminder", "reply": "提醒创建失败：%s" % res.get("error"), "steps": steps}
    _chat_step(steps, "写入提醒清单", "schedule_reminder", "已创建提醒 %s，到点将弹窗并发送系统通知" % res["reminder"]["id"])
    reply = "好的，已为你设置提醒：\n事项：%s\n时间：%s" % (title, store.human_dt(due))
    if extra_note:
        reply += "\n" + extra_note
    if assumptions:
        reply += "\n说明：" + "；".join(assumptions)
    reply += "\n到时间后我会在页面弹出提醒，并发送系统通知。你可以在「提醒事项」中修改或标记完成。"
    return {"ok": True, "intent": "reminder", "reply": reply, "steps": steps, "reminder": res["reminder"]}


def _chat_reminder(text, steps):
    parsed = reminders.parse_reminder_text(text)
    if not parsed.get("ok"):
        missing = parsed.get("missing") or []
        _chat_step(steps, "解析提醒时间与事项", "parse_reminder_time", "信息不完整：" + parsed.get("error", ""))
        error = parsed.get("error") or "信息不完整"
        if parsed.get("due_at"):
            # 已识别时间但缺少事项：记住上下文，等用户补充
            CHAT_CTX.update(pending={"kind": "need_title", "due_at": parsed["due_at"], "raw": text}, ts=time.time())
            reply = "%s\n（直接回复要做的事即可，例如：交高数作业）" % error
        elif parsed.get("title_hint"):
            # 已识别事项但缺少时间：记住上下文，等用户补充
            CHAT_CTX.update(pending={"kind": "need_time", "title": parsed["title_hint"], "raw": text}, ts=time.time())
            reply = "%s\n（直接回复时间即可，例如：明天下午3点）" % error
        else:
            reply = ("%s\n\n你可以这样说：\n· 明天下午3点提醒我交高数作业\n· 12月25日晚上8点半 小组汇报\n· 3天后提醒我提交实践报告" % error)
        return {"ok": True, "intent": "reminder", "reply": reply, "steps": steps, "missing": missing}
    CHAT_CTX["pending"] = None
    return _create_reminder_from_parse(parsed["title"], parsed["due_at"], steps, text, parsed.get("assumptions"))


def _chat_reschedule(text, steps):
    plan = reminders.plan_reschedule(text)
    if not plan.get("ok"):
        _chat_step(steps, "解析改期指令", "parse_reschedule", plan.get("error") or "未能解析")
        return {"ok": True, "intent": "reminder",
                "reply": "%s\n\n可以这样说：\n· 把交高数作业改到后天下午4点\n· 推迟30分钟\n· 改到明天上午10点（未指定事项时，默认修改最近创建的待办）" % plan.get("error"),
                "steps": steps}
    _chat_step(steps, "解析改期指令", "parse_reschedule",
               "目标提醒：%s；原时间：%s；新时间：%s" % (
                   plan["title"], store.human_dt(plan["old_due"]), store.human_dt(plan["new_due"])))
    res = reminders.reschedule_reminder(plan["reminder_id"], plan["new_due"])
    if not res.get("ok"):
        _chat_step(steps, "更新提醒时间", "reschedule_reminder", "修改失败：" + res.get("error", ""))
        return {"ok": False, "intent": "reminder", "reply": "调整失败：%s" % res.get("error"), "steps": steps}
    _chat_step(steps, "更新提醒时间", "reschedule_reminder",
               "已从 %s 调整到 %s，通知状态已重置" % (store.human_dt(plan["old_due"]), store.human_dt(plan["new_due"])))
    reply = ("好的，已将提醒「%s」的时间从 %s 调整到 %s。\n"
             "原定时间不再触发，到新时间后会重新弹窗并发送系统通知。") % (
        plan["title"], store.human_dt(plan["old_due"]), store.human_dt(plan["new_due"]))
    return {"ok": True, "intent": "reminder", "reply": reply, "steps": steps, "reminder": res.get("reminder")}


def _try_chat_followup(text, steps):
    """多轮补全：上一轮提醒缺少时间或事项时，本轮直接补充信息即可完成设置。"""
    ctx = CHAT_CTX.get("pending")
    if not ctx:
        return None
    if time.time() - float(CHAT_CTX.get("ts") or 0) > 600:
        CHAT_CTX["pending"] = None
        return None
    if re.search(r"^(取消|算了|不用了|不要了|没事了|先不)", text):
        CHAT_CTX["pending"] = None
        _chat_step(steps, "读取对话上下文", "chat_context", "用户取消上一轮未完成的提醒设置")
        return {"ok": True, "intent": "reminder", "reply": "好的，已取消刚才的提醒设置。还有其他需要帮忙的吗？", "steps": steps}
    if re.search(r"新闻|商讯|资讯|财经|简报|商情|政策|国际|时政|局势|公文|通知|公告|教务|学院", text):
        CHAT_CTX["pending"] = None
        return None
    kind = ctx.get("kind")
    if kind == "need_time":
        parsed = reminders.parse_reminder_text(text)
        due = parsed.get("due_at") if parsed else None
        if not due:
            _chat_step(steps, "读取对话上下文", "chat_context", "上一轮在等待补充时间，但本轮未识别到时间")
            return {"ok": True, "intent": "reminder",
                    "reply": "还是没识别到具体时间。请直接回复时间，例如：明天下午3点 / 12月25日晚上8点半。",
                    "steps": steps}
        _chat_step(steps, "读取对话上下文", "chat_context",
                   "结合上一轮事项「%s」与本轮补充的时间完成设置" % ctx.get("title"))
        CHAT_CTX["pending"] = None
        return _create_reminder_from_parse(ctx["title"], due, steps, (ctx.get("raw") or "") + " / " + text, parsed.get("assumptions"))
    if kind == "need_title":
        parsed = reminders.parse_reminder_text(text)
        if parsed.get("ok"):
            title, due = parsed["title"], parsed["due_at"]
        else:
            title = reminders.clean_title_text(text)
            due = ctx.get("due_at")
        if not title:
            _chat_step(steps, "读取对话上下文", "chat_context", "上一轮在等待补充事项，但本轮未识别到事项")
            return {"ok": True, "intent": "reminder", "reply": "没听清要提醒你做什么，请直接回复事项，例如：交高数作业。", "steps": steps}
        _chat_step(steps, "读取对话上下文", "chat_context",
                   "结合上一轮时间 %s 与本轮补充的事项「%s」完成设置" % (store.human_dt(due), title))
        CHAT_CTX["pending"] = None
        return _create_reminder_from_parse(title, due, steps, (ctx.get("raw") or "") + " / " + text, [])
    CHAT_CTX["pending"] = None
    return None


def _chat_news(text, steps, cfg):
    ncfg = cfg.get("news") or {}
    fresh = _is_fresh("last_news_refresh", ncfg.get("refresh_minutes", 30))
    items = store.read("news", []) or []
    if fresh and items:
        _chat_step(steps, "检查情报时效", "check_freshness", "缓存仍在有效期内，直接读取 %d 条资讯" % len(items))
    else:
        _chat_step(steps, "检查情报时效", "check_freshness", "情报已过期或为空，触发新闻情报更新流水线")
        job = Job("news", "对话触发：新闻情报更新")
        try:
            with PIPELINE_LOCK:
                pipeline_news(job, cfg, trigger="chat")
            for st in job.steps:
                steps.append({k: v for k, v in st.items() if not k.startswith("_")})
            items = store.read("news", []) or []
        except Exception as e:
            if items:
                _chat_step(steps, "降级处理", "fallback_cache", "实时更新失败，改用本地缓存回答")
            else:
                _chat_step(steps, "降级处理", "fallback_cache", "实时更新失败：" + str(e)[:80])
                return {"ok": False, "intent": "news", "reply": "暂时无法获取新闻资讯：%s" % str(e)[:120], "steps": steps}
    items = news.sort_items(items)
    top = items[:5]
    if not top:
        return {"ok": True, "intent": "news", "reply": "目前还没有新闻资讯数据，可以稍后再试，或检查网络连接。", "steps": steps}
    followed_names = []
    for it in top:
        for c in ((it.get("analysis") or {}).get("followed_companies") or []):
            if c not in followed_names:
                followed_names.append(c)
    lines = ["为你梳理了最新 %d 条重点资讯（商业财经 / 政策 / 国际局势 / 国内时政）：" % len(top)]
    if followed_names:
        lines.append("（已按你的关注优先展示：%s）" % "、".join(followed_names))
    for i, it in enumerate(top, 1):
        a = it.get("analysis") or {}
        ntype = a.get("news_type") or "商业财经"
        tag = ("%s·%s" % (ntype, news.importance_label(a.get("importance")))) if ntype != "商业财经" else news.importance_label(a.get("importance"))
        lines.append("%d. [%s] %s（%s）" % (i, tag, it["title"], it.get("source", "")))
        lines.append("   摘要：%s" % (a.get("summary") or ""))
        if a.get("impact"):
            lines.append("   影响：%s · %s" % (a.get("direction", "中性"), a.get("impact")))
    lines.append("完整列表与逐条解析已同步到「新闻情报」板块。")
    _chat_step(steps, "生成新闻简报", "compose_digest", "汇总 %d 条重点资讯及影响解析" % len(top))
    return {"ok": True, "intent": "news", "reply": "\n".join(lines), "steps": steps, "items": _brief_items(top)}


def _chat_notices(text, steps, cfg):
    ncfg = cfg.get("notices") or {}
    fresh = _is_fresh("last_notices_refresh", ncfg.get("refresh_minutes", 60))
    items = store.read("notices", []) or []
    if fresh and items:
        _chat_step(steps, "检查公文时效", "check_freshness", "缓存仍在有效期内，直接读取 %d 条公文" % len(items))
    else:
        _chat_step(steps, "检查公文时效", "check_freshness", "公文数据已过期或为空，触发公文抓取与评估流水线")
        job = Job("notices", "对话触发：校园公文更新")
        try:
            with PIPELINE_LOCK:
                pipeline_notices(job, cfg, trigger="chat")
            for st in job.steps:
                steps.append({k: v for k, v in st.items() if not k.startswith("_")})
            items = store.read("notices", []) or []
        except Exception as e:
            if items:
                _chat_step(steps, "降级处理", "fallback_cache", "实时抓取失败，改用本地缓存回答")
            else:
                _chat_step(steps, "降级处理", "fallback_cache", "实时抓取失败：" + str(e)[:80])
                return {"ok": False, "intent": "notices", "reply": "暂时无法获取校园公文：%s" % str(e)[:120], "steps": steps}
    items = notices.sort_notices(items)
    top = items[:3]
    if not top:
        return {"ok": True, "intent": "notices", "reply": "目前还没有公文数据，可以稍后再试。", "steps": steps}
    lines = ["为你筛出当前最值得关注的 %d 条校园公文：" % len(top)]
    for i, n in enumerate(top, 1):
        a = n.get("analysis") or {}
        lines.append("%d. [%s重要 · %d分] %s（%s）" % (i, a.get("level", "中"), a.get("score", 0), n["title"], n.get("source_name", "")))
        lines.append("   摘要：%s" % (a.get("summary") or ""))
        reasons = [r for r in (a.get("reasons") or [])[:2]]
        if reasons:
            lines.append("   为什么重要：%s" % "；".join(reasons))
        dl = a.get("deadline") or {}
        if dl.get("date"):
            lines.append("   截止时间：%s（建议尽快处理或设为提醒）" % store.human_dt(dl["date"]))
        if a.get("advice"):
            lines.append("   建议：%s" % a["advice"])
    lines.append("完整排序与评估依据已同步到「公文通」板块。")
    _chat_step(steps, "生成公文重点简报", "compose_digest", "按重要度筛选并解读前 %d 条公文" % len(top))
    return {"ok": True, "intent": "notices", "reply": "\n".join(lines), "steps": steps, "items": _brief_items(top)}


def _chat_help():
    reply = (
        "你好，我是商科奶娃 Agent，可以帮你做这些事：\n"
        "1. 新闻情报：说“来一份今日新闻简报”，我会抓取商业财经、政策、国际局势与国内时政资讯并解析影响；\n"
        "2. 校园公文：说“最近有哪些重要公文”，我会抓取学院与教务通知，按你的身份判断重要程度；\n"
        "3. 提醒事项：说“明天下午3点提醒我交高数作业”，缺少时间或事项我会追问；"
        "说“把交高数作业改到后天下午4点”可以修改已有提醒；\n"
        "4. 关注公司：说“关注宁德时代”，相关新闻会置顶并优先推送；说“取消关注宁德时代”可取消。\n"
        "你也可以直接在左侧对应板块中操作。"
    )
    steps = [{"name": "识别用户意图", "tool": "intent_router", "status": "done", "detail": "未命中具体任务，返回能力说明", "ms": 0}]
    return {"ok": True, "intent": "help", "reply": reply, "steps": steps}


def _chat_follow(text, steps, action, company=""):
    if action == "list":
        cfg = config_mod.get_config()
        cur = ((cfg.get("watchlist") or {}).get("companies") or [])
        _chat_step(steps, "读取关注列表", "watchlist", "当前关注 %d 家公司" % len(cur))
        if not cur:
            reply = "你还没有关注任何公司。可以在「新闻情报」页面点击公司标签关注，或直接说“关注宁德时代”。"
        else:
            reply = "你当前关注了 %d 家公司：%s。\n它们的相关新闻会排在新闻情报列表最前，并在推送时优先通知你。" % (len(cur), "、".join(cur))
        return {"ok": True, "intent": "follow", "reply": reply, "steps": steps}
    res = set_follow_company(company, action)
    if not res.get("ok"):
        _chat_step(steps, "更新关注列表", "watchlist", "操作失败：" + (res.get("error") or ""))
        return {"ok": False, "intent": "follow", "reply": res.get("error") or "操作失败", "steps": steps}
    matched = (res.get("detail") or {}).get("matched", 0)
    if action == "remove":
        _chat_step(steps, "更新关注列表", "watchlist", "已取消关注「%s」，并重新排序资讯" % company)
        reply = "已取消关注「%s」。后续推送不再优先展示该公司的新闻。" % company
    else:
        _chat_step(steps, "更新关注列表", "watchlist", "已关注「%s」，当前资讯中命中 %d 条并已置顶" % (company, matched))
        reply = ("已关注「%s」。\n接下来：它的相关新闻会排在新闻情报列表最前，并在更新时优先推送给你。"
                 "当前资讯中命中 %d 条，已置顶。") % (company, matched)
    return {"ok": True, "intent": "follow", "reply": reply, "steps": steps, "companies": res.get("companies")}


EDIT_KW_RE = re.compile(
    r"改到|改成|改为|推迟到|延后到|提前到|换到|换成|挪到|调整到|调到|改在|"
    r"(?:推迟|延后|提前)\s*[0-9一二两三四五六七八九十]+")


def handle_chat(text):
    text = (text or "").strip()
    if not text:
        return {"ok": False, "reply": "请输入你想让 Agent 做的事情。", "steps": [], "intent": "help"}
    started = store.now_iso()
    cfg = config_mod.get_config()
    steps = []
    reply_holder = None

    cn = text.translate(str.maketrans("０１２３４５６７８９", "0123456789"))
    reminder_kw = bool(re.search(r"提醒|闹钟|叫我|别忘|记得|待办|日程", cn))
    notice_kw = bool(re.search(r"公文|通知|公告|教务|学院|校历|选课|考试安排|学校|公示", cn))
    news_kw = bool(re.search(r"新闻|商讯|资讯|财经|热点|早报|晚报|简报|商情|市场|行情|经济|商业|政策|国际局势|时政|局势", cn))
    time_hint = bool(re.search(r"分钟|小时|天|周|星期|月|日|点|时|[:：]|今天|明天|后天|今晚|明晚|上午|下午|晚上|中午|早上", cn))
    edit_kw = bool(EDIT_KW_RE.search(cn))
    m_follow_del = re.match(r"^(?:帮我|请)?\s*(?:取消关注|不再关注|取关)\s*([\u4e00-\u9fa5A-Za-z0-9·]{2,16})$", cn)
    m_follow_add = re.match(r"^(?:帮我|请)?\s*(?:关注|收藏)(?:一下)?\s*([\u4e00-\u9fa5A-Za-z0-9·]{2,16})$", cn)
    if m_follow_add and re.search(r"新闻|资讯|简报|商情|公文|通知|公众号", m_follow_add.group(1)):
        m_follow_add = None
    follow_list_kw = bool(re.search(r"我?关注(?:了)?(?:的)?(?:哪些|什么)?公司", cn))

    intent = "help"
    if m_follow_del:
        intent = "follow"
        _chat_step(steps, "识别用户意图", "intent_router", "识别为「取消关注公司」任务")
        reply_holder = _chat_follow(text, steps, "remove", m_follow_del.group(1))
    elif m_follow_add:
        intent = "follow"
        _chat_step(steps, "识别用户意图", "intent_router", "识别为「关注公司」任务")
        reply_holder = _chat_follow(text, steps, "add", m_follow_add.group(1))
    elif follow_list_kw:
        intent = "follow"
        _chat_step(steps, "识别用户意图", "intent_router", "识别为「查看关注公司」任务")
        reply_holder = _chat_follow(text, steps, "list")
    elif edit_kw:
        intent = "reminder"
        _chat_step(steps, "识别用户意图", "intent_router", "识别到时间变更，识别为「修改已有提醒」任务")
        reply_holder = _chat_reschedule(text, steps)
    if reply_holder is None:
        reply_holder = _try_chat_followup(text, steps)
    if reply_holder is None:
        if (reminder_kw and not (news_kw or notice_kw)) or (reminder_kw and time_hint and "提醒" in text):
            intent = "reminder"
            _chat_step(steps, "识别用户意图", "intent_router", "识别为「提醒事项」任务")
            reply_holder = _chat_reminder(text, steps)
        elif notice_kw:
            intent = "notices"
            _chat_step(steps, "识别用户意图", "intent_router", "识别为「校园公文」任务")
            reply_holder = _chat_notices(text, steps, cfg)
        elif news_kw:
            intent = "news"
            _chat_step(steps, "识别用户意图", "intent_router", "识别为「新闻情报」任务")
            reply_holder = _chat_news(text, steps, cfg)
        elif time_hint:
            parsed = reminders.parse_reminder_text(text)
            if parsed.get("ok"):
                intent = "reminder"
                _chat_step(steps, "识别用户意图", "intent_router", "包含时间信息，识别为「提醒事项」任务")
                reply_holder = _chat_reminder(text, steps)
            else:
                reply_holder = _chat_help()
        else:
            reply_holder = _chat_help()

    _record_chat_trace(text, steps, started, reply_holder.get("reply", ""),
                       status="done" if reply_holder.get("ok", True) else "error")
    reply_holder["intent"] = reply_holder.get("intent") or intent
    return reply_holder


# ---------------------------------------------------------------- 状态汇总

def get_state():
    cfg = config_mod.get_config()
    meta = store.read("meta", {})
    today = store.now().strftime("%Y-%m-%d")

    news_items = store.read("news", []) or []
    for it in news_items:
        an = it.get("analysis")
        if not an:
            it["analysis"] = news.rule_analyze(it, cfg)
        elif "companies" not in an or "is_followed" not in an or "news_type" not in an:
            it["analysis"] = news.attach_companies(an, it, cfg)
    news_items = news.sort_items(news_items)

    notice_items = store.read("notices", []) or []
    for n in notice_items:
        if not n.get("analysis"):
            n["analysis"] = notices.rule_analyze_notice(n, cfg)
    notice_items = notices.sort_notices(notice_items)

    rems = reminders.list_reminders()
    pending = [r for r in rems if r.get("status") == "pending"]
    notifs = notifier.list_notifications()
    traces = (store.read("traces", []) or [])[-12:]

    urgent_notices = 0
    horizon = store.now() + timedelta(days=7)
    for n in notice_items:
        dl = ((n.get("analysis") or {}).get("deadline") or {}).get("date")
        dt = store.parse_iso(dl)
        if dt and store.now() <= dt <= horizon:
            urgent_notices += 1

    active_job = None
    with JOBS_LOCK:
        for j in JOBS.values():
            if j.status == "running":
                active_job = j.to_dict()
                break

    stats = {
        "news_total": len(news_items),
        "news_today": sum(1 for it in news_items if (it.get("published_at") or "").startswith(today)),
        "news_important": sum(1 for it in news_items if int((it.get("analysis") or {}).get("importance") or 0) >= 4),
        "notices_total": len(notice_items),
        "notices_high": sum(1 for n in notice_items if (n.get("analysis") or {}).get("level") == "高"),
        "notices_urgent": urgent_notices,
        "reminders_pending": len(pending),
        "reminders_today": sum(1 for r in pending if (r.get("due_at") or "").startswith(today)),
        "unread": sum(1 for n in notifs if not n.get("read")),
    }
    return {
        "server_time": store.now_iso(),
        "config": config_mod.public_config(cfg),
        "stats": stats,
        "news": news_items,
        "notices": notice_items,
        "reminders": rems,
        "notifications": notifs[-40:],
        "traces": list(reversed(traces)),
        "meta": meta,
        "active_job": active_job,
        "rules": rules.get_rules(),
    }


def reapply_rules():
    """规则保存后立即重算（规则引擎解析的条目），大模型解析结果保持不变。返回重算条数。"""
    cfg = config_mod.get_config()
    news_items = store.read("news", []) or []
    changed_news = 0
    for it in news_items:
        an = it.get("analysis") or {}
        if an.get("engine") == "llm":
            continue
        fresh = news.rule_analyze(it, cfg)
        it["analysis"] = fresh
        it["category"] = fresh.get("category") or it.get("category")
        changed_news += 1
    news_items = news.sort_items(news_items)
    store.write("news", news_items)

    notice_items = store.read("notices", []) or []
    changed_notices = 0
    for n in notice_items:
        an = n.get("analysis") or {}
        if an.get("engine") == "llm":
            continue
        n["analysis"] = notices.rule_analyze_notice(n, cfg)
        changed_notices += 1
    notice_items = notices.sort_notices(notice_items)
    store.write("notices", notice_items)
    return {"news": changed_news, "notices": changed_notices}


def reapply_follow():
    """关注公司变化后：更新每条资讯的公司标签与关注标记，并重新排序（关注公司置顶）。"""
    cfg = config_mod.get_config()
    news_items = store.read("news", []) or []
    matched = 0
    for it in news_items:
        an = it.get("analysis") or {}
        if an.get("engine") == "llm":
            it["analysis"] = news.attach_companies(an, it, cfg)
        else:
            fresh = news.rule_analyze(it, cfg)
            it["analysis"] = fresh
            it["category"] = fresh.get("category") or it.get("category")
        if (it.get("analysis") or {}).get("is_followed"):
            matched += 1
    news_items = news.sort_items(news_items)
    store.write("news", news_items)
    return {"matched": matched, "total": len(news_items)}


def set_follow_company(company, action="add"):
    """关注 / 取消关注一家公司，立即重排资讯并返回命中条数。"""
    cfg = config_mod.get_config()
    company = re.sub(r"\s+", "", str(company or ""))[:20]
    if len(company) < 2:
        return {"ok": False, "error": "请输入至少 2 个字的公司名称。"}
    cur = [str(x).strip() for x in ((cfg.get("watchlist") or {}).get("companies") or []) if str(x).strip()]
    if action == "remove":
        cur = [x for x in cur if x.lower() != company.lower()]
    else:
        if not any(x.lower() == company.lower() for x in cur):
            if len(cur) >= 20:
                return {"ok": False, "error": "最多同时关注 20 家公司，请先取消部分关注。"}
            cur.append(company)
    config_mod.save_config({"watchlist": {"companies": cur}})
    res = reapply_follow()
    return {"ok": True, "companies": cur, "detail": res}
