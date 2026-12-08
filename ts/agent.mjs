// Same QA test-case agent in Node, to compare the TypeScript SDK with Python.
// Usage: node agent.mjs [runs] [maxTokens]
import "dotenv/config";
import OpenAI from "openai";
import * as amund from "@amundai/sdk";
import { wrapOpenAI } from "@amundai/sdk/openai";

const STORIES = [
  "As a user, I can log in with email and password, and I get locked out after 5 wrong attempts.",
  "As a shopper, I can apply one coupon code at checkout; expired codes show an error.",
  "As a user, I can reset my password through a link sent to my email that expires in 15 minutes.",
];
const PROMPT =
  "You are a QA engineer. Write 3 to 5 manual test cases for this user story. " +
  "Cover positive, negative and boundary cases. Reply with ONLY a JSON array; " +
  'each item: {"id": str, "title": str, "steps": [str], "expected": str}.\n\nStory: ';
const MODEL = "nvidia/nemotron-3.5-lightning:free";

function validate(answer, finish) {
  if (finish === "length") return [false, "truncated_max_tokens"];
  if (!answer.trim()) return [false, "empty_answer"];
  try {
    const cases = JSON.parse(answer.trim().replace(/^```(?:json)?\s*|\s*```$/g, ""));
    if (!Array.isArray(cases) || cases.length < 3 || cases.length > 5) return [false, "wrong_count"];
    if (!cases.every((c) => c && c.steps?.length && c.expected)) return [false, "missing_fields"];
    return [true, "valid_test_cases"];
  } catch {
    return [false, "invalid_json"];
  }
}

const runs = Number(process.argv[2] ?? 3);
const maxTokens = Number(process.argv[3] ?? 6000);
const keys = process.env.OPENROUTER_KEYS.split(",");
amund.init(); // reads AMUND_API_KEY

for (let i = 0; i < runs; i++) {
  const client = wrapOpenAI(
    new OpenAI({ baseURL: "https://openrouter.ai/api/v1", apiKey: keys[(i + 14) % keys.length] }),
  );
  const t0 = Date.now();
  let label = "";
  await amund.run(
    { agentName: "qa-testcase-agent-ts", agentVersion: `ts-max${maxTokens}`, threadId: `story-${i % 3}` },
    async (h) => {
      try {
        const r = await client.chat.completions.create({
          model: MODEL,
          max_tokens: maxTokens,
          messages: [{ role: "user", content: PROMPT + STORIES[i % 3] }],
        });
        const [ok, l] = validate(r.choices[0].message.content ?? "", r.choices[0].finish_reason);
        label = l;
        h.setOutcome(ok, l);
      } catch (e) {
        label = `api_error: ${String(e.message).slice(0, 80)}`;
        h.setOutcome(false, "api_error");
      }
    },
  );
  console.log(`ts run ${i} (max_tokens=${maxTokens}) -> ${label} (${((Date.now() - t0) / 1000).toFixed(1)}s)`);
}
await amund.flush();
