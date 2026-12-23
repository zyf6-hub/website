"""消息通知：应用内消息中心 + Windows 系统 Toast。"""
import base64
import subprocess
import sys
from pathlib import Path

from . import store

_PS1 = Path(__file__).resolve().parent / "notify.ps1"


def system_toast(title, message):
    """调用 PowerShell 发送 Windows 系统通知；失败时静默返回 False。"""
    if sys.platform != "win32" or not _PS1.exists():
        return False
    try:
        e = lambda s: base64.b64encode((s or "").encode("utf-8")).decode("ascii")
        cmd = [
            "powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
            "-File", str(_PS1), "-TitleB64", e(title), "-MsgB64", e(message),
        ]
        flags = 0x08000000  # CREATE_NO_WINDOW
        subprocess.run(cmd, timeout=12, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       creationflags=flags)
        return True
    except Exception:
        return False


def list_notifications():
    return store.read("notifications", [])


def push(type_, title, body, ref_id=None, important=False, toast=False, force=False):
    """新增一条消息；相同 type+ref_id 默认去重。返回 (notification, created)。"""
    def handler(data):
        if not isinstance(data, list):
            data = []
        if ref_id and not force:
            for n in data:
                if n.get("type") == type_ and n.get("ref_id") == ref_id:
                    return n, False
        notif = {
            "id": store.new_id("n_"),
            "type": type_,
            "title": title,
            "body": body,
            "ref_id": ref_id,
            "important": bool(important),
            "read": False,
            "created_at": store.now_iso(),
        }
        data.append(notif)
        del data[:-120]
        return notif, True

    notif, created = store.update("notifications", [], handler)
    if created and toast:
        system_toast(title, body)
    return notif, created


if __name__ == "__main__":
    # 手动测试：python -m agent.notifier
    ok = system_toast("商科奶娃", "系统通知测试：到点提醒功能正常")
    print("toast sent:", ok)
