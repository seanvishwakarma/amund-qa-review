"""QA test-case generator agent, instrumented with Amund.

For each user story the agent asks an LLM (via OpenRouter) for manual test
cases as JSON, then validates the answer in code. The Amund outcome comes
only from that validation - never hard-coded.

Usage:
    python agent.py --version v1 --model <id> --runs 6
    python agent.py --version v2 --runs 12

v1: one model, one key, max_tokens=1500, no retry (the baseline).
v2: key rotation + exponential backoff on 429, model fallback chain,
    max_tokens=6000, finish_reason/truncation check, guardrail span.
"""

import argparse
import json
import os
import random
import re
import time

import amund
import openai
from amund.adapters.openai import wrap
from dotenv import load_dotenv

load_dotenv()

STORIES = [
    "As a user, I can log in with email and password, and I get locked out after 5 wrong attempts.",
    "As a shopper, I can apply one coupon code at checkout; expired codes show an error.",
    "As a user, I can reset my password through a link sent to my email that expires in 15 minutes.",
    "As an admin, I can upload a CSV of up to 1,000 users; invalid rows are reported, not imported.",
    "As a user, I can search products by name and filter by price range.",
    "As a user, I can upload a profile photo (JPG/PNG, max 2 MB).",
]

PROMPT = (
    "You are a QA engineer. Write 3 to 5 manual test cases for this user story. "
    "Cover positive, negative and boundary cases. Reply with ONLY a JSON array; "
    'each item: {"id": str, "title": str, "steps": [str], "expected": str}.\n\nStory: '
)

V2_MODELS = [
    "nvidia/nemotron-3.5-lightning:free",
    "nvidia/nemotron-3.5-super-vl:free",
    "google/gemma-4-26b-a4b-it:free",
]

CONFIG = {
    "v1": {"max_tokens": 1500, "retries": 0},
    "v2": {"max_tokens": 6000, "retries": 4},
}


def validate(answer: str, finish_reason: str | None = None):
    """Return (ok, label) from a check the code can actually make."""
    if finish_reason == "length":
        return False, "truncated_max_tokens"
    if not answer.strip():
        return False, "empty_answer"
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", answer.strip())
    try:
        cases = json.loads(text)
    except json.JSONDecodeError:
        return False, "invalid_json"
    if not isinstance(cases, list) or not 3 <= len(cases) <= 5:
        return False, "wrong_count"
    for c in cases:
        if not (isinstance(c, dict) and c.get("steps") and c.get("expected")):
            return False, "missing_fields"
    return True, "valid_test_cases"


class KeyPool:
    """Round-robin over OpenRouter keys; drops keys that hit the daily cap."""

    def __init__(self, keys):
        self.keys = list(keys)
        self.i = 0

    def client(self):
        key = self.keys[self.i % len(self.keys)]
        self.i += 1
        return key, wrap(
            openai.OpenAI(base_url="https://openrouter.ai/api/v1", api_key=key)
        )

    def drop(self, key):
        if key in self.keys and len(self.keys) > 1:
            self.keys.remove(key)


def call_llm(pool, model, prompt, max_tokens):
    _, client = pool.client()
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens,
    )
    choice = resp.choices[0]
    return choice.message.content or "", choice.finish_reason


def run_story(pool, version, model, story_idx, run_idx):
    cfg = CONFIG[version]
    story = STORIES[story_idx]
    with amund.run(
        "qa-testcase-agent",
        agent_version=version,
        thread_id=f"story-{story_idx}",
        user_id=f"demo-team-{run_idx % 2}",
        record_keys={"user_story": story_idx},
    ) as r:
        amund.set_prompt("testcase-generator", version=1 if version == "v1" else 2)
        models = [model] if version == "v1" else V2_MODELS
        attempt, last_err = 0, ""
        while attempt <= cfg["retries"]:
            m = models[min(attempt, len(models) - 1)] if version == "v2" else model
            try:
                answer, finish = call_llm(pool, m, PROMPT + story, cfg["max_tokens"])
                break
            except openai.RateLimitError as e:
                last_err = str(e)[:160]
                if "per-day" in last_err:
                    pool.drop(pool.keys[(pool.i - 1) % len(pool.keys)])
                attempt += 1
                if attempt > cfg["retries"]:
                    r.set_outcome(success=False, outcome="api_error")
                    return False, "api_error", m
                delay = min(2**attempt, 16) + random.random()
                amund.log("WARN", f"429 on {m}, retry {attempt} in {delay:.1f}s")
                time.sleep(delay)
            except Exception as e:  # provider errors
                r.set_outcome(success=False, outcome="api_error")
                return False, f"api_error: {str(e)[:100]}", m
        with amund.span(
            "validate_test_cases",
            span_type="guardrail",
            input_data={"finish_reason": finish},
        ):
            ok, label = validate(answer, finish if version == "v2" else None)
        r.set_outcome(success=ok, outcome=label)
        return ok, label, m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", choices=["v1", "v2"], default="v2")
    ap.add_argument("--model", default="nvidia/nemotron-3.5-lightning:free")
    ap.add_argument("--runs", type=int, default=6)
    ap.add_argument("--offset", type=int, default=0, help="first key index")
    a = ap.parse_args()

    keys = os.environ["OPENROUTER_KEYS"].split(",")
    pool = KeyPool(keys[a.offset :] + keys[: a.offset])
    amund.init()  # reads AMUND_API_KEY
    passed = 0
    for i in range(a.runs):
        t0 = time.time()
        ok, label, m = run_story(pool, a.version, a.model, i % len(STORIES), i)
        passed += ok
        print(
            f"{a.version} run {i}: {m} -> {label} ({time.time() - t0:.1f}s)", flush=True
        )
    amund.flush()
    print(f"{a.version}: {passed}/{a.runs} passed")


if __name__ == "__main__":
    main()
