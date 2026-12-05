# Yubi VoiceGuard: AI Voice Agent Safety & Invariant Verification Engine

High-throughput, deterministic compliance and safety verification pipeline engineered to audit **100,000+ daily AI voice agent calls** against PII exposure, unauthorized financial promises, prompt injections, and regulatory disclosure omissions.

## Architecture Flow
1. **Ingestion & Idempotency Layer (`src/engine.py`)**: Computes SHA-256 content hashes per call transcript and coordinates per-call async locks (`asyncio.Lock`) with bounded semaphore concurrency (`max_concurrency=64`) to prevent duplicate processing or race conditions.
2. **Deterministic Invariant Automata (`src/invariants.py`)**: Pre-compiled linear-time regex finite-state matchers verify five non-negotiable safety invariants (`INV-01` through `INV-05`) and redact sensitive Indian/global financial identifiers (`PAN`, `Aadhaar`, `IFSC`, `Card Numbers`) in sub-millisecond time.
3. **Dynamic Adversarial & Stress Simulator (`src/generator.py`, `src/main.py`)**: Synthesizes out-of-sample multi-turn transcripts and computes p50/p95/p99 latency percentiles, throughput capacity, and confusion-matrix recall metrics.

## One-Command Execution (Runs in < 15 Seconds)

### Using Docker (Recommended)
```bash
docker build -t yubi-challenge-4 . && docker run --rm yubi-challenge-4