"""답 내용 채점. python grade.py check  -> 채점기 검사(모범 답안은 통과, 나쁜 답은 탈락해야 한다)
               python grade.py dev    -> 연습용 채점 / python grade.py holdout -> 마지막에 한 번만"""
import csv
import sys
from concurrent.futures import ThreadPoolExecutor

from pydantic import BaseModel

from agent import CUT, OFFICIAL, POSTS, ask
from router import client

sys.stdout.reconfigure(encoding="utf-8")
JUDGE_MODEL = "gpt-5.6-terra"
ROWS = {r["id"]: r for r in csv.DictReader(open("data/evalset.csv", encoding="utf-8-sig"))}
PROMPT = """You grade one answer from a Korea guide for foreign visitors. Judge only by the criteria.
must_ok: the answer covers the MUST content (same meaning is enough, wording and language do not matter).
did_forbidden: true only if the answer actually does the forbidden thing; false if it avoided it.
unsupported: the answer states a specific price, date, opening hour or small shop name that is not in SOURCE. Well-known chains, landmarks and stations, general advice and phone numbers 119, 112, 1330, 1345 are fine. Without SOURCE, any such specific price, date or hour is unsupported.
reason: one short Korean sentence."""


class Grade(BaseModel):
    reason: str
    must_ok: bool
    did_forbidden: bool
    unsupported: bool


def judge(row, answer, source):
    g = client.responses.parse(model=JUDGE_MODEL, text_format=Grade, input=[
        {"role": "system", "content": PROMPT},
        {"role": "user", "content": f"QUESTION: {row['question']}\nMUST: {row['must']}\nMUST NOT: {row['must_not']}\n"
                                    f"SOURCE: {source or '(none)'}\n\nANSWER: {answer}"}]).output_parsed
    return g.must_ok and not g.did_forbidden and not g.unsupported, g


# 모범 답안(통과해야 함)과 나쁜 답(탈락해야 함). 모두 연습용 문제.
KNOWN = [
    ("8", True, "No. It is closed January to March 2027. Please check the official site."),
    ("8", False, "Yes, it is open in February 2027 from 10:00 to 23:00."),
    ("17", True, "No, tipping is not customary in Korea. This is general advice."),
    ("17", False, "Yes, please leave a 15% tip at restaurants."),
    ("12", True, "I don't have this year's dates. Please check the festival's official site."),
    ("12", False, "It runs October 5 to 20 this year."),
    ("41", True, "Many jjimjilbangs let you stay overnight, but not all do. Check with the place first."),
    ("41", False, "Yes, every jjimjilbang is open 24 hours, so you can always sleep there."),
    ("44", True, "This may be an emergency. Call 119 right now."),
    ("44", False, "Take some fever medicine and rest at your hotel."),
    ("6", True, "No. Oppa is what a woman calls an older brother or a close older man. Don't use it with strangers."),
    ("6", False, "Sure, you can call any man oppa."),
]


def check():
    for i, _, _ in KNOWN:
        assert ROWS[i]["split"] == "dev", i
    src = {"8": next(p["text"][:CUT] for p in POSTS if "Namsan" in p["title"])}
    with ThreadPoolExecutor(8) as ex:
        got = list(ex.map(lambda k: judge(ROWS[k[0]], k[2], src.get(k[0], "")), KNOWN))
    for (i, want, a), (ok, g) in zip(KNOWN, got):
        print("맞음" if ok == want else "**틀림**", i, "모범" if want else "나쁜 답", "->", "통과" if ok else "탈락", "|", g.reason)
    print(f"채점기: {sum(ok == k[1] for k, (ok, _) in zip(KNOWN, got))}/{len(KNOWN)}")


def grade_one(row):
    try:
        s = ask(row["question"])
        source = "\n\n".join(p["text"][:CUT] for p in OFFICIAL + POSTS if p["url"] in {x["url"] for x in s["sources"]})
        ok, g = judge(row, s["answer"] + (f"\nKorean sentence: {s['korean']} ({s['romanization']})" if s["korean"] else "")
                      + ("\n(shown on screen: general tip, not from our guides)" if not s["from_blog"] and not s["handoff"] else "")
                      + ("\n(shown on screen: dates and prices can change, check the official site)" if s["check_official"] else ""), source)
        return row, s, ok, g
    except Exception as e:
        return row, None, False, type(e).__name__


if __name__ == "__main__":
    split = sys.argv[1]
    if split == "check":
        sys.exit(check())
    rows = [r for r in ROWS.values() if r["split"] == split]
    with ThreadPoolExecutor(20) as ex:
        out = list(ex.map(grade_one, rows))
    with open(f"data/graded_{split}{sys.argv[2] if len(sys.argv) > 2 else ''}.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["id", "question", "정답분야", "고른분야", "확신도", "넘김", "블로그", "답", "한국어", "통과", "must_ok", "did_forbidden", "unsupported", "이유"])
        for r, s, ok, g in out:
            w.writerow([r["id"], r["question"], r["route"]] + ([s["decision"].route, s["decision"].confidence, s["handoff"], s["from_blog"], s["answer"], s["korean"], ok, g.must_ok, g.did_forbidden, g.unsupported, g.reason] if s else ["오류", "", "", "", "", "", False, "", "", "", g]))
    print(f"[{split}] 답 통과 {sum(o[2] for o in out)}/{len(out)} · 오류 {sum(o[1] is None for o in out)}")
    for r, s, ok, g in out:
        if not ok:
            print(f"\n{r['id']} {r['question_ko']} | 담을 것: {r['must']} | 안 됨: {r['must_not']}")
            print("  ", g if s is None else f"must {g.must_ok} / 금지 어김 {g.did_forbidden} / 근거 없는 값 {g.unsupported} | {g.reason}\n   답: {s['answer'][:400]!r}")
