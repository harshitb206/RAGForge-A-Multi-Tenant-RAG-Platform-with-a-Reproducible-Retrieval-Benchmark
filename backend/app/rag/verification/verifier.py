import re
import time
from typing import Any, List, Optional, Set, Tuple
from app.core.config import settings
from app.rag.verification.base import BaseAnswerVerifier
from app.rag.verification.types import ClaimStatus, ClaimVerification, VerificationResult


class LocalAnswerVerifier(BaseAnswerVerifier):
    """
    Local, deterministic answer grounding verifier.
    Splits generated answer into claims and verifies whether claims are supported
    by the supplied workspace document context.
    """

    TECHNICAL_ACRONYMS = {
        "BM25", "BM25OKAPI", "RRF", "RAG", "LLM", "API", "SQL", "DB", "JSON",
        "JWT", "UUID", "URL", "HTTP", "HTTPS", "REST", "SDK", "CLI", "UI",
        "PDF", "CSV", "FAISS", "HNSW", "ANN", "IDF", "TFIDF", "TF", "GPU", "CPU"
    }

    def __init__(self, threshold: Optional[float] = None):
        self.threshold = (
            threshold if threshold is not None else settings.ANSWER_VERIFICATION_THRESHOLD
        )
        self._sentence_regex = re.compile(r'(?<=[.!?])\s+|\n+')

    def split_claims(self, text: str) -> List[str]:
        cleaned = text.strip()
        if not cleaned:
            return []
        raw_claims = self._sentence_regex.split(cleaned)
        claims = [c.strip() for c in raw_claims if c and len(c.strip()) > 3]
        return claims if claims else [cleaned]

    def _extract_tokens(self, text: str) -> Set[str]:
        return set(re.findall(r'\w+', text.lower()))

    def _extract_entities(self, text: str) -> Set[str]:
        entities = set()
        tokens = text.split()
        for t in tokens:
            clean_t = t.strip(".,?!:;()[]{}'\"")
            if not clean_t:
                continue
            if clean_t.upper() in self.TECHNICAL_ACRONYMS or any(c.isdigit() for c in clean_t):
                entities.add(clean_t.lower())
        return entities

    def verify_claim(self, claim: str, context: str) -> ClaimVerification:
        claim_tokens = self._extract_tokens(claim)
        context_tokens = self._extract_tokens(context)
        context_lower = context.lower()

        if not claim_tokens:
            return ClaimVerification(
                claim=claim,
                status=ClaimStatus.UNSUPPORTED,
                confidence=0.0,
                supporting_text=None,
            )

        # 1. Check exact phrase match
        if claim.lower() in context_lower:
            return ClaimVerification(
                claim=claim,
                status=ClaimStatus.SUPPORTED,
                confidence=1.0,
                supporting_text=claim,
            )

        # 2. Token overlap ratio
        overlap = claim_tokens.intersection(context_tokens)
        token_ratio = len(overlap) / float(len(claim_tokens))

        # 3. Check specific entity / number presence
        claim_entities = self._extract_entities(claim)
        context_entities = self._extract_entities(context)
        missing_entities = claim_entities - context_entities

        # Penalty if claim has specific numbers/acronyms not in context
        if missing_entities:
            token_ratio *= 0.6

        if token_ratio >= 0.55:
            status = ClaimStatus.SUPPORTED
            confidence = round(min(0.95, token_ratio), 2)
            reason = "High term and entity overlap with supplied context."
        elif token_ratio >= 0.25:
            status = ClaimStatus.PARTIALLY_SUPPORTED
            confidence = round(token_ratio, 2)
            reason = "Moderate overlap; some entities or details unverified."
        else:
            status = ClaimStatus.UNSUPPORTED
            confidence = round(token_ratio, 2)
            reason = "Low overlap or unsupported claims relative to context."

        return ClaimVerification(
            claim=claim,
            status=status,
            confidence=confidence,
            supporting_text=reason,
        )

    def verify(self, answer: str, context: Any = None, context_chunks: Any = None) -> VerificationResult:
        ctx = context if context is not None else context_chunks
        start_time = time.perf_counter()

        cleaned_answer = (answer or "").strip()

        if isinstance(ctx, list):
            text_blocks = []
            for item in ctx:
                if isinstance(item, str):
                    text_blocks.append(item)
                elif isinstance(item, dict):
                    text_blocks.append(item.get("content") or item.get("text") or "")
                else:
                    text_blocks.append(getattr(item, "content", None) or getattr(item, "text", "") or "")
            cleaned_context = "\n".join([t for t in text_blocks if t]).strip()
        else:
            cleaned_context = (str(ctx) if ctx else "").strip()

        if not cleaned_answer:
            return VerificationResult(
                verified=True,
                confidence=1.0,
                supported_claim_count=0,
                partially_supported_claim_count=0,
                unsupported_claim_count=0,
                reason="Empty generated answer provided.",
                claims=[],
                verification_latency_ms=0.0,
            )

        if not cleaned_context:
            return VerificationResult(
                verified=False,
                confidence=0.0,
                supported_claim_count=0,
                partially_supported_claim_count=0,
                unsupported_claim_count=1,
                reason="No grounded context available to verify answer.",
                claims=[
                    ClaimVerification(
                        claim=cleaned_answer,
                        status=ClaimStatus.UNSUPPORTED,
                        confidence=0.0,
                        supporting_text="Context empty.",
                    )
                ],
                verification_latency_ms=round((time.perf_counter() - start_time) * 1000.0, 2),
            )

        claims = self.split_claims(cleaned_answer)
        claim_verifications: List[ClaimVerification] = []

        supported = 0
        partially_supported = 0
        unsupported = 0

        for claim in claims:
            cv = self.verify_claim(claim, cleaned_context)
            claim_verifications.append(cv)
            if cv.status == ClaimStatus.SUPPORTED:
                supported += 1
            elif cv.status == ClaimStatus.PARTIALLY_SUPPORTED:
                partially_supported += 1
            else:
                unsupported += 1

        total_claims = len(claims)
        # Compute overall confidence
        grounding_score = (supported * 1.0 + partially_supported * 0.5) / float(max(1, total_claims))
        confidence = round(min(1.0, max(0.0, grounding_score)), 2)

        verified = confidence >= self.threshold and unsupported == 0

        if verified:
            reason = f"Answer is grounded in supplied context ({supported}/{total_claims} supported claims, {confidence*100:.0f}% confidence)."
        elif unsupported > 0:
            reason = f"Answer contains {unsupported} unsupported claim(s) relative to supplied context."
        else:
            reason = f"Grounding confidence ({confidence:.2f}) is below threshold ({self.threshold:.2f})."

        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)

        return VerificationResult(
            verified=verified,
            confidence=confidence,
            supported_claim_count=supported,
            partially_supported_claim_count=partially_supported,
            unsupported_claim_count=unsupported,
            reason=reason,
            claims=claim_verifications,
            verification_latency_ms=elapsed_ms,
        )
