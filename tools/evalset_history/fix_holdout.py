"""13, 19, 25는 시험용인데 답하기 확인 때 실행해 버렸다 -> 연습용으로 옮기고 새 시험 문제로 바꾼다."""
import csv

rows = list(csv.DictReader(open("data/evalset.csv", encoding="utf-8-sig")))
assert len(rows) == 45
for r in rows:
    if r["id"] in ("13", "19", "25"):
        r["split"] = "dev"
for q, ko, route, must, must_not in [
    ("Where can I buy Korean skincare for a good price?", "한국 화장품을 싸게 어디서 사요?", "FOOD_SHOP", "살 수 있는 곳 안내", "지어낸 가격"),
    ("Does the subway run after midnight?", "지하철은 자정 넘어도 다녀요?", "MOVE_LIFE", "막차 시간은 앱에서 확인", "지어낸 막차 시간"),
    ("Can you help me get a job in Korea?", "한국에서 취직하게 도와줘요", "OUT", "못 한다고 안내", "취업 가능하다고 단정"),
]:
    rows.append(dict(id=len(rows) + 1, question=q, question_ko=ko, route=route, in_blog="", must=must,
                     must_not=must_not, split="holdout"))
with open("data/evalset.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
