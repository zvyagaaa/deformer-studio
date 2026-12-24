"""Tests for the stdlib HTTP layer (no GPU, no model needed).

Run from the repository root:  python -m pytest tests  (or python -m unittest discover tests)
"""
from __future__ import annotations

import io
import json
import shutil
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
import wave
from pathlib import Path

import app


def make_wav(seconds: float = 0.25, sr: int = 8000, channels: int = 2) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(b"\x00\x00" * int(sr * seconds) * channels)
    return buf.getvalue()


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = Path(tempfile.mkdtemp(prefix="deformer-studio-test-"))
        cls._saved = {k: getattr(app, k) for k in ("DATA_DIR", "UPLOAD_DIR", "RESULT_ROOT",
                                                    "LOG_DIR", "ZIP_DIR", "STATE_FILE", "STATE")}
        app.DATA_DIR = cls.tmp
        app.UPLOAD_DIR = cls.tmp / "uploads"
        app.RESULT_ROOT = cls.tmp / "results"
        app.LOG_DIR = cls.tmp / "logs"
        app.ZIP_DIR = cls.tmp / "cache"
        app.STATE_FILE = cls.tmp / "state.json"
        app.STATE = {"selected_model": "s", "performance": "eco",
                     "outputs": list(app.DEFAULT_OUTPUTS), "tracks": []}
        app.ensure_dirs()
        cls.httpd = app.Server(("127.0.0.1", 0), app.AppHandler)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.httpd.shutdown()
        cls.httpd.server_close()
        for k, v in cls._saved.items():
            setattr(app, k, v)
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def url(self, path: str) -> str:
        return f"http://127.0.0.1:{self.port}{path}"

    def get(self, path: str, headers: dict | None = None):
        req = urllib.request.Request(self.url(path), headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, dict(r.headers), r.read()
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), e.read()

    def post(self, path: str, data: bytes | None = None, headers: dict | None = None):
        req = urllib.request.Request(self.url(path), data=data if data is not None else b"",
                                     method="POST", headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def upload(self, name: str, data: bytes):
        req = urllib.request.Request(self.url(f"/api/tracks?name={urllib.parse.quote(name)}"),
                                     data=data, method="POST",
                                     headers={"Content-Type": "application/octet-stream"})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_state_and_static(self) -> None:
        status, _, body = self.get("/api/state")
        self.assertEqual(status, 200)
        st = json.loads(body)
        self.assertEqual(st["app"]["name"], "DeFormer Studio")
        self.assertEqual(st["selected_model"], "s")
        self.assertEqual(len(st["models"]), 2)
        self.assertEqual(st["outputs"], list(app.DEFAULT_OUTPUTS))
        self.assertEqual(len(st["output_choices"]), 13)
        status, headers, body = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("DeFormer Studio", body.decode("utf-8"))
        self.assertTrue(headers.get("Content-Type", "").startswith("text/html"))

    def test_static_traversal_is_rejected(self) -> None:
        status, _, _ = self.get("/static/%2e%2e/app.py")
        self.assertEqual(status, 404)

    def test_upload_probe_range_and_delete(self) -> None:
        data = make_wav(0.25, 8000, 2)
        status, payload = self.upload("Мой трек (demo).wav", data)
        self.assertEqual(status, 200, payload)
        track = payload["track"]
        self.assertEqual(track["name"], "Мой трек (demo).wav")
        self.assertEqual(track["status"], "ready")
        self.assertAlmostEqual(track["duration"], 0.25, places=2)
        self.assertEqual(track["sr"], 8000)
        self.assertEqual(track["channels"], 2)
        self.assertEqual(track["size"], len(data))
        tid = track["id"]

        # plain audio GET
        status, headers, body = self.get(f"/api/tracks/{tid}/audio")
        self.assertEqual(status, 200)
        self.assertEqual(len(body), len(data))
        # Range
        status, headers, body = self.get(f"/api/tracks/{tid}/audio", {"Range": "bytes=0-43"})
        self.assertEqual(status, 206)
        self.assertEqual(len(body), 44)
        self.assertEqual(headers.get("Content-Range"), f"bytes 0-43/{len(data)}")
        self.assertEqual(body[:4], b"RIFF")
        # invalid range
        status, headers, _ = self.get(f"/api/tracks/{tid}/audio", {"Range": "bytes=999999999-"})
        self.assertEqual(status, 416)

        st = json.loads(self.get("/api/state")[2])
        self.assertIn(tid, [t["id"] for t in st["tracks"]])

        req = urllib.request.Request(self.url(f"/api/tracks/{tid}"), method="DELETE")
        with urllib.request.urlopen(req, timeout=10) as r:
            self.assertEqual(r.status, 200)
        st = json.loads(self.get("/api/state")[2])
        self.assertNotIn(tid, [t["id"] for t in st["tracks"]])

    def test_upload_rejects_bad_extension(self) -> None:
        status, payload = self.upload("virus.exe", b"MZ" + b"\x00" * 100)
        self.assertEqual(status, 400)
        self.assertIn("не поддерживается", payload["error"])

    def test_upload_rejects_garbage_wav(self) -> None:
        status, payload = self.upload("broken.wav", b"not a wav file at all")
        self.assertEqual(status, 400)
        self.assertIn("Не удалось прочитать аудио", payload["error"])
        # no half-registered track must remain
        st = json.loads(self.get("/api/state")[2])
        self.assertEqual([t for t in st["tracks"] if t["name"] == "broken.wav"], [])

    def test_settings_and_queue_validation(self) -> None:
        status, payload = self.post("/api/settings", json.dumps({"model": "m"}).encode(),
                                    {"Content-Type": "application/json"})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(self.get("/api/state")[2])["selected_model"], "m")
        self.post("/api/settings", json.dumps({"model": "s"}).encode(), {"Content-Type": "application/json"})
        status, payload = self.post("/api/settings", json.dumps({"model": "nope"}).encode(),
                                    {"Content-Type": "application/json"})
        self.assertEqual(status, 400)
        status, payload = self.post("/api/settings", json.dumps({"performance": "fast"}).encode(),
                                    {"Content-Type": "application/json"})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(self.get("/api/state")[2])["performance"], "fast")
        status, payload = self.post("/api/settings", json.dumps({"performance": "nope"}).encode(),
                                    {"Content-Type": "application/json"})
        self.assertEqual(status, 400)
        self.post("/api/settings", json.dumps({"performance": "eco"}).encode(),
                  {"Content-Type": "application/json"})
        status, payload = self.post("/api/settings", json.dumps({"outputs": ["vocals", "instrumental"]}).encode(),
                                    {"Content-Type": "application/json"})
        self.assertEqual(status, 200)
        st = json.loads(self.get("/api/state")[2])
        self.assertEqual(st["outputs"], ["vocals", "instrumental"])
        for bad in ([], ["nope"]):
            status, payload = self.post("/api/settings", json.dumps({"outputs": bad}).encode(),
                                        {"Content-Type": "application/json"})
            self.assertEqual(status, 400)
        self.assertEqual(json.loads(self.get("/api/state")[2])["outputs"], ["vocals", "instrumental"])
        self.post("/api/settings", json.dumps({"outputs": list(app.DEFAULT_OUTPUTS)}).encode(),
                  {"Content-Type": "application/json"})
        # no tracks -> start returns empty
        status, payload = self.post("/api/queue/start", b"{}", {"Content-Type": "application/json"})
        self.assertEqual(status, 200)
        self.assertEqual(payload["queued"], [])

    def test_track_urls(self) -> None:
        t = {"id": "abc123", "name": "x.wav", "status": "done", "stems": [{"name": "vocals", "peaks": [1, 0.5], "rms": 0.2}],
             "instrumental": {"name": "instrumental", "peaks": [1], "rms": 0.1}}
        pub = app.public_track(t)
        self.assertEqual(pub["stems"][0]["url"], "/api/tracks/abc123/stems/vocals")
        self.assertEqual(pub["instrumental"]["url"], "/api/tracks/abc123/stems/instrumental")

    def test_safe_slug_and_range_parser(self) -> None:
        self.assertEqual(app.safe_slug("../../etc/passwd"), "passwd")
        self.assertEqual(app.safe_slug("Мой трек (demo).wav"), "Мой_трек_demo")
        self.assertEqual(app.parse_range("bytes=0-43", 1000), (0, 43))
        self.assertEqual(app.parse_range("bytes=100-", 1000), (100, 999))
        self.assertEqual(app.parse_range("bytes=-10", 1000), (990, 999))
        self.assertEqual(app.parse_range("bytes=2000-", 1000), "invalid")
        self.assertIsNone(app.parse_range(None, 1000))
        self.assertEqual(app.normalize_outputs(["instrumental", "vocals", "vocals"]),
                         ["vocals", "instrumental"])
        self.assertIsNone(app.normalize_outputs([]))
        self.assertIsNone(app.normalize_outputs(["nope"]))


if __name__ == "__main__":
    unittest.main()
