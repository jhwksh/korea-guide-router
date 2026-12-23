"""채점: python evaluate.py [dev|holdout1|holdout2] [rule]  (기본은 dev, rule을 붙이면 비교용 단어 규칙 라우터)"""
import csv
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from router import ROUTES, gate, route

sys.stdout.reconfigure(encoding="utf-8")
if "rule" in sys.argv:
    from router_rule import route
split = sys.argv[1] if len(sys.argv) > 1 else "dev"
rows = [r for r in csv.DictReader(open("data/evalset.csv", encoding="utf-8-sig")) if r["split"] == split]
with ThreadPoolExecutor(8) as ex:
    out = list(ex.map(route, [r["question"] for r in rows]))
y, p = [r["route"] for r in rows], [d.route for d in out]

f1 = []
for c in ROUTES:
    tp = sum(a == c and b == c for a, b in zip(y, p))
    n = y.count(c) + p.count(c)
    f1.append(2 * tp / n if n else 0.0)
print(f"[{split}] {len(rows)}건 · 정확도 {sum(a == b for a, b in zip(y, p)) / len(y):.3f} · macro F1 {sum(f1) / len(f1):.3f}")
cm = Counter(zip(y, p))
print("혼동 행렬 (행=정답, 열=예측)")
print(f"{'':<11}" + "".join(f"{c[:9]:>10}" for c in ROUTES))
for t in ROUTES:
    print(f"{t:<11}" + "".join(f"{cm[(t, c)]:>10}" for c in ROUTES))
print("넘긴 질문:")
for r, d in zip(rows, out):
    if gate(d) == "HANDOFF":
        print(f"  {r['id']:>2} {d.route:<10} {d.confidence:.2f} | {r['question_ko']}")
print("틀린 질문:")
for r, d in zip(rows, out):
    if d.route != r["route"]:
        print(f"  {r['id']:>2} 정답 {r['route']} → {d.route} {d.confidence:.2f} | {r['question_ko']} | {d.reason}")
