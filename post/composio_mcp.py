"""Tiny Composio Connect MCP client (JSON-RPC over HTTP) for a ck_ consumer key.
call_tool(slug, args) runs one Composio tool through COMPOSIO_MULTI_EXECUTE_TOOL, exactly like the chat connector."""
import json, os, urllib.request, urllib.error
from pathlib import Path

URL = "https://connect.composio.dev/mcp"


def _key():
    k = os.environ.get("COMPOSIO_API_KEY")
    if not k:
        env = Path(__file__).resolve().parent.parent / ".env"
        if env.exists():
            k = next((l.split("=", 1)[1].strip() for l in env.read_text(encoding="utf-8").splitlines() if l.startswith("COMPOSIO_API_KEY=")), None)
    if not k: raise SystemExit("COMPOSIO_API_KEY missing")
    return k


class MCP:
    def __init__(self):
        self.h = {"x-consumer-api-key": _key(), "Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        self.n = 0
        r, hdr = self._post({"jsonrpc": "2.0", "id": self._id(), "method": "initialize",
                             "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "history-unboxed-poster", "version": "1"}}})
        sid = hdr.get("Mcp-Session-Id") or hdr.get("mcp-session-id")
        if sid: self.h["Mcp-Session-Id"] = sid
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def _id(self):
        self.n += 1; return self.n

    def _post(self, body):
        req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers=self.h, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                raw, hdr = r.read().decode("utf-8", "ignore"), dict(r.headers)
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"MCP {e.code}: {e.read().decode(errors='ignore')[:400]}")
        if not raw.strip(): return None, hdr
        if raw.lstrip().startswith("{"): return json.loads(raw), hdr
        msgs = [json.loads(l[5:]) for l in raw.splitlines() if l.startswith("data:") and l[5:].strip()]   # SSE stream
        return (msgs[-1] if msgs else None), hdr

    def tool(self, name, args):
        r, _ = self._post({"jsonrpc": "2.0", "id": self._id(), "method": "tools/call", "params": {"name": name, "arguments": args}})
        if r is None: raise RuntimeError("empty MCP reply")
        if "error" in r: raise RuntimeError(f"MCP error: {r['error']}")
        txt = "".join(c.get("text", "") for c in r["result"].get("content", []))
        try: return json.loads(txt)
        except Exception: return {"text": txt}

    def list_tools(self):
        r, _ = self._post({"jsonrpc": "2.0", "id": self._id(), "method": "tools/list", "params": {}})
        return [t["name"] for t in r["result"]["tools"]]


if __name__ == "__main__":
    m = MCP(); print("auth ok, meta-tools:", m.list_tools())
