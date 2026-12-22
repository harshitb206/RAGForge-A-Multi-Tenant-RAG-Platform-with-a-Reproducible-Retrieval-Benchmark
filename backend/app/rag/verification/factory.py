from typing import Optional
from app.core.config import settings
from app.rag.verification.base import BaseAnswerVerifier
from app.rag.verification.verifier import LocalAnswerVerifier


def get_verifier(provider: Optional[str] = None) -> BaseAnswerVerifier:
    prov = (provider or settings.ANSWER_VERIFICATION_PROVIDER).lower().strip()
    if prov in ("local", "deterministic", "default"):
        return LocalAnswerVerifier()
    else:
        return LocalAnswerVerifier()
