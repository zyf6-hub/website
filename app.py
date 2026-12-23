"""商科奶娃 入口：本地 Web 服务 + Agent API + 调度器。

运行：python app.py            （默认 http://127.0.0.1:8765 ，自动打开浏览器）
      python app.py --port 9000 --no-browser
"""
import argparse
import copy
import json
import os
import re
import socket
import sys
import threading
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, urlparse

from agent import config as config_mod
from agent import export as export_mod
from agent import llm, notifier, pipeline, qr as qr_mod, reminders, rules as rules_mod, scheduler, store


def get_lan_ip():
    """探测本机的局域网 IP（失败时返回空字符串）。"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.5)
        try:
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
        finally:
            s.close()
        if ip and not ip.startswith("127."):
            return ip
    except Exception:
        pass
    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip and not ip.startswith("127."):
            return ip
    except Exception:
        pass
    return ""

ROOT = Path(__file__).resolve().parent
WEB_DIR = ROOT / "web"

MIME = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
    ".json": "application/json; charset=utf-8",
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".woff2": "font/woff2",
}

# 图片/音频等体积小且很少变动的静态资源，允许浏览器缓存，避免每次点击都重新下载
CACHE_STATIC = {".mp3", ".wav", ".png", ".jpg", ".jpeg", ".svg", ".ico", ".woff2"}


class Handler(BaseHTTPRequestHandler):
    server_version = "Naiwa/1.0"

    # ---------- 基础输出 ----------
    def _send(self, status, body=b"", content_type="application/json; charset=utf-8", extra=None, cache="no-store"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, obj, status=200):
        self._send(status, json.dumps(obj, ensure_ascii=False).encode("utf-8"))

    def _read_json(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0:
            return {}
        raw = self.rfile.read(min(length, 2 * 1024 * 1024))
        try:
            data = json.loads(raw.decode("utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _error(self, message, status=400):
        self._json({"ok": False, "error": message}, status)

    # ---------- 静态文件 ----------
    def _serve_static(self, path):
        if path in ("/", "/index.html"):
            rel = "index.html"
        else:
            rel = path.lstrip("/")
        target = (WEB_DIR / rel).resolve()
        try:
            target.relative_to(WEB_DIR.resolve())
        except ValueError:
            return self._send(403, b"Forbidden", "text/plain; charset=utf-8")
        if not target.exists() or not target.is_file():
            return self._send(404, b"Not Found", "text/plain; charset=utf-8")
        suffix = target.suffix.lower()
        ctype = MIME.get(suffix, "application/octet-stream")
        cache = "public, max-age=86400" if suffix in CACHE_STATIC else "no-store"
        self._send(200, target.read_bytes(), ctype, cache=cache)

    # ---------- 路由 ----------
    def do_GET(self):
        path = urlparse(self.path).path
        try:
            if path.startswith("/api/"):
                return self._api_get(path)
            return self._serve_static(path)
        except Exception as e:
            traceback.print_exc()
            return self._error("服务器内部错误：%s" % str(e)[:120], 500)

    def do_HEAD(self):
        return self.do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            if path.startswith("/api/"):
                return self._api_post(path)
            return self._error("接口不存在", 404)
        except Exception as e:
            traceback.print_exc()
            return self._error("服务器内部错误：%s" % str(e)[:120], 500)

    def _api_get(self, path):
        if path == "/api/state":
            return self._json(pipeline.get_state())
        if path == "/api/ping":
            return self._json({"ok": True, "time": store.now_iso()})
        if path == "/api/notifications":
            notifs = notifier.list_notifications()
            return self._json({"ok": True, "notifications": notifs[-40:],
                               "unread": sum(1 for n in notifs if not n.get("read")),
                               "server_time": store.now_iso()})
        m = re.match(r"^/api/job/([\w-]+)$", path)
        if m:
            job = pipeline.get_job(m.group(1))
            if not job:
                return self._error("任务不存在或已过期", 404)
            return self._json({"ok": True, "job": job})
        if path == "/api/share":
            info = getattr(self.server, "bizradar", {}) or {}
            host = info.get("host") or "127.0.0.1"
            port = int(info.get("port") or 8765)
            public_url = (os.environ.get("RENDER_EXTERNAL_URL") or os.environ.get("PUBLIC_URL") or "").strip().rstrip("/")
            lan_ip = get_lan_ip()
            if public_url:
                # 云端部署：分享地址优先使用平台分配的公开域名
                access_url = public_url
                lan_ip = ""
            elif host in ("0.0.0.0", "::", ""):
                access_url = ("http://%s:%d" % (lan_ip, port)) if lan_ip else ""
            elif host in ("127.0.0.1", "localhost"):
                access_url = ""
            else:
                access_url = "http://%s:%d" % (host, port)
            local_url = public_url or ("http://127.0.0.1:%d" % port)
            qr_target = access_url or local_url
            try:
                qr_svg = qr_mod.svg(qr_target)
            except Exception:
                qr_svg = ""
            return self._json({
                "ok": True, "lan_enabled": bool(access_url), "lan_url": access_url,
                "lan_ip": lan_ip, "port": port, "local_url": local_url,
                "qr_svg": qr_svg, "qr_target": qr_target,
            })
        if path in ("/api/export/news", "/api/export/notices"):
            kind = path.rsplit("/", 1)[-1]
            try:
                filename, content = export_mod.save_export(kind)
            except Exception as e:
                return self._error("导出失败：%s" % str(e)[:100], 500)
            ascii_name = "bizradar_%s_%s.md" % (kind, store.now().strftime("%Y%m%d_%H%M"))
            disposition = "attachment; filename=\"%s\"; filename*=UTF-8''%s" % (ascii_name, quote(filename))
            return self._send(200, content.encode("utf-8"), "text/markdown; charset=utf-8",
                              {"Content-Disposition": disposition})
        return self._error("接口不存在", 404)

    def _api_post(self, path):
        body = self._read_json()

        if path == "/api/agent/run":
            scope = body.get("scope") or "all"
            if scope == "news":
                job = pipeline.start_job("news", "手动更新：新闻情报", lambda j: pipeline.pipeline_news(j, trigger="manual"))
            elif scope == "notices":
                job = pipeline.start_job("notices", "手动更新：校园公文", lambda j: pipeline.pipeline_notices(j, trigger="manual"))
            else:
                scope = "all"
                job = pipeline.start_job("all", "手动更新：商讯与公文", lambda j: pipeline.pipeline_all(j, trigger="manual"))
            return self._json({"ok": True, "job_id": job.id})

        if path == "/api/agent/chat":
            text = (body.get("text") or "").strip()
            if not text:
                return self._error("请输入内容")
            return self._json(pipeline.handle_chat(text))

        if path == "/api/notices/paste":
            res = pipeline.create_manual_notice(body.get("title") or "", body.get("text") or "", body.get("url") or "")
            return self._json(res, 200 if res.get("ok") else 400)

        if path == "/api/reminders":
            text = (body.get("text") or "").strip()
            if text:
                parsed = reminders.parse_reminder_text(text)
                if not parsed.get("ok"):
                    return self._json({"ok": False, "error": parsed.get("error"), "missing": parsed.get("missing")}, 400)
                res = reminders.add_reminder(parsed["title"], parsed["due_at"], source="nl", raw_text=text)
                res["assumptions"] = parsed.get("assumptions") or []
                return self._json(res, 200 if res.get("ok") else 400)
            res = reminders.add_reminder(body.get("title") or "", body.get("due_at") or "",
                                         note=body.get("note") or "", source="form")
            return self._json(res, 200 if res.get("ok") else 400)

        m = re.match(r"^/api/reminders/([\w-]+)/action$", path)
        if m:
            action = body.get("action") or ""
            if action not in ("done", "undo", "snooze", "delete", "reschedule"):
                return self._error("不支持的操作")
            if action == "reschedule":
                res = reminders.reschedule_reminder(m.group(1), body.get("due_at") or body.get("new_due") or "")
            else:
                res = reminders.action_reminder(m.group(1), action)
            return self._json(res, 200 if res.get("ok") else 400)

        if path == "/api/rules":
            if body.get("reset"):
                new_rules = rules_mod.reset_rules()
                rea = pipeline.reapply_rules()
                return self._json({"ok": True, "rules": new_rules, "reapplied": rea, "reset": True})
            incoming = body.get("rules") if isinstance(body.get("rules"), dict) else body
            saved, err = rules_mod.save_rules(incoming)
            if err:
                return self._error(err)
            rea = pipeline.reapply_rules()
            return self._json({"ok": True, "rules": saved, "reapplied": rea})

        if path == "/api/follow":
            res = pipeline.set_follow_company(body.get("company") or "", body.get("action") or "add")
            return self._json(res, 200 if res.get("ok") else 400)

        if path == "/api/config":
            saved = config_mod.save_config(body)
            if isinstance(body.get("watchlist"), dict):
                pipeline.reapply_follow()
                saved = config_mod.get_config()
            return self._json({"ok": True, "config": config_mod.public_config(saved)})

        if path == "/api/config/test-llm":
            cfg = config_mod.get_config()
            incoming = body.get("llm") or {}
            if isinstance(incoming, dict):
                tmp = copy.deepcopy(cfg)
                for k in ("provider", "base_url", "model", "timeout"):
                    if incoming.get(k) not in (None, ""):
                        tmp["llm"][k] = incoming[k]
                if incoming.get("api_key"):
                    tmp["llm"]["api_key"] = incoming["api_key"]
                tmp["llm"]["enabled"] = True
                try:
                    reply = llm.test_connection(tmp)
                    return self._json({"ok": True, "message": "连接成功，模型回复：%s" % reply})
                except Exception as e:
                    return self._json({"ok": False, "error": "连接失败：%s" % str(e)[:160]})
            try:
                reply = llm.test_connection(cfg)
                return self._json({"ok": True, "message": "连接成功，模型回复：%s" % reply})
            except Exception as e:
                return self._json({"ok": False, "error": "连接失败：%s" % str(e)[:160]})

        if path == "/api/notifications/read":
            ids = body.get("ids")
            mark_all = bool(body.get("all"))

            def handler(data):
                if not isinstance(data, list):
                    return 0
                n = 0
                for item in data:
                    if not item.get("read") and (mark_all or (isinstance(ids, list) and item.get("id") in ids)):
                        item["read"] = True
                        n += 1
                return n

            changed = store.update("notifications", [], handler)
            return self._json({"ok": True, "changed": changed})

        return self._error("接口不存在", 404)

    def log_message(self, fmt, *args):
        # 保持终端整洁，只记录错误
        pass


def main():
    parser = argparse.ArgumentParser(description="商科奶娃 —— 校园商科情报智能体")
    parser.add_argument("--port", type=int, default=8765, help="服务端口（默认 8765）")
    parser.add_argument("--host", default="127.0.0.1", help="监听地址（默认仅本机；0.0.0.0 表示允许局域网访问）")
    parser.add_argument("--lan", action="store_true", help="允许同一 Wi-Fi 下的手机/同学访问（等价于 --host 0.0.0.0）")
    parser.add_argument("--no-browser", action="store_true", help="启动后不自动打开浏览器")
    args = parser.parse_args()

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    store.DATA_DIR.mkdir(parents=True, exist_ok=True)
    # 云端平台（如 Render）通过环境变量 PORT 指定端口，并自动注入公开域名
    env_port = os.environ.get("PORT")
    port = int(env_port) if (env_port and args.port == 8765) else args.port
    public_url = (os.environ.get("RENDER_EXTERNAL_URL") or os.environ.get("PUBLIC_URL") or "").strip().rstrip("/")
    cloud = bool(env_port or os.environ.get("RENDER") or public_url)
    host = "0.0.0.0" if (args.lan or cloud) else args.host
    try:
        server = ThreadingHTTPServer((host, port), Handler)
    except OSError as e:
        print("端口 %d 启动失败：%s" % (port, e))
        print("请尝试换一个端口，例如：python app.py --port %d" % (port + 1))
        sys.exit(1)
    server.bizradar = {"host": host, "port": port,
                       "lan": bool(args.lan or cloud or host not in ("127.0.0.1", "localhost"))}
    rules_mod.get_rules()  # 首次启动生成 data/rules.json，便于核查

    scheduler.start()
    url = "http://127.0.0.1:%d" % port
    lan_ip = get_lan_ip()
    print("=" * 58)
    print("  商科奶娃 · 校园商科情报智能体")
    print("  本机访问：%s" % url)
    if public_url:
        print("  公网访问：%s" % public_url)
    elif host in ("0.0.0.0", "::"):
        if lan_ip:
            print("  局域网访问：http://%s:%d" % (lan_ip, port))
            print("  手机扫码：手机与电脑连接同一 Wi-Fi，点击页面左下角「手机扫码访问」")
        else:
            print("  未检测到局域网 IP，请确认电脑已连接 Wi-Fi 或网线")
        print("  若手机打不开：请在 Windows 防火墙弹窗中允许 Python 的专用网络访问")
    else:
        print("  手机/局域网访问：请改用 启动商科奶娃-局域网.bat，或执行 python app.py --lan")
    print("  规则配置：%s" % (store.DATA_DIR / "rules.json"))
    print("  数据目录：%s" % store.DATA_DIR)
    print("  按 Ctrl+C 停止服务")
    print("=" * 58)
    if not args.no_browser and not cloud:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务已停止")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
