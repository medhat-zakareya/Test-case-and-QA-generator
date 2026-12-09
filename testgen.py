"""Project 1: AI test-case generator for QA.

Input : requirements text / user stories
Output: structured test cases (positive, negative, boundary, security) plus a
        list of ambiguities a QA engineer should raise with the client.
"""
import re

from common import llm

SYSTEM = """You are a senior QA engineer at a software consultancy.
Turn the requirements you are given into a rigorous test suite.
Rules:
- Cover positive paths, negative paths, boundary values and security/abuse cases.
- Every test case must trace back to a requirement (quote its short label).
- Never invent features that are not implied by the requirements.
- List ambiguities: vague wording, missing limits, undefined error behaviour.
Reply with ONLY a JSON object:
{"test_cases":[{"id":"TC-001","requirement":"...","title":"...",
 "type":"positive|negative|boundary|security","priority":"High|Medium|Low",
 "preconditions":"...","steps":["..."],"expected":"..."}],
 "ambiguities":[{"requirement":"...","issue":"...","question":"..."}]}"""

VAGUE = [
    "fast", "quickly", "user-friendly", "easy", "intuitive", "appropriate",
    "as needed", "etc", "reasonable", "secure", "robust", "efficient",
    "large", "small", "soon", "flexible", "modern", "seamless",
]

REQ_MARKERS = re.compile(r"\b(must|shall|should|can|will|needs? to|able to|allow|support)\b", re.I)


def split_requirements(text: str) -> list[str]:
    """Split pasted requirements into individual statements."""
    items = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        line = re.sub(r"^(\d+[.)]|[-*•]|REQ-?\d+[:.]?)\s*", "", line, flags=re.I)
        # A long paragraph may hold several sentences.
        for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z])", line):
            sent = sent.strip()
            if len(sent) > 12 and (REQ_MARKERS.search(sent) or len(sent.split()) >= 6):
                items.append(sent)
    return items


def _short(req: str, n: int = 60) -> str:
    return req if len(req) <= n else req[: n - 1].rstrip() + "…"


def _demo(text: str) -> dict:
    """Rule-based fallback. Heuristic, not AI: keyword and number driven."""
    cases, ambiguities = [], []
    n = 0

    def add(req, title, kind, prio, pre, steps, expected):
        nonlocal n
        n += 1
        cases.append(
            {
                "id": f"TC-{n:03d}",
                "requirement": _short(req),
                "title": title,
                "type": kind,
                "priority": prio,
                "preconditions": pre,
                "steps": steps,
                "expected": expected,
            }
        )

    for req in split_requirements(text):
        low = req.lower()
        label = _short(req, 45)
        add(
            req, f"Happy path: {label}", "positive", "High",
            "System is available; tester has a valid account/role.",
            ["Perform the action described by the requirement with valid input.",
             "Observe the system response."],
            "Behaviour matches the requirement exactly; no errors are logged.",
        )
        add(
            req, f"Invalid or missing input: {label}", "negative", "Medium",
            "System is available.",
            ["Repeat the action with empty, malformed or unsupported input.",
             "Observe validation and error handling."],
            "Clear error message is shown; no partial data is saved; system stays stable.",
        )
        m = re.search(
            r"\b(\d+)\s*(?:[a-z-]+\s+){0,2}?(characters?|chars?|items?|users?|seconds?|minutes?|attempts?|mb|kb|days?|%)",
            low,
        ) or re.search(r"\b(\d+)()", low)
        if m and int(m.group(1)) <= 100000:
            v = int(m.group(1))
            u = m.group(2) or "(the stated limit)"
            add(
                req, f"Boundary at {v} {u}: {label}".replace("  ", " "), "boundary", "High",
                "System is available.",
                [f"Test just below the limit ({max(v - 1, 0)}), at it ({v}) and just above it ({v + 1}) {u}.".replace("  ", " "),
                 "Compare behaviour at each value."],
                f"The limit of {v} {u} is enforced as the requirement states; values above it are rejected or handled as specified.".replace("  ", " "),
            )
        if re.search(r"password|login|log in|sign in|auth|token|session|role|permission|admin", low):
            add(
                req, f"Authorization/abuse: {label}", "security", "High",
                "Two accounts with different roles exist.",
                ["Attempt the action as an unauthenticated user.",
                 "Attempt the action as a lower-privileged user.",
                 "Try repeated or tampered requests."],
                "Access is denied with no data leakage; repeated attempts are rate-limited or logged.",
            )
        if re.search(r"email|e-mail", low):
            add(
                req, f"Email format edge cases: {label}", "negative", "Medium",
                "System is available.",
                ["Submit addresses such as 'a@b', 'a b@c.com', a 255-char local part.",
                 "Observe validation."],
                "Invalid addresses are rejected with a clear message; valid ones are accepted.",
            )
        if re.search(r"upload|file|attachment|import", low):
            add(
                req, f"Unsupported or oversized file: {label}", "negative", "Medium",
                "System is available.",
                ["Upload an empty file, a wrong-type file and a file over the size limit."],
                "Each case is rejected safely with a clear message; no file is stored.",
            )
        hits = [w for w in VAGUE if re.search(rf"\b{re.escape(w)}\b", low)]
        if hits:
            ambiguities.append(
                {
                    "requirement": _short(req),
                    "issue": f"Vague wording: {', '.join(hits)}.",
                    "question": "What measurable target should this meet (number, unit, condition)?",
                }
            )
        if not re.search(r"\d", low) and re.search(r"limit|maximum|minimum|at least|no more than|timeout", low):
            ambiguities.append(
                {
                    "requirement": _short(req),
                    "issue": "A limit is mentioned but no value is given.",
                    "question": "What is the exact limit and what happens when it is exceeded?",
                }
            )
    return {"test_cases": cases, "ambiguities": ambiguities}


def generate(text: str) -> dict:
    """Return {'test_cases': [...], 'ambiguities': [...], 'mode': str}."""
    text = text.strip()
    if not text:
        raise ValueError("Please provide some requirements.")
    mode = llm.active_provider()
    if mode == "demo":
        result = _demo(text)
    else:
        result = llm.complete_json(SYSTEM, f"Requirements:\n\n{text}")
        result.setdefault("test_cases", [])
        result.setdefault("ambiguities", [])
    result["mode"] = mode
    return result
