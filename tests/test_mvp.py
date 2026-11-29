"""MVP tests: run with `python3 -m unittest discover -s tests -v` from the project root.

Spins up the real app on an ephemeral port plus a tiny mock OpenAI-compatible
server, so the model path is tested without spending real API credit.
"""
import io
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image
from PIL.ExifTags import GPSTAGS


def http_json(method, url, data=None, headers=None):
    req = urllib.request.Request(url, method=method,
                                 data=json.dumps(data).encode() if data is not None else None,
                                 headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or "{}")


def multipart_image(url, img_bytes, filename="photo.jpg"):
    boundary = "----testboundary"
    body = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"{filename}\"\r\n"
        f"Content-Type: image/jpeg\r\n\r\n"
    ).encode() + img_bytes + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(url, method="POST", data=body,
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or "{}")


def _dms_rats(deg):
    d = int(deg); rem = (deg - d) * 60; m = int(rem); s = (rem - m) * 60
    return [(d, 1), (m, 1), (int(round(s * 100)), 100)]


def _gps_tiff(lat, lon):
    """Minimal TIFF EXIF block with a GPS IFD (Dhaka by default in tests)."""
    lat_rats, lon_rats = _dms_rats(abs(lat)), _dms_rats(abs(lon))
    tiff = bytearray()
    tiff += b"II*\x00\x08\x00\x00\x00"
    tiff += struct.pack("<H", 1)
    tiff += struct.pack("<HHI", 0x8825, 4, 1) + struct.pack("<I", 26)
    tiff += struct.pack("<I", 0)
    tiff += struct.pack("<H", 4)

    def ascii_entry(tag, ch):
        return struct.pack("<HHI", tag, 2, 2) + ch.encode() + b"\x00" * 3

    tiff += ascii_entry(1, "N" if lat >= 0 else "S")
    tiff += struct.pack("<HHI", 2, 5, 3) + struct.pack("<I", 80)
    tiff += ascii_entry(3, "E" if lon >= 0 else "W")
    tiff += struct.pack("<HHI", 4, 5, 3) + struct.pack("<I", 104)
    tiff += struct.pack("<I", 0)
    for n, d in lat_rats + lon_rats:
        tiff += struct.pack("<II", n, d)
    return bytes(tiff)


def make_jpeg(with_gps=False):
    buf = io.BytesIO()
    Image.new("RGB", (100, 100), "red").save(buf, format="JPEG")
    jpg = buf.getvalue()
    if not with_gps:
        return jpg
    tiff = _gps_tiff(23.8103, 90.4125)
    app1 = b"\xff\xe1" + struct.pack(">H", len(tiff) + 8) + b"Exif\x00\x00" + tiff
    return jpg[:2] + app1 + jpg[2:]


class MockModelHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass
    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        self.rfile.read(length)
        # Simulate a slow model so the one-at-a-time lock can be tested.
        time.sleep(2)
        payload = {"choices": [{"message": {"content": json.dumps({
            "location_name": "Test Square, Test City", "country": "Testland",
            "city": "Test City", "area": "Test Square", "latitude": 1.23,
            "longitude": 4.56, "confidence": "medium", "can_identify": True,
            "clues": ["test sign"], "reasoning": "mock model reasoning",
        })}}]}
        data = json.dumps(payload).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)


class TestMVP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        # Point the app at a temp data dir by copying app.py? Simpler: run the
        # app in-process with its own data dir by patching app.DATA paths.
        import app as appmod
        cls.appmod = appmod
        appmod.DATA = cls.tmp
        appmod.UPLOADS = cls.tmp / "uploads"
        appmod.CONFIG_FILE = cls.tmp / "admin_config.json"
        cls.app_server = ThreadingHTTPServer(("127.0.0.1", 0), appmod.Handler)
        cls.app_port = cls.app_server.server_address[1]
        import threading
        cls.app_thread = threading.Thread(target=cls.app_server.serve_forever, daemon=True)
        cls.app_thread.start()
        cls.mock_server = ThreadingHTTPServer(("127.0.0.1", 0), MockModelHandler)
        cls.mock_port = cls.mock_server.server_address[1]
        cls.mock_thread = threading.Thread(target=cls.mock_server.serve_forever, daemon=True)
        cls.mock_thread.start()
        cls.base = f"http://127.0.0.1:{cls.app_port}"

    @classmethod
    def tearDownClass(cls):
        cls.app_server.shutdown(); cls.mock_server.shutdown()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def poll_job(self, job_id, timeout=15):
        for _ in range(30):
            code, job = http_json("GET", f"{self.base}/api/job/{job_id}")
            self.assertEqual(code, 200)
            if job["status"] != "processing":
                return job
            time.sleep(0.5)
        self.fail("job did not finish")

    def test_health_and_home(self):
        code, body = http_json("GET", f"{self.base}/api/health")
        self.assertEqual(code, 200); self.assertTrue(body["ok"])
        with urllib.request.urlopen(f"{self.base}/", timeout=10) as r:
            self.assertIn(b"Photo Locator", r.read())

    def test_exif_gps_needs_no_model(self):
        code, data = multipart_image(f"{self.base}/api/locate", make_jpeg(with_gps=True))
        self.assertEqual(code, 200, data)
        job = self.poll_job(data["job_id"])
        self.assertEqual(job["status"], "done")
        self.assertEqual(job["source"], "exif")
        self.assertAlmostEqual(job["latitude"], 23.8103, places=3)
        self.assertAlmostEqual(job["longitude"], 90.4125, places=3)

    def test_no_model_configured(self):
        # Tests run alphabetically, so the mock-model test may have run first.
        # Clear any saved model config so this test really has no model.
        try:
            self.appmod.CONFIG_FILE.unlink()
        except FileNotFoundError:
            pass
        code, data = multipart_image(f"{self.base}/api/locate", make_jpeg())
        self.assertEqual(code, 200, data)
        job = self.poll_job(data["job_id"])
        self.assertEqual(job["status"], "needs_model")

    def test_mock_model_and_one_at_a_time(self):
        code, cfg = http_json("POST", f"{self.base}/api/admin/config", {
            "base_url": f"http://127.0.0.1:{self.mock_port}/v1",
            "model": "mock-vision", "api_key": "test-token"})
        self.assertEqual(code, 200, cfg)
        self.assertNotIn("test-token", json.dumps(cfg))
        code, data = multipart_image(f"{self.base}/api/locate", make_jpeg())
        self.assertEqual(code, 200, data)
        # Second upload while the first is still running must be rejected.
        code2, data2 = multipart_image(f"{self.base}/api/locate", make_jpeg())
        self.assertEqual(code2, 429)
        job = self.poll_job(data["job_id"])
        self.assertEqual(job["status"], "done")
        self.assertEqual(job["source"], "model")
        self.assertEqual(job["latitude"], 1.23)
        self.assertEqual(job["city"], "Test City")


if __name__ == "__main__":
    unittest.main()
