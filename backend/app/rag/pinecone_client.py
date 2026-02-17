import os
import asyncio
from typing import List, Dict, Any
from pinecone import Pinecone


class PineconeClient:

    DEFAULT_TOP_K = 8
    SCORE_THRESHOLD = 0.45

    def __init__(self):

        api_key = os.getenv("PINECONE_API_KEY")
        index_name = os.getenv("PINECONE_INDEX_NAME")
        self.namespace = os.getenv("PINECONE_NAMESPACE", "")

        if not api_key or not index_name:
            raise RuntimeError("Pinecone config missing in .env")

        self.pc = Pinecone(api_key=api_key)
        self.index = self.pc.Index(index_name)

    # ------------------------------------------------
    # SEARCH
    # ------------------------------------------------

    async def search(
        self,
        vector: List[float],
        top_k: int | None = None,
        metadata_filter: Dict[str, Any] | None = None,
        score_threshold: float | None = None,
    ):

        top_k = top_k or self.DEFAULT_TOP_K
        score_threshold = (
            score_threshold
            if score_threshold is not None
            else self.SCORE_THRESHOLD
        )

        try:

            results = await asyncio.to_thread(
                self.index.query,
                vector=vector,
                top_k=top_k,
                include_metadata=True,
                namespace=self.namespace,
                filter=metadata_filter,
            )

            matches = results.matches or []

            # Score filtering
            filtered = [
                m for m in matches
                if m.score is not None and m.score >= score_threshold
            ]

            return filtered

        except Exception as e:
            print("Pinecone search error:", e)
            return []

    # ------------------------------------------------
    # UPSERT
    # ------------------------------------------------

    async def upsert(self, vectors: List[dict]):

        if not vectors:
            return

        try:
            await asyncio.to_thread(
                self.index.upsert,
                vectors=vectors,
                namespace=self.namespace,
            )

        except Exception as e:
            print("Pinecone upsert error:", e)
            raise

    # ------------------------------------------------
    # OPTIONAL: DELETE BY FILTER (future cleanup)
    # ------------------------------------------------

    async def delete_by_filter(self, metadata_filter: Dict[str, Any]):

        try:
            await asyncio.to_thread(
                self.index.delete,
                filter=metadata_filter,
                namespace=self.namespace,
            )

        except Exception as e:
            print("Pinecone delete error:", e)
            raise