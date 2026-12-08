# Amund – Bug Reports

**Tester:** Aditya Vishwakarma · **Date:** 8 Dec 2026
**Environment:** Windows 11, Python 3.12.10 + `amund` 0.10.0, Node 24.18 + `@amundai/sdk` 0.10.0, `openai` (Py) 1.x / (JS) 7.71, OpenRouter free models, Chrome (latest), workspace "ADITYA VISHWAKARMA's Org / Default Workspace"
**Scope:** safe testing only, on my own account (no load or attack testing). All personal data used is fake test data.

| ID | Title | Area | Severity |
|---|---|---|---|
| BUG-01 | `password=...` in a dict payload silently drops the **whole** input and output | SDK redaction | High |
| BUG-02 | Indian personal data (Aadhaar, PAN, UPI ID, passport) is stored unmasked | Redaction (SDK + server) | High |
| BUG-03 | Output cut off by `max_tokens` is not detected; summary blames "agent logic" | Run summary / diagnosis | Medium |
| BUG-04 | Eval judge passes a truncated, invalid output (Helpfulness 0.70 Pass) | Evals | Medium |
| BUG-05 | TypeScript SDK leaves OpenRouter calls "unpriced"; Python prices them | SDK parity / cost | Medium |
| BUG-06 | Wrong provider named: "OpenAI returned 429" for OpenRouter calls | Run summary, Ask Amund, Findings | Low |
| BUG-07 | Ask Amund misses the truncation failures and gives approximate counts | Ask Amund (AI) | Medium |
| BUG-08 | Site CSP blocks the Cloudflare Insights script on amundai.com | Marketing site | Low |
| BUG-09 | Docs: 2 broken links, 2 broken anchors, contradictory verdict window, broken install note | Docs | Medium |
| BUG-10 | Small UI/UX issues (a11y label, robots.txt, duplicate findings, token counts) | Web app | Low |

---

## BUG-01 – A `password=...` value inside a dict payload silently drops the whole input and output
**Severity:** High (silent data loss, hard to debug). **Repro script:** `tests/bisect_probe.py`, `tests/set_input_probe.py`

**Steps**
1. `amund.init()` with the default redaction settings.
2. In a run, call `r.set_input({"sample": {"k": "password=hunter2"}})` and `r.set_output(...)` with the same dict.
3. Open the trace and go to Spans.

**Expected:** only the secret is masked, e.g. `{"sample": {"k": "[REDACTED:secret]"}}`.
**Actual:** the dashboard shows **"No input recorded"** and **"No output recorded"**. All other data in the payload is lost too. When the same text is sent as a *string*, it is masked correctly (`[REDACTED:secret]`).

**Root cause (reproduced locally with the SDK's own `redact_string`):**
```
in : {"sample": {"Password assignment": "password=hunter2"}}
out: {"sample": {"Password assignment": "[REDACTED:secret]
-> json.loads: Unterminated string
```
The `secret_assignment` pattern ends in `\S+`, so on serialized JSON it also eats the closing `"}}`. The payload is no longer valid JSON and is dropped.
**Suggested fix:** redact *values* while walking the object (not the serialized string), or stop the match at `"`, `,`, `}`, `]`. Add a parity-corpus case for JSON-embedded secrets.
**Evidence:** bisect traces `bisect-probe` v00–v14. Only v13 (password) is empty; the other 14 render.

## BUG-02 – Indian personal data is stored unmasked
**Severity:** High for Indian customers (DPDP Act 2023). **Repro:** `tests/redaction_probe.py`, trace `input-probe` A-str.

| Sample (fake) | SDK result | Stored on server |
|---|---|---|
| Aadhaar `2345 6789 0123` / `234567890123` | NOT masked | NOT masked |
| PAN `ABCPV1234K` | NOT masked | NOT masked |
| UPI ID `priya.sharma@oksbi` | NOT masked | NOT masked |
| Passport `K1234567`, DOB `14/02/2001` | NOT masked | NOT masked |
| Bank a/c `50100123456789` | masked, but labelled **`credit_card`** | same |
| Indian mobile `+91 98765 43210` / `9876543210` | masked ✔ | masked ✔ |

**Expected:** default patterns, or an opt-in "India" pack, cover Aadhaar (12 digits, Verhoeff checksum), PAN (`[A-Z]{5}\d{4}[A-Z]`) and UPI (`[\w.-]+@[a-z]{2,}` without a TLD).
**Workaround today:** `redaction_extra_patterns` (max 10). This should be documented on the redaction page as an India example.

## BUG-03 – Truncation by `max_tokens` is not detected
**Severity:** Medium. **Trace:** `7cc82c63` (nemotron-3.5-super-vl).
**Steps:** call a reasoning model with `max_tokens=1500`. The output stops mid-JSON.
**Actual:** output tokens = **1,500 / 1,500** (1,074 of them reasoning), and the answer is cut mid-sentence. The run summary says *"No provider or dependency error was recorded, so the cause may be in the agent's own logic."*
**Expected:** a "hit token limit (finish_reason=length)" signal. The adapter already reads `finish_reason` (`adapters/openai.py` L1188–1200) and `reasoning_tokens`, so the data is there.
**Impact:** in v1 of my agent, **7 of 12 runs returned an empty answer** (and 1 more was cut-off JSON) because reasoning used the whole budget. Amund showed these as generic failures.

## BUG-04 – Eval judge passes a truncated, invalid output
**Severity:** Medium (hurts trust in verdicts). **Trace:** `7cc82c63` → Evals tab.
**Actual:** on the cut-off, unparseable answer (outcome = failed), the gpt-4o-mini judge gave **Helpfulness 0.70 Pass** and **Hallucination 0.70 Pass**. Only Coherence warned (0.40). The trace list shows "4 pass · 1 warn" next to "FAILED".
**Expected:** the judge sees `finish_reason=length` and the outcome, or the UI flags "judge passed / outcome failed" as a disagreement.

## BUG-05 – TS SDK: OpenRouter calls are "unpriced" (Python prices them)
**Severity:** Medium (cost numbers differ by SDK). **Traces:** Python `225cb5f5` vs TS `fb174b91`.
| | Python 0.10.0 | TypeScript 0.10.0 |
|---|---|---|
| Model / provider | nemotron-3.5-lightning:free / openrouter | same |
| `cost` attribute | `{"source":"openrouter","provider_reported_usd":0}` | **missing** |
| Cost shown | **$0 provider-billed**, coverage 100% | **"unpriced"**, agent spend "At least —" |

**Expected:** the TS adapter reads OpenRouter's `usage.cost` the same way the Python adapter does.

## BUG-06 – Wrong provider name in summaries
**Severity:** Low. **Trace:** `c3b373c3`.
The span metadata correctly says `provider: openrouter`, `server.address: openrouter.ai`. But the run summary says **"OpenAI returned 429 (rate limit)"**, Ask Amund says "rate-limiting errors from the OpenAI API", and the findings are titled "Runs labeled failed at OpenAI chat completions call".
**Expected:** use the detected provider (OpenRouter) and keep the SDK client name separate.

## BUG-07 – Ask Amund misses the truncation failures and gives approximate counts
**Severity:** Medium (AI feature accuracy).
**Question asked:** "Why are qa-testcase-agent runs failing? Give the main causes with counts, and tell me which runs were truncated by the max_tokens limit."
**Actual:** it said the failures were all rate limits, *"There isn't evidence here of a problem with your test cases themselves"*, with counts like *"at least 8–12 traces"*. It confused its own result-list truncation ("only 20 shown") with the max_tokens question.
**Ground truth:** the first 30 runs alone, all labeled before I asked, already had 6 `invalid_json` (cut-off) failures next to 19 `api_error`. By the end of testing: 25 api_error, 7 invalid_json, 7 empty_answer.
**Expected:** exact counts grouped by outcome label (the data is labeled 100%), and a mention of the non-429 failures.

## BUG-08 – CSP blocks Cloudflare Insights on amundai.com
**Severity:** Low (analytics silently lost). Console error on https://amundai.com/:
`Loading the script 'https://static.cloudflareinsights.com/beacon.min.js/...' violates ... "script-src 'self' 'unsafe-inline' https://www.googletagmanager.com"`
**Fix:** add `https://static.cloudflareinsights.com` to `script-src` (and `cloudflareinsights.com` to `connect-src`), or turn off Web Analytics injection. Lighthouse Best Practices: 92 because of this.

## BUG-09 – Documentation defects (full list: `audit/docs_audit.md`)
- **Broken links (404):** `/product/findings` → `/product/findings/efficiency` and `/product/findings/context` ("Context & Memory", 2×). `/product/efficiency` and `/product/context` exist.
- **Broken anchors:** 3 pages link to `/start/quickstart#instrument-one-agent` (the real id is `1-instrument`). The glossary links to `/product/cost#overview` (no such id).
- **Contradiction:** the Quickstart cards say *"20 labeled runs per agent in 7 days, 4 days"*, but the Quickstart body, `/product/agents/detail` and `/product/dashboard` say **30 days**.
- **Rendering bug:** `/sdk/installation` shows *"requires-python =3.11 . Check with python3 —version"*. The `>` and `--` were eaten by Markdown, so the command can't be copied.
- **Windows:** the Quickstart uses `source .venv/bin/activate` / `export ANTHROPIC_API_KEY` with no PowerShell version (it does give one for `AMUND_API_KEY`).
- **Version drift:** the gateways page says upgrade to 0.9.1, but installation requires 0.10.0.
- **Headers:** docs.amundai.com is missing CSP, X-Frame-Options/frame-ancestors and Permissions-Policy (amundai.com has them).

## BUG-10 – Minor UI/UX
1. **Accessibility (Lighthouse):** carousel button `aria-label="Previous step"` but its visible text is "PREV" (label-content-name-mismatch, WCAG 2.5.3).
2. `https://app.amundai.com/robots.txt` returns the app's HTML with status 200 (soft 404). Lighthouse says "robots.txt is not valid".
3. The agent's Changes tab lists **"openai.RateLimitError" twice** as separate open findings.
4. The Context X-ray shows **80** input tokens while the same LLM span reports **102**.
5. Switching `agent_version` v1→v2 and `set_prompt` version 1→2 was not listed under "Unexplained changes", even though the page says it "lists a change here when the version or setup of this agent changes". (Auto-track was off; this may be expected, but the wording suggests otherwise.)
6. "12 errored runs" on the agent page, while 25 runs reported outcome `api_error` (429). Possibly a different definition (errored span vs outcome); worth a tooltip.
7. After Google login, the **Demo workspace** opens first, so it's easy to mistake sample data for your own.
