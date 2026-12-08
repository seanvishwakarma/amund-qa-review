# Docs & marketing site QA audit — docs.amundai.com / amundai.com

Date of crawl: 2026-12-08. Method: read-only GET/HEAD requests, ≤1 request/second, no login, no fuzzing.
Scripts in this folder: `crawl.py` (crawler + link checker; raw output `crawl_result.json`), `analyze.py` (broken links, anchors, keyword scan), `grep_text.py` (search visible page text), `hygiene.py` (headers/robots/sitemap/meta; output `hygiene_output.txt`).

Limits: link text and quotes come from server-rendered HTML. Anchor checks compare a `#fragment` with the `id` attributes in the target page's HTML. The installed `amund` package was not importable in this audit environment, so SDK API comparisons use the API list in the brief (amund 0.10.0) and do not inspect the package directly.

## Summary counts

| Item | Count |
|---|---|
| Docs pages crawled (sidebar links + sitemap.xml) | 89 URLs fetched (86 returned 200) |
| Distinct non-docs URLs checked (external + amundai.com + app.amundai.com) | 20, all 200 |
| Broken internal links (real 404 pages) | 2 distinct URLs (3 link occurrences), all on one page |
| `/cdn-cgi/l/email-protection` 404s (Cloudflare email obfuscation, see note) | 4 pages |
| Broken anchors (fragment not found on target page) | 2 distinct fragments (4 occurrences) |
| Doc content defects | 6 (DOC-1 … DOC-6) |
| Missing security headers on docs.amundai.com home | 4 (HSTS, CSP, X-Frame-Options/frame-ancestors, Permissions-Policy) |
| Missing security headers on amundai.com home | 0 |

## Broken links

| Page | Link text | URL | Status |
|---|---|---|---|
| https://docs.amundai.com/product/findings | Efficiency | https://docs.amundai.com/product/findings/efficiency | 404 |
| https://docs.amundai.com/product/findings | Context & Memory (appears twice) | https://docs.amundai.com/product/findings/context | 404 |

Pages that do exist and may be the intended targets: `https://docs.amundai.com/product/efficiency` and `https://docs.amundai.com/product/context` both returned 200 in this crawl. This is an inference from page names; the audit did not confirm what the link was meant to target.

Note, not counted as broken: these pages link to `https://docs.amundai.com/cdn-cgi/l/email-protection`, which returned 404 to a non-JS client: `/platform/data-handling/imported-test-runs`, `/product/agents/detail`, `/product/reports`, `/sdk/infra-capture`. In the HTML, the link text reads `[email protected]`. Cloudflare Email Obfuscation creates this kind of link, and JavaScript normally decodes it in a browser. Users with JavaScript turned off, and some crawlers or screen readers, see a placeholder that leads to a 404.

### Broken anchors

| Page | Link text | URL | Problem |
|---|---|---|---|
| /sdk/installation, /sdk/frameworks, /product/traces/low-signal | Quickstart | https://docs.amundai.com/start/quickstart#instrument-one-agent | No `id="instrument-one-agent"` on the Quickstart page. The closest matching heading id is `1-instrument`. |
| /start/glossary | Cost | https://docs.amundai.com/product/cost#overview | No `id="overview"` on /product/cost |

Impact: the target page opens, but it does not scroll to the intended section.

## Doc content defects

### DOC-1 — Verdict window stated as 7 days and as 30 days (Medium)
- https://docs.amundai.com/start/quickstart, highlight card and audio transcript: "Verdict: 20 labeled runs per agent in 7 days, 4 days" and "A verdict needs twenty labeled runs for an agent in the last seven days, on at least four different days."
- Same page, body text: "A verdict ( Holding up , Worth watching , Needs attention ) needs at least 20 labeled runs for that agent in the last 30 days, on at least four different days." It also says "…a verdict needs labeled runs on at least four different days in the 30-day window."
- https://docs.amundai.com/ (home), same card: "Verdict: 20 labeled runs per agent in 7 days, 4 days" and "…in the last seven days, on at least four different days."
- https://docs.amundai.com/product/agents/detail: "A verdict needs at least 20 labeled runs in the last 30 days, on at least four different days"
- https://docs.amundai.com/product/dashboard: "An agent needs at least 20 labeled runs in those 30 days to get a verdict"
- Problem: the home page and Quickstart summary cards and transcripts say 7 days. The body text and other pages say 30 days. A reader cannot tell which window applies.
- Fix: use one window everywhere. If the 30-day body text is correct, change the cards and audio transcripts to "30 days".

### DOC-2 — Broken Markdown in the Python version requirement (Medium)
- https://docs.amundai.com/sdk/installation. Rendered text: "Only pip install -v amund shows the real reason: `requires-python =3.11 . Check with python3 —version , and use python3.11` or newer."
- Problem: the rendered output shows stray backticks. The `>` of `>=3.11` seems to have been read as a blockquote marker; the HTML payload has a `blockquote` element starting at that point. As a result, the text shows "=3.11", which states the wrong constraint. `--version` is shown as an em dash (`—version`), so copying the command fails.
- Fix: wrap the whole expression in inline code, for example `` `requires-python >=3.11` ``, and write `python3 --version` with two ASCII hyphens.

### DOC-3 — Quickstart Python venv commands work only on Linux/macOS (Low)
- https://docs.amundai.com/start/quickstart: "python3 -m venv .venv && source .venv/bin/activate". This appears in both the connection test and section A.
- Problem: the page gives Windows equivalents for `export AMUND_API_KEY` ("On Windows, export does not exist. In PowerShell use $env:AMUND_API_KEY=…"). It gives none for venv activation. `source` and `.venv/bin/activate` do not exist in PowerShell or cmd, and `python3` is often missing on Windows. `&&` also fails in Windows PowerShell 5.1. No visible docs page in the crawl mentions `Scripts\activate`.
- Section A also has `export ANTHROPIC_API_KEY = '<your-anthropic-key>'` with no Windows form next to it. The earlier note covers AMUND_API_KEY only.
- Fix: add a Windows line such as `py -m venv .venv; .venv\Scripts\Activate.ps1`, and repeat the `$env:` form for `ANTHROPIC_API_KEY` / `OPENAI_API_KEY`.

### DOC-4 — Python minimum version differs between the SDK requirement and the OTLP smoke script (Low; clarification)
- https://docs.amundai.com/start/quickstart: "Python 3.11 or newer (hard requirement)". Further down: "this script sends one two-span trace … It needs Python 3.8+ and no other packages."
- Problem: the statements can both be true, because the script does not use the SDK. Readers may still see two minimum versions on one page.
- Fix: say "the smoke script does not use the SDK, so it runs on Python 3.8+".

### DOC-5 — SDK functions in the docs that are not in the stated amund 0.10.0 public API (Low; needs confirmation)
These names appear in the docs and are not in the brief's public API list (init, run, set_context, set_prompt, set_outcome, link_record, span, log, record, track, get_prompt, flush). I could not import the package here, so each one needs confirming against the SDK:
- `@amund.trace_agent`: https://docs.amundai.com/sdk/set-context ("…until called from inside amund.run(...) or @amund.trace_agent").
- `amund.configure_prompt_cache`, `amund.clear_prompt_cache`: https://docs.amundai.com/product/prompts.
- `amund.instrument_anthropic()`: https://docs.amundai.com/sdk/overview, where the docs say you do not need to call it.
- `propagate_trace_context=False` passed to `amund.init()`: https://docs.amundai.com/sdk/infra-capture. This init parameter is not in the brief's list, which ends with "...", so it may be among the omitted parameters.
- `amund.queue_capture.continue_from_sqs_message`: /sdk/infra-capture. Also `amund.adapters.*.wrap`, which is a submodule and probably fine.
- Going the other way: the crawled pages' visible text has no Python usage examples for `amund.log(`, `amund.track(`, `amund.span(...)` with `span_type`/`input_data`, `init(flush_interval=…)` or `init(capture_end_user=…)`. A keyword scan does not prove these are undocumented, so treat this as a lead, not a confirmed gap.
- Fix: publish an API reference page that lists every public function and parameter for 0.10.0.

### DOC-6 — Version references across pages (Low; informational)
- https://docs.amundai.com/sdk/installation: "These docs need amund 0.10.0 or @amundai/sdk 0.10.0."
- https://docs.amundai.com/integrations/gateways: "Upgrade to amund 0.9.1 or @amundai/sdk 0.9.0 so new calls match". The same page also says "Python SDK 0.9.0 or later and the TypeScript SDK 0.8.0 or later".
- Several pages give 0.7.0 as the minimum for a feature, for example "record_keys needs SDK 0.7.0 or later" on /start/tasks/set-up-outcomes.
- Problem: feature-specific minimum versions are valid, but the gateways page asks users to upgrade to versions older than the 0.10.0 that the installation page requires. The Python and TypeScript minimums for one feature also differ (0.9.0/0.9.1 vs 0.8.0/0.9.0).
- Fix: change the gateways advice to "upgrade to the current SDK (0.10.0)" and keep the minimum versions as a separate note.

## OpenRouter / gateway documentation
OpenRouter is documented at https://docs.amundai.com/integrations/gateways ("Connect a gateway"). The page covers:
- the OpenRouter Broadcast → OpenTelemetry Collector setup: endpoint `https://api.amundai.com/api/v1/otlp/v1/traces` and headers `{"Authorization": "Bearer <your environment key>", "X-Amund-Gateway-Kind": "openrouter"}`;
- privacy mode;
- agent tagging with `trace: {"amund_agent": "<agent name>"}`;
- deduplication and rate limits.

It also covers LiteLLM, Vercel AI Gateway and other OTel gateways, and lists Cloudflare AI Gateway as "Not available yet". The search found no page that documents `base_url` (for example, pointing the OpenAI SDK at OpenRouter's base URL with the Amund `wrap` adapter).

## Security headers (home pages)

| Header | amundai.com | docs.amundai.com |
|---|---|---|
| Strict-Transport-Security | `max-age=31536000; includeSubDomains; preload` | **missing** |
| Content-Security-Policy | present (`script-src` allows `'unsafe-inline'`) | **missing** |
| X-Frame-Options / frame-ancestors | `DENY` | **missing** (no CSP either) |
| X-Content-Type-Options | `nosniff` | `nosniff` |
| Referrer-Policy | `strict-origin-when-cross-origin` | `strict-origin-when-cross-origin` |
| Permissions-Policy | present | **missing** |
| http:// → https:// | 301 → https://amundai.com/ | 301 → https://docs.amundai.com/ |

Mitigation for the missing HSTS on docs: the apex amundai.com sends `includeSubDomains; preload`. A browser that has visited amundai.com, or that uses the preload list if the domain is on it, applies HSTS to the docs subdomain too. I did not check whether the domain is on the preload list. Docs are public, read-only content, so missing anti-framing protection there is a Low risk.

## Other observations
- robots.txt: both sites return 200. On docs.amundai.com, robots.txt allows everything and points to `Sitemap: https://docs.amundai.com/sitemap.xml`. On amundai.com, robots.txt allows all agents and names AI crawlers (GPTBot, ClaudeBot, PerplexityBot, …) with `Allow: /`.
- sitemap.xml: present on both sites (200, application/xml).
- Titles and meta descriptions are present. amundai.com: "Amund — AI agent observability and evals". docs.amundai.com: "Introduction — Amund Docs".
- Images: amundai.com home has 8 `<img>` elements, all with `alt`. The docs home has no `<img>` in its server HTML. The crawl found no docs page with an `<img>` that lacks `alt`.
- Cloudflare email obfuscation makes email links on 4 docs pages show as `[email protected]` when JavaScript is off (see the note under Broken links).
- Every crawled external link returned 200: OpenTelemetry, Langfuse, Arize, Logfire, Honeycomb, Datadog, Grafana, promptfoo, garak, the GitHub CHANGELOGs, and the amundai.com terms, privacy and subprocessors pages.

