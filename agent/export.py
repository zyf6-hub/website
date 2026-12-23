"""成果导出：将当前新闻简报、公文重点评估报告导出为可交付的 Markdown 文件。"""
import re

from . import config as config_mod
from . import news, notices, rules, store

EXPORT_DIR = store.DATA_DIR / "exports"


def _stamp():
    return store.now().strftime("%Y%m%d_%H%M")


def _cell(text, limit=None):
    t = re.sub(r"\s+", " ", str(text or "")).replace("|", "｜").strip()
    if limit and len(t) > limit:
        t = t[:limit] + "…"
    return t


def _dt_text(value):
    return (value or "").replace("T", " ")[:16]


def _engine_text(cfg):
    llm = cfg.get("llm") or {}
    if config_mod.llm_ready(cfg):
        return "大模型（%s）+ 规则引擎（大模型调用失败时自动降级）" % llm.get("model")
    return "内置规则引擎（规则见 data/rules.json）"


def build_news_report():
    cfg = config_mod.get_config()
    items = news.sort_items(store.read("news", []) or [])
    now = store.now()
    total = len(items)
    important = [it for it in items
                 if int((it.get("analysis") or {}).get("importance") or 0) >= 4]
    cat_counts, dist, type_counts = {}, {}, {}
    for it in items:
        a = it.get("analysis") or {}
        c = a.get("category") or "综合"
        cat_counts[c] = cat_counts.get(c, 0) + 1
        t = a.get("news_type") or "商业财经"
        type_counts[t] = type_counts.get(t, 0) + 1
        k = news.importance_label(a.get("importance"))
        dist[k] = dist.get(k, 0) + 1

    lines = []
    lines.append("# 商科奶娃 · 综合新闻简报")
    lines.append("")
    lines.append("- 生成时间：%s" % now.strftime("%Y-%m-%d %H:%M"))
    lines.append("- 产品：商科奶娃（校园商科情报智能体）")
    lines.append("- 数据来源：新浪财经 7×24、新浪财经滚动、新浪国际滚动、中国政府网·政策、中新网·时政")
    lines.append("- 解析引擎：%s" % _engine_text(cfg))
    lines.append("- 资讯总数：%d 条；重点及以上：%d 条" % (total, len(important)))
    lines.append("")
    if not items:
        lines.append("> 当前暂无新闻数据，请在「新闻情报」板块点击刷新后再导出。")
        lines.append("")
        lines.append("---")
        lines.append("*本文件由「商科奶娃」Agent 自动生成*")
        return "\n".join(lines)

    lines.append("## 一、本期概览")
    lines.append("")
    lines.append("- 类型分布：" + "、".join("%s %d 条" % (t, type_counts[t]) for t in ("商业财经", "政策", "国际局势", "国内时政") if type_counts.get(t)))
    lines.append("- 领域分布：" + "、".join("%s %d 条" % (c, n) for c, n in sorted(cat_counts.items(), key=lambda kv: -kv[1])))
    lines.append("- 重要度分布：" + "、".join("%s %d 条" % (k, dist[k]) for k in ("重大", "重点", "关注", "一般") if dist.get(k)))
    lines.append("")

    lines.append("## 二、重点关注（重要度 ≥ 4）")
    lines.append("")
    if not important:
        lines.append("本期暂无重要度 4 及以上的资讯，以下为全部资讯清单。")
        lines.append("")
    for i, it in enumerate(important[:8], 1):
        a = it.get("analysis") or {}
        imp = int(a.get("importance") or 2)
        lines.append("### %d. [%s · %d/5] %s" % (i, news.importance_label(imp), imp, it.get("title") or ""))
        lines.append("")
        lines.append("- 类型：%s ｜ 来源：%s ｜ 发布时间：%s ｜ 分类：%s ｜ 影响方向：%s" % (
            a.get("news_type") or "商业财经", it.get("source") or "-", _dt_text(it.get("published_at")),
            a.get("category") or "综合", a.get("direction") or "中性"))
        lines.append("- 摘要：%s" % (a.get("summary") or "-"))
        pts = a.get("points") or []
        if pts:
            lines.append("- 核心要点：")
            for p in pts:
                lines.append("  - %s" % p)
        lines.append("- 影响研判：%s" % (a.get("impact") or "-"))
        lines.append("- 关注行业：%s" % ("、".join(a.get("sectors") or []) or "-"))
        lines.append("- 关注建议：%s" % (a.get("advice") or "-"))
        if it.get("url"):
            lines.append("- 原文：%s" % it["url"])
        lines.append("")

    lines.append("## 三、完整资讯清单")
    lines.append("")
    lines.append("| 序号 | 类型 | 重要度 | 分类 | 方向 | 标题 | 来源 | 时间 |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for i, it in enumerate(items, 1):
        a = it.get("analysis") or {}
        lines.append("| %d | %s | %s(%s/5) | %s | %s | %s | %s | %s |" % (
            i, _cell(a.get("news_type") or "商业财经"), news.importance_label(a.get("importance")), a.get("importance") or "-",
            _cell(a.get("category") or "综合"), _cell(a.get("direction") or "中性"),
            _cell(it.get("title"), 46), _cell(it.get("source")), _dt_text(it.get("published_at"))[5:]))
    lines.append("")
    lines.append("## 四、说明")
    lines.append("")
    lines.append("- 重要度与影响方向由规则引擎依据 `data/rules.json` 中的词表与权重计算；配置大模型后由大模型解析，调用失败自动降级为规则引擎。")
    lines.append("- 本简报为课堂实践项目的 Agent 输出，不构成任何投资建议。")
    lines.append("")
    lines.append("---")
    lines.append("*本文件由「商科奶娃」Agent 自动生成*")
    return "\n".join(lines)


def build_notices_report():
    cfg = config_mod.get_config()
    items = notices.sort_notices(store.read("notices", []) or [])
    nr = rules.get_rules().get("notices") or {}
    w = nr.get("weights") or {}
    th = nr.get("thresholds") or {}
    profile = cfg.get("profile") or {}
    now = store.now()
    counts = {"高": 0, "中": 0, "低": 0}
    upcoming = []
    for n in items:
        a = n.get("analysis") or {}
        lv = a.get("level")
        if lv in counts:
            counts[lv] += 1
        dl = a.get("deadline") or {}
        dt = store.parse_iso(dl.get("date"))
        if dt and dt >= now:
            upcoming.append((dt, n, dl))
    upcoming.sort(key=lambda x: x[0])
    highs = [n for n in items if (n.get("analysis") or {}).get("level") == "高"]
    mids = [n for n in items if (n.get("analysis") or {}).get("level") == "中"]
    lows = [n for n in items if (n.get("analysis") or {}).get("level") == "低"]

    lines = []
    lines.append("# 商科奶娃 · 校园公文重点评估报告")
    lines.append("")
    lines.append("- 生成时间：%s" % now.strftime("%Y-%m-%d %H:%M"))
    lines.append("- 产品：商科奶娃（校园商科情报智能体）")
    lines.append("- 评估范围：商学院通知公告、教务部信息公告（手动粘贴的公文通内容一并纳入）")
    lines.append("- 读者画像：%s %s %s 本科生，关注 %s" % (
        profile.get("school", ""), profile.get("college", ""), profile.get("grade", ""),
        "、".join(profile.get("notice_focus") or [])))
    lines.append("- 评估结果：共 %d 条；高重要 %d 条 / 中重要 %d 条 / 低重要 %d 条；未到期截止时间 %d 个" % (
        len(items), counts["高"], counts["中"], counts["低"], len(upcoming)))
    lines.append("")
    if not items:
        lines.append("> 当前暂无公文数据，请在「公文通」板块点击刷新或粘贴公文后再导出。")
        lines.append("")
        lines.append("---")
        lines.append("*本文件由「商科奶娃」Agent 自动生成*")
        return "\n".join(lines)

    def detail(idx, n):
        a = n.get("analysis") or {}
        lines.append("### %d. [%s · %d分] %s" % (idx, a.get("level"), a.get("score") or 0, n.get("title")))
        lines.append("")
        src = n.get("source_name") or "-"
        link = (" ｜ 原文：" + n["url"]) if n.get("url") else ""
        lines.append("- 来源：%s ｜ 发布日期：%s%s" % (src, _dt_text(n.get("published_at")), link))
        lines.append("- 摘要：%s" % (a.get("summary") or "-"))
        lines.append("- 评分依据：")
        for r in (a.get("reasons") or []):
            lines.append("  - %s" % r)
        dl = a.get("deadline") or {}
        if dl.get("date"):
            dt = store.parse_iso(dl["date"])
            remain = "已过截止时间" if dt and dt < now else "距今约 %d 天" % max(0, (dt - now).days)
            lines.append("- 截止时间：%s（%s；原文：%s）" % (_dt_text(dl["date"]), remain, dl.get("raw") or "-"))
        else:
            lines.append("- 截止时间：未识别到明确截止时间")
        lines.append("- 适用人群：%s" % ("、".join(a.get("audience") or []) or "-"))
        lines.append("- 行动建议：%s" % (a.get("advice") or "-"))
        lines.append("- 解析引擎：%s" % ("大模型 + 规则引擎" if a.get("engine") == "llm" else "规则引擎"))
        lines.append("")

    lines.append("## 一、高重要公文（建议优先处理）")
    lines.append("")
    if highs:
        for i, n in enumerate(highs, 1):
            detail(i, n)
    else:
        lines.append("暂无高重要公文。")
        lines.append("")

    lines.append("## 二、中重要公文（建议浏览）")
    lines.append("")
    if mids:
        for i, n in enumerate(mids[:10], 1):
            detail(i, n)
        if len(mids) > 10:
            lines.append("> 其余 %d 条中重要公文见完整清单。" % (len(mids) - 10))
            lines.append("")
    else:
        lines.append("暂无中重要公文。")
        lines.append("")

    lines.append("## 三、低重要公文（可快速扫过）")
    lines.append("")
    if lows:
        for n in lows:
            a = n.get("analysis") or {}
            lines.append("- [低 · %d分] %s（%s，%s）" % (
                a.get("score") or 0, n.get("title") or "", n.get("source_name") or "-", _dt_text(n.get("published_at"))))
    else:
        lines.append("暂无低重要公文。")
    lines.append("")

    lines.append("## 四、临近截止时间")
    lines.append("")
    if upcoming:
        lines.append("| 截止时间 | 通知 | 级别 | 评分 |")
        lines.append("| --- | --- | --- | --- |")
        for dt, n, dl in upcoming:
            a = n.get("analysis") or {}
            lines.append("| %s | %s | %s | %s |" % (dt.strftime("%Y-%m-%d %H:%M"), _cell(n.get("title"), 40), a.get("level"), a.get("score")))
    else:
        lines.append("当前没有未到期的截止时间。")
    lines.append("")

    lines.append("## 五、评估口径说明")
    lines.append("")
    lines.append("- 规则来源：`data/rules.json`（可在应用「设置 → 业务规则」中查看与调整）")
    lines.append("- 基础分：%s 分" % w.get("base", 28))
    lines.append("- 学业关键事项：每个 +%s，上限 +%s（仅匹配标题与正文前 %s 字，避免套话误触发）" % (
        w.get("core_each", 16), w.get("core_cap", 32), w.get("core_scope_chars", 600)))
    lines.append("- 行动关键词（报名/竞赛/实习等）：每个 +%s，上限 +%s" % (w.get("action_each", 9), w.get("action_cap", 18)))
    lines.append("- 一般关注词：每个 +%s，上限 +%s" % (w.get("mid_each", 6), w.get("mid_cap", 12)))
    lines.append("- 截止时间加分：≤3 天 +24、≤7 天 +18、≤14 天 +12、≤30 天 +6；已过截止时间 -6")
    lines.append("- 读者匹配：学院 +10、年级 +8、其他年级 -12、届别不符 -15、面向研究生/教职工 -25、面向教职工/教学单位 -20、面向全校/全体本科生 +4")
    lines.append("- 等级阈值：高 ≥ %s 分，中 ≥ %s 分，其余为低" % (th.get("high", 70), th.get("mid", 45)))
    lines.append("")
    lines.append("---")
    lines.append("*本文件由「商科奶娃」Agent 自动生成*")
    return "\n".join(lines)


def save_export(kind):
    """生成报告并保存到 data/exports/（另存一份「最新_xxx.md」）。返回 (filename, content)。"""
    if kind == "news":
        content = build_news_report()
        base = "新闻简报"
    elif kind == "notices":
        content = build_notices_report()
        base = "公文评估报告"
    else:
        raise ValueError("不支持的导出类型")
    filename = "%s_%s.md" % (base, _stamp())
    try:
        EXPORT_DIR.mkdir(parents=True, exist_ok=True)
        (EXPORT_DIR / filename).write_text(content, encoding="utf-8")
        (EXPORT_DIR / ("最新_%s.md" % base)).write_text(content, encoding="utf-8")
    except Exception:
        pass
    return filename, content
