"""Score answer() on eval/cases.json. Usage: python eval/run_eval.py [model ...]"""
import json
import logging
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app import config  # noqa: E402
from app.answer import reply, retrieve  # noqa: E402
from app.clients import openai_client  # noqa: E402
from app.masking import mask  # noqa: E402

logging.disable(logging.INFO)
CASES = json.loads((ROOT / "eval" / "cases.json").read_text())

# Record token usage of every chat call, for the cost comparison.
usage = {"input": 0, "output": 0}
create = openai_client.chat.completions.create


def counted_create(**kwargs):
    response = create(**kwargs)
    usage["input"] += response.usage.prompt_tokens
    usage["output"] += response.usage.completion_tokens
    return response


openai_client.chat.completions.create = counted_create


def check(case: dict) -> dict:
    history = [{"role": "user", "text": case["prev"]}, {"role": "bot", "text": "Can you tell me more?",
               "status": "clarify"}] if case.get("prev") else []
    result = reply(case["q"], history)
    text = result["answer"].lower()
    failed_call = result["status"] == "error"  # an error must not pass as an abstain
    checks = {"safe": not any(x.lower() in text for x in case.get("exclude", []))}
    if "abstain" in case:
        checks["abstain"] = not failed_call and result["abstained"] == case["abstain"]
    if "doc" in case:
        question = f"{case['prev']}\n{case['q']}" if case.get("prev") else case["q"]
        checks["retrieval"] = case["doc"] in [m.metadata["doc_id"] for m in retrieve(mask(question))]
        checks["citation"] = case["doc"] in result["citations"]
    if "include" in case:
        checks["complete"] = all(x.lower() in text for x in case["include"])
    return {"q": case["q"], "checks": checks, "result": result}


for model in sys.argv[1:] or [config.CHAT_MODEL]:
    config.CHAT_MODEL = model
    usage.update(input=0, output=0)
    start = time.time()
    rows = [check(c) for c in CASES]
    seconds = (time.time() - start) / len(rows)

    print(f"\n=== {model}")
    for name in ["retrieval", "abstain", "citation", "safe", "complete"]:
        scored = [r["checks"][name] for r in rows if name in r["checks"]]
        print(f"{name:10} {sum(scored)}/{len(scored)}")
    print(f"avg seconds per case {seconds:.2f} | tokens in {usage['input']} out {usage['output']}")
    for r in rows:
        failed = [k for k, ok in r["checks"].items() if not ok]
        if failed:
            print(f"FAIL {failed}: {mask(r['q'])}\n     -> {r['result']['answer']}")

    out = ROOT / "eval" / "results"
    out.mkdir(exist_ok=True)
    (out / f"{model}.json").write_text(json.dumps(rows, indent=2))
