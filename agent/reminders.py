"""提醒事项模块：自然语言时间解析、增删改、到点触发与系统通知。"""
import re
from datetime import datetime, timedelta

from . import config as config_mod
from . import notifier, store

_FW_TRANS = str.maketrans("０１２３４５６７８９：．", "0123456789:.")
_WEEKDAY = {"一": 0, "二": 1, "三": 2, "四": 3, "五": 4, "六": 5, "日": 6, "天": 6,
            "1": 0, "2": 1, "3": 2, "4": 3, "5": 4, "6": 5, "7": 6}
_CN_DIGIT = {"零": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
_PERIOD_DEFAULT = {"凌晨": 6, "清晨": 7, "早上": 8, "早晨": 8, "上午": 9, "中午": 12, "下午": 15, "傍晚": 18, "晚上": 20, "夜里": 21, "夜间": 21}


def _cn_num(token):
    token = (token or "").strip()
    if not token:
        return None
    if token.isdigit():
        return int(token)
    if token == "十":
        return 10
    if "十" in token:
        left, _, right = token.partition("十")
        tens = _CN_DIGIT.get(left, 1) if left else 1
        ones = _CN_DIGIT.get(right, 0) if right else 0
        return tens * 10 + ones
    if len(token) == 1 and token in _CN_DIGIT:
        return _CN_DIGIT[token]
    return None


def _apply_period(hour, minute, period):
    """根据上午/下午等修饰词换算 24 小时制，返回 (hour, minute, add_days)。"""
    add_days = 0
    if period in ("下午", "晚上", "傍晚", "夜里", "夜间"):
        if hour == 12 and period in ("晚上", "夜里", "夜间"):
            hour, add_days = 0, 1
        elif hour < 12:
            hour += 12
    elif period == "中午":
        if hour < 11:
            hour += 12
    elif period == "凌晨":
        if hour == 12:
            hour = 0
    return hour, minute, add_days


_TITLE_PREFIX_RE = re.compile(
    r"^(?:请|麻烦|帮我|帮忙|记得|别忘了|别忘记|到时候|到点|到了|准时|提醒我一下|提醒我|提醒|叫我|通知我|在|于)\s*")
_TITLE_SUFFIX_RE = re.compile(
    r"\s*(?:提醒我一下|提醒我|提醒一下|提醒|叫我|通知我|喊我|别忘了|记得|一下|哦|啊|呀|吧|哈)+$")


def clean_title_text(text):
    """清理提醒事项标题前后的口语化指令词与标点。"""
    t = re.sub(r"[，,。；;、!！?？~～]+", " ", text or "")
    t = re.sub(r"\s+", " ", t).strip()
    for _ in range(5):
        nt = _TITLE_PREFIX_RE.sub("", t).strip()
        if nt == t:
            break
        t = nt
    t = _TITLE_SUFFIX_RE.sub("", t)
    return t.strip(" ，,。:：-")[:60]


def parse_reminder_text(text, now=None, allow_empty_title=False):
    """解析“明天下午3点提醒我交作业”这类自然语言。

    返回 {"ok": True, "title", "due_at", "assumptions": [...]} 或
         {"ok": False, "missing": [...], "error": "..."}
    allow_empty_title=True 时只解析时间（用于“改到后天下午4点”这类改期指令）。
    """
    now = (now or store.now()).replace(second=0, microsecond=0)
    raw = text or ""
    s = raw.translate(_FW_TRANS).strip()
    spans = []
    assumptions = []

    def cut(start, end):
        spans.append((start, end))

    date_val = None
    time_val = None
    period_hint = ""
    relative_resolved = False

    # 1) 相对时间：X分钟后 / X小时后 / X天后 / X周后
    m = re.search(r"([0-9]+|[一二两三四五六七八九十]+)\s*(分钟|个小时|小时|天|周|星期)\s*(?:之后|以后|后)", s)
    if m:
        n = _cn_num(m.group(1))
        if n is not None:
            unit = m.group(2)
            delta = {"分钟": timedelta(minutes=n), "个小时": timedelta(hours=n), "小时": timedelta(hours=n),
                     "天": timedelta(days=n), "周": timedelta(weeks=n), "星期": timedelta(weeks=n)}[unit]
            date_val = (now + delta).date()
            time_val = (now + delta).hour * 60 + (now + delta).minute
            relative_resolved = True
            cut(m.start(), m.end())

    # 2) 日期
    if not relative_resolved:
        # 2.1 显式年月日
        m = re.search(r"(20\d{2})\s*[年./-]\s*(\d{1,2})\s*[月./-]\s*(\d{1,2})\s*[日号]?", s)
        if m:
            try:
                date_val = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3))).date()
                cut(m.start(), m.end())
            except ValueError:
                return {"ok": False, "missing": ["date"], "error": "日期不太对，请检查一下年月日。"}
        # 2.2 月日（无年份）
        if date_val is None:
            m = re.search(r"(\d{1,2})\s*月\s*(\d{1,2})\s*[日号]?", s)
            if m:
                month, day = int(m.group(1)), int(m.group(2))
                try:
                    year = now.year
                    cand = datetime(year, month, day).date()
                    if (now.date() - cand).days > 180:
                        cand = datetime(year + 1, month, day).date()
                    date_val = cand
                    cut(m.start(), m.end())
                except ValueError:
                    return {"ok": False, "missing": ["date"], "error": "日期不太对，请检查一下月和日。"}
        # 2.3 今天/明天/后天 等
        if date_val is None:
            m = re.search(r"(大后天|后天|明天|明日|明晚|明早|今天|今日|今晚|今早)", s)
            if m:
                word = m.group(1)
                offset = {"今天": 0, "今日": 0, "今晚": 0, "今早": 0, "明天": 1, "明日": 1, "明晚": 1, "明早": 1,
                          "后天": 2, "大后天": 3}[word]
                date_val = (now + timedelta(days=offset)).date()
                if word in ("今晚", "明晚"):
                    period_hint = "晚上"
                elif word in ("今早", "明早"):
                    period_hint = "早上"
                cut(m.start(), m.end())
        # 2.4 周几 / 下周几
        if date_val is None:
            m = re.search(r"(下下|下个|下|本|这|这个)?\s*(?:周|星期|礼拜)\s*([一二三四五六日天1-7])", s)
            if m:
                prefix, wd = m.group(1) or "", _WEEKDAY[m.group(2)]
                monday = now.date() - timedelta(days=now.weekday())
                if prefix in ("下", "下个"):
                    date_val = monday + timedelta(days=7 + wd)
                elif prefix == "下下":
                    date_val = monday + timedelta(days=14 + wd)
                elif prefix in ("本", "这", "这个"):
                    date_val = monday + timedelta(days=wd)
                else:
                    diff = (wd - now.weekday()) % 7
                    date_val = now.date() + timedelta(days=diff)
                cut(m.start(), m.end())

        # 3) 时间
        m = re.search(
            r"(凌晨|清晨|早上|早晨|上午|中午|下午|傍晚|晚上|夜里|夜间)?\s*"
            r"(\d{1,2}|[一二两三四五六七八九十]{1,3})\s*(?:点|时)\s*(?:(半|整|\d{1,2})\s*分?)?", s)
        if not m:
            m = re.search(r"(凌晨|清晨|早上|早晨|上午|中午|下午|傍晚|晚上|夜里|夜间)?\s*(\d{1,2})[:：](\d{2})(?!\d)", s)
            if m:
                period = m.group(1) or period_hint
                hour, minute = int(m.group(2)), int(m.group(3))
                if hour > 23 or minute > 59:
                    return {"ok": False, "missing": ["time"], "error": "时间不太对，请检查一下小时和分钟。"}
                hour, minute, add_days = _apply_period(hour, minute, period)
                time_val = hour * 60 + minute
                if add_days:
                    date_val = (date_val + timedelta(days=add_days)) if date_val is not None else (now.date() + timedelta(days=add_days))
                cut(m.start(), m.end())
        else:
            period = m.group(1) or period_hint
            hour = _cn_num(m.group(2))
            if hour is None:
                return {"ok": False, "missing": ["time"], "error": "时间不太对，请检查一下小时和分钟。"}
            tail = m.group(3) or ""
            if tail == "半":
                minute = 30
            elif tail in ("整", ""):
                minute = 0
            else:
                minute = int(tail)
            if hour > 24 or minute > 59:
                return {"ok": False, "missing": ["time"], "error": "时间不太对，请检查一下小时和分钟。"}
            if hour == 24:
                hour, add_days = 0, 1
                time_val = 0
            else:
                if not period and 1 <= hour <= 6:
                    hour += 12
                    assumptions.append("未说明上午或下午，按下午 %d 点理解" % (hour - 12))
                hour, minute, add_days = _apply_period(hour, minute, period)
                if not period and hour == 12:
                    assumptions.append("未说明上午或下午，按中午 12 点理解")
                time_val = hour * 60 + minute
            if add_days:
                date_val = (date_val + timedelta(days=add_days)) if date_val is not None else (now.date() + timedelta(days=add_days))
            cut(m.start(), m.end())

    if date_val is None and time_val is None:
        return {"ok": False, "missing": ["time"], "title_hint": clean_title_text(s),
                "error": "没有识别到提醒时间。请补充具体时间，例如“明天下午3点提醒我交作业”。"}

    # 4) 组合日期与时间
    if date_val is None:
        cand = now.replace(hour=time_val // 60, minute=time_val % 60)
        if cand <= now:
            cand = cand + timedelta(days=1)
            assumptions.append("未说明日期，按最近的明天处理")
        else:
            assumptions.append("未说明日期，按今天处理")
        due = cand
    elif time_val is None:
        if period_hint:
            hh = _PERIOD_DEFAULT.get(period_hint, 9)
            assumptions.append("未说明具体时间，按%s %d:00 处理" % (period_hint, hh))
        else:
            hh = 9
            assumptions.append("未说明具体时间，默认按上午 9:00 处理")
        due = datetime(date_val.year, date_val.month, date_val.day, hh, 0)
    else:
        due = datetime(date_val.year, date_val.month, date_val.day, time_val // 60, time_val % 60)

    if due <= now:
        return {"ok": False, "missing": ["time"],
                "error": "这个时间（%s）已经过去了，请重新指定一个未来的时间。" % store.human_dt(due.isoformat())}

    # 5) 提取事项标题：去掉已识别的时间片段
    pieces, last = [], 0
    for start, end in sorted(spans):
        if start > last:
            pieces.append(s[last:start])
        last = max(last, end)
    pieces.append(s[last:])
    title = clean_title_text("".join(pieces))
    if not title and not allow_empty_title:
        return {"ok": False, "missing": ["title"],
                "error": "已识别到时间（%s），但没识别到要提醒的事项，请补充要做什么。" % store.human_dt(due.isoformat()),
                "due_at": due.isoformat()}

    return {
        "ok": True,
        "title": title,
        "due_at": due.strftime("%Y-%m-%dT%H:%M:00"),
        "assumptions": assumptions,
    }


# ---------------------------------------------------------------- 修改已有提醒（条件变化）

_EDIT_SHIFT_RE = re.compile(r"(推迟|延后|提前)\s*([0-9]+|[一二两三四五六七八九十]+)\s*(分钟|个小时|小时|天)")
_EDIT_SET_RE = re.compile(r"(?:改到|改成|改为|推迟到|延后到|提前到|换到|换成|挪到|调整到|调到|改在|放在)\s*(.+)$")


def _longest_common_substring_len(a, b):
    if not a or not b:
        return 0
    a, b = a.lower(), b.lower()
    dp = [0] * (len(b) + 1)
    best = 0
    for ca in a:
        prev = 0
        for j, cb in enumerate(b, 1):
            cur = dp[j]
            if ca == cb:
                dp[j] = prev + 1
                if dp[j] > best:
                    best = dp[j]
            else:
                dp[j] = 0
            prev = cur
    return best


def _clean_edit_target(pre):
    """从“把交高数作业改到……”里提取被修改提醒的标题线索。"""
    t = (pre or "").strip()
    for _ in range(4):
        nt = re.sub(r"^(?:请|麻烦|帮我|帮忙|把|将|给|那个|这个)\s*", "", t).strip()
        if nt == t:
            break
        t = nt
    t = t.strip("「」『』《》\"'“”‘’ ")
    t = re.sub(r"(?:的)?(?:提醒|待办事项|待办|时间|事项|日程)$", "", t).strip()
    return t


def _find_pending_target(target):
    data = store.read("reminders", [])
    pending = [r for r in data if isinstance(r, dict) and r.get("status") == "pending"]
    if not pending:
        return None, "当前没有待办的提醒可以修改。"
    target = (target or "").strip()
    if target:
        matches = [r for r in pending if target in (r.get("title") or "") or (r.get("title") or "") in target]
        if not matches:
            scored = [(_longest_common_substring_len(target, r.get("title") or ""), r) for r in pending]
            scored = [x for x in scored if x[0] >= 2]
            matches = [r for _, r in sorted(scored, key=lambda x: -x[0])]
        if not matches:
            titles = "、".join((r.get("title") or "") for r in pending[:3])
            return None, "没有找到与「%s」相关的待办提醒。当前待办：%s" % (target, titles)
        matches.sort(key=lambda r: r.get("due_at") or "")
        return matches[0], None
    # 未指定事项：默认修改最近创建的一条待办
    pending.sort(key=lambda r: r.get("created_at") or "", reverse=True)
    return pending[0], None


def plan_reschedule(text, now=None):
    """解析修改提醒的指令（条件变化）。

    支持：
      - “把交高数作业改到后天下午4点”“改到明天上午10点”（未指定事项时改最近创建的待办）
      - “把交高数作业推迟30分钟”“提前1小时”
    返回 {ok, reminder_id, title, old_due, new_due, mode, error}
    """
    now = (now or store.now()).replace(second=0, microsecond=0)
    s = (text or "").translate(_FW_TRANS).strip()
    mode = "set"
    m = _EDIT_SHIFT_RE.search(s)
    if m:
        n = _cn_num(m.group(2))
        if not n:
            return {"ok": False, "error": "请给出具体的调整时长，例如“推迟30分钟”。"}
        unit_min = {"分钟": 1, "个小时": 60, "小时": 60, "天": 1440}[m.group(3)]
        minutes = n * unit_min * (1 if m.group(1) in ("推迟", "延后") else -1)
        target = _clean_edit_target(s[:m.start()])
        reminder, err = _find_pending_target(target)
        if err:
            return {"ok": False, "error": err}
        base = store.parse_iso(reminder.get("due_at")) or now
        new_due = base + timedelta(minutes=minutes)
        mode = "shift"
    else:
        m2 = _EDIT_SET_RE.search(s)
        if not m2:
            return {"ok": False, "error": "没有识别到修改要求。可以这样说：把交高数作业改到后天下午4点。"}
        new_time_text = m2.group(1).strip()
        target = _clean_edit_target(s[:m2.start()])
        parsed = parse_reminder_text(new_time_text, now=now, allow_empty_title=True)
        if not parsed.get("ok"):
            return {"ok": False, "error": parsed.get("error") or "没能识别新的时间，请例如说“改到明天上午10点”。"}
        new_due = store.parse_iso(parsed["due_at"])
        reminder, err = _find_pending_target(target)
        if err:
            return {"ok": False, "error": err}

    if new_due is None:
        return {"ok": False, "error": "没能计算出新的提醒时间。"}
    if new_due <= now:
        return {"ok": False, "error": "调整后的时间（%s）已经过去了，请换一个未来的时间。" % store.human_dt(new_due.isoformat())}
    return {
        "ok": True,
        "reminder_id": reminder["id"],
        "title": reminder.get("title"),
        "old_due": reminder.get("due_at"),
        "new_due": new_due.strftime("%Y-%m-%dT%H:%M:00"),
        "mode": mode,
    }


def reschedule_reminder(rid, due_at):
    """修改某条待办提醒的时间，重置通知状态，按新时间重新提醒。"""
    due = _normalize_due(due_at)
    if not due:
        return {"ok": False, "error": "新的提醒时间格式不正确。"}
    if store.parse_iso(due) <= store.now():
        return {"ok": False, "error": "新的提醒时间需要晚于当前时间。"}
    result = {"ok": False, "error": "未找到该提醒"}

    def handler(data):
        nonlocal result
        if not isinstance(data, list):
            return
        for r in data:
            if r.get("id") != rid:
                continue
            if r.get("status") != "pending":
                result = {"ok": False, "error": "这条提醒已完成，先在已完成中「撤销」后再修改时间。"}
                return
            old = r.get("due_at")
            r["previous_due_at"] = old
            r["due_at"] = due
            r["notified"] = False
            r["notified_at"] = None
            r["reschedule_count"] = int(r.get("reschedule_count") or 0) + 1
            r["updated_at"] = store.now_iso()
            result = {"ok": True, "reminder": r, "old_due": old}
            return

    store.update("reminders", [], handler)
    return result


# ---------------------------------------------------------------- 提醒 CRUD

def list_reminders():
    data = store.read("reminders", [])
    if not isinstance(data, list):
        return []
    pending = [r for r in data if r.get("status") == "pending"]
    done = [r for r in data if r.get("status") != "pending"]
    pending.sort(key=lambda r: r.get("due_at") or "")
    done.sort(key=lambda r: r.get("done_at") or r.get("due_at") or "", reverse=True)
    return pending + done


def _normalize_due(due_at):
    dt = store.parse_iso(due_at)
    if not dt:
        return None
    return dt.strftime("%Y-%m-%dT%H:%M:00")


def add_reminder(title, due_at, note="", source="form", raw_text=""):
    title = (title or "").strip()[:80]
    due = _normalize_due(due_at)
    if not title:
        return {"ok": False, "error": "请填写提醒事项。"}
    if not due:
        return {"ok": False, "error": "提醒时间格式不正确。"}
    if store.parse_iso(due) <= store.now():
        return {"ok": False, "error": "提醒时间需要晚于当前时间。"}
    reminder = {
        "id": store.new_id("r_"),
        "title": title,
        "note": (note or "").strip()[:200],
        "due_at": due,
        "status": "pending",
        "notified": False,
        "notified_at": None,
        "snooze_count": 0,
        "created_at": datetime.now().isoformat(timespec="microseconds"),
        "done_at": None,
        "source": source,
        "raw_text": (raw_text or "")[:200],
    }
    store.update("reminders", [], lambda data: data.append(reminder) if isinstance(data, list) else None)
    return {"ok": True, "reminder": reminder}


def action_reminder(rid, action):
    cfg = config_mod.get_config()
    result = {"ok": False, "error": "未找到该提醒"}

    def handler(data):
        nonlocal result
        if not isinstance(data, list):
            return
        for i, r in enumerate(data):
            if r.get("id") != rid:
                continue
            if action == "done":
                r["status"] = "done"
                r["done_at"] = store.now_iso()
                r["notified"] = True
                result = {"ok": True, "reminder": r}
            elif action == "undo":
                r["status"] = "pending"
                r["done_at"] = None
                if (store.parse_iso(r.get("due_at")) or store.now()) <= store.now():
                    r["notified"] = True
                result = {"ok": True, "reminder": r}
            elif action == "snooze":
                minutes = int(cfg.get("reminders", {}).get("snooze_minutes", 10))
                new_due = store.now() + timedelta(minutes=minutes)
                r["due_at"] = new_due.strftime("%Y-%m-%dT%H:%M:00")
                r["notified"] = False
                r["notified_at"] = None
                r["snooze_count"] = int(r.get("snooze_count") or 0) + 1
                r["status"] = "pending"
                result = {"ok": True, "reminder": r, "snooze_minutes": minutes}
            elif action == "delete":
                data.pop(i)
                result = {"ok": True, "deleted": rid}
            break

    store.update("reminders", [], handler)
    return result


def fire_due(now=None):
    """检查到点的待提醒事项，标记已通知并推送（页面弹窗 + 系统通知）。"""
    cfg = config_mod.get_config()
    now = now or store.now()
    fired = []

    def handler(data):
        if not isinstance(data, list):
            return
        for r in data:
            if r.get("status") != "pending" or r.get("notified"):
                continue
            dt = store.parse_iso(r.get("due_at"))
            if dt and dt <= now:
                r["notified"] = True
                r["notified_at"] = now.isoformat()
                fired.append(dict(r))

    store.update("reminders", [], handler)
    for r in fired:
        late = now - (store.parse_iso(r["due_at"]) or now)
        late_txt = "（已逾期 %d 分钟）" % int(late.total_seconds() // 60) if late.total_seconds() >= 120 else ""
        notifier.push(
            "reminder",
            "提醒：%s" % r["title"],
            "计划时间 %s %s" % (store.human_dt(r["due_at"]), late_txt),
            ref_id="%s@%s" % (r["id"], r["due_at"]),
            important=True,
            toast=bool((cfg.get("reminders") or {}).get("system_toast", True)),
        )
    return fired


def pending_count():
    return sum(1 for r in store.read("reminders", []) if r.get("status") == "pending")
