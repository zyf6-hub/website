"""新闻情报模块：多源抓取（新浪财经 / 新浪国际 / 中国政府网政策 / 中新网时政）、清洗分类、规则解析与大模型解析。"""
import gzip
import hashlib
import json
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from email.utils import parsedate_to_datetime

from . import config as config_mod
from . import llm, rules as rules_mod, store

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

CATEGORIES = ["宏观经济", "金融市场", "产业公司", "科技与AI", "消费与零售", "政策监管", "国际经贸", "综合"]


def _NR():
    """当前生效的新闻业务规则（来自 data/rules.json，可在设置中实时修改）。"""
    return rules_mod.get_rules()["news"]


# 常见公司/品牌词库：与正则提取互补，方便「关注公司」匹配
KNOWN_COMPANIES = [
    "华为", "苹果", "特斯拉", "英伟达", "微软", "谷歌", "OpenAI", "Anthropic", "字节跳动", "腾讯",
    "阿里巴巴", "阿里", "京东", "美团", "拼多多", "百度", "小米", "比亚迪", "宁德时代", "台积电",
    "中芯国际", "寒武纪", "科大讯飞", "贵州茅台", "五粮液", "招商银行", "工商银行", "建设银行",
    "中国平安", "万科", "保利", "理想汽车", "蔚来", "小鹏汽车", "赛力斯", "隆基绿能", "恒瑞医药",
    "药明康德", "牧原股份", "顺丰控股", "中远海控", "三一重工", "格力电器", "美的集团", "海尔智家",
    "海康威视", "立讯精密", "京东方", "中际旭创", "工业富联", "紫金矿业", "中国石油", "中国石化",
    "中国移动", "中国联通", "中国电信", "联想", "vivo", "OPPO", "荣耀", "大疆", "宇树科技",
    "DeepSeek", "月之暗面", "智谱", "商汤", "摩尔线程", "沐曦", "比亚迪电子", "宁德新能源",
]
_COMPANY_STOP = {
    "公司", "集团", "科技", "生物", "电子", "汽车", "银行", "证券", "药业", "医药", "能源", "材料",
    "中国", "美国", "日本", "欧洲", "全球", "国家", "市场", "经济", "数据", "报告", "公告", "通知",
    "关于", "有关", "记者", "分析", "机构", "央行", "证监会", "国务院", "发改委", "财政部", "统计局",
    "交易所", "上交所", "深交所", "港交所", "董事会", "股东", "子公司", "控股股东", "拟", "将",
}
_COMPANY_SUFFIX = (r"(?:股份|集团|科技|生物|电子|汽车|银行|证券|药业|医药|能源|材料|重工|电器|控股|实业|"
                  r"化工|半导体|微电子|传媒|网络|智能|机器人|新材|环保|食品|饮料|酒业|地产|置业|保险)")


def extract_companies(text):
    """从新闻标题/正文里提取可能涉及的公司名（启发式：公告句式 + 常见词库）。"""
    text = text or ""
    found = []

    def add(name):
        name = re.sub(r"\s+", "", str(name or "")).strip("：:，,。；;、（）()《》【】\"'“”")
        if not name or len(name) < 2 or len(name) > 12:
            return
        if name in _COMPANY_STOP or any(w in name for w in ("关于", "有关", "记者", "市场", "经济")):
            return
        if name not in found:
            found.append(name)

    # 1) 【科华生物：拟发行股份收购……】 这类快讯标题
    for m in re.finditer(r"【([^【】]{2,14}?)[：:]", text):
        add(m.group(1))
    # 2) “哈尔斯公告称 / 某某科技发布公告”
    for m in re.finditer(r"(?:^|[【\s（(])([\u4e00-\u9fa5A-Za-z]{2,8}?)(?:公告称|公告，|公告：|公告:|发布公告|披露|晚间公告)", text):
        add(m.group(1))
    # 3) “××股份/科技/集团……拟/将/获/中标”
    for m in re.finditer(r"([\u4e00-\u9fa5A-Za-z]{2,8}" + _COMPANY_SUFFIX + r")(?=(?:公告|发布|宣布|表示|称|拟|将|与|获|涨|跌|回购|中标|签约|被))", text):
        add(m.group(1))
    # 4) 常见公司/品牌词库
    for name in KNOWN_COMPANIES:
        if name in text:
            add(name)
    return found[:4]


def match_followed(text, cfg):
    """返回文本中命中的已关注公司列表（忽略大小写，子串匹配）。"""
    text_l = (text or "").lower()
    out = []
    for c in ((cfg or {}).get("watchlist") or {}).get("companies") or []:
        c = str(c or "").strip()
        if c and c.lower() in text_l and c not in out:
            out.append(c)
    return out


def attach_companies(analysis, item, cfg):
    """给解析结果补充涉及公司、是否命中关注公司（用于列表置顶、优先推送）。"""
    analysis = dict(analysis or {})
    text = (item.get("title") or "") + " " + (item.get("content") or "")
    comps = list(analysis.get("companies") or extract_companies(text))
    foll = match_followed(text, cfg)
    for f in foll:
        if f not in comps:
            comps.append(f)
    analysis["companies"] = comps[:4]
    analysis["followed_companies"] = foll
    analysis["is_followed"] = bool(foll)
    analysis["news_type"] = analysis.get("news_type") or item.get("news_type") or detect_news_type(item)
    advice = analysis.get("advice") or ""
    if foll and not advice.startswith("与你关注的公司"):
        analysis["advice"] = ("与你关注的公司「%s」相关。" % foll[0]) + advice
    return analysis


# ---------------------------------------------------------------- 抓取

def _http_get(url, headers=None, timeout=15):
    h = {"User-Agent": UA}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        if resp.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        return raw.decode("utf-8", "ignore")


def _strip_html(text):
    text = re.sub(r"<[^>]+>", "", text or "")
    text = text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&quot;", '"').replace("&#39;", "'")
    return re.sub(r"\s+", " ", text).strip()


def _headline(text, limit=46):
    text = _strip_html(text)
    m = re.match(r"(.+?[。！？!?])", text)
    head = m.group(1) if m else text
    if len(head) > limit:
        return head[:limit].rstrip("，、；：") + "…"
    return head


def fetch_sina_live(page_size=40):
    url = ("https://zhibo.sina.com.cn/api/zhibo/feed?page=1&page_size=%d"
           "&zhibo_id=152&tag_id=0&dire=f&dpc=1" % page_size)
    data = json.loads(_http_get(url, {"Referer": "https://finance.sina.com.cn/7x24/"}))
    feeds = (((data.get("result") or {}).get("data") or {}).get("feed") or {}).get("list") or []
    items = []
    for f in feeds:
        content = _strip_html(f.get("rich_text") or "")
        if len(content) < 8:
            continue
        created = (f.get("create_time") or "").strip().replace(" ", "T")
        tags = [t.get("name") for t in (f.get("tag") or []) if t.get("name")]
        items.append({
            "id": "live_%s" % f.get("id"),
            "title": _headline(content),
            "content": content,
            "url": f.get("docurl") or "",
            "source": "新浪财经·7×24",
            "published_at": created,
            "tags": tags,
            "kind": "flash",
        })
    return items


def fetch_sina_roll(num=40, lid=2516, source_default="新浪财经", news_type=None):
    url = ("https://feed.mix.sina.com.cn/api/roll/get?pageid=153&lid=%d&k=&num=%d&page=1" % (lid, num))
    data = json.loads(_http_get(url, {"Referer": "https://finance.sina.com.cn/"}))
    rows = ((data.get("result") or {}).get("data")) or []
    items = []
    for r in rows:
        title = _strip_html(r.get("title") or "")
        intro = _strip_html(r.get("intro") or "")
        if len(title) < 6:
            continue
        link = r.get("url") or ""
        key = hashlib.md5(link.encode("utf-8")).hexdigest()[:10] if link else hashlib.md5(title.encode("utf-8")).hexdigest()[:10]
        try:
            published = datetime.fromtimestamp(int(r.get("ctime") or 0)).strftime("%Y-%m-%dT%H:%M:%S")
        except Exception:
            published = store.now_iso()
        items.append({
            "id": "roll_%s" % key,
            "title": title,
            "content": intro or title,
            "url": link,
            "source": _strip_html(r.get("media_name") or "") or source_default,
            "published_at": published,
            "tags": [],
            "kind": "article",
            "news_type": news_type,
        })
    return items


def fetch_sina_world(num=35):
    """新浪国际滚动新闻（国际局势类）。"""
    items = fetch_sina_roll(num=num, lid=2511, source_default="新浪国际", news_type="国际局势")
    for it in items:
        it["kind"] = "world"
        it["tags"] = ["国际"]
    return items


def _gov_detail(url):
    try:
        html = _http_get(url, {"Referer": "https://www.gov.cn/"}, timeout=10)
        m = re.search(r'<meta[^>]+name="description"[^>]+content="([^"]*)"', html) or \
            re.search(r'<meta[^>]+content="([^"]*)"[^>]+name="description"', html)
        desc = _strip_html(m.group(1)) if m else ""
        if len(desc) < 25:
            m2 = re.search(r'<div[^>]+id="UCAP-CONTENT"[^>]*>(.*?)</div>', html, re.S)
            if m2:
                desc = _strip_html(re.sub(r"<[^>]+>", " ", m2.group(1)))
        return desc[:1000]
    except Exception:
        return ""


def fetch_gov_policy(limit=12):
    """中国政府网·政策（最新政策文件与解读）。"""
    html = _http_get("https://www.gov.cn/zhengce/", {"Referer": "https://www.gov.cn/"})
    base = "https://www.gov.cn/zhengce/"
    rows, seen = [], set()
    for m in re.finditer(r'<a[^>]+href="([^"]*?content_\d+\.htm)"[^>]*>(.*?)</a>\s*<span>\s*(\d{4}-\d{2}-\d{2})\s*</span>', html, re.S):
        href, raw_title, date = m.group(1), m.group(2), m.group(3)
        title = _strip_html(raw_title)
        if len(title) < 6:
            continue
        url = urllib.parse.urljoin(base, href)
        if url in seen:
            continue
        seen.add(url)
        rows.append({"url": url, "title": title, "date": date})
        if len(rows) >= limit:
            break
    if not rows:
        raise ValueError("未解析到政策列表")
    with ThreadPoolExecutor(max_workers=4) as pool:
        details = list(pool.map(lambda r: _gov_detail(r["url"]), rows))
    items = []
    for r, desc in zip(rows, details):
        key = hashlib.md5(r["url"].encode("utf-8")).hexdigest()[:10]
        items.append({
            "id": "gov_%s" % key,
            "title": r["title"],
            "content": desc if len(desc) >= 25 else r["title"],
            "url": r["url"],
            "source": "中国政府网·政策",
            "published_at": r["date"] + "T09:00:00",
            "tags": ["政策"],
            "kind": "policy",
            "news_type": "政策",
        })
    return items


def fetch_chinanews(limit=25):
    """中新网时政 RSS（国内时政）。"""
    xml = _http_get("https://www.chinanews.com.cn/rss/china.xml")

    def tag(block, name):
        mm = re.search(r"<%s>(.*?)</%s>" % (name, name), block, re.S)
        if not mm:
            return ""
        val = re.sub(r"<!\[CDATA\[|\]\]>", "", mm.group(1)).strip()
        return val if name == "link" else _strip_html(val)

    items = []
    for block in re.findall(r"<item>(.*?)</item>", xml, re.S):
        title, link, desc = tag(block, "title"), tag(block, "link"), tag(block, "description")
        if len(title) < 6 or not link:
            continue
        published = store.now_iso()
        pub = tag(block, "pubDate")
        if pub:
            try:
                dt = parsedate_to_datetime(pub)
                if dt.tzinfo is not None:
                    dt = dt.astimezone()
                published = dt.strftime("%Y-%m-%dT%H:%M:%S")
            except Exception:
                pass
        key = hashlib.md5(link.encode("utf-8")).hexdigest()[:10]
        items.append({
            "id": "cns_%s" % key,
            "title": title,
            "content": desc or title,
            "url": link,
            "source": "中新网·时政",
            "published_at": published,
            "tags": ["时政"],
            "kind": "article",
            "news_type": "国内时政",
        })
        if len(items) >= limit:
            break
    return items


def fetch_items(cfg):
    """抓取所有启用的新闻源，返回 (items, source_counts, errors)。"""
    source_cfg = (cfg.get("news") or {}).get("sources") or ["sina_live", "sina_roll", "sina_world", "gov_policy", "chinanews"]
    fetchers = {
        "sina_live": ("新浪财经·7×24", fetch_sina_live),
        "sina_roll": ("新浪财经·滚动", fetch_sina_roll),
        "sina_world": ("新浪国际·滚动", fetch_sina_world),
        "gov_policy": ("中国政府网·政策", fetch_gov_policy),
        "chinanews": ("中新网·时政", fetch_chinanews),
    }
    items, counts, errors = [], {}, []
    for sid in source_cfg:
        if sid not in fetchers:
            continue
        name, fn = fetchers[sid]
        try:
            got = fn()
            counts[name] = len(got)
            items.extend(got)
        except Exception as e:
            counts[name] = 0
            errors.append("%s抓取失败：%s" % (name, str(e)[:80]))
    return items, counts, errors


# ---------------------------------------------------------------- 清洗 / 分类 / 去重

def normalize_key(text):
    return re.sub(r"[^0-9a-zA-Z\u4e00-\u9fff]+", "", (text or "").lower())


NEWS_TYPES = ["商业财经", "政策", "国际局势", "国内时政"]


def detect_news_type(item):
    """判断资讯大类：商业财经 / 政策 / 国际局势 / 国内时政（词表在 rules.json 的 news.news_types）。"""
    preset = item.get("news_type")
    src0 = item.get("source") or ""
    source_preset = item.get("kind") in ("policy", "world") or any(k in src0 for k in ("中国政府网", "国际", "中新网", "时政"))
    if preset in NEWS_TYPES and source_preset:
        return preset
    nt = _NR().get("news_types") or {}
    title = item.get("title") or ""
    text = title + " " + (item.get("content") or "")
    src = item.get("source") or ""
    if item.get("kind") == "policy" or "中国政府网" in src or "政策" in src:
        return "政策"
    if item.get("kind") == "world" or "国际" in src:
        return "国际局势"
    world_kw = nt.get("world_keywords") or []
    pol_kw = nt.get("policy_keywords") or []
    company_like = bool(re.search(r"公告|中标|回购|增持|减持|股份|业绩|营收|净利|IPO|上市|发债|股东|董事会", title))
    world_hits = [w for w in world_kw if w in text]
    if world_hits and not company_like and any(w in title for w in world_hits):
        return "国际局势"
    pol_hits = [w for w in pol_kw if w in text]
    strong_title = ("国务院", "中共中央", "办公厅", "印发", "条例", "办法", "意见", "批复", "决定")
    if not company_like and (len(pol_hits) >= 2 or (pol_hits and any(k in title for k in strong_title))):
        return "政策"
    return "商业财经"


def classify(text):
    scores = {}
    for cat, words in (_NR().get("categories") or {}).items():
        s = 0
        for w in words:
            if w in text:
                s += 1.6 if len(w) >= 3 else 1.0
        if s:
            scores[cat] = s
    if not scores:
        return "综合"
    order = {c: i for i, c in enumerate(CATEGORIES)}
    return sorted(scores.items(), key=lambda kv: (-kv[1], order.get(kv[0], 99)))[0][0]


def merge_items(existing, fetched, max_items=140):
    """合并新旧新闻，去重并保留已解析结果。返回 (items, added_items)。"""
    existing = existing or []
    existing_ids = {it.get("id") for it in existing}
    seen_ids, seen_titles = set(), set()
    merged = []
    for it in existing:
        merged.append(it)
        seen_ids.add(it.get("id"))
        seen_titles.add(normalize_key(it.get("title")))
    added = []
    for it in fetched:
        if it["id"] in seen_ids:
            continue
        nk = normalize_key(it["title"])
        if len(nk) >= 8 and nk in seen_titles:
            continue
        seen_ids.add(it["id"])
        seen_titles.add(nk)
        it = dict(it)
        it["fetched_at"] = store.now_iso()
        it["is_new"] = it["id"] not in existing_ids
        merged.append(it)
        added.append(it)

    # 跨来源去重：滚动新闻标题若已完整出现在 7×24 快讯中，则保留文章形态（信息更全）
    articles = [it for it in merged if it.get("kind") == "article" and len(normalize_key(it.get("title"))) >= 10]
    article_keys = {normalize_key(it["title"]) for it in articles}
    drop = set()
    for it in merged:
        if it.get("kind") == "flash":
            nk = normalize_key(it.get("content"))
            if any(ak and ak in nk for ak in article_keys):
                drop.add(it["id"])
    if drop:
        merged = [it for it in merged if it["id"] not in drop]
        added = [it for it in added if it["id"] not in drop]

    for it in merged:
        text = (it.get("title") or "") + " " + (it.get("content") or "")
        if not it.get("category"):
            it["category"] = classify(text)
        it["news_type"] = detect_news_type(it)

    merged.sort(key=lambda it: it.get("published_at") or "", reverse=True)
    merged = _quota_cap(merged, max_items)
    added = [it for it in added if it["id"] in {m["id"] for m in merged}]
    return merged, added


def _quota_cap(items, max_items):
    """按类型配额截断（避免财经快讯过多把政策 / 国际局势 / 国内时政挤掉），再按时间排序。"""
    shares = {"商业财经": 0.55, "政策": 0.17, "国际局势": 0.16, "国内时政": 0.12}
    caps = {k: max(6, int(max_items * v)) for k, v in shares.items()}
    counts, keep, rest = {}, [], []
    for it in items:
        t = it.get("news_type") or "商业财经"
        if counts.get(t, 0) < caps.get(t, 999):
            counts[t] = counts.get(t, 0) + 1
            keep.append(it)
        else:
            rest.append(it)
    out = (keep + rest)[:max_items]
    out.sort(key=lambda it: it.get("published_at") or "", reverse=True)
    return out


# ---------------------------------------------------------------- 规则解析

def _tail(text):
    return text[:70].rstrip("，、；：") + ("…" if len(text) > 70 else "")


def rule_analyze(item, cfg=None):
    cfg = cfg or config_mod.get_config()
    title = item.get("title") or ""
    content = item.get("content") or ""
    text = title + " " + content
    ntype = item.get("news_type") or detect_news_type(item)
    category = item.get("category") or classify(text)
    if category == "综合":
        category = classify(text)
    if category == "综合" and ntype == "政策":
        category = "政策监管"
    elif category == "综合" and ntype == "国际局势":
        category = "国际经贸"

    nr = _NR()
    w = nr.get("weights") or {}
    pos = sum(1 for x in (nr.get("pos_words") or []) if x in text)
    neg = sum(1 for x in (nr.get("neg_words") or []) if x in text)
    if pos > neg:
        direction = "利好"
    elif neg > pos:
        direction = "利空"
    else:
        direction = "中性"

    strong_hits = [x for x in (nr.get("strong_words") or []) if x in text]
    has_number = bool(re.search(r"\d+(?:\.\d+)?\s*(?:%|％|亿|万亿|万|美元|元|点|个基点|bp)", text))
    interests = (cfg.get("profile") or {}).get("interests") or []
    interest_hit = next((x for x in interests if x in text or x in category), "")
    score = float(w.get("base", 2.0))
    if category in (w.get("category_hits") or []):
        score += float(w.get("macro_bonus", 0.4))
    score += min(float(w.get("strong_cap", 1.6)), float(w.get("strong_each", 0.8)) * len(strong_hits))
    if has_number:
        score += float(w.get("number_bonus", 0.35))
    if interest_hit:
        score += float(w.get("interest_bonus", 0.35))
    if len(content) > 110:
        score += float(w.get("long_bonus", 0.2))
    importance = max(1, min(5, int(score + 0.5)))

    # 摘要
    summary_src = content
    m2 = re.match(r"^【[^】]{2,80}】\s*", summary_src)
    if m2:
        summary_src = summary_src[m2.end():]
    if item.get("kind") == "article" and summary_src and summary_src != title:
        summary = _tail(summary_src)
    else:
        m = re.match(r"(.+?[。！？!?])", summary_src)
        summary = _tail((m.group(1) if m else summary_src) or title)

    points = []
    sents = [s.strip() for s in re.split(r"(?<=[。！？!?；;])", content) if s.strip()]
    for s in sents:
        if s not in summary and s != summary and len(s) >= 8:
            points.append(s[:46])
        if len(points) >= 2:
            break
    if not points:
        clauses = [c.strip() for c in re.split(r"[，,；;]", content) if len(c.strip()) >= 6 and c.strip() not in summary]
        points = [c[:42] for c in clauses[:2]]
    if not points:
        points = ["涉及领域：%s" % category]
    if strong_hits and strong_hits[0] not in "".join(points):
        points = points[:1] + ["关键信号：%s" % "、".join(strong_hits[:3])]

    sectors = []
    for kw, secs in (nr.get("sector_hints") or {}).items():
        if kw in text:
            for s in secs:
                if s not in sectors:
                    sectors.append(s)
        if len(sectors) >= 3:
            break
    if not sectors:
        sectors = list((nr.get("default_sectors") or {}).get(category, ["关注相关板块"]))

    sectors_str = "、".join(sectors[:2])
    if direction == "利好":
        impact = "情绪偏暖，短期有望对%s形成催化；中期需跟踪后续政策与数据验证。" % sectors_str
    elif direction == "利空":
        impact = "情绪偏空，短期可能对%s形成压制；注意风险情绪向产业链传导。" % sectors_str
    else:
        impact = "整体影响偏中性，需结合%s的基本面与后续进展进一步判断。" % sectors_str

    advice_map = nr.get("advice") or {}
    advice = advice_map.get(category, advice_map.get("综合", "建议结合课堂所学，持续跟踪事件后续进展与市场反应。"))
    if interest_hit:
        advice = "与你关注的「%s」相关。%s" % (interest_hit, advice)

    return attach_companies({
        "importance": importance,
        "news_type": ntype,
        "category": category,
        "summary": summary,
        "points": points[:3],
        "direction": direction,
        "impact": impact,
        "sectors": sectors[:3],
        "advice": advice,
        "engine": "rule",
        "analyzed_at": store.now_iso(),
    }, item, cfg)


def importance_label(n):
    n = int(n or 0)
    return {5: "重大", 4: "重点", 3: "关注", 2: "一般", 1: "一般"}.get(n, "一般")


# ---------------------------------------------------------------- 大模型解析

NEWS_SYSTEM_PROMPT = (
    "你是「商科奶娃」的新闻情报分析引擎，服务对象是商学院本科生。"
    "资讯覆盖商业财经、政策、国际局势与国内时政，你需要把它们解析成对商科学生有决策价值的结构化情报。"
    "必须只输出严格 JSON，不要输出 markdown 代码块或任何解释文字。"
)


def _news_prompt(cfg, batch):
    profile = cfg.get("profile") or {}
    interests = "、".join(profile.get("interests") or [])
    lines = []
    for i, it in enumerate(batch, 1):
        content = (it.get("content") or "")[:420]
        lines.append("%d. id=%s | 类型=%s | 来源=%s | 标题=%s | 内容=%s" % (
            i, it["id"], it.get("news_type") or "商业财经", it.get("source", ""), it.get("title", ""), content))
    return (
        "请逐条分析以下资讯（可能是商业财经、政策、国际局势或国内时政），输出 JSON 数组，数组长度与新闻条数一致，每个元素字段如下：\n"
        "- id：原样返回新闻 id\n"
        "- category：从 [%s] 中选一个（政策类通常选 政策监管/宏观经济；国际局势类通常选 国际经贸/金融市场）\n"
        "- importance：1-5 的整数（5=对商业环境和商科学习影响重大的事件，如央行政策、重大关税、地缘冲突升级、行业格局剧变；"
        "4=重要的政策文件、国际事件或公司动态；3=值得关注的常规动态；1-2=一般快讯）\n"
        "- summary：不超过 45 字的中文摘要，说清“谁做了什么、结果如何”\n"
        "- points：2-3 条关键要点，每条不超过 30 字\n"
        "- direction：从 [\"利好\",\"利空\",\"中性\",\"分化\"] 中选一个\n"
        "- impact：60 字以内，说明影响逻辑与传导路径（例如上游成本→中游利润→下游需求）\n"
        "- sectors：1-3 个受影响的行业或板块名称\n"
        "- advice：40 字以内，给商科学生的关注建议（结合课程或就业视角）\n"
        "要求：只基于给定内容分析，不编造数据；若信息很少，importance 不超过 3；对政策/国际局势类资讯要说明对商业环境或行业的传导影响。\n"
        "用户关注领域：%s\n\n新闻列表：\n%s"
        % ("、".join(CATEGORIES), interests or "商科通用", "\n".join(lines))
    )


def _clean_llm_analysis(raw, fallback):
    out = dict(fallback)
    if not isinstance(raw, dict):
        return out
    try:
        imp = int(float(raw.get("importance", out["importance"])))
        out["importance"] = max(1, min(5, imp))
    except Exception:
        pass
    cat = raw.get("category")
    if cat in CATEGORIES:
        out["category"] = cat
    for key, limit in (("summary", 90), ("impact", 120), ("advice", 70)):
        val = raw.get(key)
        if isinstance(val, str) and val.strip():
            out[key] = val.strip()[:limit]
    for key in ("points", "sectors"):
        val = raw.get(key)
        if isinstance(val, list):
            cleaned = [str(x).strip()[:48] for x in val if str(x).strip()]
            if cleaned:
                out[key] = cleaned[:3]
    direction = raw.get("direction")
    if direction in ("利好", "利空", "中性", "分化"):
        out["direction"] = direction
    out["engine"] = "llm"
    out["analyzed_at"] = store.now_iso()
    return out


def llm_analyze_news(cfg, items, batch_size=5):
    """调用大模型批量解析新闻。返回 ({id: analysis}, 成功条数, [错误信息])，单批失败自动停止并保留已完成结果。"""
    results, errors = {}, []
    for start in range(0, len(items), batch_size):
        batch = items[start:start + batch_size]
        messages = [
            {"role": "system", "content": NEWS_SYSTEM_PROMPT},
            {"role": "user", "content": _news_prompt(cfg, batch)},
        ]
        try:
            reply = llm.chat(cfg, messages, temperature=0.2, max_tokens=1800)
            parsed = llm.parse_json_loose(reply)
            if isinstance(parsed, dict):
                parsed = parsed.get("items") or parsed.get("data") or parsed.get("news") or []
            if not isinstance(parsed, list):
                raise llm.LLMError("模型未返回 JSON 数组")
        except Exception as e:
            errors.append(str(e)[:100])
            break
        by_id = {p.get("id"): p for p in parsed if isinstance(p, dict)}
        for it in batch:
            raw = by_id.get(it["id"])
            if raw is None and len(parsed) == len(batch):
                raw = parsed[batch.index(it)]
            if isinstance(raw, dict):
                fallback = it.get("analysis") if (it.get("analysis") or {}).get("engine") == "rule" else rule_analyze(it, cfg)
                results[it["id"]] = _clean_llm_analysis(raw, fallback)
    return results, len(results), errors


# ---------------------------------------------------------------- 排序与筛选

def interest_score(item, cfg):
    text = (item.get("title") or "") + " " + (item.get("content") or "")
    interests = (cfg.get("profile") or {}).get("interests") or []
    return sum(1 for w in interests if w in text)


def _analysis_priority(item, cfg):
    text = (item.get("title") or "") + " " + (item.get("content") or "")
    strong = len([w for w in (_NR().get("strong_words") or []) if w in text])
    recency = 0.0
    dt = store.parse_iso(item.get("published_at"))
    if dt:
        hours = max(0.0, (store.now() - dt).total_seconds() / 3600.0)
        recency = max(0.0, 1 - hours / 48.0) * 4.0
    followed = 6.0 if match_followed(text, cfg) else 0.0
    return interest_score(item, cfg) * 3 + strong * 1.5 + recency + followed


def choose_for_analysis(items, cfg, include_rule=False):
    """挑选最值得深度解析的新闻。include_rule=True 时，规则解析过的条目也可升级为大模型解析。"""
    top_n = int((cfg.get("news") or {}).get("analyze_top_n", 12))
    if include_rule:
        pending = [it for it in items if (it.get("analysis") or {}).get("engine") != "llm"]
    else:
        pending = [it for it in items if not it.get("analysis")]
    pending.sort(key=lambda it: _analysis_priority(it, cfg), reverse=True)
    return pending[:top_n]


def sort_items(items):
    """关注公司的新闻排最前，其次按重要度、发布时间倒序。"""
    return sorted(items, key=lambda it: (
        1 if (it.get("analysis") or {}).get("is_followed") else 0,
        int((it.get("analysis") or {}).get("importance") or 0),
        it.get("published_at") or "",
    ), reverse=True)
