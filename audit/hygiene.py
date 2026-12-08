"""Read-only web hygiene checks: security headers, robots, sitemap, title/meta, img alt, http->https."""

import re, time, urllib.request, http.client

UA = {"User-Agent": "Mozilla/5.0 (QA audit, read-only)"}
H = [
    "strict-transport-security",
    "content-security-policy",
    "x-frame-options",
    "x-content-type-options",
    "referrer-policy",
    "permissions-policy",
]


def get(url):
    time.sleep(1)
    try:
        with urllib.request.urlopen(
            urllib.request.Request(url, headers=UA), timeout=20
        ) as r:
            return (
                r.status,
                {k.lower(): v for k, v in r.headers.items()},
                r.read().decode("utf-8", "replace"),
                r.geturl(),
            )
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in e.headers.items()}, "", url


for host in ["amundai.com", "docs.amundai.com"]:
    st, h, body, final = get(f"https://{host}/")
    print(f"== https://{host}/ status {st} final {final}")
    for k in H:
        print(f"  {k}: {h.get(k, 'MISSING')[:160]}")
    t = re.search(r"<title[^>]*>(.*?)</title>", body, re.S)
    md = re.search(r'<meta[^>]+name="description"[^>]+content="([^"]*)"', body)
    print("  title:", t.group(1) if t else None)
    print("  meta description:", md.group(1) if md else None)
    imgs = re.findall(r"<img\b[^>]*>", body)
    print(
        "  imgs:",
        len(imgs),
        "missing alt:",
        [i[:150] for i in imgs if not re.search(r"\balt=", i)],
    )
    print("  imgs empty alt:", sum(1 for i in imgs if re.search(r'\balt=""', i)))
    time.sleep(1)
    c = http.client.HTTPConnection(host, 80, timeout=15)
    c.request("GET", "/", headers=UA)
    r = c.getresponse()
    print("  http:// ->", r.status, r.getheader("Location"))
    for p in ["/robots.txt", "/sitemap.xml"]:
        st, h2, b, _ = get(f"https://{host}{p}")
        print(f"  {p}: {st} {h2.get('content-type')} :: {b[:300]!r}")
