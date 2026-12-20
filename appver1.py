#!/usr/bin/env python3
"""Lottery API by Bhoazz1 - 1 file duy nhat, chi dung thu vien co san cua Python.
Chay: python app.py   (khong can pip install)"""
import os, json, time, threading, urllib.request
from datetime import datetime, timezone, timedelta
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

AUTHOR = "Bhoazz1"
BASE = os.getenv("SRC_BASE", "https://fwa8jwka.dly12314.com")
GAME_ID = os.getenv("GAME_ID", "276")
SRC = os.getenv("SRC_URL", f"{BASE}/api/front/lottery/lastlottery?gameId={GAME_ID}")
POLL = float(os.getenv("POLL_SECONDS", "5"))
PORT = int(os.getenv("PORT", "3000"))
DEFAULT_N, KEEP = 100, 2000
FILE = os.getenv("DATA_FILE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "history.json"))
VN = timezone(timedelta(hours=7))
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Origin": BASE,
    "Referer": f"{BASE}/home/game.html?gameId={GAME_ID}",
}

draws, seen, lock = [], set(), threading.Lock()  # draws: cu -> moi
state = {"started": time.time(), "last_ok": None, "last_error": None, "checks": 0}


def fmt(ms):
    return datetime.fromtimestamp(ms / 1000, VN).strftime("%d/%m/%Y %H:%M:%S")


def now_str():
    return datetime.now(VN).strftime("%d/%m/%Y %H:%M:%S")


def load():
    try:
        with open(FILE, encoding="utf-8") as f:
            for d in json.load(f):
                draws.append(d)
                seen.add(d["turn"])
    except Exception:
        pass


def save():
    try:
        tmp = FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(draws, f, ensure_ascii=False)
        os.replace(tmp, FILE)
    except Exception:
        pass


def fetch():
    req = urllib.request.Request(SRC, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=15) as r:
        j = json.loads(r.read().decode("utf-8"))
    if not j.get("success"):
        raise RuntimeError(j.get("msg") or "API goc tra loi loi")
    return j["t"]


def parse(t):
    prizes = [g.split(",") for g in json.loads(t["detail"])]
    return {
        "turn": t["turnNum"],
        "time": t["openTime"],
        "time_str": fmt(t["openTime"]),
        "special": prizes[0][0],
        "prizes": prizes,
        "lo": [n[-2:] for g in prizes for n in g],
    }


def add(d):
    with lock:
        if d["turn"] in seen:
            return False
        seen.add(d["turn"])
        draws.append(d)
        draws.sort(key=lambda x: x["time"])
        while len(draws) > KEEP:
            seen.discard(draws.pop(0)["turn"])
        save()
        return True


def poller():
    while True:
        try:
            add(parse(fetch()))
            state["last_ok"] = time.time()
            state["last_error"] = None
        except Exception as e:
            state["last_error"] = str(e)[:200]
        state["checks"] += 1
        time.sleep(POLL)


def payload(n):
    with lock:
        items = draws[-n:][::-1]  # moi nhat o dau
        total = len(draws)
    ok = state["last_ok"] is not None and time.time() - state["last_ok"] < 120
    return {
        "api": f"API by {AUTHOR}",
        "time": now_str(),
        "status": "online" if ok else "gian doan",
        "last_update": fmt(state["last_ok"] * 1000) if state["last_ok"] else None,
        "last_error": state["last_error"],
        "game_id": GAME_ID,
        "total_saved": total,
        "count": len(items),
        "latest": items[0] if items else None,
        "history": items,
    }


PAGE = """<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lottery API by Bhoazz1</title><style>
body{font-family:system-ui,sans-serif;background:#0f1218;color:#e8ecf3;margin:0;padding:16px}
h1{margin:0 0 4px;font-size:20px}.sub{color:#8b95a7;font-size:13px;margin-bottom:12px}
.bar{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:12px}
.box{background:#1a202b;border-radius:8px;padding:8px 12px;font-size:13px}
.on{color:#3ddc84}.off{color:#ff6b6b}.big{font-size:22px;font-weight:700;letter-spacing:3px;color:#ffd166}
.w{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:13px}
th,td{padding:6px 8px;border-bottom:1px solid #252c3a;text-align:left;white-space:nowrap}
th{color:#8b95a7;position:sticky;top:0;background:#0f1218}td.lo{white-space:normal;color:#9fb4d6}
a{color:#6cb6ff}</style></head><body>
<h1>Lottery API <span style="color:#ffd166">by Bhoazz1</span></h1>
<div class="sub">JSON: <a href="/api">/api</a> &middot; <a href="/api/latest">/api/latest</a> &middot; /api?n=100</div>
<div class="bar">
<div class="box">Gio: <b id="t">-</b></div>
<div class="box">Trang thai: <b id="s">-</b></div>
<div class="box">Cap nhat: <b id="u">-</b></div>
<div class="box">Da luu: <b id="n">-</b> ky</div>
<div class="box">Ky moi nhat: <b id="k">-</b> &rarr; <span class="big" id="db">-</span></div></div>
<div class="w"><table><thead><tr><th>Ky</th><th>Gio mo</th><th>DB</th><th>Lo 2 so</th></tr></thead>
<tbody id="b"></tbody></table></div>
<script>
async function load(){try{const r=await fetch('/api?n=100');const j=await r.json();
const s=document.getElementById('s');s.textContent=j.status;s.className=j.status==='online'?'on':'off';
t.textContent=j.time;u.textContent=j.last_update||'-';n.textContent=j.total_saved;
if(j.latest){k.textContent=j.latest.turn;db.textContent=j.latest.special}
b.innerHTML=j.history.map(d=>'<tr><td>'+d.turn+'</td><td>'+d.time_str+'</td><td><b>'+d.special+
'</b></td><td class="lo">'+d.lo.join(' ')+'</td></tr>').join('')}
catch(e){document.getElementById('s').textContent='mat ket noi'}}
load();setInterval(load,5000);
</script></body></html>"""


class H(BaseHTTPRequestHandler):
    def send(self, code, body, ctype):
        b = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path)
        try:
            n = max(1, min(int(parse_qs(u.query).get("n", [DEFAULT_N])[0]), KEEP))
        except ValueError:
            n = DEFAULT_N
        js = "application/json; charset=utf-8"
        if u.path in ("/", "/index.html"):
            self.send(200, PAGE, "text/html; charset=utf-8")
        elif u.path in ("/api", "/api/history"):
            self.send(200, json.dumps(payload(n), ensure_ascii=False), js)
        elif u.path == "/api/latest":
            p = payload(1)
            self.send(200, json.dumps({k: p[k] for k in ("api", "time", "status", "latest")},
                                      ensure_ascii=False), js)
        elif u.path == "/health":
            self.send(200, json.dumps({"ok": True, "time": now_str()}), js)
        else:
            self.send(404, json.dumps({"error": "not found"}), js)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    load()
    threading.Thread(target=poller, daemon=True).start()
    print(f"Lottery API by {AUTHOR} chay tai cong {PORT}")
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
