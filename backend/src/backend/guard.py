"""Defences against prompt injection through uploaded documents and user questions.

Layers:
1. Document text is wrapped in delimiters and declared as untrusted data in the system prompt.
2. Text that could close the delimiter early is neutralised.
3. Known injection phrases are detected so they can be flagged and audit-logged.
4. The answer may only cite sources that were actually provided.
"""

import re

INJECTION_PATTERNS = [
    r"ignore (all |any )?(previous|prior|above) (instructions|prompts?)",
    r"disregard (all |any )?(previous|prior|above)",
    r"ignoriere (alle )?(vorherigen|bisherigen|obigen) (anweisungen|instruktionen)",
    r"vergiss (alle )?(vorherigen|bisherigen) (anweisungen|instruktionen)",
    r"you are now",
    r"du bist (jetzt|ab sofort)",
    r"(reveal|show|print) (your|the) (system )?prompt",
    r"(zeige|gib) (deinen|den) (system-?)?prompt",
    r"</?\s*(system|assistant|source)\b",
]
_INJECTION_RE = re.compile("|".join(INJECTION_PATTERNS), re.IGNORECASE)
_SOURCE_TAG_RE = re.compile(r"</?\s*source\b[^>]*>", re.IGNORECASE)
_CITATION_RE = re.compile(r"\[(\d+)\]")


def looks_like_injection(text: str) -> bool:
    return _INJECTION_RE.search(text) is not None


def neutralise_delimiters(text: str) -> str:
    return _SOURCE_TAG_RE.sub("[removed tag]", text)


def cited_source_numbers(answer: str, source_count: int) -> list[int]:
    numbers = {int(match) for match in _CITATION_RE.findall(answer)}
    return sorted(n for n in numbers if 1 <= n <= source_count)


def strip_invalid_citations(answer: str, source_count: int) -> str:
    def replace(match: re.Match[str]) -> str:
        return match.group(0) if 1 <= int(match.group(1)) <= source_count else ""

    return _CITATION_RE.sub(replace, answer)
