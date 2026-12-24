"""DeFormer Studio — native desktop window.

Uses pywebview (Microsoft Edge WebView2 on Windows) so the app opens as a normal
window with no browser tab and no address to type. The Python core still talks over
an internal loopback socket; it is private to the window and never shown to the user.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
import traceback
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(APP_DIR))

import app as core  # noqa: E402

LOG_FILE = core.DATA_DIR / "desktop.log"


def log(text: str) -> None:
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {text}"
    try:
        core.DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:  # noqa: BLE001
        pass
    try:
        print(line, flush=True)
    except Exception:  # noqa: BLE001 - pythonw has no console
        pass


def fatal(title: str, message: str) -> None:
    log("FATAL: " + message)
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, message, title, 0x10)
            return
        except Exception:  # noqa: BLE001
            pass
    print(message, file=sys.stderr)


def main() -> int:
    ap = argparse.ArgumentParser(description="DeFormer Studio desktop window")
    ap.add_argument("--device", default=os.environ.get("DEFORMER_STUDIO_DEVICE", "auto"),
                    choices=["auto", "cuda", "cpu"])
    ap.add_argument("--selftest", action="store_true", help=argparse.SUPPRESS)
    args = ap.parse_args()

    try:
        import webview
    except Exception as exc:  # noqa: BLE001
        fatal("DeFormer Studio",
              "Не установлен pywebview — компонент окна приложения.\n\n"
              "Выполните в папке проекта:\n"
              "  .venv\\Scripts\\python.exe -m pip install -r requirements.txt\n\n"
              f"Ошибка: {exc}")
        return 1

    try:
        core.ensure_dirs()
        core.load_state()
        core.SERVER_INFO["device"] = args.device
        port = core.pick_port(int(os.environ.get("DEFORMER_STUDIO_PORT", "8765")))
        url = f"http://127.0.0.1:{port}/"
        core.SERVER_INFO["url"] = url
        httpd = core.Server(("127.0.0.1", port), core.AppHandler)
        threading.Thread(target=core.dispatcher_loop, daemon=True, name="dispatcher").start()
        threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.4},
                         daemon=True, name="http-core").start()
        log(f"DeFormer Studio {core.VERSION} window at {url}")
    except Exception as exc:  # noqa: BLE001
        fatal("DeFormer Studio", f"Не удалось запустить ядро приложения:\n{exc}\n\n{traceback.format_exc()[-1500:]}")
        return 1

    webview.settings["ALLOW_DOWNLOADS"] = True
    try:
        window = webview.create_window(
            "DeFormer Studio", url,
            width=1440, height=980, min_size=(1000, 680),
            background_color="#0b0e14", text_select=True, confirm_close=False,
        )
    except Exception as exc:  # noqa: BLE001
        fatal("DeFormer Studio", f"Не удалось создать окно:\n{exc}")
        return 1

    if args.selftest:
        def _probe() -> None:
            for _ in range(120):
                time.sleep(0.35)
                try:
                    res = window.evaluate_js(
                        "JSON.stringify({title: document.title, state: document.readyState, "
                        "tracks: document.querySelectorAll('.track').length, "
                        "status: (document.querySelector('.status-badge') || {}).textContent || null, "
                        "lang: document.documentElement.lang})")
                    data = json.loads(res) if res else None
                    if data and data.get("state") == "complete":
                        print("SELFTEST " + json.dumps(data, ensure_ascii=False), flush=True)
                        (core.DATA_DIR / "desktop-selftest.json").write_text(
                            json.dumps(data, ensure_ascii=False), encoding="utf-8")
                        time.sleep(1.5)
                        window.destroy()
                        return
                except Exception:  # noqa: BLE001
                    pass
            try:
                window.destroy()
            except Exception:  # noqa: BLE001
                pass
        threading.Thread(target=_probe, daemon=True, name="selftest").start()

    try:
        webview.start(gui="edgechromium", debug=False)
    except Exception as exc:  # noqa: BLE001
        log("webview error: " + traceback.format_exc())
        fatal("DeFormer Studio", f"Окно приложения завершилось с ошибкой:\n{exc}")
        return 1
    finally:
        core.SHUTTING_DOWN.set()
        try:
            core.kill_proc(core.RUNNING.get("proc"))
        except Exception:  # noqa: BLE001
            pass
        try:
            httpd.shutdown()
            httpd.server_close()
        except Exception:  # noqa: BLE001
            pass
        try:
            with core.LOCK:
                core.persist_state()
        except Exception:  # noqa: BLE001
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
