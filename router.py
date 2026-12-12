#!/usr/bin/env python3
"""AllensteinRouter: lokalny gateway agregujący darmowe upstreamy routerów AI.

Jeden endpoint OpenAI-compatible (http://127.0.0.1:4010/v1) dla modeli z:
  or/    OpenRouter free (lista dynamiczna po cenie 0, klucz przez `omp token`)
  kilo/  Kilo Gateway anonimowo (lista statyczna 11)
  orca/  OrcaRouter (klucz z sekcji orcarouter w ~/.omp/agent/models.yml)
  uno/   UnoRouter (lista dynamiczna :free, filtr czatowy; czat wymaga klucza z env UNOROUTER_API_KEY)
  any/   AnyRouter (lista dynamiczna zero-price czatowa; czat wymaga klucza z env ANYROUTER_API_KEY)
  r9/    lokalny 9Router 127.0.0.1:20128 (lista statyczna 29)

Bind wyłącznie loopback. Opcjonalny klucz inbound: env NASZ_ROUTER_KEY.
Stdlib only. Sekrety nie są wypisywane ani logowane.
"""
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = "127.0.0.1"
PORT = int(os.environ.get("NASZ_PORT", "4010"))
INBOUND_KEY = os.environ.get("NASZ_ROUTER_KEY", "")
MODELS_YML = os.path.expanduser("~/.omp/agent/models.yml")
TIMEOUT = 120

KILO_MODELS = [
    "kilo-auto/free", "openrouter/free", "meta/muse-ember-1.1:free",
    "recursive/flint-v1.1:free", "scaledown/toolcall:free",
    "nvidia/nemotron-3.5-super-vl:free", "nvidia/nemotron-3.5-lightning:free",
    "nvidia/nemotron-3-ultra-550b-a55b:free",
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
    "reflection/beam-contributor", "stealth/glyph-cluster",
]
ORCA_MODELS = [
    "orcarouter/free", "deepseek/deepseek-v4-flash-free",
    "deepseek/deepseek-v4.1-flash-free", "tencent/hy3-free",
    "tencent/hy4-preview-free", "z-ai/glm-5.3-flash-free",
    "orcarouter/fusion", "orcarouter/fusion-flash", "orcarouter/fusion-mini",
]
R9_MODELS = [
    "cc/claude-fable-5", "cc/claude-sonnet-5", "cc/claude-opus-4-8",
    "cc/claude-opus-4-7", "cc/claude-haiku-4-5-20251001", "cx/gpt-5.6-sol",
    "cx/gpt-5.6-sol-review", "cx/gpt-5.6-terra", "cx/gpt-5.6-terra-review",
    "cx/gpt-5.6-luna", "cx/gpt-5.6-luna-review", "cx/gpt-5.5",
    "cx/gpt-5.5-review", "cx/gpt-5.4", "cx/gpt-5.4-review", "cx/gpt-5.4-mini",
    "cx/gpt-5.4-mini-review", "cx/gpt-5.3-codex-spark",
    "cx/gpt-5.3-codex-spark-review", "kimi/kimi-k3", "kimi/k3",
    "kimi/kimi-for-coding", "kimi/kimi-for-coding-highspeed",
    "kimi/kimi-k2.7-code", "kimi/kimi-k2.7-code-highspeed", "kimi/kimi-k2.6",
    "kimi/kimi-k2.5", "kimi/kimi-k2.5-thinking", "kimi/kimi-latest",
]

_cache = {}
_cache_lock = threading.Lock()


def log(*a):
    print("[allensteinrouter]", *a, flush=True)


def omp_token(provider):
    try:
        out = subprocess.run(["omp", "token", provider], capture_output=True,
                             text=True, timeout=20)
        tok = out.stdout.strip()
        return tok or None
    except Exception as e:
        log(f"omp token {provider} failed: {type(e).__name__}")
        return None


def orca_key():
    env_key = os.environ.get("ALLENSTEIN_ORCA_API_KEY")
    if env_key:
        return env_key
    try:
        with open(MODELS_YML) as f:
            lines = f.read().splitlines()
    except OSError:
        return None
    in_orca = False
    for ln in lines:
        if ln.startswith("  orcarouter:"):
            in_orca = True
            continue
        if in_orca:
            if ln.startswith("  ") and not ln.startswith("    ") and ":" in ln:
                break
            s = ln.strip()
            if s.startswith("apiKey:"):
                v = s.split(":", 1)[1].strip().strip('"').strip("'")
                return v or None
    return None


def http_get_json(url, key=None):
    h = {        "User-Agent": "allensteinrouter/1.0"}
    if key:
        h["Authorization"] = f"Bearer {key}"
    req = urllib.request.Request(url, headers=h, method="GET")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read(5_000_000).decode("utf-8", "replace"))


def zero_price(m):
    p = m.get("pricing") or {}
    def z(v):
        return v in (0, "0", "0.0") or (isinstance(v, (int, float)) and v == 0)
    return z(p.get("prompt")) and z(p.get("completion"))


def openrouter_models():
    key = os.environ.get("OPENROUTER_API_KEY") or omp_token("openrouter")
    data = http_get_json("https://openrouter.ai/api/v1/models", key)
    out = []
    for m in data.get("data", []):
        mid = m.get("id", "")
        if not mid or "lyria" in mid:  # pomijamy modele muzyczne
            continue
        if zero_price(m):
            out.append(mid)
    return sorted(out)


_IMG_SUB = ("image", "embed", "flux", "sdxl", "pony", "anime", "animerge",
            "dreamshaper", "deliberate", "juggernaut", "absolutereality",
            "albedo", "amponyx", "fustercluck", "cyberrealistic", "realvis",
            "anything", "txt2img", "diffusion", "imagen", "wifu", "photography",
            "majicmix", "dall")
_IMG_TOK = {"xl", "sd", "epi"}


def _chat_like(mid):
    low = mid.lower()
    if any(s in low for s in _IMG_SUB):
        return False
    return not (set(re.split(r"[^a-z0-9]+", low)) & _IMG_TOK)


def uno_models():
    data = http_get_json("https://api.unorouter.com/v1/models",
                         os.environ.get("UNOROUTER_API_KEY") or None)
    bad = {"image-generation", "embedding", "audio", "video", "rerank", "tts", "stt"}
    out = []
    for m in data.get("data", []):
        mid = m.get("id", "")
        types = set(m.get("supported_endpoint_types") or [])
        if not mid or types & bad or not _chat_like(mid):
            continue
        if ":free" in mid or zero_price(m):
            out.append(mid)
    return sorted(out)


def anyrouter_models():
    data = http_get_json("https://anyrouter.dev/api/v1/models",
                         os.environ.get("ANYROUTER_API_KEY") or None)
    out = []
    for m in data.get("data", []):
        mid = m.get("id", "")
        if not mid:
            continue
        mod = (m.get("architecture") or {}).get("modality", "")
        if mod and not mod.endswith("->text"):
            continue
        if m.get("category", "") in ("embedding", "image", "audio"):
            continue
        p = m.get("pricing") or {}
        try:
            if float(p.get("prompt", 1)) != 0 or float(p.get("completion", 1)) != 0:
                continue
        except (TypeError, ValueError):
            continue
        out.append(mid)
    return sorted(out)


def dynamic_models(prefix, fn, ttl=600):
    now = time.time()
    with _cache_lock:
        ent = _cache.get(prefix)
        if ent and now - ent[0] + ttl > now:
            return ent[1]
    try:
        val = fn()
    except Exception as e:
        log(f"dynamic models {prefix} failed: {type(e).__name__}")
        with _cache_lock:
            ent = _cache.get(prefix)
            return ent[1] if ent else []
    with _cache_lock:
        _cache[prefix] = (time.time(), val)
    return val
_keys = {}


def upstream_key(prefix):
    if prefix == "or":
        if "or" not in _keys:
            _keys["or"] = os.environ.get("OPENROUTER_API_KEY") or omp_token("openrouter")
        return _keys["or"]
    if prefix == "orca":
        if "orca" not in _keys:
            _keys["orca"] = orca_key()
        return _keys["orca"]
    if prefix == "uno":
        return os.environ.get("UNOROUTER_API_KEY") or None
    if prefix == "any":
        return os.environ.get("ANYROUTER_API_KEY") or None
    return None


def upstreams():
    ups = {
        "or": ("https://openrouter.ai/api/v1", dynamic_models("or", openrouter_models)),
        "kilo": ("https://ai-gateway.kilo.ai/api/v1", KILO_MODELS),
        "orca": ("https://api.orcarouter.ai/v1", ORCA_MODELS),
        "uno": ("https://api.unorouter.com/v1", dynamic_models("uno", uno_models)),
        "any": ("https://anyrouter.dev/api/v1", dynamic_models("any", anyrouter_models)),
        "r9": (os.environ.get("NINE_ROUTER_BASE", "http://127.0.0.1:20128/v1"), R9_MODELS),
    }
    if os.environ.get("ALLENSTEIN_NO_R9"):
        ups.pop("r9", None)
    return ups


def all_models():
    out = []
    for prefix, (_base, models) in upstreams().items():
        for m in models:
            out.append(f"{prefix}/{m}")
    return out
class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def _json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _authorized(self):
        if not INBOUND_KEY:
            return True
        return self.headers.get("Authorization", "") == "Bearer " + INBOUND_KEY

    def _err(self, code, msg, typ="error"):
        return self._json(code, {"error": {"message": msg, "type": typ}})

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/health":
            counts = {}
            for prefix, entry in upstreams().items():
                counts[prefix] = len(entry[1])
            total = sum(counts.values())
            return self._json(200, {"status": "ok", "upstreams": counts, "models": total})
        if path == "/v1/models":
            if not self._authorized():
                return self._err(401, "unauthorized", "auth")
            data = []
            for mid in all_models():
                data.append({"id": mid, "object": "model", "owned_by": "allensteinrouter", "created": 0})
            return self._json(200, {"object": "list", "data": data})
        return self._err(404, "not found", "not_found")
    def do_POST(self):
        path = self.path.split("?")[0]
        if path != "/v1/chat/completions":
            return self._err(404, "not found", "not_found")
        if not self._authorized():
            return self._err(401, "unauthorized", "auth")
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b"{}"
        try:
            body = json.loads(raw.decode("utf-8", "replace"))
        except Exception:
            return self._err(400, "invalid json", "invalid_request")
        model = body.get("model", "")
        prefix, sep, upstream_model = model.partition("/")
        ups = upstreams()
        if prefix not in ups or not upstream_model:
            return self._err(404, "unknown model: " + model, "not_found")
        base = ups[prefix][0]
        body["model"] = upstream_model
        headers = {"Content-Type": "application/json", "User-Agent": "allensteinrouter/1.0"}
        key = upstream_key(prefix)
        if key:
            headers["Authorization"] = "Bearer " + key
        data = json.dumps(body).encode()
        req = urllib.request.Request(base + "/chat/completions", data=data, headers=headers, method="POST")
        stream = bool(body.get("stream"))
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                log(prefix + "/" + upstream_model + " -> " + str(r.status) + " stream=" + str(stream))
                ctype = r.headers.get("Content-Type", "application/json")
                if stream:
                    self.send_response(r.status)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Transfer-Encoding", "chunked")
                    self.end_headers()
                    while True:
                        chunk = r.read(8192)
                        if not chunk:
                            break
                        self.wfile.write(format(len(chunk), "X").encode() + b"\r\n" + chunk + b"\r\n")
                    self.wfile.write(b"0\r\n\r\n")
                else:
                    payload = r.read(10_000_000)
                    self.send_response(r.status)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Content-Length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
        except urllib.error.HTTPError as e:
            payload = e.read(1_000_000)
            log(prefix + "/" + upstream_model + " -> HTTP " + str(e.code))
            ctype = "application/json"
            if e.headers is not None:
                ctype = e.headers.get("Content-Type", ctype)
            self.send_response(e.code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        except Exception as e:
            log(prefix + "/" + upstream_model + " failed: " + type(e).__name__)
            return self._err(502, "upstream error: " + type(e).__name__, "upstream_error")


def main():
    srv = ThreadingHTTPServer((HOST, PORT), Handler)
    srv.daemon_threads = True
    log("allensteinrouter listening http://" + HOST + ":" + str(PORT) + "/v1 models=" + str(len(all_models())))
    srv.serve_forever()


if __name__ == "__main__":
    main()