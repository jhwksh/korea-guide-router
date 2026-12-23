"""블로그(www.jhwlab.com)의 공개 글을 가져와 글마다 분야를 붙이고 임베딩을 만든다 -> data/posts.json"""
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser

from router import client, route

sys.stdout.reconfigure(encoding="utf-8")
FEED = "https://www.jhwlab.com/feeds/posts/default?alt=json&max-results=100"


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        self.skip += tag in ("script", "style")

    def handle_endtag(self, tag):
        self.skip -= tag in ("script", "style")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def plain(html):
    p = Text()
    p.feed(html)
    return re.sub(r"\s+", " ", " ".join(p.parts)).strip()


def image(html):
    m = re.search(r'<img[^>]+src="(https://[^"]+)"', html)
    return m.group(1) if m else ""


req = urllib.request.Request(FEED, headers={"User-Agent": "korea-guide-router/0.1"})
posts = [{"title": e["title"]["$t"].strip(),
          "url": next(l["href"] for l in e["link"] if l["rel"] == "alternate"),
          "updated": e["updated"]["$t"][:10],
          "image": image(e["content"]["$t"]),
          "text": plain(e["content"]["$t"])}
         for e in json.load(urllib.request.urlopen(req, timeout=60))["feed"]["entry"]]
with ThreadPoolExecutor(8) as ex:
    for post, d in zip(posts, ex.map(route, [p["title"] for p in posts])):
        post["route"] = d.route
vec = client.embeddings.create(model="text-embedding-3-small",
                               input=[(p["title"] + "\n" + p["text"])[:6000] for p in posts])
for post, v in zip(posts, vec.data):
    post["vec"] = [round(x, 5) for x in v.embedding]
json.dump(posts, open("data/posts.json", "w", encoding="utf-8"), ensure_ascii=False)
for p in sorted(posts, key=lambda p: p["route"]):
    print(f"{p['route']:<10} {len(p['text']):>6} {p['title'][:70]}")
