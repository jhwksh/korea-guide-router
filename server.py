"""화면과 라우터를 잇는 서버. OpenAI 키는 여기(.env 또는 환경 변수)에만 있고 화면으로 보내지 않는다.

실행: .venv/Scripts/python.exe server.py  ->  http://localhost:8010
"""
import json
import os
import re
import secrets
import threading
import time
from collections import defaultdict, deque
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from agent import ask

PER_MINUTE = 10                                          # 한 사람이 1분에 물을 수 있는 수
PER_DAY = int(os.getenv("DAILY_LIMIT", "300"))           # 하루 전체 질문 수 (비용 막기)
LABEL = {"CULTURE": "문화", "TOUR": "관광", "FOOD_SHOP": "먹기·쇼핑", "MOVE_LIFE": "이동·생활", "OUT": "범위 밖"}

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
lock = threading.Lock()
recent = defaultdict(deque)
today = {"day": date.today(), "n": 0}


COUNTS = Path(__file__).parent / "data" / "counts.json"   # 분야와 안내 글의 횟수만. 질문 문장과 사람 정보는 저장하지 않는다
counts = json.loads(COUNTS.read_text(encoding="utf-8")) if COUNTS.exists() else {"routes": {}, "guides": {}}
for name in ("countries", "days", "hours", "from"):              # 각각 {값: {"view": 화면 연 횟수, "ask": 질문 횟수}}
    counts.setdefault(name, {})
KST = timezone(timedelta(hours=9))


def save_counts() -> None:                               # lock을 잡은 채로 부른다
    tmp = COUNTS.with_suffix(".tmp")
    tmp.write_text(json.dumps(counts, ensure_ascii=False), encoding="utf-8")
    tmp.replace(COUNTS)


def add_when_where(request: Request, kind: str) -> None:
    """나라·날짜·시간대(한국 시간)별 합계만 센다. 접속 주소(IP)는 저장하지 않는다."""
    # 나라는 공개 서버(Cloudflare, Vercel)가 붙여 주는 두 글자 코드. 노트북에서는 없어서 '모름'이 된다.
    code = (request.headers.get("cf-ipcountry") or request.headers.get("x-vercel-ip-country") or "").upper()
    now = datetime.now(KST)
    keys = [("countries", code if re.fullmatch(r"[A-Z]{2}", code) and code != "XX" else "모름"), ("days", now.strftime("%Y-%m-%d")), ("hours", now.strftime("%H"))]
    if kind == "view":                                   # 어디서 보고 왔는지는 사이트 이름만. 주소의 나머지는 버린다
        try:
            host = (urlsplit(request.headers.get("referer", "")).hostname or "").removeprefix("www.")
        except ValueError:
            host = ""
        host = host if re.fullmatch(r"[a-z0-9.-]{3,60}", host) else "직접 들어옴"
        if host != (request.url.hostname or "").removeprefix("www."):
            keys.append(("from", host if host in counts["from"] or len(counts["from"]) < 200 else "그 밖"))
    try:
        with lock:
            for name, key in keys:
                counts[name].setdefault(key, {"view": 0, "ask": 0})[kind] += 1
            save_counts()
    except OSError as e:                                 # 세기에 실패해도 화면과 답은 보낸다
        print("횟수 저장 실패:", type(e).__name__)


def add_count(s: dict) -> None:
    if s["handoff"]:                                     # 비자·응급 같은 질문은 세지 않는다
        return
    with lock:
        r = s["decision"].route
        counts["routes"][r] = counts["routes"].get(r, 0) + 1
        for g in s["sources"]:
            n = counts["guides"].get(g["url"], {"n": 0})["n"]
            counts["guides"][g["url"]] = {"title": g["title"], "n": n + 1}
        save_counts()


# 막대 모양은 가상카페의 /stats 화면에서 가져왔다. 이름 없는 합계만 보여 준다.
STATS_HTML = """<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>많이 찾는 것</title>
<style>body{{font:16px/1.6 system-ui,sans-serif;max-width:640px;margin:32px auto;padding:0 16px;color:#1f2937}}ul{{list-style:none;padding:0}}
ul li{{display:grid;grid-template-columns:11rem 1fr 8rem;gap:12px;align-items:center;margin:6px 0}}i{{display:block;height:16px;border-radius:4px;background:#e5e7eb}}i i{{background:#f59e0b}}ul b{{text-align:right}}</style>
<h1>📊 많이 찾는 것</h1><p>답한 질문 {total}개 · 나만 보는 화면</p><h2>어느 나라에서</h2><ul>{countries}</ul><h2>어디서 보고 왔는지</h2><ul>{sites}</ul><h2>날짜별 (한국 시간)</h2><ul>{days}</ul><h2>시간대별 (한국 시간)</h2><ul>{hours}</ul><h2>무엇을 묻는지</h2><ul>{bars}</ul><h2>많이 쓰인 안내 글</h2><ol>{rows}</ol></html>"""


class Q(BaseModel):
    question: str = Field(min_length=1, max_length=300)


def check_limit(ip: str) -> None:
    now = time.time()
    with lock:
        if today["day"] != date.today():
            today.update(day=date.today(), n=0)
            recent.clear()
        mine = recent[ip]
        while mine and now - mine[0] > 60:
            mine.popleft()
        if len(mine) >= PER_MINUTE:
            raise HTTPException(429, "Too many questions. Please wait a minute.")
        if today["n"] >= PER_DAY:
            raise HTTPException(429, "Today's question limit is reached. Please come back tomorrow.")
        mine.append(now)
        today["n"] += 1


@app.post("/api/ask")
def api_ask(q: Q, request: Request):
    question = q.question.strip()
    if not question:
        raise HTTPException(422, "Please type a question.")
    check_limit(request.client.host if request.client else "?")
    add_when_where(request, "ask")
    try:
        s = ask(question)
    except Exception as e:                               # 자세한 오류는 화면에 보내지 않는다
        print("답하기 실패:", type(e).__name__)
        raise HTTPException(503, "Sorry, I couldn't answer just now. Please try again.")
    try:
        add_count(s)
    except OSError as e:                                 # 세기에 실패해도 답은 보낸다
        print("횟수 저장 실패:", type(e).__name__)
    d = s["decision"]
    return {"route": d.route, "route_label": LABEL[d.route], "confidence": round(d.confidence, 2), "reason": d.reason,
            **{k: s[k] for k in ("handoff", "answer", "korean", "romanization", "sources", "from_blog",
                                 "check_official", "buttons")}}


@app.get("/stats", response_class=HTMLResponse)
def stats(cred: HTTPBasicCredentials = Depends(HTTPBasic())):
    """주인만 보는 화면. .env의 STATS_PASSWORD를 넣어야 열리고, 정해 두지 않으면 아무도 못 연다."""
    want = os.getenv("STATS_PASSWORD", "")
    if not want or not secrets.compare_digest(cred.password.encode(), want.encode()):
        raise HTTPException(401, "비밀번호가 필요해요.", headers={"WWW-Authenticate": "Basic"})
    with lock:
        routes = sorted(counts["routes"].items(), key=lambda x: -x[1])
        guides = sorted(counts["guides"].items(), key=lambda x: -x[1]["n"])[:20]
    top = routes[0][1] if routes else 1
    bars = "".join(f'<li><span>{LABEL[r]}</span><i><i style="width:{n / top * 100:.0f}%"></i></i><b>{n}</b></li>' for r, n in routes)
    rows = "".join(f'<li><a href="{escape(u)}">{escape(g["title"])}</a> <b>{g["n"]}</b></li>' for u, g in guides)
    def table(name: str, by_count: bool, label=str) -> str:
        with lock:
            rows = [(k, dict(v)) for k, v in counts[name].items()]
        rows.sort(key=(lambda x: -x[1]["view"] - x[1]["ask"]) if by_count else (lambda x: x[0]))
        most = max([v["view"] for _, v in rows] + [1])
        return "".join(f'<li><span>{escape(label(k))}</span><i><i style="width:{v["view"] / most * 100:.0f}%"></i></i><b>봄 {v["view"]}{"" if name == "from" else f" · 질문 {v['ask']}"}</b></li>'
                       for k, v in (rows if name != "days" else rows[-30:])) or "<li>아직 없어요.</li>"

    return HTMLResponse(STATS_HTML.format(sites=table("from", True), countries=table("countries", True), days=table("days", False), hours=table("hours", False, lambda h: f"{int(h)}시"),
                        total=sum(n for _, n in routes), bars=bars or "<li>아직 질문이 없어요.</li>", rows=rows),
                        headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex"})


@app.get("/")
def home(request: Request):
    add_when_where(request, "view")
    return FileResponse(Path(__file__).parent / "web" / "dist" / "index.html", headers={"Cache-Control": "no-cache"})


app.mount("/", StaticFiles(directory=Path(__file__).parent / "web" / "dist", html=True))

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8010, log_level="warning")
