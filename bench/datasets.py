"""BEIR-format dataset loading and a download helper.

Layout expected on disk (this is what the official BEIR zips contain):
    <dir>/corpus.jsonl      {"_id", "title", "text"}
    <dir>/queries.jsonl     {"_id", "text"}
    <dir>/qrels/test.tsv    query-id <tab> corpus-id <tab> score   (header row)
"""
from __future__ import annotations

import hashlib
import json
import shutil
import ssl
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict

BEIR_URL = "https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/{name}.zip"


@dataclass
class Dataset:
    name: str
    corpus: Dict[str, str]            # doc id -> "title text"
    queries: Dict[str, str]           # query id -> text (only queries that have qrels)
    qrels: Dict[str, Dict[str, int]]  # query id -> {doc id: grade}
    corpus_sha256: str


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_beir(directory: Path, split: str = "test") -> Dataset:
    directory = Path(directory)
    corpus_path = directory / "corpus.jsonl"
    for required in (corpus_path, directory / "queries.jsonl", directory / "qrels" / f"{split}.tsv"):
        if not required.exists():
            raise FileNotFoundError(f"Missing {required}. Run `make bench-data` or see bench/README.md.")

    corpus: Dict[str, str] = {}
    with open(corpus_path, encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            corpus[str(row["_id"])] = f'{row.get("title", "")} {row.get("text", "")}'.strip()

    all_queries: Dict[str, str] = {}
    with open(directory / "queries.jsonl", encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            all_queries[str(row["_id"])] = row["text"]

    qrels: Dict[str, Dict[str, int]] = {}
    with open(directory / "qrels" / f"{split}.tsv", encoding="utf-8") as f:
        next(f)  # header
        for line in f:
            qid, did, grade = line.rstrip("\n").split("\t")
            if int(grade) > 0 and did in corpus:
                qrels.setdefault(qid, {})[did] = int(grade)

    queries = {qid: all_queries[qid] for qid in qrels if qid in all_queries}
    return Dataset(directory.name, corpus, queries, {q: qrels[q] for q in queries}, sha256_file(corpus_path))


def download_beir(name: str, dest_root: Path) -> Path:
    """Unpack (downloading first if needed) an official BEIR dataset such as scifact, nfcorpus or fiqa.

    If `<dest_root>/<name>.zip` already exists it is used as-is, so a zip downloaded manually in a
    browser works when Python cannot verify the host's certificate chain. TLS verification is never
    disabled.
    """
    dest_root = Path(dest_root)
    dest_root.mkdir(parents=True, exist_ok=True)
    target = dest_root / name
    if (target / "corpus.jsonl").exists():
        return target

    zip_path = dest_root / f"{name}.zip"
    url = BEIR_URL.format(name=name)
    if not zip_path.exists():
        print(f"Downloading {url} ...")
        try:
            try:
                import certifi
                context = ssl.create_default_context(cafile=certifi.where())
            except ImportError:
                context = ssl.create_default_context()
            with urllib.request.urlopen(url, context=context, timeout=60) as resp, open(zip_path, "wb") as out:
                shutil.copyfileobj(resp, out)
        except (urllib.error.URLError, OSError) as exc:
            zip_path.unlink(missing_ok=True)
            raise SystemExit(
                f"Download failed: {exc}\n\n"
                f"Download this file in your browser:\n  {url}\n"
                f"and save it as:\n  {zip_path.resolve()}\n"
                f"then run this command again."
            )
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(dest_root)
    zip_path.unlink()
    return target


if __name__ == "__main__":
    import sys
    print(download_beir(sys.argv[1] if len(sys.argv) > 1 else "scifact", Path(__file__).parent / "data"))