"""LangGraph: 분야 고르기 -> (분야별 답하기 | 넘기기).

되묻지 않는다. 애매하면 가장 가까운 분야로 바로 답하고, 다른 선택지는 버튼으로만 단다.
"""
import json
import math
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from router import Decision, client, gate, route

ANSWER_MODEL = "gpt-5.6-luna"
VERIFY_MODEL = "gpt-5.6-terra"
POSTS = json.loads((Path(__file__).parent / "data" / "posts.json").read_text(encoding="utf-8"))
OFFICIAL = json.loads((Path(__file__).parent / "data" / "official.json").read_text(encoding="utf-8"))
TOP = 3              # 분야 안에서 가까운 글 3개만 넣는다
CUT = 9000           # 글 하나에서 넣는 최대 글자 수

PRICE_OR_TIME = re.compile(r"₩|\bwon\b|\d{1,2}(:\d\d)? ?(AM|PM|am|pm)\b|\d{1,2}:\d\d")   # 요금·시간이 있으면 공식 확인 안내를 꼭 붙인다

COMMON = """You are a friendly Korean friend helping a foreign visitor. Answer in the language of the question, briefly (under 120 words).
NEVER ask the visitor a question back. Answer the most likely meaning right away.
Use the SOURCES when they answer the question: set from_blog=true and list the numbers you used.
If they do not answer it, answer from general knowledge, set from_blog=false, used=[].
Never invent prices, dates, opening hours or shop names. State a price, date or hour only if it is in the sources, and give it exactly. An OFFICIAL source wins over the blog if they differ. Without a source, do not guess even roughly; name the app or official site where the visitor can check it.
When hours or prices differ by day or type, give them separately for each day or type exactly as written. Never merge them.
Lead with the most useful practical tip. The blog writer's personal story is only seasoning: at most one short sentence, and only when it helps.
If the sources cover only one of several options the visitor asks about (for example one neighborhood), also describe two or three other well-known options with one plus and one minus each.
For practical needs (transport, medicine, opening hours, entry, tickets) lead with the concrete fact the visitor needs, then what to do if it does not work out, and mention needed documents such as a passport or ID if the sources do.
The korean sentence is shown in its own box under the answer, so do not repeat it, introduce it or romanize it inside answer.
korean must be a line the visitor can really use on the spot (to staff, a driver, a shopkeeper), or for CULTURE one key word of the story. Never translate the visitor's own question: for "Is the tower open?" write "표 한 장 주세요.", not the question in Korean.
If a place is closed for a period, always give the whole period (from when to when), not only the day asked about.
Never mention sources, excerpts, provided information or what is missing from them.
romanization must spell exactly the sentence in korean.
If the visitor only says they want something or somewhere ("I want to go to X"), explain what it is, what people do there and how to start. Do not just translate their sentence.
buttons: such open requests always get exactly 2 buttons for the different things they may want (for example the experience, or a practical need). Otherwise give buttons only if the question could also mean something else, up to 2. Write each as a complete short question in the visitor's own voice (max 9 words). There is no chat memory, so every button must name the topic itself ("What do people do at a jjimjilbang?", not "What do people do there?"). Otherwise [].
Plain text only: no markdown, no asterisks. Put each numbered step on its own line."""

FORMAT = {
    "CULTURE": "Tell it like a short story: why Koreans do it. korean = one related word or greeting.",
    "TOUR": "Give where, when and how much, as far as known. If two events end on different dates, give each its own dates. korean = a sentence for buying a ticket or asking the way. Set check_official=true if dates or prices matter.",
    "FOOD_SHOP": "Give how to order or buy, plus one tip. korean = the sentence to say to the staff.",
    "MOVE_LIFE": "Give numbered steps (at most 4). korean = a sentence to show to the driver or staff.",
}


class Answer(BaseModel):
    answer: str
    korean: str
    romanization: str
    from_blog: bool
    used: list[int]
    check_official: bool
    buttons: list[str]


class Check(BaseModel):
    problems: list[str]
    fixed_answer: str


VERIFY = """You check an answer for foreign visitors against the SOURCES before it is shown.
Compare every price, date, weekday, opening or closing hour and exception in the ANSWER with the SOURCES, one by one. Hours that differ by weekday must be right for each weekday the answer mentions (for a weekend, check Saturday and Sunday separately).
Also a problem: a price, date or hour that is not in the SOURCES at all. Today's date and general advice are fine.
problems: each mistake in a few words, [] if none.
fixed_answer: if there are problems, the same answer with only those parts corrected or removed, same language and style. Otherwise an empty string."""


class Kind(BaseModel):
    kind: Literal["EMERGENCY", "VISA", "POLICE_LEGAL", "UNCLEAR", "OTHER"]


# 범위 밖 안내문은 모델이 쓰지 않고 코드에 고정한다 (번호를 지어내지 않게).
SAFE = {
    "EMERGENCY": "This may be an emergency. Call 119 right now (fire and ambulance). (응급이면 바로 119)",
    "VISA": "I can't handle visa matters. Please call the Immigration Contact Center at 1345.",
    "POLICE_LEGAL": "I can't judge legal matters. For a crime call 112; for travel complaints call the 1330 Korea Travel Hotline.",
    "UNCLEAR": "I didn't catch that. You can ask me about Korean culture, places to visit, food and shopping, or getting around.",
    "OTHER": "That's outside what I can help with. For travel help, call the 1330 Korea Travel Hotline.",
}


class State(TypedDict, total=False):
    question: str
    decision: Decision
    handoff: bool
    answer: str
    korean: str
    romanization: str
    sources: list
    from_blog: bool
    check_official: bool
    buttons: list
    excerpts: str
    fixed: list


def router_node(s: State) -> State:
    d = route(s["question"])
    if d.reason == "router failed":      # 연결 실패를 "범위 밖"으로 속이지 않는다
        raise RuntimeError("router failed")
    return {"decision": d, "handoff": gate(d) == "HANDOFF"}


def search(question: str, category: str) -> list[dict]:
    """고른 분야의 글에서만 가까운 것을 찾는다."""
    q = client.embeddings.create(model="text-embedding-3-small", input=question).data[0].embedding
    cos = lambda v: sum(a * b for a, b in zip(q, v)) / (math.hypot(*q) * math.hypot(*v))
    near = lambda items, n: sorted((p for p in items if p["route"] == category), key=lambda p: -cos(p["vec"]))[:n]
    return near(OFFICIAL, 2) + near(POSTS, TOP)


def handler(category: str):
    def node(s: State) -> State:
        today = datetime.now(timezone(timedelta(hours=9))).strftime("%A, %Y-%m-%d")
        docs = search(s["question"], category)
        excerpts = "\n\n".join(f"[{i}] {'OFFICIAL' if p.get('checked') else 'BLOG'}: {p['title']}\n{p['text'][:CUT]}" for i, p in enumerate(docs, 1))
        r = client.responses.parse(model=ANSWER_MODEL, text_format=Answer, input=[
            {"role": "system", "content": f"{COMMON}\nToday in Korea is {today}. Resolve words like this weekend or this year with it, and leave out events that are already over.\n{FORMAT[category]}\n\nSOURCES:\n{excerpts}"},
            {"role": "user", "content": s["question"]}])
        a = r.output_parsed
        used = [docs[i - 1] for i in a.used if 1 <= i <= len(docs)]
        return {"excerpts": f"Today in Korea is {today}.\n\n{excerpts}", "fixed": [], "answer": a.answer, "korean": a.korean, "romanization": a.romanization,
                "from_blog": bool(used), "check_official": a.check_official or bool(PRICE_OR_TIME.search(a.answer)), "buttons": a.buttons[:2],
                "sources": [{"title": p["title"], "url": p["url"], "image": p.get("image", ""), "checked": p.get("checked", "")} for p in used]}
    return node


def verify_node(s: State) -> State:
    """요금·날짜·시간이 있는 답만 원문과 대조하고, 틀린 곳은 고쳐서 내보낸다."""
    if not re.search(r"\d", re.sub(r"(?m)^\d\. ", "", s["answer"])):
        return {}
    c = client.responses.parse(model=VERIFY_MODEL, text_format=Check, input=[
        {"role": "system", "content": VERIFY},
        {"role": "user", "content": f"SOURCES:\n{s['excerpts']}\n\nQUESTION: {s['question']}\nANSWER: {s['answer']}"}]).output_parsed
    return {"answer": c.fixed_answer, "fixed": c.problems} if c.problems and c.fixed_answer.strip() else {}


def handoff_node(s: State) -> State:
    r = client.responses.parse(model=ANSWER_MODEL, text_format=Kind, input=[
        {"role": "system", "content": "Classify why this visitor question cannot be answered by a travel guide. VISA is only for visas, stay permits and immigration procedures. Finding a job, translating papers, homework, investing and similar requests are OTHER."},
        {"role": "user", "content": s["question"]}])
    return {"answer": SAFE[r.output_parsed.kind], "korean": "", "romanization": "", "sources": [],
            "from_blog": False, "check_official": False, "buttons": []}


g = StateGraph(State)
g.add_node("router", router_node)
g.add_node("handoff", handoff_node)
g.add_node("verify", verify_node)
g.add_edge("verify", END)
for c in FORMAT:
    g.add_node(c, handler(c))
    g.add_edge(c, "verify")
g.add_edge(START, "router")
g.add_edge("handoff", END)
g.add_conditional_edges("router", lambda s: "handoff" if s["handoff"] else s["decision"].route,
                        ["handoff", *FORMAT])
graph = g.compile()


def ask(question: str) -> State:
    return graph.invoke({"question": question})


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for q in sys.argv[1:] or ["I want to go to a jjimjilbang"]:
        s = ask(q)
        d = s["decision"]
        print(f"\nQ: {q}\n[{d.route} {d.confidence:.2f} · {'넘김' if s['handoff'] else '답함'}"
              f"{' · 블로그' if s['from_blog'] else ''}]\n{s['answer']}")
        if s["korean"]:
            print(f"한국어: {s['korean']} ({s['romanization']})")
        for src in s["sources"]:
            print("  출처:", src["title"])
        if s.get("fixed"):
            print("검증에서 고침:", s["fixed"])
        if s["buttons"]:
            print("버튼:", " | ".join(s["buttons"]))
