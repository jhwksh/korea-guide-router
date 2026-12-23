"""평가셋을 분야마다 조정용 4개, holdout 2개로 나눈다(고정 seed라 다시 돌려도 같다)."""
import csv
import random
from collections import Counter

rows = list(csv.DictReader(open("data/evalset.csv", encoding="utf-8-sig")))
rng = random.Random(7)
hold = set()
for route in sorted({r["route"] for r in rows}):
    hold.update(rng.sample([r["id"] for r in rows if r["route"] == route], 2))
for r in rows:
    r["split"] = "holdout" if r["id"] in hold else "dev"
with open("data/evalset.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(Counter((r["split"], r["route"]) for r in rows))
