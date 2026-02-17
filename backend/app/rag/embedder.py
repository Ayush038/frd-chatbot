import os
import asyncio
import hashlib
from typing import List
from openai import AsyncOpenAI


class Embedder:

    MAX_RETRIES = 3
    RETRY_DELAY = 1.0

    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")

        if not api_key:
            raise RuntimeError("OPENAI_API_KEY missing")

        self.client = AsyncOpenAI(api_key=api_key)
        self.model = "text-embedding-3-small"

        # Simple in-memory cache
        self._cache = {}

        # Lock prevents duplicate concurrent embedding calls
        self._lock = asyncio.Lock()

    # ------------------------------------------------
    # SINGLE EMBED
    # ------------------------------------------------

    async def embed(self, text: str) -> List[float]:

        text = self._normalize(text)
        key = self._hash(text)

        if key in self._cache:
            return self._cache[key]

        async with self._lock:

            # Double-check cache after lock
            if key in self._cache:
                return self._cache[key]

            embedding = await self._embed_with_retry(text)

            self._cache[key] = embedding
            return embedding

    # ------------------------------------------------
    # BATCH EMBED (used during ingestion)
    # ------------------------------------------------

    async def embed_batch(self, texts: List[str]) -> List[List[float]]:

        normalized = [self._normalize(t) for t in texts]
        keys = [self._hash(t) for t in normalized]

        results = [None] * len(texts)
        missing_indices = []

        for i, key in enumerate(keys):
            if key in self._cache:
                results[i] = self._cache[key]
            else:
                missing_indices.append(i)

        if missing_indices:

            batch = [normalized[i] for i in missing_indices]

            response = await self.client.embeddings.create(
                model=self.model,
                input=batch,
            )

            for idx, emb in zip(missing_indices, response.data):
                results[idx] = emb.embedding
                self._cache[keys[idx]] = emb.embedding

        return results

    # ------------------------------------------------
    # INTERNAL HELPERS
    # ------------------------------------------------

    async def _embed_with_retry(self, text: str) -> List[float]:

        for attempt in range(self.MAX_RETRIES):
            try:
                response = await self.client.embeddings.create(
                    model=self.model,
                    input=text,
                )
                return response.data[0].embedding

            except Exception as e:
                if attempt == self.MAX_RETRIES - 1:
                    raise e

                await asyncio.sleep(self.RETRY_DELAY)

    def _normalize(self, text: str) -> str:
        return " ".join(text.split())

    def _hash(self, text: str) -> str:
        return hashlib.sha256(text.encode()).hexdigest()