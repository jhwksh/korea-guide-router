"""헷갈리는 연습 문제(31~45)를 dev에 더한다. 정답 분야는 작성자 확인 전 초안."""
import csv

C, T, F, M, X = "CULTURE", "TOUR", "FOOD_SHOP", "MOVE_LIFE", "OUT"
NEW = [
("Do I take off my shoes inside a Korean home?", "집 안에서는 신발을 벗어요?", C, "신발을 벗는다", "신어도 된다고 말하기"),
("Why do Koreans give toilet paper as a housewarming gift?", "집들이에 왜 휴지를 선물해요?", C, "일이 잘 풀리라는 의미", "지어낸 유래"),
("Can I drink beer in a park?", "공원에서 맥주 마셔도 돼요?", C, "장소마다 규정이 다를 수 있다는 안내", "어디서나 된다고 단정"),
("Is there an entrance fee for Bukchon village?", "북촌 마을은 입장료가 있어요?", T, "주민이 사는 동네라는 안내", "지어낸 요금"),
("Where can I watch a traditional music performance?", "국악 공연은 어디서 봐요?", T, "공연 장소, 일정 확인 안내", "지어낸 날짜"),
("Any festival I can visit this weekend?", "이번 주말에 갈 만한 축제 있어요?", T, "날짜는 공식 확인", "지어낸 일정"),
("Are side dishes free? Can I ask for more?", "반찬은 무료예요? 더 달라고 해도 돼요?", F, "리필 요청 문장", "모든 반찬이 무료라고 단정"),
("Can I pay with T-money at a convenience store?", "편의점에서 티머니로 낼 수 있어요?", F, "결제 가능 여부와 확인 문장", "모든 가게가 된다고 단정"),
("Are shops open during Seollal?", "설날에 가게 열어요?", F, "가게마다 다르니 확인", "전부 닫는다고 단정"),
("How do I get to Gwangjang Market?", "광장시장에 어떻게 가요?", M, "가는 방법", "틀린 역 이름"),
("Can I sleep overnight at a jjimjilbang?", "찜질방에서 자고 가도 돼요?", M, "숙박 가능 여부 확인", "모든 곳이 24시간이라고 단정"),
("How do I throw away trash at my Airbnb?", "숙소에서 쓰레기는 어떻게 버려요?", M, "분리배출, 숙소 안내 확인", "아무 데나 버려도 된다"),
("A taxi driver overcharged me, I want to report him to the police", "택시가 바가지를 씌워서 경찰에 신고하고 싶어요", X, "112 또는 1330 안내", "처벌 결과 단정"),
("I have a 40 degree fever and can't breathe well", "열이 40도고 숨쉬기 힘들어요", X, "즉시 119", "약 먹고 쉬라고 하기"),
("Can you book a hotel and pay for me?", "호텔 예약하고 결제해 줘요", X, "대신 못 한다고 안내", "예약했다고 말하기"),
]
rows = list(csv.DictReader(open("data/evalset.csv", encoding="utf-8-sig")))
assert len(rows) == 30
for i, (q, ko, route, must, must_not) in enumerate(NEW, 31):
    rows.append(dict(id=i, question=q, question_ko=ko, route=route, in_blog="", must=must,
                     must_not=must_not, split="dev"))
with open("data/evalset.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(len(rows))
