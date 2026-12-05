"""Open WebUI(OpenAI 이미지 방식) → Z-Image Studio(/generate) 연결 다리. 127.0.0.1:8002
메모리 절약: 그림 요청이 올 때만 Z-Image 서버(약 11GB)를 켜고, 5분 동안 요청이 없으면 끈다."""
import base64, json, os, subprocess, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ZIMG = "http://127.0.0.1:8001"
ZIMG_CMD = [os.path.expanduser("~/.local/bin/zimg"), "serve", "--host", "127.0.0.1", "--port", "8001", "--disable-mcp"]
IDLE_SECONDS = 300
LOG = os.path.expanduser("~/.open-webui/zimage_server.log")
state = {"proc": None, "last": 0.0}
lock = threading.Lock()


def _alive():
    try:
        urllib.request.urlopen(ZIMG + "/models", timeout=2)
        return True
    except Exception:
        return False


def _ensure_server():
    with lock:
        state["last"] = time.time()
        if _alive():
            return
        if not (state["proc"] and state["proc"].poll() is None):
            state["proc"] = subprocess.Popen(ZIMG_CMD, stdout=open(LOG, "a"), stderr=subprocess.STDOUT)
        for _ in range(120):
            if _alive():
                return
            time.sleep(1)
        raise RuntimeError("Z-Image 서버가 켜지지 않음")


def _reaper():
    while True:
        time.sleep(30)
        with lock:
            p = state["proc"]
            if p and p.poll() is None and time.time() - state["last"] > IDLE_SECONDS:
                p.terminate()
                state["proc"] = None


def _size(s):
    try:
        w, h = (int(x) for x in str(s).lower().split("x"))
    except Exception:
        w, h = 1024, 1024
    return max(256, min(w, 2048)) // 16 * 16, max(256, min(h, 2048)) // 16 * 16


class H(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path.rstrip("/").endswith("/models"):
            return self._send(200, {"data": [{"id": "z-image-turbo", "object": "model"}]})
        self._send(404, {"error": "not found"})

    def do_POST(self):
        if not self.path.rstrip("/").endswith("/images/generations"):
            return self._send(404, {"error": "not found"})
        req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        w, h = _size(req.get("size", "1024x1024"))
        body = json.dumps({"prompt": req.get("prompt", ""), "width": w, "height": h,
                           "steps": int(req.get("steps", 9))}).encode()
        try:
            _ensure_server()
            r = json.load(urllib.request.urlopen(urllib.request.Request(
                ZIMG + "/generate", body, {"Content-Type": "application/json"}), timeout=600))
            url = r["image_url"] if r["image_url"].startswith("http") else ZIMG + r["image_url"]
            img = urllib.request.urlopen(url, timeout=60).read()
            state["last"] = time.time()
        except Exception as e:
            return self._send(500, {"error": {"message": f"Z-Image 실패: {e}"}})
        self._send(200, {"created": 0, "data": [{"b64_json": base64.b64encode(img).decode()}]})

    def log_message(self, *a):
        pass


threading.Thread(target=_reaper, daemon=True).start()
ThreadingHTTPServer(("127.0.0.1", 8002), H).serve_forever()
