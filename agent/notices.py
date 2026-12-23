"""校园公文/通知模块：抓取学院与教务通知、正文抽取、截止时间识别、重要度评估与大模型解读。"""
import gzip
import hashlib
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from html.parser import HTMLParser

from . import config as config_mod
from . import llm, rules as rules_mod, store

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

LEVEL_RANK = {"高": 3, "中": 2, "低": 1}


def _NT():
    """当前生效的公文重要度规则（来自 data/rules.json，可在设置中实时修改）。"""
    return rules_mod.get_rules()["notices"]


def _signed(n):
    n = int(round(n))
    return ("+%d" % n) if n >= 0 else ("-%d" % abs(n))


# ---------------------------------------------------------------- 抓取与解析

def _http_get(url, timeout=14):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        if resp.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        return _decode(raw)


def _decode(raw):
    for enc in ("utf-8", "gb18030"):
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("utf-8", "ignore")


def _strip_tags(html):
    html = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html or "", flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", html)
    text = (text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<")
            .replace("&gt;", ">").replace("&quot;", '"').replace("&#39;", "'"))
    return re.sub(r"\s+", " ", text).strip()


def _clean_title(text):
    text = _strip_tags(text)
    text = re.sub(r"-深圳技术大学.*$", "", text).strip()
    return text[:120]


def find_date(text):
    """从文本中提取第一个日期，返回 YYYY-MM-DD。"""
    if not text:
        return ""
    m = re.search(r"(20\d{2})\s*[-/年.]\s*(\d{1,2})\s*[-/月.]\s*(\d{1,2})", text)
    if not m:
        m = re.search(r"(20\d{2})/(\d{1,2})\s+(\d{1,2})", text)
    if not m:
        return ""
    try:
        return "%04d-%02d-%02d" % (int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except Exception:
        return ""


def parse_list(html, base_url, include=None, limit=20):
    """解析列表页中的通知链接（适配 vsb/博达 CMS 站点）。"""
    results, seen = [], set()
    for m in re.finditer(r'<a\b([^>]*)href="([^"]+)"([^>]*)>(.*?)</a>', html, re.S | re.I):
        attrs, href, inner = m.group(1) + m.group(3), m.group(2), m.group(4)
        if not re.search(r"info/\d+/\d+\.htm", href):
            continue
        if include and include not in href:
            continue
        url = urllib.parse.urljoin(base_url, href)
        if url in seen:
            continue
        title_attr = re.search(r'title="([^"]+)"', attrs)
        text = _strip_tags(inner)
        title = _clean_title(title_attr.group(1) if title_attr and len(_strip_tags(title_attr.group(1))) >= 4 else text)
        if len(title) < 4:
            continue
        li_start = html.rfind("<li", 0, m.start())
        li_end = html.find("</li>", m.end())
        if li_start != -1 and li_end != -1 and li_end - li_start < 4000:
            ctx = html[li_start:li_end + 5]
        else:
            ctx = html[max(0, m.start() - 200):m.end() + 300]
        date = find_date(_strip_tags(ctx))
        seen.add(url)
        results.append({"url": url, "title": title, "list_date": date})
        if len(results) >= limit:
            break
    return results


class _DivTextExtractor(HTMLParser):
    def __init__(self, class_key):
        super().__init__(convert_charrefs=True)
        self.class_key = class_key
        self.capturing = False
        self.depth = 0
        self.skip = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script"):
            self.skip += 1
            return
        if self.capturing:
            if tag == "div":
                self.depth += 1
            if tag in ("p", "br", "div", "li", "tr", "h1", "h2", "h3", "h4", "table"):
                self.parts.append("\n")
        elif tag == "div":
            cls = dict(attrs).get("class") or ""
            if self.class_key in cls:
                self.capturing = True
                self.depth = 1

    def handle_endtag(self, tag):
        if tag in ("style", "script"):
            self.skip = max(0, self.skip - 1)
            return
        if self.capturing and tag == "div":
            self.depth -= 1
            if self.depth <= 0:
                self.capturing = False

    def handle_data(self, data):
        if self.capturing and self.skip == 0:
            self.parts.append(data)


_CSS_LINE = re.compile(
    r"^(@font-face|/\*|\*/|font-family|font-size|font-|mso-|src:|panose-|unicode-bidi|div\.|p\.|span\.|"
    r"table\.|td\.|--|\$|\{|\}|behavior|v\:|\.Mso|a\:link|a\:visited)")


def _clean_body(text):
    text = text.replace("\xa0", " ").replace("\u3000", " ")
    lines = []
    for line in text.split("\n"):
        line = re.sub(r"[ \t\r]+", " ", line).strip()
        if not line:
            continue
        if line in ("上一篇：", "下一篇：", "【关闭】", "关闭") or line.startswith("上一篇："):
            break
        if _CSS_LINE.match(line):
            continue
        lines.append(line)
    out = "\n".join(lines)
    return out[:7000]


def parse_detail(html, fallback_title=""):
    title = ""
    m = re.search(r'<div[^>]*class="[^"]*show01[^"]*"[^>]*>.*?<h3[^>]*>(.*?)</h3>', html, re.S)
    if m:
        title = _clean_title(m.group(1))
    if not title:
        m = re.search(r"<title[^>]*>(.*?)</title>", html, re.S)
        if m:
            title = _clean_title(re.sub(r"-深圳技术大学.*$", "", _strip_tags(m.group(1))))
    title = title or fallback_title

    date = ""
    m = re.search(r"日期[:：]\s*(20\d{2}-\d{2}-\d{2})(?:\s+(\d{1,2}:\d{2}))?", html)
    if m:
        date = m.group(1) + ("T" + m.group(2) + ":00" if m.group(2) else "T00:00:00")
    else:
        d = find_date(html[max(0, html.find("日期") - 50):html.find("日期") + 120]) if "日期" in html else ""
        if d:
            date = d + "T00:00:00"

    parser = _DivTextExtractor("v_news_content")
    try:
        parser.feed(html)
        content = _clean_body("".join(parser.parts))
    except Exception:
        content = ""
    if not content:
        mm = re.search(r'<div[^>]*class="[^"]*show02[^"]*"[^>]*>(.*?)</div>', html, re.S)
        if mm:
            content = _clean_body("\n".join(_strip_tags(mm.group(1)).split(" ")))
    return {"title": title, "date": date, "content": content}


def fetch_detail(url, fallback_title=""):
    html = _http_get(url)
    return parse_detail(html, fallback_title)


def notice_id(url):
    return "n_" + hashlib.md5(url.encode("utf-8")).hexdigest()[:10]


def fetch_notices(cfg, known):
    """抓取所有启用的公文源。known: {url: notice}。返回 (new_notices, stats, errors)。"""
    ncfg = cfg.get("notices") or {}
    sources = [s for s in (ncfg.get("sources") or []) if s.get("enabled", True)]
    limit = int(ncfg.get("fetch_limit", 12))
    stats, errors, new_items = [], [], []

    for src in sources:
        st = {"id": src.get("id"), "name": src.get("name"), "url": src.get("url"),
              "listed": 0, "new": 0, "fetched": 0, "failed": 0}
        try:
            html = _http_get(src["url"])
            listed = parse_list(html, src["url"], src.get("include"), limit=30)
        except Exception as e:
            st["error"] = str(e)[:80]
            errors.append("%s列表抓取失败：%s" % (src.get("name"), str(e)[:60]))
            stats.append(st)
            continue
        st["listed"] = len(listed)
        # 新链接 + 之前正文抓取失败的旧链接
        cands = []
        for row in listed:
            old = known.get(row["url"])
            if old is None or (not old.get("content") and not old.get("manual")):
                cands.append(row)
        cands = cands[:limit]
        st["new"] = len([r for r in cands if r["url"] not in known])

        def work(row):
            try:
                detail = fetch_detail(row["url"], row["title"])
                return row, detail, None
            except Exception as e:
                return row, None, str(e)[:80]

        with ThreadPoolExecutor(max_workers=4) as pool:
            for row, detail, err in pool.map(work, cands):
                if detail is None:
                    st["failed"] += 1
                    errors.append("正文抓取失败：%s" % row["title"][:20])
                    detail = {"title": row["title"], "date": (row.get("list_date") or "") + "T00:00:00" if row.get("list_date") else "", "content": ""}
                else:
                    st["fetched"] += 1
                published = detail.get("date") or ((row.get("list_date") or "") + "T09:00:00" if row.get("list_date") else "")
                new_items.append({
                    "id": notice_id(row["url"]),
                    "url": row["url"],
                    "title": _clean_title(detail.get("title") or row["title"]),
                    "content": detail.get("content") or "",
                    "published_at": published,
                    "source_id": src.get("id"),
                    "source_name": src.get("name"),
                    "fetched_at": store.now_iso(),
                    "is_new": row["url"] not in known,
                    "manual": False,
                    "parse_error": bool(err),
                })
        stats.append(st)
    return new_items, stats, errors


# ---------------------------------------------------------------- 截止时间识别

_DT_RE = re.compile(
    r"(20\d{2}\s*[年./-]\s*\d{1,2}\s*[月./-]\s*\d{1,2}\s*[日号]?|\d{1,2}\s*月\s*\d{1,2}\s*[日号])"
    r"\s*(?:(上午|下午|中午|晚上|早上|傍晚|凌晨)?\s*(\d{1,2})\s*[点时:：]\s*(?:(\d{1,2})\s*分?|(半))?)?"
)
_DEADLINE_PREFIX = re.compile(r"(截止|截至|请于|务必|须于|需于|应于|最晚|报名时间|截止时间|截止日期|之前|前)$")
_DEADLINE_SUFFIX = re.compile(r"^\s*(前|之前|截止|止|以前)")
_EVENT_WORDS = ("考试", "笔试", "面试", "讲座", "活动", "培训", "答辩", "开赛", "初赛", "复赛", "决赛",
                "宣讲", "举行", "召开", "开始", "报到", "注册", "开学", "返校")


def _mk_dt(m, ref):
    date_part = m.group(1)
    nums = [int(x) for x in re.findall(r"\d+", date_part)]
    if len(nums) != 3:
        return None
    year, month, day = nums
    if year < 100:
        year = ref.year
    hour = minute = None
    if m.group(3):
        hour = int(m.group(3))
        minute = 30 if m.group(5) else int(m.group(4) or 0)
        period = m.group(2) or ""
        if period in ("下午", "晚上", "傍晚") and hour < 12:
            hour += 12
        elif period == "中午" and hour < 11:
            hour += 12
        elif period == "凌晨" and hour == 12:
            hour = 0
        if hour == 24:
            hour = 0
    try:
        dt = datetime(year, month, day, hour if hour is not None else 9, minute or 0, 0)
    except Exception:
        return None
    if dt.year == ref.year and (ref - dt).days > 60:
        try:
            dt = dt.replace(year=dt.year + 1)
        except Exception:
            pass
    return dt


def extract_deadlines(text, published_at=None, now=None):
    """识别文本中的截止时间与活动时间。返回 (deadline, event_time, all_candidates)。"""
    now = now or store.now()
    ref = store.parse_iso(published_at) or now
    if ref > now + timedelta(days=2):
        ref = now
    deadline_cands, event_cands = [], []
    for m in _DT_RE.finditer(text or ""):
        dt = _mk_dt(m, ref)
        if not dt:
            continue
        prefix = text[max(0, m.start() - 26):m.start()].strip()
        suffix = text[m.end():m.end() + 12]
        raw = re.sub(r"\s+", "", m.group(0))
        ctx = (prefix + m.group(0) + suffix)[:70]
        is_deadline = bool(_DEADLINE_PREFIX.search(prefix.replace("：", "").replace(":", ""))
                           or _DEADLINE_SUFFIX.match(suffix)
                           or re.search(r"(截止|前)", prefix[-8:]))
        if is_deadline:
            deadline_cands.append({
                "dt": dt, "raw": raw,
                "label": "截止时间" if "报名" in prefix + suffix or "截止" in prefix + suffix else "办理时限",
                "context": ctx,
            })
            continue
        tail20 = prefix[-18:]
        if any(w in tail20 for w in _EVENT_WORDS):
            label = next((w for w in _EVENT_WORDS if w in tail20), "活动")
            event_cands.append({"dt": dt, "raw": raw, "label": label, "context": ctx})

    def pick(cands, prefer_future=True):
        if not cands:
            return None
        future = [c for c in cands if c["dt"] >= now - timedelta(hours=1)]
        if future:
            return min(future, key=lambda c: c["dt"])
        return max(cands, key=lambda c: c["dt"]) if not prefer_future else max(cands, key=lambda c: c["dt"])

    dl = pick(deadline_cands)
    ev = pick(event_cands)
    wrap = lambda c: None if not c else {"date": c["dt"].strftime("%Y-%m-%dT%H:%M:00"), "raw": c["raw"],
                                         "label": c["label"], "context": c["context"]}
    return wrap(dl), wrap(ev)


# ---------------------------------------------------------------- 规则评估

SUMMARY_PREFIX = re.compile(r"^(各位同学|亲爱的同学|同学们|各位老师|各相关单位|各单位|根据|按照|为)[^，。：:]{0,24}[：:，,。]?")
LEVEL_DESC = {"高": "高", "中": "中", "低": "低"}


def _rule_summary(notice):
    content = notice.get("content") or ""
    title = re.sub(r"\s+", "", notice.get("title") or "")
    if content:
        lines = content.split("\n")
        # 手动粘贴的正文常以标题开头，摘要时去掉重复的标题行
        if lines and re.sub(r"\s+", "", lines[0]) == title:
            lines = lines[1:]
        body = "".join(lines)
        first = lines[0] if lines else ""
        sents = [s.strip() for s in re.split(r"(?<=[。！？!?])", body) if s.strip()]
        text = ""
        for s in sents[:3]:
            s2 = SUMMARY_PREFIX.sub("", s).strip()
            if len(s2) >= 8 and s2 not in text:
                text += s2
            if len(text) >= 48:
                break
        if not text:
            text = first
        return text[:84].rstrip("，、；：") + ("…" if len(text) > 84 else "")
    return notice.get("title") or ""


def _audience(notice, cfg):
    text = (notice.get("title") or "") + "\n" + (notice.get("content") or "")
    profile = cfg.get("profile") or {}
    out = []
    if "商学院" in text:
        out.append("商学院学生")
    if "本科" in text:
        out.append("本科生")
    if profile.get("grade") and profile["grade"] in text:
        out.append(profile["grade"])
    if any(w in text for w in ("研究生", "MBA", "硕士", "博士")):
        out.append("研究生/MBA")
    if any(w in text for w in ("教职工", "教师", "专任教师")):
        out.append("教职工")
    if not out:
        out.append("全体学生")
    return out


def _rule_advice(notice, keywords, deadline):
    text = (notice.get("title") or "") + (notice.get("content") or "")
    dl = deadline.get("date") if deadline else None
    dl_txt = store.human_dt(dl) if dl else ""
    if dl and store.parse_iso(dl) >= store.now():
        return "请在 %s 前完成相关操作，建议点击“设为提醒”避免错过截止时间。" % dl_txt
    if any(w in text for w in ("竞赛", "大赛", "挑战杯", "创新创业")):
        return "建议查看原文确认参赛资格与报名方式，尽早组队并联系指导老师。"
    if any(w in text for w in ("讲座", "论坛", "分享会", "研讨")):
        return "建议查看时间地点与报名方式，按兴趣选择参加并记录学分认定规则。"
    if any(w in text for w in ("公示", "名单")):
        return "建议核对名单与个人信息，如有异议请在公示期内按要求反馈。"
    if any(w in text for w in ("选课", "重修", "辅修", "转专业", "培养方案")):
        return "涉及选课与学业安排，建议对照培养方案确认学分要求，必要时咨询教务老师。"
    return "建议阅读原文，确认是否涉及你的课程、学籍或评优事项，并留意后续通知。"


def rule_analyze_notice(notice, cfg=None, now=None):
    cfg = cfg or config_mod.get_config()
    now = now or store.now()
    nr = _NT()
    w = nr.get("weights") or {}
    th = nr.get("thresholds") or {}
    title = notice.get("title") or ""
    content = notice.get("content") or ""
    text = title + "\n" + content
    profile = cfg.get("profile") or {}
    reasons = []
    score = float(w.get("base", 28))

    # 学业关键事项只在标题与正文前 N 字内匹配，避免被活动简介、参赛细则里的套话误触发
    core_text = title + "\n" + content[: int(w.get("core_scope_chars", 600))]
    core = [x for x in (nr.get("core_keywords") or []) if x in core_text]
    action = [x for x in (nr.get("action_keywords") or []) if x in text]
    mid = [x for x in (nr.get("mid_keywords") or []) if x in text]
    if core:
        pts = min(float(w.get("core_cap", 32)), float(w.get("core_each", 16)) * len(core))
        score += pts
        reasons.append("涉及学业关键事项：%s（%s）" % ("、".join(core[:4]), _signed(pts)))
    if action:
        pts = min(float(w.get("action_cap", 18)), float(w.get("action_each", 9)) * len(action))
        score += pts
        reasons.append("涉及报名/竞赛/实习等行动项：%s（%s）" % ("、".join(action[:4]), _signed(pts)))
    if mid:
        pts = min(float(w.get("mid_cap", 12)), float(w.get("mid_each", 6)) * len(mid))
        score += pts
        reasons.append("命中一般关注关键词：%s（%s）" % ("、".join(mid[:4]), _signed(pts)))
    if any(x in title for x in (nr.get("title_emphasis_words") or [])):
        pts = float(w.get("title_emphasis", 6))
        score += pts
        reasons.append("标题含强提醒措辞（%s）" % _signed(pts))

    deadline, event_time = extract_deadlines(content, notice.get("published_at"), now=now)
    if deadline:
        dt = store.parse_iso(deadline["date"])
        days = (dt - now).total_seconds() / 86400.0
        if days >= -0.02:
            pts = 0.0
            buckets = sorted(((float(k), v) for k, v in (w.get("deadline_bonus") or {}).items()), key=lambda kv: kv[0])
            for limit, bonus in buckets:
                if days <= limit:
                    pts = float(bonus)
                    break
            if pts:
                score += pts
                reasons.append("「%s」%s 到期，距今约 %d 天（%s）" % (
                    deadline["label"], store.human_dt(deadline["date"]), max(0, int(days)), _signed(pts)))
        else:
            pts = float(w.get("past_deadline", -6))
            score += pts
            reasons.append("相关截止时间已过（%s），请确认是否仍可办理（%s）" % (
                store.human_dt(deadline["date"]), _signed(pts)))

    college = profile.get("college") or ""
    grade = profile.get("grade") or ""
    if college and college in text:
        pts = float(w.get("college", 10))
        score += pts
        reasons.append("面向%s学生，与你的学院匹配（%s）" % (college, _signed(pts)))
    if grade and grade in text:
        pts = float(w.get("grade", 8))
        score += pts
        reasons.append("面向%s，与你的年级匹配（%s）" % (grade, _signed(pts)))
    else:
        other_grades = [g for g in re.findall(r"20\d{2}级", title) if g != grade]
        if other_grades:
            pts = float(w.get("grade_mismatch", -12))
            score += pts
            reasons.append("面向%s，与你所在年级不符（%s）" % ("、".join(dict.fromkeys(other_grades)), _signed(pts)))
    gm = re.search(r"(20\d{2})届", title)
    if gm and grade:
        gy = re.search(r"(20\d{2})", grade)
        if gy and int(gm.group(1)) != int(gy.group(1)) + int(w.get("grad_year_offset", 4)):
            pts = float(w.get("grad_year_mismatch", -15))
            score += pts
            reasons.append("面向%s毕业生，与你所在年级不符（%s）" % (gm.group(0), _signed(pts)))
    if any(x in title for x in ("研究生", "MBA", "教职工", "新入职")) and not any(x in title for x in ("本科", "全体")):
        pts = float(w.get("audience_mismatch", -25))
        score += pts
        reasons.append("主要面向研究生/教职工，与你身份不符（%s）" % _signed(pts))
    if any(x in title for x in (nr.get("staff_hints") or [])) and "学生" not in title:
        pts = float(w.get("staff_penalty", -20))
        score += pts
        reasons.append("主要面向教职工/教学单位，与学生关联较弱（%s）" % _signed(pts))
    if any(x in title for x in (nr.get("open_title_words") or [])):
        pts = float(w.get("open_to_all", 4))
        score += pts
        reasons.append("面向全校/全体本科生（%s）" % _signed(pts))

    high_th = int(th.get("high", 70))
    mid_th = int(th.get("mid", 45))
    score = int(round(max(0.0, min(100.0, score))))
    level = "高" if score >= high_th else ("中" if score >= mid_th else "低")

    if not reasons:
        reasons.append("未命中重点关注规则，建议快速浏览（基础分 %d）" % int(w.get("base", 28)))

    audience = _audience(notice, cfg)
    advice = _rule_advice(notice, core + action + mid, deadline)
    return {
        "score": score,
        "level": level,
        "summary": _rule_summary(notice),
        "reasons": reasons,
        "advice": advice,
        "deadline": deadline,
        "event_time": event_time,
        "audience": audience,
        "keywords": (core + action + mid)[:6],
        "engine": "rule",
        "analyzed_at": store.now_iso(),
    }


# ---------------------------------------------------------------- 大模型解读

NOTICE_SYSTEM_PROMPT = (
    "你是「商科奶娃」的校园公文分析助手，帮助商科本科生从学校通知中快速判断“要不要管、什么时候截止、该做什么”。"
    "必须只输出严格 JSON，不要输出 markdown 代码块或任何解释文字。"
)


def _notice_prompt(notice, cfg, rule):
    profile = cfg.get("profile") or {}
    return (
        "请分析下面这则校园通知，输出一个 JSON 对象，字段如下：\n"
        '- "summary"：60 字以内摘要，说清通知对象、核心事项\n'
        '- "importance"：从 "高"、"中"、"低" 中选一个。判断标准：是否影响选课/考试/毕业/评优/报名等学业事务；'
        "是否有临近的截止时间；是否与商学院本科生直接相关；仅一般性讲座或新闻则为低\n"
        '- "reasons"：2-4 条重要性理由，每条 22 字以内，具体说明为什么重要或不重要\n'
        '- "deadline"：通知中的截止时间，格式 "YYYY-MM-DD HH:MM"，没有则为空字符串\n'
        '- "audience"：1-3 个适用人群\n'
        '- "advice"：40 字以内，给出下一步行动建议\n'
        "只依据通知内容判断，不编造。\n"
        "读者画像：%s %s %s 本科生，关注 %s。\n"
        "规则引擎初步结果（仅供参考）：重要度=%s，得分=%s，识别到截止时间=%s。\n\n"
        "通知标题：%s\n发布日期：%s\n通知正文：\n%s"
        % (profile.get("school", ""), profile.get("college", ""), profile.get("grade", ""),
           "、".join(profile.get("notice_focus") or []),
           rule.get("level"), rule.get("score"),
           (rule.get("deadline") or {}).get("date") or "无",
           notice.get("title", ""), notice.get("published_at", ""), (notice.get("content") or "")[:3200])
    )


def llm_analyze_notice(notice, cfg, rule):
    messages = [
        {"role": "system", "content": NOTICE_SYSTEM_PROMPT},
        {"role": "user", "content": _notice_prompt(notice, cfg, rule)},
    ]
    reply = llm.chat(cfg, messages, temperature=0.2, max_tokens=700)
    raw = llm.parse_json_loose(reply)
    if not isinstance(raw, dict):
        raise llm.LLMError("模型未返回 JSON 对象")
    return raw


def merge_llm_notice(rule, raw, notice):
    out = dict(rule)
    if isinstance(raw.get("summary"), str) and raw["summary"].strip():
        out["summary"] = raw["summary"].strip()[:100]
    if raw.get("importance") in ("高", "中", "低"):
        out["level"] = raw["importance"]
    reasons = []
    if isinstance(raw.get("reasons"), list):
        reasons = [str(x).strip()[:36] for x in raw["reasons"] if str(x).strip()][:4]
    # 规则引擎识别到的临近截止时间作为补充理由
    dl = rule.get("deadline")
    if dl and store.parse_iso(dl["date"]) and store.parse_iso(dl["date"]) >= store.now():
        extra = "「%s」%s 到期，时间临近" % (dl["label"], store.human_dt(dl["date"]))
        if not any("到期" in r or "截止" in r for r in reasons):
            reasons.append(extra)
    out["reasons"] = reasons or rule.get("reasons")
    if isinstance(raw.get("advice"), str) and raw["advice"].strip():
        out["advice"] = raw["advice"].strip()[:70]
    if isinstance(raw.get("audience"), list):
        aud = [str(x).strip()[:16] for x in raw["audience"] if str(x).strip()]
        if aud:
            out["audience"] = aud[:3]
    dl_raw = raw.get("deadline") if isinstance(raw.get("deadline"), str) else ""
    dl_dt = None
    if dl_raw:
        m = re.search(r"(20\d{2})[-/.年](\d{1,2})[-/.月](\d{1,2})日?(?:\s*(\d{1,2})[:：点](\d{1,2})?)?", dl_raw)
        if m:
            try:
                dl_dt = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)),
                                 int(m.group(4) or 9), int(m.group(5) or 0), 0)
            except Exception:
                dl_dt = None
    if dl_dt and (not rule.get("deadline") or not rule["deadline"].get("date")):
        out["deadline"] = {"date": dl_dt.strftime("%Y-%m-%dT%H:%M:00"), "raw": dl_raw, "label": "截止时间", "context": ""}
    elif dl_dt and rule.get("deadline"):
        # 若规则未识别时间（默认 09:00）而模型给出具体时间，采用模型时间
        if rule["deadline"]["date"].endswith("T09:00:00") and dl_dt.strftime("%H:%M") != "09:00":
            out["deadline"] = dict(rule["deadline"], date=dl_dt.strftime("%Y-%m-%dT%H:%M:00"), raw=dl_raw)
    out["engine"] = "llm"
    out["analyzed_at"] = store.now_iso()
    return out


def sort_notices(notices):
    return sorted(notices, key=lambda n: (
        LEVEL_RANK.get((n.get("analysis") or {}).get("level"), 0),
        (n.get("analysis") or {}).get("score") or 0,
        n.get("published_at") or "",
    ), reverse=True)
