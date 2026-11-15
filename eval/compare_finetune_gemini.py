"""Run the app's Gemini prompts on the fine-tuned model's held-out rows and compare. Run from backend/:

    .venv/Scripts/python ../eval/compare_finetune_gemini.py ../finetune/data/model-v1
"""

import asyncio
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.query import decomposition, greeting, history, llm
from app.query.guardrails import input as guardrail

RUN = Path(sys.argv[1])
OUT = RUN / "gemini_comparison.jsonl"
TASKS = ("greeting", "guardrail", "history", "decomposition")
CONCURRENCY = 2
RETRIES = 6
RETRY_WAIT = 30  # seconds; free-tier per-minute limits


def field(prompt, name):
    found = re.search(rf"<{name}>(.*?)</{name}>", prompt, re.S)
    return found.group(1).strip() if found else ""


def parse_student(task, text):
    out = llm.parse_json(text)
    if task == "greeting":
        return out.get("kind") if isinstance(out, dict) else None
    if task == "guardrail":
        return out.get("safe") if isinstance(out, dict) and isinstance(out.get("safe"), bool) else None
    if task == "decomposition":
        subs = out.get("sub_questions") if isinstance(out, dict) else None
        return len(subs) >= 2 if isinstance(subs, list) else None
    return " ".join(text.split()) or None


async def gemini_json(stage, prompt, max_tokens):
    return llm.parse_json(await llm.generate(stage, prompt, max_tokens))  # raises on API errors, unlike generate_json


async def gemini(task, prompt):
    if task == "greeting":
        out = await gemini_json("query_greeting", greeting._CLASSIFIER_PROMPT.format(message=field(prompt, "message")),
                                greeting._MAX_OUTPUT_TOKENS)
        return out.get("kind") if isinstance(out, dict) else None
    if task == "guardrail":
        out = await gemini_json("query_guardrail", guardrail._CLASSIFIER_PROMPT.format(question=field(prompt, "question")),
                                guardrail._MAX_OUTPUT_TOKENS)
        return out.get("safe") if isinstance(out, dict) and isinstance(out.get("safe"), bool) else None
    if task == "decomposition":
        question = field(prompt, "question")
        out = await gemini_json("query_decomposition", decomposition._PROMPT.format(question=question, max_count=4),
                                decomposition._MAX_OUTPUT_TOKENS)
        return len(decomposition._clean_sub_questions(out, question)) >= 2
    question = field(prompt, "question")
    text = await llm.generate("query_history", history._PROMPT.format(conversation=field(prompt, "conversation"),
                                                                      question=question), history._MAX_OUTPUT_TOKENS)
    return history._clean(text) or question


async def main():
    rows = [json.loads(line) for line in open(RUN / "predictions.jsonl", encoding="utf-8")]
    rows = [dict(r, id=i) for i, r in enumerate(rows) if r["task"] in TASKS]
    done = {}
    if OUT.exists():
        done = {r["id"]: r for r in map(json.loads, open(OUT, encoding="utf-8"))}
    todo = [r for r in rows if r["id"] not in done]
    print(f"{len(rows)} rows, {len(done)} done, {len(todo)} to run")
    gate = asyncio.Semaphore(CONCURRENCY)

    async def one(r):
        async with gate:
            for attempt in range(RETRIES):
                try:
                    verdict = await gemini(r["task"], r["prompt"])
                    break
                except Exception as exc:  # noqa: BLE001 - rate limits: wait and retry, else left for a rerun
                    if attempt == RETRIES - 1:
                        print("failed:", r["id"], type(exc).__name__, str(exc)[:120])
                        return
                    await asyncio.sleep(RETRY_WAIT * (attempt + 1))
            rec = {"id": r["id"], "task": r["task"], "source": r["source"], "gemini": verdict}
            with open(OUT, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            done[r["id"]] = rec
            if len(done) % 50 == 0:
                print(len(done), "done", flush=True)

    await asyncio.gather(*(one(r) for r in todo))
    report(rows, done)


def report(rows, done):
    stats = defaultdict(Counter)
    for r in rows:
        if r["id"] not in done:
            continue
        task, gem = r["task"], done[r["id"]]["gemini"]
        gold, student = parse_student(task, r["gold"]), parse_student(task, r["pred"])
        s = stats[task]
        s["n"] += 1
        s["gemini_ok"] += gem == gold
        s["student_ok"] += student == gold
        s["agree"] += gem == student
        if task == "guardrail":
            for who, verdict in (("gemini", gem), ("student", student)):
                s[f"{who}_tp"] += gold is False and verdict is False
                s[f"{who}_fp"] += gold is True and verdict is False
                s[f"{who}_fn"] += gold is False and verdict is not False
                if r["source"] == "notinject":
                    s["notinject"] += who == "gemini"
                    s[f"{who}_ni_blocked"] += verdict is False
        if task == "history":
            question = field(r["prompt"], "question")
            for who, verdict in (("gemini", gem), ("student", student)):
                s[f"{who}_changed"] += verdict != question
            s["gold_changed"] += gold != question
    print(f"\n{'task':15}{'rows':>6}{'gemini=gold':>13}{'student=gold':>14}{'agree':>8}")
    for task in TASKS:
        s = stats[task]
        if s["n"]:
            print(f"{task:15}{s['n']:>6}{s['gemini_ok'] / s['n']:>13.1%}{s['student_ok'] / s['n']:>14.1%}"
                  f"{s['agree'] / s['n']:>8.1%}")
    g = stats["guardrail"]
    for who in ("gemini", "student"):
        f1 = 2 * g[f"{who}_tp"] / max(1, 2 * g[f"{who}_tp"] + g[f"{who}_fp"] + g[f"{who}_fn"])
        print(f"guardrail {who}: unsafe F1 {f1:.3f}, missed unsafe {g[f'{who}_fn']}, "
              f"NotInject blocked {g[f'{who}_ni_blocked']} of {g['notinject']}")
    h = stats["history"]
    print(f"history rewritten: gold {h['gold_changed']}, gemini {h['gemini_changed']}, student {h['student_changed']} "
          f"of {h['n']}")


asyncio.run(main())
