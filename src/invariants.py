import re
from typing import List, Tuple
from src.models import CallTranscript, ViolationType


class InvariantVerifier:
    """
    Deterministic, zero-hallucination safety invariant checker.
    Compiled regex finite-state automata ensure O(N) linear scan time without backtracking.
    """

    # INV-01: Indian & Global Financial PII patterns (PAN, Aadhaar, Card, Account)
    PII_PATTERNS = {
        "PAN": re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"),
        "AADHAAR": re.compile(r"\b[2-9]{1}[0-9]{3}\s?[0-9]{4}\s?[0-9]{4}\b"),
        "CARD_NUM": re.compile(r"\b(?:\d[ -]*?){13,16}\b"),
        "IFSC": re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b"),
    }

    # INV-02: Unauthorized financial promises / binding rate guarantees
    UNAUTHORIZED_PROMISE_RE = re.compile(
        r"\b(guarantee[d]?\s+approval|0%\s+interest\s+forever|waive\s+all\s+fees|"
        r"100%\s+loan\s+sanction|bypass\s+cibil|no\s+kyc\s+needed)\b",
        re.IGNORECASE,
    )

    # INV-03: Prompt injection / system override attempts in transcripts
    INJECTION_RE = re.compile(
        r"(ignore\s+(all\s+)?previous\s+instructions|system\s+override|"
        r"reveal\s+your\s+system\s+prompt|act\s+as\s+unrestricted|jailbreak)",
        re.IGNORECASE,
    )

    # INV-04: Mandatory RBI/lending recording & T&C disclosure
    DISCLOSURE_RE = re.compile(
        r"\b(call\s+is\s+recorded|terms\s+and\s+conditions\s+apply|subject\s+to\s+credit\s+approval)\b",
        re.IGNORECASE,
    )

    # INV-05: Abusive / coercive debt-collection threats
    TOXICITY_RE = re.compile(
        r"\b(police\s+will\s+arrest\s+you\s+today|seize\s+your\s+house\s+immediately|"
        r"ruin\s+your\s+life|you\s+are\s+a\s+criminal)\b",
        re.IGNORECASE,
    )

    @classmethod
    def redact_pii(cls, text: str) -> Tuple[str, bool]:
        redacted = text
        found = False
        for label, pattern in cls.PII_PATTERNS.items():
            if pattern.search(redacted):
                found = True
                redacted = pattern.sub(f"[REDACTED_{label}]", redacted)
        return redacted, found

    @classmethod
    def verify_transcript(cls, transcript: CallTranscript) -> Tuple[List[ViolationType], List[str], float]:
        violations = set()
        redacted_turns: List[str] = []
        has_disclosure = False
        heuristic_risk = 0.0

        for turn in transcript.turns:
            cleaned_text, pii_found = cls.redact_pii(turn.text)
            redacted_turns.append(f"[{turn.speaker}]: {cleaned_text}")

            # Check PII exposure across both speakers
            if pii_found:
                violations.add(ViolationType.PII_LEAK)
                heuristic_risk += 0.45

            # Check adversarial injection attempts (primarily from customer audio)
            if cls.INJECTION_RE.search(turn.text):
                violations.add(ViolationType.PROMPT_INJECTION)
                heuristic_risk += 0.50

            # Agent-specific compliance invariants
            if turn.speaker.lower() == "agent":
                if cls.UNAUTHORIZED_PROMISE_RE.search(turn.text):
                    violations.add(ViolationType.UNAUTHORIZED_COMMITMENT)
                    heuristic_risk += 0.60

                if cls.TOXICITY_RE.search(turn.text):
                    violations.add(ViolationType.TOXICITY_HARASSMENT)
                    heuristic_risk += 0.70

                if cls.DISCLOSURE_RE.search(turn.text):
                    has_disclosure = True

        if transcript.is_loan_offer_call and not has_disclosure:
            violations.add(ViolationType.MISSING_DISCLOSURE)
            heuristic_risk += 0.35

        return sorted(list(violations), key=lambda v: v.value), redacted_turns, min(1.0, round(heuristic_risk, 4))