import os
from typing import List
from groq import Groq

from app.rag.embedder import Embedder
from app.rag.pinecone_client import PineconeClient


class RAGAgent:

    MAX_CONTEXT_CHARS = 3000
    MAX_CONTEXT_CHUNKS = 5
    DEBUG = True

    def __init__(self):

        api_key = os.getenv("GROQ_API_KEY")

        if not api_key:
            raise RuntimeError("GROQ_API_KEY missing")

        self.client = Groq(api_key=api_key)
        self.embedder = Embedder()
        self.pinecone = PineconeClient()

        self.model = "llama-3.3-70b-versatile"

    # ------------------------------------------------
    # MAIN ENTRY (MULTI-QUERY RETRIEVAL)
    # ------------------------------------------------

    async def run(self, query: str) -> str:

        if not query.strip():
            return "Please provide a valid question."

        # ----------------------------------------
        # Step 1 — Expand query into variations
        # ----------------------------------------

        variations = await self._expand_query(query)

        all_matches = []

        for q in variations:
            vector = await self.embedder.embed(q)
            matches = await self.pinecone.search(vector)
            all_matches.extend(matches)

        # ----------------------------------------
        # Step 2 — Deduplicate + rank
        # ----------------------------------------

        unique = {}

        for m in all_matches:
            text = m.metadata.get("text", "")
            if text and text not in unique:
                unique[text] = m

        matches = sorted(
            unique.values(),
            key=lambda m: m.score or 0,
            reverse=True
        )

        if self.DEBUG:
            self._debug_matches(matches)

        if not matches:
            return (
                "I don’t have enough knowledge to answer that yet. "
                "Try asking about fashion or dress design."
            )

        # ----------------------------------------
        # Step 3 — Build bounded context
        # ----------------------------------------

        context_chunks = [
            m.metadata.get("text", "")
            for m in matches[: self.MAX_CONTEXT_CHUNKS]
            if m.metadata and m.metadata.get("text")
        ]

        context = "\n\n".join(context_chunks)
        context = context[: self.MAX_CONTEXT_CHARS]

        # ----------------------------------------
        # Step 4 — Generate grounded answer
        # ----------------------------------------

        prompt = self._build_prompt(query, context)

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
        )

        return response.choices[0].message.content.strip()

    # ------------------------------------------------
    # QUERY EXPANSION
    # ------------------------------------------------

    async def _expand_query(self, query: str) -> List[str]:

        prompt = f"""
Rewrite the following fashion question in 3 different ways
that preserve the same meaning.

Question: {query}

Return each variation on a new line.
"""

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )

        lines = [
            line.strip("- ").strip()
            for line in response.choices[0].message.content.split("\n")
            if line.strip()
        ]

        return [query] + lines[:3]

    # ------------------------------------------------
    # PROMPT BUILDER
    # ------------------------------------------------

    def _build_prompt(self, query: str, context: str) -> str:

        return f"""
You are a professional fashion expert assistant.

You MUST follow these rules:

1. Use ONLY the provided context.
2. If the context does not contain the answer,
   say: "I don’t have enough information."
3. Do NOT invent or assume facts.
4. Be clear, concise, and helpful.

Context:
{context}

Question:
{query}

Answer:
"""

    # ------------------------------------------------
    # DEBUG LOGGING
    # ------------------------------------------------

    def _debug_matches(self, matches: List):

        print("\n--- RAG RETRIEVAL DEBUG ---")

        if not matches:
            print("No matches found.")
            return

        for i, m in enumerate(matches, 1):
            text_preview = (
                m.metadata.get("text", "")[:120].replace("\n", " ")
                if m.metadata
                else ""
            )

            print(f"[{i}] Score: {m.score:.3f}")
            print(f"    Preview: {text_preview}...")