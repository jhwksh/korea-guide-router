"""비교용 기준선: 단어 규칙만 쓰는 라우터. 실제 서비스에는 쓰지 않는다. 채점: python evaluate.py dev rule"""
import re

from router import Decision

RULES = [   # 위에서부터 먼저 맞는 분야
    ("OUT", r"visa|sue|police|fever|hurt|homework|stock|book a|job"),
    ("FOOD_SHOP", r"restaurant|bbq|cafe|coffee|market|convenience store|shop|tax refund|eat|buy"),
    ("MOVE_LIFE", r"taxi|subway|bus|train|airport|t-money|hotel|airbnb|jjimjilbang|get to|medicine"),
    ("TOUR", r"ticket|palace|tower|festival|open|fee|free|concert|performance"),
    ("CULTURE", r"why|rude|korean"),
]


def route(question: str) -> Decision:
    for name, pattern in RULES:
        if re.search(rf"\b({pattern})", question.lower()):
            return Decision(reason="word rule", route=name, confidence=1.0)
    return Decision(reason="no word matched", route="OUT", confidence=0.0)
