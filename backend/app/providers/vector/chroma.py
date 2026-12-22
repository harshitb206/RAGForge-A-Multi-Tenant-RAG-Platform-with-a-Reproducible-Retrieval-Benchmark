import os
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import UUID
import chromadb
from chromadb.config import Settings as ChromaSettings
from app.core.config import settings
from app.core.logging import logger
from app.providers.base import VectorStore


class ChromaVectorStore(VectorStore):
    """Local ChromaDB vector database wrapper with strict workspace collection isolation."""

    _clients: Dict[str, chromadb.ClientAPI] = {}

    def __init__(self, persist_dir: Optional[str] = None):
        self.persist_dir = Path(persist_dir or settings.CHROMA_PERSIST_DIRECTORY).resolve()
        os.makedirs(self.persist_dir, exist_ok=True)

    def _get_client(self) -> chromadb.ClientAPI:
        path_str = str(self.persist_dir)
        if path_str not in ChromaVectorStore._clients:
            logger.info("initializing_chromadb_client", path=path_str)
            ChromaVectorStore._clients[path_str] = chromadb.PersistentClient(
                path=path_str,
                settings=ChromaSettings(anonymized_telemetry=False),
            )
        return ChromaVectorStore._clients[path_str]

    def _format_collection_name(self, workspace_id: UUID) -> str:
        """Returns isolated ChromaDB collection name for a workspace (e.g. ws_123456781234...)."""
        clean_hex = str(workspace_id).replace("-", "")
        return f"ws_{clean_hex}"

    async def add_chunks(
        self,
        workspace_id: UUID,
        document_id: UUID,
        chunk_ids: List[UUID],
        texts: List[str],
        embeddings: List[List[float]],
        metadatas: List[Dict[str, Any]],
    ) -> None:
        """Stores chunk vectors and metadata into isolated workspace collection."""
        if not chunk_ids or not texts or not embeddings:
            return

        client = self._get_client()
        col_name = self._format_collection_name(workspace_id)
        try:
            collection = client.get_or_create_collection(
                name=col_name,
                metadata={"workspace_id": str(workspace_id)},
            )
        except Exception:
            # Fallback if collection was created concurrently
            collection = client.get_collection(name=col_name)

        ids = [str(cid) for cid in chunk_ids]
        meta_list = []
        for m in metadatas:
            cleaned_meta = {
                "document_id": str(document_id),
                "workspace_id": str(workspace_id),
                **{k: v for k, v in m.items() if isinstance(v, (str, int, float, bool))},
            }
            meta_list.append(cleaned_meta)

        collection.upsert(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=meta_list,
        )
        logger.info(
            "chroma_chunks_upserted",
            workspace_id=str(workspace_id),
            document_id=str(document_id),
            chunk_count=len(ids),
        )

    async def delete_document_chunks(self, workspace_id: UUID, document_id: UUID) -> None:
        """Purges vector entries for a specific document from workspace collection."""
        client = self._get_client()
        col_name = self._format_collection_name(workspace_id)
        try:
            collection = client.get_collection(name=col_name)
            collection.delete(where={"document_id": str(document_id)})
            logger.info("chroma_document_chunks_deleted", document_id=str(document_id))
        except Exception as e:
            logger.warning("chroma_delete_doc_failed_or_missing", error=str(e))

    async def delete_workspace_chunks(self, workspace_id: UUID) -> None:
        """Deletes the entire workspace collection from ChromaDB."""
        client = self._get_client()
        col_name = self._format_collection_name(workspace_id)
        try:
            client.delete_collection(name=col_name)
            logger.info("chroma_workspace_collection_deleted", workspace_id=str(workspace_id))
        except Exception as e:
            logger.warning("chroma_delete_workspace_failed_or_missing", error=str(e))

    async def query_chunks(
        self,
        workspace_id: UUID,
        query_embedding: List[float],
        top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        """Queries nearest neighbor chunk vectors in the isolated workspace collection."""
        client = self._get_client()
        col_name = self._format_collection_name(workspace_id)
        try:
            collection = client.get_collection(name=col_name)
        except Exception:
            return []

        try:
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                include=["documents", "metadatas", "distances"],
            )
        except Exception as e:
            logger.warning("chroma_query_chunks_failed", error=str(e))
            return []

        output = []
        if results and results.get("ids") and results["ids"][0]:
            ids = results["ids"][0]
            docs = results["documents"][0] if results.get("documents") else []
            metas = results["metadatas"][0] if results.get("metadatas") else []
            dists = results["distances"][0] if results.get("distances") else []

            for i in range(len(ids)):
                dist = dists[i] if i < len(dists) else 0.0
                sim_score = round(max(0.0, 1.0 - float(dist)), 4) if dist <= 1.0 else round(1.0 / (1.0 + float(dist)), 4)

                output.append({
                    "chunk_id": ids[i],
                    "content": docs[i] if i < len(docs) else "",
                    "metadata": metas[i] if i < len(metas) else {},
                    "distance": dist,
                    "score": sim_score,
                })
        return output
