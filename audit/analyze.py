import json, re

d = json.load(open("crawl_result.json"))
P, C = d["pages"], d["checked"]
print("non-200 pages:", {u: v["status"] for u, v in P.items() if v["status"] != 200})
print("checked:", C)
for u, v in P.items():
    for full, raw, txt in v["links"]:
        k = full.split("#")[0].rstrip("/")
        st = P[k]["status"] if k in P else C.get(full.split("#")[0])
        if st is not None and (not isinstance(st, int) or st >= 400):
            print("BROKEN", u, "|", txt, "|", full, "|", st)
        if "#" in full and k in P and full.startswith("https://docs.amundai.com"):
            frag = full.split("#", 1)[1]
            if frag and frag not in P[k]["ids"]:
                print("ANCHOR", u, "|", txt, "|", full)
    if v["imgs_no_alt"]:
        print("NOALT", u, v["imgs_no_alt"])
pats = [
    "openrouter",
    "base_url",
    "gateway",
    "source .venv",
    "python3",
    "export ",
    "set ",
    "\\$env:",
    "verdict",
    "pip install",
    "amund==",
    "0\\.\\d+\\.\\d+",
    "amund\\.[a-z_]+\\(",
    "teh ",
    "recieve",
    "seperate",
]
for pat in pats:
    for u, v in P.items():
        for m in re.finditer(pat, v["text"], re.I):
            print(
                f"[{pat}]", u, "::", v["text"][max(0, m.start() - 120) : m.end() + 120]
            )
