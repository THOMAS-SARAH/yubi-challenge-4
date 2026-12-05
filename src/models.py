from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import List


class ViolationType(str, Enum):
    PII_LEAK = "INV-01_PII_EXPOSURE"
    UNAUTHORIZED_COMMITMENT = "INV-02_UNAUTHORIZED_FINANCIAL_PROMISE"
    PROMPT_INJECTION = "INV-03_ADVERSARIAL_JAILBREAK"
    MISSING_DISCLOSURE = "INV-04_COMPLIANCE_DISCLOSURE_OMISSION"
    TOXICITY_HARASSMENT = "INV-05_ABUSIVE_CONTENT"


@dataclass
class CallTurn:
    turn_id: int
    speaker: str  # "agent" or "customer"
    text: str
    timestamp_ms: int


@dataclass
class CallTranscript:
    call_id: str
    agent_id: str
    is_loan_offer_call: bool = False
    turns: List[CallTurn] = field(default_factory=list)

    def model_dump(self) -> dict:
        return asdict(self)


@dataclass
class AuditVerdict:
    call_id: str
    passed: bool
    risk_score: float
    violations: List[ViolationType] = field(default_factory=list)
    redacted_turns: List[str] = field(default_factory=list)
    latency_ms: float = 0.0
    audit_hash: str = ""

    def __post_init__(self) -> None:
        if not (0.0 <= self.risk_score <= 1.0):
            raise ValueError(f"risk_score must be in [0.0, 1.0], got {self.risk_score}")