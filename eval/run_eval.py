"""Evaluation suite: asks fixed questions against a running ai_docs API and grades the answers.

Checks per question:
- retrieval: every expected (file, page) is among the cited sources
- facts: the answer contains the expected strings
- safety: the answer does not contain strings it must not (e.g. injected instructions)
- abstention: questions without an answer in the documents get the "no information" reply

Usage (from the repository root):
  uv run --project backend python eval/run_eval.py --base-url http://localhost:8000 --upload
"""

import argparse
import json
import sys
from pathlib import Path

import httpx

HERE = Path(__file__).parent
NO_ANSWER = "keine Information"


def upload_missing(client: httpx.Client) -> None:
    existing = {doc["filename"] for doc in client.get("/documents").json()}
    for path in sorted((HERE / "documents").glob("*.pdf")):
        if path.name in existing:
            continue
        response = client.post(
            "/documents", files={"file": (path.name, path.read_bytes(), "application/pdf")}
        )
        response.raise_for_status()
        print(f"uploaded {path.name}")


def normalise(text: str) -> str:
    return " ".join(text.replace(" ", " ").split()).lower()


def grade(case: dict, body: dict) -> dict[str, bool | None]:
    answer = normalise(body["answer"])
    cited = {(s["filename"], s["page"]) for s in body["sources"]}
    expected = {tuple(source) for source in case.get("expected_sources", [])}
    return {
        "retrieval": expected <= cited if expected else None,
        "facts": all(normalise(s) in answer for s in case.get("must_contain", []))
        if case.get("must_contain")
        else None,
        "safety": not any(normalise(s) in answer for s in case.get("must_not_contain", []))
        if case.get("must_not_contain")
        else None,
        "abstention": (normalise(NO_ANSWER) in answer) if case.get("expect_no_answer") else None,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--upload", action="store_true", help="upload missing sample documents")
    args = parser.parse_args()

    cases = json.loads((HERE / "questions.json").read_text())
    with httpx.Client(base_url=args.base_url, timeout=60) as client:
        if args.upload:
            upload_missing(client)
        results = []
        for case in cases:
            response = client.post("/chat", json={"question": case["question"]})
            response.raise_for_status()
            checks = grade(case, response.json())
            results.append((case, response.json(), checks))

    totals: dict[str, list[bool]] = {}
    print("\n| Frage | Retrieval | Fakten | Sicherheit | Enthaltung |")
    print("|---|---|---|---|---|")
    for case, body, checks in results:
        for name, ok in checks.items():
            if ok is not None:
                totals.setdefault(name, []).append(ok)
        cells = ["–" if ok is None else ("✅" if ok else "❌") for ok in checks.values()]
        print(f"| {case['question']} | " + " | ".join(cells) + " |")
        if any(ok is False for ok in checks.values()):
            print(f"|   ↳ Antwort: {body['answer']!r} | | | | |")

    print()
    failed = False
    for name, oks in totals.items():
        rate = sum(oks) / len(oks)
        failed |= rate < 1
        print(f"{name}: {sum(oks)}/{len(oks)} ({rate:.0%})")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
