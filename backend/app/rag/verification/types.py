from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class ClaimStatus(str, Enum):
    SUPPORTED = "supported"
    PARTIALLY_SUPPORTED = "partially_supported"
    UNSUPPORTED = "unsupported"


class ClaimVerification(BaseModel):
    claim: str
    status: ClaimStatus
    confidence: float = Field(ge=0.0, le=1.0)
    supporting_text: Optional[str] = None


class VerificationResult(BaseModel):
    verified: bool
    confidence: float = Field(ge=0.0, le=1.0)
    supported_claim_count: int = 0
    partially_supported_claim_count: int = 0
    unsupported_claim_count: int = 0
    reason: str
    claims: List[ClaimVerification] = Field(default_factory=list)
    verification_latency_ms: float = 0.0
    retry_attempted: bool = False
    retry_succeeded: bool = False

    @property
    def metadata(self) -> "VerificationMetadata":
        total = self.supported_claim_count + self.partially_supported_claim_count + self.unsupported_claim_count
        status_str = "VERIFIED" if self.verified else ("PARTIALLY_VERIFIED" if self.supported_claim_count > 0 else "UNSUPPORTED")
        return VerificationMetadata(
            enabled=True,
            status=status_str,
            verified=self.verified,
            confidence=self.confidence,
            grounding_score=self.confidence,
            total_claims=total,
            supported_claims=self.supported_claim_count,
            partially_supported_claims=self.partially_supported_claim_count,
            unsupported_claims=self.unsupported_claim_count,
            supported_claim_count=self.supported_claim_count,
            partially_supported_claim_count=self.partially_supported_claim_count,
            unsupported_claim_count=self.unsupported_claim_count,
            reason=self.reason,
            retry_attempted=self.retry_attempted,
            retry_succeeded=self.retry_succeeded,
            latency_ms=self.verification_latency_ms,
        )


class VerificationMetadata(BaseModel):
    enabled: bool = False
    status: str = "UNSUPPORTED"
    verified: bool = False
    confidence: float = 0.0
    grounding_score: float = 0.0
    total_claims: int = 0
    supported_claims: int = 0
    partially_supported_claims: int = 0
    unsupported_claims: int = 0
    supported_claim_count: int = 0
    partially_supported_claim_count: int = 0
    unsupported_claim_count: int = 0
    reason: str = ""
    retry_attempted: bool = False
    retry_succeeded: bool = False
    latency_ms: float = 0.0
