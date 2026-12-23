"""本地 JSON 数据存储：线程安全、原子写入。"""
import json
import os
import threading
import uuid
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
_lock = threading.RLock()


def now():
    return datetime.now().replace(microsecond=0)


def now_iso():
    return now().isoformat()


def new_id(prefix=""):
    return f"{prefix}{uuid.uuid4().hex[:10]}"


def _path(name):
    return DATA_DIR / f"{name}.json"


def read(name, default):
    with _lock:
        p = _path(name)
        if not p.exists():
            return default
        try:
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default


def write(name, data):
    with _lock:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        p = _path(name)
        tmp = p.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, p)


def update(name, default, fn):
    """在锁内完成 读-改-写，返回 fn 的返回值。"""
    with _lock:
        data = read(name, default)
        result = fn(data)
        write(name, data)
        return result


def parse_iso(value):
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value).replace(" ", "T")[:19])
    except Exception:
        return None


def human_dt(value):
    dt = parse_iso(value)
    if not dt:
        return ""
    if dt.year == now().year:
        return dt.strftime("%m月%d日 %H:%M")
    return dt.strftime("%Y年%m月%d日 %H:%M")
