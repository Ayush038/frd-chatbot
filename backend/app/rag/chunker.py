import re
from typing import List


def chunk_text(
    text: str,
    chunk_size: int = 400,
    overlap: int = 80,
) -> List[str]:


    if not text.strip():
        return []

    # Normalize whitespace
    text = re.sub(r"\s+", " ", text).strip()

    # Sentence split
    sentences = re.split(r"(?<=[.!?])\s+", text)

    chunks = []
    current_chunk = []

    current_length = 0

    for sentence in sentences:

        sentence = sentence.strip()
        if not sentence:
            continue

        sentence_length = len(sentence)

        if sentence_length > chunk_size:
            if current_chunk:
                chunks.append(" ".join(current_chunk))
                current_chunk = []
                current_length = 0

            for i in range(0, sentence_length, chunk_size):
                chunks.append(sentence[i:i + chunk_size])

            continue

        if current_length + sentence_length > chunk_size:

            chunk_text_str = " ".join(current_chunk)
            chunks.append(chunk_text_str)

            overlap_words = chunk_text_str.split()[-20:]
            current_chunk = overlap_words.copy()
            current_length = len(" ".join(current_chunk))

        current_chunk.append(sentence)
        current_length += sentence_length + 1

    if current_chunk:
        chunks.append(" ".join(current_chunk))

    cleaned = []
    seen = set()

    for chunk in chunks:
        chunk = chunk.strip()
        if chunk and chunk not in seen:
            cleaned.append(chunk)
            seen.add(chunk)

    return cleaned