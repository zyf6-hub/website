"""业务规则配置：把「专门知识」外置为可读、可改、可核查的 data/rules.json。

包含：
- news：新闻分类词表、资讯大类词表、强信号词、利好/利空词、行业映射、权重、推送门槛
- notices：公文重要度评分的关键词分层、评分权重、等级阈值、面向教职工的判定词
"""
import copy

from . import store

DEFAULT_RULES = {
    "version": 1,
    "news": {
        "push_threshold": 4,
        "news_types": {
            "labels": ["商业财经", "政策", "国际局势", "国内时政"],
            "policy_keywords": ["国务院", "国常会", "中共中央", "办公厅", "发改委", "财政部", "证监会", "金融监管总局",
                                "工信部", "商务部", "海关总署", "统计局", "能源局", "医保局", "住建部", "交通运输部",
                                "市场监管总局", "央行", "政策", "新规", "办法", "条例", "意见", "规划", "试点", "部署",
                                "批复", "征求意见", "立法", "税收", "减税", "补贴", "通知", "决定"],
            "world_keywords": ["外交部", "制裁", "冲突", "战争", "袭击", "停火", "峰会", "大选", "总统", "总理",
                               "北约", "以色列", "乌克兰", "俄罗斯", "伊朗", "朝鲜", "导弹", "军方", "领土",
                               "外交", "特朗普", "普京", "泽连斯基", "白宫", "五角大楼", "联合国", "巴勒斯坦",
                               "加沙", "黎巴嫩", "叙利亚", "红海", "胡塞", "塔利班", "巴基斯坦", "印度"],
        },
        "categories": {
            "宏观经济": ["GDP", "CPI", "PPI", "PMI", "经济", "财政", "就业", "失业", "通胀", "通缩", "社融",
                     "信贷", "非农", "社零", "工业增加值", "制造业", "国常会", "国务院", "发改委", "统计局",
                     "财政部", "货币政策", "增长预期", "经济数据"],
            "金融市场": ["股市", "A股", "港股", "美股", "债市", "国债", "收益率", "汇率",
                     "美联储", "央行", "降息", "加息", "降准", "券商", "基金", "保险", "银行", "黄金", "原油",
                     "期货", "IPO", "上市", "涨停", "跌停", "指数", "港交所", "上交所", "深交所", "证券",
                     "估值", "主权基金", "外汇"],
            "产业公司": ["公司", "集团", "财报", "营收", "净利", "利润", "并购", "收购", "扩产", "订单",
                     "签约", "裁员", "破产", "产能", "工厂", "中标", "合资", "战略合作", "公告", "华为", "苹果",
                     "特斯拉", "小米", "比亚迪", "腾讯", "阿里", "京东", "美团", "英伟达", "台积电", "宁德时代"],
            "科技与AI": ["人工智能", "AI", "大模型", "芯片", "半导体", "算力", "数据中心", "机器人", "自动驾驶",
                     "软件", "云计算", "互联网", "算法", "OpenAI", "Anthropic", "Claude", "GPT", "光刻",
                     "存储", "手机", "通信", "6G", "量子", "卫星", "低空经济"],
            "消费与零售": ["消费", "零售", "电商", "品牌", "餐饮", "旅游", "酒店", "免税", "白酒", "食品", "饮料",
                     "服装", "汽车销量", "新能源车", "直播", "带货", "会员", "客流", "电影", "票房", "家电"],
            "政策监管": ["监管", "条例", "法规", "征求意见", "处罚", "合规", "反垄断", "新规", "证监会",
                     "市场监管", "网信办", "商务部", "海关", "办法", "规定", "试点", "改革", "立法", "禁令"],
            "国际经贸": ["关税", "出口", "进口", "制裁", "欧盟", "美国", "日本", "韩国", "欧洲", "海外", "贸易",
                     "供应链", "一带一路", "地缘", "战争", "冲突", "外交", "跨境", "签证", "俄罗斯", "乌克兰",
                     "中东", "北约", "出口管制"],
        },
        "strong_words": ["降息", "加息", "降准", "降费", "关税", "制裁", "出口管制", "战争", "冲突", "暴跌",
                         "暴涨", "熔断", "涨停", "跌停", "爆雷", "暴雷", "破产", "违约", "债务危机", "议息",
                         "重大", "突发", "紧急", "国务院", "国常会", "反垄断", "收购", "并购", "IPO",
                         "裁员", "召回", "停产", "禁令", "补贴", "减税", "美联储"],
        "pos_words": ["增长", "上调", "利好", "突破", "创新高", "回暖", "复苏", "扩张", "盈利", "扭亏", "中标",
                      "获批", "签约", "合作", "补贴", "减税", "降准", "降息", "回购", "增持", "超预期", "大涨",
                      "上涨", "提振", "放宽", "刺激", "追加", "受益", "创纪录", "提速"],
        "neg_words": ["下跌", "下滑", "下降", "亏损", "裁员", "破产", "违约", "处罚", "调查", "制裁", "关税",
                      "加息", "收紧", "风险", "警告", "暴跌", "跌停", "召回", "停产", "禁令", "罚款", "诉讼",
                      "退市", "衰退", "萎缩", "低于预期", "削减", "出口管制", "冲突", "战争", "袭击", "暂停",
                      "承压", "放缓", "爆雷", "暴雷"],
        "sector_hints": {
            "降息": ["银行", "房地产", "成长股"], "降准": ["银行", "房地产", "券商"], "加息": ["银行", "房地产", "黄金"],
            "关税": ["出口链", "跨境电商", "航运物流"], "制裁": ["半导体", "出口链", "能源"], "出口管制": ["半导体", "稀土", "算力"],
            "AI": ["半导体", "算力", "软件服务"], "人工智能": ["半导体", "算力", "应用软件"], "大模型": ["算力", "云服务", "应用软件"],
            "芯片": ["半导体", "消费电子", "设备材料"], "半导体": ["半导体", "消费电子", "设备材料"], "算力": ["服务器", "光模块", "IDC"],
            "机器人": ["减速器", "伺服电机", "本体厂商"], "新能源车": ["锂电", "整车", "充电桩"], "汽车": ["整车", "零部件", "经销商"],
            "消费": ["食品饮料", "零售", "服务消费"], "零售": ["商超", "电商", "品牌商"], "电商": ["平台经济", "物流", "品牌商"],
            "房地产": ["地产开发", "建材", "家居"], "黄金": ["贵金属", "金饰零售"], "原油": ["石油石化", "油服", "化工"],
            "汇率": ["出口链", "海外收入占比高企业"], "美联储": ["成长股", "黄金", "新兴市场"], "IPO": ["券商", "创投"],
            "并购": ["券商", "标的所属行业"], "医保": ["医药", "医疗服务"], "稀土": ["小金属", "磁材"], "钨": ["小金属", "硬质合金"],
        },
        "default_sectors": {
            "宏观经济": ["大盘蓝筹", "周期板块"], "金融市场": ["银行", "非银金融", "高股息"], "产业公司": ["所属行业龙头"],
            "科技与AI": ["半导体", "算力", "消费电子"], "消费与零售": ["食品饮料", "零售", "服务消费"],
            "政策监管": ["合规敏感行业"], "国际经贸": ["出口链", "跨境电商", "航运物流"], "综合": ["关注相关板块"],
        },
        "advice": {
            "宏观经济": "建议结合宏观经济学课程，跟踪后续政策与数据（如 CPI、PMI）的验证。",
            "金融市场": "建议关注相关资产价格与利率、汇率的联动，可作为金融课堂案例持续跟踪。",
            "产业公司": "建议关注公司后续公告与财报，思考其商业模式与竞争格局的变化。",
            "科技与AI": "建议关注技术落地节奏与产业链受益环节，可与商科数字化课程结合思考。",
            "消费与零售": "建议关注消费趋势与渠道变化，可积累为营销与零售管理案例。",
            "政策监管": "建议关注政策细则与执行时间表，评估其对行业合规成本与竞争格局的影响。",
            "国际经贸": "建议关注贸易流向与汇率变化，思考对出口链企业成本与订单的影响。",
            "综合": "建议结合课堂所学，持续跟踪事件后续进展与市场反应。",
        },
        "weights": {
            "base": 2.0,
            "macro_bonus": 0.4,
            "strong_each": 0.8,
            "strong_cap": 1.6,
            "number_bonus": 0.35,
            "interest_bonus": 0.35,
            "long_bonus": 0.2,
            "category_hits": ["宏观经济", "金融市场", "国际经贸", "政策监管"],
        },
    },
    "notices": {
        "core_keywords": [
            "选课", "退课", "重修", "补考", "缓考", "期末考试", "四六级", "英语四", "英语六", "考试", "学籍",
            "毕业", "学位", "奖学金", "助学金", "推免", "保研", "转专业", "辅修", "缴费", "停课",
            "调课", "放假", "开学", "返校", "培养方案", "教学计划", "校历", "论文", "答辩", "体测", "学分",
            "缓交", "绿色通道", "入伍", "征兵", "退宿", "宿舍",
        ],
        "action_keywords": [
            "报名", "注册", "截止", "竞赛", "大赛", "挑战杯", "创新创业", "实习", "招聘", "就业", "宣讲会",
            "评优", "医保", "紧急", "预警", "台风", "暴雨",
        ],
        "mid_keywords": [
            "讲座", "论坛", "学术", "报告", "交流", "项目", "申报", "立项", "课题", "课程", "教材", "答疑",
            "图书馆", "志愿", "活动", "培训", "问卷", "调研", "公示", "名单", "评选", "选拔", "招募",
            "夏令营", "开放日", "研讨会", "分享会", "沙龙", "工作坊", "安全",
        ],
        "staff_hints": ["命题工作", "监考", "阅卷", "教材计划", "开课单位", "教学案例", "质量评价", "教师", "教职工", "新入职"],
        "title_emphasis_words": ["紧急", "重要", "务必", "提醒"],
        "open_title_words": ["全体", "全校", "本科生"],
        "weights": {
            "base": 28,
            "core_each": 16,
            "core_cap": 32,
            "core_scope_chars": 600,
            "action_each": 9,
            "action_cap": 18,
            "mid_each": 6,
            "mid_cap": 12,
            "title_emphasis": 6,
            "college": 10,
            "grade": 8,
            "grade_mismatch": -12,
            "grad_year_offset": 4,
            "grad_year_mismatch": -15,
            "audience_mismatch": -25,
            "staff_penalty": -20,
            "open_to_all": 4,
            "past_deadline": -6,
            "deadline_bonus": {"3": 24, "7": 18, "14": 12, "30": 6},
        },
        "thresholds": {"high": 70, "mid": 45},
    },
}

_cache = {"mtime": None, "data": None}


def defaults():
    return copy.deepcopy(DEFAULT_RULES)


def _merge(base, extra):
    out = copy.deepcopy(base)
    for k, v in (extra or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def get_rules():
    """读取 data/rules.json；不存在时写入默认规则。按文件 mtime 缓存。"""
    p = store.DATA_DIR / "rules.json"
    try:
        if not p.exists():
            data = defaults()
            store.write("rules", data)
            _cache.update(mtime=p.stat().st_mtime, data=data)
            return copy.deepcopy(data)
        mtime = p.stat().st_mtime
        if _cache["data"] is not None and _cache["mtime"] == mtime:
            return copy.deepcopy(_cache["data"])
        raw = store.read("rules", {})
        data = _merge(DEFAULT_RULES, raw if isinstance(raw, dict) else {})
        _cache.update(mtime=mtime, data=data)
        return copy.deepcopy(data)
    except Exception:
        return defaults()


def _clean_list(value):
    if isinstance(value, str):
        value = value.replace("\n", ",").replace("，", ",").replace("、", ",").replace(";", ",").split(",")
    if not isinstance(value, list):
        return []
    out, seen = [], set()
    for x in value:
        s = str(x).strip()
        if s and s not in seen:
            seen.add(s)
            out.append(s[:40])
    return out


def _sanitize(default, incoming):
    """按默认结构做类型校验与范围限制，只接受已知字段。"""
    if isinstance(default, dict):
        if not isinstance(incoming, dict):
            return copy.deepcopy(default)
        out = {}
        for k, dv in default.items():
            out[k] = _sanitize(dv, incoming[k]) if k in incoming else copy.deepcopy(dv)
        return out
    if isinstance(default, list):
        return _clean_list(incoming)
    if isinstance(default, bool):
        return bool(incoming)
    if isinstance(default, (int, float)):
        try:
            num = float(incoming)
        except (TypeError, ValueError):
            return default
        if isinstance(default, int) and not isinstance(default, bool):
            num = int(round(num))
        return max(-1000, min(10000, num))
    if isinstance(default, str):
        return str(incoming)[:200] if incoming is not None else default
    return copy.deepcopy(default)


def save_rules(incoming):
    """保存规则（只接受已知字段），返回 (rules, error)。"""
    current = get_rules()
    if not isinstance(incoming, dict):
        return current, "规则数据格式不正确"
    merged = _merge(current, incoming)
    clean = _sanitize(DEFAULT_RULES, merged)
    # 关键范围约束
    clean["news"]["push_threshold"] = max(1, min(5, int(clean["news"]["push_threshold"])))
    th = clean["notices"]["thresholds"]
    th["high"] = max(0, min(100, int(th["high"])))
    th["mid"] = max(0, min(100, int(th["mid"])))
    if th["mid"] > th["high"]:
        th["mid"] = th["high"]
    clean["version"] = int(clean.get("version") or 1) + 1
    store.write("rules", clean)
    p = store.DATA_DIR / "rules.json"
    try:
        _cache.update(mtime=p.stat().st_mtime, data=clean)
    except Exception:
        _cache.update(mtime=None, data=None)
    return get_rules(), None


def reset_rules():
    data = defaults()
    store.write("rules", data)
    p = store.DATA_DIR / "rules.json"
    try:
        _cache.update(mtime=p.stat().st_mtime, data=data)
    except Exception:
        _cache.update(mtime=None, data=None)
    return get_rules()
