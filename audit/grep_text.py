"""Search visible page text (RSC payload stripped). Usage: python grep_text.py <regex> [url-substring]"""

import json, re, sys

P = json.load(open("crawl_result.json"))["pages"]
pat, flt = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "")
for u, v in P.items():
    if flt not in u:
        continue
    t = v["text"].split("self.__next_f")[0]
    for m in re.finditer(pat, t, re.I):
        print(
            u, "::", t[max(0, m.start() - 150) : m.end() + 150].replace("\n", " "), "\n"
        )
