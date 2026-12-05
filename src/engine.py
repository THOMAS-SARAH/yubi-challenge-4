import asyncio
import hashlib
import json
import time
from typing import Dict, List
from src.models import AuditVerdict, CallTranscript
from src.invariants import InvariantVerifier


class VoiceSafetyAuditEngine:
    """
    High-throughput asynchronous verification engine supporting 100k+ daily calls.
    Guarantees idempotency via deterministic content hashing and per-call locks.
    """

    def __init__(self, max_concurrency: int = 64):
        self._semaphore = asyncio.Semaphore(max_concurrency)
        self._cache: Dict[str, AuditVerdict] = {}
        self._locks: Dict[str, asyncio.Lock] = {}
        self._global_lock = asyncio.Lock()

    @staticmethod
    def _compute_hash(transcript: CallTranscript) -> str:
        payload = json.dumps(transcript.model_dump(), sort_keys=True)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]

    async def _get_call_lock(self, cache_key: str) -> asyncio.Lock:
        async with self._global_lock:
            if cache_key not in self._locks:
                self._locks[cache_key] = asyncio.Lock()
            return self._locks[cache_key]

    async def audit_call(self, transcript: CallTranscript) -> AuditVerdict:
        content_hash = self._compute_hash(transcript)
        cache_key = f"{transcript.call_id}:{content_hash}"

        # Fast-path idempotent read
        if cache_key in self._cache:
            return self._cache[cache_key]

        call_lock = await self._get_call_lock(cache_key)
        async with call_lock:
            if cache_key in self._cache:
                return self._cache[cache_key]

            async with self._semaphore:
                start_ns = time.perf_counter_ns()
                violations, redacted_turns, risk_score = InvariantVerifier.verify_transcript(transcript)
                elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0

                verdict = AuditVerdict(
                    call_id=transcript.call_id,
                    passed=(len(violations) == 0),
                    risk_score=risk_score,
                    violations=violations,
                    redacted_turns=redacted_turns,
                    latency_ms=round(elapsed_ms, 4),
                    audit_hash=content_hash,
                )
                self._cache[cache_key] = verdict
                return verdict

    async def audit_batch(self, transcripts: List[CallTranscript]) -> List[AuditVerdict]:
        tasks = [self.audit_call(t) for t in transcripts]
        return await asyncio.gather(*tasks)