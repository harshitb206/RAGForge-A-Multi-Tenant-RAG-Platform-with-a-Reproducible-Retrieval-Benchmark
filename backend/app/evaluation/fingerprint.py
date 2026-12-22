import hashlib
import json
from typing import Any, Dict, List


def compute_reproducibility_fingerprint(
    dataset_id: str,
    dataset_version: int,
    question_ids: List[str],
    config_snapshot: Dict[str, Any],
    models_snapshot: Dict[str, Any],
    eval_version: str = "ragforge_eval_v1",
) -> str:
    """Calculates a deterministic SHA-256 fingerprint for benchmark reproducibility."""
    payload = {
        "eval_version": eval_version,
        "dataset_id": str(dataset_id),
        "dataset_version": int(dataset_version),
        "question_ids": sorted([str(q) for q in question_ids]),
        "config_snapshot": config_snapshot,
        "models_snapshot": models_snapshot,
    }
    serialized = json.dumps(payload, sort_keys=True)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()
