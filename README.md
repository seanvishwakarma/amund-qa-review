# Amund hands-on QA review

Tested [Amund](https://amundai.com) (AI-agent observability) for the **Technical Product QA Internship at Morse**, by **Aditya Vishwakarma**.

I built a small AI agent, connected it to Amund with the Python and TypeScript SDKs, sent 80+ traces, used Amund to improve the agent (**0/12 → 10/12** passing runs), and filed **10 bugs** with steps to reproduce.

## Deliverables
| File | What |
|---|---|
| `Aditya_Vishwakarma_Amund_Test_Report_SWOT.pdf` | Test report, v1→v2 results, coverage, SWOT |
| `BUG_REPORTS.md` / `Aditya_Vishwakarma_Amund_Bug_Reports.pdf` | 10 bugs: steps, expected vs actual, severity, trace IDs |
| `audit/docs_audit.md` | Docs crawl (89 pages): broken links, anchors, content defects, headers |
| `audit/lighthouse/` | Lighthouse reports (amundai.com, app) |
| `video/Amund_QA_Review_Aditya_Vishwakarma.mp4` | ~80-second animated summary · [watch on YouTube](https://youtu.be/SWrJdHzX8RA) |

## Code
| Path | What |
|---|---|
| `agent.py` | QA test-case agent. `--version v1` = baseline, `--version v2` = backoff, key rotation, model fallback, truncation check |
| `ts/agent.mjs` | Same agent on the TypeScript SDK (parity check) |
| `tests/redaction_probe.py` | Which personal-data formats are masked (15 fake samples) |
| `tests/set_input_probe.py`, `tests/nested_input_probe.py`, `tests/bisect_probe.py` | Repro for BUG-01 (payload dropped) |
| `*.log` | Raw run output |

## Run it
```powershell
python -m venv .venv; .\.venv\Scripts\pip install "amund[openai]" openai python-dotenv
# .env:  AMUND_API_KEY=...   OPENROUTER_KEYS=key1,key2,...
.\.venv\Scripts\python agent.py --version v1 --runs 12
.\.venv\Scripts\python agent.py --version v2 --runs 12
cd tests; ..\.venv\Scripts\python redaction_probe.py
```
Safe testing only: my own account, fake personal data, no load or attack testing.
