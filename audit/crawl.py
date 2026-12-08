"""Polite read-only crawler for docs.amundai.com (<=1 req/s)."""

import json, re, time, urllib.request, urllib.error, urllib.parse
from html.parser import HTMLParser

BASE = "https://docs.amundai.com"
UA = {"User-Agent": "Mozilla/5.0 (QA audit, read-only)"}
last = [0.0]


def req(url, method="GET"):
    wait = 1.0 - (time.time() - last[0])
    if wait > 0:
        time.sleep(wait)
    last[0] = time.time()
    r = urllib.request.Request(url, headers=UA, method=method)
    try:
        with urllib.request.urlopen(r, timeout=20) as resp:
            body = resp.read().decode("utf-8", "replace") if method == "GET" else ""
            return resp.status, dict(resp.headers), body, resp.geturl()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), "", url
    except Exception as e:
        return f"ERR {type(e).__name__}: {e}", {}, "", url


class P(HTMLParser):
    def __init__(s):
        super().__init__()
        s.links = []
        s.ids = set()
        s.cur = None
        s.text = []
        s.imgs = []

    def handle_starttag(s, t, a):
        a = dict(a)
        if a.get("id"):
            s.ids.add(a["id"])
        if t == "a" and a.get("href"):
            s.cur = [a["href"], ""]
            s.links.append(s.cur)
        if t == "img":
            s.imgs.append(a)

    def handle_endtag(s, t):
        if t == "a":
            s.cur = None

    def handle_data(s, d):
        s.text.append(d)
        if s.cur is not None:
            s.cur[1] += d.strip() + " "


pages, queue, seen = {}, [BASE + "/"], set()
st, _, sm, _ = req(BASE + "/sitemap.xml")
if st == 200:
    queue += re.findall(r"<loc>(.*?)</loc>", sm)
while queue:
    u = queue.pop(0).split("#")[0].rstrip("/") or BASE
    if u in seen or not u.startswith(BASE):
        continue
    seen.add(u)
    st, h, body, final = req(u)
    p = P()
    p.feed(body)
    pages[u] = {
        "status": st,
        "links": [
            (
                urllib.parse.urljoin(u + "/", l[0])
                if not l[0].startswith(("http", "mailto"))
                else l[0],
                l[0],
                l[1].strip(),
            )
            for l in p.links
        ],
        "ids": sorted(p.ids),
        "text": " ".join(" ".join(p.text).split()),
        "imgs_no_alt": [i.get("src") for i in p.imgs if not i.get("alt")],
    }
    for full, raw, _ in pages[u]["links"]:
        if full.startswith(BASE):
            queue.append(full)

checked = {}
for u, d in pages.items():
    for full, raw, txt in d["links"]:
        if full.startswith("mailto"):
            continue
        key = full.split("#")[0]
        if key not in checked and key.rstrip("/") not in pages:
            st, *_ = req(key, "HEAD")
            if not isinstance(st, int) or st >= 400 and st != 405:
                st2, *_ = req(key)
                st = st2
            checked[key] = st
json.dump(
    {"pages": pages, "checked": checked}, open("crawl_result.json", "w"), indent=1
)
print(len(pages), "pages;", len(checked), "external/other urls checked")
