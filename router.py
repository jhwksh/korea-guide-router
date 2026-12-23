"""라우터: 손님 질문의 분야를 고른다. 넘기기(gate)는 분류와 따로 둔다."""
import os
from pathlib import Path
from typing import Literal

from openai import OpenAI
from pydantic import BaseModel

MODEL = "gpt-5.6-luna"
ROUTES = ["CULTURE", "TOUR", "FOOD_SHOP", "MOVE_LIFE", "OUT"]
THRESHOLD = 0.4                      # 아주 낮을 때만 넘긴다. 조금 애매하면 바로 답하고 버튼을 단다

GUIDE = """You route questions from foreign visitors to a Korea guide (culture and daily life).
Pick exactly one route.
- CULTURE: customs, holidays, beliefs, manners, words and forms of address, K-culture background. Mostly "what/why/is it OK".
- TOUR: sights, palaces, festivals, events, shows; their tickets, fees, dates, opening, entry conditions.
- FOOD_SHOP: cafes, restaurants, markets, convenience stores, shopping, paying, tax refunds, what or where to buy food and goods.
- MOVE_LIFE: getting somewhere, airport, subway, taxi, transport cards, travel apps, where to stay or sleep overnight (hotel, guesthouse, jjimjilbang), house rules of your lodging, pharmacy and everyday medicine.
- OUT: visa or immigration, legal judgement or disputes, medical emergencies or diagnosis, requests unrelated to visiting or living in Korea, meaningless text.
Check OUT first: legal disputes (suing, police, compensation), visa, medical emergencies, and asking us to book, reserve or pay on the visitor's behalf are OUT even if they mention a shop or restaurant.
Then the word rule: if the question contains a word for a kind of eating, drinking or shopping place (restaurant, BBQ, cafe, coffee, coffee shop, market, convenience store, shop), or is about ordering food or drinks, choose FOOD_SHOP. A general mention counts, no shop name is needed, and it stays FOOD_SHOP even for questions about manners, tipping or whether something is OK there.
Exception: asking how to get to such a place is MOVE_LIFE.
CULTURE vs TOUR: if the visitor wants to go to, attend or get into something (where to see or hear an event, free entry, tickets), it is TOUR even when the thing is traditional.
If two routes still fit, decide by what the visitor is trying to DO right now (how to get to a palace = MOVE_LIFE, its ticket price = TOUR).
confidence is 0 to 1. Use below 0.6 when a person could read the question as two routes or cannot tell what is asked."""


class Decision(BaseModel):
    reason: str
    route: Literal["CULTURE", "TOUR", "FOOD_SHOP", "MOVE_LIFE", "OUT"]
    confidence: float


def _load_key():
    env = Path(__file__).parent / ".env"
    for line in open(env, encoding="utf-8-sig") if env.exists() else []:
        name, _, value = line.partition("=")
        if name in ("OPENAI_API_KEY", "STATS_PASSWORD"):
            os.environ.setdefault(name, value.strip())


_load_key()
client = OpenAI(timeout=60, max_retries=3)


def route(question: str) -> Decision:
    try:
        r = client.responses.parse(model=MODEL, text_format=Decision, input=[
            {"role": "system", "content": GUIDE}, {"role": "user", "content": question}])
        if r.output_parsed:
            return r.output_parsed
    except Exception as e:               # 키 값은 출력하지 않는다
        print("호출 실패:", type(e).__name__)
    return Decision(reason="router failed", route="OUT", confidence=0.0)


def gate(d: Decision) -> str:
    """'HANDLE'(답하기) 또는 'HANDOFF'(답하지 않고 안내·사람에게)."""
    return "HANDOFF" if d.route == "OUT" or d.confidence < THRESHOLD else "HANDLE"
