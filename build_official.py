"""공식 페이지에서 직접 확인한 생활정보 -> data/official.json. 값이 바뀌면 여기를 고치고 checked 날짜를 새로 적는다."""
import json
import sys

from router import client

sys.stdout.reconfigure(encoding="utf-8")
CHECKED = "2026-12-23"
ITEMS = [
    ("MOVE_LIFE", "Seoul subway hours and last trains (Seoul City, Visit Seoul)", "https://english.visitseoul.net/transportation",
     # 평일 막차 새벽 1시(종착역 도착 기준)의 근거는 서울시 안내: https://www.seoul.go.kr/story/bell/pc.html (2025-12-31 행사 공지)
     "Seoul subway trains run from about 5:30 am until around midnight (Visit Seoul). On weekdays the last trains reach their final station at about 1 am (Seoul City). "
     "That is the arrival time at the final station, so the last train at your station can leave earlier than that. "
     "The subway does not run all night. Last-train times differ by station, line, direction and day, so check the station's last train in Naver Map or KakaoMap. "
     "On special nights such as New Year's Eve the city may announce longer service."),
    ("MOVE_LIFE", "Seoul Owl Bus, the late-night N bus (Seoul City)", "https://news.seoul.go.kr/traffic/archives/27974",
     "After the subway stops, Owl Buses (올빼미버스) run from about 23:00 to 06:00. There are 14 routes and every number starts with N: N13, N15, N16, N26, N30, N31, N37, N51, N61, N62, N64, N72, N73, N75. "
     "The adult fare is 2,500 won with a transport card. Check your route and arrival time in Naver Map or KakaoMap. A taxi is the other choice."),
    ("MOVE_LIFE", "Late-night public pharmacies in Seoul (Seoul City)", "https://news.seoul.go.kr/welfare/archives/567003",
     "Seoul runs designated late-night pharmacies (공공심야약국), about 40 across all 25 districts, open from 10 pm to 1 am. Opening days differ, so call before you go. "
     "The list is on the Seoul City page and Smart Seoul Map. For serious symptoms such as trouble breathing or chest pain, call 119 first."),
    ("TOUR", "Gyeongbokgung Palace hours, closing day and fee (Visit Seoul)", "https://english.visitseoul.net/attractions/Gyeongbokgung/ENP000072",
     "Gyeongbokgung Palace is closed every Tuesday. If that Tuesday is a public holiday it opens, and it closes on the next non-holiday instead. "
     "Hours: January-February 09:00-17:00, March-May 09:00-18:00, June-August 09:00-18:30, September-October 09:00-18:00, November-December 09:00-17:00. Last entry is one hour before closing. "
     "Foreign adults (19 to 64) pay 3,000 won. Entry is free if you wear a complete hanbok."),
]
vec = client.embeddings.create(model="text-embedding-3-small", input=[f"{t}\n{x}" for _, t, _, x in ITEMS]).data
json.dump([dict(route=r, title=t, url=u, text=x, checked=CHECKED, image="", vec=[round(n, 5) for n in v.embedding])
           for (r, t, u, x), v in zip(ITEMS, vec)], open("data/official.json", "w", encoding="utf-8"), ensure_ascii=False)
print(len(ITEMS), "saved")
