"""配置管理：默认配置、读取、合并保存、脱敏。"""
import copy
import os

from . import store

DEFAULTS = {
    "product_name": "商科奶娃",
    "llm": {
        "enabled": False,
        "provider": "deepseek",
        "base_url": "https://api.deepseek.com/v1",
        "api_key": "",
        "model": "deepseek-chat",
        "timeout": 45,
    },
    "profile": {
        "school": "深圳技术大学",
        "college": "商学院",
        "grade": "2026级",
        "major": "商科",
        "interests": ["宏观经济", "人工智能", "消费与零售", "金融市场", "就业与实习", "学科竞赛"],
        "notice_focus": ["选课", "考试", "竞赛", "奖学金", "实习", "讲座"],
    },
    "watchlist": {
        "companies": [],
    },
    "news": {
        "sources": ["sina_live", "sina_roll", "sina_world", "gov_policy", "chinanews"],
        "max_items": 140,
        "analyze_top_n": 12,
        "refresh_minutes": 30,
    },
    "notices": {
        "sources": [
            {
                "id": "bs_tzgg",
                "name": "商学院通知公告",
                "url": "https://bs.sztu.edu.cn/index/tzgg.htm",
                "include": "/info/1022/",
                "enabled": True,
            },
            {
                "id": "jw_xxgg",
                "name": "教务部信息公告",
                "url": "https://jw.sztu.edu.cn/index.htm",
                "include": "info/1007/",
                "enabled": True,
            },
        ],
        "max_items": 80,
        "fetch_limit": 12,
        "refresh_minutes": 60,
    },
    "reminders": {
        "snooze_minutes": 10,
        "system_toast": True,
    },
    "push": {
        "in_app": True,
        "system_toast_items": False,
        "auto_refresh": True,
    },
}

LLM_PRESETS = {
    "deepseek": {"base_url": "https://api.deepseek.com/v1", "model": "deepseek-chat", "label": "DeepSeek"},
    "qwen": {
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "model": "qwen-plus",
        "label": "通义千问",
    },
    "openai": {"base_url": "https://api.openai.com/v1", "model": "gpt-4o-mini", "label": "OpenAI"},
    "custom": {"base_url": "", "model": "", "label": "自定义（OpenAI 兼容接口）"},
}


def _deep_merge(base, extra):
    out = copy.deepcopy(base)
    for k, v in (extra or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def get_config():
    stored = store.read("config", {})
    cfg = _deep_merge(DEFAULTS, stored)
    # 云端部署：支持通过环境变量注入大模型配置，Key 不落盘/不进仓库
    env_key = (os.environ.get("LLM_API_KEY") or "").strip()
    if env_key:
        cfg["llm"]["api_key"] = env_key
        cfg["llm"]["enabled"] = True
        cfg["llm"]["from_env"] = True
        cfg["llm"]["base_url"] = (os.environ.get("LLM_BASE_URL") or DEFAULTS["llm"]["base_url"]).strip()
        cfg["llm"]["model"] = (os.environ.get("LLM_MODEL") or DEFAULTS["llm"]["model"]).strip()
    return cfg


def save_config(incoming):
    """合并保存配置。api_key 为空字符串时不覆盖已有 Key；clear_key=True 时清除。"""
    incoming = copy.deepcopy(incoming or {})
    llm_in = incoming.get("llm") or {}
    clear_key = bool(incoming.get("clear_key") or llm_in.get("clear_key"))
    incoming.pop("clear_key", None)
    llm_in.pop("clear_key", None)
    if llm_in.get("api_key") == "" and not clear_key:
        llm_in.pop("api_key", None)
    if clear_key:
        llm_in["api_key"] = ""
    incoming["llm"] = llm_in
    stored = store.read("config", {})
    merged = _deep_merge(stored, incoming)
    store.write("config", merged)
    return get_config()


def llm_ready(cfg):
    llm = cfg.get("llm", {})
    return bool(llm.get("enabled") and llm.get("base_url") and llm.get("api_key") and llm.get("model"))


def public_config(cfg):
    out = copy.deepcopy(cfg)
    key = out.get("llm", {}).pop("api_key", "")
    from_env = bool(out.get("llm", {}).get("from_env"))
    out["llm"].pop("from_env", None)
    out["llm"]["has_key"] = bool(key)
    if from_env:
        out["llm"]["key_hint"] = "已通过环境变量配置"
    else:
        out["llm"]["key_hint"] = (key[:4] + "****" + key[-4:]) if len(key) >= 10 else ("已保存" if key else "")
    out["llm_ready"] = llm_ready(cfg)
    out["llm_presets"] = LLM_PRESETS
    return out
