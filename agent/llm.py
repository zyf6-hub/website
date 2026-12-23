"""OpenAI 兼容的大模型调用封装（DeepSeek / 通义千问 / OpenAI 等）。"""
import json
import re
import urllib.error
import urllib.request

from . import config


class LLMError(Exception):
    pass


def _endpoint(base_url):
    base = base_url.rstrip("/")
    if base.endswith("/chat/completions"):
        return base
    return base + "/chat/completions"


def chat(cfg, messages, temperature=0.25, max_tokens=1600, timeout=None):
    llm = cfg.get("llm", {})
    if not config.llm_ready(cfg):
        raise LLMError("未启用或未配置大模型")
    body = {
        "model": llm.get("model"),
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }
    req = urllib.request.Request(
        _endpoint(llm.get("base_url", "")),
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + llm.get("api_key", ""),
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout or llm.get("timeout", 45)) as resp:
            raw = resp.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode("utf-8", "ignore")[:180]
        except Exception:
            pass
        raise LLMError(f"HTTP {e.code} {detail}".strip())
    except Exception as e:
        raise LLMError(str(e)[:180])
    try:
        data = json.loads(raw)
        return data["choices"][0]["message"]["content"] or ""
    except Exception:
        raise LLMError("大模型返回格式异常")


def parse_json_loose(text):
    """从模型输出中提取 JSON（兼容 ```json 代码块与前后说明文字）。"""
    if not text:
        raise ValueError("空输出")
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*", "", t)
    t = re.sub(r"\s*```$", "", t)
    try:
        return json.loads(t)
    except Exception:
        pass
    for open_ch, close_ch in (("[", "]"), ("{", "}")):
        start = t.find(open_ch)
        end = t.rfind(close_ch)
        if start != -1 and end > start:
            try:
                return json.loads(t[start:end + 1])
            except Exception:
                continue
    raise ValueError("无法解析 JSON")


def test_connection(cfg):
    reply = chat(cfg, [{"role": "user", "content": "请只回复两个字：正常"}], max_tokens=16, timeout=20)
    return reply.strip()[:40]
