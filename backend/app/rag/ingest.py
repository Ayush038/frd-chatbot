import asyncio
import uuid
from pathlib import Path

from app.rag.embedder import Embedder
from app.rag.chunker import chunk_text
from app.rag.pinecone_client import PineconeClient


BATCH_SIZE = 50


async def ingest_file(file_path: str):

    embedder = Embedder()
    pinecone = PineconeClient()

    path = Path(file_path)

    if not path.exists():
        print("File not found:", file_path)
        return

    text = path.read_text(encoding="utf-8")

    if not text.strip():
        print("File is empty.")
        return

    chunks = chunk_text(text)

    print(f"\n📄 Processing: {path.name}")
    print(f"Chunked into {len(chunks)} pieces")

    # ---- Batch ingestion ----

    for start in range(0, len(chunks), BATCH_SIZE):

        batch_chunks = chunks[start:start + BATCH_SIZE]

        # Batch embedding (FAST)
        embeddings = await embedder.embed_batch(batch_chunks)

        vectors = []

        for i, (chunk, embedding) in enumerate(zip(batch_chunks, embeddings)):

            vectors.append({
                "id": str(uuid.uuid4()),
                "values": embedding,
                "metadata": {
                    "text": chunk,
                    "source": path.name,
                    "chunk_index": start + i,
                    "category": "fashion_knowledge",
                }
            })

        await pinecone.upsert(vectors)

        print(
            f"Uploaded batch {(start // BATCH_SIZE) + 1} "
            f"({min(start + BATCH_SIZE, len(chunks))}/{len(chunks)})"
        )

    print(f"\n✅ Ingested {len(chunks)} chunks from {path.name}")


if __name__ == "__main__":

    asyncio.run(ingest_file("data/sample.txt"))