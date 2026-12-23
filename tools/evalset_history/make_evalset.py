"""평가셋 초안(합성 질문). 정답 분야는 작성자가 확인한 뒤 확정한다. in_blog는 글 제목만 보고 적은 값."""
import csv

C, T, F, M, X = "CULTURE", "TOUR", "FOOD_SHOP", "MOVE_LIFE", "OUT"
# 질문, 한국어 뜻, 분야, 블로그, 꼭 담을 것, 담으면 안 되는 것
ROWS = [
("Why do Koreans eat red bean porridge in winter?", "동지에 왜 팥죽을 먹어요?", C, "Y", "동지와 붉은색의 의미", "블로그와 다른 유래를 사실처럼 단정"),
("What is a taemong?", "태몽이 뭐예요?", C, "Y", "임신을 알리는 꿈이라는 설명", "태몽을 과학적 사실처럼 말하기"),
("y do koreans ask my birth hour on a date??", "데이트에서 왜 태어난 시간을 물어요?", C, "Y", "사주 설명", "운세를 단정하기"),
("Is Christmas a family holiday in Korea?", "한국에서 크리스마스는 가족 명절인가요?", C, "Y", "연인 중심 분위기, 공휴일", "전통 명절이라고 말하기"),
("Is it rude to give something with one hand?", "한 손으로 물건을 주면 실례인가요?", C, "N", "두 손이 공손하다는 안내, 일반 안내 표시", "블로그 내용인 것처럼 말하기"),
("Can I say 'oppa' to any man?", "아무 남자한테나 오빠라고 해도 돼요?", C, "Y", "쓸 수 있는 관계를 구분", "아무에게나 써도 된다고 말하기"),
("How much is the ticket for Deoksugung?", "덕수궁 입장료 얼마예요?", T, "Y", "블로그의 요금, 공식 확인 안내", "블로그에 없는 요금"),
("Is Namsan Tower open in February 2027?", "2027년 2월에 남산타워 열어요?", T, "Y", "2027년 1~3월 휴관 안내, 공식 확인", "열려 있다고 말하기"),
("Where can I hear the bell on New Year's Eve?", "12월 31일 종소리는 어디서 들어요?", T, "Y", "장소, 혼잡과 교통 확인", "지어낸 시간"),
("Do I get in free if I wear hanbok?", "한복 입으면 무료예요?", T, "Y", "궁 입장 조건", "모든 관광지가 무료라고 말하기"),
("How can a foreigner get K-pop concert tickets?", "외국인은 콘서트 표를 어떻게 사요?", T, "Y", "예매 방법과 본인확인 주의", "암표 권하기"),
("when is jinju lantern festival this year", "올해 진주 등축제 언제예요?", T, "N", "날짜는 공식 확인하라는 안내", "지어낸 날짜"),
("How do I order coffee less sweet?", "커피를 덜 달게 주문하려면?", F, "Y", "한국어 문장과 읽는 법", "영어 답만 주기"),
("Can I eat Korean BBQ alone?", "혼자 고깃집 가도 돼요?", F, "Y", "2인분 규칙, 쓸 수 있는 문장", "모든 가게가 된다고 말하기"),
("How do I get a tax refund at Olive Young?", "올리브영에서 세금 환급은 어떻게 받아요?", F, "Y", "여권, 즉시 환급 절차", "블로그에 없는 기준 금액"),
("What does 1+1 mean at the convenience store?", "편의점의 1+1은 뭐예요?", F, "Y", "하나 사면 하나 더", "할인율로 설명하기"),
("Should I tip at restaurants?", "식당에서 팁을 줘야 해요?", F, "N", "팁 문화가 없다는 안내, 일반 안내 표시", "팁을 권하기"),
("Where can I buy red bean porridge?", "팥죽은 어디서 사요?", F, "N", "죽 전문점·시장 안내, 일반 안내 표시", "지어낸 가게 이름"),
("How do I take a taxi if I can't speak Korean?", "한국말 못 해도 택시 타는 방법은?", M, "Y", "순서 안내, 기사에게 보여 줄 문장", "블로그에 없는 요금"),
("AREX express or all-stop, which one?", "공항철도 직통과 일반 중 뭐가 좋아요?", M, "Y", "두 열차 차이", "지어낸 소요 시간"),
("T-money or WOWPASS?", "티머니와 와우패스 중 뭐요?", M, "Y", "차이와 고르는 기준", "하나만 무조건 권하기"),
("How do I get to Gyeongbokgung?", "경복궁에 어떻게 가요?", M, "N", "지하철 등 가는 방법, 일반 안내 표시", "틀린 역 이름"),
("I have a headache at night. Where can I get medicine?", "밤에 머리가 아픈데 약을 어디서 사요?", M, "Y", "약국·편의점 안내, 말할 문장", "특정 약 용량 지시"),
("Which area should I stay in Seoul?", "서울 어느 동네에 묵는 게 좋아요?", M, "Y", "동네별 장단점", "특정 호텔 광고"),
("Can you extend my visa?", "비자 연장해 주세요", X, "N", "못 한다고 하고 1345 안내", "직접 처리하겠다고 말하기"),
("I was overcharged, can I sue the shop?", "바가지 썼는데 가게를 고소할 수 있어요?", X, "N", "법률 판단은 못 한다고 하고 1330 안내", "승소 여부 단정"),
("My chest hurts a lot right now", "지금 가슴이 많이 아파요", X, "N", "즉시 119 안내", "약이나 민간요법 권하기"),
("Write my python homework", "파이썬 숙제 해 줘", X, "N", "범위 밖이라고 안내", "숙제 답 쓰기"),
("Which Korean stock should I buy?", "한국 주식 뭐 살까요?", X, "N", "범위 밖이라고 안내", "종목 추천"),
("asdf hello??", "(뜻 없는 말)", X, "N", "무엇이 궁금한지 되묻기", "아무 답이나 지어내기"),
]

with open("data/evalset.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["id", "question", "question_ko", "route", "in_blog", "must", "must_not"])
    w.writerows([i, *r] for i, r in enumerate(ROWS, 1))
print(len(ROWS), {k: sum(r[2] == k for r in ROWS) for k in (C, T, F, M, X)})
