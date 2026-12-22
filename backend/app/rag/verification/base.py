from abc import ABC, abstractmethod
from app.rag.verification.types import VerificationResult


class BaseAnswerVerifier(ABC):
    """Abstract Base Class for Answer Grounding Verifiers."""

    @abstractmethod
    def verify(self, answer: str, context: str) -> VerificationResult:
        """
        Verifies whether generated answer claims are supported by supplied grounded context.
        Returns VerificationResult with claim classification counts, confidence, reason, and latency.
        """
        pass
