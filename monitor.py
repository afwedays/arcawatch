import os
import re
import sys

import requests
from bs4 import BeautifulSoup

CHANNEL = "habjai"
BASE = "https://arca.live"
URL = f"{BASE}/b/{CHANNEL}?category=VOD"
STATE_FILE = "last_id.txt"
MAX_SEND = 10

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept-Language": "ko-KR,ko;q=0.9",
}

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]


def send(text):
    r = requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data={"chat_id": CHAT_ID, "text": text},
        timeout=30,
    )
    if not r.ok:
        print("텔레그램 전송 실패:", r.status_code, r.text)
        sys.exit(1)


def fetch_posts():
    r = requests.get(URL, headers=HEADERS, timeout=30)
    if r.status_code != 200:
        print("게시판 접속 실패:", r.status_code)
        sys.exit(1)

    soup = BeautifulSoup(r.text, "html.parser")
    posts = {}
    for row in soup.select("a.vrow"):
        if "notice" in (row.get("class") or []):
            continue  # 공지 제외
        m = re.match(rf"^/b/{CHANNEL}/(\d+)", row.get("href", ""))
        if not m:
            continue  # 광고 등 제외
        title_tag = row.select_one(".title")
        title = title_tag.get_text(" ", strip=True) if title_tag else "(제목 없음)"
        posts[int(m.group(1))] = title

    if not posts:
        print("글 목록을 찾지 못했어요. 차단되었거나 페이지 구조가 바뀐 것 같아요.")
        sys.exit(1)
    return posts


def main():
    posts = fetch_posts()
    newest = max(posts)

    last = None
    if os.path.exists(STATE_FILE):
        try:
            last = int(open(STATE_FILE).read().strip())
        except ValueError:
            last = None

    if last is None:
        send("✅ 아카라이브 하꼬AI VOD 감시를 시작했어요.")
    else:
        new_ids = sorted(i for i in posts if i > last)
        for pid in new_ids[-MAX_SEND:]:
            send(f"🆕 [하꼬AI VOD] {posts[pid]}\n{BASE}/b/{CHANNEL}/{pid}")

    if last != newest and (last is None or newest > last):
        with open(STATE_FILE, "w") as f:
            f.write(str(newest))


if __name__ == "__main__":
    main()
