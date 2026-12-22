from app.rag.adaptive.router import AdaptiveRouter
from app.rag.adaptive.analyzer import QueryAnalyzer
from app.rag.adaptive.policy import AdaptivePolicy

_router_instance: AdaptiveRouter = None


def get_adaptive_router() -> AdaptiveRouter:
    global _router_instance
    if _router_instance is None:
        _router_instance = AdaptiveRouter(
            analyzer=QueryAnalyzer(),
            policy=AdaptivePolicy()
        )
    return _router_instance
