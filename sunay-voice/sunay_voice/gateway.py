"""A tiny Ollama-compatible front for llama.cpp's llama-server.

The plan wants one local inference engine that apps reach through either the OpenAI API
(llama-server already speaks it on :8080/v1) or the Ollama API (this file, on :11434).
So apps built for Ollama, such as Nabsun or editor plugins, work unchanged.

Prototype scope: /api/version, /api/tags, /api/show, /api/chat, /api/generate.
Streaming requests get the whole answer in one chunk followed by the "done" chunk.
Listens on 127.0.0.1 only.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

VERSION = "0.1.0-sunay"


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def to_openai_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for m in messages:
        msg = {"role": m.get("role", "user"), "content": m.get("content", "")}
        if m.get("tool_calls"):
            msg["tool_calls"] = [
                {"id": f"call_{i}", "type": "function",
                 "function": {"name": c["function"]["name"],
                              "arguments": json.dumps(c["function"].get("arguments", {}))}}
                for i, c in enumerate(m["tool_calls"])]
        out.append(msg)
    return out


def options_to_openai(options: dict[str, Any] | None) -> dict[str, Any]:
    options = options or {}
    mapping = {"temperature": "temperature", "top_p": "top_p", "top_k": "top_k", "seed": "seed",
               "num_predict": "max_tokens", "stop": "stop", "presence_penalty": "presence_penalty"}
    return {dst: options[src] for src, dst in mapping.items() if src in options}


def from_openai_message(message: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {"role": "assistant", "content": message.get("content") or ""}
    calls = []
    for c in message.get("tool_calls") or []:
        args = c["function"].get("arguments", "{}")
        try:
            args = json.loads(args) if isinstance(args, str) else args
        except json.JSONDecodeError:
            args = {}
        calls.append({"function": {"name": c["function"]["name"], "arguments": args}})
    if calls:
        out["tool_calls"] = calls
    return out


class Gateway:
    def __init__(self, upstream: str = "http://127.0.0.1:8080/v1"):
        self.upstream = upstream.rstrip("/")

    def _call(self, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.upstream + path, data=data,
                                     method="POST" if data else "GET",
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as resp:
            return json.loads(resp.read())

    def models(self) -> list[str]:
        try:
            return [m["id"] for m in self._call("/models").get("data", [])]
        except (urllib.error.URLError, KeyError):
            return []

    def chat(self, req: dict[str, Any]) -> dict[str, Any]:
        body = {"model": req.get("model", "local"), "messages": to_openai_messages(req.get("messages", [])),
                **options_to_openai(req.get("options"))}
        if req.get("tools"):
            body["tools"] = req["tools"]
        if req.get("format") == "json":
            body["response_format"] = {"type": "json_object"}
        if req.get("think") is False:
            body["chat_template_kwargs"] = {"enable_thinking": False}
        started = time.monotonic_ns()
        data = self._call("/chat/completions", body)
        usage = data.get("usage", {})
        return {"model": req.get("model", "local"), "created_at": _now(),
                "message": from_openai_message(data["choices"][0]["message"]),
                "done": True, "done_reason": data["choices"][0].get("finish_reason", "stop"),
                "total_duration": time.monotonic_ns() - started,
                "prompt_eval_count": usage.get("prompt_tokens", 0),
                "eval_count": usage.get("completion_tokens", 0)}

    def generate(self, req: dict[str, Any]) -> dict[str, Any]:
        messages = ([{"role": "system", "content": req["system"]}] if req.get("system") else []) + \
                   [{"role": "user", "content": req.get("prompt", "")}]
        res = self.chat({**req, "messages": messages})
        return {"model": res["model"], "created_at": res["created_at"],
                "response": res["message"]["content"], "done": True, "done_reason": res["done_reason"],
                "total_duration": res["total_duration"], "eval_count": res["eval_count"]}


def make_handler(gw: Gateway):
    class Handler(BaseHTTPRequestHandler):
        server_version = "sunay-gateway"

        def log_message(self, *args):  # keep the journal quiet
            pass

        def _json(self, code: int, obj: Any, stream: bool = False):
            payload = (json.dumps(obj) + "\n").encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/x-ndjson" if stream else "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def _body(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", 0))
            return json.loads(self.rfile.read(length) or b"{}")

        def do_HEAD(self):
            self.send_response(200)
            self.end_headers()

        def do_GET(self):
            if self.path == "/":
                payload = b"Ollama is running"
                self.send_response(200)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
            elif self.path == "/api/version":
                self._json(200, {"version": VERSION})
            elif self.path == "/api/tags":
                self._json(200, {"models": [{"name": m, "model": m, "modified_at": _now(), "size": 0,
                                             "details": {"format": "gguf"}} for m in gw.models()]})
            else:
                self._json(404, {"error": "not found"})

        def do_POST(self):
            try:
                req = self._body()
                if self.path == "/api/chat":
                    res = gw.chat(req)
                elif self.path == "/api/generate":
                    res = gw.generate(req)
                elif self.path == "/api/show":
                    res = {"details": {"format": "gguf"}, "model_info": {}, "capabilities": ["completion", "tools"]}
                    return self._json(200, res)
                else:
                    return self._json(404, {"error": "not supported in this prototype"})
            except urllib.error.URLError as exc:
                return self._json(502, {"error": f"local model not reachable: {exc}"})
            except (json.JSONDecodeError, KeyError, IndexError) as exc:
                return self._json(400, {"error": f"bad request: {exc}"})
            # Ollama streams by default; we answer in one chunk, which clients accept.
            self._json(200, res, stream=req.get("stream", True))

    return Handler


def serve(host: str = "127.0.0.1", port: int = 11434, upstream: str = "http://127.0.0.1:8080/v1") -> None:
    httpd = ThreadingHTTPServer((host, port), make_handler(Gateway(upstream)))
    print(f"Ollama-compatible API on http://{host}:{port} -> {upstream}")
    httpd.serve_forever()
